#!/bin/bash
# Run the simulations of Fig. 6 and 7 (two sliders, three environments) and compare them with the paper.
#   default       a part of the 243 scenarios of every case (SELECT)
#   FULL=1        all 1458 scenarios
#   JOBS=3        cases at the same time
#   PYBULLET=stock  the unpatched PyBullet 3.2.6 of pip instead of the authors' version
#   SIM_ARGS      more options for run_sim.py, e.g. "--surface-mu 0.5" or "--stiffness 1e5 --damping 1e3"
#   FORCE_PUSH_OUT  directory for the results (default: a temporary one)
#   PAPER_CURVES    another file with curves of the paper (see evaluate.py)
set -eo pipefail
cd "$(dirname "$0")"
# shellcheck disable=SC1091
source /home/pusher/catkin_ws/devel/setup.bash
if [ "${PYBULLET:-patched}" != stock ]; then export PYTHONPATH=/opt/pybullet_patched:$PYTHONPATH; fi

out=${FORCE_PUSH_OUT:-$(mktemp -d)}
select=${SELECT:-1,02,02,02,02}
if [ "${FULL:-0}" = 1 ]; then select=012,012,012,012,012; fi
echo "[demo] results in $out, scenarios $select, load $(cut -d' ' -f1-3 /proc/loadavg)"

run_case() {
    # shellcheck disable=SC2086
    python3 run_sim.py --slider "$1" --environment "$2" --out "$out" --select "$select" $SIM_ARGS \
        > "$out/$1_$2.log" 2> "$out/$1_$2.err" || echo "[demo] $1 $2 ended with an error"
    grep '^\[' "$out/$1_$2.log" || tail -n 5 "$out/$1_$2.err"
}
export -f run_case
export out select SIM_ARGS=${SIM_ARGS:-}

printf '%s\n' "circle straight" "box straight" "circle corner" "box corner" "circle corridor" "box corridor" \
    | xargs -P "${JOBS:-3}" -L 1 bash -c 'run_case "$0" "$1"'
echo "[demo] simulations finished after $SECONDS s, load $(cut -d' ' -f1-3 /proc/loadavg)"
if [ -n "$SIM_ARGS" ]; then echo "[demo] settings changed ($SIM_ARGS): the comparison with Fig. 6 to 9 is for information"; fi
python3 evaluate.py "$out"
