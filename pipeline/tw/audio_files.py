"""Validate, audit, and safely write audio files used by the publishing pipeline."""

import os
import re
import subprocess
from pathlib import Path

LOCAL_AUDIO_PREFIX = "wr-local-"
_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)")
_MAX_VOL_RE = re.compile(r"max_volume:\s*([-\d.]+)\s*dB")
_MEAN_VOL_RE = re.compile(r"mean_volume:\s*([-\d.]+)\s*dB")


def is_local_only_audio(aid_or_path: str | Path) -> bool:
    """Return True if an audio ID or path belongs to non-redistributable local-preview TTS."""
    name = Path(aid_or_path).name if isinstance(aid_or_path, Path) else str(aid_or_path)
    return name.startswith(LOCAL_AUDIO_PREFIX) or f"/{LOCAL_AUDIO_PREFIX}" in str(aid_or_path)


def _has_mpeg_frame_sync(buf: bytes, start: int = 0) -> bool:
    """检查字节流在 start 附近是否包含合法 MPEG 音频帧同步头。"""
    limit = min(len(buf) - 3, start + 2048)
    for i in range(max(0, start), max(0, limit)):
        b0, b1, b2 = buf[i], buf[i + 1], buf[i + 2]
        if b0 != 0xFF or (b1 & 0xE0) != 0xE0:
            continue
        version = (b1 >> 3) & 0x03
        layer = (b1 >> 1) & 0x03
        bitrate = (b2 >> 4) & 0x0F
        sample_rate = (b2 >> 2) & 0x03
        if version != 1 and layer != 0 and bitrate not in (0, 15) and sample_rate != 3:
            return True
    return False


def is_valid_audio_bytes(data: bytes) -> bool:
    """校验内存中的 MP3 字节流具备合法 ID3v2/MPEG 音频帧头。"""
    size = len(data)
    if size < 32:
        return False
    if data.startswith(b"ID3"):
        if size < 10:
            return False
        ver, rev = data[3], data[4]
        sz_bytes = data[6:10]
        if ver == 0xFF or rev == 0xFF or any(b & 0x80 for b in sz_bytes):
            return False
        tag_size = (sz_bytes[0] << 21) | (sz_bytes[1] << 14) | (sz_bytes[2] << 7) | sz_bytes[3]
        frame_offset = 10 + tag_size
        if size < frame_offset + 4:
            return False
        return _has_mpeg_frame_sync(data, frame_offset)
    return _has_mpeg_frame_sync(data, 0)


def is_valid_audio(path: Path) -> bool:
    """校验 MP3 音频文件具备合法 ID3v2/MPEG 音频帧头（排除空文件、HTML 错误页与伪造文本桩）。"""
    try:
        if not path.is_file():
            return False
        size = path.stat().st_size
        if size < 32:
            return False
        with open(path, "rb") as f:
            head = f.read(4096)
        if head.startswith(b"ID3"):
            if len(head) < 10:
                return False
            ver, rev = head[3], head[4]
            sz_bytes = head[6:10]
            if ver == 0xFF or rev == 0xFF or any(b & 0x80 for b in sz_bytes):
                return False
            tag_size = (sz_bytes[0] << 21) | (sz_bytes[1] << 14) | (sz_bytes[2] << 7) | sz_bytes[3]
            frame_offset = 10 + tag_size
            if size < frame_offset + 4:
                return False
            if frame_offset + 4 <= len(head):
                return _has_mpeg_frame_sync(head, frame_offset)
            with open(path, "rb") as f:
                f.seek(frame_offset)
                return _has_mpeg_frame_sync(f.read(2048), 0)
        return _has_mpeg_frame_sync(head, 0)
    except OSError:
        return False


def verify_audio_file(
    path: Path,
    *,
    min_duration: float = 0.15,
    min_max_volume_db: float = -35.0,
    min_mean_volume_db: float = -55.0,
) -> dict:
    """使用 ffmpeg 解码并检测音量，确认 MP3 真实可解码、非静音且时长合理。"""
    if not is_valid_audio(path):
        return {"ok": False, "reason": "invalid_header", "path": str(path)}
    try:
        proc = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "reason": f"ffmpeg_error: {exc}", "path": str(path)}
    if proc.returncode != 0:
        return {"ok": False, "reason": f"decode_failed({proc.returncode})", "path": str(path)}
    err = proc.stderr
    dur_m = _DURATION_RE.search(err)
    dur = (
        int(dur_m.group(1)) * 3600 + int(dur_m.group(2)) * 60 + float(dur_m.group(3))
        if dur_m
        else 0.0
    )
    max_m = _MAX_VOL_RE.search(err)
    mean_m = _MEAN_VOL_RE.search(err)
    max_db = float(max_m.group(1)) if max_m else -999.0
    mean_db = float(mean_m.group(1)) if mean_m else -999.0
    if dur < min_duration:
        return {"ok": False, "reason": f"too_short({dur:.2f}s)", "duration": dur, "max_db": max_db, "mean_db": mean_db}
    if max_db < min_max_volume_db or mean_db < min_mean_volume_db:
        return {"ok": False, "reason": f"silent(max={max_db}dB,mean={mean_db}dB)", "duration": dur, "max_db": max_db, "mean_db": mean_db}
    return {"ok": True, "duration": round(dur, 3), "max_db": max_db, "mean_db": mean_db, "size": path.stat().st_size}


def atomic_write(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
