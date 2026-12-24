# -*- coding: utf-8 -*-
"""一条命令跑完：采集 -> 提炼 -> 渲染 -> 推送。

    python main.py            全流程
    python main.py --no-push  只生成，不推送
"""
import subprocess
import sys
import os

BASE = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    ("采集", ["collect.py"]),
    ("提炼", ["summarize.py"]),
    ("渲染", ["render.py"]),
]


def run(name, args):
    print(f"\n{'='*18} {name} {'='*18}", flush=True)
    r = subprocess.run([sys.executable] + args, cwd=BASE)
    if r.returncode != 0:
        print(f"[中断] {name} 失败", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    for name, args in STEPS:
        run(name, args)
    if "--no-push" not in sys.argv:
        run("推送", ["push.py"])
    print("\n完成。", flush=True)
