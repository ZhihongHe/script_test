import os
import cv2
from pathlib import Path


def img_encode_bgr(img, quality_factor):
    retval, img_ed = cv2.imencode(
        ".jpg",
        img,
        [int(cv2.IMWRITE_JPEG_QUALITY), quality_factor]
    )

    img_bgr = cv2.imdecode(img_ed, cv2.IMREAD_COLOR)

    return img_bgr


src_dir = r"C:\IPS\VPU\demosquito\mnr_c_output_dm"
dst_dir = r"C:\IPS\VPU\demosquito\mnr_encode_images"

img_exts = {
    ".bmp",
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".webp"
}

for root, dirs, files in os.walk(src_dir):

    for file in files:

        ext = Path(file).suffix.lower()

        if ext not in img_exts:
            continue

        src_path = os.path.join(root, file)

        img = cv2.imread(src_path)

        if img is None:
            print(f"Read failed: {src_path}")
            continue

        rel_dir = os.path.relpath(root, src_dir)

        save_dir = os.path.join(dst_dir, rel_dir)

        os.makedirs(save_dir, exist_ok=True)

        stem = Path(file).stem

        # quality = 60,65,70,...95
        # for quality_factor in range(60, 96, 5):
        for quality_factor in range(90, 100, 2):

            img_jpeg = img_encode_bgr(
                img,
                quality_factor
            )

            save_name = f"{stem}_Q{quality_factor}.bmp"

            save_path = os.path.join(
                save_dir,
                save_name
            )

            cv2.imwrite(save_path, img_jpeg)

        print(f"Processed: {file}")

print("Done")