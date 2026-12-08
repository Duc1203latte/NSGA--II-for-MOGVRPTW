"""Test TV3 route_crossover (BCRC). Chạy: pytest tests/test_route_crossover.py -v"""
import copy
import numpy as np
import pytest
from src.decoder import split
from src.improvements.route_crossover import bcrc
from src.instance import load_config, load_instance
from src.nsga2 import run


@pytest.fixture(scope="module")
def inst():
    return load_instance("C102", 25, load_config())


def test_bcrc_gives_permutation_and_keeps_untouched_routes(inst):
    rng = np.random.default_rng(0)
    ids = np.arange(1, inst.n + 1)
    for _ in range(100):
        p1, p2 = rng.permutation(ids), rng.permutation(ids)
        child = bcrc(p1, p2, np.random.default_rng(1), inst)
        assert sorted(child.tolist()) == ids.tolist()
        # khách bị bỏ = một tuyến của p2 (cùng rng nên biết tuyến nào)
        donor = split(p2.tolist(), inst)
        removed = set(donor[np.random.default_rng(1).integers(len(donor))])
        # mỗi tuyến của p1 sau khi bỏ khách đó vẫn là một đoạn con (giữ thứ tự) của con
        pos = {c: i for i, c in enumerate(child.tolist())}
        for r in split(p1.tolist(), inst):
            kept = [c for c in r if c not in removed]
            assert [pos[c] for c in kept] == sorted(pos[c] for c in kept)


def test_bcrc_inserts_at_cheapest_position():
    # kho ở 0, ba khách thẳng hàng 1 - 2 - 3; bỏ khách 2 thì phải chèn lại giữa 1 và 3
    x = np.array([0.0, 1.0, 2.0, 3.0])
    class Tiny:
        n, capacity = 3, 10.0
        demand = np.array([0.0, 1.0, 1.0, 1.0])
        dist = np.abs(x[:, None] - x[None, :])
    import src.improvements.route_crossover as rc
    orig = rc.split
    rc.split = lambda perm, _: [list(perm)] if len(perm) == 3 and perm[0] == 1 else [[2]]
    try:
        child = rc.bcrc(np.array([1, 3, 2]), np.array([2, 1, 3]), np.random.default_rng(0), Tiny)
    finally:
        rc.split = orig
    assert child.tolist() == [1, 2, 3]


def test_flag_off_matches_baseline_and_on_changes_result(inst):
    cfg = load_config()
    cfg["nsga2"]["n_gen"], cfg["nsga2"]["n_pop"] = 5, 20
    off = run(inst, cfg, 3)
    on_cfg = copy.deepcopy(cfg)
    on_cfg["improvements"]["route_crossover_params"]["p_route"] = 0.7   # đổi tham số khi cờ tắt: không ảnh hưởng
    assert np.array_equal(run(inst, on_cfg, 3)["F"], off["F"])
    on_cfg["improvements"]["route_crossover"] = True
    on = run(inst, on_cfg, 3)
    assert not np.array_equal(on["F"], off["F"])
    assert np.array_equal(run(inst, on_cfg, 3)["F"], on["F"])           # cùng seed, cùng kết quả
