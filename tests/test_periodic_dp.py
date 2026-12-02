"""mode = periodic của dp_split: DP định kỳ trên front 1 / quần thể, thêm cá thể dp (mang W) vào pool.

Bất biến cần giữ: mọi lời giải đều xác định (tái chấm được từ hoán vị + W), N > n_gen thì giống hệt mode polish,
các mode khác không đổi, và không RNG nào bị tiêu thêm.
"""
import copy

import numpy as np
import pytest

from src import nsga2
from src.decoder import evaluate_detail
from src.improvements.dp_split import evaluate_dp, objective_scales
from src.instance import load_config, load_instance

N_POP, N_GEN = 24, 9


def cfg_for(mode, period=3, scope="front1", n_gen=N_GEN, dp=True, **extra):
    cfg = copy.deepcopy(load_config())
    cfg["nsga2"].update(n_gen=n_gen, n_pop=N_POP)
    imp = cfg["improvements"]
    for k in ("init_smart", "local_search", "diversity", "dp_split", "adaptive_rates"):
        imp[k] = False
    imp["init_smart"] = imp["diversity"] = True      # cấu hình I+D của thí nghiệm
    imp["diversity_params"].update(density="sde", k=1, archive=False)
    imp["dp_split"] = dp
    imp["dp_split_params"].update(mode=mode, polish_k=10, dp_period=period, dp_scope=scope, **extra)
    return cfg


def same(a, b, keys=("pop", "F", "CV", "front", "W", "n_evals", "n_dp_calls")):
    for k in keys:
        if k == "pop":
            assert a[k] == b[k], k
        elif k in ("n_evals", "n_dp_calls") or a[k] is None or b[k] is None:
            assert a[k] is b[k] or a[k] == b[k], k
        else:
            assert np.array_equal(a[k], b[k], equal_nan=True), k
    assert len(a["history"]) == len(b["history"])
    assert all(np.array_equal(x, y) for x, y in zip(a["history"], b["history"]))


@pytest.mark.parametrize("name,n", [("C102", 25), ("R201", 50)])
@pytest.mark.parametrize("scope", ["front1", "pop"])
def test_period_beyond_ngen_equals_polish_bit_for_bit(name, n, scope):
    inst = load_instance(name, n, cfg_for("polish"))
    pol = nsga2.run(inst, cfg_for("polish"), 4)
    per = nsga2.run(inst, cfg_for("periodic", period=N_GEN + 1, scope=scope), 4)
    same(pol, per)
    assert np.array_equal(pol["pre_polish"]["F"], per["pre_polish"]["F"])
    assert per["dp_mode"] == "periodic" and pol["dp_mode"] == "polish"
    assert np.array_equal(pol["dp_mask"], per["dp_mask"])


def test_period_equal_ngen_only_injects_at_last_generation():
    """N = n_gen: một lần chèn ở thế hệ cuối + polish cuối; số lần gọi DP = polish + một lần chèn."""
    inst = load_instance("C102", 25, cfg_for("polish"))
    pol = nsga2.run(inst, cfg_for("polish"), 1)
    per = nsga2.run(inst, cfg_for("periodic", period=N_GEN), 1)
    assert per["n_dp_calls"] > pol["n_dp_calls"] and per["n_evals"] - pol["n_evals"] == per["n_dp_calls"] - pol["n_dp_calls"]
    assert (per["n_dp_calls"] - pol["n_dp_calls"]) % 10 == 0     # mỗi hoán vị được chấm K = 10 lần


@pytest.mark.parametrize("scope", ["front1", "pop"])
def test_injected_individuals_reevaluate_to_stored_F(scope):
    cfg = cfg_for("periodic", period=2, scope=scope)
    inst = load_instance("R201", 50, cfg)
    res = nsga2.run(inst, cfg, 2)
    scales = objective_scales(inst, cfg["improvements"]["dp_split_params"]["g3_scale"])
    W, mask = res["W"], res["dp_mask"]
    assert mask.shape == (len(res["pop"]),) and np.array_equal(mask, ~np.isnan(W[:, 0]))
    assert np.isnan(W[~mask]).all() and np.isfinite(W[mask]).all()
    assert np.allclose(W[mask].sum(axis=1), 1.0)
    for i, perm in enumerate(res["pop"]):
        d = evaluate_dp(perm, inst, W[i], scales) if mask[i] else evaluate_detail(perm, inst)
        row, cv = nsga2.objective_row(d, inst)
        assert np.array_equal(res["F"][i], row) and res["CV"][i] == cv, f"cá thể {i} dp={mask[i]}"
    assert mask.any(), "test vô nghĩa nếu không có cá thể dp nào còn lại"


def test_injected_dp_individuals_survive_in_population_mid_run(monkeypatch):
    """Giữa run (không chỉ sau polish cuối) quần thể cũng giữ cá thể có cờ dp, và W luôn thẳng hàng với pop."""
    cfg = cfg_for("periodic", period=2)
    inst = load_instance("C102", 25, cfg)
    seen = []
    real = nsga2.select_survivors

    def spy(pop, F, CV, n_keep, elim, div=None, W=None):
        keep = real(pop, F, CV, n_keep, elim, div, W)
        seen.append((len(pop), None if W is None else int((~np.isnan(W[keep, 0])).sum())))
        return keep
    monkeypatch.setattr(nsga2, "select_survivors", spy)
    nsga2.run(inst, cfg, 3)
    assert all(W_n is not None and len(seen) == N_GEN for _, W_n in seen)
    assert any(W_n > 0 for _, W_n in seen)
    # pool lớn hơn 2 * n_pop đúng ở các thế hệ chèn (2, 4, 6, 8)
    big = [i + 1 for i, (m, _) in enumerate(seen) if m > 2 * N_POP]
    assert big and all(g % 2 == 0 for g in big)


def test_dp_calls_counted_in_n_evals():
    cfg = cfg_for("periodic", period=3)
    inst = load_instance("C102", 25, cfg)
    base_cfg = cfg_for("polish", dp=False)
    base = nsga2.run(inst, base_cfg, 5)
    per = nsga2.run(inst, cfg, 5)
    assert per["n_evals"] == base["n_evals"] + per["n_dp_calls"]
    # ít nhất 3 lần chèn + polish cuối N_POP * K, mỗi lần chèn chấm |front1| * K
    assert per["n_dp_calls"] >= N_POP * 10 + 3 * 10


def test_deterministic():
    cfg = cfg_for("periodic", period=3)
    inst = load_instance("R201", 50, cfg)
    same(nsga2.run(inst, cfg, 7), nsga2.run(inst, cfg, 7))


def test_no_extra_rng_draws(monkeypatch):
    """Chèn DP không RNG: dãy gọi RNG của periodic trùng polish chừng nào chưa có cá thể dp nào làm đổi chọn lọc;
    kiểm tra mạnh hơn: số lần bốc tổng cộng của run chèn ở N > n_gen đúng bằng của polish."""
    real = np.random.default_rng

    class Counting:
        calls: list = []

        def __init__(self, seed):
            self.g = real(seed)

        def __getattr__(self, name):
            fn = getattr(self.g, name)

            def w(*a, **k):
                Counting.calls.append(name)
                return fn(*a, **k)
            return w
    inst = load_instance("C102", 25, cfg_for("polish"))
    seqs = []
    for cfg in (cfg_for("polish"), cfg_for("periodic", period=N_GEN + 1)):
        Counting.calls = []
        monkeypatch.setattr(nsga2.np.random, "default_rng", Counting)
        nsga2.run(inst, cfg, 0)
        monkeypatch.undo()
        seqs.append(list(Counting.calls))
    assert seqs[0] == seqs[1]


@pytest.mark.parametrize("mode", ["polish", "every_eval"])
def test_other_modes_unchanged_by_periodic_keys(mode):
    """Hai khoá mới (dp_period, dp_scope) không ảnh hưởng mode polish / every_eval."""
    inst = load_instance("C102", 25, cfg_for(mode))
    a = nsga2.run(inst, cfg_for(mode, period=1, scope="pop"), 2)
    b = nsga2.run(inst, cfg_for(mode, period=999, scope="front1"), 2)
    same(a, b)


def test_flag_off_unchanged_and_no_dp_code():
    cfg = cfg_for("periodic", dp=False)
    inst = load_instance("C102", 25, cfg)
    ref = nsga2.run(inst, cfg_for("polish", dp=False), 1)
    res = nsga2.run(inst, cfg, 1)
    same(ref, res)
    assert res["W"] is None and res["dp_mask"] is None and res["n_dp_calls"] == 0


def test_rejects_bad_params():
    inst = load_instance("C102", 25, cfg_for("polish"))
    for bad in (dict(period=0), dict(period=2.5), dict(scope="all")):
        with pytest.raises(ValueError):
            nsga2.run(inst, cfg_for("periodic", **bad), 0)
    cfg = cfg_for("periodic")
    cfg["improvements"]["diversity_params"]["archive"] = True
    with pytest.raises(ValueError, match="archive"):
        nsga2.run(inst, cfg, 0)


def test_split_duplicates_keys_on_weight_for_dp_rows():
    p = np.array([1, 2, 3])
    pop = [p, p.copy(), p.copy(), p.copy()]
    W = np.array([[np.nan] * 3, [0.2, 0.3, 0.5], [0.2, 0.3, 0.5], [1.0, 0, 0]])
    first, dup = nsga2.split_duplicates(pop, W)
    assert first.tolist() == [0, 1, 3] and dup.tolist() == [2]
    first, dup = nsga2.split_duplicates(pop)        # không W: như cũ, chỉ so hoán vị
    assert first.tolist() == [0] and dup.tolist() == [1, 2, 3]
