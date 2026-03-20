import torch
import time
import argparse
import os
import pickle

WRAM_UP = 3
REP = 10
SHIFT_START = 12
SHIFT_END = 30  # 4 KiB to 1 GiB, we do not have GPU memory
RESULT_DIR = './'
RESULT_FILE = 'results-load-single-tensor-seq'
FLUSH_CACHE_TENSOR_SHIFT = 25 # generate a 128 MiB tensor to flush the cache

parser = argparse.ArgumentParser()
parser.add_argument('--run',
                    default=False,
                    action='store_true',
                    help='If run the script')
parser.add_argument('--debug',
                    default=False,
                    action='store_true',
                    help='Debug parameters')
parser.add_argument('--result_dir',
                    type=str,
                    default='',
                    help='Result directory')
parser.add_argument('--result_file', type=str, default='', help='Result file')
args = parser.parse_args()

if args.result_dir == '':
    print(f'Using default result directory: {RESULT_DIR}')
else:
    RESULT_DIR = args.result_dir

if args.result_file == '':
    print(f'Using default result file: {RESULT_FILE}')
else:
    RESULT_FILE = args.result_file
RESULT_FILE += '.pkl'

if args.debug:
    WRAM_UP = 1
    REP = 3
    SHIFT_START = 28
    SHIFT_END = 30

results_pageable = {}
results_pinned = {}

if args.run or args.debug:
    # Pageable memory
    results_pageable = {}  # [shift] = list of time

    for cur_shift in range(SHIFT_START, SHIFT_END + 1):
        results_pageable[cur_shift] = []
        num_elements = 2**(cur_shift - 2
                           )  # we use float32, so 4 bytes per element

        cpu_tensors = []
        gpu_tensors = []
        cpu_tensors_offloaded = []
        for _ in range(WRAM_UP + REP):
            cpu_tensors.append(torch.randn(num_elements, dtype=torch.float32))

        cpu_tensor_clear_mem = torch.randn(2**FLUSH_CACHE_TENSOR_SHIFT, dtype=torch.float32)

        for cur_tensor in cpu_tensors:
            gpu_tensor = cur_tensor.to('cuda')
            gpu_tensors.append(gpu_tensor)

        for i in range(WRAM_UP):
            cpu_tensor = gpu_tensors[i].to('cpu')
            cpu_tensors_offloaded.append(cpu_tensor)
        for i in range(WRAM_UP, WRAM_UP + REP):
            start = time.time()
            cpu_tensor = gpu_tensors[i].to('cpu')
            torch.cuda.synchronize()
            end = time.time()
            results_pageable[cur_shift].append(end - start)
            cpu_tensors_offloaded.append(cpu_tensor)

        # remove all tensor before the next iteration
        for cur_tensor in gpu_tensors:
            del cur_tensor
        for cur_tensor in cpu_tensors:
            del cur_tensor
        for cur_tensor in cpu_tensors_offloaded:
            del cur_tensor
        del cpu_tensor_clear_mem
        torch.cuda.empty_cache()

    # Pinned memory
    for cur_shift in range(SHIFT_START, SHIFT_END + 1):
        results_pinned[cur_shift] = []
        num_elements = 2**(cur_shift - 2
                           )  # we use float32, so 4 bytes per element

        cpu_tensors = []
        gpu_tensors = []
        cpu_tensors_offloaded = []
        for _ in range(WRAM_UP + REP):
            cpu_tensors.append(torch.randn(num_elements, dtype=torch.float32).pin_memory())
        
        cpu_tensor_clear_mem = torch.randn(2**FLUSH_CACHE_TENSOR_SHIFT, dtype=torch.float32)

        for cur_tensor in cpu_tensors:
            gpu_tensor = cur_tensor.to('cuda')
            gpu_tensors.append(gpu_tensor)

        for i in range(WRAM_UP):
            cpu_tensor = gpu_tensors[i].to('cpu').pin_memory()
            cpu_tensors_offloaded.append(cpu_tensor)
        for i in range(WRAM_UP, WRAM_UP + REP):
            start = time.time()
            cpu_tensor = gpu_tensors[i].to('cpu').pin_memory()
            torch.cuda.synchronize()
            end = time.time()
            results_pinned[cur_shift].append(end - start)
            cpu_tensors_offloaded.append(cpu_tensor)
        
        # remove all tensor before the next iteration
        for cur_tensor in gpu_tensors:
            del cur_tensor
        for cur_tensor in cpu_tensors:
            del cur_tensor
        for cur_tensor in cpu_tensors_offloaded:
            del cur_tensor
        del cpu_tensor_clear_mem

        torch.cuda.empty_cache()

print('Pageable memory:')
print(results_pageable)
print('Pinned memory:')
print(results_pinned)

if not os.path.exists(RESULT_DIR):
    os.makedirs(RESULT_DIR)

with open(os.path.join(RESULT_DIR, RESULT_FILE), 'wb') as f:
    pickle.dump(results_pageable, f)
    pickle.dump(results_pinned, f)
