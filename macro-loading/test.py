import torch

# Step 1: Create a tensor on the GPU
gpu_tensor = torch.randn(10, 10, device='cuda')

# Step 2: Move the tensor from GPU to CPU with pinned memory
cpu_pinned_tensor = gpu_tensor.to('cpu').pin_memory()