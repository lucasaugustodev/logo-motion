"""logo-motion — animate a logo via Wan 2.2 I2V on HF Inference Providers.

The exact pipeline that produced the working Patrão / Sua Loteria promos.
"""
import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROUTER_URL = "https://router.huggingface.co/fal-ai/fal-ai/wan/v2.2-a14b/image-to-video"

DEFAULT_PROMPT = (
    "Cinematic slow-motion subtle animation. The subject in the image gently moves "
    "with small natural motion. Soft particles or sparkles drift through the air "
    "around it. Slow, subtle camera push-in. Premium brand intro motion graphic, "
    "preserve the original style and composition, 4k cinematic."
)


def load_token() -> str:
    load_dotenv()
    tok = os.getenv("HF_TOKEN")
    if not tok or tok.startswith("hf_your_"):
        sys.exit("Set HF_TOKEN in .env (see .env.example)")
    return tok


def encode_image(path: Path) -> str:
    ext = path.suffix.lstrip(".").lower() or "png"
    if ext == "jpg":
        ext = "jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode()
    return f"data:image/{ext};base64,{b64}"


def generate(image_path: Path, prompt: str, *, frames: int, fps: int,
             aspect: str, resolution: str, token: str) -> bytes:
    payload = {
        "image_url": encode_image(image_path),
        "prompt": prompt,
        "num_frames": frames,
        "frames_per_second": fps,
        "resolution": resolution,
        "aspect_ratio": aspect,
    }
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    print(f"Generating ({frames} frames @ {fps} fps, {aspect} {resolution})...")
    t0 = time.time()
    r = requests.post(ROUTER_URL, headers=headers, json=payload, timeout=600)
    if r.status_code != 200:
        sys.exit(f"HF Router HTTP {r.status_code}: {r.text[:600]}")
    data = r.json()
    video_url = ((data.get("video") or {}).get("url")
                 if isinstance(data.get("video"), dict) else data.get("url"))
    if not video_url:
        sys.exit(f"No video URL in response: {str(data)[:600]}")
    print(f"  generated in {time.time()-t0:.1f}s, downloading...")
    dl = requests.get(video_url, timeout=300)
    dl.raise_for_status()
    return dl.content


def crop_circle(in_path: Path, out_path: Path, *, alpha: bool):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found on PATH — install it to use --crop")
    if alpha:
        # webm + transparent alpha
        vf = (
            "[0:v]format=yuva420p,"
            "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
            "a='if(lt(pow(X-W/2,2)+pow(Y-H/2,2),pow(min(W,H)/2-3,2)),255,0)'"
        )
        cmd = [
            "ffmpeg", "-y", "-i", str(in_path),
            "-filter_complex", vf,
            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
            "-auto-alt-ref", "0", "-b:v", "2M",
            str(out_path),
        ]
    else:
        # mp4 black-outside-circle
        vf = (
            "geq="
            "lum='if(lt(pow(X-W/2,2)+pow(Y-H/2,2),pow(min(W,H)/2-3,2)),lum(X,Y),0)':"
            "cb='if(lt(pow(X-W/2,2)+pow(Y-H/2,2),pow(min(W,H)/2-3,2)),cb(X,Y),128)':"
            "cr='if(lt(pow(X-W/2,2)+pow(Y-H/2,2),pow(min(W,H)/2-3,2)),cr(X,Y),128)'"
        )
        cmd = [
            "ffmpeg", "-y", "-i", str(in_path),
            "-vf", vf,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "20",
            str(out_path),
        ]
    print(f"Applying circular crop -> {out_path.name}...")
    subprocess.run(cmd, check=True, capture_output=True)


def main():
    ap = argparse.ArgumentParser(description="Animate a logo via Wan 2.2 I2V")
    ap.add_argument("image", type=Path, help="path to source logo image")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--out", type=Path, help="output mp4 path (default: out/<stem>-motion.mp4)")
    ap.add_argument("--frames", type=int, default=81, help="num frames (default 81 ≈ 5s)")
    ap.add_argument("--fps", type=int, default=16, help="frames per second (default 16)")
    ap.add_argument("--aspect", default="auto", help="auto, 1:1, 9:16, 16:9")
    ap.add_argument("--resolution", default="720p", help="480p, 720p")
    ap.add_argument("--crop", choices=["circle", "alpha"],
                    help="circle = mp4 with black bg outside circle; "
                         "alpha = transparent webm")
    args = ap.parse_args()

    if not args.image.exists():
        sys.exit(f"Image not found: {args.image}")

    out = args.out or Path("out") / f"{args.image.stem}-motion.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)

    token = load_token()
    video_bytes = generate(
        args.image, args.prompt,
        frames=args.frames, fps=args.fps,
        aspect=args.aspect, resolution=args.resolution,
        token=token,
    )
    out.write_bytes(video_bytes)
    print(f"  saved: {out} ({out.stat().st_size/1024/1024:.1f} MB)")

    if args.crop:
        suffix = ".webm" if args.crop == "alpha" else ".mp4"
        cropped = out.with_name(f"{out.stem}-circle{suffix}")
        crop_circle(out, cropped, alpha=(args.crop == "alpha"))
        print(f"  cropped: {cropped} ({cropped.stat().st_size/1024/1024:.1f} MB)")


if __name__ == "__main__":
    main()
