# Multi-Asset Showcase / Demo Montage Video Workflow

Produce a crisp 60–120s narrated showcase video (model reviews, product launches, feature montages) by combining **real video clips + audio demos + animated typography + personal voiceover** inside an interactive HTML preview stage, then exporting a zero-black-frame 1080p MP4 with an embedded cover frame.

---

## When to Use This Instead of Pure Canvas (Workflow C)

| Need | Use |
| --- | --- |
| Pure conceptual / math / diagram explainer (30s–45s), single SeedAudio track | **Workflow C** (`html-video-workflow.md`) |
| Product or model review mixing multiple real video clips, A/B before-and-after demos, audio-only waveforms, and host narration (60s–120s) | **Workflow D** (this guide) |

---

## Architecture Overview: Preview First, Export Once

Never edit blindly in FFmpeg filtergraphs. Split the job into four deterministic stages:

1. **Narration + Offline Master Audio (`master.m4a` + `timeline.json`)**
   - Generate one continuous host narration track (via SeedAudio 1.5 with reference voice, or your own TTS voice) with SRT/word timestamps so cadence stays cohesive across acts.
   - Split the narration at natural silence boundaries into act segments, optionally tighten pace slightly (`atempo=1.06..1.10`), and interleave the trimmed demo clips' real audio.
   - Synthesize light ambient bed music + subtle transition whooshes **only under the narrator's voice** — drop background music to `-inf` (pure silence) whenever a real demo clip is playing so the audience hears the authentic audio unadulterated.
   - Normalize and soft-limit into a single stereo master (`master.m4a`) and emit a machine-readable `timeline.json` listing exact `[start, end]` seconds for every act, clip playback window, and subtitle line.

2. **Clip Pre-Decoding & Black-Frame Hygiene (`scripts/prep_showcase_clips.py`)**
   - Inspect every embedded video clip for leading fade-to-black frames (`blackdetect`), extract 30fps JPEG frame sequences, and save a curated mid-clip highlight poster for each video.

3. **Interactive HTML Preview Stage (`index.html`)**
   - A 16:9 `1920x1080` virtual stage scaled cleanly to fit any browser viewport.
   - Drives real `<video>` playback in interactive browser preview mode (spacebar play/pause, timeline scrubber, act jump pills, synced subtitles) so the user can review pacing, clip selection, and copy in seconds and iterate quickly.

4. **Deterministic Zero-Black-Frame Export + Embedded Cover (`scripts/render_html_video.py`)**
   - In `?export=1` mode, hide `<video>` elements via CSS and drive pre-decoded JPEG frames through `window.__STAGE__.renderAtAsync(t)` + `img.decode()`.
   - Automatically capture a clean cinematic cover frame (hiding HUD and subtitles) and embed it losslessly into the MP4 `attached_pic` stream.

---

## Editorial & Pacing Rules (Learned the Hard Way)

1. **Give demos room to breathe (60s → 90s is often better).**
   A 2-second snippet feels like a tease; let each audio/video showcase play **5–8 seconds** so viewers actually register voice timbre, emotion, and sound design.
2. **Always play the *result* clip in a translation/dubbing showcase.**
   When showcasing Chinese-to-English dubbing, play the dubbed English segment — never accidentally trim the untranslated Chinese intro! Inspect every trimmed clip visually or by audio before locking `timeline.json`.
3. **Write spoken, energetic narration — not blog prose.**
   Avoid stiff report transitions ("接下来让我们看看第二个功能"). Write the way an excited creator demos something across a table: short exclamations, rhetorical hooks, concrete numbers ("一分钟只要一块钱！"), and a punchy sign-off.
4. **Six-act rhythm that holds attention for 90s:**
   - **Act 1 (Hook + Title):** Full-bleed hero clip (3–4s raw impact) → dim slightly and punch in the bold title card while VO introduces the topic.
   - **Act 2 (Dual-Screen Bidirectional Contrast):** Side-by-side cards (e.g., CN→EN on left, EN→CN on right). Dim the inactive card while keeping its curated highlight poster sharp; glow and scale the active card when its audio plays.
   - **Act 3 (Before / After A/B Comparison):** Original clip first (2.5–3s) with a clean `BEFORE` pill, then rapid cut to the redesigned version (5–6s) with an `AFTER` glow badge.
   - **Act 4 (Cinema / Code-Driven Sync Showcase):** Single centered widescreen frame highlighting a dramatic audio-visual hit (e.g., sudden silence beat drop).
   - **Act 5 (Audio-Only Multi-Card Visualizer):** 2–3 cards (radio drama, multi-language, dialects) with real-time animated waveform bars driven by `t`, lighting up one card at a time while its pure audio plays.
   - **Act 6 (Punchline + CTA):** Big pricing/benchmark hero numbers + link/QR/repo badge + brisk sign-off.

---

## Solving the #1 Bug: Headless Chrome `<video>` Black Frames

### Why `<video>` Breaks During CDP Export

Calling `video.currentTime = sec` on multiple `<video>` tags inside headless Chrome (`--headless=new`) frequently returns **black frames or stale cached frames** — especially right after an act switch, or when a source clip begins with 100–200ms of fade-from-black. A telltale symptom is an abnormally small MP4 file size (e.g., 7 MB instead of 20 MB for a 90s 1080p video) because black frames compress to almost nothing.

### The Bulletproof Dual-Mode Fix

#### Step 1: Run `scripts/prep_showcase_clips.py`

```bash
python3 scripts/prep_showcase_clips.py \
  --out-dir assets \
  --fps 30 \
  --fix-lead-black \
  hero=assets/clip_hero.mp4@3.2 \
  left=assets/clip_left.mp4@2.5 \
  right=assets/clip_right.mp4@2.0 \
  before=assets/clip_before.mp4@1.2 \
  after=assets/clip_after.mp4@3.0
```

What this guarantees:
- **Zero leading black frames:** `--fix-lead-black` runs FFmpeg `blackdetect`; if `black_start <= 0.05s`, it freezes the first bright frame over `[0 .. black_end + 0.06s]` and concatenates the rest — preserving exact clip duration so `master.m4a` never drifts by a single millisecond.
- **Zero first-frame black posters:** Every clip gets a crisp mid-clip highlight frame at `assets/posters/<id>.jpg` (using `@seconds` override or automatic non-black 42% mark). **Never leave an unplayed video resting on frame 0.**
- **100% deterministic export frames:** Full 30fps JPEG sequence at `assets/frames/<id>/0001.jpg ... NNNN.jpg` plus `assets/clips_manifest.json`.

#### Step 2: Implement Dual-Mode Markup in `index.html`

Place a frame/poster `<img>` directly over each `<video>` inside its card container:

```html
<div class="vid-card">
  <video id="vid-left" src="assets/clip_left.mp4" muted playsinline preload="auto"></video>
  <img id="img-left" class="vid-frame-img" src="assets/posters/left.jpg" alt="" />
</div>
```

```css
.vid-card { position: relative; overflow: hidden; }
.vid-card video,
.vid-card .vid-frame-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.vid-frame-img { z-index: 1; pointer-events: none; opacity: 1; }
/* Gradient scrims / badges sit above z-index: 2 */
.vid-card::after { z-index: 2; }

/* In headless export mode, kill <video> completely — pre-decoded frames own 100% of pixels */
body.export-mode video { display: none !important; }

/* Clean cover capture hides playback HUD and bottom subtitles */
body.cover-shot .hud-top,
body.cover-shot .subtitle-bar { display: none !important; }
```

#### Step 3: Implement `window.__STAGE__` Hooks

- **Interactive preview mode (`!isExport`):**
  - When a clip is **not playing**, show its highlight poster (`img.style.opacity = '1'`).
  - While the clip **is playing**, hide the poster (`img.style.opacity = '0'`) and let `<video>` play smoothly in sync with `master.m4a`.
- **Export mode (`?export=1`):**
  - `preloadAll()`: preload all highlight posters so no placeholder is ever blank.
  - `renderAtAsync(t)`: for every visible clip card, if `t` falls inside its play window `[playStart, playEnd]`, compute `frameIdx = clamp(Math.floor((t - playStart) * 30) + 1, 1, frameCount)` and set `img.src = "assets/frames/<id>/" + pad4(frameIdx) + ".jpg"`; otherwise set `img.src = "assets/posters/<id>.jpg"`. `await img.decode()` on every changed `<img>` before returning!
  - `renderCoverAsync(t)`: add `cover-shot` class to `document.body`, run `await renderAtAsync(t)`, and wait one `requestAnimationFrame`.

---

## Exporting 1080p MP4 + Embedded Cover in One Command

```bash
python3 scripts/render_html_video.py \
  --html index.html \
  --audio assets/master-90s.m4a \
  --output Showcase-1080p.mp4 \
  --duration 97.93 \
  --fps 30 \
  --format jpeg \
  --jpeg-quality 93 \
  --cover-time 10.25 \
  --cover-out Showcase-Cover.jpg
```

Why `--format jpeg` for multi-video montages:
- Real video footage inside 1920x1080 screenshots compresses ~4x faster over CDP + pipe as quality-93 JPEG than lossless PNG, cutting a 3,000-frame (100s) export from ~12 minutes down to ~2–3 minutes with zero visible quality loss.

### Choosing the Exact `--cover-time`

Never guess the cover timestamp from a broken preview. After the first full 30fps render, inspect the opening/hero act at 2fps (`tile=6x4`):

```bash
ffmpeg -y -ss 0 -t 11.2 -i Showcase-1080p.mp4 \
  -vf "fps=2,scale=320:-1,tile=6x4" -frames:v 1 /tmp/hero_grid.jpg
```

Pick the single frame where background scenery (e.g., wide aerial/ocean/product hero) + centered title typography have peak contrast and zero visual clutter, then pass that exact second to `--cover-time`.

---

## Mandatory Visual QA Before Delivery

Always run **all three checks** on the rendered MP4 before handing it to the user:

1. **Stream & size sanity check (`ffprobe`):**
   ```bash
   ffprobe -v error -show_entries format=duration,size \
     -show_entries stream=index,codec_type,codec_name,width,height:stream_disposition=attached_pic \
     -of compact Showcase-1080p.mp4
   ```
   Verify: stream 0 is `h264 1920x1080`, stream 1 is `aac`, stream 2 is `mjpeg` with `attached_pic=1`, and file size looks realistic for 30fps video (~15–25 MB for 90s at CRF 18).
2. **Per-act contact-sheet check (especially multi-video acts):**
   ```bash
   # Dense check on a multi-video act (e.g. 12s..31s -> 16 frames)
   ffmpeg -y -ss 12.0 -t 19.2 -i Showcase-1080p.mp4 \
     -vf "fps=16/19.2,scale=480:-1,tile=4x4" -frames:v 1 /tmp/qa_act2.jpg

   # Full-video sweep across all acts
   ffmpeg -y -ss 1.0 -t 95.0 -i Showcase-1080p.mp4 \
     -vf "fps=16/95,scale=480:-1,tile=4x4" -frames:v 1 /tmp/qa_all.jpg
   ```
   Inspect both contact sheets visually (or via vision tool): confirm **zero black boxes** both before playback starts (curated posters visible) and throughout playback.
3. **Cover check:** Open `Showcase-Cover.jpg` directly and verify it matches the intended background frame, has crisp title typography, and hides all playback HUD and bottom subtitles.
