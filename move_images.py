import os
import shutil

src_root = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\MNR_Label_GS16_20261119_1300\deblock_data"   # A文件夹
dst_dir  = r"C:\Users\zhihong.he\Desktop\OnlineNews_potplayer"    # 目标文件夹
target_suffix = "grid_16_"  # None # "_gs_8"

os.makedirs(dst_dir, exist_ok=True)

for root, dirs, files in os.walk(src_root):
    for file in files:
        if target_suffix in file:
            src_path = os.path.join(root, file)
            dst_path = os.path.join(dst_dir, file)

            # 重名处理
            if os.path.exists(dst_path):
                name, ext = os.path.splitext(file)
                idx = 1
                while os.path.exists(
                    os.path.join(dst_dir, f"{name}_{idx}{ext}")
                ):
                    idx += 1

                dst_path = os.path.join(
                    dst_dir, f"{name}_{idx}{ext}"
                )

            shutil.move(src_path, dst_path)
            print(f"Moved: {src_path}")

print("完成！")