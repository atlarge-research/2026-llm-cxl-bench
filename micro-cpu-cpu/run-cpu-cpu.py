import os.path
import subprocess
import argparse

bin = 'cpu-cpu.o'
result_dir = 'cpu-cpu-bw'
result_file_template = 'cpu-cpu-bw-src-{}-dst-{}-core-{}-{}.txt'
mem_config = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2)]
cores = [10, 106]

RUN=True
DEBUG=False

def parse_args():
    parser = argparse.ArgumentParser(description='Run CPU to CPU bandwidth tests.')
    parser.add_argument('--run', action='store_true', help='Flag to actually run the commands')
    parser.add_argument('--debug', action='store_true', help='Flag to enable debug mode')
    return parser.parse_args()

args = parse_args()
RUN = args.run
DEBUG = args.debug

def exec_cmd(cmd):
    print(cmd)
    if not RUN:
        return

    res = subprocess.run(cmd,
                         stderr=subprocess.STDOUT,
                         shell=True,
                         check=True)

if RUN:
    # Not clean cache
    cur_result_dir = os.path.join(result_dir, 'no-clean-cache')
    if os.path.exists(cur_result_dir):
        print(f'{cur_result_dir} exists, stopping...')
        print('Remove the existing results directory to run this experiment')
        raise Exception('Result directory already exists')
    os.mkdir(cur_result_dir)
    
    for cur_core in cores:
        for cur_src, cur_dst in mem_config:
            out_file = result_file_template.format(cur_src, cur_dst, cur_core, 'no-clean-cache')
            out_file = os.path.join(cur_result_dir, out_file)
            numactl_prefix = f'numactl -C {cur_core}'
            cmd = f'{numactl_prefix} ./{bin} --src {cur_src} --dst {cur_dst} > {out_file}'
            exec_cmd(cmd)

    # Clear cache
    cur_result_dir = os.path.join(result_dir, 'clean-cache')
    if os.path.exists(cur_result_dir):
        print(f'{cur_result_dir} exists, stopping...')
        print('Remove the existing results directory to run this experiment')
        raise Exception('Result directory already exists')
    os.mkdir(cur_result_dir)

    for cur_core in cores:
        for cur_src, cur_dst in mem_config:
            out_file = result_file_template.format(cur_src, cur_dst, cur_core, 'clean-cache')
            out_file = os.path.join(cur_result_dir, out_file)
            numactl_prefix = f'numactl -C {cur_core}'
            cmd = f'{numactl_prefix} ./{bin} --src {cur_src} --dst {cur_dst} --clean-cache > {out_file}'
            exec_cmd(cmd)
