import argparse
import os

NUMA_NODES = 3

parser = argparse.ArgumentParser()
parser.add_argument("--plot-final", default=False, action="store_true")
conf = parser.parse_args()

PLOT_FINAL = conf.plot_final


def parse_one_node(lines):
    lines = (i.strip() for i in lines)
    lines = [line for line in lines if line]
    # lines = lines[1:]

    size = []
    bandwidth_h2d = []
    std_h2d = []
    bandwidth_d2h = []
    std_d2h = []
    for i in (range(int(len(lines) / 3))):
        cur_size = lines[i * 3].split(' ')
        cur_h2d = lines[i * 3 + 1].split(' ')
        cur_d2h = lines[i * 3 + 2].split(' ')

        print(cur_size)
        size.append(str(int(float((cur_size[1])))) + ' ' + cur_size[2])
        bandwidth_h2d.append(float(cur_h2d[1]))
        std_h2d.append(float(cur_h2d[2][1:-1]))
        bandwidth_d2h.append(float(cur_d2h[1]))
        std_d2h.append(float(cur_d2h[2][1:-1]))

    return size, bandwidth_h2d, std_h2d, bandwidth_d2h, std_d2h

def parse_result_pageable(result_dir, result_prefix):
    results = {'node_0': {}, 'node_1': {}, 'node_2': {}}

    for cur_numa_node in range(NUMA_NODES):
        fpath = os.path.join(result_dir, result_prefix.format(cur_numa_node))

        f = open(fpath, 'r')
        lines = f.readlines()
        f.close()

        statistic_start = 0
        for i in range(len(lines)):
            if lines[i].startswith('STATISTICS'):
                statistic_start = i
                break
        statistic_lines = lines[statistic_start + 1:]

        size, bandwidth_h2d, std_h2d, bandwidth_d2h, std_d2h = parse_one_node(
            statistic_lines)
        results[f'node_{cur_numa_node}'] = {
            'size': size,
            'bandwidth_h2d': bandwidth_h2d,
            'std_h2d': std_h2d,
            'bandwidth_d2h': bandwidth_d2h,
            'std_d2h': std_d2h
        }

    return results

for cur_cpu_node in [0, 1]:
    ALL_DIR_PREFIX = 'results-cpu-gpu-bw-cpu-node-{}'.format(cur_cpu_node)
    PAGABLE_RESULTS_DIR = 'pagable-memory-numactl'
    PAGABLE_RESULTS_DIR = os.path.join(ALL_DIR_PREFIX, PAGABLE_RESULTS_DIR)
    PAGABLE_RESULTS_PREFIX = 'cpu-gpu-bw-numactl-node-{}.txt'

    results_pageable = parse_result_pageable(PAGABLE_RESULTS_DIR,
                                            PAGABLE_RESULTS_PREFIX)

    # pprint.pprint(results_pageable)

    # Some arguments
    FIG_DIR_PAGABLE = 'pagable-memory-numactl-plot'
    FIG_DIR_PAGABLE = os.path.join(ALL_DIR_PREFIX, FIG_DIR_PAGABLE)
    os.makedirs(FIG_DIR_PAGABLE, exist_ok=True)

    fig_path_h2d_pageable = os.path.join(FIG_DIR_PAGABLE,
                                        'cpu-gpu-pageable-bw-h2d.pdf')
    fig_path_d2h_pageable = os.path.join(FIG_DIR_PAGABLE,
                                        'cpu-gpu-pageable-bw-d2h.pdf')

    from plot import *

    # Pagable H2D
    if True:
        # Data, set unused value to none
        fig_save_path = fig_path_h2d_pageable
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {
            'node_0': results_pageable['node_0']['bandwidth_h2d'],
            'node_1': results_pageable['node_1']['bandwidth_h2d'],
            'node_2': results_pageable['node_2']['bandwidth_h2d']
        }
        std_dev = {
            'node_0': results_pageable['node_0']['std_h2d'],
            'node_1': results_pageable['node_1']['std_h2d'],
            'node_2': results_pageable['node_2']['std_h2d']
        }
        x_ticks = results_pageable['node_0']['size']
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

    # Pagable D2h
    if True:
        # Data, set unused value to none
        fig_save_path = fig_path_d2h_pageable
        group_list = ['node_0', 'node_1', 'node_2']
        y_values = {
            'node_0': results_pageable['node_0']['bandwidth_d2h'],
            'node_1': results_pageable['node_1']['bandwidth_d2h'],
            'node_2': results_pageable['node_2']['bandwidth_d2h']
        }
        std_dev = {
            'node_0': results_pageable['node_0']['std_d2h'],
            'node_1': results_pageable['node_1']['std_d2h'],
            'node_2': results_pageable['node_2']['std_d2h']
        }
        x_ticks = results_pageable['node_0']['size']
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
