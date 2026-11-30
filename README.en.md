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

## Standalone CLI Scripts

```bash
# 1. Lint prompts for char limits, timeline continuity, speaking rate density, and anti-patterns
python3 scripts/check_prompt.py prompt.txt
python3 scripts/check_prompt.py references/templates.md --all-blocks

# 2. Render deterministic HTML Canvas animation + SeedAudio track to 1080p MP4
python3 scripts/render_html_video.py \
  --html index.html \
  --audio generated.wav \
  --output final.mp4 \
  --duration 30 \
  --fps 30 \
  --fade-out 0.35
```

## Repository Layout

```text
seedaudio/
├── SKILL.md                             # Main agent entry point (3 workflows + craft rules)
├── references/
│   ├── prompt-craft.md                  # Modes, input limits, pacing tables, separation rules
│   ├── templates.md                     # 6 battle-tested copy-paste prompt templates
│   └── html-video-workflow.md           # Beat sheet, waveform alignment & visual QA guide
├── assets/
│   └── html-stage-template.html         # 1920x1080 deterministic stage with export hook
└── scripts/
    ├── check_prompt.py                  # Zero-dependency prompt linter
    └── render_html_video.py             # Zero-pip CDP frame renderer + FFmpeg muxer
```

## License

[MIT](./LICENSE)
