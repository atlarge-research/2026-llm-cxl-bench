
import os
import pandas as pd
import uuid
import numpy as np


SIZES = [23, 32] # power of 2, 8MiB and 2GiB
NUM_NODES = 3
DIRECTION = ['h2d', 'd2h']
RESULT_DIR = 'results-profile'
RESULT_PATTERN = 'numa-alloc-{}-dir-{}-node-{}-size-{}.csv'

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


# we can only capture a single event at a time
metrics =  ['memory', 'dma', 'xgmi', 'pcie']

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

def create_tmp_file(fname):
    f = open(fname, 'r')
    lines = f.readlines()
    f.close()

    i = 0

    while i < len(lines):
        if lines[i].startswith('Profile Time'):
            break
        i += 1
    
    new_lines = [lines[i+2]] + lines[i+7:-2]
    new_lines[0] = new_lines[0].replace(", ", ",")
    new_lines[0] = new_lines[0].replace(" ,", ",")

    tmp_fname = f"/tmp/{uuid.uuid4().hex}.csv"
    print(f"Creating temporary file: {tmp_fname}")
    with open(tmp_fname, 'w') as tmp_file:
        tmp_file.writelines(new_lines)
    return tmp_fname

def select_nonzero_columns(df):
    return df.loc[:, (df != 0).any(axis=0)]

def parse_single_file(fname):
    fname = create_tmp_file(fname)
    df = pd.read_csv(fname)
    all_columns = list(df.columns.values)[1:] # skip timestamps

    results = {}
    for column in df.columns[1:]:
        cur_col_avg = df[column].mean()
        if cur_col_avg > 0.5: # should be resonable
            # print(column, df[column].mean())
            results[column] =  (df[column].mean(), df[column].std())

    return results, all_columns


def select_columns_l3(df):
    all_columns = list(df.columns.values)
    filtered_columns = [col for col in all_columns if not('Latency' in col or 'Ave' in col)]
    filtered_columns = filtered_columns[1:]

    return df[filtered_columns]

def parse_single_file_l3(fname):
    fname = create_tmp_file(fname)
    df = pd.read_csv(fname)
    df = select_columns_l3(df)
    all_columns = list(df.columns.values)[1:] # skip timestamps

    results = {}
    for column in df.columns[1:]:
        cur_col_avg = df[column].mean()
        if cur_col_avg > 1e6:
            results[column] =  (df[column].mean(), df[column].std())

    return results, all_columns
    

for cur_cpu_node in [0, 1]:
    result_all = {} # [size][numa][dir][metric] = [list of values]
    all_columns = {} # [size][numa][dir][metric] = [list of columns]

    for cur_size in SIZES:
        result_all[cur_size] = {}
        all_columns[cur_size] = {}
        for cur_numa in range(NUM_NODES):
            result_all[cur_size][cur_numa] = {}
            all_columns[cur_size][cur_numa] = {}
            for cur_dir in DIRECTION:
                result_all[cur_size][cur_numa][cur_dir] = {}
                all_columns[cur_size][cur_numa][cur_dir] = {}
                for cur_metric in metrics:
                        uperf_result = PERF_RESULT_PATTERN.format(cur_cpu_node, cur_numa, cur_dir, cur_size, cur_metric)
                        uperf_result = os.path.join(PERF_RESULT_DIR, uperf_result)
                        cur_results, cur_all_columns = parse_single_file(uperf_result)
                        result_all[cur_size][cur_numa][cur_dir][cur_metric] = cur_results
                        all_columns[cur_size][cur_numa][cur_dir][cur_metric] = cur_all_columns

    # I don't think there will be something wrong, but let just double check all the columns for the same metric is consistent
    for cur_size in SIZES:
        for cur_dir in DIRECTION:
            for cur_metric in metrics:
                for cur_numa in range(1, NUM_NODES):
                    if not all_columns[cur_size][cur_numa][cur_dir][cur_metric] == all_columns[cur_size][0][cur_dir][cur_metric]:
                        print(f"Columns are not consistent for {cur_size} {cur_numa} {cur_dir} {cur_metric}")

    # ok, now we get all the results, what graph do we want?
    # we have four metrics, put them in a single graph

    from plot import *

    FIG_DIR = os.path.join(RESULT_DIR, 'plots')
    os.makedirs(FIG_DIR, exist_ok=True)
    # 2GiB (32); H2D, D2H
    # Each metric has a standalone graph
    if True:
        for cur_size in SIZES:
            for cur_dir in DIRECTION:
                for cur_metric in metrics:
                    column_names = []
                    cur_results_unprocessed = {}

                    for i in range(NUM_NODES):
                        column_names.append(set(result_all[cur_size][i][cur_dir][cur_metric].keys()))
                        cur_results_unprocessed[i] = result_all[cur_size][i][cur_dir][cur_metric]
                    
                    # merge the columns
                    cur_all_columns_with_data = set()
                    for item in column_names:
                        cur_all_columns_with_data = cur_all_columns_with_data.union(item)
                    
                    cur_all_columns = all_columns[cur_size][0][cur_dir][cur_metric]
                    cur_all_columns_with_data_sorted = [i for i in cur_all_columns if i in cur_all_columns_with_data]

                    # compute the final y_values and std_dev
                    y_values = {i : [] for i in range(NUM_NODES)}
                    std_dev = {i : [] for i in range(NUM_NODES)}

                    for cur_column in cur_all_columns_with_data_sorted:
                        for i in range(NUM_NODES):
                            if cur_column in cur_results_unprocessed[i]:
                                cur_avg_std = cur_results_unprocessed[i][cur_column]
                                y_values[i].append(cur_avg_std[0])
                                std_dev[i].append(cur_avg_std[1])
                            else:
                                y_values[i].append(0)
                                std_dev[i].append(0)

                    x_ticks = cur_all_columns_with_data_sorted
                    for i in ['(GB/s)']:
                        x_ticks = [tick.replace(i, '').strip() for tick in x_ticks]
                    # Remove 'GB/s' from x_ticks
                    # for i in ['(GB/s)', 'Bytes', 'Memory', 'DRAM', 'PCIE', 'Data', 'Mem', 'stream', 'bound', 'DMA']:
                    #     x_ticks = [tick.replace(i, '').strip() for tick in x_ticks]
                    # x_ticks = [tick.replace('Bandwidth', '').strip() for tick in x_ticks]
                    # x_ticks = [tick.replace('Read', 'Rd').strip() for tick in x_ticks]
                    # x_ticks = [tick.replace('Write', 'Wr').strip() for tick in x_ticks]


                    # the column name might not all be the same, we need to merge them

                    # Data, set unused value to none
                    fig_save_path = f'numa-alloc-cpu-{cur_cpu_node}-dir-{cur_dir}-size{cur_size}-{cur_metric}.pdf'
                    fig_save_path = os.path.join(FIG_DIR, fig_save_path)
                    # y_values = {'group1': [1, 2], 'group2': [3, 4]}
                    # std_dev = {'group1': [0.1, 0.2], 'group2': [0.3, 0.4]}
                    
                    legend_label = {0: 'local', 1: 'remote', 2: 'cxl'}
                    group_list = list(range(NUM_NODES))

                    title = cur_metric
                    xlabel = None
                    ylabel = 'Bandwidth (GiB/s)'

                    # Parameters
                    bar_width = 0.25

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
                    # ax.set_ylim(0, 1.25)

                    # set ticks
                    plt.xticks(list(np.arange(len(x_ticks))), x_ticks)
                    plt.xticks(rotation=90)

                    if title:
                        plt.title(title, fontsize=axis_label_font_size)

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
                        #            ncol=2,
                        #            loc='upper left',
                        #            bbox_to_anchor=(0, 1.2),
                        #            columnspacing=0.3)

                    plt.savefig(fig_save_path, bbox_inches='tight')
                    plt.close()

metrics = ['l3']

for cur_cpu_node in [0, 1]:
    result_all = {} # [size][numa][dir][metric] = [list of values]
    all_columns = {} # [size][numa][dir][metric] = [list of columns]

    for cur_size in SIZES:
        result_all[cur_size] = {}
        all_columns[cur_size] = {}
        for cur_numa in range(NUM_NODES):
            result_all[cur_size][cur_numa] = {}
            all_columns[cur_size][cur_numa] = {}
            for cur_dir in DIRECTION:
                result_all[cur_size][cur_numa][cur_dir] = {}
                all_columns[cur_size][cur_numa][cur_dir] = {}
                for cur_metric in metrics:
                        uperf_result = PERF_RESULT_PATTERN.format(cur_cpu_node, cur_numa, cur_dir, cur_size, cur_metric)
                        uperf_result = os.path.join(PERF_RESULT_DIR, uperf_result)
                        cur_results, cur_all_columns = parse_single_file_l3(uperf_result)
                        result_all[cur_size][cur_numa][cur_dir][cur_metric] = cur_results
                        all_columns[cur_size][cur_numa][cur_dir][cur_metric] = cur_all_columns

    # I don't think there will be something wrong, but let just double check all the columns for the same metric is consistent
    for cur_size in SIZES:
        for cur_dir in DIRECTION:
            for cur_metric in metrics:
                for cur_numa in range(1, NUM_NODES):
                    if not all_columns[cur_size][cur_numa][cur_dir][cur_metric] == all_columns[cur_size][0][cur_dir][cur_metric]:
                        print(f"Columns are not consistent for {cur_size} {cur_numa} {cur_dir} {cur_metric}")

    # ok, now we get all the results, what graph do we want?
    # we have four metrics, put them in a single graph

    from plot import *

    FIG_DIR = os.path.join(RESULT_DIR, 'plots')
    os.makedirs(FIG_DIR, exist_ok=True)
    # 2GiB (32); H2D, D2H
    # Each metric has a standalone graph
    if True:
        for cur_size in SIZES:
            for cur_dir in DIRECTION:
                for cur_metric in metrics:
                    column_names = []
                    cur_results_unprocessed = {}

                    for i in range(NUM_NODES):
                        column_names.append(set(result_all[cur_size][i][cur_dir][cur_metric].keys()))
                        cur_results_unprocessed[i] = result_all[cur_size][i][cur_dir][cur_metric]
                    
                    # merge the columns
                    cur_all_columns_with_data = set()
                    for item in column_names:
                        cur_all_columns_with_data = cur_all_columns_with_data.union(item)
                    
                    cur_all_columns = all_columns[cur_size][0][cur_dir][cur_metric]
                    cur_all_columns_with_data_sorted = [i for i in cur_all_columns if i in cur_all_columns_with_data]

                    # compute the final y_values and std_dev
                    y_values = {i : [] for i in range(NUM_NODES)}
                    std_dev = {i : [] for i in range(NUM_NODES)}

                    for cur_column in cur_all_columns_with_data_sorted:
                        for i in range(NUM_NODES):
                            if cur_column in cur_results_unprocessed[i]:
                                cur_avg_std = cur_results_unprocessed[i][cur_column]
                                y_values[i].append(cur_avg_std[0])
                                std_dev[i].append(cur_avg_std[1])
                            else:
                                y_values[i].append(0)
                                std_dev[i].append(0)

                    x_ticks = cur_all_columns_with_data_sorted
                    for i in ['(GB/s)']:
                        x_ticks = [tick.replace(i, '').strip() for tick in x_ticks]
                    # Remove 'GB/s' from x_ticks
                    # for i in ['(GB/s)', 'Bytes', 'Memory', 'DRAM', 'PCIE', 'Data', 'Mem', 'stream', 'bound', 'DMA']:
                    #     x_ticks = [tick.replace(i, '').strip() for tick in x_ticks]
                    # x_ticks = [tick.replace('Bandwidth', '').strip() for tick in x_ticks]
                    # x_ticks = [tick.replace('Read', 'Rd').strip() for tick in x_ticks]
                    # x_ticks = [tick.replace('Write', 'Wr').strip() for tick in x_ticks]


                    # the column name might not all be the same, we need to merge them

                    # Data, set unused value to none
                    fig_save_path = f'numa-alloc-cpu-{cur_cpu_node}-dir-{cur_dir}-size{cur_size}-{cur_metric}.pdf'
                    fig_save_path = os.path.join(FIG_DIR, fig_save_path)
                    # y_values = {'group1': [1, 2], 'group2': [3, 4]}
                    # std_dev = {'group1': [0.1, 0.2], 'group2': [0.3, 0.4]}
                    
                    legend_label = {0: 'local', 1: 'remote', 2: 'cxl'}
                    group_list = list(range(NUM_NODES))

                    title = cur_metric
                    xlabel = None
                    ylabel = 'Access count/second'

                    # Parameters
                    bar_width = 0.25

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
                    # ax.set_ylim(0, 1.25)

                    # set ticks
                    plt.xticks(list(np.arange(len(x_ticks))), x_ticks)
                    plt.xticks(rotation=90)

                    if title:
                        plt.title(title, fontsize=axis_label_font_size)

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
                        # y = [i / 1e6 for i in y]
                        yerr = None
                        if std_dev:
                            yerr = std_dev[group_name]
                            # yerr = [i / 1e6 for i in yerr]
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
                        #            ncol=2,
                        #            loc='upper left',
                        #            bbox_to_anchor=(0, 1.2),
                        #            columnspacing=0.3)

                    plt.savefig(fig_save_path, bbox_inches='tight')
                    plt.close()
