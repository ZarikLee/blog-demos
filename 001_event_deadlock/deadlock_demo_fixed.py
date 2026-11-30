"""修复版（文章第五节"修复三件套"的可运行对照）—— deadlock_demo_fixed.py

三处修复：
① 前缀匹配，容忍版本间改名
② 提交任务前独立检查前置状态（.ok 也算完成），信号由状态驱动而非动作驱动
③ wait() 带超时 + 超时降级

运行：python3 deadlock_demo_fixed.py
预期：同样的 scripts/ 数据（前置脚本已是 .ok），正常走完全流程
"""
import threading
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent / "scripts"
PREREQ_PREFIX = "001_02_客户"            # ① 前缀匹配
EARLY_EVENT = threading.Event()
WAIT_TIMEOUT = 3                         # ③ 有超时（demo 里 3 秒足够演示）


def iter_sql_files(root):
    for p in sorted(root.rglob("*.sql")):
        yield p


def process_sql_file(path: Path):
    print(f"[executor ] 执行 {path.name} ... 成功")
    path.rename(path.with_suffix(".ok"))
    if path.name.startswith(PREREQ_PREFIX):
        print("[executor ] 是前置脚本，敲铃（set）")
        EARLY_EVENT.set()


def early_task():
    print("[early    ] 等待前置脚本完成信号 ...")
    ok = EARLY_EVENT.wait(timeout=WAIT_TIMEOUT)      # ③ 超时兜底
    if ok:
        print("[early    ] 收到信号，提前处理大表 ... 完成")
    else:
        print("[early    ] 等待超时，降级：交给普通流程处理（不阻塞主流程）")


def main():
    # ② 状态驱动：提交任务前先独立检查，前置脚本已是 .ok 也算完成
    done_before = any(p.name.startswith(PREREQ_PREFIX)
                      for p in SCRIPT_DIR.rglob("*.ok"))
    if done_before:
        print("[executor ] 前置脚本已在上轮完成（.ok），直接放行信号")
        EARLY_EVENT.set()

    t = threading.Thread(target=early_task, daemon=True)
    t.start()

    for f in iter_sql_files(SCRIPT_DIR):
        process_sql_file(f)

    print("[executor ] 迁移全部完成，主线程开始收尾 ...")
    t.join(timeout=WAIT_TIMEOUT * 2)     # join 同样带超时
    print("[executor ] 收尾完成 ✓")


if __name__ == "__main__":
    main()
