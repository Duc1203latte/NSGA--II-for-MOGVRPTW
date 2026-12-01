"""Test tích hợp TV2 qua HARNESS NSGA-II tạm (scripts/tv2_harness.py).

Lưu ý: src/nsga2.py của TV1 chưa có (rỗng tại 5197d65). Các test này chứng minh hook TV2 đúng
hợp đồng trên một NSGA-II chuẩn; tích hợp vào nsga2.py thật vẫn là việc chờ TV1.
"""
import copy
import sys

import numpy as np
import pytest

from scripts import tv2_harness as H
from scripts.tv2_regression_snapshot import CASES, N_GEN, N_POP, all_off_cfg, load_fixture, snapshot
from src.decoder import evaluate_detail
from src.improvements.local_search import to_min_vector
from src.instance import load_config, load_instance

CFG = load_config()


def cfg_with(**flags):
    c = all_off_cfg()
    c["improvements"].update(flags)
    return c


def is_perm(p, n):
    return sorted(p) == list(range(1, n + 1))


# ------------------------------------------------------------------ mặc định & hồi quy all-off
def test_all_flags_default_off():
    imp = CFG["improvements"]
    for f in ("init_smart", "local_search", "diversity", "dp_split"):
        assert imp[f] is False, f
    assert "init_smart_params" in imp and "local_search_params" in imp


def test_alloff_regression_exact_vs_saved_snapshot():
    """Tắt hết cờ: hoán vị, mục tiêu (từng bit qua float.hex), số lần đánh giá và trạng thái RNG cuối
    trùng khớp mốc đã lưu (mốc được chụp khi các module TV2 bị chặn import)."""
    assert snapshot() == load_fixture()


def test_alloff_never_touches_tv2_modules(monkeypatch):
    """Chặn import module TV2: đường all-off vẫn chạy và ra đúng kết quả như khi không chặn."""
    inst = load_instance("C102", 25)
    ref = H.run(inst, all_off_cfg(), 3, n_pop=16, n_gen=4, record_history=False)
    for mod in ("src.improvements.tv2_hooks", "src.improvements.init_smart"):
        monkeypatch.setitem(sys.modules, mod, None)
    got = H.run(inst, all_off_cfg(), 3, n_pop=16, n_gen=4, record_history=False)
    assert got.perms == ref.perms and np.array_equal(got.F, ref.F)
    assert got.rng_state_end == ref.rng_state_end and got.n_evals == ref.n_evals


def test_flags_on_with_zero_effect_still_isolated():
    """ls bật nhưng p_ls = 0: mỗi con tiêu thụ đúng 1 lần rng.random() nên dãy RNG KHÁC baseline
    (đúng như thiết kế: chỉ đường cờ TẮT mới phải trùng baseline)."""
    inst = load_instance("C102", 25)
    c = cfg_with(local_search=True)
    c["improvements"]["local_search_params"] = {**c["improvements"]["local_search_params"], "p_ls": 0.0}
    a = H.run(inst, c, 0, n_pop=16, n_gen=3, record_history=False)
    b = H.run(inst, all_off_cfg(), 0, n_pop=16, n_gen=3, record_history=False)
    assert a.ls_counters["n_ls_triggered"] == 0 and a.ls_counters["n_ls_calls"] == 16 * 3
    assert a.n_evals == b.n_evals                       # không có đánh giá thừa
    assert a.rng_state_end != b.rng_state_end


# ------------------------------------------------------------------ 4 cấu hình
CONFIGS = {
    "off": {},
    "init_only": {"init_smart": True},
    "ls_only": {"local_search": True},
    "both": {"init_smart": True, "local_search": True},
}


@pytest.mark.parametrize("name,n", CASES)
@pytest.mark.parametrize("label", list(CONFIGS))
def test_configs_valid_exact_and_reproducible(name, n, label):
    inst = load_instance(name, n)
    c = cfg_with(**CONFIGS[label])
    r1 = H.run(inst, c, 1, n_pop=20, n_gen=4)
    r2 = H.run(inst, c, 1, n_pop=20, n_gen=4)
    assert r1.perms == r2.perms and np.array_equal(r1.F, r2.F) and r1.rng_state_end == r2.rng_state_end
    assert len(r1.perms) == 20 and all(is_perm(p, n) for p in r1.perms)
    # mục tiêu NSGA-II dùng == chấm lại độc lập bằng decoder (kể cả con đi qua LS)
    for p, row in zip(r1.perms, r1.F):
        assert np.array_equal(row, to_min_vector(evaluate_detail(p, inst)))
    if "init_smart" in CONFIGS[label]:
        assert r1.init_sources[:4] == ["nn"] * 4 and r1.init_sources[4:8] == ["tw"] * 4
    else:
        assert set(r1.init_sources) == {"random"}
    if "local_search" in CONFIGS[label]:
        lc = r1.ls_counters
        assert lc["n_ls_calls"] == 20 * 4 and lc["n_ls_triggered"] > 0
        # kế toán đánh giá chính xác: mỗi lần LS chạy, lần chấm nghiệm ban đầu thay cho lần chấm
        # chính thức của con, nên tổng = n_pop*(gen+1) + real_evals_LS - triggered
        assert r1.n_evals == 20 * 5 + lc["n_real_model_evals"] - lc["n_ls_triggered"]
        assert lc["n_evals_total"] == r1.n_evals
    else:
        assert r1.ls_counters == {} and r1.n_evals == 20 * 5


def test_init_only_changes_only_initial_population_source():
    inst = load_instance("R201", 50)
    a = H.run(inst, cfg_with(init_smart=True), 0, n_pop=20, n_gen=0)
    b = H.run(inst, all_off_cfg(), 0, n_pop=20, n_gen=0)
    assert a.init_sources != b.init_sources
    assert a.n_evals == b.n_evals == 20


def test_ls_child_detail_matches_official_evaluation():
    """Detail mà hook trả về và NSGA-II dùng lại phải bằng đúng lần chấm chính thức."""
    from src.improvements.tv2_hooks import LocalSearchHook
    inst = load_instance("RC201", 100)
    imp = copy.deepcopy(cfg_with(local_search=True)["improvements"])
    imp["local_search_params"]["p_ls"] = 1.0
    hook = LocalSearchHook.from_config(imp, inst, lambda p, m: evaluate_detail(p, inst))
    rng = np.random.default_rng(0)
    parent = rng.permutation(np.arange(1, 101)).tolist()
    snap = list(parent)
    for _ in range(5):
        child, d = hook(parent, rng)
        assert parent == snap                                  # không sửa cha mẹ / đầu vào
        fresh = evaluate_detail(child, inst)
        assert d.keys() == fresh.keys()
        for k, v in fresh.items():
            if isinstance(v, np.ndarray):
                assert np.array_equal(d[k], v, equal_nan=True), k
            else:
                assert d[k] == v, k


# ------------------------------------------------------------------ chỉ số harness
def test_metrics_sanity():
    F = np.array([[0, 1, 0.5], [1, 0, 0.5], [0.5, 0.5, 0.5], [1, 1, 1]], float)
    nd = H.nondominated(F)
    assert len(nd) == 3
    norm = H.Normalizer(nd)
    Fn = norm(nd)
    assert Fn.min() == 0 and Fn.max() == 1
    assert H.hypervolume(Fn) > 0
    assert H.igd(Fn, Fn) == pytest.approx(0.0)
    assert H.hypervolume(np.array([[2.0, 2.0, 2.0]])) == 0.0
    assert H.spacing(np.array([[0, 0, 0]])) == 0.0
    # HV đơn điệu theo tập: thêm điểm không làm giảm
    assert H.hypervolume(Fn[:2]) <= H.hypervolume(Fn) + 1e-12


def test_nondominated_sort_matches_bruteforce():
    rng = np.random.default_rng(0)
    F = rng.random((40, 3))
    fronts = H.fast_non_dominated_sort(F)
    rank = np.empty(40, int)
    for r, idx in enumerate(fronts):
        rank[idx] = r
    for i in range(40):
        for j in range(40):
            if np.all(F[i] <= F[j]) and np.any(F[i] < F[j]):
                assert rank[i] < rank[j]
    assert sorted(np.concatenate(fronts).tolist()) == list(range(40))


def test_ox_and_inversion_keep_permutation():
    rng = np.random.default_rng(0)
    for n in (1, 2, 3, 10, 50):
        for _ in range(50):
            a, b = rng.permutation(np.arange(1, n + 1)).tolist(), rng.permutation(np.arange(1, n + 1)).tolist()
            c1, c2 = H.ox_crossover(a, b, rng)
            assert is_perm(c1, n) and is_perm(c2, n)
            assert is_perm(H.inversion_mutation(a, rng), n)


# ================================================================== NSGA-II thật (src/nsga2.py)
from src import nsga2  # noqa: E402
from src.improvements import tv2_hooks  # noqa: E402

FLAGS5 = ("init_smart", "local_search", "diversity", "dp_split", "adaptive_rates")


def real_cfg(n_gen, n_pop, **flags):
    c = copy.deepcopy(load_config())
    c["nsga2"]["n_gen"], c["nsga2"]["n_pop"] = n_gen, n_pop
    for f in FLAGS5:
        c["improvements"][f] = flags.get(f, False)
    # config.yaml mặc định dp_split mode = polish (TV4, giai đoạn 4); các test này kiểm đường every_eval
    # (W thẳng hàng với pop, F == evaluate_dp chấm lại), nên đặt rõ every_eval.
    c["improvements"]["dp_split_params"]["mode"] = flags.get("dp_mode", "every_eval")
    return c


def test_real_flags_off_never_calls_tv2(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("code TV2 bị gọi khi cờ tắt")
    monkeypatch.setattr(tv2_hooks, "smart_initial_population", boom)
    monkeypatch.setattr(tv2_hooks.LocalSearchHook, "__init__", boom)
    c = real_cfg(3, 12)
    r = nsga2.run(load_instance("C102", 25, c), c, 0)
    assert r["init_sources"] is None and r["ls_counters"] is None


REAL = {
    "init_only": {"init_smart": True},
    "ls_only": {"local_search": True},
    "both": {"init_smart": True, "local_search": True},
    "both_diversity": {"init_smart": True, "local_search": True, "diversity": True},
    "ls_dp": {"local_search": True, "dp_split": True},
    "both_dp_adaptive": {"init_smart": True, "local_search": True, "dp_split": True,
                         "adaptive_rates": True},
}


@pytest.mark.parametrize("label", list(REAL))
@pytest.mark.parametrize("name,n", [("C102", 25), ("R201", 50)])
def test_real_nsga2_with_tv2(name, n, label):
    flags = REAL[label]
    c = real_cfg(3, 16, **flags)
    c["improvements"]["local_search_params"]["p_ls"] = 0.5
    inst = load_instance(name, n, c)
    r1, r2 = nsga2.run(inst, c, 1), nsga2.run(inst, c, 1)
    assert r1["pop"] == r2["pop"] and np.array_equal(r1["F"], r2["F"])     # tái lập theo seed
    assert all(is_perm(p, n) for p in r1["pop"])
    if flags.get("dp_split"):
        from src.improvements.dp_split import evaluate_dp, objective_scales
        sc = objective_scales(inst, c["improvements"]["dp_split_params"]["g3_scale"])
        fresh = [evaluate_dp(p, inst, w, sc) for p, w in zip(r1["pop"], r1["W"])]
    else:
        fresh = [evaluate_detail(p, inst) for p in r1["pop"]]
    for row, d in zip(r1["F"], fresh):           # mục tiêu NSGA-II dùng == chấm lại độc lập
        assert np.array_equal(row, to_min_vector(d))
    if flags.get("init_smart"):
        assert r1["init_sources"][:3] == ["nn"] * 3 and r1["init_sources"][3:6] == ["tw"] * 3
    if flags.get("local_search"):
        lc = r1["ls_counters"]
        assert lc["n_ls_calls"] == 16 * 3 and lc["n_ls_triggered"] > 0
        # lần chấm nghiệm ban đầu trong LS thay cho lần chấm chính thức của con
        assert r1["n_evals"] == 16 * 4 + lc["n_real_model_evals"] - lc["n_ls_triggered"]
        assert lc["n_evals_total"] == r1["n_evals"]


# ================================================================== TV2 làm thêm: route_ls, final_ls
from src.decoder import evaluate_routes_detail  # noqa: E402


def cfg_new(n_gen, n_pop, idp=True, **flags):
    """I+D+P (cấu hình cuối, dp polish) hoặc baseline, cộng các cờ mới."""
    c = real_cfg(n_gen, n_pop, init_smart=idp, diversity=idp, dp_split=idp, dp_mode="polish")
    c["improvements"]["diversity_params"].update(density="sde", k=1, archive=False)
    c["improvements"]["dp_split_params"]["polish_k"] = 4
    for k in ("route_ls", "final_ls"):
        c["improvements"][k] = flags.get(k, False)
    return c


def recheck(res, inst, cfg):
    """Mỗi lời giải: hoán vị hợp lệ; F lưu lại == chấm lại từ R (bộ tuyến riêng), W (DP) hoặc decoder."""
    from src.improvements.dp_split import evaluate_dp, objective_scales
    sc = objective_scales(inst, cfg["improvements"]["dp_split_params"]["g3_scale"])
    R, W = res["R"], res["W"]
    for i, perm in enumerate(res["pop"]):
        assert is_perm(perm, inst.n)
        if R is not None and R[i] is not None:
            assert [c for r in R[i] for c in r] == perm
            d = evaluate_routes_detail(R[i], inst)
        elif W is not None and not np.isnan(W[i]).all():
            d = evaluate_dp(perm, inst, W[i], sc)
        else:
            d = evaluate_detail(perm, inst)
        assert np.array_equal(res["F"][i], to_min_vector(d)), i


def test_new_flags_off_untouched(monkeypatch):
    from src.improvements import route_ls as rlm
    monkeypatch.setattr(rlm, "improve_routes", lambda *a, **k: (_ for _ in ()).throw(AssertionError))
    c = cfg_new(3, 12)
    r = nsga2.run(load_instance("C102", 25, c), c, 0)
    assert r["R"] is None and r["route_ls_counters"] is None and r["final_ls_counters"] is None


@pytest.mark.parametrize("name,n", [("C102", 25), ("R201", 50), ("case29", 29)])
@pytest.mark.parametrize("idp", [True, False])
def test_route_ls_in_evolution(name, n, idp):
    c = cfg_new(4, 16, idp=idp, route_ls=True)
    c["improvements"]["route_ls_params"]["p_ls"] = 0.5
    inst = load_instance(name, n, c)
    r1, r2 = nsga2.run(inst, c, 2), nsga2.run(inst, c, 2)
    assert r1["pop"] == r2["pop"] and np.array_equal(r1["F"], r2["F"]) and r1["R"] == r2["R"]
    recheck(r1, inst, c)
    rc = r1["route_ls_counters"]
    assert rc["n_ls_calls"] == 16 * 4 and rc["n_ls_triggered"] > 0 and rc["n_ls_accepted"] > 0
    # decode ban đầu thay cho lần chấm chính thức; cộng mọi ứng viên; polish chấm thêm n_pop * K
    polish = 16 * 4 if idp else 0
    assert r1["n_evals"] == (16 * 5 + polish + rc["n_real_model_evals"] + rc["n_ls_candidate_evals"]
                             - rc["n_ls_triggered"])
    assert (r1["CV"][r1["front"]] == 0).all()


@pytest.mark.parametrize("name,n", [("C102", 25), ("RC201", 100)])
@pytest.mark.parametrize("idp", [True, False])
def test_final_ls_once_at_end(name, n, idp):
    c = cfg_new(4, 16, idp=idp, final_ls=True)
    inst = load_instance(name, n, c)
    off = cfg_new(4, 16, idp=idp)
    r0, r1 = nsga2.run(inst, off, 3), nsga2.run(inst, c, 3)
    recheck(r1, inst, c)
    fc = r1["final_ls_counters"]
    assert fc["n_ls_triggered"] == len(r0["front"])               # mỗi lời giải của front cũ đúng một lần
    assert r1["n_evals"] == r0["n_evals"] + fc["n_real_model_evals"] + fc["n_ls_candidate_evals"]
    # front mới không kém front cũ: mỗi điểm cũ bị một điểm mới trội yếu
    old, new = r0["F"][r0["front"]], r1["F"][r1["front"]]
    for p_ in old:
        assert np.any(np.all(new <= p_ + 1e-12, axis=1))
    assert fc["n_ls_accepted"] > 0 and any(r1["R"][i] is not None for i in r1["front"])


def test_route_ls_with_dp_every_eval():
    c = real_cfg(3, 16, dp_split=True)
    c["improvements"]["route_ls"] = True
    c["improvements"]["route_ls_params"]["p_ls"] = 0.5
    inst = load_instance("C102", 25, c)
    r = nsga2.run(inst, c, 0)
    from src.improvements.dp_split import evaluate_dp, objective_scales
    sc = objective_scales(inst, c["improvements"]["dp_split_params"]["g3_scale"])
    for i, perm in enumerate(r["pop"]):
        d = (evaluate_routes_detail(r["R"][i], inst) if r["R"][i] is not None
             else evaluate_dp(perm, inst, r["W"][i], sc))
        assert np.array_equal(r["F"][i], to_min_vector(d))


def test_route_ls_rejects_unsupported_combinations():
    inst = load_instance("C102", 25)
    c = cfg_new(2, 12, route_ls=True)
    c["improvements"]["local_search"] = True
    with pytest.raises(ValueError):
        nsga2.run(inst, c, 0)
    c = cfg_new(2, 12, route_ls=True)
    c["improvements"]["diversity_params"]["archive"] = True
    with pytest.raises(ValueError):
        nsga2.run(inst, c, 0)


def test_final_ls_with_archive_runs():
    c = cfg_new(3, 12, final_ls=True)
    c["improvements"]["diversity_params"]["archive"] = True
    inst = load_instance("C102", 25, c)
    recheck(nsga2.run(inst, c, 0), inst, c)
