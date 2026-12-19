"""Read-only local technical evidence for a short audio/video excerpt via external FFmpeg."""
import argparse
import array
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path


def inspect_media(path, start=0, seconds=10):
    path = Path(path).resolve(strict=True)
    if (
        not path.is_file()
        or str(path).startswith("\\\\")
        or not math.isfinite(start)
        or start < 0
        or not 1 <= seconds <= 60
    ):
        raise ValueError("Expected a local media file and at most 60 seconds")
    if path.suffix.lower() not in {
        ".wav", ".mp4", ".m4a", ".webm", ".mp3", ".mov", ".mkv", ".flac", ".aac", ".ogg"
    }:
        raise ValueError("Unsupported container")

    def read_stream(video):
        args = (
            ["-map", "0:v:0", "-vf", "fps=1,scale=1:1", "-pix_fmt", "rgb24", "-f", "rawvideo"]
            if video
            else ["-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "s16le"]
        )
        exe = shutil.which("ffmpeg")
        if not exe:
            raise FileNotFoundError("ffmpeg not found on PATH")
        cmd = [
            exe, "-nostdin", "-v", "error",
            "-protocol_whitelist", "file,pipe",
            "-format_whitelist", "wav,mov,matroska,webm,mp3,flac,aac,ogg",
            "-ss", str(start), "-i", str(path), "-t", str(seconds),
            *args, "-",
        ]
        run = subprocess.run(cmd, capture_output=True, timeout=45)
        return run.stdout if not run.returncode else b""

    data = read_stream(False)
    sound = array.array("h", data)
    if sys.byteorder == "big":
        sound.byteswap()
    db = []
    for offset in range(0, len(sound), 16000):
        seg = sound[offset:offset + 16000]
        power = sum(x * x for x in seg) / len(seg)
        db.append(round(10 * math.log10(power / 32768 ** 2), 2) if power else None)
    pixels = read_stream(True)
    if not sound and not pixels:
        raise ValueError("No decodable stream in excerpt")
    return dict(
        start_seconds=start,
        mono_rms_dbfs_per_second=db or "unavailable",
        frame_mean_rgb_1fps=[list(pixels[i:i + 3]) for i in range(0, len(pixels), 3)] or "unavailable",
        limits="null = digital silence. Technical samples only. No transcription or sync verdict.",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--seconds", type=int, default=10)
    a = p.parse_args()
    print(json.dumps(inspect_media(a.file, a.start, a.seconds)))


if __name__ == "__main__":
    main()
