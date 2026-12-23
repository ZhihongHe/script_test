# -*- coding: utf-8 -*-
"""
根据 CSV 文件中的 img_name 列，批量移动指定目录下的一级子文件夹。

功能说明：
1. 使用 pandas 读取 CSV，提取 img_name 列并自动去重；
2. 遍历 INPUT_FOLDER_PATH 下的一级子文件夹（不递归）；
3. 子文件夹名称与 img_name 完全一致时，移动到 OUTPUT_FOLDER_PATH；
4. 目标位置已存在同名文件夹时跳过，不覆盖任何已有数据；
5. 支持 DRY_RUN 预览模式，默认开启，防止误操作。
"""

import os
import shutil
from pathlib import Path

import pandas as pd

# ============================== 配置区 ==============================
# CSV 文件路径（需包含 img_name 列）
GALLERY_INDEX_CSV = (
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train\scripts_clean_datasets"
    r"\similarity_patch"
    r"\similarity_temp_data_TB15EwMhrYI8KJjy0FaXXbAiVXa_!!0-item_pic.jpg_qf78_36_41_cnn_relu3"
    r"\deblock\gallery_index.csv"
)

# 源文件夹路径（只处理其下的一级子文件夹）
INPUT_FOLDER_PATH = (
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train"
    r"\MNR_Label_GS8_20261119_1300\deblock"
)

# 目标文件夹路径（不存在时会自动创建）
OUTPUT_FOLDER_PATH = (
    r"C:\IPS\VPU\demosquito\AI_MNR\CNN_DM_large_data_train"
    r"\MNR_Label_GS8_20261119_1300\deblock1"
)

# CSV 中图片名称所在的列名
IMG_NAME_COLUMN = "img_name"

# 预览开关：
#   True  -> 只预览需要移动的文件夹，不执行实际移动（默认，防止误操作）
#   False -> 执行实际移动
DRY_RUN = False

# 读取 CSV 时依次尝试的编码
CSV_ENCODINGS = ("utf-8-sig", "utf-8", "gbk")
# ====================================================================


def load_img_names(csv_path: Path, column: str = "img_name"):
    """读取 CSV 的指定列，清洗并去重，返回 (唯一名称列表, 原始总行数)。"""
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV 文件不存在: {csv_path}")

    df = None
    last_error = None
    for encoding in CSV_ENCODINGS:
        try:
            df = pd.read_csv(
                csv_path,
                dtype=str,              # 全部按字符串读取，避免数字型文件名被转换
                keep_default_na=False,  # 空值保持为空字符串，便于统一处理
                encoding=encoding,
            )
            break
        except UnicodeDecodeError as exc:
            last_error = exc

    if df is None:
        raise RuntimeError(f"无法读取 CSV 文件（编码均失败）: {csv_path}，错误: {last_error}")

    if column not in df.columns:
        raise ValueError(
            f"CSV 中不存在列 '{column}'，现有列: {list(df.columns)}"
        )

    total_rows = len(df)

    # 去除首尾空白并过滤空字符串
    names = df[column].astype(str).str.strip()
    names = names[names != ""]

    # 保序去重
    unique_names = list(dict.fromkeys(names.tolist()))
    return unique_names, total_rows


def get_first_level_subfolders(folder_path: Path):
    """获取目录下的一级子文件夹（不递归），按名称排序。"""
    if not folder_path.is_dir():
        raise FileNotFoundError(f"输入文件夹不存在或不是目录: {folder_path}")

    subfolders = []
    with os.scandir(folder_path) as entries:
        for entry in entries:
            if entry.is_dir():
                subfolders.append(Path(entry.path))

    subfolders.sort(key=lambda p: p.name.lower())
    return subfolders


def move_folders_by_img_name(
    csv_path: Path,
    input_path: Path,
    output_path: Path,
    dry_run: bool = True,
    img_name_column: str = "img_name",
):
    """核心处理函数。返回统计信息字典。"""
    csv_path = Path(csv_path)
    input_path = Path(input_path)
    output_path = Path(output_path)

    # ---------- 1. 参数与路径校验 ----------
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV 文件不存在: {csv_path}")
    if not input_path.is_dir():
        raise FileNotFoundError(f"输入文件夹不存在: {input_path}")

    input_resolved = input_path.resolve()
    output_resolved = output_path.resolve()

    if input_resolved == output_resolved:
        raise ValueError("输入文件夹和输出文件夹不能相同，否则会移动到自己内部")
    if output_path.exists() and not output_path.is_dir():
        raise NotADirectoryError(f"输出路径已存在但不是文件夹: {output_path}")

    # ---------- 2. 读取 CSV 中的 img_name ----------
    unique_names, total_rows = load_img_names(csv_path, img_name_column)
    name_set = set(unique_names)

    print("=" * 70)
    print(f"CSV 文件        : {csv_path}")
    print(f"输入文件夹      : {input_path}")
    print(f"输出文件夹      : {output_path}")
    print(f"运行模式        : {'DRY_RUN（仅预览，不移动）' if dry_run else '实际执行移动'}")
    print("-" * 70)
    print(f"CSV 总行数                  : {total_rows}")
    print(f"CSV 中 img_name 去重数量    : {len(unique_names)}"
          f"（去除重复 {max(total_rows - len(unique_names), 0)} 个）")

    # ---------- 3. 准备输出目录 ----------
    if dry_run:
        if not output_path.exists():
            print(f"[DRY_RUN] 输出目录不存在，实际执行时会自动创建: {output_path}")
    else:
        if not output_path.exists():
            output_path.mkdir(parents=True, exist_ok=True)
            print(f"[创建] 已创建输出目录: {output_path}")

    # ---------- 4. 扫描一级子文件夹并筛选 ----------
    subfolders = get_first_level_subfolders(input_path)
    print(f"输入目录一级子文件夹数量    : {len(subfolders)}")

    matched = []  # [(folder_name, folder_path), ...]
    for folder in subfolders:
        if folder.name not in name_set:
            continue

        folder_resolved = folder.resolve()

        # 防护：输出目录本身不参与移动
        if folder_resolved == output_resolved:
            print(f"[跳过] 该文件夹是输出目录本身，忽略: {folder}")
            continue

        # 防护：若输出目录位于待移动文件夹内部，移动会破坏目标结构，直接跳过
        if folder_resolved in output_resolved.parents:
            print(f"[跳过] 输出目录位于该文件夹内部，忽略: {folder}")
            continue

        matched.append((folder.name, folder))

    matched_names = {name for name, _ in matched}
    not_found_names = [name for name in unique_names if name not in matched_names]

    # ---------- 5. 逐个处理匹配到的文件夹 ----------
    print("-" * 70)
    success_count = 0        # 实际移动成功数量
    preview_count = 0        # DRY_RUN 下预计可移动数量
    skipped_existing = 0     # 目标已存在而跳过数量
    failed_count = 0         # 移动失败数量
    failed_items = []        # [(name, error_message), ...]

    total_matched = len(matched)

    if total_matched == 0:
        print("没有需要处理的匹配文件夹。")
    else:
        for index, (name, source_path) in enumerate(matched, start=1):
            target_path = output_path / name
            prefix = f"[{index}/{total_matched}] {name}"

            # 目标已存在（文件或文件夹），一律跳过，绝不覆盖
            if target_path.exists():
                skipped_existing += 1
                print(f"{prefix} -> [跳过] 目标已存在，不覆盖: {target_path}")
                continue

            if dry_run:
                preview_count += 1
                print(f"{prefix} -> [预览] 将移动: {source_path}  ==>  {target_path}")
                continue

            # 实际移动
            try:
                shutil.move(str(source_path), str(target_path))
                success_count += 1
                print(f"{prefix} -> [成功] 已移动到: {target_path}")
            except Exception as exc:  # noqa: BLE001  记录所有失败原因，避免中断整体流程
                failed_count += 1
                failed_items.append((name, str(exc)))
                print(f"{prefix} -> [失败] 移动出错: {exc}")

    # ---------- 6. 输出未找到的 img_name 信息 ----------
    print("-" * 70)
    if not_found_names:
        print(f"在输入目录中未找到对应文件夹的 img_name（共 {len(not_found_names)} 个）:")
        for name in not_found_names:
            print(f"  [未找到] {name}")
    else:
        print("所有 img_name 在输入目录中都能找到对应的文件夹。")

    # ---------- 7. 统计信息 ----------
    print("=" * 70)
    print("处理结束统计")
    print(f"CSV 中 img_name 的去重数量                : {len(unique_names)}")
    if dry_run:
        print(f"预览可移动的文件夹数量                    : {preview_count}")
        print(f"成功移动的文件夹数量                      : 0（DRY_RUN 模式未执行移动）")
    else:
        print(f"成功移动的文件夹数量                      : {success_count}")
    print(f"未找到的文件夹数量                        : {len(not_found_names)}")
    print(f"因目标文件夹已存在而跳过的数量            : {skipped_existing}")
    print(f"移动失败的文件夹数量                      : {failed_count}")

    if failed_items:
        print("-" * 70)
        print("移动失败的文件夹明细:")
        for name, error in failed_items:
            print(f"  [失败] {name}: {error}")

    print("=" * 70)

    return {
        "unique_img_name_count": len(unique_names),
        "matched_count": total_matched,
        "preview_count": preview_count,
        "success_count": success_count,
        "not_found_count": len(not_found_names),
        "skipped_existing_count": skipped_existing,
        "failed_count": failed_count,
        "not_found_names": not_found_names,
        "failed_items": failed_items,
    }


def main():
    move_folders_by_img_name(
        csv_path=Path(GALLERY_INDEX_CSV),
        input_path=Path(INPUT_FOLDER_PATH),
        output_path=Path(OUTPUT_FOLDER_PATH),
        dry_run=DRY_RUN,
        img_name_column=IMG_NAME_COLUMN,
    )


if __name__ == "__main__":
    main()
