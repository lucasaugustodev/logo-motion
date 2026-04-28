# logo-motion

> Animate any static logo into a short cinematic motion clip — branded, on-style, ~5 s, ~$0.10 per render.

Single-file Python CLI that turns a PNG/JPG logo into a smooth animated MP4 (or transparent WebM) using **Wan 2.2-A14B Image-to-Video** through Hugging Face Inference Providers (fal-ai backend). Optional circular crop for badge-style logos.

## Why this tool exists

I tested **eight** state-of-the-art image-to-video models on the same logo before settling on Wan 2.2. Most modern video models are *scene generators* — they reinterpret your input as a 3D environment and rebuild it. For logo animation you want the opposite: **preserve every pixel, just animate gently**.

| Model | Result on a flat 2D logo |
|---|---|
| **Wan 2.2-A14B I2V** ✅ | Subtle motion, original style preserved, fast (~60 s) |
| Veo 3.1 fast | Excellent for spoken content, but reframes the input |
| Sora 2 | HF Router 504 (model exceeds the gateway's sync timeout) |
| Kling Video O1 | Re-rendered the badge as a 3D cartoon scene |
| MiniMax Hailuo 2.3 | Output near-static (~0.3 MB), $0.49 wasted |
| Wan 2.6 / 2.7 | More creative, broke the flat vector style |
| Seedance 2.0 / 2.0 Fast | Lost the original color palette and crispness |
| Hunyuan / SkyReels | HF Router 504 — same gateway-timeout issue |

The cost/quality sweet spot for **logo motion graphics** is Wan 2.2.

## Demos

| Input | Output |
|---|---|
| `examples/patrao.png` | `examples/patrao-motion.mp4` (8 MB, 5 s) |
| `examples/sualoteria.jpg` | `examples/sualoteria-motion.mp4` (3 MB, 5 s) |
| same + circular crop | `examples/sualoteria-motion-circle.mp4` (black bg) |
| same + transparent | `examples/sualoteria-motion-circle-alpha.webm` |

## Install

```bash
git clone https://github.com/lucasaugustodev/logo-motion.git
cd logo-motion
pip install -r requirements.txt
cp .env.example .env
# put your HF Pro token in .env
```

You'll need:

- **Python 3.10+**
- **Hugging Face Pro account** with prepaid credits — [tokens](https://huggingface.co/settings/tokens) and [billing](https://huggingface.co/settings/billing). Wan 2.2 is ~$0.10 per 5 s clip; $5 of credits = roughly 50 renders.
- **ffmpeg** on PATH (only required if you use `--crop`).

## Usage

```bash
# Basic — animate a logo, save to out/<stem>-motion.mp4
python logo_motion.py path/to/logo.png

# Custom prompt
python logo_motion.py logo.png \
  --prompt "Cinematic gold sparkle, subtle camera push-in, premium brand intro"

# Circular crop (for badge logos): black background outside the circle
python logo_motion.py logo.png --crop circle

# Circular crop with TRANSPARENT background — overlay-friendly WebM/VP9 alpha
python logo_motion.py logo.png --crop alpha

# Tweak duration / aspect / resolution
python logo_motion.py logo.png --frames 121 --fps 16 --aspect 9:16 --resolution 720p

# Custom output path
python logo_motion.py logo.png --out promos/march-launch.mp4
```

`--frames` × (1 / `--fps`) = clip length. Wan 2.2 native is 81 frames @ 16 fps ≈ 5 s.

## Prompt patterns that worked

The defaults bias toward subtle in-place motion. If you write your own prompt, follow this template:

```
"Cinematic slow-motion. <subject> subtly <action>, <particles> swirl in the air,
slow camera dolly-in. <lighting>, <tones>, 4k cinematic. Preserve the original
style and composition."
```

For mascot / cartoon badge logos:

```
"Cheerful cartoon animation. <mascot> subtly waves and blinks, confetti drifts,
<badge text> gently glows, soft camera push-in. Vibrant <colors>, joyful, 4k."
```

**Avoid** prompts that describe new environments ("the boss enters a casino…"). The model will rebuild your logo into that scene and lose the original style.

## How it works under the hood

```
            ┌─────────────────┐
  logo.png  │  Pillow encode  │  data:image/png;base64,…
   ───────► │  to base64      │ ──────────────┐
            └─────────────────┘                │
                                               ▼
            ┌──────────────────────────────────────────────┐
            │  POST router.huggingface.co/fal-ai/          │
            │       fal-ai/wan/v2.2-a14b/image-to-video    │
            │  Authorization: Bearer hf_...                │
            │  { image_url, prompt, num_frames, fps, ... } │
            └──────────────────────────────────────────────┘
                              │
                              ▼  (~60 s)
                     { "video": { "url": "https://v3b.fal.media/..." } }
                              │
                              ▼
             requests.get(...) → out/logo-motion.mp4
                              │
                              ▼  (optional: --crop)
                     ffmpeg geq circular mask
                              │
                              ▼
          out/logo-motion-circle.mp4 (or .webm w/ alpha)
```

The HF Pro token is the single auth surface; HF bills your prepaid credits and proxies to fal-ai — no separate fal account needed.

## Cost reference

| Model | Duration | Cost |
|---|---|---|
| Wan 2.2 I2V (this tool) | 5 s @ 720p | **~$0.08–0.12** |
| Veo 3.1 fast (with audio) | 8 s | $0.30–0.40 |
| Sora 2 | 12 s | ~$1.00 |
| Kling Video O1 | 5 s | ~$0.45 |

## Known limits

- **HF Router has a ~120 s sync timeout.** Sora 2, Hunyuan, and SkyReels regularly exceed this and return 504 even when the underlying job runs. Wan 2.2 fits comfortably.
- **Aspect handling:** Wan 2.2 outputs square by default. If you want 9:16 Reels, pre-pad your input to 9:16 with the logo centered, or pass `--aspect 9:16` and accept some auto-fit cropping.
- **Hard typography may glitch.** Wan 2.2 occasionally redraws small text. If your logo has critical typography, render the motion against a clean version and overlay your typography back in post (ffmpeg `overlay` filter).

## File layout

```
logo-motion/
├── logo_motion.py        # 150-line CLI
├── requirements.txt      # requests, Pillow, python-dotenv
├── .env.example          # HF_TOKEN template
├── examples/             # input logos + rendered outputs
└── README.md
```

## License

MIT
