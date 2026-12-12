#!/usr/bin/env bash
# Wait for the live arm to finish, sync the catalog, then run the remaining queue.
#
# Written as one script because both naive orders fail: sync refuses while an arm runs (correctly), and
# a queue started before the sync runs every arm on a stale catalog.
set -uo pipefail
cd /c/Users/Admin/dev/ctt-repo || exit 1

count_arms() {
  # @() so an empty result prints 0 instead of nothing. A blank count was read as "still busy" by the
  # first version of this script, which then waited forever on a machine with no arm running at all.
  local n
  n=$(powershell -NoProfile -Command \
    "@(Get-CimInstance Win32_Process | Where-Object {\$_.Name -like 'python*' -and \$_.CommandLine -like '*run_arm.py*'}).Count")
  n=$(printf '%s' "$n" | tr -d '\r\n ')
  printf '%s' "${n:-0}"
}

echo "$(date +%H:%M:%S) waiting for live arm to clear"
for _ in $(seq 1 240); do
  n=$(count_arms)
  if [ "$n" = "0" ]; then
    echo "$(date +%H:%M:%S) clear"
    break
  fi
  echo "  $(date +%H:%M:%S) $n live"
  sleep 60
done

echo "$(date +%H:%M:%S) syncing catalog"
python scripts/sync_catalog.py || { echo "SYNC FAILED"; exit 2; }

echo "$(date +%H:%M:%S) starting queue"
python scripts/run_queue.py --round 534 --file queue-r534.txt
echo "$(date +%H:%M:%S) CHAIN DONE rc=$?"
