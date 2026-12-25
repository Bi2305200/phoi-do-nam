
typedef unsigned short Half;
__device__ float reduce(float a,bool maxop,float* buff){
 int j=threadIdx.x;
 buff[j]=a;
 __syncthreads();
 #pragma unroll
 for(int k=128;k>0;k>>=1){
  if(j<k)buff[j]=maxop?fmaxf(buff[j],buff[j+k]):buff[j]+buff[j+k];
  __syncthreads();
 }
 float y=buff[0];
 __syncthreads();
 return y;
}
extern "C" __global__ void bnorm(float* x,Half* out,float* normw,float* cos,float* sin,float* ada,int cutoff,int off){
 __shared__ float tmp[256];
 int i=threadIdx.x,r=blockIdx.x;
 float acc=0.f;
 for(int j=i;j<2048;j+=256){
  float a=x[r*2048+j];
  acc+=a*a;
 }
 float s=rsqrtf(reduce(acc,false,tmp)*(1.f/2048.f)+(normw?1e-5f:1e-6f));
 for(int j=i;j<2048;j+=256){
  int id=r*2048+j;
  float a=x[id]*s;
  if(normw){
   a*=normw[j];
   if(cos){
    float b=x[id^1]*s*normw[j^1];
    a=a*cos[id]+((j&1)?b:-b)*sin[id];
   }
  }else{
   int idx=((r>=cutoff)*6+off)*2048+j;
   a=a*(1.f+ada[idx+2048])+ada[idx];
  }
  out[id]=tohalf(a);
 }
}
extern "C" __global__ void bias(float* x,float* b,Half* out,int n,int width,int mode){
 int i=blockIdx.x*blockDim.x+threadIdx.x;
 if(i>=n)return;
 float a=x[i]+b[i%width];
 if(mode==0)x[i]=a;
 else {
  if(mode==2)a=0.5f*a*(1.f+tanhf(0.79788456f*a*(1.f+0.044715f*a*a)));
  out[i]=tohalf(a);
 }
}
extern "C" __global__ void skip(float* x,float* add,float* ada,int cutoff,int off,int n){
 int i=blockIdx.x*blockDim.x+threadIdx.x;
 if(i<n) x[i]+=add[i]*(off<0?1.0f:ada[((i>=cutoff*2048)*6+off)*2048+i%2048]);
}
extern "C" __global__ void soft(Half* scores,int width){
 __shared__ float tmp[256];
 int j=threadIdx.x;
 Half* x=scores+blockIdx.x*width;
 float hi=-1e30f;
 for(int i=j;i<width;i+=256)x[i]=tohalf(fminf(fmaxf(tofloat(x[i]),-65000.f),65000.f));
 for(int i=j;i<width;i+=256)hi=fmaxf(hi,tofloat(x[i]));
 hi=reduce(hi,true,tmp);
 float acc=0.f;
 for(int i=j;i<width;i+=256)acc+=__expf(tofloat(x[i])-hi);
 float s=1.f/reduce(acc,false,tmp);
 for(int i=j;i<width;i+=256)x[i]=tohalf(__expf(tofloat(x[i])-hi)*s);
}
