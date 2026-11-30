# blog-demos

技术文章配套的最小可复现实验集。每篇文章一个子目录，clone 后 30 秒内可复现文章核心结论。

| 目录 | 对应文章 | 一句话 |
|---|---|---|
| `001_event_deadlock` | 《一次 Python 生产死锁排查实录：threading.Event 的信号，为什么永远等不到》 | 双门死锁：信号寄生在动作副作用 + wait 无超时 |

## 使用方式

```bash
git clone https://github.com/ZarikLee/blog-demos.git
cd blog-demos/001_event_deadlock
python3 deadlock_demo.py          # 实验 0：观察死锁（Ctrl+C 退出）
python3 deadlock_demo_fixed.py    # 修复版对照
python3 reset_demo.py             # 恢复事故现场
```

各实验的详细步骤与思考题见子目录 README。

## 约定

- 每个 demo 只依赖 Python 标准库，无第三方包
- 实验均为独立最小示例，不包含任何生产代码与真实数据
