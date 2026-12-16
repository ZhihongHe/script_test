import os
import shutil
from pathlib import Path

# =====================
# 配置
# =====================

src_dir = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\MNR_Label_GS16_20261119_1300\deblock_data"
dst_dir = r"C:\Users\zhihong.he\Desktop\OnlineNews_potplayer"

# None 表示移动所有图片
# 例如 "_gs_8.bmp" 表示只移动以 _gs_8.bmp 结尾的图片
target_suffix = None    # "_gs_8.*"

# 支持的图片格式
img_exts = {".bmp", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}

# =====================
# 处理
# =====================

os.makedirs(dst_dir, exist_ok=True)

for file_path in Path(src_dir).rglob("*"):

    if not file_path.is_file():
        continue

    # 只处理图片
    if file_path.suffix.lower() not in img_exts:
        continue

    # 如果指定了后缀，则进行过滤
    if target_suffix is not None:
        if not file_path.name.endswith(target_suffix):
            continue

    dst_path = Path(dst_dir) / file_path.name

    # 防止重名
    if dst_path.exists():
        stem = file_path.stem
        suffix = file_path.suffix

        idx = 1
        while True:
            new_dst = Path(dst_dir) / f"{stem}_{idx}{suffix}"
            if not new_dst.exists():
                dst_path = new_dst
                break
            idx += 1

    # 复制文件（保留时间等信息）
    shutil.copy2(str(file_path), str(dst_path))

    print(f"Copy: {file_path}")

print("Done.")