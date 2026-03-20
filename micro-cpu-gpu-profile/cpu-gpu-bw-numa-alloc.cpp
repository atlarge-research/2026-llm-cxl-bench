#include <cuda_runtime.h>
#include <iostream>
#include <chrono>
#include <numa.h>
#include <cmath>
#include <numeric>
#include <vector>


#define ITERATIONS 1000000
#define NUMA_NODE 1
#define DIR_H2D 1
#define DIR_D2H 2

#define CHECK_CUDA(call) checkCudaError(call, __FILE__, __LINE__)

void checkCudaError(cudaError_t error, const char *file, int line) {
    if (error != cudaSuccess) {
        std::cerr << "CUDA error at " << file << ":" << line << " - " << cudaGetErrorString(error) << std::endl;
        exit(EXIT_FAILURE);
    }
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


int main(int argc, char *argv[]) {
    long iterations = ITERATIONS;
    int numa_node = NUMA_NODE;
    int direction = 0;
    int size = 12;
    
    for (int i = 1; i < argc; ++i) {
        if (std::string(argv[i]) == "--iter" && i + 1 < argc) {
            iterations = std::stol(argv[++i]);
        } else if (std::string(argv[i]) == "--numa" && i + 1 < argc) {
            numa_node = std::stoi(argv[++i]);
        } else if (std::string(argv[i]) == "--direction" && i + 1 < argc) {
            if (std::string(argv[i + 1]) == "h2d") {
                direction = DIR_H2D;
            } else if (std::string(argv[i + 1]) == "d2h") {
                direction = DIR_D2H;
            } else {
                std::cerr << "Invalid direction specified. Use 'h2d' or 'd2h'." << std::endl;
                exit(EXIT_FAILURE);
            }
            i++;
        } else if (std::string(argv[i]) == "--size" && i + 1 < argc) {
            size = std::stoi(argv[++i]);
        } else if (std::string(argv[i]) == "--help") {
            std::cout << "Usage: " << argv[0] << " [OPTIONS]\n"
                      << "Options:\n"
                      << "  --iter <iterations>    Number of iterations (default: " << ITERATIONS << ")\n"
                      << "  --numa <numa_nodes>    In which node the memory is allocated  (default: " << NUMA_NODE << ")\n"
                      << "  --direction <dir>      Transfer direction: 'h2d' or 'd2h'\n"
                      << "  --size <size>          Size of the data transfer in power of 2\n"
                      << "  --help                 Display this help message\n";
            exit(EXIT_SUCCESS);
        } else {
            std::cerr << "Unknown option: " << argv[i] << std::endl;
            exit(EXIT_FAILURE);
        }
    }

    static_assert(sizeof(unsigned char) == 1, "Size of unsigned char is not 1 byte");

    unsigned char *h_data, *d_data;
    double cur_bandwidth, cur_time;

    double bandwidth[iterations];
   
    // Allocate host memory with numa-aware allocation
    size_t cur_size = long(1) << size;
    h_data = static_cast<unsigned char *>(numa_alloc_onnode(cur_size, numa_node));
    if (h_data == nullptr) {
        std::cerr << "NUMA allocation failed" << std::endl;
        exit(EXIT_FAILURE);
    }
    
    // Allocate device memory
    CHECK_CUDA(cudaMalloc(&d_data, cur_size));

    // Initialize host data
    for (size_t i = 0; i < cur_size; i++) {
        h_data[i] = i;
    }

    if (direction == DIR_H2D) {
        // Test Host to Device bandwidth
        for (long i = 0; i < iterations; i++) {
            auto start = std::chrono::high_resolution_clock::now();
            CHECK_CUDA(cudaMemcpy(d_data, h_data, cur_size, cudaMemcpyHostToDevice));
            CHECK_CUDA(cudaDeviceSynchronize());
            auto end = std::chrono::high_resolution_clock::now();
            cur_time = std::chrono::duration<double>(end - start).count();
            cur_bandwidth = (cur_size) / (cur_time * 1e9);
            bandwidth[i] = cur_bandwidth;
        }
    } else if (direction = DIR_D2H) {
        // Test Device to Host bandwidth
        for (long i = 0; i < iterations; i++) {
            auto start = std::chrono::high_resolution_clock::now();
            CHECK_CUDA(cudaMemcpy(h_data, d_data, cur_size, cudaMemcpyDeviceToHost));
            CHECK_CUDA(cudaDeviceSynchronize());
            auto end = std::chrono::high_resolution_clock::now();
            cur_time = std::chrono::duration<double>(end - start).count();
            cur_bandwidth = (cur_size) / (cur_time * 1e9);
            bandwidth[i] = cur_bandwidth;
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


    if (direction == DIR_H2D) {
        std::cout << "Host to Device Bandwidth: ";
    } else if (direction == DIR_D2H) {
        std::cout << "Device to Host Bandwidth: ";
    }
    double avg_bandwidth = std::accumulate(bandwidth, bandwidth + iterations, 0.0) / iterations;
    double sum_of_squares = std::accumulate(bandwidth, bandwidth + iterations, 0.0, 
        [avg_bandwidth](double acc, double val) {
            return acc + (val - avg_bandwidth) * (val - avg_bandwidth);
        });
    double stddev_bandwidth = std::sqrt(sum_of_squares / iterations);
    std::cout << avg_bandwidth << " GB/s (±" << stddev_bandwidth << " GB/s)" << std::endl;

    return 0;
}

