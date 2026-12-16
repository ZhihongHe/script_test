import os
import shutil

import cv2
import numpy as np
from skimage.feature import local_binary_pattern


def local_variance(img, kernel_size, sad_gain):
    mean = cv2.blur(img, (kernel_size, kernel_size))
    # mean_sq = cv2.blur(img * img, (kernel_size, kernel_size))
    #
    # var = mean_sq - mean * mean
    # var = np.clip(var/10, 0, 255).astype(np.uint8)

    # |pixel - local_mean|
    abs_diff = np.abs(img - mean)

    # 对abs_diff再次窗口求和
    sad = cv2.boxFilter(
        abs_diff,
        ddepth=-1,
        ksize=(kernel_size, kernel_size),
        normalize=False
    )

    # 保存查看
    var = np.clip(sad * sad_gain / (kernel_size * kernel_size), 0, 255).astype(np.uint8)
    return np.maximum(var, 0)

def get_region_classify(img_path, dst_dir, name):
    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE).astype(np.float32)

    # 5x5结构元素
    kernel = np.ones((7, 7), np.uint8)
    # 5x5局部最大值
    local_max = cv2.dilate(img, kernel)
    # 5x5局部最小值
    local_min = cv2.erode(img, kernel)
    # max-min
    diff = local_max.astype(np.int16) - local_min.astype(np.int16)
    # 平坦区域
    flat_mask = np.where(diff < 6, 255, 0).astype(np.uint8)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_flat.bmp"), flat_mask)

    var0 = local_variance(img, 3, 3)
    var1 = local_variance(img, 5, 3)
    var2 = local_variance(img, 7, 3)

    cv2.imwrite(os.path.join(dst_dir, f"{name}_var0.bmp"), var0)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var1.bmp"), var1)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var2.bmp"), var2)

    # 细节区域
    detail_mask = np.where((var2 > 10) & (var2 < 50), 255, 0).astype(np.uint8)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_detail.bmp"), detail_mask)




# src_root = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_large_data_train\MNR_Label_GS8_20260929_1110\DIV2K"   # A文件夹
# dst_dir = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_large_data_train\MNR_org_images"    # 目标文件夹

src_root = r"C:\IPS\VPU\demosquito\mnr0518_2"   # A文件夹
dst_dir = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_large_data_train\MNR_org_images"    # 目标文件夹

os.makedirs(dst_dir, exist_ok=True)
IMAGE_EXTS = {".bmp", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
for root, dirs, files in os.walk(src_root):
    for file in files:
        # if file.endswith(".bmp"):
        if os.path.splitext(file)[1].lower() in IMAGE_EXTS:
            src_path = os.path.join(root, file)
            dst_path = os.path.join(dst_dir, file)
            name, ext = os.path.splitext(file)

            # # 重名处理
            # if os.path.exists(dst_path):
            #     idx = 1
            #     while os.path.exists(
            #         os.path.join(dst_dir, f"{name}_{idx}{ext}")
            #     ):
            #         idx += 1
            #
            #     dst_path = os.path.join(
            #         dst_dir, f"{name}_{idx}{ext}"
            #     )

            shutil.copy(src_path, dst_path)
            print(f"start {src_path}")
            get_region_classify(src_path, dst_dir, name)



print("完成！")