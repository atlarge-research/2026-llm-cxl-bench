
import argparse
import subprocess
import time
import os
import psutil # this need to be installed

BIN_BENCH = './cpu-gpu-bw-numa-alloc.o'
BIN_UPERF = '/opt/AMDuProf_4.2-850/bin/AMDuProfPcm'
SIZES = [24, 30] # power of 2, 16 MiB and 1 GiB
NUM_NODES = 3
SLEEP_TIME = 5
DIRECTION = ['h2d', 'd2h']
RESULT_DIR = 'results-profile-numa-alloc'
BENCH_RESULT_DIR = os.path.join(RESULT_DIR, 'bench')
PERF_RESULT_DIR = os.path.join(RESULT_DIR, 'perf')
BENCH_RESULT_PATTERN = 'numa-alloc-cpu-{}-mem-{}-dir-{}-size-{}.csv'
PERF_RESULT_PATTERN = 'numa-alloc-cpu-{}-mem-{}-dir-{}-size-{}-metric-{}.csv'

# uPERF arugments
UPERF_RUN_TIME = 50  # seconds

# we can only capture a single event at a time
metrics =  ['memory', 'dma', 'xgmi', 'pcie', 'l3']

parser = argparse.ArgumentParser()
parser.add_argument('--run', action='store_true', default = False, help='Actually run the benchmarks')
args = parser.parse_args()
RUN = args.run

# Compile file: nvcc -O2 -o cpu-gpu-bw-numa-alloc.o cpu-gpu-bw-numa-alloc.cpp -lnuma
def bytes_to_human_readable(size_in_bytes):
    # Define the units and their corresponding sizes
    units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']
    size = size_in_bytes
    unit_index = 0

    # Loop to find the appropriate unit
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1

    # Return the formatted string
    return f"{size:.2f} {units[unit_index]}"

def exec_cmd(cmd):
    print(cmd)
    if not RUN:
        return

    res = subprocess.run(cmd,
                         stderr=subprocess.STDOUT,
                         shell=True,
                         check=True)

def exec_cmd_background(cmd):
    print(cmd)
    if not RUN:
        return
    
    p = subprocess.Popen(
        cmd,
        #stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=True)
    return p

def kill_process_and_children(pid):
    try:
        parent = psutil.Process(pid)
        children = parent.children(recursive=True)
        for child in children:
            child.kill()
        parent.kill()
    except psutil.NoSuchProcess:
        pass
    
    time.sleep(1)
    status = True
    while status:
        status = False
        try:
            status = status or (parent.status() == 'running')
        except:
            pass
        for child in children:
            try:
                status = status or (child.status() == 'running')
            except:
                pass


# Create result directories if they do not exist
os.makedirs(BENCH_RESULT_DIR, exist_ok=True)
os.makedirs(PERF_RESULT_DIR, exist_ok=True)


print("Experiment started at:", time.strftime("%Y-%m-%d %H:%M:%S"))
for cur_cpu_node in [0, 1]:
    for cur_numa in range(NUM_NODES):
        for cur_dir in DIRECTION:
            for cur_size in SIZES:
                # start the background process
                bench_fname = BENCH_RESULT_PATTERN.format(cur_cpu_node, cur_numa, cur_dir, cur_size)
                bench_fname = os.path.join(BENCH_RESULT_DIR, bench_fname)
                bench_cmd = f'numactl -N {cur_cpu_node} {BIN_BENCH} --iter 1000000 --numa {cur_numa} --direction {cur_dir} --size {cur_size} > {bench_fname}'
                process = exec_cmd_background(bench_cmd)
                time.sleep(SLEEP_TIME)
                for cur_metric in metrics:
                    uperf_result = PERF_RESULT_PATTERN.format(cur_cpu_node, cur_numa, cur_dir, cur_size, cur_metric)
                    uperf_result = os.path.join(PERF_RESULT_DIR, uperf_result)
                    uperf_cmd = f'{BIN_UPERF} -m {cur_metric} -a -d {UPERF_RUN_TIME} -s -r -o {uperf_result}'
                    exec_cmd(uperf_cmd)
            
                assert process.poll() is None # make sure that our process is still running
                kill_process_and_children(process.pid)
                # print("Current processes is terminated, execute next command")
print("Experiment ended at:", time.strftime("%Y-%m-%d %H:%M:%S"))