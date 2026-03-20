import argparse
import subprocess
import time


CPU_NODE = [0, 1]
MEMORY_NODE = [0, 1, 2]
PYTHON3_BIN = '/home/zren9/anaconda3/envs/vllm/bin/python3'
PYTHON_SCRIPT = './store-single-tensor-seq.py'
RESULT_DIR = './results-store-single-tensor-seq'
RESULT_FILE_NAME = 'store-single-tensor-seq-cpu-{}-memory-{}'

parser = argparse.ArgumentParser()
parser.add_argument('--run', default=False, action='store_true', help='If run the script')
parser.add_argument('--debug', default=False, action='store_true', help='Debug parameters')
args = parser.parse_args()

RUN = args.run

def exec_cmd(cmd):
    print(cmd)
    if not RUN:
        return

    res = subprocess.run(cmd,
                         stderr=subprocess.STDOUT,
                         shell=True,
                         check=True)

if args.run:
    for cur_cpu_node in CPU_NODE:
        for cur_memory_node in MEMORY_NODE:
            result_file_name = RESULT_FILE_NAME.format(cur_cpu_node, cur_memory_node)
            numactl_cmd = f'numactl -N {cur_cpu_node} -m {cur_memory_node}'
            cmd = f'{numactl_cmd} {PYTHON3_BIN} {PYTHON_SCRIPT} --run --result_file {result_file_name} --result_dir {RESULT_DIR}'
            if args.debug:
                cmd += ' --debug'
            exec_cmd(cmd)
            time.sleep(3)
