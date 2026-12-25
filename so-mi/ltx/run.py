import time, sys, os

t0 = time.monotonic()


def log(*a):
    print(round(time.monotonic() - t0, 2), *a, flush=True)


import gguf, torch, numpy as np, math, types, json, warnings
import torch.nn.functional as F

torch.set_num_threads(6)
from diffusers import LTXVideoTransformer3DModel
from diffusers.loaders.single_file_utils import convert_ltx_transformer_checkpoint_to_diffusers
import numba

numba.set_num_threads(5)
LUT = np.arange(65536, dtype=np.uint16).view(np.float16).astype(np.float32)


@numba.njit(cache=True, parallel=True)
def unq(a, d, tbl, ext):
    for k in numba.prange(a.shape[0]):
        shift = 2 if ext else 0
        scale = tbl[int(a[k, 0]) + 256 * int(a[k, 1])]
        mn = tbl[int(a[k, 2]) + 256 * int(a[k, 3])] if ext else np.float32(-16) * scale
        hi = (
            int(a[k, 2 + shift])
            | (int(a[k, 3 + shift]) << 8)
            | (int(a[k, 4 + shift]) << 16)
            | (int(a[k, 5 + shift]) << 24)
        )
        for j in range(16):
            pack = int(a[k, 6 + shift + j])
            lo_val = (pack & 15) | (((hi >> j) & 1) << 4)
            hi_val = (pack >> 4) | (((hi >> (j + 16)) & 1) << 4)
            d[k, j] = np.float32(lo_val) * scale + mn
            d[k, 16 + j] = np.float32(hi_val) * scale + mn


def arr(t):
    q = t.tensor_type.name
    if q in ("Q5_0", "Q5_1"):
        b = t.data.reshape(-1, 24 if q == "Q5_1" else 22)
        out = np.empty((len(b), 32), np.float32)
        unq(b, out, LUT, q == "Q5_1")
        return torch.from_numpy(out.reshape(t.data.shape[0], -1))
    return torch.from_numpy(gguf.quants.dequantize(t.data, t.tensor_type).copy())


def lin(self, x):
    return F.linear(x, arr(self.gg), self.bias)


def build():
    reader = gguf.GGUFReader("ltx.gguf")
    params = convert_ltx_transformer_checkpoint_to_diffusers({t.name: t for t in reader.tensors})
    with torch.device("meta"):
        model = LTXVideoTransformer3DModel.from_config(json.load(open("dit.txt")))
    model.eval()
    tested = set()
    for k, p in list(model.named_parameters()):
        m, _, name = k.rpartition(".")
        mod = model.get_submodule(m)
        t = params.pop(k)
        if t.tensor_type.name.startswith("Q5"):
            assert isinstance(mod, torch.nn.Linear)
            mod.gg = t
            mod.forward = types.MethodType(lin, mod)
            if t.tensor_type.name not in tested:
                z = arr(t)
                ref = torch.from_numpy(gguf.quants.dequantize(t.data[:8], t.tensor_type))
                assert z.shape == p.shape and torch.allclose(z[:8], ref, atol=1e-7)
                tested.add(t.tensor_type.name)
        else:
            setattr(mod, name, torch.nn.Parameter(arr(t).reshape(p.shape), requires_grad=False))
    log("ready", list(params.keys())[:5])
    return model


@torch.inference_mode()
def sample(model, key, dest, seed=621, f=6, fps=18, w=416):
    torch.manual_seed(seed)
    cond = torch.load(key + str(w) + ".pt", weights_only=True)
    h, w = cond.shape[-2:]
    emb = torch.load(key + "-emb.pt", weights_only=True)
    sigmas = [1.0, 0.9937, 0.9875, 0.9812, 0.975, 0.9094, 0.725, 0.4219, 0.0]
    n = h * w
    x = torch.randn((1, f * n, 128))
    fixed = cond.flatten(2).transpose(1, 2)
    x[:, :n] = fixed
    times = torch.ones((1, n * f))
    times[:, :n] = 0.0
    coords = (
        torch.stack(torch.meshgrid(torch.arange(f), torch.arange(h), torch.arange(w), indexing="ij"))
        .reshape(1, 3, -1)
        .float()
    )
    coords[:, 0] = (coords[:, 0] * 8 - 7).clamp_min(0.0) / fps
    coords[:, 1:] *= 32.0
    log(key, "start", seed, f, fps, x.shape, emb.shape)
    for i, (s, next_s) in enumerate(zip(sigmas, sigmas[1:])):
        if os.environ.get("BLOCK") == "1":
            import block

            vel = block.predict(model, x, emb, s, coords, n)
        else:
            vel = model(
                hidden_states=x,
                encoder_hidden_states=emb,
                timestep=times * (s * 1000.0),
                encoder_attention_mask=torch.ones(emb.shape[:2]),
                num_frames=f,
                height=h,
                width=w,
                video_coords=coords,
                return_dict=False,
            )[0]
        est = x - s * vel
        x = est * (1 - next_s) + next_s * torch.randn_like(est) if next_s else est
        x[:, :n] = fixed
        z = x.transpose(1, 2).reshape(1, 128, f, h, w).contiguous()
        log(
            key,
            i,
            "std",
            round(est[:, n:].std().item(), 4),
            "delta",
            round((z[:, :, 1:] - z[:, :, :-1]).std().item(), 4),
        )
        assert torch.isfinite(x).all()
        if i in (5, 6):
            torch.save(z, dest + "-pass" + str(i) + ".pt")
    torch.save(z, dest + ".pt")
    log(dest, "saved")


if __name__ == "__main__":
    if os.environ.get("FAST") == "1":
        import fast

        lin = fast.linear
    m = build()
    for item in sys.argv[1:]:
        k, name, *params = item.split(",")
        sample(m, k, name, *map(int, params))
