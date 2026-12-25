from pathlib import Path
import requests, concurrent.futures, sys, time, hashlib, json

hashes = json.loads(Path("sha256.json").read_text("utf-8-sig"))


def verify(path, key):
    with path.open("rb") as fh:
        if hashlib.file_digest(fh, "sha256").hexdigest() != hashes[key]:
            raise ValueError(f"SHA-256 mismatch: {path}. Remove the corrupt download and run again.")


t0 = time.monotonic()


def pull(t):
    m, p, f = t
    path = Path(f)
    if path.is_file():
        return verify(path, f)
    for k in range(3):
        try:
            part = Path(f + ".dl")
            start = part.stat().st_size if part.exists() else 0
            with requests.get(
                "https://huggingface.co/" + m + "/resolve/main/" + p,
                headers={"Range": "bytes=%s-" % start} if start else {},
                timeout=50,
                stream=True,
            ) as r:
                r.raise_for_status()
                size = int(r.headers.get("Content-Length", 0))
                print(f, "fetch", size, flush=True)
                with part.open("ab" if r.status_code == 206 else "wb") as h:
                    for b in r.iter_content(1024 * 1024):
                        h.write(b)
                verify(part, f)
                part.rename(path)
                print(f, path.stat().st_size, round(time.monotonic() - t0, 2), flush=True)
                return
        except (requests.RequestException, OSError) as e:
            print(f, type(e).__name__, flush=True)
            time.sleep(2)
    raise RuntimeError("Could not download " + f)


m = "city96/LTX-Video-0.9.6-distilled-gguf"
t5 = "city96/t5-v1_1-xxl-encoder-gguf"
jobs = [
    (t5, "t5-v1_1-xxl-encoder-Q4_K_S.gguf", "text.gguf"),
    (m, "ltxv-2b-0.9.6-distilled-04-25-Q5_0.gguf", "ltx.gguf"),
    (m, "LTX-Video-0.9.6-VAE-BF16.safetensors", "vae.safetensors"),
    ("Lightricks/LTX-Video", "tokenizer/spiece.model", "spiece.model"),
]
with concurrent.futures.ThreadPoolExecutor(4) as ex:
    list(ex.map(pull, jobs))
