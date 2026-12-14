#!/bin/sh
curl -s -H "Content-Type: application/json" -d "{
  \"username\": \"Mahesh Babu\",
  \"embeds\": [{
    \"title\": \"💾 Backup Completed\",
    \"description\": \"World safely stored on Google Drive.\",
    \"color\": 3447003,
    \"timestamp\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",
    \"footer\": {\"text\": \"Next backup in ~6h\"}
  }]
}" "$DISCORD_WEBHOOK"
