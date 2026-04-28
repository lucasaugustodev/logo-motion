# logo-motion

Animate a static logo into a short cinematic motion clip using **Wan 2.2 I2V** via Hugging Face Inference Providers (fal-ai backend), with optional circular crop for badge-style logos.

This is the exact pipeline that produced the working Patrão do Bicho and Sua Loteria promo clips after testing Veo 3.1, Sora 2, Kling, Hailuo, Wan 2.7, Seedance 2.0, and Hunyuan — Wan 2.2-A14B was the only model that consistently preserved the input logo's style while adding subtle, on-brand motion.

## Why Wan 2.2

| Model | Result |
|---|---|
| Wan 2.2 I2V (this) | Subtle motion, logo style preserved |
| Wan 2.6 / 2.7 | Reinterpreted scene, broke logo style |
| Kling Video O1 | 3D-rendered scene, drifted from logo |
| Seedance 2.0 / Fast | Lost vector flatness |
| Hailuo 2.3 | Near-static, ~0.3 MB output |
| Hunyuan / SkyReels | HF Router 504 timeouts |
| Veo 3.1 fast | Great for character speech, but reframes input |
| Sora 2 | HF Router 504 (model too slow for sync proxy) |

## Requirements

- Python 3.10+
- `requests`, `Pillow` (`pip install -r requirements.txt`)
- `ffmpeg` on PATH (only for `--crop` flags)
- A Hugging Face Pro token with prepaid credits (`https://huggingface.co/settings/billing`)

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env and set HF_TOKEN=hf_xxxxx
```

## Usage

```bash
# Basic — animate a logo, save mp4
python logo_motion.py path/to/logo.png

# Custom prompt
python logo_motion.py logo.png --prompt "Cinematic gold sparkle, subtle camera push-in, premium brand intro"

# Circular crop (badge logos): black bg outside circle, mp4
python logo_motion.py logo.png --crop circle

# Circular crop with transparent background, webm (overlay-friendly)
python logo_motion.py logo.png --crop alpha

# Custom output name
python logo_motion.py logo.png --out my-promo.mp4

# Different aspect or duration (Wan 2.2 native is 5s @ 16fps)
python logo_motion.py logo.png --aspect 9:16 --frames 121
```

## How it works

1. **Input** — read the source image, encode as base64 data URI
2. **Generate** — POST to `https://router.huggingface.co/fal-ai/fal-ai/wan/v2.2-a14b/image-to-video`
   - HF Pro routes to fal-ai under the hood, billed via HF prepaid
   - Avg time: 40–90 s for 5 s clip @ 16 fps, ~$0.10 per call
3. **Download** — the response JSON contains a fal CDN URL; fetch the mp4
4. **(optional) Crop** — apply a circular ffmpeg geq mask
   - `circle` → mp4 with black background outside the circle
   - `alpha` → webm/VP9 with transparent alpha channel

## Prompt patterns that worked

Bias the prompt toward **subtle in-place motion**, not new scenes:

```
"Cinematic slow-motion. <subject> subtly <action>, <particles> swirl through air,
slow camera dolly-in. <lighting>, <tones>, 4k cinematic."
```

For badge-style logos (Sua Loteria mascot):

```
"Cheerful cartoon animation. <mascot> subtly waves hand, eyes blink and sparkle,
confetti drifts, <badge text> gently glows, soft camera push-in. Vibrant
<colors>, joyful, cinematic 4k."
```

## Known limits

- HF Router has a sync timeout (~120 s). Models slower than that (Sora 2, Hunyuan, SkyReels) return 504 even though the underlying job runs. Wan 2.2 fits comfortably.
- Wan 2.2 outputs square by default; pre-pad the input to your target aspect to avoid cropping.
- Logo motion graphics with hard typography may glitch — Wan 2.2 may slightly redraw text. For safe-zone branding, mask/overlay in ffmpeg post-step.

## Cost reference (HF Inference Providers prepaid)

| Operation | ~Cost |
|---|---|
| Wan 2.2 I2V, 5 s, 720p | $0.08–0.12 |
| Veo 3.1 fast, 8 s w/ audio | $0.30–0.40 |

## Files

- `logo_motion.py` — single-file CLI
- `requirements.txt` — `requests`, `Pillow`
- `examples/` — sample logos + outputs
- `.env.example` — token template
