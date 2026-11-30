# HTML Explainer Video + SeedAudio 1.5 Workflow

Turn any technical concept, data story, or product narrative into a broadcast-grade 1080p animated explainer video with unified AI voiceover, Foley SFX, and BGM — no video editor required.

## Why This Pipeline Works

Standard HTML/Remotion/Canvas explainers suffer from flat, lifeless TTS with zero sound design. SeedAudio 1.5 generates narration, synchronized SFX, and musical score in **one coherent acoustic pass**. By driving the HTML Canvas with a deterministic `renderAt(t)` timeline, headless Chrome captures every frame at exact timestamps (`frame / fps`) and FFmpeg muxes the SeedAudio track with frame-accurate precision.

---

## Phase 1: Design the Beat Sheet First

Write the visual beat sheet and audio script together before touching HTML code.

Recommended pacing for a **30s–45s explainer**:
- **Act 1 (0–5.5s) — Hook:** One unmistakable visual object + bold number or question. Open with a tactile SFX at `0.3s` (coin drop, chalk tap, shutter click) before speech starts at `0.6s`.
- **Act 2 (5.5–12s) — The Chaos / Problem:** Show the messy reality visually (scattered points, broken pipeline, rising numbers) paired with irregular percussion/SFX.
- **Act 3 (12–20s) — The Reveal / Mechanism:** One clean geometric transformation (camera zoom, golden axis lock-in, diagram snapping into order) paired with a musical swell + harmonic chime.
- **Act 4 (20–25.5s) — Proof + Twist:** Accelerate motion + rhythmic ticks, then **hard-stop everything** (0.3–0.5s total audio vacuum + stark visual contrast) to land the sharpest line.
- **Act 5 (25.5–30s) — Resonant Close:** Calm visual breath + single sustained piano/string note fading cleanly to `30.0s`.

---

## Phase 2: Build the Deterministic HTML Stage

Start from [../assets/html-stage-template.html](../assets/html-stage-template.html) and customize the scene drawing functions.

### Engineering Rules That Prevent Export Failures

1. **Pure function of time `t`:** Every position, alpha, particle, and camera transform must be computed directly from `t` (seconds), never from `x += vx` frame accumulation. Use seeded pseudo-random generators (`mulberry32`) so frames are 100% reproducible.
2. **Design at native `1920x1080` Canvas resolution:** Set `canvas.width = 1920; canvas.height = 1080;` and scale via CSS (`width: 100%; height: 100%`) inside a 16:9 wrapper.
3. **Export mode contract (`window.__STAGE__`):**
   - When `?export=1` is in the URL, hide all interactive controls (play bar, upload pill, drag overlay).
   - Expose `window.__STAGE__ = { duration: DURATION, renderAt: (t) => { ... } }` so `scripts/render_html_video.py` can render 900+ frames deterministically via Chrome DevTools Protocol (`Page.captureScreenshot`) without timing jitter.
4. **Safe typography & subtitle zones:**
   - Reserve `y = 0..100` for top act indicator tags.
   - Reserve `y = 955..1055` exclusively for subtitles — keep all diagrams and axis labels above `y = 910` so nothing collides with subtitles.
   - Never draw a bright axis line directly through a text label; put a subtle dark pill background behind axis badges.
5. **Cross-scene transitions:** Fade outgoing scenes completely to `alpha = 0` over `0.35–0.5s` so ghost text never bleeds into the next scene.

---

## Phase 3: Generate Audio & Re-Align to Actual Waveform

After generating the audio in SeedAudio 1.5 (全能配音):

### 1. Inspect Actual Audio Length & Tail

SeedAudio outputs frequently extend `1.0s–1.8s` past your requested duration (trailing tail or platform AI notice voice). Always inspect before muxing:

```bash
ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 generated.wav
```

If a 30s script returned `31.6s`, listen to the final 2 seconds (or check waveform energy). `scripts/render_html_video.py` supports `--duration 30 --fade-out 0.35`, which cleanly trims at `30.0s` with a smooth fade-out from `29.65s` to `30.0s`.

### 2. Re-Align Hero Beats to Real Speech Timing

AI voice pacing often lands `0.5s–1.5s` earlier or later than planned timestamps. Before final render:
- Check when key phrases actually occur (either listen in the HTML preview by dragging the `.wav` onto the browser page, or inspect onset times with an ASR/waveform script).
- Update the exact trigger timestamps (`t`) in `index.html` for:
  - Subtitle entries (`SUBTITLES` array)
  - Number callouts / sequential highlights (e.g., "2, 3, 5, 7")
  - The reveal impact and the sudden silence cut

Even a 0.8-second tightening here makes the difference between "AI slideshow" and "human motion-designer edit."

---

## Phase 4: Render & Visual QA

Run the bundled renderer:

```bash
python3 scripts/render_html_video.py \
  --html index.html \
  --audio generated.wav \
  --output final.mp4 \
  --duration 30 \
  --fps 30 \
  --fade-out 0.35
```

### Visual QA Before Delivery

Extract verification frames at key acts and inspect them visually:

```bash
ffmpeg -y -i final.mp4 -vf "fps=1/5" /tmp/qa_%02d.png
```

Check every QA frame for:
- Zero HUD buttons / timelines visible in exported frames
- Subtitles centered, legible, never overlapping charts or labels
- No ghosting/residual text from previous act transitions
- Audio trimmed cleanly with no abrupt click or trailing AI disclaimer voice
