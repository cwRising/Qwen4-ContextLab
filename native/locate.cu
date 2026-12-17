// Optional GPU parity check on the unmodified UTF-8 prompt, independent of inference.
#include "locate.h"
#include <cuda_runtime.h>
#include <iostream>
#include <iterator>
#include <string>

#define CHECK(expr) do { cudaError_t e = (expr); if (e != cudaSuccess) { \
    std::cerr << cudaGetErrorString(e) << "\n"; return 2; } } while (0)

using Offset = unsigned long long;
__global__ void locate(const char *buf, size_t n, const char *key, size_t k, Offset *out) {
    for (size_t i = blockIdx.x * blockDim.x + threadIdx.x;
         i + k <= n; i += blockDim.x * gridDim.x) {
        size_t j = 0;
        while (j < k && buf[i+j] == key[j]) ++j;
        if (j == k) atomicMin(out, static_cast<Offset>(i));
    }
}

int main(int argc, char **argv) {
    if (argc != 2 || !*argv[1]) return 2;
    const std::string key(argv[1]);
    const std::string buf(std::istreambuf_iterator<char>(std::cin), {});
    Offset answer = buf.size();
    const auto ref = first_match(buf.data(), buf.size(), key.data(), key.size());
    if (!buf.empty()) {
        char *d_buf, *d_key;
        Offset *d_offset;
        CHECK(cudaMalloc(&d_buf, buf.size()));
        CHECK(cudaMalloc(&d_key, key.size()));
        CHECK(cudaMalloc(&d_offset, sizeof(answer)));
        CHECK(cudaMemcpy(d_buf, buf.data(), buf.size(), cudaMemcpyHostToDevice));
        CHECK(cudaMemcpy(d_key, key.data(), key.size(), cudaMemcpyHostToDevice));
        CHECK(cudaMemcpy(d_offset, &answer, sizeof(answer), cudaMemcpyHostToDevice));
        locate<<<256,256>>>(d_buf,buf.size(),d_key,key.size(),d_offset);
        CHECK(cudaGetLastError());
        CHECK(cudaMemcpy(&answer,d_offset,sizeof(answer),cudaMemcpyDeviceToHost));
        CHECK(cudaFree(d_offset));
        CHECK(cudaFree(d_key));
        CHECK(cudaFree(d_buf));
    }
    if (answer != ref) { std::cerr << "GPU and CPU disagree\n"; return 3; }
    std::cout << "parity ok, offset " << (answer == buf.size() ? "absent" : std::to_string(answer)) << '\n';
}
