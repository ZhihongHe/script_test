from pathlib import Path
import cv2

src_dir = Path(r"C:\Users\zhihong.he\Downloads")
dst_dir = Path(r"C:\Users\zhihong.he\Downloads\output4K")
img_size = (1920, 1080)
dst_dir.mkdir(exist_ok=True)

for img_path in src_dir.glob("*"):
    if img_path.suffix.lower() not in [".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"]:
        continue

    img = cv2.imread(str(img_path))
    if img is None:
        continue

    # 直接拉伸到img_size
    resized = cv2.resize(
        img,
        img_size,
        interpolation=cv2.INTER_LANCZOS4    # interpolation=cv2.INTER_CUBIC
    )

    # Unsharp Mask
    blur = cv2.GaussianBlur(
        resized,
        (0, 0),
        sigmaX=1.2
    )

    img = cv2.addWeighted(
        resized,
        1.5,
        blur,
        -0.5,
        0
    )

    cv2.imwrite(str(dst_dir / img_path.name), resized)

print("Done")