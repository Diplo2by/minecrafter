import json, os, re, socket, subprocess, threading, time, urllib.request, urllib.error
from datetime import datetime, timezone

HOOK = os.environ["DISCORD_WEBHOOK"]
HOST = os.environ.get("MC_HOST", "mc")
PORT = int(os.environ.get("MC_PORT", "25565"))
BOT_NAME = os.environ.get("BOT_NAME", "Server Watch")
BOT_AVATAR = os.environ.get("BOT_AVATAR", "")
LOG = "/data/logs/latest.log"

GREEN, RED, GOLD, ORANGE, GREY, DARKRED = 0x57F287, 0xED4245, 0xFEE75C, 0xE67E22, 0x95A5A6, 0x992D22

online = set()
expected_stop = False

def head(name, size=128):
    return f"https://minotar.net/helm/{name}/{size}.png"

def roster():
    if not online: return "👥 Nobody online"
    return f"👥 {len(online)} online · {', '.join(sorted(online))}"

def post(title=None, desc=None, color=GREY, *, thumb=None, footer=True):
    embed = {"color": color, "timestamp": datetime.now(timezone.utc).isoformat()}
    if title: embed["title"] = title
    if desc: embed["description"] = desc
    if thumb: embed["thumbnail"] = {"url": thumb}
    if footer: embed["footer"] = {"text": roster()}
    payload = {"username": BOT_NAME, "embeds": [embed]}
    if BOT_AVATAR: payload["avatar_url"] = BOT_AVATAR
    req = urllib.request.Request(
        HOOK, json.dumps(payload).encode(),
        {"Content-Type": "application/json", "User-Agent": "mc-notifier"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except urllib.error.HTTPError as e:
        print("webhook failed:", e.code, e.read().decode())
    except Exception as e:
        print("webhook failed:", e)

MSG = re.compile(r"\]: (.+)$")
JOINLEAVE = re.compile(r"^(\w+) (joined|left) the game$")
ADV = re.compile(r"^(\w+) has (?:made the advancement|completed the challenge|reached the goal) \[(.+)\]$")
DEATH = re.compile(
    r"^\w+ (was (slain|shot|killed|blown|fireballed|pummeled|squashed|impaled|"
    r"skewered|stung|poked|obliterated|doomed)|died|drowned|burned|blew up|"
    r"hit the ground|fell |froze|starved|suffocated|tried to swim|walked into|"
    r"withered|went up in flames|discovered the floor|got finished|"
    r"didn't want to live|was squished|experienced kinetic|left the confines)")

def monitor():
    fails, down = 0, False
    while True:
        try:
            socket.create_connection((HOST, PORT), timeout=5).close()
            fails = 0
            if down:
                down = False
                post("🟢 Server Reachable Again", "The server is responding once more.", GREEN)
        except OSError:
            fails += 1
            if fails == 3 and not down and not expected_stop:
                down = True
                post("🚨 Server Not Responding", "No response for ~90 seconds. It may have crashed.", RED, footer=False)
        time.sleep(30)

threading.Thread(target=monitor, daemon=True).start()
p = subprocess.Popen(["tail", "-F", "-n0", LOG], stdout=subprocess.PIPE, text=True)
post("🤖 Notifier Online", "Watching the server for activity.", GREY, footer=False)

for line in p.stdout:
    m = MSG.search(line)
    if not m: continue
    msg = m.group(1).strip().removeprefix("System chat: ")
    if msg.startswith(("<", "[")): continue

    if "Done (" in msg and "For help" in msg:
        online.clear(); expected_stop = False
        post("✅ Server Online", "Ready for players. Come on in!", GREEN, footer=False)
    elif msg.startswith("Stopping server"):
        expected_stop = True; online.clear()
        post("⛔ Server Stopping", "Shutting down or restarting.", ORANGE, footer=False)
    elif (j := JOINLEAVE.match(msg)):
        name, act = j.groups()
        if act == "joined":
            online.add(name)
            post("➡️ Player Joined", f"**{name}** joined the server", GREEN, thumb=head(name))
        else:
            online.discard(name)
            post("⬅️ Player Left", f"**{name}** left the server", GREY, thumb=head(name))
    elif (a := ADV.match(msg)):
        post("🏆 Advancement Made!", f"**{a.group(1)}** earned **{a.group(2)}**",
             GOLD, thumb=head(a.group(1)))
    elif msg.split(" ")[0] in online and DEATH.match(msg):
        name = msg.split(" ")[0]
        post("💀 Wasted", msg.replace(name, f"**{name}**", 1), DARKRED, thumb=head(name))
