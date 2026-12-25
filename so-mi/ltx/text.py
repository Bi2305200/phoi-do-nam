import time, sys, os

t0 = time.monotonic()
import torch, gguf, sentencepiece, numpy as np, math, warnings
import torch.nn.functional as F

torch.set_num_threads(5)
warnings.filterwarnings("ignore", message="The given NumPy array is not writable.*")


def log(*a):
    print(round(time.monotonic() - t0, 2), *a, flush=True)


desc = "He wears an open navy and beige vertically striped cotton shirt over a light beige crew neck T-shirt, tucked into pleated khaki trousers. "
look = "Natural overcast daylight outside a small cafe in Hanoi. Realistic handheld smartphone footage, subtle camera shake, natural skin texture and colors."
prompts = {
    "wide": "In one continuous shot, a handsome young Vietnamese man with messy black hair walks forward at a relaxed pace on the sidewalk. His right arm swings as he takes two steps toward the camera. He glances over at the camera. "
    + desc
    + "The loose striped fabric sways naturally with his stride. The camera moves backwards, following him. "
    + look,
    "end": "A handsome young Vietnamese man with tousled black hair leans against a concrete wall, both hands in his pockets. He shifts his weight, turns his head toward the camera and smiles slightly, a breeze ruffles his hair. "
    + desc
    + "The light fabric ripples in the breeze. The camera slowly moves closer. "
    + look,
    "coffee": "A close-up of a young Vietnamese man with dark wavy hair sitting at a sidewalk cafe table with a glass of iced coffee. He turns his eyes toward the camera, blinks and gives his friend a quick amused smile. His cheek rests on his right hand. "
    + desc
    + look,
    "detail": "A close-up shot of the torso of a young man wearing an open navy blue and beige vertically striped cotton shirt over a light beige crew neck T-shirt tucked into tan trousers. He turns to one side, the unbuttoned shirt swings in the wind revealing the plain tee underneath, soft wrinkles form in the cotton. The handheld camera follows the movement of the loose fabric. "
    + look,
    "cuff": "In a close-up, a young man gently lifts a glass of iced black coffee off a worn wooden cafe table. The camera tilts up slightly following the motion. His cuff wrinkles at the wrist. Navy blue and beige striped linen shirt, two small white buttons on the cuff. "
    + look,
    "look": "Portrait close-up of a handsome young Vietnamese man with messy black hair. He looks away to the side and smiles softly, lowers his chin, the wind ruffles his hair. "
    + desc
    + look,
}


@torch.inference_mode()
def main():
    reader = gguf.GGUFReader("text.gguf")
    w = {t.name: t for t in reader.tensors}

    def get(key, ix=None):
        t = w[key + ".weight"]
        data = t.data[ix] if ix is not None else t.data
        return torch.from_numpy(gguf.quants.dequantize(data, t.tensor_type))

    keys = sys.argv[1:] or list(prompts)
    if os.environ.get("LTX_INSTRUCTION") and len(keys) == 1:
        prompts[keys[0]] = os.environ["LTX_INSTRUCTION"]
    tokenizer = sentencepiece.SentencePieceProcessor(model_file="spiece.model")
    ids = [tokenizer.encode(prompts[k]) + [1] for k in keys]
    n = max(map(len, ids))
    batch = len(ids)
    length = torch.tensor(list(map(len, ids)))
    log("batch", keys, length, [k for k in w if "blk" not in k])
    x = get(
        next(k[:-7] for k in w if "blk" not in k and "norm" not in k),
        np.array([p + [0] * (n - len(p)) for p in ids]).flatten(),
    ).reshape(batch, n, 4096)
    pos = torch.arange(n)[None, :] - torch.arange(n)[:, None]
    ab = pos.abs()
    buckets = (pos > 0).long() * 16 + torch.where(
        ab < 8,
        ab,
        (8 + (torch.log(ab.float().clamp_min(1) / 8) / math.log(16) * 8).long()).clamp_max(15),
    )
    bias = (
        get("enc.blk.0.attn_rel_b")[buckets]
        .permute(2, 0, 1)[None]
        .expand(batch, -1, -1, -1)
        .masked_fill(torch.arange(n)[None, None, None, :] >= length[:, None, None, None], -1e9)
    )
    for i in range(24):
        g = lambda k: get("enc.blk." + str(i) + "." + k)
        y = F.rms_norm(x, (4096,), g("attn_norm"), eps=1e-6)
        q, k, v = [F.linear(y, g("attn_" + a)).view(batch, n, 64, 64).transpose(1, 2) for a in "qkv"]
        z = (
            F.scaled_dot_product_attention(q, k, v, attn_mask=bias, scale=1.0)
            .transpose(1, 2)
            .reshape(batch, n, 4096)
        )
        x += F.linear(z, g("attn_o"))
        y = F.rms_norm(x, (4096,), g("ffn_norm"), eps=1e-6)
        z = F.gelu(F.linear(y, g("ffn_gate")), approximate="tanh") * F.linear(y, g("ffn_up"))
        x += F.linear(z, g("ffn_down"))
        log(i, x.std().item())
    x = F.rms_norm(x, (4096,), get("enc.output_norm"), eps=1e-6)
    for i, k in enumerate(keys):
        torch.save(x[i : i + 1, : len(ids[i])].clone(), k + "-emb.pt")
    log("ok", x.std().item())


if __name__ == "__main__":
    main()
