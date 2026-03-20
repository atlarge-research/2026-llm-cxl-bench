import os.path
import time
import subprocess
import numpy as np

import argparse

NUM_REP = 10
MLC_PATH = '/home/zren9/cxl-llm/mlc'
RESULTS_DIR = 'results-bw-matrix'
RESULTS_PREFIX = 'bw-matrix'

RUN=False
PRINT_ONLY=False

parser = argparse.ArgumentParser()
parser.add_argument("--run", default=False, action="store_true")
parser.add_argument("--plot", default=False, action="store_true")
parser.add_argument("--plot-final", default=False, action="store_true")
conf = parser.parse_args()

RUN = conf.run
PLOT = conf.plot
if conf.plot_final:
    RESULTS_DIR = 'results-final/bw-matrix-results-all/results-bw-matrix'
    PLOT = True

def exec_cmd(cmd):
    print(cmd)
    if not RUN:
        return

    res = subprocess.run(cmd,
                         stderr=subprocess.STDOUT,
                         shell=True,
                         check=True)

def parse_singe_file_bandwidth_matrix(path):
    f = open(path, 'r')
    lines = f.readlines()
    f.close()
    
    while (len(lines[-1]) == 1):
        lines = lines[:-1]
    row_0 = lines[-2]
    row_1 = lines[-1]
    # unit GiB/s
    row_0 = [float(i.strip())/1024 for i in row_0.strip().split('\t')][1:]
    row_1 = [float(i.strip())/1024 for i in row_1.strip().split('\t')][1:]

    print(row_0)
    print(row_1)

    local_mem_bandwidth = (row_0[0], row_1[1])
    remote_mem_bandwidth = (row_0[1], row_1[0])
    local_cxl_bandwidth = row_0[2]
    remote_cxl_bandwidth = row_1[2]

    return local_mem_bandwidth, remote_mem_bandwidth, local_cxl_bandwidth, remote_cxl_bandwidth
    

if not (not RUN and PLOT):
    if RUN:
        if os.path.exists(RESULTS_DIR):
            print(f'{RESULTS_DIR} exists, stopping...')
            print('Remove the existing results directory to run this experiment')
            raise Exception('Result directory already exists')

        os.makedirs(RESULTS_DIR)

    current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print('Experiment starts: ', current_time)
    for i in range(NUM_REP):
        res_file = f'{RESULTS_PREFIX}-{i}.txt'
        res_file = os.path.join(RESULTS_DIR, res_file)
        cmd = f'{MLC_PATH} --bandwidth_matrix > {res_file}'

        exec_cmd(cmd)
        time.sleep(1)
    
    current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print('Experiment ends: ', current_time)

# Parse results

res_local_mem_bw = []
res_remote_mem_bw = []
res_local_cxl_bw = []
res_remote_cxl_bw = []

for i in range(NUM_REP):
    res_file = f'{RESULTS_PREFIX}-{i}.txt'
    res_file = os.path.join(RESULTS_DIR, res_file)

    local_mem, remote_mem, local_cxl, remote_cxl = parse_singe_file_bandwidth_matrix(res_file)

    res_local_mem_bw.append(local_mem)
    res_remote_mem_bw.append(remote_mem)
    res_local_cxl_bw.append(local_cxl)
    res_remote_cxl_bw.append(remote_cxl)

local_bd_avg = np.mean(res_local_mem_bw)
remote_bd_avg = np.mean(res_remote_mem_bw)
local_cxl_avg = np.mean(res_local_cxl_bw)
remote_cxl_avg = np.mean(res_remote_cxl_bw)

local_bd_std = np.std(res_local_mem_bw)
remote_bd_std = np.std(res_remote_mem_bw)
local_cxl_std = np.std(res_local_cxl_bw)
remote_cxl_std = np.std(res_remote_cxl_bw)

print(f'Local Memory: {local_bd_avg} ({local_bd_std})')
print(f'Remote Memory: {remote_bd_avg} ({remote_bd_std})')
print(f'Local CXL: {local_cxl_avg} ({local_cxl_std})')
print(f'Remote CXL: {remote_cxl_avg} ({remote_cxl_std})')


from plot import *

# Data, set unused value to none
fig_save_path = 'micro-bw-matrix.pdf'
group_list = ['all']
y_values = {'all': [local_bd_avg, remote_bd_avg, local_cxl_avg, remote_cxl_avg]}
std_dev = {'all': [local_bd_std, remote_bd_std, local_cxl_std, remote_cxl_std]}
# x_ticks = ['local-mem', 'remote-mem', 'local-cxl', 'remote-cxl']
x_ticks = ['Local', 'Remote', 'Local CXL', 'Remote CXL']
legend_label = {'all': 'all'} 

title = None
xlabel = None
ylabel = 'Bandwidth (GiB/s)'

# Parameters
bar_width = 0.4

datalabel_size = 26
datalabel_va = 'bottom'
axis_tick_font_size = 34
axis_label_font_size = 44
legend_font_size = 30

# plot
reset_color()
fig, ax = plt.subplots(figsize=(12, 8))
plt.grid(axis='y')  # x, y, both

# x, y axis limit
# ax.set_xlim(0, 2)
ax.set_ylim(0, 80)

# set ticks
plt.xticks(list(np.arange(len(x_ticks))), x_ticks)

if title:
    plt.title(title)

if xlabel:
    plt.xlabel(xlabel, fontsize=axis_label_font_size)
if ylabel:
    plt.ylabel(ylabel, fontsize=axis_label_font_size)

ax.tick_params(axis='both', which='major', labelsize=axis_tick_font_size)

# compute bar offset, with respect to center
bar_offset = []
mid_point = (len(group_list) * bar_width) / 2
for i in range(len(group_list)):
    bar_offset.append(bar_width * i + 0.5 * bar_width - mid_point)

x_axis = np.arange(len(x_ticks))
# draw figure by column
for (index, group_name) in zip(range(len(group_list)), group_list):
    y = y_values[group_name]
    yerr = None
    if std_dev:
        yerr = std_dev[group_name]
    bar_pos = x_axis + bar_offset[index]

    plt.bar(bar_pos,
            y,
            width=bar_width,
            label=legend_label[group_name],
            yerr=yerr,
            color=get_next_color())

    # print data label
    for (x, y) in zip(bar_pos, y):
        text = '{:.1f}'.format(round(y, 1))
        plt.text(
            x,
            y,
            text,
            size=datalabel_size,
            ha='center',
            va=
            datalabel_va,  # 'bottom', 'baseline', 'center', 'center_baseline', 'top'
        )

# # Legend: Change the ncol and loc to fine-tune the location of legend
# if legend_label != None:
#     plt.legend(fontsize=legend_font_size)
#     # plt.legend(fontsize=legend_font_size,
#     #            ncol=2,
#     #            loc='upper left',
#     #            bbox_to_anchor=(0, 1.2),
#     #            columnspacing=0.3)

plt.savefig(fig_save_path, bbox_inches='tight')