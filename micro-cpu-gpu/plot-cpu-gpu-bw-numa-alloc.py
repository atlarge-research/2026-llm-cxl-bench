import argparse
import os

parser = argparse.ArgumentParser()
parser.add_argument("--plot-final", default=False, action="store_true")
conf = parser.parse_args()

PLOT_FINAL = conf.plot_final

def parse_one_notes(lines):
    lines = (i.strip() for i in lines)
    lines = [line for line in lines if line]
    lines = lines[1:]

    size = []
    bandwidth_h2d = [] 
    std_h2d = []
    bandwidth_d2h = []
    std_d2h = []
    for i in (range(int(len(lines)/3))):
        cur_size = lines[i*3].split(' ')
        cur_h2d = lines[i*3+1].split(' ')
        cur_d2h = lines[i*3+2].split(' ')

        size.append(str(int(float((cur_size[1]))))+ ' ' + cur_size[2])
        bandwidth_h2d.append(float(cur_h2d[1]))
        std_h2d.append(float(cur_h2d[2][1:-1]))
        bandwidth_d2h.append(float(cur_d2h[1]))
        std_d2h.append(float(cur_d2h[2][1:-1]))
        
    
    return size, bandwidth_h2d, std_h2d, bandwidth_d2h, std_d2h

def parse_result_pagable(result_file):
    if not os.path.exists(result_file):
        return None
    results = {'node_0': {}, 'node_1': {}, 'node_2': {}}

    f = open(result_file, 'r')
    lines = f.readlines()
    f.close()

    statistic_start = 0
    node_0_start = 0
    node_1_start = 0
    node_2_start = 0

    for i in range(len(lines)):
        if lines[i].startswith('STATISTICS'):
            statistic_start = i
    
    statistic_lines = lines[statistic_start+1:]
    for i in range(len(statistic_lines)):
        if statistic_lines[i].startswith('NUMA Node: 0'):
            node_0_start = i
        if statistic_lines[i].startswith('NUMA Node: 1'):
            node_1_start = i
        if statistic_lines[i].startswith('NUMA Node: 2'):
            node_2_start = i
    
    node_0 = statistic_lines[node_0_start:node_1_start]
    node_1 = statistic_lines[node_1_start:node_2_start]
    node_2 = statistic_lines[node_2_start:]

    size, bandwidth_h2d, std_h2d, bandwidth_d2h, std_d2h = parse_one_notes(node_0)
    results['node_0'] = {'size': size, 'bandwidth_h2d': bandwidth_h2d, 'std_h2d': std_h2d, 'bandwidth_d2h': bandwidth_d2h, 'std_d2h': std_d2h}
    size, bandwidth_h2d, std_h2d, bandwidth_d2h, std_d2h = parse_one_notes(node_1)
    results['node_1'] = {'size': size, 'bandwidth_h2d': bandwidth_h2d, 'std_h2d': std_h2d, 'bandwidth_d2h': bandwidth_d2h, 'std_d2h': std_d2h}
    size, bandwidth_h2d, std_h2d, bandwidth_d2h, std_d2h = parse_one_notes(node_2)
    results['node_2'] = {'size': size, 'bandwidth_h2d': bandwidth_h2d, 'std_h2d': std_h2d, 'bandwidth_d2h': bandwidth_d2h, 'std_d2h': std_d2h}

    return results

def parse_result_pinned(result_dir, result_prefix):
    results = {}
    for cur_numa_node in range(3):
        fpath = os.path.join(result_dir, f'{result_prefix}{cur_numa_node}.txt')
        if not os.path.exists(fpath):
            return None
        f = open(fpath, 'r')
        lines = f.readlines()
        f.close()

        for i in range(len(lines)):
            if lines[i].startswith('STATISTICS'):
                statistic_start = i

        cur_node_lines = lines[statistic_start+1:]
        size, bandwidth_h2d, std_h2d, bandwidth_d2h, std_d2h = parse_one_notes(cur_node_lines)

        results['node_'+str(cur_numa_node)] = {'size': size, 'bandwidth_h2d': bandwidth_h2d, 'std_h2d': std_h2d, 'bandwidth_d2h': bandwidth_d2h, 'std_d2h': std_d2h}
    
    return results

for cur_cpu_node in [0, 1]:
    ALL_DIR_PREFIX = f'results-cpu-gpu-bw-cpu-node-{cur_cpu_node}'
    PAGABLE_RESULTS_DIR = 'pagable-memory-numa-alloc'
    PINNED_RESULTS_DIR = 'pinned-memory'
    PAGABLE_RESULTS_DIR = os.path.join(ALL_DIR_PREFIX, PAGABLE_RESULTS_DIR)
    PINNED_RESULTS_DIR = os.path.join(ALL_DIR_PREFIX, PINNED_RESULTS_DIR)
    PAGABLE_RESULTS_FNAME = 'cpu-gpu-bw-numa-alloc.txt'
    PINNED_RESULTS_PREFIX = 'cpu-gpu-bw-pinned-node-'


    results_pagable = parse_result_pagable(os.path.join(PAGABLE_RESULTS_DIR, PAGABLE_RESULTS_FNAME))
    results_pinned = parse_result_pinned(PINNED_RESULTS_DIR, PINNED_RESULTS_PREFIX)
    # pprint.pprint(results)


    # Some arguments
    FIG_DIR_PAGABLE = 'pagable-memory-numa-allco-plot'
    FIG_DIR_PINNED = 'pinned-memory-plot'
    FIG_DIR_PAGABLE = os.path.join(ALL_DIR_PREFIX, FIG_DIR_PAGABLE)
    FIG_DIR_PINNED = os.path.join(ALL_DIR_PREFIX, FIG_DIR_PINNED)
    os.makedirs(FIG_DIR_PAGABLE, exist_ok=True)
    os.makedirs(FIG_DIR_PINNED, exist_ok=True)

    fig_path_h2d_pagable = os.path.join(FIG_DIR_PAGABLE, 'cpu-gpu-pagable-bw-h2d.pdf')
    fig_path_d2h_pagable = os.path.join(FIG_DIR_PAGABLE, 'cpu-gpu-pagable-bw-d2h.pdf')
    fig_path_h2d_pinned = os.path.join(FIG_DIR_PINNED, 'cpu-gpu-bw-pinned-h2d.pdf')
    fig_path_d2h_pinned = os.path.join(FIG_DIR_PINNED, 'cpu-gpu-bw-pinned-d2h.pdf')

    from plot import *

    # Pagable H2D
    if True and results_pagable != None:
        # Data, set unused value to none
        fig_save_path = fig_path_h2d_pagable
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pagable['node_0']['bandwidth_h2d'], 'node_1': results_pagable['node_1']['bandwidth_h2d'], 'node_2': results_pagable['node_2']['bandwidth_h2d']}
        std_dev = {'node_0': results_pagable['node_0']['std_h2d'], 'node_1': results_pagable['node_1']['std_h2d'], 'node_2': results_pagable['node_2']['std_h2d']}
        x_ticks = results_pagable['node_0']['size']
        legend_label = {
            'node_0': 'Node 0',
            'node_1': 'Node 1',
            'node_2': 'Node 2'
        }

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
        if PLOT_FINAL:
            ax.set_ylim(0, 30)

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
    if True and results_pagable != None:
        # Data, set unused value to none
        fig_save_path = fig_path_d2h_pagable
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pagable['node_0']['bandwidth_d2h'], 'node_1': results_pagable['node_1']['bandwidth_d2h'], 'node_2': results_pagable['node_2']['bandwidth_d2h']}
        std_dev = {'node_0': results_pagable['node_0']['std_d2h'], 'node_1': results_pagable['node_1']['std_d2h'], 'node_2': results_pagable['node_2']['std_d2h']}
        x_ticks = results_pagable['node_0']['size']
        legend_label = {
            'node_0': 'Node 0',
            'node_1': 'Node 1',
            'node_2': 'Node 2'
        }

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
        if PLOT_FINAL:
            ax.set_ylim(0, 30)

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
    if True and results_pinned != None:
        # Data, set unused value to none
        fig_save_path = fig_path_h2d_pinned
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pinned['node_0']['bandwidth_h2d'], 'node_1': results_pinned['node_1']['bandwidth_h2d'], 'node_2': results_pinned['node_2']['bandwidth_h2d']}
        std_dev = {'node_0': results_pinned['node_0']['std_h2d'], 'node_1': results_pinned['node_1']['std_h2d'], 'node_2': results_pinned['node_2']['std_h2d']}
        x_ticks = results_pinned['node_0']['size']
        legend_label = {
            'node_0': 'Node 0',
            'node_1': 'Node 1',
            'node_2': 'Node 2'
        }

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
        if PLOT_FINAL:
            ax.set_ylim(0, 30)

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
    if True and results_pinned != None:
        # Data, set unused value to none
        fig_save_path = fig_path_d2h_pinned
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {'node_0': results_pinned['node_0']['bandwidth_d2h'], 'node_1': results_pinned['node_1']['bandwidth_d2h'], 'node_2': results_pinned['node_2']['bandwidth_d2h']}
        std_dev = {'node_0': results_pinned['node_0']['std_d2h'], 'node_1': results_pinned['node_1']['std_d2h'], 'node_2': results_pinned['node_2']['std_d2h']}
        x_ticks = results_pinned['node_0']['size']
        legend_label = {
            'node_0': 'Node 0',
            'node_1': 'Node 1',
            'node_2': 'Node 2'
        }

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
        if PLOT_FINAL:
            ax.set_ylim(0, 30)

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