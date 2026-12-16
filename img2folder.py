from pathlib import Path
import shutil

root_dir = Path(r"C:\Users\zhihong.he\Desktop\OnlineNews_potplayer")

img_exts = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

for img_path in root_dir.iterdir():  # 注意：iterdir，不是rglob
    if not img_path.is_file():
        continue

    if img_path.suffix.lower() not in img_exts:
        continue

    dst_dir = root_dir / img_path.stem
    dst_dir.mkdir(exist_ok=True)

    dst_path = dst_dir / img_path.name

    shutil.move(str(img_path), str(dst_path))

    print(f"Move: {img_path.name}")