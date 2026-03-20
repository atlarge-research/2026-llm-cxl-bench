

cpu_config = ['no-control', 'numa-0', 'numa-1']
memory_config = ['no-control', 'numa-balancing', 'tpp', 'numa-0', 'numa-1', 'numa-2']

def parse_output(file_path):
    f = open(file_path, 'r')
    lines = f.readlines()
    f.close()

    lines = [line for line in lines if line.startswith('[RESULT]')]
    lines = [line.replace('[RESULT] ', '') for line in lines]

    results = {}
    for cur_cpu_config in cpu_config:
        results[cur_cpu_config] = {}
        for cur_memory_config in memory_config:
            results[cur_cpu_config][cur_memory_config] = []
    
    for i in range(int(len(lines)/3)):
        line_expr = lines[i*3]
        line_storage = lines[i*3+1]
        line_gpu = lines[i*3+2]

        # get expr
        line = line_expr.strip()
        line = line.replace(',', ':')
        line = [l.strip() for l in line.split(':')]
        print(line)
        cur_cpu_config = line[1].strip(',')
        cur_memory_config = line[3].strip(',')

        # get value storage to host memory

        # get value host memory to GPU memory
        line = line_gpu.strip().split(' ')
        transfer_time = float(line[-2])
        results[cur_cpu_config][cur_memory_config] = transfer_time
        
    return results


results = parse_output('load-expr-result.txt')

from plot import *
import numpy as np

# Data, set unused value to none
y_values = {}
std_dev = {}
for cur_cpu_config in cpu_config:
    y_values[cur_cpu_config] = []
    std_dev[cur_cpu_config] = []
    for cur_memory_config in memory_config:
        y_values[cur_cpu_config].append(np.average(results[cur_cpu_config][cur_memory_config]))
        std_dev[cur_cpu_config].append(np.std(results[cur_cpu_config][cur_memory_config]))
    


fig_save_path = 'load-time.pdf'
group_list = cpu_config
# y_values = {'group1': [1, 2], 'group2': [3, 4]}
# std_dev = None #{'group1': [0.1, 0.2], 'group2': [0.3, 0.4]}
x_ticks = memory_config
legend_label = {i: i for i in group_list}

title = None
xlabel = None
ylabel = 'Time (s)'

# Parameters
bar_width = 0.2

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

if title:
    plt.title(title)

if xlabel:
    plt.xlabel(xlabel, fontsize=axis_label_font_size)
if ylabel:
    plt.ylabel(ylabel, fontsize=axis_label_font_size)

ax.tick_params(axis='both', which='major', labelsize=axis_tick_font_size)
plt.xticks(rotation=60)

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
        text = '{:.2f}'.format(y)
        plt.text(
            x,
            y,
            text,
            size=datalabel_size,
            ha='center',
            va=
            datalabel_va,  # 'bottom', 'baseline', 'center', 'center_baseline', 'top'
        )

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