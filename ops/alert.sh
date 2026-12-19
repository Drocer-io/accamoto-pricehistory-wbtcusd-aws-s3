#!/usr/bin/env bash
set -euo pipefail

# The daily job itself tracks the three-consecutive-failure threshold in its
# Drocer checkpoint and panics only on that third failed run. This unit runs
# via OnFailure after that panic.
logger -t wbtc-ohlc-alert "WBTC/USD daily update failed; threshold reached"

if [[ -n "${WBTCO_ALERT_WEBHOOK:-}" ]]; then
  payload='{"text":"WBTC/USD daily OHLC update failed three consecutive runs; see the job checkpoint and systemd journal."}'
  curl -fsS -X POST -H 'Content-Type: application/json' --data "$payload" "$WBTCO_ALERT_WEBHOOK"
fi
