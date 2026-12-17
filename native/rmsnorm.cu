// FP32 row-wise RMSNorm. One block per row, columns divisible by four.
#include <cuda_runtime.h>
#include <vector>
#include <random>
#include <cstdio>
#include <cstdlib>
#include <cmath>

#define CUDA(call) do { auto err=(call); if (err != cudaSuccess) { \
  std::fprintf(stderr,"%s at line %d\n", cudaGetErrorString(err),__LINE__); std::exit(2); } } while(0)

constexpr int threads=256;
constexpr float epsilon=1e-6f;

__device__ float warp_sum(float x) {
    for (int offset=16; offset; offset/=2)
        x+=__shfl_down_sync(0xffffffff,x,offset);
    return x;
}

template<bool vectorized>
__global__ void rms(const float *x, const float *weight,float *out,int width) {
    int t=threadIdx.x;
    x+=size_t(blockIdx.x)*width;
    out+=size_t(blockIdx.x)*width;
    float total=0;
    __shared__ float shared[threads];
    if constexpr (vectorized) {
        auto input=reinterpret_cast<const float4*>(x);
        for(int j=t;j<width/4;j+=threads) {
            float4 a=input[j];
            total+=a.x*a.x+a.y*a.y+a.z*a.z+a.w*a.w;
        }
        total=warp_sum(total);
        if(t%32==0) shared[t/32]=total;
        __syncthreads();
        if(t<32) {
            float v=warp_sum(t<threads/32 ? shared[t] : 0.f);
            if(t==0) shared[0]=v;
        }
        __syncthreads();
    } else {
        for(int j=t;j<width;j+=threads) total+=x[j]*x[j];
        shared[t]=total;
        __syncthreads();
        for(int step=threads/2;step;step/=2){
            if(t<step) shared[t]+=shared[t+step];
            __syncthreads();
        }
    }
    float scale=rsqrtf(shared[0]/width+epsilon);
    for(int j=t;j<width;j+=threads) out[j]=x[j]*weight[j]*scale;
}

template<bool fast>
void bench(float *x,float *w,float *y,int rows,int cols,const std::vector<float>& ref) {
    std::vector<float> got(ref.size());
    for(int i=0;i<5;i++) rms<fast><<<rows,threads>>>(x,w,y,cols);
    CUDA(cudaGetLastError());
    CUDA(cudaMemcpy(got.data(),y,got.size()*sizeof(float),cudaMemcpyDeviceToHost));
    double error=0;
    for(size_t i=0;i<got.size();i++){
        if(!std::isfinite(got[i])) std::exit(3);
        error=std::max(error,std::abs(double(got[i])-ref[i]));
    }
    if(error>1e-4){std::fprintf(stderr,"Mismatch %g\n",error); std::exit(3);}
    cudaEvent_t a,b;
    CUDA(cudaEventCreate(&a)); CUDA(cudaEventCreate(&b));
    CUDA(cudaEventRecord(a));
    for(int i=0;i<100;i++) rms<fast><<<rows,threads>>>(x,w,y,cols);
    CUDA(cudaGetLastError());
    CUDA(cudaEventRecord(b)); CUDA(cudaEventSynchronize(b));
    float ms;
    CUDA(cudaEventElapsedTime(&ms,a,b));
    std::printf("%s,%d,%d,%.8f,%.8g\n",fast?"float4_warp":"scalar_tree",rows,cols,ms/100,error);
    CUDA(cudaEventDestroy(a)); CUDA(cudaEventDestroy(b));
}

int main(){
    constexpr int rows=1024, cols=4096;
    std::vector<float> data(rows*cols),weights(cols),ref(rows*cols);
    std::mt19937 rng(42);
    std::uniform_real_distribution<float> sample(-1,1);
    for(auto &v:data) v=sample(rng);
    for(auto &v:weights) v=1+sample(rng);
    for(int i=0;i<rows;i++){
        double sum=0;
        for(int j=0;j<cols;j++){double v=data[i*cols+j];sum+=v*v;}
        double s=1/std::sqrt(sum/cols+epsilon);
        for(int j=0;j<cols;j++)ref[i*cols+j]=data[i*cols+j]*s*weights[j];
    }
    float *x,*w,*y;
    CUDA(cudaMalloc(&x,data.size()*sizeof(float)));
    CUDA(cudaMalloc(&w,cols*sizeof(float)));
    CUDA(cudaMalloc(&y,data.size()*sizeof(float)));
    CUDA(cudaMemcpy(x,data.data(),data.size()*sizeof(float),cudaMemcpyHostToDevice));
    CUDA(cudaMemcpy(w,weights.data(),cols*sizeof(float),cudaMemcpyHostToDevice));
    std::puts("kernel,rows,cols,ms_per_launch,max_abs_error");
    bench<false>(x,w,y,rows,cols,ref);
    bench<true>(x,w,y,rows,cols,ref);
    CUDA(cudaFree(x)); CUDA(cudaFree(w)); CUDA(cudaFree(y));
}
