#!/bin/sh

URL="http://localhost:8080/api/ride/finish_ride"
USER_URL_BASE="http://localhost:8080/api/user"

REQUEST_INTERVAL=0.5
WORK_TIME=300
PAUSE_TIME=60

TOKEN="eyJhbGciOiJSUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICJ6UndTSzRZU3NjT2tyWVNGaXkzNzJsM1hySlp1SUFLWXdlSXZmTEViYXlNIn0.eyJleHAiOjE3Njg3Njg4MDgsImlhdCI6MTc2ODc2MTYwOCwianRpIjoiMmE5MjdlMzItZGM1MC00YTNjLWI5NmMtZWUyODM4NDkwMTU5IiwiaXNzIjoiaHR0cDovL2xvY2FsaG9zdDo4MDgxL3JlYWxtcy9iaWtlLXJlYWxtIiwiYXVkIjoiYWNjb3VudCIsInN1YiI6ImIyN2QxZTY1LTgwNTAtNGYyZS04NDcwLThhZDUzNjNkM2EzOCIsInR5cCI6IkJlYXJlciIsImF6cCI6ImJpa2UtYmFja2VuZCIsImFjciI6IjEiLCJyZWFsbV9hY2Nlc3MiOnsicm9sZXMiOlsib2ZmbGluZV9hY2Nlc3MiLCJkZWZhdWx0LXJvbGVzLWJpa2UtcmVhbG0iLCJ1bWFfYXV0aG9yaXphdGlvbiJdfSwicmVzb3VyY2VfYWNjZXNzIjp7ImFjY291bnQiOnsicm9sZXMiOlsibWFuYWdlLWFjY291bnQiLCJtYW5hZ2UtYWNjb3VudC1saW5rcyIsInZpZXctcHJvZmlsZSJdfX0sInNjb3BlIjoiZW1haWwgcmlkZTp3cml0ZSBwcm9maWxlIiwiY2xpZW50SG9zdCI6IjE3Mi4yMC4wLjEiLCJlbWFpbF92ZXJpZmllZCI6ZmFsc2UsInByZWZlcnJlZF91c2VybmFtZSI6InNlcnZpY2UtYWNjb3VudC1iaWtlLWJhY2tlbmQiLCJjbGllbnRBZGRyZXNzIjoiMTcyLjIwLjAuMSIsImNsaWVudF9pZCI6ImJpa2UtYmFja2VuZCJ9.KIZXio19BZt9p7jdxK_wQf_YVq3mIH0OgGxOpKO56lfSN-Yt2LqoVL17Wr2w9H0TG6XCu_fhiO9WKJiQwaRWSVzXVRLKnlVRgCG6ZHq-P48mZ7ztupa9m2xdicEK3GfPdLoXY-1HSRS40gwBePR4V-kttUkPKR2miE1t-R2PJIkgBXtDCjHKpf_nA4caPfyvegsikqjgouUoEfOCfpoN2THQGiri-4DlomblRc6bEIBDnbHmdSNIP859w1z1OUS4HO53HKJC22IDvMZMUaq6gWsggEV-Lzodzb9b1JbQglTEIVzFpGLpzbKB3azM4nwEinUxdS6CWJgFvv2LeZvkaQ"
AUTH_HEADER="Authorization: Bearer ${TOKEN}"

CYCLE=1

while true; do
  echo "=============================================="
  echo "🚀 CYCLE $CYCLE | LOAD START | $(date '+%Y-%m-%d %H:%M:%S')"
  echo "=============================================="

  START_TIME=$(date +%s)

  while true; do
    NOW=$(date +%s)
    ELAPSED=$((NOW - START_TIME))

    if [ "$ELAPSED" -ge "$WORK_TIME" ]; then
      break
    fi

    TIMESTAMP=$(date '+%H:%M:%S')
    R=$((RANDOM % 10))

    if [ "$R" -lt 8 ]; then
      # ===== 80% finish_ride =====
      RID="load_${CYCLE}_$ELAPSED"

      curl -s -o /dev/null \
        -H "$AUTH_HEADER" \
        -H "Content-Type: application/json" \
        -d "{\"ride_id\":\"$RID\",\"user_id\":1,\"distance_km\":10,\"simulate_error\":false}" \
        -w "[$TIMESTAMP] status=%{http_code} time=%{time_total}s\n" \
        "$URL"

    else
      # ===== 20% user =====
      USER_ID=$(( (RANDOM % 1000) + 1 ))

      curl -s -o /dev/null \
        -H "$AUTH_HEADER" \
        -w "[$TIMESTAMP] USER id=${USER_ID} status=%{http_code} time=%{time_total}s\n" \
        "${USER_URL_BASE}/${USER_ID}"
    fi

    sleep "$REQUEST_INTERVAL"
  done

  echo "----------------------------------------------"
  echo "⏸ CYCLE $CYCLE | PAUSE 1 MIN | $(date '+%Y-%m-%d %H:%M:%S')"
  echo "----------------------------------------------"

  sleep "$PAUSE_TIME"
  CYCLE=$((CYCLE + 1))
done
