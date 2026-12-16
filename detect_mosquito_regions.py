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

def get_blocks_maxdiff(gray, block_size):
    max_diff = np.zeros_like(gray)
    h, w = gray.shape
    # print(gray.shape)

    for y in range(0, h, block_size):
        for x in range(0, w, block_size):
            block = gray[y:min(y + block_size, h), x:min(x + block_size, w)]

            block_max = np.max(block)
            block_min = np.min(block)
            # if (y == 544) and (x == 208):
            #     print(f"block_max = {block}")
            #     print(f"block_max = {block_max}")
            #     print(f"block_min = {block_min}")
            max_diff[y:min(y + block_size, h), x:min(x + block_size, w)] = block_max - block_min

    return max_diff.astype(np.uint8)
def get_region_classify(gray, dst_dir, name):
    # 5x5结构元素
    kernel = np.ones((7, 7), np.uint8)
    # 5x5局部最大值
    local_max = cv2.dilate(gray, kernel)
    # 5x5局部最小值
    local_min = cv2.erode(gray, kernel)
    # max-min
    diff = local_max.astype(np.int16) - local_min.astype(np.int16)

    # 平坦区域
    flat_mask = np.where(diff < 6, 255, 0).astype(np.uint8)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_flat.bmp"), flat_mask)

    var0 = local_variance(gray, 3, 3)
    var1 = local_variance(gray, 5, 3)
    var2 = local_variance(gray, 7, 3)

    cv2.imwrite(os.path.join(dst_dir, f"{name}_var0.bmp"), var0)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var1.bmp"), var1)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var2.bmp"), var2)

    # 细节区域
    detail_mask = np.where((var2 > 10) & (var2 < 50), 255, 0).astype(np.uint8)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_detail.bmp"), detail_mask)


def img_encode_bgr(img, quality_factor):
    retval, img_ed = cv2.imencode(
        '.jpg',
        img,
        [int(cv2.IMWRITE_JPEG_QUALITY), quality_factor]
    )  # 70

    img_bgr = cv2.imdecode(img_ed, cv2.IMREAD_COLOR)

    return img_bgr

def get_curve_val(demos_level, reg_dms_alpha_lut, sft_bw=4, curve_len=16):
    reg_dms_alpha_lut = np.asarray(reg_dms_alpha_lut)
    lft_bw = float(2 ** sft_bw)
    demos_alpha = demos_level / lft_bw
    lft = np.floor(demos_alpha)
    rgt = lft + 1
    lft = np.clip(lft, 0, curve_len-1).astype(np.uint8)
    rgt = np.clip(rgt, 0, curve_len-1).astype(np.uint8)
    frac = demos_level - (lft * lft_bw)

    alpha_lft = reg_dms_alpha_lut[lft].astype(np.float64)
    alpha_rgt = reg_dms_alpha_lut[rgt].astype(np.float64)
    alpha = alpha_lft + ((frac * (alpha_rgt - alpha_lft)) / lft_bw)
    # to float32, 否则 forward 中与 float32 张量混合会提升为 double, backward 报错
    # mnr_alpha = np.clip(alpha, 0, 1).float()

    return alpha
def get_mosquito_region(img, img_encode, dst_dir, name):
    gray_org = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    # cv2.imwrite(os.path.join(dst_dir, f"{name}_gray_org.bmp"), gray_org.astype(np.uint8))
    gray_enc = cv2.cvtColor(img_encode, cv2.COLOR_BGR2GRAY).astype(np.float32)
    var_org = local_variance(gray_org, 3, 9)
    var_enc = local_variance(gray_enc, 3, 9)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var_org.bmp"), var_org)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var_enc.bmp"), var_enc)

    max_diff8x8 = get_blocks_maxdiff(gray_org, 8)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_maxdiff.bmp"), max_diff8x8)
    # base_mos_level =

    # mos_level = np.zeros_like(gray_org)
    #               0, 4,   8,  12,  16, 20
    var_org_gain_lut = [1, 1, 0.8, 0.6, 0.4, 0.2]
    var_org_gain = get_curve_val(var_org, var_org_gain_lut, sft_bw=2, curve_len=6)
    #                   0, 4, 8,   12,  16,  20   24   28
    var_diff_gain_lut =[1, 1, 1,  0.9, 0.8, 0.6, 0.4, 0.1]
    var_diff = np.clip(var_enc - var_org, 0, 255)
    var_diff_gain = get_curve_val(var_diff, var_diff_gain_lut, sft_bw=2, curve_len=8)
    #                   0, 16, 32,  48,  64,  80, 96
    max_diff_gain_lut = [0, 0,  0, 0.2, 0.5, 0.9, 1]
    max_diff_gain = get_curve_val(max_diff8x8, max_diff_gain_lut, sft_bw=4, curve_len=7)

    mos_level = var_org_gain * var_diff_gain * max_diff_gain
    mos_level = np.clip(mos_level * 255, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var_org_gain.bmp"), np.clip(var_org_gain * 255, 0, 255).astype(np.uint8))
    cv2.imwrite(os.path.join(dst_dir, f"{name}_var_diff_gain.bmp"), np.clip(var_diff_gain * 255, 0, 255).astype(np.uint8))
    cv2.imwrite(os.path.join(dst_dir, f"{name}_max_diff_gain.bmp"), np.clip(max_diff_gain * 255, 0, 255).astype(np.uint8))
    cv2.imwrite(os.path.join(dst_dir, f"{name}_mos_level.bmp"), mos_level)

    # 阈值可自行调整
    th_var_org = 10  # 原图方差小
    th_var_diff = 5  # 编码后方差大
    mask = (var_org < th_var_org) & (var_enc > var_org + th_var_diff) & (max_diff8x8 > 50)
    overlay = img
    overlay[mask] = (0, 0, 255)
    # cv2.imwrite(os.path.join(dst_dir, f"{name}_mos_pix.bmp"), overlay)

    h, w = mask.shape
    pad_h = (-h) % 8
    pad_w = (-w) % 8
    m = np.pad(mask, ((0, pad_h), (0, pad_w)))
    mask = np.repeat(
        np.repeat(
            m.reshape(m.shape[0] // 8, 8, m.shape[1] // 8, 8)
            .any((1, 3)),
            8, axis=0
        ),
        8, axis=1
    )[:h, :w]
    overlay = img
    overlay[mask] = (0, 0, 255)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_org.bmp"), img_encode)
    cv2.imwrite(os.path.join(dst_dir, f"{name}_enc.bmp"), img_encode)
    # cv2.imwrite(os.path.join(dst_dir, f"{name}_mos_blk.bmp"), overlay)

# src_root = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_large_data_train\MNR_Label_GS8_20260929_1110\DIV2K"   # A文件夹
# dst_dir = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_large_data_train\MNR_org_images"    # 目标文件夹

# src_root = r"C:\IPS\VPU\demosquito\mnr0518_2"   # A文件夹
src_root = r"C:\IPS\VPU\demosquito\AI_MNR\FBCNN_Test_data"
enc_root = r"C:\IPS\VPU\demosquito\AI_MNR\test_data"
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

            # shutil.copy(src_path, dst_path)
            print(f"start {src_path}")
            img = cv2.imread(src_path)
            # get encoder image
            # img_encode = img_encode_bgr(img, 80)
            img_encode = cv2.imread(os.path.join(enc_root, name+".bmp"))

            get_mosquito_region(img, img_encode, dst_dir, name)



print("完成！")