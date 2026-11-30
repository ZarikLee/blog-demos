"""死锁复现实验（修复版）—— 与 deadlock_demo.py 完全相同的事故现场

修复三件套：
① 前缀匹配，容忍版本间改名（门①不再依赖严格相等）
② 状态驱动兜底：启动前独立检查前置脚本是否已完成（门②被绕开）
③ wait 带超时，超时降级（永不永久阻塞）

运行：python3 deadlock_demo_fixed.py
预期：同样的事故现场，流程正常走完，summary_report/ 生成
"""
import threading
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
SCRIPT_DIR = BASE / "scripts"
REPORT_DIR = BASE / "summary_report"

# 修复①：放宽为前缀匹配 —— 只认编号和主题，容忍版本间改名
PREREQUISITE_PREFIX = "001_02_客户"
WAIT_TIMEOUT_SECONDS = 5   # 教学演示用 5 秒；生产按业务定，例如 1800

EARLY_EVENT = threading.Event()


def log(tag: str, msg: str):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] [{tag:<7}] {msg}", flush=True)


def iter_sql_files(root: Path):
    return sorted(root.rglob("*.sql"))


def run_sql(path: Path):
    time.sleep(0.15)
    log("迁移", f"执行 {path.parent.name}/{path.name} ... 成功")
    path.rename(path.with_suffix(".ok"))
    # 修复①：前缀匹配（不再严格相等）
    if path.name.startswith(PREREQUISITE_PREFIX):
        log("迁移", f"前置脚本执行成功，敲铃（set）")
        EARLY_EVENT.set()


def check_prerequisite_done() -> bool:
    """修复②：状态驱动 —— 独立检查前置脚本是否已完成，不依赖'这次刚好执行到它'"""
    return any(p.name.startswith(PREREQUISITE_PREFIX) for p in SCRIPT_DIR.rglob("*.ok"))


def early_task():
    log("预汇总", "等待前置脚本完成信号 ...")
    # 修复③：带超时的等待，超时降级（不影响正确性，只影响提前量）
    got = EARLY_EVENT.wait(timeout=WAIT_TIMEOUT_SECONDS)
    if got:
        log("预汇总", "收到信号，完成分段统计")
    else:
        log("预汇总", f"等待超时（{WAIT_TIMEOUT_SECONDS}s），降级：跳过提前统计，并入收尾")


def phase1_migrate():
    files = iter_sql_files(SCRIPT_DIR)
    total = len(files)
    ok = 0
    for f in files:
        run_sql(f)
        ok += 1
    log("迁移", f"阶段一完成：总数={total}，成功={ok}，失败={total - ok}")


def phase2_finalize():
    log("收尾", "统一创建主键与索引 ...")
    log("收尾", "生成汇总报告 ...")
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "report.txt").write_text("迁移汇总：全部成功\n", encoding="utf-8")


def main():
    # 修复②：断点续跑兜底 —— 上轮已完成就先敲铃，不等"这次执行"
    if check_prerequisite_done():
        log("预汇总", "检测到前置脚本已在上轮完成（.ok），直接放行信号")
        EARLY_EVENT.set()

    worker = threading.Thread(target=early_task, daemon=True)
    worker.start()

    try:
        phase1_migrate()
        log("迁移", "进入收尾阶段，等待预汇总任务结束 ...")
        worker.join(timeout=WAIT_TIMEOUT_SECONDS)
    finally:
        # 兜底：就算上面阻塞，收尾也要能跑
        phase2_finalize()
    log("迁移", "迁移流程全部完成 ✓")


if __name__ == "__main__":
    main()
