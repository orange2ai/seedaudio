# SeedAudio 1.5 Director · seedaudio

An open-source AI agent skill for directing **SeedAudio 1.5** multi-track audio prompts (voice, Foley SFX, ambience, and BGM in a single pass) and rendering synced **HTML Canvas explainer videos** into 1080p MP4.

[中文说明](./README.md)

## Why This Skill Exists

Handing plain text to SeedAudio 1.5 usually hits three avoidable walls:

1. **Early cutoff around 30 seconds** when `[start:end]` timelines and global segments are missing.
2. **Flat announcer voices & generic music** when prompts rely on vague adjectives ("cinematic music") instead of audible traits (instruments, foley source, texture, and distance).
3. **Lifeless AI code-generated explainer videos** paired with dry TTS instead of a unified voice + SFX + score soundscape.

Core mental model: **treat SeedAudio 1.5 not as a TTS box, but as a timeline audio script.**

## Capabilities

- **Text-to-Audio (`全能配音`):** Natural two-host podcasts (interruptions, room tone, pauses), suspense radio dramas, 10-language global soundscapes, multi-dialect ensembles, and punchy explainer narrations — up to 6 minutes in one pass.
- **Video Re-Dubbing & Stem Separation:** Shot-locked commercial localization (ignoring on-screen text), cross-language timbre locking, and up to 6-stem audio separation.
- **HTML Canvas Animation + SeedAudio → 1080p MP4:** Ships a deterministic `1920x1080` Canvas stage template with drag-and-drop audio preview and a zero-pip headless Chrome + FFmpeg renderer that automatically trims trailing platform tails and fades out cleanly.
- **Multi-Asset Showcase Montage Video (HTML Preview → 1080p MP4 + Cover):** Combine real video clips, A/B dub comparisons, pure audio waveform cards, and host narration inside an interactive 16:9 HTML preview stage. Pre-decode clips into 30fps JPEG frames + curated mid-clip posters to eliminate headless Chrome black frames completely, then export 1080p MP4 with an auto-captured clean cover embedded in the MP4 `attached_pic` stream.

## Installation

No proprietary tools, no `pip install` required (pure Python 3 stdlib; MP4 rendering only requires local Chrome/Chromium and `ffmpeg`).

```bash
git clone https://github.com/orange2ai/seedaudio.git

# Cola
ln -s "$(pwd)/seedaudio" ~/.cola/skills/seedaudio

# Claude Code / Codex / Cursor / any Agent Skill runner
# Place this directory in your agent's skills folder pointing to SKILL.md
```

## Example Prompts for Your Agent

- *"Use seedaudio to write a 60s natural two-host podcast prompt discussing this week's AI release — conversational, with real pauses and zero announcer tone."*
- *"Inspect the shot cuts in this 15s product video and write an English DTC re-dubbing prompt for SeedAudio 1.5."*
- *"Build a 30s animated HTML explainer on the Riemann Hypothesis with a matching SeedAudio 1.5 prompt; once I drop back the `.wav`, render a 1080p MP4."*
- *"Assemble these demo clips, audio samples, and my narration into a 90s interactive HTML showcase preview; once I approve the pacing, export a zero-black-frame 1080p MP4 and embed the opening wide-shot title frame as the video cover."*

## Standalone CLI Scripts

```bash
# 1. Lint prompts for char limits, timeline continuity, speaking rate density, and anti-patterns
python3 scripts/check_prompt.py prompt.txt
python3 scripts/check_prompt.py references/templates.md --all-blocks

# 2. Pre-decode showcase video clips (fix leading black frames, extract 30fps frames + curated posters)
python3 scripts/prep_showcase_clips.py \
  --out-dir assets \
  --fps 30 \
  --fix-lead-black \
  hero=assets/clip_hero.mp4@3.2 \
  left=assets/clip_left.mp4@2.5

# 3. Render deterministic HTML Canvas or Multi-Asset Showcase stage to 1080p MP4 (+ embedded cover)
python3 scripts/render_html_video.py \
  --html index.html \
  --audio generated.wav \
  --output final.mp4 \
  --duration 30 \
  --fps 30 \
  --fade-out 0.35

python3 scripts/render_html_video.py \
  --html index.html \
  --audio assets/master-90s.m4a \
  --output showcase-1080p.mp4 \
  --duration 97.93 \
  --fps 30 \
  --format jpeg \
  --cover-time 10.25 \
  --cover-out cover.jpg
```

## Repository Layout

```text
seedaudio/
├── SKILL.md                             # Main agent entry point (4 workflows + craft rules)
├── references/
│   ├── prompt-craft.md                  # Modes, input limits, pacing tables, separation rules
│   ├── templates.md                     # 6 battle-tested copy-paste prompt templates
│   ├── html-video-workflow.md           # Pure Canvas beat sheet, alignment & QA guide
│   └── showcase-montage-workflow.md     # 60–120s multi-asset montage, zero-black-frame & cover guide
├── assets/
│   └── html-stage-template.html         # 1920x1080 deterministic stage with export hook
└── scripts/
    ├── check_prompt.py                  # Zero-dependency prompt linter
    ├── prep_showcase_clips.py           # Zero-dependency clip blackdetect fix, 30fps extraction & posters
    └── render_html_video.py             # Zero-pip CDP renderer (sync/async) + cover capture + FFmpeg muxer
```

## License

[MIT](./LICENSE)
