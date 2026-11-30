# 001 · threading.Event 死锁复现实验

> 配套文章：D1-01《一次 Python 生产死锁排查实录：threading.Event 的信号，为什么永远等不到》
> 纯标准库，Python 3.8+，无任何依赖，clone 即跑。

## 目录结构

```
001_event_deadlock/
├── deadlock_demo.py        # 有缺陷版：复现卡死
├── deadlock_demo_fixed.py  # 修复版：三件套修复的对照
└── scripts/                # 模拟迁移脚本目录
    ├── 001_01_init.sql
    ├── 001_02_客户代码分段脚本.ok   ← 关键：上轮已执行成功并改名（事故现场）
    ├── 001_03_clean.sql
    └── 002_01_migrate_data.sql
```

## 实验 0 · 复现卡死（默认状态直接跑）

```bash
python3 deadlock_demo.py
```

预期输出：

```
[early    ] 等待前置脚本完成信号 ...
[executor ] 执行 001_01_init.sql ... 成功
[executor ] 执行 001_03_clean.sql ... 成功
[executor ] 执行 002_01_migrate_data.sql ... 成功
[executor ] 迁移全部完成，主线程开始收尾 ...
（永久卡在这里，Ctrl+C 退出）
```

Ctrl+C 的 traceback 会指向 `t.join()` 那一行——这正是文章里的阻塞点。

## 实验 1 · 证明门①（名字漂移独立致卡）

把 `scripts/001_02_客户代码分段脚本.ok` 改名为 `001_02_客户代码分段脚本.sql`（保持"代码"两个字，即与常量不一致），再跑：

```bash
mv "scripts/001_02_客户代码分段脚本.ok" "scripts/001_02_客户代码分段脚本.sql"
python3 deadlock_demo.py
```

预期：前置脚本**被执行了**（日志可见），但仍卡死——因为严格相等匹配失败，set() 没触发。

## 实验 2 · 证明门②（.ok 退出遍历独立致卡）

先跑 `python3 reset_demo.py`（见下）让现场回到"前置脚本已 .ok、但名字与常量一致"的状态，再跑缺陷版：

预期：前置脚本不在遍历结果里（没有执行日志），直接卡死——名字对了也没用。

## 实验 3 · 修复版验证

```bash
python3 deadlock_demo_fixed.py
```

预期：同样的事故现场（前置脚本已是 .ok），流程正常走完：

```
[executor ] 前置脚本已在上轮完成（.ok），直接放行信号
...
[early    ] 收到信号，提前处理大表 ... 完成
[executor ] 迁移全部完成，主线程开始收尾 ...
[executor ] 收尾完成 ✓
```

## reset_demo.py（恢复实验现场）

把 scripts 下所有 `.ok` 改回 `.sql`，但**保留一个"已完成的 .ok"**（模拟断点续跑场景）——跑：

```bash
python3 reset_demo.py
```

## 三个思考题（对照文章第五节）

1. 实验 1 和实验 2 都卡死，但卡死的代码路径相同吗？（提示：一个卡在"信号发了没"，一个卡在"信号永远没机会发"）
2. 如果把缺陷版的 `wait()` 换成 `wait(timeout=3)`，主流程能走完吗？代价是什么？（提示：超时降级只影响提前量，不影响正确性）
3. `reset_demo.py` 为什么必须保留一个 `.ok`？如果把所有文件都复位成 `.sql`，实验 0 还能复现吗？

> 注：面向国内读者先行中文版，开源国际化时补英文 README。
