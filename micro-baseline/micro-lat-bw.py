import os.path
import time
import subprocess
import numpy as np

import argparse

'''
CAUTION:
This script only works with two NUMA nodes
The first core is for collecting the results, so the first core in each NUMA nodes should be skipped
The NUMA core mapping must be consistent with the NUMA_NODE_NUMBER
TODO: Figure out how the CXL looks like in the system later with the machine
'''

NUM_REP = 10
MLC_PATH = '/home/zren9/cxl-llm/mlc'
NUMA_NODE_NUMBER = [0, 1]
# NUMA_CORE_MAPPING = [(0, 95), (96, 191)]
NUM_CPUS = [1, 2, 4, 6, 8, 16, 32,
            64]  # we also want to findout what is the impact the number of CPU
CXL_NODE_NUMBER = 2
RESULT_DIR = 'results-lat-bw'
RESULT_PREFIX = 'micro-lat-bw'

RUN = False
PRINT_ONLY = False

parser = argparse.ArgumentParser()
parser.add_argument("--run", default=False, action="store_true")
parser.add_argument("--plot", default=False, action="store_true")
parser.add_argument("--plot-final", default=False, action="store_true")
conf = parser.parse_args()

RUN = conf.run
PLOT = conf.plot
PLOT_FINAL = conf.plot_final

if PLOT_FINAL:
    PLOT = True
    RESULT_DIR = 'results-lat-bw-disable-prefetcher'

def select_cpu_seq(numa_node_id, num_cpu):
    assert num_cpu in [1, 2, 4, 6, 8, 16, 32, 64]

    # Skip the first CPU, which is used for collecting the results
    numa_0_start = 1
    numa_1_start = 97

    if numa_node_id == 0:
        return f'{numa_0_start}-{numa_0_start+num_cpu-1}'
    elif numa_node_id == 1:
        return f'{numa_1_start}-{numa_1_start+num_cpu-1}'
    else:
        print("Invalid NUMA node ID")
        assert False

# I will just write the logic in the code
def select_cpu_strided(numa_node_id, num_cpu):
    assert num_cpu in [1, 2, 4, 6, 8, 16, 32, 64]

    numa_0_each_chip_start = [i * 8 for i in range(0, 12)]
    numa_1_each_chip_start = [i * 8 for i in range(12, 24)]

    cur_numa_start_id = None
    if numa_node_id == 0:
        cur_numa_start_id = numa_0_each_chip_start
    else:
        cur_numa_start_id = numa_1_each_chip_start

    cpu_list = []
    cur_num_cpu = 0
    cur_offset = 1
    while cur_num_cpu < num_cpu:
        for cur_chip in range(0, 12):
            if cur_num_cpu >= num_cpu:
                break
            cpu_list.append(cur_numa_start_id[cur_chip] + cur_offset)
            cur_num_cpu += 1
        cur_offset += 1

    return ','.join([str(i) for i in cpu_list])


def exec_cmd(cmd):
    print(cmd)
    if not RUN:
        return

    res = subprocess.run(cmd, stderr=subprocess.STDOUT, shell=True, check=True)


def parse_single_file_loaded_latency(path):
    f = open(path, "r")
    lines = f.readlines()
    f.close()

    latency = []
    bandwidth = []
    for line in lines:
        if line[0] != " ":
            # Skip prefix
            continue

        line = line.strip()
        line = line.split("\t")
        line = [x.strip() for x in line]
        latency.append(float(line[1]))
        bandwidth.append(float(line[2]))

    return latency, bandwidth


if not PLOT:
    if RUN:
        if os.path.exists(RESULT_DIR):
            print(f'{RESULT_DIR} exists, stopping...')
            print(
                'Remove the existing results directory to run this experiment')
            raise Exception('Result directory already exists')
        
        os.makedirs(RESULT_DIR)
    
    current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print('Experiment starts: ', current_time)
    for cur_cpu_logic, cur_select_cpu in zip(
        ['seq', 'strided'], [select_cpu_seq, select_cpu_strided]):
        os.makedirs(os.path.join(RESULT_DIR, cur_cpu_logic))
        for cur_num_cpu in NUM_CPUS:
            for cur_rep in range(NUM_REP):
                for cur_numa_node_id in range(2):
                    cur_numa_node = NUMA_NODE_NUMBER[cur_numa_node_id]

                    if cur_numa_node_id == 0:
                        local_statis_core = 0
                        remote_statis_core = 96
                    else:
                        local_statis_core = 96
                        remote_statis_core = 0
                    local_cpu_id = cur_select_cpu(cur_numa_node_id,
                                                  cur_num_cpu)
                    remote_cpu_id = cur_select_cpu(1 - cur_numa_node_id,
                                                   cur_num_cpu)
                    local_mem_argument = f"-j{cur_numa_node} -k{local_cpu_id} -c{local_statis_core}"
                    remote_mem_argument = f"-j{cur_numa_node} -k{remote_cpu_id} -c{remote_statis_core}"
                    cxl_mem_argument = f"-j{CXL_NODE_NUMBER} -k{local_cpu_id} -c{local_statis_core}"

                    local_mem_fname = f"{RESULT_PREFIX}-{cur_cpu_logic}-numcpu-{cur_num_cpu}-local-mem-{cur_numa_node}-id-{cur_rep}.txt"
                    remote_mem_fname = f"{RESULT_PREFIX}-{cur_cpu_logic}-numcpu-{cur_num_cpu}-remote-mem-{cur_numa_node}-id-{cur_rep}.txt"
                    cxl_mem_fname = f"{RESULT_PREFIX}-{cur_cpu_logic}-numcpu-{cur_num_cpu}-cxl-mem-{cur_numa_node}-id-{cur_rep}.txt"
                    local_mem_path = os.path.join(RESULT_DIR, cur_cpu_logic,
                                                  local_mem_fname)
                    remote_mem_path = os.path.join(RESULT_DIR, cur_cpu_logic,
                                                   remote_mem_fname)
                    cxl_mem_path = os.path.join(RESULT_DIR, cur_cpu_logic,
                                                cxl_mem_fname)

                    cmd_local = f"{MLC_PATH} --loaded_latency {local_mem_argument} > {local_mem_path}"
                    cmd_remote = f"{MLC_PATH} --loaded_latency {remote_mem_argument} > {remote_mem_path}"
                    cmd_cxl = f"{MLC_PATH} --loaded_latency {cxl_mem_argument} > {cxl_mem_path}"

                    exec_cmd(cmd_local)
                    time.sleep(1)
                    exec_cmd(cmd_remote)
                    time.sleep(1)
                    exec_cmd(cmd_cxl)

    current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print('Experiment ends: ', current_time)

results = {}
results_avg = {}
results_std = {}

# read and print the results
for cur_cpu_logic in ['seq', 'strided']:
    results[cur_cpu_logic] = {}
    results_avg[cur_cpu_logic] = {}
    results_std[cur_cpu_logic] = {}
    for metric in ['local_mem_latency', 'local_mem_bandwidth', 'remote_mem_latency', 'remote_mem_bandwidth', 'cxl_0_latency', 'cxl_0_bandwidth', 'cxl_1_latency', 'cxl_1_bandwidth']:
        results[cur_cpu_logic][metric] = {}
        results_avg[cur_cpu_logic][metric] = {}
        results_std[cur_cpu_logic][metric] = {}
        cur_result = results[cur_cpu_logic]
        for cur_metric in cur_result.keys():
            for cur_num_cpu in NUM_CPUS:
                cur_result[cur_metric][cur_num_cpu] = []

print(results)

for cur_cpu_logic in ['seq', 'strided']:
    cur_result = results[cur_cpu_logic]
    for cur_num_cpu in NUM_CPUS:
        # print(cur_result)
        cur_local_mem_latency = cur_result['local_mem_latency'][cur_num_cpu]
        cur_local_mem_bandwidth = cur_result['local_mem_bandwidth'][
            cur_num_cpu]
        cur_remote_mem_latency = cur_result['remote_mem_latency'][cur_num_cpu]
        cur_remote_mem_bandwidth = cur_result['remote_mem_bandwidth'][
            cur_num_cpu]
        cur_cxl_0_latency = cur_result['cxl_0_latency'][cur_num_cpu]
        cur_cxl_0_bandwidth = cur_result['cxl_0_bandwidth'][cur_num_cpu]
        cur_cxl_1_latency = cur_result['cxl_1_latency'][cur_num_cpu]
        cur_cxl_1_bandwidth = cur_result['cxl_1_bandwidth'][cur_num_cpu]

        for cur_numa_node_id in range(2):
            for cur_rep in range(NUM_REP):
                cur_numa_node = NUMA_NODE_NUMBER[cur_numa_node_id]

                local_mem_fname = f"{RESULT_PREFIX}-{cur_cpu_logic}-numcpu-{cur_num_cpu}-local-mem-{cur_numa_node}-id-{cur_rep}.txt"
                remote_mem_fname = f"{RESULT_PREFIX}-{cur_cpu_logic}-numcpu-{cur_num_cpu}-remote-mem-{cur_numa_node}-id-{cur_rep}.txt"
                cxl_mem_fname = f"{RESULT_PREFIX}-{cur_cpu_logic}-numcpu-{cur_num_cpu}-cxl-mem-{cur_numa_node}-id-{cur_rep}.txt"
                local_mem_path = os.path.join(RESULT_DIR, cur_cpu_logic,
                                            local_mem_fname)
                remote_mem_path = os.path.join(RESULT_DIR, cur_cpu_logic,
                                            remote_mem_fname)
                cxl_mem_path = os.path.join(RESULT_DIR, cur_cpu_logic,
                                            cxl_mem_fname)

                latency, bandwidth = parse_single_file_loaded_latency(
                    local_mem_path)
                cur_local_mem_latency.append(latency)
                cur_local_mem_bandwidth.append(bandwidth)
                latency, bandwidth = parse_single_file_loaded_latency(
                    remote_mem_path)
                cur_remote_mem_latency.append(latency)
                cur_remote_mem_bandwidth.append(bandwidth)
                latency, bandwidth = parse_single_file_loaded_latency(
                    cxl_mem_path)
                if cur_numa_node_id == 0:
                    cur_cxl_0_latency.append(latency)
                    cur_cxl_0_bandwidth.append(bandwidth)
                else:
                    cur_cxl_1_latency.append(latency)
                    cur_cxl_1_bandwidth.append(bandwidth)


for cur_cpu_logic in ['seq', 'strided']:
    for metric in results[cur_cpu_logic].keys():
        results_avg[cur_cpu_logic][metric] = {
            num_cpu: np.mean(data, axis=0)
            for (num_cpu, data) in results[cur_cpu_logic][metric].items()
        }
        results_std[cur_cpu_logic][metric] = {
            num_cpu: np.std(data, axis=0)
            for (num_cpu, data) in results[cur_cpu_logic][metric].items()
        }


from plot import *

for cur_cpu_logic in ['seq', 'strided']:
    cur_fig_dir = os.path.join(RESULT_DIR, cur_cpu_logic + '-plot')
    if not os.path.exists(cur_fig_dir):
        os.makedirs(cur_fig_dir)
    for cur_num_cpu in NUM_CPUS:
        cur_local_mem_latency_avg = results_avg[cur_cpu_logic]['local_mem_latency'][cur_num_cpu]
        cur_local_mem_bandwidth_avg = results_avg[cur_cpu_logic]['local_mem_bandwidth'][cur_num_cpu]
        cur_remote_mem_latency_avg = results_avg[cur_cpu_logic]['remote_mem_latency'][cur_num_cpu]
        cur_remote_mem_bandwidth_avg = results_avg[cur_cpu_logic]['remote_mem_bandwidth'][cur_num_cpu]
        cur_cxl_0_latency_avg = results_avg[cur_cpu_logic]['cxl_0_latency'][cur_num_cpu]
        cur_cxl_0_bandwidth_avg = results_avg[cur_cpu_logic]['cxl_0_bandwidth'][cur_num_cpu]
        cur_cxl_1_latency_avg = results_avg[cur_cpu_logic]['cxl_1_latency'][cur_num_cpu]
        cur_cxl_1_bandwidth_avg = results_avg[cur_cpu_logic]['cxl_1_bandwidth'][cur_num_cpu]
        cur_local_mem_bandwidth_std = results_std[cur_cpu_logic]['local_mem_bandwidth'][cur_num_cpu]
        cur_local_mem_latency_std = results_std[cur_cpu_logic]['local_mem_latency'][cur_num_cpu]
        cur_remote_mem_bandwidth_std = results_std[cur_cpu_logic]['remote_mem_bandwidth'][cur_num_cpu]
        cur_remote_mem_latency_std = results_std[cur_cpu_logic]['remote_mem_latency'][cur_num_cpu]
        cur_cxl_0_bandwidth_std = results_std[cur_cpu_logic]['cxl_0_bandwidth'][cur_num_cpu]
        cur_cxl_0_latency_std = results_std[cur_cpu_logic]['cxl_0_latency'][cur_num_cpu]
        cur_cxl_1_bandwidth_std = results_std[cur_cpu_logic]['cxl_1_bandwidth'][cur_num_cpu]
        cur_cxl_1_latency_std = results_std[cur_cpu_logic]['cxl_1_latency'][cur_num_cpu]

        group_list = ['mem-local', 'mem-remote', 'cxl-local', 'cxl-remote']
        legend_label = {
            'mem-local': 'Local Memory',
            'mem-remote': 'Remote Memory',
            'cxl-local': 'Local CXL',
            'cxl-remote': 'Remote CXL'
        }
        x_values = {
            'mem-local': cur_local_mem_bandwidth_avg,
            'mem-remote': cur_remote_mem_bandwidth_avg,
            'cxl-local': cur_cxl_0_bandwidth_avg,
            'cxl-remote': cur_cxl_1_bandwidth_avg
        }
        y_values = {
            'mem-local': cur_local_mem_latency_avg,
            'mem-remote': cur_remote_mem_latency_avg,
            'cxl-local': cur_cxl_0_latency_avg,
            'cxl-remote': cur_cxl_1_latency_avg
        }
        std_dev = {
            'mem-local': cur_local_mem_latency_std,
            'mem-remote': cur_remote_mem_latency_std,
            'cxl-local': cur_cxl_0_latency_std,
            'cxl-remote': cur_cxl_1_latency_std
        }

        if True:
            fig_save_path = f'{RESULT_PREFIX}-{cur_cpu_logic}-numcpu-{cur_num_cpu}.pdf'
            fig_save_path = os.path.join(cur_fig_dir, fig_save_path)

            title = None
            xlabel = 'Bandwidth (GiB/s)'
            ylabel = 'Latency (ns)'

            # Parameters
            linewidth = 4
            markersize = 15

            datalabel_size = 26
            datalabel_va = 'bottom'
            axis_tick_font_size = 34
            axis_label_font_size = 44
            legend_font_size = 30

            reset_color()
            fig, ax = plt.subplots(figsize=(12, 8))

            plt.xlabel(xlabel, fontsize=axis_label_font_size)
            plt.ylabel(ylabel, fontsize=axis_label_font_size)
            plt.grid(True)

            ax.tick_params(axis='both',
                        which='major',
                        labelsize=axis_tick_font_size)
            # ax.xaxis.set_ticks()
            if PLOT_FINAL and cur_cpu_logic == 'seq':
                ax.set_xlim(0, 80)
                ax.set_ylim(0, 3000)
            else:
                ax.set_xlim(0, 100)
                ax.set_ylim(0, 2000)

            for (index, group_name) in zip(range(len(group_list)), group_list):
                # x, y, std_dev, data_label = data[group_name]
                x = x_values[group_name]
                x = [i / 1024 for i in x]
                y = y_values[group_name]
                yerr = None
                if std_dev:
                    yerr = std_dev[group_name]

                plt.errorbar(
                    x,
                    y,
                    yerr=yerr,
                    label=legend_label[group_name],
                    marker=dot_style[index % len(dot_style)],
                    linewidth=linewidth,
                    markersize=markersize,
                    color=get_next_color(),
                )
                # Add data label
                # for i in range(len(data_label)):
                #     ax.text(x[i], y[i], data_label[i], size=datalabel_size)
            if not PLOT_FINAL or cur_num_cpu == 1:
                if legend_label != None:
                    plt.legend(fontsize=legend_font_size, labelspacing=0.1)
                    # plt.legend(fontsize=legend_font_size,
                    #            ncol=2,
                    #            loc='upper left',
                    #            bbox_to_anchor=(0, 1.2),
                    #            columnspacing=0.3)

            plt.savefig(fig_save_path, bbox_inches='tight')
