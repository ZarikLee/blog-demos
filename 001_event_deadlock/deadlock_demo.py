"""死锁复现实验（有缺陷版）—— 《一次 Python 生产死锁排查实录》配套实验

模拟一次"断点续跑"场景的数据迁移：
上一轮执行时，前置脚本 001_02 已经执行成功并被标记为 .ok；
本轮从断点续跑，看看会发生什么。

复现三要素：
1. 信号只挂在"本次执行该文件"的副作用上（文件名严格相等匹配）
2. 遍历器只产出 .sql —— 已改名 .ok 的文件永远不会出现在遍历结果里
3. wait() 无超时

运行：python3 deadlock_demo.py
预期：迁移"全部成功"后永久卡死，Ctrl+C 的 traceback 指向 join() 那一行
"""
import threading
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
SCRIPT_DIR = BASE / "scripts"
REPORT_DIR = BASE / "summary_report"

# 代码常量：注意！实际文件叫 001_02_客户代码分段.sql（多了"代码"两个字）
PREREQUISITE = "001_02_客户分段脚本.sql"

EARLY_EVENT = threading.Event()


def log(tag: str, msg: str):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] [{tag:<7}] {msg}", flush=True)


def iter_sql_files(root: Path):
    """门②：只遍历 .sql —— 已改名 .ok 的文件永远不会出现在这里"""
    return sorted(root.rglob("*.sql"))


def run_sql(path: Path):
    """模拟执行一条迁移脚本：耗时 + 打日志 + 成功后改名 .ok"""
    time.sleep(0.15)
    log("迁移", f"执行 {path.parent.name}/{path.name} ... 成功")
    path.rename(path.with_suffix(".ok"))   # 完成标记：做完的菜划掉
    # 门①：信号寄生在"执行动作"的副作用上，且文件名严格相等
    if path.name == PREREQUISITE:
        log("迁移", f"前置脚本执行成功，敲铃（set）")
        EARLY_EVENT.set()


def phase1_migrate():
    """阶段一：迁移各目录的 SQL 脚本"""
    files = iter_sql_files(SCRIPT_DIR)
    total = len(files)
    ok = 0
    for f in files:
        run_sql(f)
        ok += 1
    log("迁移", f"阶段一完成：总数={total}，成功={ok}，失败={total - ok}")


def early_task():
    """预汇总任务：等前置脚本成功的信号，提前做数据分段统计"""
    log("预汇总", "等待前置脚本完成信号 ...")
    got = EARLY_EVENT.wait()               # ← 无超时！传菜员不看表
    if got:
        log("预汇总", "收到信号，完成分段统计")


def phase2_finalize():
    """收尾：主键/索引统一放行 + 生成汇总报告"""
    log("收尾", "统一创建主键与索引 ...")
    log("收尾", "生成汇总报告 ...")
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "report.txt").write_text("迁移汇总：全部成功\n", encoding="utf-8")


def main():
    worker = threading.Thread(target=early_task, daemon=True)
    worker.start()

    phase1_migrate()

    log("迁移", "进入收尾阶段，等待预汇总任务结束 ...")
    worker.join()                          # ★ 永久阻塞：预汇总还在等一个没人发的信号
    phase2_finalize()
    log("迁移", "迁移流程全部完成（这行你永远看不到）")


if __name__ == "__main__":
    main()
