import subprocess
import os

from time import sleep
import argparse

'''
Run all benchmarks.
To complile the code: 
    nvcc -O2 -o cpu-gpu-bw-pageable-no-mem-ctrl.o cpu-gpu-bw-pageable-no-mem-ctrl.cpp -lnuma
'''

NUMA_NODES = 3

parser = argparse.ArgumentParser(description='Run CPU-GPU bandwidth benchmarks.')
parser.add_argument('--run', action='store_true', help='Actually run the benchmarks')
args = parser.parse_args()

RUN = args.run
PLOT = True

def exec_cmd(cmd):
    print(cmd)
    if not RUN:
        return

    res = subprocess.run(cmd,
                         stderr=subprocess.STDOUT,
                         shell=True,
                         check=True)
    if res.stdout != '':
        print('stdout:', res.stdout)

    if res.stderr:
        print('stderr:', res.stderr)



PAGABLE_BIN = './cpu-gpu-bw-pageable-no-mem-ctrl.o'
PAGABLE_RESULTS_DIR = 'results-cpu-gpu-bw-pageable-numactl'
PAGABLE_RESULTS_PREFIX = 'cpu-gpu-bw-pageable-node-{}.txt'

for cur_numa_node in range(NUMA_NODES):
    fname = PAGABLE_RESULTS_PREFIX.format(cur_numa_node)
    fpath = os.path.join(PAGABLE_RESULTS_DIR, fname)
    cmd = f"numactl -m {cur_numa_node} {PAGABLE_BIN} >> {fpath}"
    exec_cmd(cmd)
    sleep(5)



