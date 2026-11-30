"""恢复实验现场

事故现场定义：
- scripts/ 下所有 .ok 改回 .sql（清掉上一轮痕迹）
- 但 001_02_客户代码分段 保留为 .ok —— 模拟"上一轮已成功、本轮断点续跑"的事故现场
- 删除 summary_report/（收尾从未跑过的证据）

运行：python3 reset_demo.py
"""
import shutil
from pathlib import Path

BASE = Path(__file__).parent
SCRIPT_DIR = BASE / "scripts"
REPORT_DIR = BASE / "summary_report"

PREREQUISITE_STEM = "001_02_客户代码分段"

# 1) 所有 .ok 改回 .sql
for ok in SCRIPT_DIR.rglob("*.ok"):
    ok.rename(ok.with_suffix(".sql"))

# 2) 重建事故现场：前置脚本保持"已完成"状态
pre_sql = SCRIPT_DIR / "phase1_基础数据" / f"{PREREQUISITE_STEM}.sql"
if pre_sql.exists():
    pre_sql.rename(pre_sql.with_suffix(".ok"))
    print(f"已恢复事故现场：{pre_sql.with_suffix('.ok').name} 保持 .ok（上轮已完成）")

# 3) 清理报告目录（收尾从未执行过）
if REPORT_DIR.exists():
    shutil.rmtree(REPORT_DIR)
    print("已清理 summary_report/")

print("现场就绪。运行 python3 deadlock_demo.py 复现卡死。")
