#include <iostream>
#include <chrono>
#include <vector>
#include <cstring>

void testBandwidth(size_t chunkSize, int repetitions) {
    const size_t dataSize = 1024 * 1024 * 100; // 100 MB
    std::vector<char> src(dataSize, 'a');
    std::vector<char> dst(dataSize, 'b');

    double totalDuration = 0.0;

    for (int i = 0; i < repetitions; ++i) {
        auto start = std::chrono::high_resolution_clock::now();
        for (size_t offset = 0; offset < dataSize; offset += chunkSize) {
            std::memcpy(dst.data() + offset, src.data() + offset, chunkSize);
        }
        auto end = std::chrono::high_resolution_clock::now();
        std::chrono::duration<double> duration = end - start;
        totalDuration += duration.count();
    }

    double averageDuration = totalDuration / repetitions;
    double bandwidth = (dataSize / (1024.0 * 1024.0)) / averageDuration; // MB/s

    std::cout << "Chunk Size: " << chunkSize << " bytes, "
              << "Average Duration: " << averageDuration << " seconds, "
              << "Bandwidth: " << bandwidth << " MB/s" << std::endl;
}

int main() {
    std::vector<size_t> chunkSizes = {64, 256, 1024, 4096, 16384, 65536};
    int repetitions = 5;

    for (size_t chunkSize : chunkSizes) {
        testBandwidth(chunkSize, repetitions);
    }

    return 0;
}