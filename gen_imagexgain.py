import os
import shutil
import cv2
import numpy as np

src_root = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_large_data_train\MNR_Label_GS8_20260929_1110\DIV2K"   # A文件夹
dst_dir = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_large_data_train\MNR_images_gain"    # 目标文件夹

os.makedirs(dst_dir, exist_ok=True)
images_gain = 1.05
for root, dirs, files in os.walk(src_root):
    for file in files:
        if file.endswith(".bmp"):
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

            # shutil.copy(src_path, dst_path)
            # 读取图像(BGR)
            img = cv2.imread(src_path)

            # 转YUV
            yuv = cv2.cvtColor(img, cv2.COLOR_BGR2YUV)

            # 提取Y通道
            Y = yuv[:, :, 0].astype(np.float32)

            # Y * 1.2
            Y = np.clip(Y * images_gain, 0, 255)

            # 写回Y通道
            yuv[:, :, 0] = Y.astype(np.uint8)

            # 转回BGR
            result = cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)

            # 保存
            cv2.imwrite(dst_path, result)

            print(f"images : {src_path} * {images_gain}")

print("完成！")