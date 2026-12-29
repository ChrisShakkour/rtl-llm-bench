"""Min-K% helpers: lowest-k% mean, AUROC and the control-quantile flag."""

from rtlbench import contamination as C


def test_mink_takes_lowest_fraction():
    assert C.mink([-1, -2, -3, -4, -5, -6, -7, -8, -9, -10], 0.2) == -9.5
    assert C.mink([-3.0], 0.2) == -3.0  # at least one token


def test_auroc():
    assert C.auroc([3, 4], [1, 2]) == 1.0
    assert C.auroc([1, 2], [1, 2]) == 0.5


def test_flag_uses_control_quantile():
    rows = [{"set": "cvdp", "id": f"c{i}", "m": float(i)} for i in range(100)]
    rows += [{"set": "bench", "id": "hi", "m": 200.0}, {"set": "bench", "id": "lo", "m": 10.0}]
    f = C.flag(rows, "m", q=0.95)
    assert f["by_set"]["bench"]["ids"] == ["hi"]
    assert f["by_set"]["cvdp"]["flagged"] == 5
