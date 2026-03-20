#include <iostream>
#include <numa.h>
#include <chrono>
#include <cstring>
#include <cmath>
#include <numeric>
#include <omp.h>

#define WARMUP 3
#define ITERATIONS 10
#define MIN_SHIFT 12
#define MAX_SHIFT 31 // maximum 2GiB, then we run out of memory
#define NUM_THREADS 1
#define CLEAR_CHACHE_SHIFT 28 // Write to this buffer to clear cache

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
    int s_node, d_node;
    double cur_time;

    int wram_up = WARMUP;
    int iterations = ITERATIONS;
    int min_shift = MIN_SHIFT;
    int max_shift = MAX_SHIFT;
    int num_threads = NUM_THREADS;
    int clear_cache_shift = CLEAR_CHACHE_SHIFT;

    // setup default values
    s_node = 0;
    d_node = 0;
    bool debug = false;

    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--src") == 0 && i + 1 < argc) {
            s_node = std::stoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--dst") == 0 && i + 1 < argc) {
            d_node = std::stoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--threads") == 0 && i + 1 < argc) {
            num_threads = std::stoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--debug") == 0) {
            debug = true;
        } else {
            std::cerr << "Invalid argument: " << argv[i] << std::endl;
            return 1;
        }
    }
    
    if (debug) {
        wram_up = 1;
        iterations = 3;
        min_shift = 12;
        max_shift = 28;
        clear_cache_shift = 28;
    }

    std::cout << "# Source Node: " << s_node << std::endl;
    std::cout << "# Destination Node: " << d_node << std::endl;
    std::cout << "# Warmup Iterations: " << wram_up << std::endl;
    std::cout << "# Measurement Iterations: " << iterations << std::endl;
    std::cout << "# Minimum Buffer Size Shift: " << min_shift << std::endl;
    std::cout << "# Maximum Buffer Size Shift: " << max_shift << std::endl;
    std::cout << "# Clear Cache Buffer Size Shift: " << clear_cache_shift << std::endl;
    std::cout << "# Debug Mode: " << (debug ? "Enabled" : "Disabled") << std::endl;

    double bandwidth[max_shift-min_shift+1][iterations];

    unsigned char *s_data_warm_up, *d_data_warm_up, *clear_cache_data;
    unsigned char *s_data[iterations];
    unsigned char *d_data[iterations];
    

    for (int cur_shift = min_shift; cur_shift <= max_shift; cur_shift++) {
        size_t cur_buf_size = (long) 1 << cur_shift;
        std::cout << cur_buf_size << std::endl;

        // TODO: allocate data at page bnoundaries
        s_data_warm_up = (unsigned char *) numa_alloc_onnode(cur_buf_size, s_node);
        d_data_warm_up = (unsigned char *) numa_alloc_onnode(cur_buf_size, d_node);
        clear_cache_data = (unsigned char *) numa_alloc_onnode((long) 1 << clear_cache_shift, s_node);

        for (int i = 0; i < iterations; i++) {
            s_data[i] = (unsigned char *) numa_alloc_onnode(cur_buf_size, s_node);
            d_data[i] = (unsigned char *) numa_alloc_onnode(cur_buf_size, d_node);
        }

        for (size_t i = 0; i < ((long) 1 << clear_cache_shift); i++) {
            clear_cache_data[i] = static_cast<unsigned char>(i & 0xFF);
        }
        for (size_t i = 0; i < cur_buf_size; i++) {
            s_data_warm_up[i] = static_cast<unsigned char>(i & 0xFF);
        }

        for (int iter = 0; iter < iterations; iter++) {
            for (size_t i = 0; i < cur_buf_size; i++) {
                s_data[iter][i] = static_cast<unsigned char>(i & 0xFF);
            }
        }
        
        // just add 1 to the clear cache arrray
        for (size_t i = 0; i < ((long) 1 << clear_cache_shift); i++) {
            clear_cache_data[i] += 1;
        }

        for (int i = 0; i < wram_up; i++) {
            memcpy(d_data_warm_up, s_data_warm_up, cur_buf_size);
        }

        omp_set_num_threads(10);
        #pragma omp parallel for schedule(static)
        for (int i = 0; i < iterations; i++) {
            auto start = std::chrono::high_resolution_clock::now();
            memcpy(d_data[i], s_data[i], cur_buf_size);
            auto end = std::chrono::high_resolution_clock::now();
            cur_time = std::chrono::duration<double>(end - start).count();
            bandwidth[cur_shift - min_shift][i] = (cur_buf_size) / (cur_time * 1e9);
        }
        
        numa_free(s_data_warm_up, cur_buf_size);
        numa_free(d_data_warm_up, cur_buf_size);
        numa_free(clear_cache_data, (long) 1 << clear_cache_shift);

        for (int i = 0; i < iterations; i++) {
            numa_free(s_data[i], cur_buf_size);
            numa_free(d_data[i], cur_buf_size);
        }
    }



    for (int cur_shift = min_shift; cur_shift <= max_shift; cur_shift++) {
        double sum = std::accumulate(bandwidth[cur_shift - min_shift], bandwidth[cur_shift - min_shift] + iterations, 0.0);
        double mean = sum / iterations;

        double sq_sum = std::inner_product(bandwidth[cur_shift - min_shift], bandwidth[cur_shift - min_shift] + iterations, bandwidth[cur_shift - min_shift], 0.0);
        double stddev = std::sqrt(sq_sum / iterations - mean * mean);

        std::cout << "Buffer size: " << humanReadableSize((long) 1 << cur_shift) << " bytes, "
                  << "Average Bandwidth: " << mean << " GB/s, "
                  << "Stddev: " << stddev << " GB/s" << std::endl;
    }

    return 0;
}

