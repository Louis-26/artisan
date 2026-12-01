KEY=${ANTHROPIC_API_KEY:-$(grep -E '^ANTHROPIC_API_KEY=' .artisan/credentials.env | cut -d= -f2- | tr -d '"'"'"' ')}
MODEL=${MODEL:-claude-opus-5-5}
[ -z "$KEY" ] && { echo "No ANTHROPIC_API_KEY found"; exit 1; }
echo "Testing key sk-ant-...${KEY: -4} on $MODEL"

RESP=$(curl -sS -w '\n%{http_code}' https://api.anthropic.com/v1/messages \
  -H "x-api-key: $KEY" -H "anthropic-version: 2023-06-01" -H "content-type: application/json" \
  -d "{\"model\": \"$MODEL\", \"max_tokens\": 256, \"output_config\": {\"effort\": \"low\"},
       \"messages\": [{\"role\": \"user\", \"content\": \"Reply with OK\"}]}")
CODE=$(tail -n1 <<< "$RESP"); BODY=$(sed '$d' <<< "$RESP")

if [ "$CODE" = 200 ]; then
  echo "READY (HTTP 200): $(grep -o '"text": *"[^"]*"' <<< "$BODY" | head -1)"
else
  echo "NOT READY (HTTP $CODE): $(grep -o '"type": *"[a-z_]*error"' <<< "$BODY" | tail -1)"
  grep -o '"message": *"[^"]*"' <<< "$BODY" | head -1
fi