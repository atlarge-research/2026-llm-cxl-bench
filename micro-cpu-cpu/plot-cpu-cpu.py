import os.path
import subprocess
import argparse

result_dir = 'cpu-cpu-bw'
result_file_template = 'cpu-cpu-bw-src-{}-dst-{}-core-{}-{}.txt'
mem_config = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1),
              (2, 2)]
cores = [10, 106]

avg_bw_no_clean_cache = {}
std_bw_no_clean_cache = {}
avg_bw_clean_cache = {}
std_bw_clean_cache = {}


def parse_single_file(fname):
    f = open(fname, 'r')
    lines = f.readlines()
    f.close()

    buffer_size = []
    avg_bw = []
    std_bw = []

    lines = [i.strip() for i in lines]
    index = lines.index('Results')
    lines = lines[index + 1:]

    # Buffer size: 4.00 KiB bytes, Average Bandwidth: 41.5378 GB/s, Stddev: 1.69542 GB/s
    for cur_line in lines:
        cur_line = [i.strip() for i in cur_line.split(',')]
        cur_buffer_size = cur_line[0].split(':')[-1].strip()[:-6]
        cur_avg_bw = float(cur_line[1].split(':')[-1].strip().split(' ')[0])
        cur_std_bw = float(cur_line[2].split(':')[-1].strip().split(' ')[0])
        buffer_size.append(cur_buffer_size)
        avg_bw.append(cur_avg_bw)
        std_bw.append(cur_std_bw)

    return buffer_size, avg_bw, std_bw


all_buffer_size = []

# Not clean cache
cur_result_dir = os.path.join(result_dir, 'no-clean-cache')
for cur_core in cores:
    avg_bw_no_clean_cache[cur_core] = {}
    std_bw_no_clean_cache[cur_core] = {}
    for cur_src, cur_dst in mem_config:
        out_file = result_file_template.format(cur_src, cur_dst, cur_core,
                                               'no-clean-cache')
        out_file = os.path.join(cur_result_dir, out_file)
        buffer_size, agv_bw, std_bw = parse_single_file(out_file)
        all_buffer_size.append(buffer_size)
        avg_bw_no_clean_cache[cur_core][(cur_src, cur_dst)] = agv_bw
        std_bw_no_clean_cache[cur_core][(cur_src, cur_dst)] = std_bw

# Clear cache
cur_result_dir = os.path.join(result_dir, 'clean-cache')
for cur_core in cores:
    avg_bw_clean_cache[cur_core] = {}
    std_bw_clean_cache[cur_core] = {}
    for cur_src, cur_dst in mem_config:
        out_file = result_file_template.format(cur_src, cur_dst, cur_core,
                                               'clean-cache')
        out_file = os.path.join(cur_result_dir, out_file)
        buffer_size, agv_bw, std_bw = parse_single_file(out_file)
        all_buffer_size.append(buffer_size)
        avg_bw_clean_cache[cur_core][(cur_src, cur_dst)] = agv_bw
        std_bw_clean_cache[cur_core][(cur_src, cur_dst)] = std_bw

# print(avg_bw_no_clean_cache)
# print(std_bw_no_clean_cache)

from plot import *
import numpy as np

group_all = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1),
             (2, 2)]
group_src_0 = [(0, 0), (0, 1), (0, 2)]
group_src_1 = [(1, 0), (1, 1), (1, 2)]
group_src_2 = [(2, 0), (2, 1), (2, 2)]

all_group_list = [group_src_0, group_src_1, group_src_2]
name_prefix = ['src-0', 'src-1', 'src-2']

bar_width = 0.3

for cur_group_list, cur_name_prefix in zip(all_group_list, name_prefix):
    # no clean cache, core 10
    if True:
        # Data, set unused value to none
        fig_save_path = os.path.join(
            result_dir,
            cur_name_prefix + '-memcpy-bw-node-0-no-clean-cache.pdf')

        y_values = avg_bw_no_clean_cache[10]
        std_dev = std_bw_no_clean_cache[10]
        x_ticks = all_buffer_size[0]
        legend_label = {i: str(i) for i in mem_config}

        title = None
        xlabel = None
        ylabel = 'Bandwidth (GiB/s)'

        # Parameters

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
        ax.set_ylim(0, 60)

        # set ticks
        plt.xticks(list(np.arange(len(x_ticks))), x_ticks)
        plt.xticks(rotation=60)

        if title:
            plt.title(title)

        if xlabel:
            plt.xlabel(xlabel, fontsize=axis_label_font_size)
        if ylabel:
            plt.ylabel(ylabel, fontsize=axis_label_font_size)

        ax.tick_params(axis='both',
                       which='major',
                       labelsize=axis_tick_font_size)

        # compute bar offset, with respect to center
        bar_offset = []
        mid_point = (len(cur_group_list) * bar_width) / 2
        for i in range(len(cur_group_list)):
            bar_offset.append(bar_width * i + 0.5 * bar_width - mid_point)

        x_axis = np.arange(len(x_ticks))
        # draw figure by column
        for (index, group_name) in zip(range(len(cur_group_list)),
                                       cur_group_list):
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
            # for (x, y) in zip(bar_pos, y):
            #     text = '{:.2f}'.format(y)
            #     plt.text(
            #         x,
            #         y,
            #         text,
            #         size=datalabel_size,
            #         ha='center',
            #         va=
            #         datalabel_va,  # 'bottom', 'baseline', 'center', 'center_baseline', 'top'
            #     )

        # Legend: Change the ncol and loc to fine-tune the location of legend
        if legend_label != None:
            plt.legend(fontsize=legend_font_size)
            # plt.legend(fontsize=legend_font_size,
            #            ncol=2,å
            #            loc='upper left',
            #            bbox_to_anchor=(0, 1.2),
            #            columnspacing=0.3)

        plt.savefig(fig_save_path, bbox_inches='tight')
        plt.close()

    # no clean cache, core 106
    if True:
        # Data, set unused value to none
        fig_save_path = os.path.join(
            result_dir,
            cur_name_prefix + '-memcpy-bw-node-1-no-clean-cache.pdf')

        y_values = avg_bw_no_clean_cache[106]
        std_dev = std_bw_no_clean_cache[106]
        x_ticks = all_buffer_size[0]
        legend_label = {i: str(i) for i in mem_config}

        title = None
        xlabel = None
        ylabel = 'Bandwidth (GiB/s)'

        # Parameters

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
        ax.set_ylim(0, 60)

        # set ticks
        plt.xticks(list(np.arange(len(x_ticks))), x_ticks)
        plt.xticks(rotation=60)

        if title:
            plt.title(title)

        if xlabel:
            plt.xlabel(xlabel, fontsize=axis_label_font_size)
        if ylabel:
            plt.ylabel(ylabel, fontsize=axis_label_font_size)

        ax.tick_params(axis='both',
                       which='major',
                       labelsize=axis_tick_font_size)

        # compute bar offset, with respect to center
        bar_offset = []
        mid_point = (len(cur_group_list) * bar_width) / 2
        for i in range(len(cur_group_list)):
            bar_offset.append(bar_width * i + 0.5 * bar_width - mid_point)

        x_axis = np.arange(len(x_ticks))
        # draw figure by column
        for (index, group_name) in zip(range(len(cur_group_list)),
                                       cur_group_list):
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
            # for (x, y) in zip(bar_pos, y):
            #     text = '{:.2f}'.format(y)
            #     plt.text(
            #         x,
            #         y,
            #         text,
            #         size=datalabel_size,
            #         ha='center',
            #         va=
            #         datalabel_va,  # 'bottom', 'baseline', 'center', 'center_baseline', 'top'
            #     )

        # Legend: Change the ncol and loc to fine-tune the location of legend
        if legend_label != None:
            plt.legend(fontsize=legend_font_size)
            # plt.legend(fontsize=legend_font_size,
            #            ncol=2,å
            #            loc='upper left',
            #            bbox_to_anchor=(0, 1.2),
            #            columnspacing=0.3)

        plt.savefig(fig_save_path, bbox_inches='tight')
        plt.close()

    # clean cache, core 10
    if True:
        # Data, set unused value to none
        fig_save_path = os.path.join(
            result_dir, cur_name_prefix + '-memcpy-bw-node-0-clean-cache.pdf')

        y_values = avg_bw_clean_cache[10]
        std_dev = std_bw_clean_cache[10]
        x_ticks = all_buffer_size[0]
        legend_label = {i: str(i) for i in mem_config}

        title = None
        xlabel = None
        ylabel = 'Bandwidth (GiB/s)'

        # Parameters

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
        ax.set_ylim(0, 15)

        # set ticks
        plt.xticks(list(np.arange(len(x_ticks))), x_ticks)
        plt.xticks(rotation=60)

        if title:
            plt.title(title)

        if xlabel:
            plt.xlabel(xlabel, fontsize=axis_label_font_size)
        if ylabel:
            plt.ylabel(ylabel, fontsize=axis_label_font_size)

        ax.tick_params(axis='both',
                       which='major',
                       labelsize=axis_tick_font_size)

        # compute bar offset, with respect to center
        bar_offset = []
        mid_point = (len(cur_group_list) * bar_width) / 2
        for i in range(len(cur_group_list)):
            bar_offset.append(bar_width * i + 0.5 * bar_width - mid_point)

        x_axis = np.arange(len(x_ticks))
        # draw figure by column
        for (index, group_name) in zip(range(len(cur_group_list)),
                                       cur_group_list):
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
            # for (x, y) in zip(bar_pos, y):
            #     text = '{:.2f}'.format(y)
            #     plt.text(
            #         x,
            #         y,
            #         text,
            #         size=datalabel_size,
            #         ha='center',
            #         va=
            #         datalabel_va,  # 'bottom', 'baseline', 'center', 'center_baseline', 'top'
            #     )

        # Legend: Change the ncol and loc to fine-tune the location of legend
        if legend_label != None:
            plt.legend(fontsize=legend_font_size)
            # plt.legend(fontsize=legend_font_size,
            #            ncol=2,å
            #            loc='upper left',
            #            bbox_to_anchor=(0, 1.2),
            #            columnspacing=0.3)

        plt.savefig(fig_save_path, bbox_inches='tight')
        plt.close()

    # clean cache, core 106
    if True:
        # Data, set unused value to none
        fig_save_path = os.path.join(
            result_dir, cur_name_prefix + '-memcpy-bw-node-1-clean-cache.pdf')

        y_values = avg_bw_clean_cache[106]
        std_dev = std_bw_clean_cache[106]
        x_ticks = all_buffer_size[0]
        legend_label = {i: str(i) for i in mem_config}

        title = None
        xlabel = None
        ylabel = 'Bandwidth (GiB/s)'

        # Parameters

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
        ax.set_ylim(0, 15)

        # set ticks
        plt.xticks(list(np.arange(len(x_ticks))), x_ticks)
        plt.xticks(rotation=60)

        if title:
            plt.title(title)

        if xlabel:
            plt.xlabel(xlabel, fontsize=axis_label_font_size)
        if ylabel:
            plt.ylabel(ylabel, fontsize=axis_label_font_size)

        ax.tick_params(axis='both',
                       which='major',
                       labelsize=axis_tick_font_size)

        # compute bar offset, with respect to center
        bar_offset = []
        mid_point = (len(cur_group_list) * bar_width) / 2
        for i in range(len(cur_group_list)):
            bar_offset.append(bar_width * i + 0.5 * bar_width - mid_point)

        x_axis = np.arange(len(x_ticks))
        # draw figure by column
        for (index, group_name) in zip(range(len(cur_group_list)),
                                       cur_group_list):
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
            # for (x, y) in zip(bar_pos, y):
            #     text = '{:.2f}'.format(y)
            #     plt.text(
            #         x,
            #         y,
            #         text,
            #         size=datalabel_size,
            #         ha='center',
            #         va=
            #         datalabel_va,  # 'bottom', 'baseline', 'center', 'center_baseline', 'top'
            #     )

        # Legend: Change the ncol and loc to fine-tune the location of legend
        if legend_label != None:
            plt.legend(fontsize=legend_font_size)
            # plt.legend(fontsize=legend_font_size,
            #            ncol=2,å
            #            loc='upper left',
            #            bbox_to_anchor=(0, 1.2),
            #            columnspacing=0.3)

        plt.savefig(fig_save_path, bbox_inches='tight')
        plt.close()
