#include <cuda_runtime.h>
#include <iostream>
#include <chrono>
#include <numa.h>
#include <cmath>
#include <numeric>
#include <vector>
#include <thread>


#define ITERATIONS 10
#define MIN_SHIFT 12
#define MAX_SHIFT 32 //32
#define NUMA_NODES 3
#define WARMUP 3
#define NUM_THREADS 1

#define CHECK_CUDA(call) checkCudaError(call, __FILE__, __LINE__)

void checkCudaError(cudaError_t error, const char *file, int line) {
    if (error != cudaSuccess) {
        std::cerr << "CUDA error at " << file << ":" << line << " - " << cudaGetErrorString(error) << std::endl;
        exit(EXIT_FAILURE);
    }
}

void print_time_stamp() {
    auto now = std::chrono::system_clock::now();
    auto microseconds_since_epoch = std::chrono::duration_cast<std::chrono::microseconds>(now.time_since_epoch()).count();

    std::cout << microseconds_since_epoch << " us" << std::endl;
}

std::string humanReadableSize(size_t bytes) {
    const char* suffixes[] = {"B", "KiB", "MiB", "GiB", "TiB"};
    size_t suffixIndex = 0;
    double readableSize = static_cast<double>(bytes);

    while (readableSize >= 1024 && suffixIndex < 4) {
        readableSize /= 1024;
        ++suffixIndex;
    }

    char buffer[50];
    snprintf(buffer, sizeof(buffer), "%.2f %s", readableSize, suffixes[suffixIndex]);
    return std::string(buffer);
}

double calculateAverage(const std::vector<double>& values) {
    double sum = std::accumulate(values.begin(), values.end(), 0.0);
    return sum / values.size();
}

double calculateStdDev(const std::vector<double>& values, double mean) {
    double sum = 0.0;
    for (double value : values) {
        sum += (value - mean) * (value - mean);
    }
    return std::sqrt(sum / values.size());
}


int main(int argc, char* argv[]) {
    static_assert(sizeof(unsigned char) == 1, "Size of unsigned char is not 1 byte");

    int iterations = ITERATIONS;
    int min_shift = MIN_SHIFT;
    int max_shift = MAX_SHIFT;
    int warmup = WARMUP;
    int num_stream = NUM_THREADS;

    for (int i = 1; i < argc; ++i) {
        if (std::string(argv[i]) == "--iter" && i + 1 < argc) {
            iterations = std::stoi(argv[++i]);
        } else if (std::string(argv[i]) == "--min_shift" && i + 1 < argc) {
            min_shift = std::stoi(argv[++i]);
        } else if (std::string(argv[i]) == "--max_shift" && i + 1 < argc) {
            max_shift = std::stoi(argv[++i]);
        } else if (std::string(argv[i]) == "--warmup" && i + 1 < argc) {
            warmup = std::stoi(argv[++i]);
        } else if (std::string(argv[i]) == "--num_stream" && i + 1 < argc) {
            num_stream = std::stoi(argv[++i]);
        } else {
            std::cerr << "Usage: " << argv[0] << " [--iter iterations] [--min_shift min_shift] [--max_shift max_shift]" << std::endl;
            exit(EXIT_FAILURE);
        }
    }

    std::cout << "Running with the following parameters:" << std::endl;
    std::cout << "    Iterations: " << iterations << std::endl;
    std::cout << "    Min Shift: " << min_shift << std::endl;
    std::cout << "    Max Shift: " << max_shift << std::endl;
    std::cout << "    Warmup: " << warmup << std::endl;
    std::cout << "    Number of Streams: " << num_stream << std::endl;

    unsigned char *h_data, *d_data;
    double cur_bandwidth, cur_time;
    cudaStream_t stream[num_stream];

    double bandwidth_h2d[NUMA_NODES][max_shift - min_shift + 1][iterations];
    double bandwidth_d2h[NUMA_NODES][max_shift - min_shift + 1][iterations];

    for (int i = 0; i < num_stream; i++) {
        CHECK_CUDA(cudaStreamCreate(&stream[i]));
    }

    for (int cur_numa_node = 0; cur_numa_node < NUMA_NODES; cur_numa_node++){
        for (int shift = min_shift; shift <= max_shift; shift++){
            // Allocate host memory with numa-aware allocation
            size_t cur_size = long(1) << shift;
            h_data = static_cast<unsigned char *>(numa_alloc_onnode(cur_size*num_stream, cur_numa_node));
            if (h_data == nullptr) {
                std::cerr << "NUMA allocation failed" << std::endl;
                exit(EXIT_FAILURE);
            }

            // Allocate device memory
            CHECK_CUDA(cudaMalloc(&d_data, cur_size*num_stream));

            // Initialize host data
            for (size_t i = 0; i < cur_size * num_stream; i++) {
                h_data[i] = i;
            }

            // Test Host to Device bandwidth
            for (int i = 0-WARMUP; i < iterations; i++) {
                auto start = std::chrono::high_resolution_clock::now();
                for (int j = 0; j < num_stream; j++) {
                    std::cout << "Stream start" << j << std::endl;
                    print_time_stamp();
                    // CHECK_CUDA(cudaMemcpyAsync(d_data + j*cur_size, h_data + j*cur_size, cur_size, cudaMemcpyHostToDevice, stream[j]));
                    cudaMemcpyAsync(d_data + j*cur_size, h_data + j*cur_size, cur_size, cudaMemcpyHostToDevice, stream[j]);
                    std::cout << "Stream end" << j << std::endl;
                    print_time_stamp();
                }

                for (int j = 0; j < num_stream; j++) {
                    CHECK_CUDA(cudaStreamSynchronize(stream[j]));
                }
                // CHECK_CUDA(cudaMemcpy(d_data, h_data, cur_size, cudaMemcpyHostToDevice));
                // CHECK_CUDA(cudaDeviceSynchronize());
                auto end = std::chrono::high_resolution_clock::now();
                if (i >= 0){
                    cur_time = std::chrono::duration<double>(end - start).count();
                    cur_bandwidth = (double)(cur_size)/ (1204*1024*1024) / cur_time;
                    cur_bandwidth *= num_stream;
                    bandwidth_h2d[cur_numa_node][shift - min_shift][i] = cur_bandwidth;
                }
                
            }

            std::this_thread::sleep_for(std::chrono::seconds(1));
            

            // Test Device to Host bandwidth
            for (int i = 0 - WARMUP; i < iterations; i++) {
                auto start = std::chrono::high_resolution_clock::now();
                for (int j = 0; j < num_stream; j++) {
                    CHECK_CUDA(cudaMemcpyAsync(h_data + j*cur_size, d_data + j*cur_size, cur_size, cudaMemcpyDeviceToHost, stream[j]));
                }
                for (int j = 0; j < num_stream; j++) {
                    CHECK_CUDA(cudaStreamSynchronize(stream[j]));
                }
                // CHECK_CUDA(cudaMemcpy(h_data, d_data, cur_size, cudaMemcpyDeviceToHost));
                // CHECK_CUDA(cudaDeviceSynchronize());
                auto end = std::chrono::high_resolution_clock::now();
                if (i >= 0){
                    cur_time = std::chrono::duration<double>(end - start).count();
                    cur_bandwidth = (double)(cur_size)/ (1204*1024*1024) / cur_time;
                    cur_bandwidth *= num_stream;
                    bandwidth_d2h[cur_numa_node][shift - min_shift][i] = cur_bandwidth;
                }
            }

            // // Print results
            // std::cout << "NUMA Node: " << cur_numa_node << std::endl;
            // std::cout << "    Size: " << humanReadableSize(cur_size) << std::endl;
            // std::cout << "    Host to Device Bandwidth: " << bandwidth_h2d << " GB/s" << std::endl;
            // std::cout << "    Device to Host Bandwidth: " << bandwidth_d2h << " GB/s" << std::endl;


            // Clean up
            numa_free(h_data, cur_size); 
            CHECK_CUDA(cudaFree(d_data));
            std::this_thread::sleep_for(std::chrono::seconds(1)); // Sleep some time for the dealloc to take effect
        }
    }


    // Print all data
    for (int cur_numa_node = 0; cur_numa_node < NUMA_NODES; cur_numa_node++) {
        std::cout << "NUMA Node: " << cur_numa_node << std::endl;
        for (int shift = min_shift; shift <= max_shift; shift++) {
            size_t cur_size = long(1) << shift;
            std::cout << "    Size: " << humanReadableSize(cur_size) << std::endl;

            std::cout << "    H2D: ";
            for (int i = 0; i < iterations; i++) {
                std::cout << bandwidth_h2d[cur_numa_node][shift - min_shift][i] << " ";
            }
            std::cout << "GiB/s" << std::endl;

            std::cout << "    D2H: ";
            for (int i = 0; i < iterations; i++) {
                std::cout << bandwidth_d2h[cur_numa_node][shift - min_shift][i] << " ";
            }
            std::cout << "GiB/s" << std::endl << std::endl;

            // for (int i = 0; i < iterations; i++) {
            //     double cur_bandwidth_h2d = bandwidth_h2d[cur_numa_node][shift - min_shift][i];
            //     double cur_bandwidth_d2h = bandwidth_d2h[cur_numa_node][shift - min_shift][i];
            //     std::cout << "    Iteration: " << i + 1 << std::endl;
            //     std::cout << "        Host to Device Bandwidth: " << cur_bandwidth_h2d << " GB/s" << std::endl;
            //     std::cout << "        Device to Host Bandwidth: " << cur_bandwidth_d2h << " GB/s" << std::endl;
            // }
        }
    }

    std::cout << std::endl << "STATISTICS" << std::endl << std::endl;
    
    // Print averages and standard deviations
    for (int cur_numa_node = 0; cur_numa_node < NUMA_NODES; cur_numa_node++) {
        std::cout << "NUMA Node: " << cur_numa_node << std::endl;
        for (int shift = min_shift; shift <= max_shift; shift++) {
            size_t cur_size = long(1) << shift;
            std::vector<double> bandwidth_h2ds(iterations);
            std::vector<double> bandwidth_d2hs(iterations);

            for (int i = 0; i < iterations; i++) {
                bandwidth_h2ds[i] = bandwidth_h2d[cur_numa_node][shift - min_shift][i];
                bandwidth_d2hs[i] = bandwidth_d2h[cur_numa_node][shift - min_shift][i];
            }

            double h2d_avg = calculateAverage(bandwidth_h2ds);
            double h2d_std = calculateStdDev(bandwidth_h2ds, h2d_avg);
            double d2h_avg = calculateAverage(bandwidth_d2hs);
            double d2h_std = calculateStdDev(bandwidth_d2hs, d2h_avg);

            
            std::cout << "    Size: " << humanReadableSize(cur_size) << std::endl;
            std::cout << "    H2D: " << h2d_avg << " (" << h2d_std << ") " << " GB/s" << std::endl;
            std::cout << "    D2H: " << d2h_avg << " (" << d2h_std << ") " << " GB/s" << std::endl;
            std::cout << std::endl;
            // std::cout << "    Host to Device Bandwidth Std Dev: " << h2d_std << " GB/s" << std::endl;
            // std::cout << "    Device to Host Bandwidth Average: " << d2h_avg << " GB/s" << std::endl;
            // std::cout << "    Device to Host Bandwidth Std Dev: " << d2h_std << " GB/s" << std::endl;
        }
    }

    return 0;
}

