#!/usr/bin/env bash
set -euo pipefail

QNX_SSH_HOST="${QNX_SSH_HOST:-127.0.0.1}"
QNX_SSH_PORT="${QNX_SSH_PORT:-2222}"
QNX_USER="${QNX_USER:-qnxuser}"
QNX_PASS="${QNX_PASS:-qnxuser}"
REMOTE_BIN_DIR="${REMOTE_BIN_DIR:-/tmp/rov}"
LOCAL_BIN_DIR="${LOCAL_BIN_DIR:-build/qnx/gcc_ntox86_64}"
OUT_DIR="${OUT_DIR:-build/qnx_bench}"

mkdir -p "$OUT_DIR"

run_remote() {
    sshpass -p "$QNX_PASS" ssh \
        -o StrictHostKeyChecking=no \
        -o UserKnownHostsFile=/dev/null \
        -p "$QNX_SSH_PORT" \
        "${QNX_USER}@${QNX_SSH_HOST}" "$1"
}

run_remote "mkdir -p ${REMOTE_BIN_DIR}"
tar -cf - -C "${LOCAL_BIN_DIR}" dob_node ctrl_node alloc_node plant_sim supervisor \
    | run_remote "tar -xf - -C ${REMOTE_BIN_DIR} && chmod +x ${REMOTE_BIN_DIR}/*"

run_remote "
set -e
B='${REMOTE_BIN_DIR}'
echo qnxuser | sudo -S true
echo '=== R6_S1 ==='
sudo \$B/supervisor --bin-dir \$B --scenario s1 --rate-hz 200 --steps 2400 --prio 20 --stress 0
echo '=== R6_DEMO_A ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 200 --steps 2400 --prio 20 --stress 0
echo '=== R6_DEMO_B ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_b --rate-hz 200 --steps 2400 --prio 20 --stress 0
echo '=== WATCHDOG_KILL_ALLOC ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_c --rate-hz 200 --steps 2400 --prio 20 --fault-test --kill-delay-ms 3000 --kill-target alloc
echo '=== WATCHDOG_KILL_CTRL ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_c --rate-hz 200 --steps 2400 --prio 20 --fault-test --kill-delay-ms 3000 --kill-target ctrl
echo '=== R4_NOLOAD_FIFO ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 200 --steps 3000 --prio 20 --stress 0 --csv /tmp/r4_noload_fifo.csv
echo '=== R4_STRESS20_DEFAULT ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 200 --steps 3000 --prio 0 --stress 20 --csv /tmp/r4_stress20_default.csv
echo '=== R4_STRESS20_FIFO ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 200 --steps 3000 --prio 20 --stress 20 --csv /tmp/r4_stress20_fifo.csv
echo '=== R7_10HZ_NOLOAD ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 10 --steps 100 --prio 20 --stress 0
echo '=== R7_100HZ_NOLOAD ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 100 --steps 1000 --prio 20 --stress 0
echo '=== R7_500HZ_NOLOAD ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 500 --steps 3000 --prio 20 --stress 0
echo '=== R7_1000HZ_NOLOAD ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 1000 --steps 5000 --prio 20 --stress 0
echo '=== R7_100HZ_STRESS20 ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 100 --steps 1000 --prio 20 --stress 20
echo '=== R7_500HZ_STRESS20 ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 500 --steps 3000 --prio 20 --stress 20
echo '=== R7_1000HZ_STRESS20 ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_a --rate-hz 1000 --steps 5000 --prio 20 --stress 20
echo '=== DEMO_C_R5_FAULT ==='
sudo \$B/supervisor --bin-dir \$B --scenario demo_c --rate-hz 200 --steps 2400 --prio 20 --fault-test --kill-delay-ms 3000 --kill-target dob --csv /tmp/demo_c_fault.csv
" > "${OUT_DIR}/layer4_results.txt"

run_remote "tar -cf - -C /tmp r4_noload_fifo.csv r4_stress20_default.csv r4_stress20_fifo.csv demo_c_fault.csv" | tar -xf - -C "${OUT_DIR}"

echo "Layer 4 QNX benchmark suite completed: ${OUT_DIR}/layer4_results.txt"
