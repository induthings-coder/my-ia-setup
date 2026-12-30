// Isolate the two Basalt projections. One thread, no model files, no device.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
#include <cstdint>

#define DECLARE(NS) namespace basalt::kernels::NS { \
void mxfp4_256_down_rows_base(const uint8_t*,size_t,int,const void* const*,int,float* const*,int,int); \
void mxfp4_256_sparse_down_rows(const uint8_t*,int,int,const float* const*,int,float* const*,int,int); }
DECLARE(cpu_stock)
DECLARE(cpu_avx2)
using namespace basalt::kernels;
constexpr int H=768, F=4096, stride=H/32*17, bytes=F*stride, experts=40;
using Clock=std::chrono::steady_clock;

int main(){
    std::mt19937 rng(527);
    std::vector<uint8_t> weights(experts*bytes+4096);
    alignas(64) uint8_t q[4][H/32*34];
    const void* input[4];
    float hidden[4][F];
    const float* ff[4];
    float result[2][4][F];
    float* dest[2][4];
    for(int t=0;t<4;t++){
        for(auto& x:q[t]) x=rng();
        for(int i=0;i<H/32;i++){q[t][34*i]=0; q[t][34*i+1]=0x20;}
        input[t]=q[t]; ff[t]=hidden[t];
        for(int v:{0,1}) dest[v][t]=result[v][t];
    }
    puts("projection,nt,nonzero_percent,experts,block,stock_us,avx2_us");
    for(int density:{-1,5,18,50}){
        const bool up=density<0;
        for(auto& x:weights) x=rng();
        if(up){
            for(int i=0;i<experts*bytes;i+=17) weights[i]=119+rng()%8;
        }else{
            for(int i=0;i<experts*bytes;i+=H*17)
                for(int j=0;j<H;j++) weights[i+j]=119+rng()%8;
            for(auto& row:hidden) for(float& x:row) x=int(rng()%100)<density ? float(1+rng()%100)/50 : 0;
        }
        for(int nt:{1,2,3,4}){
            auto run=[&](int v,int expert){
                auto* w=weights.data()+expert*bytes;
                if(up){
                    auto dot=v?cpu_avx2::mxfp4_256_down_rows_base:cpu_stock::mxfp4_256_down_rows_base;
                    for(int i=0;i<F;i+=255) dot(w,stride,H,input,nt,dest[v],i,std::min(i+255,F));
                }else{
                    auto dot=v?cpu_avx2::mxfp4_256_sparse_down_rows:cpu_stock::mxfp4_256_sparse_down_rows;
                    for(int i=0;i<H;i+=128) dot(w,H,F,ff,nt,dest[v],i,i+128);
                }
            };
            for(int i=0;i<experts;i++){
                std::memset(result[0],0,sizeof result[0]);
                std::memset(result[1],255,sizeof result[1]);
                run(0,i); run(1,i);
                for(int t=0;t<nt;t++){
                    const int n=up?F:H;
                    if(std::memcmp(result[0][t],result[1][t],n*sizeof(float))) return 2;
                    for(int j=0;j<n;j++) if(!std::isfinite(result[0][t][j])) return 3;
                }
            }
            if(nt>2) continue;
            for(int count:{1,experts}){
                const int sweeps=count==1?16:1;
                for(int b=0;b<6;b++){
                    double us[2]={};
                    for(int order:{0,1,1,0}){
                        int v=order^(b&1);
                        auto start=Clock::now();
                        for(int i=0;i<sweeps;i++) for(int e=0;e<count;e++) run(v,e);
                        us[v]+=std::chrono::duration<double,std::micro>(Clock::now()-start).count()/(2*count*sweeps);
                    }
                    std::printf("%s,%d,%d,%d,%d,%.3f,%.3f\n",up?"up":"down",nt,density,count,b,us[0],us[1]);
                }
            }
        }
    }
    std::fprintf(stderr,"Bitwise comparisons passed: %d\n",4*4*experts);
}
