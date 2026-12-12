# Ozean-v4 · 网络 + MCTS

> 部分七：从"手工特征 + 线性"转向"原始棋盘 + 小 CNN + MCTS"。
> 项目名 **Ozean-v4**；Python 包名 **ozean_v4**。

## 状态

```
框架讨论：完成
模型文档：docs/模型详解.html
P0：干净骨架 + env/board + 规则测试（9 passed）
P1：编码 + 网络（16 passed；batch=1 前向约 0.31 ms）
P2：MCTS（22 passed；PUCT/扩展/回传/π）
P3：自博弈（28 passed；OzeanNet → evaluator，一局 (s,π,z)）
P4：训练循环（36 passed；Buffer + 两个损失 + checkpoint）
P5：评估（42 passed；随机基线 + 固定开局 + 交替黑白）
P6：API / 网页（49 passed；HTTP + 静态页面）
P7：完整实验（51 passed；首次 4-0 → 2-2，流程通但不显著）
P8：战术护栏（58 passed；立刻成五/必须堵，网页已生效）
P9：迭代训练（64 passed；Δw 0.39→0.56，未收敛；本地 90.8 秒）
P10：运行时配置（67 passed；settings.py 统一改权重/模拟/护栏）
P11：战术集 + 搜索 scaling（72 passed；10→2000 模拟，防守类仍 0/2）
P12：二级护栏（75 passed；10 模拟 + 护栏战术 8/8，约 28ms/步）
P13：v3 蒸馏预训练（80 passed；验证 policy 5.27→2.74，裸战术 0→2/8）
P14：预训练后 scaling（10 模拟自博弈把验证 policy 拉回 3.15，暂未走通）
P15：300 模拟 + 50 局评估（19.9 分钟；验证 policy 3.56→4.50，仍靠护栏）
P16：KataGo 蒸馏数据（85 passed；79,872 条；val 5.28→3.27；裸战术 1→8/8）
P17：Reference KL 自博弈（val 3.32→3.35；对 v3 0/6、对 v1 3/6）
P18：128 通道残差网络（603,650 参数；同数据 val 3.43→3.10；v1 6/6，v3 0/6）
P19：800 模拟重训（876 秒；v3 1/6，v1 6/6；网页 600）
P20：600 实战 + 人机棋谱（89 passed；v3 2/6；人机对局写 JSON）
P21：VCF 战术求解（94 passed；600 模拟下 v3 2/6→3/6；每步 200ms）
P22：100 局/轮 C 实验（3,090 样本；直接对 s800 10-10；对 v1/v3 差异疑似颜色/噪声）
P23：多模型包（104 passed；网页可选 s800/c100/gs80/gs200k/gs80-c100/c200/ref-large/v3-teacher；humanplay/<id>）
P24：c200 上线（200 局实验；对 v3 8-12，对 c100 下风；保留供对照）
P25：good-student-80k 上线（80k 纯蒸馏；val policy 2.835；对 v3 9-11）
P26：六选手车轮战（300 局；v3 73%、c100 60%、v1 56%、ref 55%、s800 46%）
P27：网页参数包 + 思考强度滑块；humanplay/<id>
下一步：gs500 全量训练 / 收尾
```

## 运行网页

双击 `launch.cmd`，浏览器会自动打开：

```
http://127.0.0.1:8000/
```

指定端口：

```powershell
.\launch.cmd 8123
```

说明：

```
· 目前 ozean-v4 是未训练权重 + MCTS，棋力弱；
· 想快速测试接口，网页里可选 random；
· launch.cmd 会优先使用系统 Python（已有 torch），没有再用 uv；
· 服务器会自动加载 runs/experiments/*/weights.pt 里最新的一份；
· 也可用 OZEAN_WEIGHTS 指定权重文件；
· 想改搜索次数/护栏/默认权重/开局随机：改 `src/ozean_v4/settings.py`。
· 网页默认：每步 600 模拟；可在网页滑块调 100~3000；前两步 ε=0.3 根噪声 + 前 3 名落点随机采样；随机开局关闭。
· 人机对局：内存保留 moves，`/v1/games/<id>` 可查；结束后写 `runs/human_games/*.json`。
· 战术：MCTS 前先跑护栏和 VCF（连续冲四），默认 200ms/8 层。
```

## 已定框架

| 项 | 决定 |
|---|---|
| 框架 | PyTorch（CPU 2.10 已可用） |
| 网络 | 小 CNN：3 层 3×3 卷积 + policy/value 两个头 |
| 输入 | 3 × 15 × 15（我方 / 对方 / 行棋方） |
| 搜索 | MCTS（PUCT，100 模拟/步起步） |
| 训练 | 自博弈 + 访问分布 π + 终局 z |
| 棋盘 | 保持 15×15 |
| env | 只复制棋盘规则；**不用 v3 的候选裁剪** |
| 验收 | 先做到"赢随机 + 能挡活三/四" |

## 文档

- [**训练超参数表**](docs/训练超参数.html)：线上/预训练/KL/评估的全部实际参数
- [**训练思路演变**](docs/训练思路演变.html)：每次为什么改方向、被打脸后怎么调整
- [**训练日志**](docs/训练日志.html)：从随机到能玩、scaling 撞墙、蒸馏失败的过程记录
- [**实验数据 CSV**](docs/实验数据.csv)：所有训练/评估参数与结果，Excel 可直接打开
- [**实施计划（HTML）**](docs/plan/index.html)：先做什么、怎么验收、算力与云端判断
- [**Classroom（HTML，从这里开始）**](docs/classroom/index.html)：一课一个概念，带交互检查题
- [模型详解（HTML）](docs/模型详解.html)：输入平面、CNN 结构、前向示例、MCTS、训练循环、v3 对比
- [P7 第一次完整实验](docs/实验记录/2026-12-11-P7-第一次实验.html)：5 局自博弈 → 388 样本 → 8 epoch → 4-0/2-2
- [B 迭代训练](docs/实验记录/2026-12-11-B-迭代训练.html)：参数变化/验证/KL/早停诊断，Δw 未收敛
- [搜索 scaling](docs/实验记录/2026-12-11-搜索scaling.html)：10→2000 模拟，防守类几乎不涨
- [蒸馏与 scaling](docs/实验记录/2026-12-11-蒸馏与scaling.html)：v3 老师预训练，自博弈后验证变差
- [300 模拟训练](docs/实验记录/2026-12-12-300模拟训练.html)：300 模拟 + 50 局评估，验证仍恶化
- [KataGo 预训练 + KL](docs/实验记录/2026-12-12-KataGo预训练与KL.html)：先验大幅提升，完整对局仍输 v3
- [大模型对比](docs/实验记录/2026-12-12-大模型对比.html)：60k vs 603k，v1 3/6→6/6，v3 仍 0/6

## 与 v3 的关系

```
· env 代码复制，不 import v3
· 网络输入不再用 v3 的 64 维窗口特征
· 搜索换成 MCTS（不是 negamax）
· v3-trained-01 不再作为 v4 的依赖或陪练
```
