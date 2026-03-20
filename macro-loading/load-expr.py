import subprocess

'''Test loading speed, we have the following configurations:
'''

def disable_numa_balancing():
    exec_cmd('echo 0 > /proc/sys/kernel/numa_balancing')
    exec_cmd('echo 0 > /sys/kernel/mm/numa/demotion_enabled')

def enable_numa_balancing():
    exec_cmd('echo 1 > /proc/sys/kernel/numa_balancing')
    exec_cmd('echo 0 > /sys/kernel/mm/numa/demotion_enabled')

def enable_tpp():
    exec_cmd('echo 2 > /proc/sys/kernel/numa_balancing')
    exec_cmd('echo 1 > /sys/kernel/mm/numa/demotion_enabled')


rep = 10
cpu_config = ['no-control', 'numa-0', 'numa-1']
memory_config = ['no-control', 'numa-balancing', 'tpp', 'numa-0', 'numa-1', 'numa-2']

cpu_config_setup = {
    'no-control': '',
    'numa-0': '-N 0',
    'numa-1': '-N 1'
}

memory_config_setup = {
    'no-control': (lambda : disable_numa_balancing(), ''),
    'numa-balancing': (lambda : enable_numa_balancing(), ''),
    'tpp': (lambda : enable_tpp(), ''),
    'numa-0': (lambda : disable_numa_balancing(), '-m 0'),
    'numa-1': (lambda : disable_numa_balancing(), '-m 1'),
    'numa-2': (lambda : disable_numa_balancing(), '-m 2')
}


test_sciprt = './load_single.py'
python_bin = '/home/zren9/anaconda3/envs/vllm/bin/python3'
flacon_model_dir = '/home/zren9/llm-checkpoints/falcon-7b'

def exec_cmd(cmd):
    print(f'executing: {cmd}')
    res = subprocess.run(cmd,
                         stderr=subprocess.STDOUT,
                         shell=True,
                         check=True)
    if res.stdout != '':
        print('stdout:', res.stdout)

    if res.stderr:
        print('stderr:', res.stderr)

for cur_cpu_config in cpu_config:
    # print('asdfasd')
    for cur_memory_config in memory_config:
        cur_cpu_setup_numactl = cpu_config_setup[cur_cpu_config]
        cur_memory_setup_func, cur_memory_setup_numactl = memory_config_setup[cur_memory_config]

        numactl_prefix = ''
        if cur_cpu_setup_numactl != '' or cur_memory_setup_numactl != '':
            numactl_prefix = f'numactl {cur_cpu_setup_numactl} {cur_memory_setup_numactl}'
        
        cur_memory_setup_func()
        for cur_rep in range(rep):
            setup = f'[RESULT] CPU: {cur_cpu_config}, Memory: {cur_memory_config}'
            exec_cmd(f'echo {setup}')
            cmd = f'{numactl_prefix} {python_bin} {test_sciprt} --model_path {flacon_model_dir}'
            exec_cmd(cmd)
            
