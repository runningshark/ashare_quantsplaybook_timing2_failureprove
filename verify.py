# -*- coding: utf-8 -*-
"""复现A股第十轮的失败条目（J01–J03、J05）：py verify.py
第一次会先下载约 570 MB 的固定版本数据（r10/dl10.py，核对 SHA-256），全部跑完约 1 分钟。数据版本固定，按 1e-6 的相对误差比。"""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); d = os.path.join(H, "r10")
e = json.load(open(os.path.join(H, "expected.json"), encoding="utf-8")); bad = 0
if not os.path.exists(os.path.join(d, "data", "qlib_bin", "calendars", "day.txt")):
    subprocess.run([sys.executable, "dl10.py"], cwd=d, check=True)
subprocess.run([sys.executable, "-W", "ignore", "r10.py"], cwd=d, check=True, stdout=subprocess.DEVNULL)
o = json.load(open(os.path.join(d, "results", "results10.json"), encoding="utf-8"))
for k, x in e.items():
    v = o[k]["mean"]; ok = abs(v - x["value"]) <= 1e-6 * abs(x["value"]) + 1e-9; bad += not ok
    print(("一致" if ok else "不一致") + " 第 %d 条 %s：%+.3f%%（t %.2f）%s" % (x["no"], k, 100 * v, o[k]["t"], o[k]["verdict"]))
print("全部一致" if not bad else "有不一致的")
