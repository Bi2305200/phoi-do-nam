import ctypes as ct, os, sys
from pathlib import Path
import torch
from ctypes import c_void_p as ptr, c_float as fl, c_int as iv, c_size_t as sz, byref as ref


def ok(i):
    if i != 0:
        raise RuntimeError("CUDA result " + str(i))


dirs = []


def dll(folder, pattern):
    f = next(Path(folder).rglob(pattern)).resolve()
    dirs.append(os.add_dll_directory(str(f.parent)))
    os.environ["PATH"] = str(f.parent) + ";" + os.environ["PATH"]
    return ct.WinDLL(str(f))


rt = dll("gpu", "cudart64_12.dll")
blas = dll("gpu", "cublas64_12.dll")
builtins = dll("rtc", "nvrtc-builtins64_129.dll")
nv = dll("rtc", "nvrtc64_120_0.dll")
drv = ct.WinDLL("nvcuda.dll")
ok(rt.cudaSetDevice(0))
handle = ptr()
ok(blas.cublasCreate_v2(ref(handle)))
src = rb"""
__device__ float tofloat(unsigned short x){
 float f; asm("cvt.f32.f16 %0,%1;":"=f"(f):"h"(x));return f;
}
__device__ unsigned short tohalf(float x){
 unsigned short h; asm("cvt.rn.f16.f32 %0,%1;":"=h"(h):"f"(x));return h;
}
extern "C" __global__ void q5(unsigned char* q,unsigned short* p,int count,int mode){
 int i=blockIdx.x*blockDim.x+threadIdx.x;
 if(i>=count)return;
 int k=i>>5,j=i&31;
 unsigned char* a=q+k*(22+mode);
 float d=tofloat(*(unsigned short*)a);
 float mn=mode?tofloat(*(unsigned short*)(a+2)):-16.0f*d;
 unsigned char *h = a+2+mode;
 unsigned int hi=(h[j>>3]>>(j&7))&1;
 int val=((h[4+(j&15)]>>((j>>4)*4))&15)|(hi<<4);
 p[i]=tohalf(d*val+mn);
}
extern "C" __global__ void patch(unsigned short* in,unsigned short* out,int C,int H,int W,int offset,int count){
 int i=blockDim.x*blockIdx.x+threadIdx.x;
 if(i>=count)return;
 int t=(i/C),q=t%27,y=t/27+offset;
 int h=(y/W)%H-1+(q/3)%3,w=y%W-1+q%3,frame=(y/(H*W))+q/9;
 out[i]=(h>=0&&h<H&&w>=0&&w<W)?in[((frame*H+h)*W+w)*C+i%C]:0;
}
"""
if os.environ.get("BLOCK") == "1":
    src += Path("block.cu").read_bytes()
prog = ptr()
ok(nv.nvrtcCreateProgram(ref(prog), src, b"motion.cu", 0, None, None))
options = (ct.c_char_p * 1)(b"--gpu-architecture=compute_86")
res = nv.nvrtcCompileProgram(prog, 1, options)
if res:
    size = sz()
    nv.nvrtcGetProgramLogSize(prog, ref(size))
    err = ct.create_string_buffer(size.value)
    nv.nvrtcGetProgramLog(prog, err)
    print(err.value)
    ok(res)
size = sz()
ok(nv.nvrtcGetPTXSize(prog, ref(size)))
ptx = ct.create_string_buffer(size.value)
ok(nv.nvrtcGetPTX(prog, ptx))
module = ptr()
ok(drv.cuModuleLoadData(ref(module), ptx))


def kernel(name):
    fn = ptr()
    ok(drv.cuModuleGetFunction(ref(fn), module, name.encode()))

    def go(n, *args):
        vals = [i if isinstance(i, ptr) else iv(i) for i in args]
        addr = (ptr * len(vals))(*map(ct.addressof, vals))
        ok(drv.cuLaunchKernel(fn, (n + 255) // 256, 1, 1, 256, 1, 1, 0, None, addr, None))

    return go


unpack = kernel("q5")
patch = kernel("patch")


class Buffer:
    def __init__(self):
        self.p = ptr()
        self.size = 0

    def get(self, n):
        if n > self.size:
            if self.size:
                ok(rt.cudaFree(self.p))
            ok(rt.cudaMalloc(ref(self.p), sz(n)))
            self.size = n
        return self.p

    def upload(self, t):
        if isinstance(t, torch.Tensor):
            assert t.is_contiguous()
            a = t.data_ptr()
        else:
            a = t.ctypes.data
        dst = self.get(t.nbytes)
        ok(rt.cudaMemcpy(dst, ptr(a), sz(t.nbytes), 1))
        return dst


a, b, c, d = Buffer(), Buffer(), Buffer(), Buffer()
alpha, beta = fl(1), fl(0)


def gemm(weight, x, out, m, n, k):
    y = c.get(m * n * 4)
    ok(
        blas.cublasGemmEx(
            handle, 1, 0, n, m, k, ref(alpha), weight, 2, k, x, 2, k, ref(beta), y, 0, n, 68, 99
        )
    )
    ok(rt.cudaMemcpy(ptr(out.data_ptr()), y, sz(m * n * 4), 2))


def linear(self, x):
    m, k = x.numel() // x.shape[-1], x.shape[-1]
    n = self.out_features
    q = a.upload(self.gg.data)
    w = b.get(n * k * 2)
    unpack(n * k, q, w, n * k, 2 if self.gg.tensor_type.name == "Q5_1" else 0)
    inp = d.upload(x.contiguous().half())
    out = torch.empty((*x.shape[:-1], n))
    gemm(w, inp, out, m, n, k)
    return out.add_(self.bias)


def convolution(self, x):
    w = self.weight
    if (
        self.kernel_size != (3, 3, 3)
        or self.stride != (1, 1, 1)
        or x.shape[0] != 1
        or w.numel() > 55000000
    ):
        return self._conv_forward(
            x.contiguous(memory_format=torch.channels_last_3d), self.weight.float(), self.bias
        )
    _, ch, f, h, wi = x.shape
    count = (f - 2) * h * wi
    k = 27 * ch
    n = w.shape[0]
    out = torch.empty((count, n))
    inp = a.upload(x.permute(0, 2, 3, 4, 1).contiguous().half())
    mat = b.upload(w.permute(0, 2, 3, 4, 1).contiguous().half())
    chunk = max(128, min(16384, 96 * 1024 * 1024 // (k * 2)))
    for j in range(0, count, chunk):
        m = min(chunk, count - j)
        block = d.get(m * k * 2)
        patch(m * k, inp, block, ch, h, wi, j, m * k)
        gemm(mat, block, out[j : j + m], m, n, k)
    return out.add_(self.bias).reshape(1, f - 2, h, wi, n).permute(0, 4, 1, 2, 3)


if __name__ == "__main__":
    import gguf

    torch.set_num_threads(3)
    w = next(i for i in gguf.GGUFReader("ltx.gguf").tensors if i.tensor_type.name == "Q5_0")
    x = torch.randn(1, 256, 2048)
    t = type("layer", (), dict(gg=w, out_features=2048, bias=torch.zeros(2048)))()
    original = torch.nn.functional.linear(
        x, torch.from_numpy(gguf.quants.dequantize(w.data, w.tensor_type))
    )
    y = linear(t, x)
    print("relative error", ((y - original).std() / original.std()).item())
    conv = torch.nn.Conv3d(128, 128, 3, padding=(0, 1, 1))
    x = torch.randn(1, 128, 7, 16, 9)
    print("conv error", (conv(x) - convolution(conv, x)).std().item())
