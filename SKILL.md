---
name: seedaudio
description: >
  Direct and produce complete multi-track audio, synced HTML Canvas explainer
  videos, and multi-asset showcase montage videos for SeedAudio 1.5 (即梦
  SeedAudio 1.5). Covers writing timeline-based prompts for text-to-audio
  (文生音: podcasts, audio dramas, multi-language, dialects, brand ads,
  narrations), video dubbing/re-scoring (视频重配音), audio stem separation
  (声音分离), HTML Canvas animation + SeedAudio voice/SFX/BGM synchronization,
  and 60–120s multi-clip interactive HTML showcase videos with zero-black-frame
  pre-decoded MP4 export and embedded cover extraction. Use when the user asks
  to write SeedAudio prompts, make AI podcasts/radio dramas/commercial dubs,
  re-score or localize a video, build an animated HTML explainer or multi-clip
  demo showcase video, check prompt timing density, or render an HTML stage
  with audio into a 1080p MP4 with an embedded cover.
---

# SeedAudio 1.5 Director

Write production-ready timeline prompts for SeedAudio 1.5 and pair them with HTML Canvas animations to produce complete, synced explainer videos.

Core mental model: **do not treat SeedAudio 1.5 as a text-to-speech box; treat it as a timeline audio script.** One prompt directs dialogue, character voices, room ambience, foley SFX, and music simultaneously, up to 6 minutes (360s) in a single pass.

## Choose the Right Workflow

Determine which mode fits the user's request before writing anything:

| User intent | Mode in SeedAudio 1.5 | Jump to |
| --- | --- | --- |
| Podcast, radio drama, audiobook, dialects, multi-language, standalone narration | 全能配音 (Text / Reference Audio) | **Workflow A: Text-to-Audio** |
| Re-dubbing a commercial/video, fixing messy audio, changing mood, cross-language localization | 全能配音 (Reference Video) or 视频翻译 | **Workflow B: Video Dubbing & Stem Separation** |
| Splitting voices / SFX / BGM into separate stems for editing | 声音分离 | **Workflow B: Stem Separation** |
| Making a 20s–60s pure Canvas animated explainer (HTML Canvas + single SeedAudio track → MP4) | 全能配音 + HTML Stage + FFmpeg | **Workflow C: HTML Explainer Video** |
| Making a 60s–120s multi-asset showcase/review video mixing real video clips, A/B dub comparisons, audio waveforms, and host narration (HTML preview → 1080p MP4 + cover) | Narration + Multi-Clip HTML Stage + Pre-Decoded Frame Export | **Workflow D: Multi-Asset Showcase Video** |

---

## The Five-Part Prompt Structure

Every prompt for 全能配音 follows the exact same five-part skeleton. Keeping this structure stops the model from cutting off around 30 seconds or drifting in voice and pacing.

1. **Opening overview (1–2 sentences):** Total duration, language(s), scene, style, and rule that speakers only read lines inside quotes.
2. **Character & voice cast:** Age, gender, vocal register, texture, speaking pace, and emotional arc for every speaker.
3. **Reference asset bindings (when using uploads):** State explicitly what each `@音频1` / `@音频2` contributes (timbre, delivery style, or music style).
4. **Global timeline `[0.0s:TOTALs]`:** Ambience floor, mic proximity/reverb, music arc and mix priority, and explicit exclusions (what must *not* appear).
5. **Sequential time segments `[start:end]`:** Continuous timeline covering `0.0s` to `TOTALs`. Within each segment, weave dialogue, SFX, and music cues together in chronological order.

### Four Hard Craft Rules

1. **Describe audible traits, never vague adjectives.** Replace "高级的音乐 / cinematic music" with "稀疏钢琴短句，低音大提琴铺底，人声开口时退到背景". For every SFX, specify four things: **source, action, texture, distance** (e.g., "粗陶壶底轻磕木桌，发出一声沉实的笃").
2. **Match word count to seconds.** Chinese natural speech fits **6–8 characters per 3 seconds** (about 2.2–2.8 chars/s, slower for dramatic pauses). English fits **6–9 words per 3 seconds**. Cramming 20 Chinese characters into a 3-second slot forces rushed delivery and breaks subsequent cues. Always include explicit `[start:end]` timestamps when targeting durations over 30s — omitting timelines often causes early cutoff.
3. **State negative constraints explicitly.** If you want no BGM, say "全程无背景音乐". If cleaning a video, say "去除原视频风噪与杂声". If on-screen text appears in a reference video, mark "画面文字无需朗读".
4. **Lock timbre across languages.** When one speaker switches languages, specify "跨语种保持同一音色、音区和共鸣位置，音调随当前语种自然起伏".

For full parameter limits, mode comparisons, and official examples, read [references/prompt-craft.md](./references/prompt-craft.md).

---

## Workflow A: Text-to-Audio (文生音)

Use this for podcasts, radio dramas, audiobooks, multi-language showcases, dialect comedy, vocal soundscapes, or pure narration.

1. **Confirm scope quickly (or pick sensible defaults):** Target duration (default 60s for showcase, up to 360s), genre, speaker count, and whether reference audio (`@音频1`) is used.
2. **Consult proven patterns:** Read [references/templates.md](./references/templates.md) for battle-tested prompts (suspense radio drama, 10-language street soundscape, 4-dialect comedy, natural two-host podcast, fast-paced explainer narration, solo vocal performance).
3. **Draft the prompt as one copy-pasteable code block.** Do not scatter markdown headings or bullet points inside the prompt block — the user pastes the entire block directly into SeedAudio's prompt box.
4. **Validate before delivering:** Run the bundled linter to catch character limit overflows, timeline gaps, rushed segments, and vague adjectives:
   ```bash
   python3 scripts/check_prompt.py path/to/prompt.txt
   ```
   Fix any errors or high-severity pacing warnings before handing the prompt to the user.

---

## Workflow B: Video Dubbing, Localization & Stem Separation

### Re-dubbing or Re-scoring a Video (全能配音 + Reference Video)

1. **Inspect the video's shot boundaries first.** If you have local access to the video file, inspect its duration and cut points with `ffprobe` / `ffmpeg` (extract keyframes or 1fps thumbnails) so your `[start:end]` timestamps lock to real visual cuts.
2. **Write the timeline strictly in visual order.** Every visible action that makes a sound (peeling foil, footsteps, glass clink, door slam) gets a timed SFX cue. Mark any on-screen typography or end-card text as "无需朗读" unless the narrator should read it.
3. **Respect input limits:** 1 reference video ≤ 6 min and ≤ 1 GB (`mp4`/`mov`); up to 6 reference audios (2–30s each, 180s total, `wav`/`mp3`). Reference image (1 image ≤ 30 MB) cannot be combined with audio or video.
4. **Run `scripts/check_prompt.py`** on the finished prompt block.

### Video Translation (视频翻译)

SeedAudio 1.5's dedicated **视频翻译** mode translates Chinese/English (and other languages) directly into 30+ target languages while preserving original voice timbre and emotion, outputting dubbed video + subtitles + SRT. No complex timeline prompt is needed for straightforward translation — use **全能配音** instead when you want to rewrite the copy, redesign SFX/BGM (e.g., e-commerce ads), or swap voices.

### Audio Stem Separation (声音分离)

Splits audio/video into up to **6 independent stems** (same length as input). Two rules make or break separation prompts:

- **Describe what to KEEP, never what to remove.** Never write "去掉小孩说话声"; write what each output track keeps.
- **Describe acoustic traits, never visual traits.** Separation only listens to audio and cannot see the video. Never write "穿蓝衣服的人"; write "声音偏细的年轻女声".

Use this exact template:
```text
从原音频@音频名 提取「2条」音轨：
第一条音轨保留的声音：男主播和女搭档的说话声，合并为一轨
第二条音轨保留的声音：背景钢琴配乐与环境风声，合并为一轨
保留原有内容、时序与表演
```

---

## Workflow C: HTML Explainer Video + SeedAudio (HTML 动画配音成片)

Build high-craft animated explainer videos (like 3Blue1Brown math/tech explainers or product launches) by pairing a deterministic HTML Canvas stage with a single-pass SeedAudio 1.5 soundscape (voice + SFX + BGM), then rendering to a crisp 1080p MP4.

Read [references/html-video-workflow.md](./references/html-video-workflow.md) for visual craft standards, audio tail trimming, and realigning animation beats to actual audio waveforms.

### Step 1: Lock the Beat Sheet First (声画分镜表)

Design a 4–6 act beat sheet covering the exact target duration (typically 30s–60s). Every act defines:
- `[start:end]` timestamps
- Visual event & hero moment (e.g., coin drop at `0.3s`, reveal at `15.0s`, sudden halt at `23.2s`)
- Spoken narration line (strictly 6–8 Chinese chars or 6–9 English words per 3s)
- Synced SFX & BGM shift

### Step 2: Generate the SeedAudio Prompt + HTML Stage Together

1. **Write `seedaudio-prompt.md`:** Include the single copy-pasteable prompt block matching the beat sheet, plus a compact cue table so the user can check sync. Validate with `scripts/check_prompt.py`.
2. **Build `index.html` from `assets/html-stage-template.html`:**
   - Render all visuals onto a 16:9 `1920x1080` Canvas driven purely by a deterministic `renderFrame(t)` function (never frame-increment physics — deterministic `t` guarantees zero drift during headless frame capture).
   - Support URL query flags required by the renderer: `?export=1` (hides all HUD/controls cleanly), `?sub=0` (toggles subtitles), `?t=12.5` (seeks to exact second).
   - Expose `window.__STAGE__ = { duration, renderAt(t) }` so `scripts/render_html_video.py` can drive every frame precisely via Chrome DevTools Protocol without sleeping in real time.
   - Include drag-and-drop audio loading so the user can preview the generated `.wav`/`.mp3` directly in any browser before exporting MP4.

### Step 3: Receive Audio, Audit Waveform, & Render MP4

Once the user generates the audio in SeedAudio 1.5 and hands back the `.wav`/`.mp3` file:

1. **Check actual duration & platform tail:** SeedAudio outputs often append ~1–1.5s of platform watermark/notice or trailing silence beyond the requested duration (e.g., a 30s prompt returning 31.5s). Always inspect duration with `ffprobe` and check the tail; trim cleanly to the target duration with a short fade-out (`0.3s–0.4s`).
2. **Re-align key visual hits if speech timing shifted:** Speech cadence in AI audio can drift ±0.5–1.5s from the planned timestamps. Listen/inspect key onset timestamps (e.g., via silence/energy peaks or transcription) and adjust the corresponding `t` triggers in `index.html` so visual impacts land right on the spoken words.
3. **Render deterministic 1080p MP4:**
   ```bash
   python3 scripts/render_html_video.py \
     --html index.html \
     --audio generated.wav \
     --output output.mp4 \
     --duration 30 \
     --fps 30 \
     --fade-out 0.35
   ```
4. **Spot-check output frames:** Extract 4–6 verification PNGs at major scene transitions with `ffmpeg` and visually inspect them for label overlap, subtitle clipping, or leftover HUD elements before delivering the final MP4.

---

## Workflow D: Multi-Asset Showcase / Demo Montage Video (多素材混剪介绍短视频)

Use this workflow when combining **multiple real video clips, A/B dubbing comparisons, audio-only demos, animated typography, and personal/AI host narration** into a polished 60–120s product or model showcase video — with a browser-playable HTML preview stage before final MP4 export.

Read [references/showcase-montage-workflow.md](./references/showcase-montage-workflow.md) for the complete 6-act pacing guide, dual-mode HTML markup, and visual QA checklist.

### Step 1: Narration + Offline Master Audio (`master.m4a` + `timeline.json`)

1. **Write energetic, spoken narration** (not stiff article prose) across 4–6 clear acts: Hook + Title → Bidirectional / Dual-Screen Demos → Before/After A/B Comparison → Audio-Visual Sync Highlight → Pure Audio Visualizer Cards → Pricing / CTA Close.
2. **Give real demos 5–8 seconds each** (stretch 60s → 90s rather than rushing clips), and double-check that translation/dubbing demos actually play the **target-language dubbed segment**, not the untranslated intro.
3. **Generate one cohesive narration track** (via SeedAudio 1.5 with reference voice or TTS with SRT timestamps), slice at natural silence boundaries, interleave the demo clips' original audio, add subtle bed music + whoosh transitions **only under the narrator's voice** (drop BGM completely during demo playback), normalize into `assets/master.m4a`, and emit `timeline.json`.

### Step 2: Pre-Decode Clips & Eliminate Black Frames

Never rely on raw `<video>.currentTime` seeking inside headless Chrome during export — concurrent seeks regularly produce black boxes or frozen frames, and unplayed videos resting on frame 0 often sit on a black fade-in.

Run the bundled clip preparation script before building or exporting the stage:

```bash
python3 scripts/prep_showcase_clips.py \
  --out-dir assets \
  --fps 30 \
  --fix-lead-black \
  hero=assets/clip_hero.mp4@3.2 \
  left=assets/clip_left.mp4@2.5 \
  right=assets/clip_right.mp4@2.0
```

This checks every clip with FFmpeg `blackdetect`, repairs any leading black frames without changing clip duration, extracts deterministic 30fps JPEG sequences (`assets/frames/<id>/%04d.jpg`), saves a curated mid-clip highlight poster (`assets/posters/<id>.jpg`), and writes `assets/clips_manifest.json`.

### Step 3: Build the Dual-Mode HTML Preview Stage (`index.html`)

- **Interactive preview mode (browser):** Play real `<video>` synced to `master.m4a` while active; whenever a clip is idle/unplayed, show its curated mid-clip highlight `<img>` poster (never frame 0). Include play/pause, timeline scrubbing, and act jump pills so the user can approve pacing and clip choices before export.
- **Export mode (`?export=1`):** Hide `<video>` via `body.export-mode video { display: none !important }`. Expose:
  - `window.__STAGE__.preloadAll()` — preloads posters before rendering.
  - `window.__STAGE__.renderAtAsync(t)` — swaps each visible card's `<img>` to the exact pre-decoded frame JPEG (or highlight poster when idle) and awaits `img.decode()`.
  - `window.__STAGE__.renderCoverAsync(t)` — adds `body.cover-shot` (hiding HUD and subtitles) and renders the hero cover frame cleanly.

### Step 4: Render 1080p MP4 + Embed Clean Cover + Visual QA

```bash
python3 scripts/render_html_video.py \
  --html index.html \
  --audio assets/master.m4a \
  --output Showcase-1080p.mp4 \
  --duration 97.93 \
  --fps 30 \
  --format jpeg \
  --jpeg-quality 93 \
  --cover-time 10.25 \
  --cover-out Showcase-Cover.jpg
```

Before delivering, always verify:
1. `ffprobe` confirms `h264 1920x1080` + `aac` + `mjpeg` (`attached_pic=1`) and a realistic file size.
2. Contact sheets (`tile=4x4`) across every multi-video act and across the whole video show **zero black boxes** both before playback and during playback.
3. The extracted cover JPG shows the exact intended hero frame with crisp title text and zero HUD/subtitle clutter.

---

## Bundled Resources

- [references/prompt-craft.md](./references/prompt-craft.md) — Official SeedAudio 1.5 modes, parameter limits, negative constraints, and annotated official examples.
- [references/templates.md](./references/templates.md) — Six battle-tested copy-paste templates (suspense drama, 10-language soundscape, 4-dialect comedy, vocal performance, fast-paced explainer, natural two-host podcast).
- [references/html-video-workflow.md](./references/html-video-workflow.md) — End-to-end guide for HTML Canvas + SeedAudio synchronization, waveform alignment, and visual QA checklist.
- [references/showcase-montage-workflow.md](./references/showcase-montage-workflow.md) — End-to-end guide for 60–120s multi-asset HTML showcase videos, zero-black-frame pre-decoded rendering, curated posters, cover capture, and contact-sheet QA.
- [assets/html-stage-template.html](./assets/html-stage-template.html) — Ready-to-customize 1920x1080 Canvas stage with drag-and-drop audio preview and `window.__STAGE__` export hook.
- `scripts/check_prompt.py` — Validates prompt length, timeline continuity/overlaps, speaking-rate density, and vague-word anti-patterns.
- `scripts/prep_showcase_clips.py` — Runs `blackdetect`, repairs leading black frames in place without duration drift, extracts 30fps JPEG frame sequences, and generates curated mid-clip highlight posters + `clips_manifest.json`.
- `scripts/render_html_video.py` — Drives headless Chrome/Chromium via CDP (`renderAt` or `renderAtAsync` + `preloadAll`), supports PNG or fast JPEG piping, trims/fades the audio track, captures a clean cover frame (`--cover-time`), and muxes into H.264/AAC MP4 with an embedded `attached_pic` cover stream.
