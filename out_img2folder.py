from pathlib import Path
import shutil

root_dir = Path(r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\predictions_qat_gs8_1\xiaomi")

exts = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

for img_path in root_dir.iterdir():

    if not img_path.is_file():
        continue

    if img_path.suffix.lower() not in exts:
        continue

    # 取第一个 "_" 前面的部分作为文件夹名
    folder_name = img_path.stem.split("_")[0]

    dst_dir = root_dir / folder_name
    dst_dir.mkdir(exist_ok=True)

    dst_file = dst_dir / img_path.name

    print(f"{img_path.name} -> {folder_name}")
    shutil.move(str(img_path), str(dst_file))

print("Done.")