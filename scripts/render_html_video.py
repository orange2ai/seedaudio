#!/usr/bin/env python3
"""
Deterministic HTML Canvas Animation + SeedAudio 1.5 Audio -> 1080p MP4 Renderer

Zero pip dependencies: uses only Python 3 standard library + local Chrome/Chromium
(via Chrome DevTools Protocol) + FFmpeg.

The target HTML page should support:
  - ?export=1 query flag to hide interactive HUD/controls
  - window.__STAGE__.renderAt(seconds) (preferred) OR ?t=<seconds> seek parameter

Usage:
  python3 scripts/render_html_video.py \
    --html index.html \
    --audio generated.wav \
    --output final.mp4 \
    --duration 30 \
    --fps 30 \
    --fade-out 0.35
"""

from __future__ import annotations

import argparse
import base64
import functools
import hashlib
import http.server
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional


def find_chrome() -> str:
    candidates = [
        os.environ.get("CHROME_BIN", ""),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    raise RuntimeError(
        "Chrome/Chromium not found. Install Chrome or set CHROME_BIN=/path/to/chrome."
    )


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class QuietHTTPHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_static_server(directory: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    port = find_free_port()
    handler = functools.partial(QuietHTTPHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


class MinimalWebSocket:
    """Minimal RFC 6455 client over stdlib sockets for local Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 30.0):
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        self.sock = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))

        response = b""
        while b"\r\n\r\n" not in response:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake closed unexpectedly.")
            response += chunk

        header_text = response.split(b"\r\n\r\n", 1)[0].decode("latin1")
        if " 101 " not in header_text.splitlines()[0]:
            raise RuntimeError(f"WebSocket handshake failed: {header_text.splitlines()[0]}")

        expected_accept = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected_accept not in header_text:
            raise RuntimeError("Invalid Sec-WebSocket-Accept header.")

        self._buffer = response.split(b"\r\n\r\n", 1)[1]

    def _read_exact(self, n: int) -> bytes:
        while len(self._buffer) < n:
            chunk = self.sock.recv(max(65536, n - len(self._buffer)))
            if not chunk:
                raise RuntimeError("WebSocket connection closed while reading.")
            self._buffer += chunk
        out = self._buffer[:n]
        self._buffer = self._buffer[n:]
        return out

    def send_text(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])  # FIN + text frame
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _send_pong(self, payload: bytes) -> None:
        mask = os.urandom(4)
        header = bytearray([0x8A, 0x80 | len(payload)]) + mask
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def recv_text(self) -> str:
        chunks = []
        while True:
            b1, b2 = self._read_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask = self._read_exact(4) if masked else b""
            data = self._read_exact(length)
            if masked:
                data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))

            if opcode == 0x9:  # Ping
                self._send_pong(data)
                continue
            if opcode == 0x8:  # Close
                raise RuntimeError("WebSocket closed by browser.")
            if opcode in (0x1, 0x0):  # Text or continuation
                chunks.append(data)
                if fin:
                    return b"".join(chunks).decode("utf-8")

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


class CDPClient:
    def __init__(self, ws_url: str):
        self.ws = MinimalWebSocket(ws_url)
        self._id = 0

    def call(self, method: str, params: Optional[dict] = None) -> dict:
        self._id += 1
        req_id = self._id
        msg = {"id": req_id, "method": method}
        if params:
            msg["params"] = params
        self.ws.send_text(json.dumps(msg))
        while True:
            raw = self.ws.recv_text()
            data = json.loads(raw)
            if data.get("id") == req_id:
                if "error" in data:
                    raise RuntimeError(f"CDP error on {method}: {data['error']}")
                return data.get("result", {})

    def close(self) -> None:
        self.ws.close()


def wait_for_cdp_ws(port: int, timeout: float = 15.0) -> str:
    deadline = time.time() + timeout
    url = f"http://127.0.0.1:{port}/json/list"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                tabs = json.loads(resp.read().decode("utf-8"))
                for tab in tabs:
                    if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                        return tab["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("Timed out waiting for Chrome DevTools Protocol endpoint.")


def probe_duration(media_path: Path) -> Optional[float]:
    if not shutil.which("ffprobe"):
        return None
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=nw=1:nk=1",
        str(media_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    try:
        return float(out)
    except ValueError:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render a deterministic HTML Canvas stage + SeedAudio track into a 1080p MP4."
    )
    parser.add_argument("--html", required=True, help="Path to HTML animation file")
    parser.add_argument("--audio", default=None, help="Path to SeedAudio .wav/.mp3/.m4a track (optional)")
    parser.add_argument("--output", required=True, help="Output MP4 file path")
    parser.add_argument("--duration", type=float, default=None, help="Target duration in seconds (defaults to stage duration or audio length)")
    parser.add_argument("--fps", type=int, default=30, help="Frame rate (default: 30)")
    parser.add_argument("--width", type=int, default=1920, help="Viewport width (default: 1920)")
    parser.add_argument("--height", type=int, default=1080, help="Viewport height (default: 1080)")
    parser.add_argument("--fade-out", type=float, default=0.35, help="Audio fade-out duration in seconds at clip end (default: 0.35, 0 to disable)")
    parser.add_argument("--no-subtitles", action="store_true", help="Pass ?sub=0 to disable built-in HTML subtitles")
    parser.add_argument("--crf", type=int, default=18, help="H.264 CRF quality (default: 18, lower is higher quality)")
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    if not html_path.exists():
        print(f"HTML file not found: {html_path}", file=sys.stderr)
        return 2

    audio_path = Path(args.audio).resolve() if args.audio else None
    if audio_path and not audio_path.exists():
        print(f"Audio file not found: {audio_path}", file=sys.stderr)
        return 2

    if not shutil.which("ffmpeg"):
        print("ffmpeg not found in PATH. Install ffmpeg first (e.g., brew install ffmpeg).", file=sys.stderr)
        return 2

    chrome_bin = find_chrome()
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    server, http_port = start_static_server(html_path.parent)
    cdp_port = find_free_port()
    user_data_dir = tempfile.mkdtemp(prefix="seedaudio-cdp-")

    query = "export=1" + ("&sub=0" if args.no_subtitles else "")
    page_url = f"http://127.0.0.1:{http_port}/{urllib.parse.quote(html_path.name)}?{query}"

    chrome_proc = subprocess.Popen(
        [
            chrome_bin,
            "--headless=new",
            "--disable-gpu-sandbox",
            "--no-first-run",
            "--no-default-browser-check",
            "--hide-scrollbars",
            f"--window-size={args.width},{args.height}",
            f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={user_data_dir}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cdp = None
    ffmpeg_proc = None
    try:
        ws_url = wait_for_cdp_ws(cdp_port)
        cdp = CDPClient(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": args.width,
                "height": args.height,
                "deviceScaleFactor": 1,
                "mobile": False,
            },
        )

        cdp.call("Page.navigate", {"url": page_url})
        time.sleep(1.0)

        # Wait for fonts and stage hook
        stage_info = cdp.call(
            "Runtime.evaluate",
            {
                "expression": """
                    (async () => {
                      if (document.fonts && document.fonts.ready) await document.fonts.ready;
                      return {
                        hasStage: Boolean(window.__STAGE__ && typeof window.__STAGE__.renderAt === 'function'),
                        duration: window.__STAGE__ ? Number(window.__STAGE__.duration || 0) : 0
                      };
                    })()
                """,
                "awaitPromise": True,
                "returnByValue": True,
            },
        )["result"]["value"]

        has_stage_hook = bool(stage_info.get("hasStage"))
        stage_duration = float(stage_info.get("duration") or 0.0)
        audio_duration = probe_duration(audio_path) if audio_path else None

        duration = args.duration or (stage_duration if stage_duration > 0 else audio_duration)
        if not duration or duration <= 0:
            raise RuntimeError("Could not infer duration. Pass --duration <seconds> explicitly.")

        if audio_duration and audio_duration - duration > 0.5:
            print(
                f"Note: Audio is {audio_duration:.2f}s while target duration is {duration:.2f}s — "
                f"trimming audio cleanly at {duration:.2f}s (removes trailing tail / watermark)."
            )

        total_frames = int(round(duration * args.fps))
        print(
            f"Rendering {total_frames} frames ({duration:.2f}s @ {args.fps}fps, {args.width}x{args.height}) "
            f"via {'window.__STAGE__.renderAt' if has_stage_hook else '?t= reload'}..."
        )

        # Build FFmpeg command reading raw PNG frames via stdin
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "-r",
            str(args.fps),
            "-i",
            "-",
        ]

        if audio_path:
            ffmpeg_cmd.extend(["-i", str(audio_path)])

        ffmpeg_cmd.extend(
            [
                "-t",
                f"{duration:.6f}",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "medium",
                "-crf",
                str(args.crf),
                "-movflags",
                "+faststart",
            ]
        )

        if audio_path:
            af_parts = [f"atrim=0:{duration:.6f}", "asetpts=PTS-STARTPTS"]
            if args.fade_out > 0 and duration > args.fade_out:
                fade_start = max(0.0, duration - args.fade_out)
                af_parts.append(f"afade=t=out:st={fade_start:.4f}:d={args.fade_out:.4f}")
            ffmpeg_cmd.extend(
                [
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-af",
                    ",".join(af_parts),
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                ]
            )

        ffmpeg_cmd.append(str(out_path))
        ffmpeg_proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
        assert ffmpeg_proc.stdin is not None

        t0 = time.time()
        for frame in range(total_frames):
            t_sec = frame / args.fps
            if has_stage_hook:
                cdp.call(
                    "Runtime.evaluate",
                    {
                        "expression": f"window.__STAGE__.renderAt({t_sec:.6f});",
                        "returnByValue": False,
                    },
                )
            else:
                cdp.call("Page.navigate", {"url": f"{page_url}&t={t_sec:.6f}"})
                time.sleep(0.05)

            shot = cdp.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            png_bytes = base64.b64decode(shot["data"])
            ffmpeg_proc.stdin.write(png_bytes)

            if (frame + 1) % max(1, args.fps * 5) == 0 or frame + 1 == total_frames:
                elapsed = time.time() - t0
                pct = (frame + 1) * 100.0 / total_frames
                print(f"  [{pct:5.1f}%] {frame + 1}/{total_frames} frames ({elapsed:.1f}s)")

        ffmpeg_proc.stdin.close()
        rc = ffmpeg_proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}")

        size_mb = out_path.stat().st_size / (1024 * 1024)
        print(f"Done: {out_path} ({size_mb:.2f} MB)")
        return 0

    finally:
        if cdp:
            cdp.close()
        chrome_proc.terminate()
        try:
            chrome_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            chrome_proc.kill()
        server.shutdown()
        shutil.rmtree(user_data_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
