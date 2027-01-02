#!/bin/bash
# Stays on for about 5.5 hours, checks the plan every 3 minutes, then starts the next run itself.
LOOP_SECONDS=${LOOP_SECONDS:-19800}; TICK=${TICK:-180}; failed=0
if [ -z "$THREADS_TOKEN" ]; then echo 'THREADS_TOKEN is not set yet'; exit 1; fi
while python3 post.py --left; do
  git pull -q --rebase || echo 'pull failed, using the plan already here'
  out=$(timeout 900 python3 post.py 2>&1) || failed=1
  case "$out" in 'nothing due'|'already posted') ;; *) echo "$(TZ=Asia/Kuala_Lumpur date +'%d %b %H:%M') $out";; esac
  export GITHUB_EVENT_NAME=loop      # the token check is only for the first round
  [ $((SECONDS+TICK)) -ge $LOOP_SECONDS ] && break
  sleep $TICK
done
if python3 post.py --left; then gh workflow run post.yml --ref main && echo 'next run started' || failed=1; else echo 'plan finished'; fi
exit $failed
