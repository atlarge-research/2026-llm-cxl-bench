import subprocess
import os

from time import sleep
import argparse

'''
Run all benchmarks.
To complile the code: 
    nvcc -O2 -o cpu-gpu-bw-numa-alloc.o cpu-gpu-bw-numa-alloc.cpp -lnuma
    nvcc -O2 -o cpu-gpu-bw-pinned.o cpu-gpu-bw-pinned.cpp -lnuma
    nvcc -O2 -o cpu-gpu-bw-numactl.o cpu-gpu-bw-numactl.cpp -lnuma
'''

NUM_REP = 10
MIN_SHIFT= 12
MAX_SHIFT = 32
WARMUP = 3


parser = argparse.ArgumentParser(description='Run CPU-GPU bandwidth benchmarks.')
parser.add_argument('--run', action='store_true', default=False, help='Actually run the benchmarks')
parser.add_argument('--debug', action='store_true', default=False, help='Run with debug setting')
args = parser.parse_args()

RUN = args.run

if args.debug:
    NUM_REP = 1
    MIN_SHIFT = 15
    MAX_SHIFT = 30
    WARMUP = 1

def exec_cmd(cmd):
    print(cmd)
    if not RUN:
        return

    res = subprocess.run(cmd,
                         stderr=subprocess.STDOUT,
                         shell=True,
                         check=True)


ALL_DIR_PREFIX = 'results-cpu-gpu-bw'
NUMA_ALLOC_BIN = './cpu-gpu-bw-numa-alloc.o'
PINNED_BIN = './cpu-gpu-bw-pinned.o'
NUMACTL_BIN = './cpu-gpu-bw-numactl.o'
NUMA_ALLOC_RESULTS_DIR = 'pagable-memory-numa-alloc'
PINNED_RESULTS_DIR = 'pinned-memory'
NUMACTL_RESULTS_DIR = 'pagable-memory-numactl'
NUMA_ALLOC_RESULTS_FNAME = 'cpu-gpu-bw-numa-alloc.txt'
PINNED_RESULTS_PREFIX = 'cpu-gpu-bw-pinned-node-'
NUMACTL_RESULTS_PREFIX = 'cpu-gpu-bw-numactl-node-'

args = f'--iter {NUM_REP} --min_shift {MIN_SHIFT} --max_shift {MAX_SHIFT} --warmup {WARMUP}'

for cur_cpu_node in [0, 1]:
    cur_all_dir = ALL_DIR_PREFIX + f'-cpu-node-{cur_cpu_node}'
    # numa alloc
    cur_results_path = os.path.join(cur_all_dir, NUMA_ALLOC_RESULTS_DIR)
    if os.path.exists(cur_results_path):
        print(f'{cur_results_path} exists, stopping...')
        print('Remove the existing results directory to run this experiment')
        raise Exception('Result directory already exists')

    os.makedirs(cur_results_path)

    cmd = f"numactl -N {cur_cpu_node} {NUMA_ALLOC_BIN} {args} >> {os.path.join(cur_results_path, NUMA_ALLOC_RESULTS_FNAME)}"
    exec_cmd(cmd)
    sleep(5)

    # Pinned memory
    cur_results_path = os.path.join(cur_all_dir, PINNED_RESULTS_DIR)
    if os.path.exists(cur_results_path):
        print(f'{cur_results_path} exists, stopping...')
        print('Remove the existing results directory to run this experiment')
        raise Exception('Result directory already exists')

    os.makedirs(cur_results_path)
    for cur_numa_node in range(3):
        fname = f"{PINNED_RESULTS_PREFIX}{cur_numa_node}.txt"
        cmd = f"numactl -N {cur_cpu_node} -m {cur_numa_node} {PINNED_BIN} {args} >> {os.path.join(cur_results_path, fname)}"
        exec_cmd(cmd)
        sleep(5)

    # numactl
    cur_results_path = os.path.join(cur_all_dir, NUMACTL_RESULTS_DIR)
    if os.path.exists(cur_results_path):
        print(f'{cur_results_path} exists, stopping...')
        print('Remove the existing results directory to run this experiment')
        raise Exception('Result directory already exists')

    os.makedirs(cur_results_path)

    for cur_numa_node in range(3):
        fname = f"{NUMACTL_RESULTS_PREFIX}{cur_numa_node}.txt"
        cmd = f"numactl -N {cur_cpu_node} -m {cur_numa_node} {NUMACTL_BIN} {args} >> {os.path.join(cur_results_path, fname)}"
        exec_cmd(cmd)
        sleep(5)