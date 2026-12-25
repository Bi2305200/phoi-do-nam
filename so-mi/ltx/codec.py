import time, sys, json, os

t0 = time.monotonic()


def log(*args):
    print(round(time.monotonic() - t0, 2), *args, flush=True)


import torch, numpy as np, subprocess

torch.set_num_threads(6)
from diffusers import AutoencoderKLLTXVideo
from diffusers.loaders.single_file_utils import convert_ltx_vae_checkpoint_to_diffusers
from safetensors.torch import load_file
from pathlib import Path


def load():
    with torch.device("meta"):
        vae = AutoencoderKLLTXVideo.from_config(json.load(open("vae.txt")))
    state = convert_ltx_vae_checkpoint_to_diffusers(
        {"vae." + k: v for k, v in load_file("vae.safetensors").items()}
    )
    for k in list(state):
        if state[k].numel() < 1500000 or ".conv.weight" not in k:
            state[k] = state[k].float()
    vae.load_state_dict(state, strict=True, assign=True)
    vae.eval()

    def custom(self, x):
        return self._conv_forward(
            x.contiguous(memory_format=torch.channels_last_3d), self.weight.float(), self.bias
        )

    torch.nn.Conv3d.forward = custom
    if os.environ.get("FAST") == "1":
        import fast

        torch.nn.Conv3d.forward = fast.convolution
    log("loaded")
    return (
        vae,
        vae.latents_mean.float().reshape(1, -1, 1, 1, 1),
        vae.latents_std.float().reshape(1, -1, 1, 1, 1),
    )


@torch.inference_mode()
def main():
    vae, mean, std = load()
    if sys.argv[1] == "encode":
        w, h = map(int, sys.argv[2:4])
        for key in sys.argv[4:]:
            path = os.environ.get("LTX_PHOTO") or "images/" + key + ".png"
            data = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    path,
                    "-vf",
                    f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}",
                    "-frames:v",
                    "1",
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
            inp = (
                torch.from_numpy(np.frombuffer(data, np.uint8).copy())
                .reshape(1, 1, h, w, 3)
                .permute(0, 4, 1, 2, 3)
                .float()
                / 127.5
                - 1
            )
            z = vae.encode(inp).latent_dist.mode()
            z = (z - mean) / std
            log(key, z.shape, z.mean().item(), z.std().item())
            torch.save(z.contiguous(), key + str(w) + ".pt")
    else:
        for f in sys.argv[2:]:
            z = torch.load(f + ".pt", weights_only=True)
            torch.manual_seed(42)
            z = z * std + mean
            x = vae.decode(0.975 * z + 0.025 * torch.randn_like(z), temb=torch.tensor([0.05])).sample
            log(f, x.shape, x.min().item(), x.max().item())
            x = x[0].permute(1, 2, 3, 0).add(1).mul(127.5).round().clamp(0, 255).byte().numpy()
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    f"{x.shape[2]}x{x.shape[1]}",
                    "-r",
                    "24",
                    "-i",
                    "-",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "10",
                    "-pix_fmt",
                    "yuv420p",
                    f + ".mp4",
                ],
                input=x.tobytes(),
                check=True,
            )
            del x


if __name__ == "__main__":
    main()
