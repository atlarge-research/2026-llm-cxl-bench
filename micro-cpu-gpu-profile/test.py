
import argparse
import subprocess
import time
import os
import psutil # this need to be installed

# TODO: add the following script to notes

def exec_cmd_background(cmd):
    p = subprocess.Popen(
        cmd,
        #stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=True)
    return p

def kill_process_and_children(pid):
    try:
        parent = psutil.Process(pid)
        children = parent.children(recursive=True)
        for child in children:
            child.kill()
        parent.kill()
    except psutil.NoSuchProcess:
        pass
    
    time.sleep(1)
    status = True
    while status:
        status = False
        try:
            status = status or (parent.status() == 'running')
        except:
            pass
        for child in children:
            try:
                status = status or (child.status() == 'running')
            except:
                pass

bench_cmd = f'./cpu-gpu-bw --iter 1000000 --numa 0 --direction h2d --size 23'
process = exec_cmd_background(bench_cmd)
print(f"Process ID: {process.pid}")
assert process.poll() is None # make sure that our process is still running
kill_process_and_children(process.pid)

print("Current processes is terminated, execute next command")

