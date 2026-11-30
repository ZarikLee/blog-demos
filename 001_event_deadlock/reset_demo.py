"""恢复实验现场：scripts 下 .ok → .sql，但保留一个已完成的 .ok（模拟断点续跑）

事故现场定义：001_02 前置脚本在上一轮已执行成功（.ok 状态）。
本 demo 的 scripts 里它叫 001_02_客户代码分段脚本.ok。
"""
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent / "scripts"
KEEP_OK = "001_02_客户代码分段脚本.ok"   # 保留这一现场


def main():
    restored = 0
    for p in SCRIPT_DIR.rglob("*.ok"):
        if p.name == KEEP_OK:
            print(f"保留事故现场：{p.name}")
            continue
        target = p.with_suffix(".sql")
        p.rename(target)
        restored += 1
        print(f"复位：{p.name} -> {target.name}")
    print(f"完成，复位 {restored} 个文件。")


if __name__ == "__main__":
    main()
