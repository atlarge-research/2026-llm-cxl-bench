# cxl-llm

This reporistory is the 

## Microbenchmarks 

### Setup

#### Install Intel MLC:


#### Install MSR tools:

```bash
sudo apt install msr-tools
sudo modprobe msr
```

Then the msr registers can be read/write with:

```bash
# read
sudo rdmsr -p [core-id] [msr address]
# write
sudo wrmsr -p [core-id] [msr address] [value]
```
Note: 

#### Install AMD uPerf

#### Prepare CUDA environments

```bash
```

### Setup environment

```bash
# Disable hyperthreading
# Disable boost
```

### Memory Baseline Performance

First disble hardware prefetcher manually

Set up huge pages

#### Idle latency

```bash
# Disable hardware prefetcher before running
sudo ../utils/disable-prefetcher.sh
# run the experiments
python3 micro-idle-lat.py --run --plot > micro-idle-lat.log
```

#### Read bandwidth

```bash
# Disable hardware prefetcher before running
sudo ../utils/disable-prefetcher.sh
# run the experiments
python3 micro-bw-matrix.py --run --plot > micro-bw-matrix.log
```

#### Bandwidth

#### Loaded bandwidth

### CPU-GPU Transfer Performance


## Case Study: Model Loading

```bash
sudo apt install git-lfs
git lfs install
git clone https://huggingface.co/tiiuae/falcon-7b
```

## TODO
Add install psutil for python