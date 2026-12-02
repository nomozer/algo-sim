#!/bin/sh
# Inside the container: start uvicorn, run two Model-1 requests, SIGTERM uvicorn, then list surviving llama-server
# processes (evaluation tooling for the shutdown-leak diagnosis).
cd /app
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > /tmp/s.log 2>&1 &
U=$!
sleep 8
python /harness/one_slm_request.py
list() { for p in /proc/[0-9]*; do c=$(tr '\0' ' ' < "$p/cmdline" 2>/dev/null); case "$c" in *llama-server*) [ "$(cat $p/comm 2>/dev/null)" = llama-server ] && echo "$1 llama pid ${p#/proc/} ppid $(awk '/PPid/{print $2}' "$p/status")";; *uvicorn*) echo "$1 uvicorn pid ${p#/proc/}";; esac; done; }
list BEFORE
kill -TERM "$U"
sleep 12
list AFTER
echo "--- server log tail"
tail -12 /tmp/s.log
