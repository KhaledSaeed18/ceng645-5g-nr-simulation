#!/usr/bin/env bash
# Watch a run in the graphical runtime (Qtenv), with clearer drawings of the nodes.
#
#   ./qtenv.sh                       Baseline, run 0
#   ./qtenv.sh V2B_Scheduler 10      any configuration and run number
#
# Needs OMNeT++, INET and Simu5G on the PATH, like run.sh. Results go to a temporary folder,
# so the results of run.sh stay untouched.
set -euo pipefail
cd "$(dirname "$0")"

: "${SIMU5G_ROOT:?Simu5G is not on the PATH. Source the frameworks env.sh first.}"
DRAWINGS=../build/drawings
if [ ! -d "$DRAWINGS" ] || [ redraw_nodes.py -nt "$DRAWINGS" ]; then
    python3 redraw_nodes.py
fi

exec opp_run -l "$SIMU5G_ROOT/src/simu5g" -n ".:$DRAWINGS/simu5g:$DRAWINGS/inet" \
    -u "${UI:-Qtenv}" -c "${1:-Baseline}" -r "${2:-0}" \
    --result-dir="${RESULT_DIR:-/tmp/ceng645-qtenv}" "${@:3}"
