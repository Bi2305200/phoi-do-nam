import os

os.environ["BLOCK"] = "1"
import fast as f
from fast import ptr, ct, rt, blas, alpha, beta, handle, ok, ref, sz, fl, Buffer
import torch

norm, bias, skip, soft = map(f.kernel, ["bnorm", "bias", "skip", "soft"])
buffers = {}


def buf(k):
    if k not in buffers:
        buffers[k] = Buffer()
    return buffers[k]


def cp(k, x):
    return buf(k).upload(x.contiguous())


def alloc(k, size):
    return buf(k).get(size)


null = ptr()
att_scale = fl(0.125)


def addptr(p, n):
    return ptr(p.value + n)


def linear(m, lin, x, kind=0, slot="acc"):
    k, n = lin.in_features, lin.out_features
    q = buf("quant").upload(lin.gg.data)
    w = alloc("mat", k * n * 2)
    f.unpack(n * k, q, w, n * k, 2 if lin.gg.tensor_type.name == "Q5_1" else 0)
    out = alloc("acc", m * n * 4)
    ok(
        blas.cublasGemmEx(
            handle, 1, 0, n, m, k, ref(alpha), w, 2, k, x, 2, k, ref(beta), out, 0, n, 68, 99
        )
    )
    dest = out if not kind else alloc(slot, 2 * m * n)
    bias(n * m, out, cp("bias", lin.bias), dest, n * m, n, kind)
    return dest


def attend(att, x, ctx, m, n, cos=null, sin=null):
    q, k = alloc("q", m * 4096), alloc("k", n * 4096)
    norm(m * 256, linear(m, att.to_q, x), q, cp("nw", att.norm_q.weight), cos, sin, null, 0, 0)
    norm(n * 256, linear(n, att.to_k, ctx), k, cp("nw", att.norm_k.weight), cos, sin, null, 0, 0)
    v = linear(n, att.to_v, ctx, 1, "v")
    o = alloc("o", m * 4096)
    count = 4
    scores = alloc("scores", m * n * 2 * count)
    for j in range(0, 32, count):
        h = j * 128
        ok(
            blas.cublasGemmStridedBatchedEx(
                handle,
                1,
                0,
                n,
                m,
                64,
                ref(att_scale),
                addptr(k, h),
                2,
                2048,
                sz(64),
                addptr(q, h),
                2,
                2048,
                sz(64),
                ref(beta),
                scores,
                2,
                n,
                sz(n * m),
                count,
                68,
                99,
            )
        )
        soft(count * m * 256, scores, n)
        ok(
            blas.cublasGemmStridedBatchedEx(
                handle,
                0,
                0,
                64,
                m,
                n,
                ref(alpha),
                addptr(v, h),
                2,
                2048,
                sz(64),
                scores,
                2,
                n,
                sz(n * m),
                ref(beta),
                addptr(o, h),
                2,
                2048,
                sz(64),
                count,
                68,
                99,
            )
        )
    return linear(m, att.to_out[0], o)


def blocks(model, x, ctx, temb, pair, cutoff):
    m, n = x.shape[1], ctx.shape[1]
    z = cp("z", x)
    u = alloc("inp", m * 4096)
    enc = cp("enc", ctx.half())
    cos = cp("cos", pair[0])
    sin = cp("sin", pair[1])
    for b in model.transformer_blocks:
        ada = cp("ada", temb.reshape(2, 6, 2048) + b.scale_shift_table)
        norm(m * 256, z, u, null, null, null, ada, cutoff, 0)
        skip(m * 2048, z, attend(b.attn1, u, u, m, m, cos, sin), ada, cutoff, 2, m * 2048)
        bias(m * 2048, z, cp("zeros", zeros), u, m * 2048, 2048, 1)
        skip(m * 2048, z, attend(b.attn2, u, enc, m, n), ada, cutoff, -1, m * 2048)
        norm(m * 256, z, u, null, null, null, ada, cutoff, 3)
        mid = linear(m, b.ff.net[0].proj, u, 2, "mid")
        skip(m * 2048, z, linear(m, b.ff.net[2], mid), ada, cutoff, 5, m * 2048)
        if os.environ.get("CHECK") == "1":
            val = torch.empty_like(x)
            ok(rt.cudaMemcpy(ptr(val.data_ptr()), z, sz(val.nbytes), 2))
            print(float(val.std()), float(val.abs().max()), flush=True)
            if not torch.isfinite(val).all():
                break
    out = torch.empty_like(x)
    ok(rt.cudaMemcpy(ptr(out.data_ptr()), z, sz(out.nbytes), 2))
    return out


zeros = torch.zeros(2048)


def predict(model, x, emb, s, coords, n, test=False):
    pair = model.rope(x, None, None, None, None, coords)
    x = model.proj_in(x)
    temb, em = model.time_embed(torch.tensor([0.0, s * 1000.0]), batch_size=1, hidden_dtype=x.dtype)
    ctx = model.caption_projection(emb)
    y = blocks(model, x, ctx, temb, pair, n)
    if test:
        orig = x
        t = temb.view(1, 2, -1)[:, (torch.arange(x.shape[1]) >= n).long()]
        for b in model.transformer_blocks:
            orig = b(orig, ctx, t, pair)
        print(
            "block comparison",
            float(y.std()),
            float(orig.std()),
            float((orig - y).std() / orig.std()),
            flush=True,
        )
    shift, scale = (model.scale_shift_table[None, None] + em.view(1, 2, 1, -1)).unbind(2)
    idx = (torch.arange(y.shape[1]) >= n).long()
    return model.proj_out(model.norm_out(y) * (1 + scale[:, idx]) + shift[:, idx])


if __name__ == "__main__":
    import run

    run.lin = f.linear
    with torch.inference_mode():
        model = run.build()
        x = torch.randn(1, 256, 128)
        emb = torch.load("wide-emb.pt", weights_only=True)
        predict(model, x, emb, 0.95, torch.randn(1, 3, 256), 64, True)
        run.log("done")
