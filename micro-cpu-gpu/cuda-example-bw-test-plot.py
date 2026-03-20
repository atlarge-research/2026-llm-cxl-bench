import os
from pprint import pprint

REP = 10
BUFFER_SIZE_START = 12
BUFFER_SIZE_END = 31
ROOT_RESULTS_DIR = 'results-cpu-gpu-bw-cuda-eg'
PAGEABLE_RESULTS_DIR = 'pageable-memory'
PINNED_RESULTS_DIR = 'pinned-memory'
PAGEABLE_RESULTS_FNAME = 'cpu-gpu-bw-pageable-node-{}-size-{}.txt'
PINNED_RESULTS_FNAME = 'cpu-gpu-bw-pinned-node-{}-size-{}.txt'

def human_readable_size(size, decimal_places=0):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if size < 1024.0:
            return f"{size:.{decimal_places}f}{unit}"
        size /= 1024.0
    return f"{size:.{decimal_places}f} PB"


def parse_single_iter(lines):
    result_start_loc = []

    for i, line in enumerate(lines):
        if line.startswith('Start'):
            result_start_loc.append(i)

    h2d_line = lines[result_start_loc[0] + 4]
    d2h_line = lines[result_start_loc[1] + 4]

    h2d_line = [i for i in h2d_line.strip().split('\t') if i]
    d2h_line = [i for i in d2h_line.strip().split('\t') if i]
    print(h2d_line)

    return float(h2d_line[1]), float(d2h_line[1])


def parse_one_file(fpath):
    h2d_bw = []
    d2h_bw = []
    size = []

    f = open(fpath, 'r')
    lines = f.readlines()
    f.close()

    lines_by_iter = []
    for cur_line in lines:
        if cur_line.startswith('========================'):
            lines_by_iter.append([])
        else:
            lines_by_iter[-1].append(cur_line)

    for cur_iter in lines_by_iter:
        cur_h2d_bw, cur_d2h_bw = parse_single_iter(cur_iter)
        h2d_bw.append(cur_h2d_bw)
        d2h_bw.append(cur_d2h_bw)
    
    h2d_avg = sum(h2d_bw) / len(h2d_bw)
    d2h_avg = sum(d2h_bw) / len(d2h_bw)

    h2d_std = (sum((x - h2d_avg)**2 for x in h2d_bw) / len(h2d_bw))**0.5
    d2h_std = (sum((x - d2h_avg)**2 for x in d2h_bw) / len(d2h_bw))**0.5

    return h2d_avg, h2d_std, d2h_avg, d2h_std

for cur_cpu_node in [0, 1]:
    cur_root_results_dir = ROOT_RESULTS_DIR + f'-cpu-node-{cur_cpu_node}'
    cur_pageable_results_dor = os.path.join(cur_root_results_dir, PAGEABLE_RESULTS_DIR)
    cur_pinned_results_dir = os.path.join(cur_root_results_dir, PINNED_RESULTS_DIR)


    results_pageable = {}
    results_pinned = {}

    for cur_numa_node in range(3):
        h2d_bw = []
        h2d_std = []
        d2h_bw = []
        d2h_std = []
        for size in [2**i for i in range(BUFFER_SIZE_START, BUFFER_SIZE_END)]:
            fname = PAGEABLE_RESULTS_FNAME.format(cur_numa_node,
                                                human_readable_size(size))
            fpath = os.path.join(cur_pageable_results_dor, fname)
            cur_h2d_bw, cur_h2d_std, cur_d2h_bw, cur_d2h_std = parse_one_file(
                fpath)
            h2d_bw.append(cur_h2d_bw)
            h2d_std.append(cur_h2d_std)
            d2h_bw.append(cur_d2h_bw)
            d2h_std.append(cur_d2h_std)

        results_pageable[f"node_{cur_numa_node}"] = {
            "bandwidth_h2d": h2d_bw,
            "std_h2d": h2d_std,
            "bandwidth_d2h": d2h_bw,
            "std_d2h": d2h_std
        }

    for cur_numa_node in range(3):
        h2d_bw = []
        h2d_std = []
        d2h_bw = []
        d2h_std = []
        for size in [2**i for i in range(BUFFER_SIZE_START, BUFFER_SIZE_END)]:
            fname = PINNED_RESULTS_FNAME.format(cur_numa_node,
                                                human_readable_size(size))
            fpath = os.path.join(cur_pinned_results_dir, fname)
            cur_h2d_bw, cur_h2d_std, cur_d2h_bw, cur_d2h_std = parse_one_file(
                fpath)
            h2d_bw.append(cur_h2d_bw)
            h2d_std.append(cur_h2d_std)
            d2h_bw.append(cur_d2h_bw)
            d2h_std.append(cur_d2h_std)

        results_pinned[f"node_{cur_numa_node}"] = {
            "bandwidth_h2d": h2d_bw,
            "std_h2d": h2d_std,
            "bandwidth_d2h": d2h_bw,
            "std_d2h": d2h_std
        }

    sizes = []
    for size in [2**i for i in range(BUFFER_SIZE_START, BUFFER_SIZE_END)]:
        sizes.append(human_readable_size(size))

    # print("Sizes:")
    # pprint(sizes)

    # print("Pageable Memory Results:")
    # pprint(results_pageable)

    # print("\nPinned Memory Results:")
    # pprint(results_pinned)

    from plot import *

    fig_path_h2d_pageable = os.path.join(cur_root_results_dir, 'cpu-gpu-pageable-bw-h2d.pdf')
    fig_path_d2h_pageable = os.path.join(cur_root_results_dir, 'cpu-gpu-pageable-bw-d2h.pdf')
    fig_path_h2d_pinned = os.path.join(cur_root_results_dir, 'cpu-gpu-bw-pinned-h2d.pdf')
    fig_path_d2h_pinned = os.path.join(cur_root_results_dir, 'cpu-gpu-bw-pinned-d2h.pdf')

    from plot import *

    # Pagable H2D
    if True:
        # Data, set unused value to none
        fig_save_path = fig_path_h2d_pageable
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pageable['node_0']['bandwidth_h2d'], 'node_1': results_pageable['node_1']['bandwidth_h2d'], 'node_2': results_pageable['node_2']['bandwidth_h2d']}
        std_dev = {'node_0': results_pageable['node_0']['std_h2d'], 'node_1': results_pageable['node_1']['std_h2d'], 'node_2': results_pageable['node_2']['std_h2d']}
        x_ticks = sizes
        legend_label = {'node_0': 'Local memory', 'node_1': 'Remote memory', 'node_2': 'CXL memory'}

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
                color = get_next_color(),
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


    # Pagable D2h
    if True:
        # Data, set unused value to none
        fig_save_path = fig_path_d2h_pageable
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pageable['node_0']['bandwidth_d2h'], 'node_1': results_pageable['node_1']['bandwidth_d2h'], 'node_2': results_pageable['node_2']['bandwidth_d2h']}
        std_dev = {'node_0': results_pageable['node_0']['std_d2h'], 'node_1': results_pageable['node_1']['std_d2h'], 'node_2': results_pageable['node_2']['std_d2h']}
        x_ticks = sizes
        legend_label = {'node_0': 'Local memory', 'node_1': 'Remote memory', 'node_2': 'CXL memory'}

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
                color = get_next_color(),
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


    # Pinned H2D
    if True:
        # Data, set unused value to none
        fig_save_path = fig_path_h2d_pinned
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pinned['node_0']['bandwidth_h2d'], 'node_1': results_pinned['node_1']['bandwidth_h2d'], 'node_2': results_pinned['node_2']['bandwidth_h2d']}
        std_dev = {'node_0': results_pinned['node_0']['std_h2d'], 'node_1': results_pinned['node_1']['std_h2d'], 'node_2': results_pinned['node_2']['std_h2d']}
        x_ticks = sizes
        legend_label = {'node_0': 'Local memory', 'node_1': 'Remote memory', 'node_2': 'CXL memory'}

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
                color = get_next_color(),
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

    # Pinned D2H
    if True:
        # Data, set unused value to none
        fig_save_path = fig_path_d2h_pinned
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pinned['node_0']['bandwidth_d2h'], 'node_1': results_pinned['node_1']['bandwidth_d2h'], 'node_2': results_pinned['node_2']['bandwidth_d2h']}
        std_dev = {'node_0': results_pinned['node_0']['std_d2h'], 'node_1': results_pinned['node_1']['std_d2h'], 'node_2': results_pinned['node_2']['std_d2h']}
        x_ticks = sizes
        legend_label = {'node_0': 'Local memory', 'node_1': 'Remote memory', 'node_2': 'CXL memory'}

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
                color = get_next_color(),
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