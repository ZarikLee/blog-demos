"""死锁复现 demo（文章《一次 Python 生产死锁排查实录》配套实验）—— 有缺陷版

复现三个要素：
1. 信号只挂在"本次执行该文件"的副作用上（文件名严格相等匹配）
2. 遍历器只产出 .sql，成功后改名 .ok 退出遍历范围
3. wait() 无超时

运行：python3 deadlock_demo.py
预期：迁移"全部完成"后永久卡死，Ctrl+C 的 traceback 指向 join() 那一行
"""
import threading
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent / "scripts"

# 代码常量：注意！实际文件叫 001_02_客户代码分段脚本.sql（多"代码"两字）
PREREQUISITE = "001_02_客户分段脚本.sql"

EARLY_EVENT = threading.Event()


def iter_sql_files(root):
    """门②：只遍历 .sql —— 已改名 .ok 的文件永远不会出现在这里"""
    for p in sorted(root.rglob("*.sql")):
        yield p


def process_sql_file(path: Path):
    print(f"[executor ] 执行 {path.name} ... 成功")
    # 成功标记：改名 .ok（现实中即"做完的菜从待办清单划掉"）
    path.rename(path.with_suffix(".ok"))
    # 门①：信号寄生在执行动作的副作用上，且文件名严格相等
    if path.name == PREREQUISITE:
        print("[executor ] 是前置脚本，敲铃（set）")
        EARLY_EVENT.set()


def early_task():
    """消费者：提前任务，等前置脚本成功的信号"""
    print("[early    ] 等待前置脚本完成信号 ...")
    ok = EARLY_EVENT.wait()          # 无超时！
    if ok:
        print("[early    ] 收到信号，提前处理大表 ... 完成")


def main():
    t = threading.Thread(target=early_task, daemon=True)
    t.start()

    for f in iter_sql_files(SCRIPT_DIR):
        process_sql_file(f)

    print("[executor ] 迁移全部完成，主线程开始收尾 ...")
    t.join()                          # ★ 永久阻塞：t 还在 wait 一个没人发的信号
    print("[executor ] 收尾完成（这行你永远看不到）")


if __name__ == "__main__":
    main()
