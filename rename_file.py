import re
from pathlib import Path

folder = Path(r"Z:\02_Decontour\PQ_review\LGE_result_20261208")


# pattern = re.compile(r"case_LGE_4K_(\d+)#out1#out0099.png")
pattern = re.compile(r"case_LGE_2K_(\d+)_out.mp4")
new_name_prefix = "2K_"
new_name_postfix = "_out.mp4"
for file in folder.iterdir():
    m = pattern.match(file.name)
    if not m:
        continue

    num = int(m.group(1))
    new_name = f"{new_name_prefix}{num:04d}{new_name_postfix}"

    file.rename(file.with_name(new_name))
    print(f"{file.name} -> {new_name}")