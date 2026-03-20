#include <iostream>
#include <numa.h>
#include <chrono>
#include <cstring>
#include <cmath>
#include <numeric>

#define WARMUP 3
#define ITERATIONS 10
#define MIN_SHIFT 12
#define MAX_SHIFT 31 // maximum 2GiB, then we run out of memory
#define CLEAN_CACHE 28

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
    unsigned char *s_data, *d_data, *clean_cache_data;
    int s_node, d_node;
    double cur_time;

    int wram_up = WARMUP;
    int iterations = ITERATIONS;
    int min_shift = MIN_SHIFT;
    int max_shift = MAX_SHIFT;
    bool clean_cache = false;

    // setup default values
    s_node = 0;
    d_node = 0;
    bool debug = false;

    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--src") == 0 && i + 1 < argc) {
            s_node = std::stoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--dst") == 0 && i + 1 < argc) {
            d_node = std::stoi(argv[++i]);
        } else if (std::strcmp(argv[i], "--debug") == 0) {
            debug = true;
        } else if (std::strcmp(argv[i], "--clean-cache") == 0) {
            clean_cache = true;
        }else {
            std::cerr << "Invalid argument: " << argv[i] << std::endl;
            return 1;
        }
    }
    
    if (debug) {
        wram_up = 1;
        iterations = 3;
        min_shift = 12;
        max_shift = 28;
    }

    std::cout << "# Source Node: " << s_node << std::endl;
    std::cout << "# Destination Node: " << d_node << std::endl;
    std::cout << "# Warmup Iterations: " << wram_up << std::endl;
    std::cout << "# Measurement Iterations: " << iterations << std::endl;
    std::cout << "# Minimum Buffer Size Shift: " << min_shift << std::endl;
    std::cout << "# Maximum Buffer Size Shift: " << max_shift << std::endl;
    std::cout << "# Debug Mode: " << (debug ? "Enabled" : "Disabled") << std::endl;

    clean_cache_data = (unsigned char *) numa_alloc_onnode((long) 1 << CLEAN_CACHE, s_node);
    for (size_t i = 0; i < (long) 1 << CLEAN_CACHE; i++) {
            clean_cache_data[i] = static_cast<unsigned char>(i & 0xFF);
    }
    
    double bandwidth[max_shift-min_shift+1][iterations];
    for (int cur_shift = min_shift; cur_shift <= max_shift; cur_shift++) {
        size_t cur_buf_size = (long) 1 << cur_shift;
        std::cout << cur_buf_size << std::endl;

        // TODO: allocate data at page bnoundaries
        s_data = (unsigned char *) numa_alloc_onnode(cur_buf_size, s_node);
        d_data = (unsigned char *) numa_alloc_onnode(cur_buf_size, d_node);

        for (size_t i = 0; i < cur_buf_size; i++) {
            s_data[i] = static_cast<unsigned char>(i & 0xFF);
        }
        
        for (int i = -wram_up; i < iterations; i++) {
            if (clean_cache) {
                for (size_t i = 0; i < (long) 1 << CLEAN_CACHE; i++) {
                    clean_cache_data[i] += 1;
                }
            }
           
            auto start = std::chrono::high_resolution_clock::now();
            memcpy(d_data, s_data, cur_buf_size);
            auto end = std::chrono::high_resolution_clock::now();
            cur_time = std::chrono::duration<double>(end - start).count();
            // std::cout << "Time: " << cur_time << std::endl;
            if (i >= 0)
                bandwidth[cur_shift - min_shift][i] = (double)cur_buf_size/ (1024*1024*1024) / (cur_time);
        }

        std::cout << "Buffer size: " << humanReadableSize(cur_buf_size) << " bytes, Bandwidths: ";
        for (int i = 0; i < iterations; i++) {
            std::cout << bandwidth[cur_shift - min_shift][i] << " GB/s ";
        }
        std::cout << std::endl;
        
        numa_free(s_data, cur_buf_size);
        numa_free(d_data, cur_buf_size);
    }

    std::cout << "Results" << std::endl;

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

