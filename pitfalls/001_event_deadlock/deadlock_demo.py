"""出餐流水线执行器（缺陷版）——《一次 Python 生产死锁排查实录》配套实验

场景和文章第一节完全一致：
  一家餐厅有个待办清单，上面是待做的菜谱（.recipe）。
  后厨按清单顺序做菜，每做完一道，就把菜谱改名成 .done —— 从待办清单上划掉。
  传菜员在开餐前要等一声「出餐铃」：关键前菜做好了才能开始核对点单。

本文件刻意保留三处真实缺陷，用来复现卡死：
  ① 铃声只挂在"本次制作这道菜"的副作用上，而且判断用的是严格相等的菜名
     （常量里写的菜名，和实际文件名已经不一致了）
  ② 待办清单只产出 .recipe —— 做完改名 .done 的菜，永远不会再出现在清单里
  ③ 等铃没有超时，铃不来就永久阻塞

运行：python3 deadlock_demo.py
预期：日志显示"总数=4，成功=4，失败=0"之后，永久卡死。
      Ctrl+C 的 traceback 会指向 waiter.join() 那一行。
"""
import threading
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
MENU_DIR = BASE / "menu"
REPORT_DIR = BASE / "serve_report"

# 代码常量：注意！实际文件名是 001_02_切配前菜_v2.recipe（版本迭代时加了 _v2，常量没跟着改）
PREREQUISITE = "001_02_切配前菜.recipe"

BELL = threading.Event()


def log(tag: str, msg: str):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] [{tag:<4}] {msg}", flush=True)


def iter_recipes(root: Path):
    """门②：只遍历 .recipe —— 已改名 .done 的菜谱永远不会出现在这里"""
    return sorted(root.rglob("*.recipe"))


def cook(path: Path):
    """模拟做一道菜：耗时 + 打日志 + 做完改名 .done"""
    time.sleep(0.15)
    log("后厨", f"制作 {path.parent.name}/{path.name} ... 完成")
    path.rename(path.with_suffix(".done"))   # 完成标记：做完的菜从清单上划掉
    # 门①：铃声寄生在"做这道菜"的副作用上，而且菜名必须严格相等
    if path.name == PREREQUISITE:
        log("后厨", "关键前菜做好了，敲铃（set）")
        BELL.set()


def prep_stage():
    """阶段一：按清单把待做的菜做完"""
    recipes = iter_recipes(MENU_DIR)
    total = len(recipes)
    done = 0
    for r in recipes:
        cook(r)
        done += 1
    log("后厨", f"阶段一完成：总数={total}，成功={done}，失败={total - done}")


def waiter_task():
    """传菜员：等关键前菜的铃声，才能开始核对点单"""
    log("传菜", "等待「切配前菜」完成信号 ...")
    got = BELL.wait()                      # ← 无超时！传菜员不看表
    if got:
        log("传菜", "收到铃声，完成点单核对")


def serve_stage():
    """出餐阶段：汇总清单 + 上菜"""
    log("出餐", "汇总本次出餐清单 ...")
    log("出餐", "按桌号依次上菜 ...")
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "report.txt").write_text("出餐汇总：全部完成\n", encoding="utf-8")


def main():
    waiter = threading.Thread(target=waiter_task, daemon=True)
    waiter.start()

    prep_stage()

    log("后厨", "进入出餐阶段，等待传菜任务结束 ...")
    waiter.join()                          # ★ 永久阻塞：传菜员还在等一声没人敲的铃
    serve_stage()
    log("后厨", "全部菜品出餐完成 ✓（这行你永远看不到）")


if __name__ == "__main__":
    main()
