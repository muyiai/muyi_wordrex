"""Validate and safely write audio files used by the publishing pipeline."""

import os
from pathlib import Path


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


def atomic_write(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
