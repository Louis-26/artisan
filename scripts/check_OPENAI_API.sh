# Check whether the OpenAI key in .artisan/credentials.env can make requests again.
# Sends one tiny text request (costs well under $0.01). Run from the project root.
KEY=${OPENAI_API_KEY:-$(grep -E '^OPENAI_API_KEY=' .artisan/credentials.env | cut -d= -f2- | tr -d '"'"'"' ')}
[ -z "$KEY" ] && { echo "No OPENAI_API_KEY found"; exit 1; }
echo "Testing key sk-...${KEY: -4}"

RESP=$(curl -sS -w '\n%{http_code}' https://api.openai.com/v1/responses \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d '{"model": "gpt-6.1-sol", "input": "Reply with OK", "max_output_tokens": 16}')
CODE=$(tail -n1 <<< "$RESP"); BODY=$(sed '$d' <<< "$RESP")

if [ "$CODE" = 200 ]; then
  echo "READY (HTTP 200)"
else
  echo "NOT READY (HTTP $CODE): $(grep -o '"code": *"[^"]*"' <<< "$BODY" | head -1)"
  grep -o '"message": *"[^"]*"' <<< "$BODY" | head -1
fi