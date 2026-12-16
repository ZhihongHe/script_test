import cv2
from pathlib import Path


def downsample_8x8_topleft(img):
    """
    每个8x8块取左上角像素
    """
    return img[::8, ::8]


input_path = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\predictions_qat_gs8\temp_data\6abb474449dfbe06b126a6b45caf9835_pred8x8.png"
output_path = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\predictions_qat_gs8\temp_data\6abb474449dfbe06b126a6b45caf9835_pred1x1.bmp"

img = cv2.imread(input_path, cv2.IMREAD_UNCHANGED)

if img is None:
    raise FileNotFoundError(input_path)

out = downsample_8x8_topleft(img)

cv2.imwrite(output_path, out)

print(f"input : {img.shape}")
print(f"output: {out.shape}")