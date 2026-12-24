import subprocess
from pathlib import Path

# ============================================================
# 配置
# ============================================================

FFMPEG_EXE = r"C:\Tools\ffmpeg-4.0.2-win64-static\bin\ffmpeg.exe"

ROOT_DIR = Path(r"C:\Users\zhihong.he\Desktop\samsong")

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

# 图片命名模式
# "original" -> 原有命名方式：{视频文件名}_{4位序号}.bmp
# "custom"   -> 自定义命名方式：{IMAGE_NAME_PREFIX}_{数字序号}.bmp
IMAGE_NAMING_MODE = "custom"

# 自定义图片文件名前缀
IMAGE_NAME_PREFIX = "frame"

# 自定义数字位数
IMAGE_NUMBER_DIGITS = 4

# 自定义起始编号
IMAGE_START_NUMBER = 0

# ============================================================
# 参数检查
# ============================================================

if IMAGE_NAMING_MODE not in ("original", "custom"):
    print(
        f"[ERROR] IMAGE_NAMING_MODE 只能是 \"original\" 或 \"custom\"，"
        f"当前值：{IMAGE_NAMING_MODE!r}"
    )
    raise SystemExit(1)

if IMAGE_NAMING_MODE == "custom":
    if (
        not isinstance(IMAGE_NAME_PREFIX, str)
        or IMAGE_NAME_PREFIX == ""
        or "/" in IMAGE_NAME_PREFIX
        or "\\" in IMAGE_NAME_PREFIX
    ):
        print(
            f"[ERROR] IMAGE_NAME_PREFIX 必须是非空字符串且不能包含路径分隔符，"
            f"当前值：{IMAGE_NAME_PREFIX!r}"
        )
        raise SystemExit(1)

    if (
        not isinstance(IMAGE_NUMBER_DIGITS, int)
        or isinstance(IMAGE_NUMBER_DIGITS, bool)
        or IMAGE_NUMBER_DIGITS <= 0
    ):
        print(
            f"[ERROR] IMAGE_NUMBER_DIGITS 必须是大于0的整数，"
            f"当前值：{IMAGE_NUMBER_DIGITS!r}"
        )
        raise SystemExit(1)

    if (
        not isinstance(IMAGE_START_NUMBER, int)
        or isinstance(IMAGE_START_NUMBER, bool)
        or IMAGE_START_NUMBER < 0
    ):
        print(
            f"[ERROR] IMAGE_START_NUMBER 必须是大于或等于0的整数，"
            f"当前值：{IMAGE_START_NUMBER!r}"
        )
        raise SystemExit(1)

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

    if IMAGE_NAMING_MODE == "custom":
        # 自定义命名：{前缀}_{序号}.bmp
        # ffmpeg 的 %0Nd 会左补0，数字超过 N 位时完整输出、不截断
        # 前缀中的 % 需要转义为 %% 以免被 ffmpeg 当作格式符
        prefix = IMAGE_NAME_PREFIX.replace("%", "%%")
        output_pattern = f"{prefix}_%0{IMAGE_NUMBER_DIGITS}d.bmp"
        start_number = str(IMAGE_START_NUMBER)
    else:
        # 原有命名：{视频文件名}_0000.bmp
        output_pattern = f"{video_path.stem}_%04d.bmp"
        start_number = "0"

    cmd = [
        FFMPEG_EXE,
        "-hide_banner",
        "-loglevel", "error",
        "-i", str(video_path),
        "-vf", f"select='{select_expr}'",
        "-vsync", "0",
        "-c:v", "bmp",
        "-start_number", start_number,
        "-y",
        str(out_dir / output_pattern)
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