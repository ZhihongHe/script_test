import cv2
import numpy as np
from pathlib import Path


def calc_maxdiff_map(img_bgr, block_size=8):
    """
    img_bgr : BGR图片
    返回:
        maxdiff_map(H,W)
    """

    # 转Y通道
    y = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2YCrCb)[:, :, 0]

    h, w = y.shape

    # padding到block_size整数倍
    pad_h = (block_size - h % block_size) % block_size
    pad_w = (block_size - w % block_size) % block_size

    y_pad = np.pad(
        y,
        ((0, pad_h), (0, pad_w)),
        mode="edge"
    )

    hp, wp = y_pad.shape

    out = np.zeros_like(y_pad, dtype=np.uint8)

    for y0 in range(0, hp, block_size):
        for x0 in range(0, wp, block_size):

            block = y_pad[
                y0:y0 + block_size,
                x0:x0 + block_size
            ]

            diff = int(block.max()) - int(block.min())

            out[
                y0:y0 + block_size,
                x0:x0 + block_size
            ] = diff

    return out[:h, :w]


def process_folder(folder, block_size=8):
    folder = Path(folder)

    for img_path in folder.rglob("*_in.png"):

        print("processing:", img_path)

        img = cv2.imread(str(img_path))
        if img is None:
            continue

        maxdiff_map = calc_maxdiff_map(
            img,
            block_size=block_size
        )

        out_path = img_path.with_name(
            img_path.name.replace("_in.png", "_maxdiff.png")
        )

        cv2.imwrite(str(out_path), maxdiff_map)

        print("saved:", out_path)


if __name__ == "__main__":
    process_folder(
        r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\predictions_fp32_gs8\temp_data",
        block_size=8
    )