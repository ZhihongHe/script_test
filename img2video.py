"""图片转视频工具（两种模式，每次运行二选一）

模式1：同一个文件夹里的所有图片 -> 合成一个视频
模式2：每张图片 -> 各自生成一个视频

用法（不带参数时使用下面"配置"里的默认值）：

    python img2video.py                      # 用 MODE 常量决定模式
    python img2video.py --mode 1             # 文件夹内全部图片 -> 一个视频
    python img2video.py --mode 2             # 每张图片 -> 一个视频

    python img2video.py --mode 1 --dir   D:\\pics\\case01
    python img2video.py --mode 2 --image D:\\pics\\a.png
    python img2video.py --mode 2 --image D:\\pics      # 该目录下每张图各出一个视频

    --out 指定输出目录，--duration 指定每张图显示秒数，--filter 指定文件名关键字

改配置区也能实现同样效果（不带 --mode/--image 时生效）：

    MODE = 2
    MODE2_INPUT = IMG_DIR            # 给文件夹：每张图各出一个视频
    MODE2_INPUT = IMG_DIR / "a.png"  # 给文件：单张图出一个视频
    OUTPUT_DIR = Path(r"D:\videos")  # 建议单独指定输出目录
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# ============================================================
# 配置
# ============================================================

# ffmpeg / ffprobe 路径
FFMPEG_EXE = r"C:\Tools\ffmpeg-4.0.2-win64-static\bin\ffmpeg.exe"
FFPROBE_EXE = str(Path(FFMPEG_EXE).with_name("ffprobe.exe"))

# 模式：1 = 文件夹内所有图片合成一个视频；2 = 每张图片各生成一个视频
MODE = 2

# 根目录（模式1：处理根目录及其所有子文件夹，每个文件夹出一个视频）
IMG_DIR = Path(
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\jaggy_video"
)

# 模式2的输入：单个图片文件，或者一个文件夹（文件夹内每张图各出一个视频）
#   - 单图：MODE2_INPUT = IMG_DIR / "a.png"
#   - 整目录：MODE2_INPUT = IMG_DIR      （推荐配合 OUTPUT_DIR 指定输出位置）
MODE2_INPUT = IMG_DIR

# 输出目录（留空则输出到输入图片所在目录）
OUTPUT_DIR = Path(
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\jaggy_video"
)

# 图片名过滤：文件名必须包含该字符串，"" 表示不过滤
NAME_FILTER = ""

# 每张图片显示时间（秒），可以是小数
DURATION = 3

# 输出帧率
FPS = 30

# 支持的图片格式
EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

# 编码参数（libx265 无损；想减小体积可换成 ["-c:v","libx265","-crf","18"]）
VIDEO_CODEC_ARGS = [
    "-c:v", "libx265",
    "-pix_fmt", "yuv420p",
    "-x265-params", "qp=0",
]

# 一次编码最多带多少张图片。图片特别多时自动分段编码再拼接，
# 避免 Windows 命令行过长（约 32K 字符上限）
CHUNK_SIZE = 100


# ============================================================
# 工具函数
# ============================================================

def probe_size(path):
    """返回 (宽, 高)，失败返回 None。"""
    cmd = [
        FFPROBE_EXE,
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "csv=s=x:p=0",
        str(path),
    ]
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30
        ).stdout.strip()
        w, h = out.split("x")[:2]
        return int(w), int(h)
    except Exception:
        return None


def even(n):
    """yuv420p 要求宽高为偶数。"""
    return n + (n % 2)


def collect_images(folder, name_filter=""):
    """取目录下（不递归）按名字排序的图片。"""
    return sorted(
        p
        for p in folder.iterdir()
        if p.is_file()
        and p.suffix.lower() in EXTS
        and name_filter in p.name
    )


def canvas_size(imgs):
    """所有图片统一到最大宽高的画布，避免尺寸不一致导致编码失败。"""
    sizes = [s for s in (probe_size(p) for p in imgs) if s]
    if not sizes:
        return 1920, 1080
    return (
        even(max(w for w, _ in sizes)),
        even(max(h for _, h in sizes)),
    )


def canvas_filter(w, h):
    """等比缩放到画布内，再居中补黑边，保证每帧尺寸、像素格式一致。"""
    return (
        f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"setsar=1,fps={FPS}"
    )


def run_ffmpeg(cmd, out_path):
    """执行 ffmpeg，成功返回 True。"""
    print(f"[RUN] {Path(out_path).name}")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"[FAILED] ffmpeg 返回 {proc.returncode}")
        print(proc.stderr[-3000:])
        return False
    print(f"[OK] {out_path}")
    return True


def encode_images(imgs, out_path, w, h, duration):
    """把 images 按顺序编码成一个视频：每张图停留 duration 秒。

    用 -loop 1 -t duration 逐张输入，再用 concat 滤镜拼接，
    这样总时长严格等于 图片数 * duration（concat 分离器会多出/丢失末帧时长）。
    """
    filter_part = canvas_filter(w, h)

    if len(imgs) == 1:
        cmd = (
            [FFMPEG_EXE, "-hide_banner", "-loop", "1",
             "-framerate", str(FPS), "-t", str(duration),
             "-i", str(imgs[0]), "-vf", filter_part, "-r", str(FPS)]
            + VIDEO_CODEC_ARGS + ["-y", str(out_path)]
        )
        return run_ffmpeg(cmd, out_path)

    input_args = []
    for img in imgs:
        input_args += [
            "-loop", "1", "-framerate", str(FPS), "-t", str(duration),
            "-i", str(img),
        ]

    chains = [
        f"[{i}:v]{filter_part}[v{i}]" for i in range(len(imgs))
    ]
    labels = "".join(f"[v{i}]" for i in range(len(imgs)))
    graph = (
        ";".join(chains)
        + f";{labels}concat=n={len(imgs)}:v=1:a=0[out]"
    )

    cmd = (
        [FFMPEG_EXE, "-hide_banner"] + input_args
        + ["-filter_complex", graph, "-map", "[out]", "-r", str(FPS)]
        + VIDEO_CODEC_ARGS + ["-y", str(out_path)]
    )
    return run_ffmpeg(cmd, out_path)


def concat_segments(segments, out_path, work_dir):
    """把同参数的视频片段无损拼接成一个视频。"""
    list_file = work_dir / "segments.txt"
    with open(list_file, "w", encoding="utf-8") as f:
        for seg in segments:
            f.write(f"file '{seg.as_posix()}'\n")

    cmd = [
        FFMPEG_EXE, "-hide_banner",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-c", "copy", "-y", str(out_path),
    ]
    return run_ffmpeg(cmd, out_path)


# ============================================================
# 模式1：一个文件夹 -> 一个视频
# ============================================================

def folder_to_video(folder, out_dir, duration, name_filter="", video_name=None):
    imgs = collect_images(folder, name_filter)
    if not imgs:
        print(f"[SKIP] {folder} 没有符合条件的图片")
        return False

    print(f"\n[模式1] {folder} -> 找到 {len(imgs)} 张图片")
    w, h = canvas_size(imgs)

    # 子文件夹用 "父_子" 命名，避免不同层级的同名文件夹互相覆盖
    out_mp4 = out_dir / f"{video_name or folder.name}.mp4"

    # 图片少：一次编码完成
    if len(imgs) <= CHUNK_SIZE:
        return encode_images(imgs, out_mp4, w, h, duration)

    # 图片多：分段编码后无损拼接（中间文件放在输出目录下的临时文件夹里）
    print(f"  {len(imgs)} 张图片超过 {CHUNK_SIZE} 张，分段编码后拼接")
    tmp_dir = out_dir / ".img2video_tmp"
    shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    segments = []
    try:
        for i in range(0, len(imgs), CHUNK_SIZE):
            chunk = imgs[i:i + CHUNK_SIZE]
            seg = tmp_dir / f"part_{i // CHUNK_SIZE:03d}.mp4"
            print(f"  [段 {i // CHUNK_SIZE + 1}] {len(chunk)} 张图片")
            if not encode_images(chunk, seg, w, h, duration):
                return False
            segments.append(seg)

        return concat_segments(segments, out_mp4, tmp_dir)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ============================================================
# 模式2：一张图片 -> 一个视频
# ============================================================

def image_to_video(img, out_dir, duration):
    if not img.is_file() or img.suffix.lower() not in EXTS:
        print(f"[SKIP] 不是支持的图片: {img}")
        return False

    size = probe_size(img)
    if size is None:
        print(f"[FAILED] 无法读取图片尺寸: {img}")
        return False
    w, h = even(size[0]), even(size[1])

    print(f"\n[模式2] {img.name} -> 一个视频")
    out_mp4 = out_dir / f"{img.stem}.mp4"
    return encode_images([img], out_mp4, w, h, duration)


# ============================================================
# 入口
# ============================================================

def parse_args():
    parser = argparse.ArgumentParser(
        description="图片转视频：模式1 一个文件夹一个视频，模式2 一张图片一个视频"
    )
    parser.add_argument(
        "--mode", type=int, choices=(1, 2), default=MODE,
        help="1 = 文件夹内所有图片合成一个视频；2 = 每张图片各生成一个视频",
    )
    parser.add_argument(
        "--dir", type=Path, default=None,
        help="输入文件夹（模式1）",
    )
    parser.add_argument(
        "--image", type=Path, default=None,
        help="输入图片或图片所在文件夹（模式2）",
    )
    parser.add_argument(
        "--out", type=Path, default=None,
        help="输出目录，默认与输入图片同目录",
    )
    parser.add_argument(
        "--duration", type=float, default=DURATION,
        help=f"每张图片显示秒数，默认 {DURATION}",
    )
    parser.add_argument(
        "--filter", default=NAME_FILTER,
        help="文件名必须包含的关键字，默认不过滤",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if not Path(FFMPEG_EXE).is_file():
        print(f"[ERROR] 找不到 ffmpeg: {FFMPEG_EXE}")
        return 1

    ok_count = 0

    if args.mode == 1:
        # 模式1：根目录 + 所有子文件夹，每个文件夹出一个视频
        img_dir = Path(args.dir or IMG_DIR).resolve()
        if not img_dir.is_dir():
            print(f"[ERROR] 文件夹不存在: {img_dir}")
            return 1

        out_dir = Path(args.out or OUTPUT_DIR).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        # 输出目录若在输入目录内部，跳过它，避免把生成结果再当素材处理
        skip_out_subtree = out_dir != img_dir and img_dir in out_dir.parents
        folders = [img_dir] + [
            p for p in sorted(img_dir.rglob("*"))
            if p.is_dir()
            and not (skip_out_subtree and (p == out_dir or out_dir in p.parents))
        ]
        if len(folders) == 1:
            print(f"提示：{img_dir} 下没有子文件夹，只处理根目录自身的图片。")

        for folder in folders:
            # 用相对路径拼视频名；根目录没有 parts，用目录名兜底
            parts = folder.relative_to(img_dir).parts
            video_name = "_".join(parts) if parts else img_dir.name
            if folder_to_video(
                folder, out_dir, args.duration, args.filter, video_name
            ):
                ok_count += 1

    else:
        # 模式2：单张图片 -> 一个视频；给文件夹则每张图各出一个视频
        source = Path(args.image or MODE2_INPUT)
        if not source.exists():
            print(f"[ERROR] 路径不存在: {source}")
            return 1

        out_dir = Path(args.out or OUTPUT_DIR).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        if source.is_dir():
            imgs = collect_images(source, args.filter)
            if not imgs:
                print(f"[ERROR] {source} 下没有符合条件的图片")
                return 1
            print(f"共 {len(imgs)} 张图片，将分别生成 {len(imgs)} 个视频。")
        else:
            imgs = [source]

        for img in imgs:
            if image_to_video(img, out_dir, args.duration):
                ok_count += 1

    print(f"\nDone. 成功生成 {ok_count} 个视频，输出目录: "
          f"{args.out or OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
