#!/usr/bin/env bash
# Start one logging segment for the station in /etc/pyroeye/station.env.
# Every start writes a new file, so a restart after a power cut begins a new segment (protocol step 9).
set -euo pipefail
source /etc/pyroeye/station.env
python3 /opt/pyroeye/software/clockcheck.py   # exit 1 while the clock reads before 2026: systemd retries
mkdir -p /var/lib/pyroeye
FILE="/var/lib/pyroeye/${KILN}-${BATCH}-$(date -u +%Y%m%dT%H%M%SZ).jsonl"
echo "Logging to $FILE"
exec /opt/pyroeye/venv/bin/python /opt/pyroeye/software/logger.py record "$FILE" \
  --kiln "$KILN" --batch "$BATCH" --interval "$INTERVAL" --raw "$RAW" --zero "$ZERO" --span "$SPAN"
