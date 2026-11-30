# SeedAudio 1.5 Prompt Craft & Specification Reference

Complete reference for SeedAudio 1.5 capabilities, input constraints, prompt structure, and mode-specific rules.

## Table of Contents

1. [Four Modes Overview](#1-four-modes-overview)
2. [Input Parameter Limits](#2-input-parameter-limits)
3. [Five-Part Timeline Prompt Specification](#3-five-part-timeline-prompt-specification)
4. [Speaking Rate & Pacing Calibration](#4-speaking-rate--pacing-calibration)
5. [Writing Audible Descriptions (Good vs. Bad)](#5-writing-audible-descriptions-good-vs-bad)
6. [Video Dubbing Rules](#6-video-dubbing-rules)
7. [Audio Stem Separation Rules](#7-audio-stem-separation-rules)
8. [Supported Video Translation Languages (30+)](#8-supported-video-translation-languages-30)

---

## 1. Four Modes Overview

| Mode | Chinese UI Name | Best For | Output |
| --- | --- | --- | --- |
| All-in-One Dubbing | 全能配音 | Video re-dubbing/re-scoring, text-to-audio multi-track creation (dialogue + SFX + BGM + ambience) | Complete mixed audio (or dubbed video), up to 6 min |
| Text Reading | 文本朗读 | Fast clean dry voice narration without complex soundscape | Clean vocal track |
| Video Translation | 视频翻译 | One-click localization of video into 30+ languages preserving timbre & emotion | Translated video + subtitles + SRT |
| Audio Separation | 声音分离 | Extracting up to 6 independent stems (specific speakers, specific SFX, BGM) | Up to 6 equal-length stem tracks |

---

## 2. Input Parameter Limits

### 全能配音 (Video Dubbing & Text/Audio Generation)

- **Prompt length:** Up to **10,000 characters** (each Chinese character, letter, digit, or punctuation counts as 1).
- **Output duration:** Up to **6 minutes (360 seconds)** per generation.
- **Reference Video** (can be combined with Reference Audio):
  - Max count: 1
  - Duration: ≤ 6 minutes
  - Size: ≤ 1 GB
  - Format: `mp4`, `mov`
  - Aspect ratio (W/H): `0.4` to `2.5`
  - Dimensions: `300px` to `6000px`
- **Reference Audio** (can be combined with Reference Video):
  - Max count: 6 files (referenced in prompt as `@音频1`, `@音频2`, ...)
  - Single file duration: `2s` to `30s`
  - Total combined duration: `2s` to `180s`
  - Format: `wav`, `mp3`
- **Reference Image** (**cannot** be used together with audio or video):
  - Max count: 1
  - Size: ≤ 30 MB
  - Format: mainstream image formats
  - Aspect ratio (W/H): `0.4` to `2.5`, dimensions `300px` to `6000px`

### 声音分离 (Audio Separation)

- **Reference Video:** 1 file, ≤ 6 min, ≤ 1 GB, `mp4`/`mov`, W/H `[0.4, 2.5]`, `300–6000px`.
- **Reference Audio:** 1 file, `2s` to `6 min`, ≤ 180 MB, `wav`/`mp3`.
- **Prompt length:** Up to 10,000 characters.
- **Output:** Up to **6 stems**, each with exact same duration as input.

---

## 3. Five-Part Timeline Prompt Specification

Keep the entire prompt as **plain text paragraphs** without Markdown formatting (`#`, `*`, bullet lists) when handing it to the user to paste.

```text
[Part 1: Overview]
生成一条60秒的中文现实悬疑广播剧音频。冬夜九点半，老家属楼三楼，一扇向内开的旧木门。用自然普通话表演，人物只说引号内的台词。对白清楚，细小的动作声保留真实的远近和力度。

[Part 2: Character Cast]
小满，三十岁左右女性，中音，说话利落。陈叔，六十岁左右男邻居，嗓音厚实，带着熟人之间的随意。

[Part 3: Reference Asset Binding — omit if none]
小满的音色参考 @音频1，背景配乐风格参考 @音频2。

[Part 4: Global Segment]
[0.0s:60.0s] 老楼楼道的环境底声贯穿全段，脚步和说话声在水泥楼梯间有短短的回声。配乐只用稀疏低音钢琴，绝不盖过人声。全程不加夸张惊悚音效。

[Part 5: Sequential Segments]
[0.0s:5.0s] ...
[5.0s:12.0s] ...
...
[54.0s:60.0s] ...，自然淡出收束。
```

### Why the Global Segment Matters

The `[0.0s:TOTALs]` segment anchors the model's acoustic bed across the entire clip:
- Prevents room tone and mic distance from jumping between segments.
- Locks music priority ("人声位于前景，配乐在说话时收低").
- Enforces negative constraints across the whole duration ("全程无背景音乐", "去除风噪").

### Overlapping / Nested Micro-Cues

You may place a short SFX timestamp *inside* a longer dialogue window when an action happens underneath speech:

```text
[3.3s:4.9s] 她接着说：“我想把它卖到全世界，”
[4.1s:4.7s] 在这句中文下面，她把摘下的墨镜放到边几上。镜框碰到硬桌面的瞬间，发出一声轻而脆的磕碰声，音量低于同时说出的话。
```

---

## 4. Speaking Rate & Pacing Calibration

SeedAudio follows your segment windows closely. Overstuffed dialogue causes hurried speech or skipped cues; understuffed windows create awkward dead air unless you explicitly script breathing, silence, or SFX.

| Language & Style | Recommended Density | Example (3.0s window) |
| --- | --- | --- |
| Chinese — dramatic / audiobook | `2.2–3.5 chars/s` (6–10 chars / 3s) | “别站着了，坐吧。” (6 chars) |
| Chinese — fast explainer / podcast | `4.0–5.3 chars/s` (12–16 chars / 3s) | “有一道题，挂了一百六十六年。” (13 chars in ~3.0s) |
| English — calm / commercial | `2.0–2.8 words/s` (6–8 words / 3s) | "Just a drop in the morning," (6 words) |
| English — energetic / conversational | `2.8–3.5 words/s` (8–10 words / 3s) | "Grab your iced latte, this city never sleeps." |

**Tip for pauses:** If you want silence for tension, write the silence explicitly ("屋里静了整整两秒，只有炭火轻微噼啪和窗外北风") rather than leaving an unexplained gap.

---

## 5. Writing Audible Descriptions (Good vs. Bad)

### Music
- **Bad:** 高级的音乐 / 史诗感配乐 / 紧张的BGM
- **Good:** 稀疏钢琴短句，轻薄弦乐连接，整体克制舒展
- **Good:** 三层递进：走调的发条八音盒、低音区弦乐颤弓、像心跳一样越跳越快的低频脉动

### Sound Effects (Source + Action + Texture + Distance)
- **Bad:** 倒酒声 / 脚步声 / 开门声
- **Good:** 近处粗陶酒壶倾斜，酒液注进粗瓷碗，水声由清脆渐转饱满，壶底轻磕桌面发出一声沉实的笃
- **Good:** 布鞋落在青石板上，一轻一重，扑声很短，鞋尖偶尔带一点擦沙声，由远及近跑来
- **Good:** 老旧木门的木轴发出一声干涩悠长的吱呀，门被推开半尺，冷风灌入

### Character Voices
- **Bad:** 温柔好听的女声 / 沧桑的大叔
- **Good:** 三十岁左右女声，清亮干净，带一点细腻颗粒感，语速偏快但不赶，句尾利落往下收不上扬，非播音腔
- **Good:** 六十岁左右男低音，嗓子哑得像砂纸，说话慢而稳，带不动声色的压迫感，后半段略微发软

### Natural Podcast Delivery (Anti-Announcer Trick)
To avoid "TV broadcaster / AI announcer" tone in podcasts, specify conversational flaws directly in the character bio:
- 允许插话、抢话、同时笑、说到一半转弯、自我纠正
- 习惯先说“对”“哎对”“你知道吗”再接话
- 笑声是气声的、憋不住的笑，不整齐、不夸张
- 近场干声，录音棚轻微空调底噪，偶尔椅子轻响或杯子放桌声

---

## 6. Video Dubbing Rules

1. **Follow visual chronology:** Every spoken line and SFX must occur in the same sequence as the video shots.
2. **Lip-sync discipline:** When re-dubbing a talking-head video in the original language, write "开口、收口和停顿贴合原视频的嘴型，只说引号里的台词" and match syllable length to each mouth movement.
3. **Cross-language single speaker:** Explicitly state "跨语言时保持相同的音色、音区和共鸣位置，每句话的音调随本句语言自然起伏".
4. **Ignore on-screen text:** Add "画面中出现的字幕或标题文字无需朗读" if the video contains title cards or product specs you do not want read aloud.
5. **Re-scoring without dialogue:** State "纯器乐与真实环境动作音效，不含说唱、演唱或任何人声，人物不发声".
6. **End behavior:** Always close the final segment with how the audio ends ("最后一个字自然收住，安静留到片尾" or "低音长音在15秒处自然淡出收束").

---

## 7. Audio Stem Separation Rules

Recommended prompt format:

```text
从原音频@素材名 提取「N条」音轨：
第一条音轨保留的声音：[声学描述]
第二条音轨保留的声音：[声学描述]
保留原有内容、时序与表演
```

| Pitfall | Bad Prompt | Good Prompt |
| --- | --- | --- |
| Describing removal instead of retention | 去掉音频里的小孩说话声 | 第一条音轨保留的声音：成年男声和背景轻音乐，合并为一轨 |
| Using visual descriptions | 要穿蓝衣服的人说话的声音 | 第一条音轨保留的声音：声音较细的年轻女子呼救声与暴雨声，合并为一轨 |

---

## 8. Supported Video Translation Languages (30+)

- **Best input languages:** Chinese, English (Japanese, Korean, and other languages also perform well).
- **Supported outputs:** Chinese, English, Japanese, Korean, German, French, Thai, Malay, Vietnamese, Indonesian, Arabic, Spanish (Spain), Spanish (Mexico), Portuguese (Brazil), Portuguese (Portugal), Filipino, Italian, Russian, Dutch, Polish, Turkish, Swedish, Finnish, Danish, Norwegian, Czech, Hungarian, Greek, Romanian, Hindi.
