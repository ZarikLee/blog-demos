"""恢复实验现场

事故现场定义（断点续跑）：
- menu/ 下所有 .done 改回 .recipe（清掉上一轮痕迹）
- 但「切配前菜」保留为 .done —— 模拟"上一轮已做好、本轮从断点继续"的现场
- 删除 serve_report/（出餐阶段从未跑过的证据）

运行：python3 reset_demo.py
"""
import shutil
from pathlib import Path

BASE = Path(__file__).parent
MENU_DIR = BASE / "menu"
REPORT_DIR = BASE / "serve_report"

PREREQUISITE_KEY = "001_02_切配前菜"

# 1) 所有 .done 改回 .recipe
for d in list(MENU_DIR.rglob("*.done")):
    d.rename(d.with_suffix(".recipe"))

# 2) 重建事故现场：前置菜保持"已完成"状态
pre = next((p for p in MENU_DIR.rglob("*.recipe")
            if p.name.startswith(PREREQUISITE_KEY)), None)
if pre is not None:
    done_path = pre.with_suffix(".done")
    pre.rename(done_path)
    print(f"已恢复事故现场：{done_path.name} 保持 .done（上一轮已完成）")

# 3) 清理报告目录（出餐阶段从未执行过）
if REPORT_DIR.exists():
    shutil.rmtree(REPORT_DIR)
    print("已清理 serve_report/")

print("现场就绪。运行 python3 deadlock_demo.py 复现卡死。")
