#!/usr/bin/env bash
# Run the experiments in batch mode (Cmdenv), all replications in parallel.
#
#   ./run.sh                          every experiment: Baseline, V1_UserLoad, V2B_Scheduler
#   ./run.sh V1_UserLoad              one experiment
#   JOBS=4 ./run.sh                   limit parallel runs (default: one per core, capped by memory)
#
# Needs OMNeT++, INET and Simu5G on the PATH (source the frameworks' env.sh first).
# Results go to simulation/results/<config>/; earlier results of that config are replaced.
set -euo pipefail
cd "$(dirname "$0")"

: "${SIMU5G_ROOT:?Simu5G is not on the PATH. Source the frameworks env.sh first.}"
NED_PATH=".:$SIMU5G_ROOT/simulations"

if [ -z "${JOBS:-}" ]; then
    mem_gb=$(awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo)
    by_mem=$(( mem_gb * 10 / 6 ))            # about 0.6 GB per run at N = 30
    JOBS=$(nproc)
    [ "$by_mem" -ge 1 ] && [ "$JOBS" -gt "$by_mem" ] && JOBS=$by_mem
fi

configs=("$@")
[ ${#configs[@]} -eq 0 ] && configs=(Baseline V1_UserLoad V2B_Scheduler)

start=$(date +%s)
for cfg in "${configs[@]}"; do
    runs=$(simu5g -u Cmdenv -n "$NED_PATH" -c "$cfg" -q numruns 2>/dev/null | sed -n 's/^Number of runs: //p')
    echo "== $cfg: ${runs:-?} runs, $JOBS in parallel"
    rm -rf "results/$cfg"
    opp_runall -j"$JOBS" simu5g -u Cmdenv -n "$NED_PATH" -c "$cfg"
done
echo "== done in $(( ($(date +%s) - start) / 60 )) min; results in simulation/results/"
