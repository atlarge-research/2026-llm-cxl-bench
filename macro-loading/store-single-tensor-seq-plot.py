import pickle
import os

import numpy as np

CPU_NODE = [0, 1]
MEMORY_NODE = [0, 1, 2]
PYTHON_SCRIPT = './store-single-tensor-seq.py'
RESULT_DIR = './results-store-single-tensor-seq'
RESULT_FILE_NAME = 'store-single-tensor-seq-cpu-{}-memory-{}'
FIG_FILE_NAME = 'store-single-tensor-seq-cpu-{}-{}.pdf'

def bytes_to_human_readable(num_bytes):
    """
    Convert a byte value into a human-readable format (e.g., KB, MB, GB).

    Parameters:
    num_bytes (int): The number of bytes.

    Returns:
    str: The human-readable string representation.
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB']:
        if num_bytes < 1024:
            return f"{num_bytes:.2f} {unit}"
        num_bytes /= 1024

from plot import *

results_pageable_cpu_0 = {}
results_pinned_cpu_0 = {}
results_pageable_cpu_1 = {}
results_pinned_cpu_1 = {}

avg_bd_pageable_cpu_0 = {}
avg_bd_pinned_cpu_0 = {}
avg_bd_pageable_cpu_1 = {}
avg_bd_pinned_cpu_1 = {}
std_bd_pageable_cpu_0 = {}
std_bd_pinned_cpu_0 = {}
std_bd_pageable_cpu_1 = {}
std_bd_pinned_cpu_1 = {}

# processes pinned to node 0
for cur_memory_node in MEMORY_NODE:
    cur_result_file = RESULT_FILE_NAME.format(0, cur_memory_node)
    cur_result_file = os.path.join(RESULT_DIR, cur_result_file + '.pkl')
    f = open(cur_result_file, 'rb')
    # with open(cur_result_file, 'rb') as file:
    results_pageable_cpu_0[cur_memory_node] = pickle.load(f)
    results_pinned_cpu_0[cur_memory_node] = pickle.load(f)

keys = list(results_pageable_cpu_0[0].keys())
keys.sort()
for cur_memory_node in MEMORY_NODE:
    avg_bd_pageable_cpu_0[cur_memory_node] = []
    avg_bd_pinned_cpu_0[cur_memory_node] = []
    std_bd_pageable_cpu_0[cur_memory_node] = []
    std_bd_pinned_cpu_0[cur_memory_node] = []
    for cur_shift in keys:
        # we first need to compute the bandwidth
        cur_pagable_bw = [2**cur_shift/time/1024/1024/1024 for time in results_pageable_cpu_0[cur_memory_node][cur_shift]] # GiB/s

        cur_pinned_bw = [2**cur_shift/time/1024/1024/1024 for time in results_pinned_cpu_0[cur_memory_node][cur_shift]]

        avg_bd_pageable_cpu_0[cur_memory_node].append(np.mean(cur_pagable_bw))
        std_bd_pageable_cpu_0[cur_memory_node].append(np.std(cur_pagable_bw))
        avg_bd_pinned_cpu_0[cur_memory_node].append(np.mean(cur_pinned_bw))
        std_bd_pinned_cpu_0[cur_memory_node].append(np.std(cur_pinned_bw))



# processes pinned to node 1
for cur_memory_node in MEMORY_NODE:
    cur_result_file = RESULT_FILE_NAME.format(1, cur_memory_node)
    cur_result_file = os.path.join(RESULT_DIR, cur_result_file + '.pkl')
    f = open(cur_result_file, 'rb')
    # with open(cur_result_file, 'rb') as file:
    results_pageable_cpu_1[cur_memory_node] = pickle.load(f)
    results_pinned_cpu_1[cur_memory_node] = pickle.load(f)

keys = list(results_pageable_cpu_1[0].keys())
keys.sort()
for cur_memory_node in MEMORY_NODE:
    avg_bd_pageable_cpu_1[cur_memory_node] = []
    avg_bd_pinned_cpu_1[cur_memory_node] = []
    std_bd_pageable_cpu_1[cur_memory_node] = []
    std_bd_pinned_cpu_1[cur_memory_node] = []
    for cur_shift in keys:
        # we first need to compute the bandwidth
        cur_pagable_bw = [2**cur_shift/time/1024/1024/1024 for time in results_pageable_cpu_1[cur_memory_node][cur_shift]]
        cur_pinned_bw = [2**cur_shift/time/1024/1024/1024 for time in results_pinned_cpu_1[cur_memory_node][cur_shift]]

        avg_bd_pageable_cpu_1[cur_memory_node].append(np.mean(cur_pagable_bw))
        std_bd_pageable_cpu_1[cur_memory_node].append(np.std(cur_pagable_bw))
        avg_bd_pinned_cpu_1[cur_memory_node].append(np.mean(cur_pinned_bw))
        std_bd_pinned_cpu_1[cur_memory_node].append(np.std(cur_pinned_bw))

# plot: x axis -> tensor size, y axis -> bandwidth, legend -> memory setup

x_ticks = list(results_pageable_cpu_1[1].keys())
x_ticks.sort()
x_ticks = [2 ** i for i in x_ticks]
x_ticks = [bytes_to_human_readable(i) for i in x_ticks]

legend_label = {
    0: 'Local memory',
    1: 'Remote memory',
    2: 'CXL memory'
}

group_list = [0, 1, 2]

# Plot for CPU 0, pgaable memory
if True:
    y_values = avg_bd_pageable_cpu_0
    std_dev = std_bd_pageable_cpu_0

    fig_save_path  = os.path.join(RESULT_DIR, FIG_FILE_NAME.format(0, 'pageable'))

    title = None
    xlabel = 'Trasfer size'
    ylabel = 'Bandwidth (GiB/s)'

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

    ax.tick_params(axis='both', which='major', labelsize=axis_tick_font_size)
    ax.set_xticks(range(1, len(x_ticks) + 1))
    ax.set_xticklabels(x_ticks)
    plt.xticks(rotation=60)
    # Move every x-tick label slightly to the left
    # offset = -0.02
    # new_tick_positions = [pos + offset for pos in range(1, len(x_ticks) + 1)]
    # ax.set_xticks(new_tick_positions)
    # ax.set_xticklabels(x_ticks, ha='right', rotation=60)
    # ax.set_ylim()

    for (index, group_name) in zip(range(len(group_list)), group_list):
        # x, y, std_dev, data_label = data[group_name]
        x = range(1, len(y_values[group_name]) + 1)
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

    if legend_label != None:
        plt.legend(fontsize=legend_font_size, labelspacing=0.1)
        # plt.legend(fontsize=legend_font_size,
        #            ncol=2,
        #            loc='upper left',
        #            bbox_to_anchor=(0, 1.2),
        #            columnspacing=0.3)

    plt.savefig(fig_save_path, bbox_inches='tight')

# Plot for CPU 0, pinned memory
if True:
    y_values = avg_bd_pinned_cpu_0
    std_dev = std_bd_pinned_cpu_0

    fig_save_path  = os.path.join(RESULT_DIR, FIG_FILE_NAME.format(0, 'pinned'))

    title = None
    xlabel = 'Trasfer size'
    ylabel = 'Bandwidth (GiB/s)'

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

    ax.tick_params(axis='both', which='major', labelsize=axis_tick_font_size)
    ax.set_xticks(range(1, len(x_ticks) + 1))
    ax.set_xticklabels(x_ticks)
    plt.xticks(rotation=60)
    # Move every x-tick label slightly to the left
    # offset = -0.02
    # new_tick_positions = [pos + offset for pos in range(1, len(x_ticks) + 1)]
    # ax.set_xticks(new_tick_positions)
    # ax.set_xticklabels(x_ticks, ha='right', rotation=60)
    # ax.set_ylim()

    for (index, group_name) in zip(range(len(group_list)), group_list):
        # x, y, std_dev, data_label = data[group_name]
        x = range(1, len(y_values[group_name]) + 1)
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

    if legend_label != None:
        plt.legend(fontsize=legend_font_size, labelspacing=0.1)
        # plt.legend(fontsize=legend_font_size,
        #            ncol=2,
        #            loc='upper left',
        #            bbox_to_anchor=(0, 1.2),
        #            columnspacing=0.3)

    plt.savefig(fig_save_path, bbox_inches='tight')



# Plot for CPU 1, pgaable memory
if True:
    y_values = avg_bd_pageable_cpu_1
    std_dev = std_bd_pageable_cpu_1

    fig_save_path  = os.path.join(RESULT_DIR, FIG_FILE_NAME.format(1, 'pageable'))

    title = None
    xlabel = 'Trasfer size'
    ylabel = 'Bandwidth (GiB/s)'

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

    ax.tick_params(axis='both', which='major', labelsize=axis_tick_font_size)
    ax.set_xticks(range(1, len(x_ticks) + 1))
    ax.set_xticklabels(x_ticks)
    plt.xticks(rotation=60)
    # Move every x-tick label slightly to the left
    # offset = -0.02
    # new_tick_positions = [pos + offset for pos in range(1, len(x_ticks) + 1)]
    # ax.set_xticks(new_tick_positions)
    # ax.set_xticklabels(x_ticks, ha='right', rotation=60)
    # ax.set_ylim()

    for (index, group_name) in zip(range(len(group_list)), group_list):
        # x, y, std_dev, data_label = data[group_name]
        x = range(1, len(y_values[group_name]) + 1)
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

    if legend_label != None:
        plt.legend(fontsize=legend_font_size, labelspacing=0.1)
        # plt.legend(fontsize=legend_font_size,
        #            ncol=2,
        #            loc='upper left',
        #            bbox_to_anchor=(0, 1.2),
        #            columnspacing=0.3)

    plt.savefig(fig_save_path, bbox_inches='tight')

# Plot for CPU 1, pinned memory
if True:
    y_values = avg_bd_pinned_cpu_1
    std_dev = std_bd_pinned_cpu_1

    fig_save_path  = os.path.join(RESULT_DIR, FIG_FILE_NAME.format(1, 'pinned'))

    title = None
    xlabel = 'Trasfer size'
    ylabel = 'Bandwidth (GiB/s)'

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

    ax.tick_params(axis='both', which='major', labelsize=axis_tick_font_size)
    ax.set_xticks(range(1, len(x_ticks) + 1))
    ax.set_xticklabels(x_ticks)
    plt.xticks(rotation=60)
    # Move every x-tick label slightly to the left
    # offset = -0.02
    # new_tick_positions = [pos + offset for pos in range(1, len(x_ticks) + 1)]
    # ax.set_xticks(new_tick_positions)
    # ax.set_xticklabels(x_ticks, ha='right', rotation=60)
    # ax.set_ylim()

    for (index, group_name) in zip(range(len(group_list)), group_list):
        # x, y, std_dev, data_label = data[group_name]
        x = range(1, len(y_values[group_name]) + 1)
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

    if legend_label != None:
        plt.legend(fontsize=legend_font_size, labelspacing=0.1)
        # plt.legend(fontsize=legend_font_size,
        #            ncol=2,
        #            loc='upper left',
        #            bbox_to_anchor=(0, 1.2),
        #            columnspacing=0.3)

    plt.savefig(fig_save_path, bbox_inches='tight')