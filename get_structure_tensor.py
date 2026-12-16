import os
import cv2
import numpy as np

from skimage.feature import structure_tensor
from skimage.feature import structure_tensor_eigenvalues
from skimage.feature import local_binary_pattern
from skimage.filters.rank import entropy
from skimage.morphology import disk
from numpy.lib.stride_tricks import sliding_window_view

IMG_EXTS = {".bmp", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}


def process_image(gray, sigma=2):

    # Structure Tensor
    Axx, Axy, Ayy = structure_tensor(
        gray,
        sigma=sigma
    )

    # Eigenvalues
    lambda1, lambda2 = structure_tensor_eigenvalues(
        [Axx, Axy, Ayy]
    )

    # 边缘强度
    edge_strength = lambda1
    texture_strength = lambda2

    # coherence
    coherence = (
        lambda1 - lambda2
    ) / (
        lambda1 + lambda2 + 1e-8
    )

    # lbp = local_binary_pattern(
    #     gray,
    #     P=24,
    #     R=3
    # )
    # mean = cv2.blur(lbp, (3, 3))
    # mean2 = cv2.blur(lbp * lbp, (3, 3))
    # texture = np.sqrt(mean2 - mean * mean)

    # 方法2： 熵计算texture
    texture = entropy(
        gray,
        disk(5)
    )

    # 方法3：Gabor Texture
    texture = np.zeros_like(gray, dtype=np.float32)
    for theta in [0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]:
        kernel = cv2.getGaborKernel(
            (7, 7),
            sigma=4,
            theta=theta,
            lambd=8,
            gamma=0.5
        )
        resp = cv2.filter2D(
            gray.astype(np.float32),
            cv2.CV_32F,
            kernel
        )
        texture += np.abs(resp)

    # 方法4 fft
    texture = block_fft_entropy(
        gray)

    return edge_strength, coherence, texture

def dct_band_energy(block):

    dct = cv2.dct(block.astype(np.float32))

    power = dct ** 2

    lf = 0
    mf = 0
    hf = 0

    for y in range(8):
        for x in range(8):

            band = x + y

            if band < 4:
                lf += power[y, x]

            elif band < 8:
                mf += power[y, x]

            else:
                hf += power[y, x]

    return lf, mf, hf


def dct_flatness_map(img, block_size=8):
    """
    返回:
        flatness_map : [0,1]
    """

    h, w = img.shape
    pad = block_size // 2

    img_pad = cv2.copyMakeBorder(
        img,
        pad,
        pad,
        pad,
        pad,
        cv2.BORDER_REFLECT
    )

    flatness_map = np.zeros((h, w), np.float32)

    for y in range(h):
        for x in range(w):

            block = img_pad[
                y:y+block_size,
                x:x+block_size
            ]

            block = block.astype(np.float32)

            if Ture:
                dct = cv2.dct(block)
                power = dct * dct
                total_energy = power.sum()
                # 高频区域
                hf_energy = power[4:, 4:].sum()
                hf_ratio = hf_energy / (total_energy + 1e-8)
                flatness_map[y, x] = 1.0 - hf_ratio
            else:
                lf, mf, hf = dct_band_energy(block)
                flatness_map[y, x] = lf / (lf + mf + hf + 1e-8)

    return np.clip(flatness_map, 0, 1)


def local_fft_entropy(
    gray,
    win_size=31
):

    h, w = gray.shape

    pad = win_size // 2

    gray = gray.astype(np.float32)

    padded = cv2.copyMakeBorder(
        gray,
        pad,
        pad,
        pad,
        pad,
        cv2.BORDER_REFLECT
    )

    texture_map = np.zeros(
        (h, w),
        np.float32
    )

    for y in range(0, h, 8):

        for x in range(0, w, 8):

            patch = padded[
                y:y+win_size,
                x:x+win_size
            ]

            F = np.fft.fft2(patch)

            F = np.fft.fftshift(F)

            power = np.abs(F) ** 2

            p = power.ravel()

            p /= (p.sum() + 1e-8)

            entropy = -np.sum(
                p * np.log(p + 1e-8)
            )

            texture_map[y, x] = entropy

    return texture_map
import cv2
import numpy as np


def block_fft_entropy(
    gray,
    block_size=8,
    window_size=31,
    remove_dc_radius=2
):
    """
    Block FFT Entropy Texture Map

    Parameters
    ----------
    gray : uint8

    block_size :
        输出纹理图分辨率

    window_size :
        FFT实际分析窗口

    remove_dc_radius :
        去掉中心低频区域半径

    Returns
    -------
    texture_map
    """

    gray = gray.astype(np.float32)

    h, w = gray.shape

    pad = window_size // 2

    padded = cv2.copyMakeBorder(
        gray,
        pad,
        pad,
        pad,
        pad,
        cv2.BORDER_REFLECT
    )

    h_block = (h + block_size - 1) // block_size
    w_block = (w + block_size - 1) // block_size

    texture_small = np.zeros(
        (h_block, w_block),
        np.float32
    )

    for by in range(h_block):

        cy = min(
            by * block_size + block_size // 2,
            h - 1
        )

        for bx in range(w_block):

            cx = min(
                bx * block_size + block_size // 2,
                w - 1
            )

            patch = padded[
                cy:cy + window_size,
                cx:cx + window_size
            ]

            F = np.fft.fft2(patch)
            F = np.fft.fftshift(F)

            power = np.abs(F) ** 2

            # 去掉DC附近低频
            center = window_size // 2

            power[
                center-remove_dc_radius:center+remove_dc_radius+1,
                center-remove_dc_radius:center+remove_dc_radius+1
            ] = 0

            p = power.ravel()

            p /= (
                np.sum(p)
                + 1e-8
            )

            entropy = -np.sum(
                p * np.log(
                    p + 1e-8
                )
            )

            texture_small[by, bx] = entropy

    texture_small -= texture_small.min()

    texture_small /= (
        texture_small.max()
        + 1e-8
    )

    texture_map = cv2.resize(
        texture_small,
        (w, h),
        interpolation=cv2.INTER_CUBIC
    )

    return texture_map.astype(
        np.float32
    )

    return texture_map

def save_result(
        image,
        multi_factor,
        save_dir,
        image_name,
        image_postfix):

    image = np.clip(image * multi_factor, 0, 255).astype(np.uint8)
    os.makedirs(save_dir, exist_ok=True)
    name, _ = os.path.splitext(image_name)
    image_path = os.path.join(
        save_dir,
        f"{name}_{image_postfix}.png"
    )

    cv2.imwrite(image_path, image)


def main(
        input_dir,
        output_dir,
        sigma=2):

    img_list = []

    for root, _, files in os.walk(input_dir):
        for file in files:

            ext = os.path.splitext(file)[1].lower()

            if ext in IMG_EXTS:
                img_list.append(
                    os.path.join(root, file)
                )

    print(f"Find {len(img_list)} images")

    for idx, img_path in enumerate(img_list):

        print(
            f"[{idx+1}/{len(img_list)}] "
            f"{img_path}"
        )

        gray = cv2.imread(
            img_path,
            cv2.IMREAD_GRAYSCALE
        )

        if gray is None:
            print(f"Read failed: {img_path}")
            continue

        edge_strength, coherence, texture_strength = process_image(
            gray,
            sigma
        )

        rel_dir = os.path.relpath(
            os.path.dirname(img_path),
            input_dir
        )

        save_dir = os.path.join(
            output_dir,
            rel_dir
        )

        print(f"edge_strength, max:{edge_strength.max()}, min:{edge_strength.min()}")
        save_result(edge_strength, 32, save_dir, os.path.basename(img_path), "edge")
        print(f"texture_strength, max:{texture_strength.max()}, min:{texture_strength.min()}")
        save_result(texture_strength, 255, save_dir, os.path.basename(img_path), "texture")


if __name__ == "__main__":

    input_dir = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\test_file\images"

    output_dir = r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\test_file\structure_tensor"

    main(
        input_dir=input_dir,
        output_dir=output_dir,
        sigma=0
    )