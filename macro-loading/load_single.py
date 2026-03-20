import argparse
import torch
import time
import subprocess

parser = argparse.ArgumentParser(description="Load and move model to GPU")
parser.add_argument('--model_path', type=str, default="",
                    help='Path to the model')
args = parser.parse_args()

model_path = args.model_path

if model_path == "":
    model_path = '/home/zren9/llm-checkpoints/falcon-7b'

def exec_cmd(cmd):
    res = subprocess.run(cmd, stderr=subprocess.STDOUT, shell=True, check=True)
    if res.stdout != '':
        print('stdout:', res.stdout)

    if res.stderr:
        print('stderr:', res.stderr)

'''
enable numa balancing: echo 1 | sudo tee /proc/sys/kernel/numa_balancing 
'''
from transformers import AutoModelForCausalLM
import argparse


exec_cmd("echo 1 | sudo tee /proc/sys/vm/drop_caches > /dev/null")
start = time.time()
model = AutoModelForCausalLM.from_pretrained(model_path, device_map='cpu', torch_dtype=torch.float16)
end = time.time()
print(f"[RESULT] Model load storage to host memory: {end - start:.2f} seconds.")

time.sleep(3)
exec_cmd("echo 1 | sudo tee /proc/sys/vm/drop_caches > /dev/null")

start = time.time()
model.to('cuda')
end = time.time()
print(f"[RESULT] Model load host memory to GPU memory: {end - start:.2f} seconds.")


# time.sleep(10000)