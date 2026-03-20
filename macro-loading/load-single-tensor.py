import torch
import time
import argparse
import os
import pickle

WRAM_UP = 3
REP = 10
SHIFT_START = 12
SHIFT_END = 31  # 4 KiB to 2 GiB
RESULT_DIR = './'
RESULT_FILE = 'results-load-single-tensor'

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
        cpu_tensor = torch.randn(num_elements,
                                 dtype=torch.float32)

        for _ in range(WRAM_UP):
            gpu_tensor = cpu_tensor.to('cuda')
        for _ in range(REP):
            start = time.time()
            gpu_tensor = cpu_tensor.to('cuda')
            torch.cuda.synchronize()
            end = time.time()
            results_pageable[cur_shift].append(end - start)

        # remove all tensor before the next iteration
        del gpu_tensor
        del cpu_tensor
        torch.cuda.empty_cache()

    # Pinned memory
    results_pinned = {}  # [shift] = list of time
    for cur_shift in range(SHIFT_START, SHIFT_END + 1):
        results_pinned[cur_shift] = []
        num_elements = 2**(cur_shift - 2)
        cpu_tensor = torch.randn(num_elements,
                                 dtype=torch.float32).pin_memory()

        for _ in range(WRAM_UP):
            gpu_tensor = cpu_tensor.to('cuda')
        for _ in range(REP):
            start = time.time()
            gpu_tensor = cpu_tensor.to('cuda')
            torch.cuda.synchronize()
            end = time.time()
            results_pinned[cur_shift].append(end - start)

        # remove all tensor before the next iteration
        del gpu_tensor
        del cpu_tensor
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
