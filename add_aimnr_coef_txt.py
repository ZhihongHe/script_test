#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 cfg.txt 末尾追加 AIMNR_COEF_TXT 行（按分辨率自动选择系数文件）。

规则:
    宽 <= 1920 且 高 <= 1080  -> cnn_coef_GS8_Feature12_32_16_16_1_20261120_1800.txt
    否则                      -> cnn_coef_GS16_Feature12_32_16_16_1_20261120_1800.txt

    cfg.txt 里 "#" 后面的内容全部忽略（注释、以及值后面的说明都不参与解析）。

直接改下面【配置区】然后运行本脚本即可，不需要命令行参数。
"""

import re
import sys
from pathlib import Path

# ==================== 配置区（只改这里）====================
# 要扫描的目录；留空 "" 表示脚本所在目录
ROOT_DIR = r"C:\Tools\test"

# 是否递归处理子目录
RECURSIVE = True

# True = 只打印结果，不真正修改文件（先看一遍再改，比较稳妥）
DRY_RUN = False
# ===========================================================


SMALL_COEF = "../../../test/test_function/cnn_coef_GS8_Feature12_32_16_16_1_20261120_1900.txt"
LARGE_COEF = "../../../test/test_function/cnn_coef_GS16_Feature12_32_16_16_1_20261120_1900.txt"
SMALL_MAX_W = 1920
SMALL_MAX_H = 1080

FILE_NAME = "cfg.txt"
LINE_KEY = "AIMNR_COEF_TXT"

# INPUT_WIDTH = 1920 / INPUT_WIDTH: 1920 / INPUT_WIDTH 1920
_ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?:[:=]\s*|\s+)(.+)$")
_NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")
_COEF_LINE_RE = re.compile(r"^\s*" + LINE_KEY + r"\s*[:=]", re.IGNORECASE)


def decode_bytes(data: bytes):
    """返回 (文本, 编码名, 是否有 UTF-8 BOM)。"""
    bom = data.startswith(b"\xef\xbb\xbf")
    body = data[3:] if bom else data
    for enc in ("utf-8", "gbk", "cp1252"):
        try:
            return body.decode(enc), enc, bom
        except UnicodeDecodeError:
            continue
    return body.decode("latin-1"), "latin-1", bom


def detect_newline(text: str) -> str:
    if "\r\n" in text:
        return "\r\n"
    if "\n" in text:
        return "\n"
    if "\r" in text:
        return "\r"
    return "\n"


def strip_comment(line: str) -> str:
    """去掉 "#" 及其后面的内容。"""
    return line.split("#", 1)[0]


def parse_size(lines):
    """取 INPUT_WIDTH / INPUT_HEIGHT 的数值（出现多次时以最后一次为准）。"""
    values = {}
    for raw in lines:
        line = strip_comment(raw).strip()
        if not line or line.startswith(("//", ";")):
            continue
        m = _ASSIGN_RE.match(line)
        if not m:
            continue
        key = m.group(1).upper()
        if key not in ("INPUT_WIDTH", "INPUT_HEIGHT"):
            continue
        num = _NUMBER_RE.search(m.group(2))
        if num:
            values[key] = float(num.group())
    return values.get("INPUT_WIDTH"), values.get("INPUT_HEIGHT")


def process_file(path: Path):
    """返回 (状态, 说明)。状态: changed / unchanged / skipped / error。"""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return "error", f"读取失败: {exc}"

    text, encoding, bom = decode_bytes(raw)
    newline = detect_newline(text)
    lines = text.splitlines()

    width, height = parse_size(lines)
    if width is None or height is None:
        missing = "、".join(
            k for k, v in (("INPUT_WIDTH", width), ("INPUT_HEIGHT", height)) if v is None
        )
        return "skipped", f"缺少 {missing}"

    if width <= SMALL_MAX_W and height <= SMALL_MAX_H:
        coef = SMALL_COEF
    else:
        coef = LARGE_COEF

    target_line = f"{LINE_KEY} = {coef}"

    # 去掉已有的 AIMNR_COEF_TXT 行，再统一追加到末尾（不重复、始终在最后）
    kept = [ln for ln in lines if not _COEF_LINE_RE.match(ln)]
    kept.append(target_line)

    ends_with_newline = text.endswith(("\n", "\r"))
    new_text = newline.join(kept) + (newline if ends_with_newline or not text else "")

    size_desc = f"{width:g}x{height:g} -> {'GS8' if coef is SMALL_COEF else 'GS16'}"
    if new_text == text:
        return "unchanged", size_desc

    if not DRY_RUN:
        data = (
            b"\xef\xbb\xbf" + new_text.encode("utf-8")
            if bom
            else new_text.encode(encoding)
        )
        try:
            path.write_bytes(data)
        except OSError as exc:
            return "error", f"写入失败: {exc}"

    return "changed", size_desc


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            if not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    root = Path(ROOT_DIR).expanduser().resolve() if ROOT_DIR else Path(__file__).resolve().parent
    if not root.is_dir():
        print(f"[错误] 目录不存在: {root}")
        return 2

    files = sorted(p for p in (root.rglob(FILE_NAME) if RECURSIVE else root.glob(FILE_NAME)) if p.is_file())
    if not files:
        print(f"在 {root} 下没有找到 {FILE_NAME}")
        return 0

    print(f"扫描目录: {root}")
    print(f"共找到 {len(files)} 个 {FILE_NAME}" + ("（预览模式，不写入）" if DRY_RUN else ""))
    print("-" * 78)

    counts = {"changed": 0, "unchanged": 0, "skipped": 0, "error": 0}
    for path in files:
        status, detail = process_file(path)
        counts[status] += 1
        tag = {
            "changed": "已修改" if not DRY_RUN else "待修改",
            "unchanged": "已是最新",
            "skipped": "跳过",
            "error": "出错",
        }[status]
        print(f"[{tag}] {path.relative_to(root)}")
        print(f"        {detail}")

    print("-" * 78)
    print("统计: 修改 {changed}，已最新 {unchanged}，跳过 {skipped}，出错 {error}".format(**counts))
    return 1 if counts["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
