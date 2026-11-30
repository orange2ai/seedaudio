#!/usr/bin/env python3
"""
SeedAudio 1.5 Prompt Linter (check_prompt.py)

Zero-dependency validator for SeedAudio 1.5 prompts (text-to-audio, video dubbing,
HTML explainer audio, and stem separation).

Usage:
  python3 scripts/check_prompt.py prompt.txt
  python3 scripts/check_prompt.py templates.md --block 1
  python3 scripts/check_prompt.py templates.md --all-blocks
  python3 scripts/check_prompt.py separation.txt --mode separation
"""

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

MAX_CHARS = 10000
MAX_DURATION_S = 360.0

TIME_TAG_RE = re.compile(r"\[(\d+(?:\.\d+)?)s\s*:\s*(\d+(?:\.\d+)?)s\]")
QUOTE_RE = re.compile(r"[“\"]([^”\"]+)[”\"]")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")

VAGUE_PHRASES = [
    "高级的音乐",
    "高级音乐",
    "史诗感配乐",
    "震撼音效",
    "很好听的",
    "动人的音乐",
    "专业配音",
    "cinematic music",
    "epic music",
    "nice voice",
    "good sound effect",
]

VISUAL_WORDS_SEPARATION = [
    "穿红衣服",
    "穿蓝衣服",
    "穿白衣服",
    "穿黑衣服",
    "左边的人",
    "右边的人",
    "戴眼镜的",
    "画面里",
    "镜头里",
]

NEGATIVE_SEPARATION_PATTERNS = [
    re.compile(r"去掉[^，。\n]{1,12}声"),
    re.compile(r"去除[^，。\n]{1,12}声"),
    re.compile(r"删除[^，。\n]{1,12}声"),
    re.compile(r"不要[^，。\n]{1,12}声"),
]


def extract_code_blocks(text: str) -> List[str]:
    blocks = re.findall(r"```(?:text|txt|prompt)?\s*\n(.*?)```", text, flags=re.S)
    return [b.strip() for b in blocks if b.strip()]


def parse_segments(text: str) -> List[Tuple[float, float, str]]:
    matches = list(TIME_TAG_RE.finditer(text))
    segments = []
    for idx, m in enumerate(matches):
        start = float(m.group(1))
        end = float(m.group(2))
        body_start = m.end()
        body_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[body_start:body_end].strip()
        segments.append((start, end, body))
    return segments


def analyze_dialogue_density(body: str, duration: float) -> Tuple[int, int, float, float]:
    quotes = QUOTE_RE.findall(body)
    joined = " ".join(quotes)
    cjk_count = len(CJK_RE.findall(joined))
    latin_words = len(LATIN_WORD_RE.findall(joined))
    cjk_rate = cjk_count / duration if duration > 0 else 0.0
    latin_rate = latin_words / duration if duration > 0 else 0.0
    return cjk_count, latin_words, cjk_rate, latin_rate


def lint_separation(text: str) -> Tuple[List[str], List[str], dict]:
    errors: List[str] = []
    warnings: List[str] = []

    char_count = len(text)
    if char_count > MAX_CHARS:
        errors.append(f"提示词长度 {char_count} 字符，超过上限 {MAX_CHARS}。")

    if "保留" not in text:
        warnings.append("声音分离建议显式写出每条音轨『保留的声音』，而非只说要去掉什么。")

    for pat in NEGATIVE_SEPARATION_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append(
                f"检测到反向剔除表述「{m.group(0)}」：声音分离模式应描述『要保留的声音』，而不是要去掉的声音。"
            )

    for word in VISUAL_WORDS_SEPARATION:
        if word in text:
            errors.append(
                f"检测到视觉描述「{word}」：声音分离只解析音频不看画面，请改用声音特征（如性别、音区、音色质感）。"
            )

    track_hits = re.findall(r"第[一二三四五六1-6]条音轨", text)
    if len(track_hits) > 6:
        errors.append(f"检测到 {len(track_hits)} 条音轨描述，SeedAudio 1.5 最多支持拆分 6 条音轨。")

    stats = {
        "mode": "separation",
        "chars": char_count,
        "tracks_mentioned": len(track_hits),
    }
    return errors, warnings, stats


def lint_timeline_prompt(text: str) -> Tuple[List[str], List[str], dict]:
    errors: List[str] = []
    warnings: List[str] = []

    char_count = len(text)
    if char_count > MAX_CHARS:
        errors.append(f"提示词长度 {char_count} 字符，超过 SeedAudio 1.5 上限 {MAX_CHARS}。")

    if re.search(r"^\s*#{1,6}\s+", text, flags=re.M):
        warnings.append("提示词内包含 Markdown 标题（# ...），粘贴进 SeedAudio 输入框前建议清理为纯文本段落。")

    for phrase in VAGUE_PHRASES:
        if phrase.lower() in text.lower():
            warnings.append(f"检测到抽象形容词「{phrase}」：建议替换为可听见的乐器/质感/远近特征。")

    segments = parse_segments(text)
    if not segments:
        dur_hint = re.search(r"(\d+)\s*秒", text)
        if dur_hint and int(dur_hint.group(1)) > 30:
            errors.append(
                f"提示词声称时长 {dur_hint.group(1)} 秒，但未写任何 [start:end] 时间轴；超过 30 秒极易提前截断。"
            )
        else:
            warnings.append("未检测到 [start:end] 时间轴分段；若需精确卡点或超过 30 秒，强烈建议补齐全局段与分段。")
        return errors, warnings, {"mode": "timeline", "chars": char_count, "segments": 0}

    # Detect global segment (first segment spanning >= 80% of max end time and starting at 0)
    max_end = max(end for _, end, _ in segments)
    if max_end > MAX_DURATION_S:
        errors.append(f"时间轴最大终点为 {max_end:.1f}s，超过单次生成上限 {MAX_DURATION_S:.0f}s（6 分钟）。")

    global_seg = None
    body_segs = []
    for idx, seg in enumerate(segments):
        start, end, body = seg
        if end <= start:
            errors.append(f"时间段 [{start}s:{end}s] 终点不大于起点。")
            continue
        if idx == 0 and start == 0.0 and end >= max_end * 0.85 and len(segments) > 1:
            global_seg = seg
        else:
            body_segs.append(seg)

    if global_seg is None:
        warnings.append("未检测到开头的全局段 [0.0s:总时长]；建议加上全局段锁定底噪、空间感与配乐主次。")

    target_total = global_seg[1] if global_seg else max_end

    # Check continuity and pacing on sequential body segments
    prev_end = None
    prev_start = None
    total_cjk = 0
    total_latin = 0

    for start, end, body in body_segs:
        dur = end - start
        cjk_n, latin_n, cjk_rate, latin_rate = analyze_dialogue_density(body, dur)
        total_cjk += cjk_n
        total_latin += latin_n

        # Nested micro-SFX cue inside previous dialogue window is valid
        is_nested = prev_start is not None and prev_end is not None and start >= prev_start and end <= prev_end

        if prev_end is not None and not is_nested:
            gap = start - prev_end
            if gap > 1.5:
                warnings.append(f"时间轴存在 {gap:.1f}s 空档：[{prev_end:.1f}s -> {start:.1f}s]。若刻意留白，建议写成连续段并明写静音。")
            elif gap < -0.5 and start < prev_start:
                errors.append(f"时间段 [{start}s:{end}s] 出现倒序（早于上一段起点 {prev_start}s）。")

        if not is_nested:
            prev_start = start
            prev_end = max(prev_end or 0.0, end)

        if cjk_n > 0 and cjk_rate > 5.8:
            warnings.append(
                f"[{start:.1f}s:{end:.1f}s] 中文台词过密：{cjk_n} 字 / {dur:.1f}s（{cjk_rate:.1f} 字/秒，建议 ≤ 5.5 字/秒），可能抢词或串段。"
            )
        if latin_n > 0 and latin_rate > 4.2:
            warnings.append(
                f"[{start:.1f}s:{end:.1f}s] 英文台词过密：{latin_n} 词 / {dur:.1f}s（{latin_rate:.1f} 词/秒，建议 ≤ 4.0 词/秒）。"
            )

    if body_segs and abs((prev_end or 0.0) - target_total) > 1.0:
        warnings.append(
            f"最后一段终点为 {prev_end:.1f}s，与全局总时长 {target_total:.1f}s 不一致。"
        )

    if "引号" not in text and (total_cjk > 0 or total_latin > 0):
        warnings.append("提示词里有台词但未说明『人物只说引号内的台词』，建议在总述句加上以防模型把旁白描述读出来。")

    stats = {
        "mode": "timeline",
        "chars": char_count,
        "duration_s": target_total,
        "has_global_segment": global_seg is not None,
        "segments": len(body_segs),
        "dialogue_cjk_chars": total_cjk,
        "dialogue_latin_words": total_latin,
    }
    return errors, warnings, stats


def print_report(label: str, errors: List[str], warnings: List[str], stats: dict) -> int:
    print(f"=== {label} ===")
    if stats["mode"] == "timeline":
        print(
            f"Chars: {stats['chars']}/{MAX_CHARS} | "
            f"Duration: {stats.get('duration_s', 0):.1f}s | "
            f"Global seg: {'yes' if stats.get('has_global_segment') else 'no'} | "
            f"Segments: {stats.get('segments', 0)} | "
            f"Dialogue: {stats.get('dialogue_cjk_chars', 0)} CJK / {stats.get('dialogue_latin_words', 0)} EN words"
        )
    else:
        print(
            f"Mode: separation | Chars: {stats['chars']}/{MAX_CHARS} | "
            f"Tracks mentioned: {stats['tracks_mentioned']}"
        )

    if not errors and not warnings:
        print("OK: No issues found.")
        return 0

    for err in errors:
        print(f"  [ERROR] {err}")
    for warn in warnings:
        print(f"  [WARN]  {warn}")

    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint SeedAudio 1.5 prompts for timing, density, and craft rules.")
    parser.add_argument("file", help="Path to prompt file (.txt or .md)")
    parser.add_argument("--mode", choices=["auto", "timeline", "separation"], default="auto")
    parser.add_argument("--block", type=int, default=None, help="1-based fenced code block index inside a Markdown file")
    parser.add_argument("--all-blocks", action="store_true", help="Lint every fenced code block in a Markdown file")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2

    raw = path.read_text(encoding="utf-8").strip()
    targets: List[Tuple[str, str]] = []

    blocks = extract_code_blocks(raw) if path.suffix.lower() == ".md" else []
    if blocks:
        if args.all_blocks:
            targets = [(f"{path.name} [block {i}]", b) for i, b in enumerate(blocks, 1)]
        elif args.block is not None:
            if args.block < 1 or args.block > len(blocks):
                print(f"Block index {args.block} out of range (1..{len(blocks)}).", file=sys.stderr)
                return 2
            targets = [(f"{path.name} [block {args.block}]", blocks[args.block - 1])]
        else:
            targets = [(f"{path.name} [block 1]", blocks[0])]
    else:
        targets = [(path.name, raw)]

    exit_code = 0
    for label, text in targets:
        mode = args.mode
        if mode == "auto":
            mode = "separation" if ("条音轨保留的声音" in text or "提取「" in text) else "timeline"
        if mode == "separation":
            errors, warnings, stats = lint_separation(text)
        else:
            errors, warnings, stats = lint_timeline_prompt(text)
        rc = print_report(label, errors, warnings, stats)
        if rc != 0:
            exit_code = rc
        if len(targets) > 1:
            print()

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
