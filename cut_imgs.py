import os
from pathlib import Path
from PIL import Image

# =====================
# 配置
# =====================

input_dir = r"C:\Tools\v2026_01_08a_pattern_gen_tool\tmp"
output_dir = r"C:\Tools\v2026_01_08a_pattern_gen_tool\tmp"

crop_width = 1920
crop_height = 1080
cut_mode = 3  # 0:左上，1：左下，2右上，3：右下，4：居中

IMG_EXTS = {".bmp", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}

os.makedirs(output_dir, exist_ok=True)

for img_path in Path(input_dir).rglob("*"):

    if not img_path.is_file():
        continue

    if img_path.suffix.lower() not in IMG_EXTS:
        continue

    try:
        img = Image.open(img_path)

        w, h = img.size

        # 居中裁剪区域
        if cut_mode == 0:   # 左上
            left = 0
            top = 0
        elif cut_mode == 1:   # 左下
            left = 0
            top = max(0, h-crop_height)
        elif cut_mode == 2:   # 右上
            left = max(0, w - crop_width)
            top = 0
        elif cut_mode == 3:   # 右下
            left = max(0, w - crop_width)
            top = max(0, h-crop_height)
        else:
            left = max(0, (w - crop_width) // 2)
            top = max(0, (h - crop_height) // 2)

        crop_w = min(w, crop_width)
        crop_h = min(h, crop_height)

        right = left + crop_w
        bottom = top + crop_h

        cropped = img.crop((left, top, right, bottom))

        save_path = Path(output_dir) / img_path.name
        cropped.save(save_path)

        print(
            f"{img_path.name}: "
            f"{w}x{h} -> "
            f"{cropped.size[0]}x{cropped.size[1]}"
        )

    except Exception as e:
        print(f"Error: {img_path} : {e}")

print("Done.")