# SeedAudio 1.5 Director · seedaudio

让 AI Agent 一次写出影视级的 **SeedAudio 1.5** 多声部提示词，并把 **HTML 动画 + SeedAudio 音频** 一键合成 1080p 成片的开源 Skill。

[English](./README.en.md)

## 为什么需要这个 Skill

直接把文案丢给 SeedAudio 1.5，经常会遇到三个坑：

1. **跑 30 秒就断**——没写 `[start:end]` 时间轴和全局段，模型不知道后半段怎么安排；
2. **听起来像普通播音腔 / 音乐乱配**——写了「高级的音乐」「震撼的音效」这种耳朵听不见的形容词，而不是乐器、声源、质感和远近；
3. **HTML 代码做科普视频配音拉胯**——AI 写的 Canvas 动画很漂亮，但配普通 TTS 干巴巴的，既没有音效也没有卡点音乐。

这个 Skill 的核心心法只有一句：**别把它当成文案框，把它当成时间轴上的声音脚本。**

## 能做什么

- **纯文生音（全能配音）**：双人自然播客（带插话/笑声/留白，干掉播音腔）、武侠悬疑广播剧、十国语言街头声景、四种方言喜剧、快节奏科普解说，单次最高直出 6 分钟。
- **视频重配音与声音分离**：根据画面切点重写广告配音与音效（支持跨境出海英/小语种）、跨语种锁音色口播、以及最多 6 条独立音轨的声音分离。
- **HTML 动画 + SeedAudio 一体化出片**：自带 `1920x1080` 确定性 Canvas 舞台模板，同时输出声画分镜表、卡点提示词和交互预览页；拿到 SeedAudio 音频后，一条命令自动裁掉平台尾音、做淡出并逐帧渲染合成 1080p MP4。

## 安装

零平台依赖、零第三方 Python 包（纯 Python 3 标准库；渲染 MP4 仅需本机已有的 Chrome/Chromium 和 `ffmpeg`）。

```bash
git clone https://github.com/orange2ai/seedaudio.git

# Cola
ln -s "$(pwd)/seedaudio" ~/.cola/skills/seedaudio

# Claude Code / Codex / Cursor 等其他 Agent
# 把整个目录放到对应 Agent 的 skills 目录，指向 SKILL.md 即可
```

## 快速用法

安装后直接对你的 Agent 说：

- **写纯文生音提示词**
  > 用 seedaudio 帮我写一条 60 秒的双人播客提示词，聊最新这期科技热点，声音要自然像真聊天，不要播音腔
- **给现成广告视频重新配英文声轨**
  > 用 seedaudio 看下这条 15 秒咖啡广告的镜头切点，写一条美式英文出海重配提示词，画面上的中文字幕不要读
- **做 HTML 动画科普视频 + 配音合成**
  > 用 seedaudio 做一个 30 秒讲黎曼猜想的 HTML 动画和配套 SeedAudio 提示词；等我把音频生成回来，你帮我合成 1080p MP4

## 独立命令行工具

仓库里自带两个可直接执行的零依赖脚本：

```bash
# 1. 提示词体检：查 10000 字符上限、时间轴连续性、语速密度（防 3 秒塞 20 字）、抽象词与分轨禁语
python3 scripts/check_prompt.py my_prompt.txt
python3 scripts/check_prompt.py references/templates.md --all-blocks

# 2. HTML 动画 + SeedAudio 音频一键渲染 1080p MP4（自动裁尾音 + 淡出）
python3 scripts/render_html_video.py \
  --html index.html \
  --audio generated.wav \
  --output final.mp4 \
  --duration 30 \
  --fps 30 \
  --fade-out 0.35
```

## 目录结构

```text
seedaudio/
├── SKILL.md                             # Agent 主入口（三大工作流 + 提示词心法）
├── references/
│   ├── prompt-craft.md                  # 四种模式、参数上限、语速校准与避坑细则
│   ├── templates.md                     # 6 套实测通过的复制即用范本
│   └── html-video-workflow.md           # HTML 动画声画卡点、波形对齐与验收清单
├── assets/
│   └── html-stage-template.html         # 1920x1080 确定性 Canvas 舞台模板（支持拖拽音频预览 + 导出钩子）
└── scripts/
    ├── check_prompt.py                  # 零依赖提示词体检脚本
    └── render_html_video.py             # 零 pip 依赖 CDP 逐帧渲染 + FFmpeg 合成脚本
```

## 提示词核心心法（速查）

1. **五段骨架**：总述定盘 → 人物音色设定 → 参考素材用途（`@音频1`）→ 全局段 `[0.0s:总时长]` → 连续分段 `[起s:止s]`。
2. **只写耳朵能听见的细节**：不写「高级音乐」，写「稀疏钢琴短句配低音弦乐」；音效写清声源、动作、质感和远近。
3. **字数卡秒数**：戏剧/广告慢语速约 **3 秒 6–10 字**，播客/科普快口播约 **4–5 字/秒**（超过 5.8 字/秒极易抢词）；超过 30 秒务必写时间轴。
4. **不要的声音直接明说**：无配乐、去风噪、画面文字无需朗读；声音分离只写「要保留的声音」且只用听觉特征。

## 许可

[MIT](./LICENSE)
