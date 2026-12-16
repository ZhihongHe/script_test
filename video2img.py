import subprocess
from pathlib import Path

# ============================================================
# 配置
# ============================================================

FFMPEG_EXE = r"C:\Tools\ffmpeg-4.0.2-win64-static\bin\ffmpeg.exe"

ROOT_DIR = Path(r"C:\Users\zhihong.he\Desktop\xiaomi")

# 每隔 skip_num 帧保留一帧
# 例如：
# 1 -> 保留所有帧
# 2 -> 保留 0,2,4,6...
# 10 -> 保留 0,10,20,30...
skip_num = 1

VIDEO_EXTS = {
    ".ts",
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
    ".flv",
    ".webm",
    ".mpeg",
    ".mpg",
    ".m2ts",
    ".mts",
    ".wmv",
    ".3gp",
}

# ============================================================
# 主逻辑
# ============================================================

for video_path in ROOT_DIR.rglob("*"):

    if not video_path.is_file():
        continue

    if video_path.suffix.lower() not in VIDEO_EXTS:
        continue

    out_dir = video_path.parent / video_path.stem

    # 已处理则跳过
    if out_dir.exists() and any(out_dir.glob("*.bmp")):
        print(f"[SKIP] {video_path}")
        continue

    out_dir.mkdir(parents=True, exist_ok=True)

    # ffmpeg select:
    # frame0 frame10 frame20 ...
    select_expr = f"not(mod(n\\,{skip_num}))"

    cmd = [
        FFMPEG_EXE,
        "-hide_banner",
        "-loglevel", "error",
        "-i", str(video_path),
        "-vf", f"select='{select_expr}'",
        "-vsync", "0",
        "-c:v", "bmp",
        "-start_number", "0",
        "-y",
        str(out_dir / f"{video_path.stem}_%04d.bmp")
    ]

    print(f"[PROCESS] {video_path}")

    try:
        subprocess.run(cmd, check=True)

        bmp_num = len(list(out_dir.glob("*.bmp")))

        print(
            f"[DONE] {video_path.name} "
            f"-> {bmp_num} bmp"
        )

    except subprocess.CalledProcessError as e:
        print(f"[FAILED] {video_path}")
        print(e)

print("All Finished.")