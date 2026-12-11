"""NetEvaluator 的测试：把网络包成 (logits, value) 的函数。"""

import torch

from ozean_v4.env.board import new_game
from ozean_v4.net.encoding import encode
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet


def test_evaluator_matches_direct_forward():
    model = OzeanNet()
    evaluator = NetEvaluator(model)

    logits, value = evaluator(new_game())

    assert len(logits) == 225
    assert isinstance(value, float)
    assert model.training is False              # eval() 已关闭训练行为

    # 再手动做一次同样的前向，结果应该完全一致。
    tensor = encode(new_game()).unsqueeze(0)
    with torch.no_grad():
        expected_logits, expected_value = model(tensor)

    assert logits == expected_logits[0].tolist()
    assert value == expected_value.item()
