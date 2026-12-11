入口脚本（每个都只做一件事）：

- train.py          训练一个线性模型，存 data/weights/
- web.py            启动网页（调用 gomoku3.web.server）
- match_baseline.py 对 v1 打若干局
- bench.py          搜索速度 / 深度基准
