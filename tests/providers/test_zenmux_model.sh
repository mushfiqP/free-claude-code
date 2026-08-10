#!/bin/bash
# ZenMux live model test using OpenAI-compatible endpoint
# Usage: ./test_zenmux_model.sh <model> <prompt> <output_file>

MODEL="$1"
PROMPT="$2"
OUTPUT_FILE="$3"

API_KEY="${ZENMUX_API_KEY:-}"

if [ -z "$API_KEY" ]; then
  echo '{"status":"FAIL","model":"'"$MODEL"'","error":"ZENMUX_API_KEY not set","output":""}' > "$OUTPUT_FILE"
  exit 1
fi

START_TIME=$(python3 -c 'import time; print(int(time.time() * 1000000000))')

RESPONSE=$(curl -s -w "\n%{http_code}" "https://zenmux.ai/api/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $API_KEY" \
  -d '{
    "model": "'"$MODEL"'",
    "messages": [{"role": "user", "content": '"$(echo "$PROMPT" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')"'}],
    "stream": false,
    "max_tokens": 8192
  }' 2>&1)

END_TIME=$(python3 -c 'import time; print(int(time.time() * 1000000000))')
ELAPSED_MS=$(( (END_TIME - START_TIME) / 1000000 ))

HTTP_CODE=$(echo "$RESPONSE" | tail -1)
BODY=$(echo "$RESPONSE" | sed '$d')

# Extract content or error
if [ "$HTTP_CODE" = "200" ]; then
  CONTENT=$(echo "$BODY" | python3 -c "
import json,sys
try:
    d = json.load(sys.stdin)
    content = d['choices'][0]['message']['content']
    print(content)
except Exception as e:
    print(f'PARSE_ERROR: {e}')
")
  # Extract usage
  USAGE=$(echo "$BODY" | python3 -c "
import json,sys
try:
    d = json.load(sys.stdin)
    u = d.get('usage', {})
    print(json.dumps(u))
except:
    print('{}')
")
  echo '{"status":"PASS","model":"'"$MODEL"'","http_code":'"$HTTP_CODE"',"elapsed_ms":'"$ELAPSED_MS"',"output":'"$(echo "$CONTENT" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')"',"usage":'"$USAGE"'}' > "$OUTPUT_FILE"
else
  ERROR_MSG=$(echo "$BODY" | python3 -c "
import json,sys
try:
    d = json.load(sys.stdin)
    err = d.get('error', {})
    if isinstance(err, dict):
        print(err.get('message', str(d)))
    else:
        print(str(d))
except:
    print(sys.stdin.read()[:500])
")
  echo '{"status":"FAIL","model":"'"$MODEL"'","http_code":'"$HTTP_CODE"',"elapsed_ms":'"$ELAPSED_MS"',"output":"","error":'"$(echo "$ERROR_MSG" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')"'}' > "$OUTPUT_FILE"
fi
