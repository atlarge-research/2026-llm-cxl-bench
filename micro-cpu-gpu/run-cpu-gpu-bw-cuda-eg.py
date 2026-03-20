import argparse
import os
import subprocess
from pprint import pprint

CUDA_BANDWIDTH_TEST_BIN = '/home/zren9/cuda-samples/Samples/1_Utilities/bandwidthTest/bandwidthTest'

REP = 10
BUFFER_SIZE_START = 12
BUFFER_SIZE_END = 31
PAGEABLE_RESULTS_FNAME = 'cpu-gpu-bw-pageable-node-{}-size-{}.txt'
PINNED_RESULTS_FNAME = 'cpu-gpu-bw-pinned-node-{}-size-{}.txt'

parser = argparse.ArgumentParser(
    description='Run CPU-GPU bandwidth benchmarks.')
parser.add_argument('--run',
                    action='store_true',
                    default=False,
                    help='Actually run the benchmarks')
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

def human_readable_size(size, decimal_places=0):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if size < 1024.0:
            return f"{size:.{decimal_places}f}{unit}"
        size /= 1024.0
    return f"{size:.{decimal_places}f} PB"

for cur_cpu_node in [0, 1]:
    PAGEABLE_RESULTS_DIR = f'results-cpu-gpu-bw-cuda-eg-cpu-node-{cur_cpu_node}/pageable-memory'
    PINNED_RESULTS_DIR = f'results-cpu-gpu-bw-cuda-eg-cpu-node-{cur_cpu_node}/pinned-memory'
    os.makedirs(PAGEABLE_RESULTS_DIR, exist_ok=True)
    os.makedirs(PINNED_RESULTS_DIR, exist_ok=True)

    # ./bandwidthTest --mode=range --start=4096 --end=4096 --increment=1
    # Pagable memory
    for cur_numa_node in range(3):
        for size in [2**i for i in range(BUFFER_SIZE_START, BUFFER_SIZE_END)]:
            fname = PAGEABLE_RESULTS_FNAME.format(cur_numa_node,
                                                human_readable_size(size))
            fpath = os.path.join(PAGEABLE_RESULTS_DIR, fname)
            cmd = f"{CUDA_BANDWIDTH_TEST_BIN} --memory=pageable --mode=range --start={size} --end={size} --increment=1 >> {fpath}"
            cmd = f"numactl -N {cur_cpu_node} -m {cur_numa_node} {cmd}"
            for i in range(REP):
                exec_cmd(
                    f"echo '==========================ITERATION {i}==========================' >> {fpath}"
                )
                exec_cmd(cmd)
                exec_cmd("sleep 3")

    # Pinned memory
    for cur_numa_node in range(3):
        for size in [2**i for i in range(BUFFER_SIZE_START, BUFFER_SIZE_END)]:
            fname = PINNED_RESULTS_FNAME.format(cur_numa_node,
                                                human_readable_size(size))
            fpath = os.path.join(PINNED_RESULTS_DIR, fname)
            cmd = f"{CUDA_BANDWIDTH_TEST_BIN} --memory=pinned --mode=range --start={size} --end={size} --increment=1 >> {fpath}"
            cmd = f"numactl -N {cur_cpu_node} -m {cur_numa_node} {cmd}"
            for i in range(REP):
                exec_cmd(
                    f"echo '==========================ITERATION {i}==========================' >> {fpath}"
                )
                exec_cmd(cmd)
                exec_cmd("sleep 3")


