import subprocess
from pathlib import Path

# 根目录
img_dir = Path(
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\jaggy_video"
)

# ffmpeg路径
ffmpeg_exe = r"C:\Tools\ffmpeg-4.0.2-win64-static\bin\ffmpeg.exe"
ffprobe_exe = str(Path(ffmpeg_exe).with_name("ffprobe.exe"))

# 输出目录
sequence_output_dir = Path(
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\jaggy_video"
)

sequence_output_dir.mkdir(parents=True, exist_ok=True)

# 图片名过滤
postfix_name = ""
name_filter = f"{postfix_name}.png"  # ""表示所有图片

# 每张图片显示时间
duration_per_image = 3

# 支持格式
exts = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


def probe_size(path):
    """返回 (宽, 高)，失败返回 None。"""
    cmd = [
        ffprobe_exe,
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
    return n + (n % 2)


# 修复1：rglob("*") 只返回子项，永远不包含 img_dir 自身；
# 而图片全在根目录、没有子文件夹时，循环一次都不会进入，
# 结果就是只打印 "Done." 而不生成任何视频。这里把根目录补上。
folders = [img_dir] + [p for p in sorted(img_dir.rglob("*")) if p.is_dir()]

if len(folders) == 1:
    print(f"提示：{img_dir} 下没有子文件夹，只处理根目录自身的图片。")

for folder in folders:

    imgs = sorted(
        [
            p
            for p in folder.iterdir()
            if p.is_file()
            and p.suffix.lower() in exts
            and name_filter in p.name
        ]
    )

    if len(imgs) == 0:
        continue

    print(f"\nProcessing folder: {folder}")
    print(f"Found {len(imgs)} images.")

    # 修复2：concat 分离器要求所有帧尺寸完全一致。
    # 这批图片里 1920x1080 和 856x480 混在一起，直接 concat 会报错，
    # 所以按最大宽高做画布，等比缩放后补黑边。
    sizes = [s for s in (probe_size(p) for p in imgs) if s]
    if sizes:
        canvas_w = even(max(w for w, _ in sizes))
        canvas_h = even(max(h for _, h in sizes))
    else:
        canvas_w, canvas_h = 1920, 1080

    vf = (
        f"scale={canvas_w}:{canvas_h}:force_original_aspect_ratio=decrease,"
        f"pad={canvas_w}:{canvas_h}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"setsar=1"
    )

    concat_file = folder / "concat.txt"

    with open(concat_file, "w", encoding="utf-8") as f:

        for img in imgs:
            f.write(f"file '{img.as_posix()}'\n")
            f.write(f"duration {duration_per_image}\n")

        # 最后一张重复一次
        f.write(f"file '{imgs[-1].as_posix()}'\n")

    # 修复3：根目录相对自身的 parts 是空元组，
    # "_".join(()) == "" 会生成 ".mp4" 这种隐藏文件，用目录名兜底。
    relative_name = folder.relative_to(img_dir)
    parts = list(relative_name.parts)
    video_name = "_".join(parts) if parts else img_dir.name
    out_mp4 = sequence_output_dir / f"{video_name}{postfix_name}.mp4"

    cmd = [
        ffmpeg_exe,
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-r", "1",
        "-vf", vf,
        "-c:v", "libx265",
        "-pix_fmt", "yuv420p",
        "-x265-params", "qp=0",
        "-y",
        str(out_mp4)
    ]

    print(f"Creating: {out_mp4}  ({canvas_w}x{canvas_h})")

    proc = subprocess.run(cmd, capture_output=True, text=True)

    if proc.returncode != 0:
        print(f"[FAILED] ffmpeg 返回 {proc.returncode}")
        print(proc.stderr[-3000:])
        continue

    concat_file.unlink(missing_ok=True)
    print(f"[OK] {out_mp4}")

print("Done.")
