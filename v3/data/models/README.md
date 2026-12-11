# data/models/

每个模型一个目录：

```
data/models/<model-id>/
├── manifest.json     id / kind / 特征版本 / 创建时间 / 评估成绩
└── weights.json      模型参数（线性是 64 个数）
```

**规则：**

- 只有"评估通过"的模型才放进这里（训练产物在 runs/）
- `manifest.json` 必须能回答"这个模型是怎么来的"
- 加载时校验 `kind` / 特征版本；不认识就报错，不猜测

## 现有模型

- `linear-v3-default/`：起点权重（v1 对称初值）
- `v3-trained-01/`：α=0.001、1200 局训练后的权重（对起点 55.3%）
