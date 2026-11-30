"""出餐流水线执行器（修复版）—— 三处缺陷逐一修掉

修复对应文章第七节的三件套：
  ① 菜名改对，并放宽为前缀匹配，容忍版本迭代改名（_v2 之类）
  ② 断点续跑兜底：开餐前独立检查前置菜是否已完成（.done），是就直接敲铃
  ③ 等铃加超时降级；出餐阶段挪进 finally，就算阻塞也要能收尾

运行：python3 deadlock_demo_fixed.py
预期：同样的事故现场，流程正常走完，serve_report/ 如期生成。
"""
import threading
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
MENU_DIR = BASE / "menu"
REPORT_DIR = BASE / "serve_report"

# 修复①：只写到"编号 + 菜名主干"，比较时用前缀匹配，改名不再击穿信号
PREREQUISITE_KEY = "001_02_切配前菜"

BELL = threading.Event()
WAIT_TIMEOUT = 3.0


def log(tag: str, msg: str):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] [{tag:<4}] {msg}", flush=True)


def iter_recipes(root: Path):
    return sorted(root.rglob("*.recipe"))


def prereq_already_done(root: Path) -> bool:
    """修复②：独立检查前置菜是否已在上一轮完成（.done），不依赖本轮是否遍历到它"""
    return any(p.name.startswith(PREREQUISITE_KEY) and p.suffix == ".done"
               for p in root.rglob("*.done"))


def cook(path: Path):
    time.sleep(0.15)
    log("后厨", f"制作 {path.parent.name}/{path.name} ... 完成")
    path.rename(path.with_suffix(".done"))
    # 修复①：前缀匹配，_v2 / _final 这类改名都还能认出来
    if path.name.startswith(PREREQUISITE_KEY):
        log("后厨", "关键前菜做好了，敲铃（set）")
        BELL.set()


def prep_stage():
    recipes = iter_recipes(MENU_DIR)
    total = len(recipes)
    done = 0
    for r in recipes:
        cook(r)
        done += 1
    log("后厨", f"阶段一完成：总数={total}，成功={done}，失败={total - done}")


def waiter_task():
    """修复②：开餐前先独立判断前置菜是否已完成，已完成就直接敲铃，不等本轮遍历"""
    if prereq_already_done(MENU_DIR):
        log("传菜", "检测到「切配前菜」上一轮已完成（.done），直接敲铃")
        BELL.set()
    log("传菜", "等待「切配前菜」完成信号 ...")
    # 修复③：等铃加超时，超时降级放行，不让整条流水线被一声铃吊死
    got = BELL.wait(timeout=WAIT_TIMEOUT)
    if got:
        log("传菜", "收到铃声，完成点单核对")
    else:
        log("传菜", f"等待超时（{WAIT_TIMEOUT:.0f}s），按降级策略放行，并记警告")


def serve_stage():
    log("出餐", "汇总本次出餐清单 ...")
    log("出餐", "按桌号依次上菜 ...")
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "report.txt").write_text("出餐汇总：全部完成\n", encoding="utf-8")


def main():
    waiter = threading.Thread(target=waiter_task, daemon=True)
    waiter.start()

    prep_stage()

    log("后厨", "进入出餐阶段，等待传菜任务结束 ...")
    try:
        waiter.join(timeout=WAIT_TIMEOUT + 2)
    finally:
        # 修复③：出餐阶段放 finally，传菜那边出任何问题都不影响收尾
        serve_stage()
    log("后厨", "全部菜品出餐完成 ✓")


if __name__ == "__main__":
    main()
