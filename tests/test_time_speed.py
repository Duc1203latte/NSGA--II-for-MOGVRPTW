"""Vận tốc phụ thuộc giờ (src/speed.py): theta của Wang 2026, ô 15 phút, hàm travel dùng chung ba nơi."""
import copy
from fractions import Fraction

import numpy as np
import pytest

from src import decoder
from src.decoder import evaluate_routes_detail, split, split_capacity_time
from src.improvements import dp_split as dps
from src.improvements.dp_split import objective_scales, route_cost_terms, split_dp
from src.instance import Instance, euclidean_matrix, load_config, load_instance
from src.speed import build_profile, emission_factor_at, theta_at, travel

CFG0 = load_config()
TABLE = CFG0["speed_model"]["theta_breakpoints"]["sunny"]


def td_cfg(table=None, bin_minutes=15):
    cfg = copy.deepcopy(CFG0)
    sm = cfg["speed_model"]
    sm.update(type="time_dependent", bin_minutes=bin_minutes)
    if table is not None:
        sm["theta_breakpoints"]["sunny"] = table
    return cfg


def td_case29(n=29, **kw):
    return load_instance("case29", n, td_cfg(**kw))


def rand_perm(rng, n):
    return rng.permutation(np.arange(1, n + 1)).tolist()


# ------------------------------------------------------------ 1. v(t) tại 5 mốc của bài Wang
@pytest.mark.parametrize("hour,v", [(6, 40.0), (8, 22.0), (12, 30.0), (18, 22.0), (22, 40.0)])
def test_v_at_wang_checkpoints(hour, v):
    assert (1 - theta_at(hour, TABLE)) * 40.0 == pytest.approx(v, abs=1e-9)


def test_theta_is_continuous_and_in_range():
    for h in (6, 8, 12, 18, 22):      # hai nhánh của bảng gặp nhau ở mốc, nên không nhảy
        assert theta_at(h - 1e-9, TABLE) == pytest.approx(theta_at(h, TABLE), abs=1e-7)
    assert all(0 <= theta_at(h / 10, TABLE) < 1 for h in range(0, 240))
    assert theta_at(3, TABLE) == 0 and theta_at(23.5, TABLE) == 0


def test_profile_uses_bin_midpoint():
    prof = build_profile(td_cfg(), "case29")
    assert prof.n_bins == 96
    # ô 7:45-8:00 có giữa ô 7.875 h: theta = 0.225 * 7.875 - 1.35 = 0.421875
    assert prof.speed_at(470) == pytest.approx(40 * (1 - 0.421875))
    assert prof.speed_at(465) == prof.speed_at(479.999)            # cùng một ô
    assert prof.speed_at(480) != prof.speed_at(479.999)            # sang ô sau
    assert prof.speed_at(470 + 1440) == prof.speed_at(470)         # ngày lặp lại


# ------------------------------------------------------------ 2. theta = 0 thì ra đúng mô hình hằng
def test_theta_zero_reproduces_constant_speed():
    zero = [[0, 24, 0.0, 0.0]]
    td = td_case29(table=zero)
    const = load_instance("case29", 29)
    rng = np.random.default_rng(0)
    for _ in range(10):
        perm = rand_perm(rng, 29)
        a, b = decoder.evaluate_detail(perm, td), decoder.evaluate_detail(perm, const)
        assert a["routes"] == b["routes"]              # cắt tuyến giống hệt
        # Không bit-exact: chặng vắt qua ô được cộng từng đoạn, sai khác cỡ 1e-13 phút
        assert np.allclose(a["arrival_times"][1:], b["arrival_times"][1:], rtol=1e-12, atol=1e-9)
        for k in ("f1", "f2", "f3"):
            assert a[k] == pytest.approx(b[k], rel=1e-11)


# ------------------------------------------------------------ 3. FIFO
def test_fifo_on_random_legs_and_departures():
    inst = td_case29()
    rng = np.random.default_rng(1)
    for _ in range(300):
        i, j = rng.choice(30, 2, replace=False)
        t0 = rng.uniform(0, 1700)                       # kể cả quá 24:00 (ngày lặp lại)
        times = np.sort(np.concatenate([[t0], t0 + rng.uniform(0, 90, 6)]))
        arr = [travel(i, j, t, inst)[0] for t in times]
        assert all(a >= t for a, t in zip(arr, times))
        assert all(b >= a - 1e-9 for a, b in zip(arr, arr[1:])), "xe rời muộn hơn mà đến sớm hơn"


def test_fifo_across_a_bin_boundary_tiny_steps():
    inst = td_case29()
    t = np.arange(479.0, 481.0, 0.01)
    arr = np.array([travel(1, 2, x, inst)[0] for x in t])
    assert np.all(np.diff(arr) >= -1e-12)


# ------------------------------------------------------------ 4. chặng vắt qua ranh giới ô, tính tay
def toy_two_nodes(km=5.0):
    """Kho (0, 0), một khách (3, 4): cách 5 km. Profile của case29 time_dependent."""
    coords = np.array([[0.0, 0.0], [3.0, 4.0]]) * (km / 5.0)
    cfg = td_cfg()
    params = {"cost": cfg["cost"], "speed_kmh": cfg["speed_kmh"], "emission": cfg["emission"],
              "satisfaction_time": "arrival", "split_rule": "capacity_time",
              "speed_profile": build_profile(cfg, "case29")}
    return Instance(name="toy", n=1, coords=coords, demand=np.array([0.0, 1.0]), service_time=np.zeros(2),
                    tw_expected=np.array([[0.0, 1e4], [0.0, 1e4]]), tw_specified=np.array([[0.0, 1e4]] * 2),
                    dist=euclidean_matrix(coords), capacity=400.0, fleet_size=None, depart_time=360.0,
                    params=params)


def phi_psi(v):
    """phi(v) * psi(v) / 1000 [kg/km], viết lại từ số trong config (psi dùng v**2, không phải v**3)."""
    return (110 + 0.000375 * v**3 + 8702 / v) * (1.27 + 0.0614 * v - 0.0011 * v**2 - 1.33235 / v) / 1000


def test_hand_computed_leg_crossing_bin_boundary():
    """Xe rời lúc 7:50 (phút 470), đi 5 km. Ô 7:45-8:00 = phút [465, 480), ô 8:00-8:15 = [480, 495).

    Ô 7:45-8:00: giữa ô = 7.875 h, theta = 0.225 * 7.875 - 1.35 = 0.421875, v1 = 40 * 0.578125 = 23.125 km/h.
    Ô 8:00-8:15: giữa ô = 8.125 h, theta = -0.05 * 8.125 + 0.85 = 0.44375,  v2 = 40 * 0.55625  = 22.25 km/h.
    Đoạn 1: từ 470 đến 480 là 10 phút ở 23.125 km/h = 23.125 * 10 / 60 = 3.854166... km (= 185/48).
    Còn lại 5 - 185/48 = 55/48 = 1.1458333... km ở 22.25 km/h: 55/48 / 22.25 * 60 = 3.0898876... phút.
    Giờ đến = 480 + 3.0898876... = 483.0898876... phút.
    Khí thải = phi(23.125)psi(23.125)/1000 * 185/48 + phi(22.25)psi(22.25)/1000 * 55/48.
    """
    inst = toy_two_nodes(5.0)
    assert inst.dist[0, 1] == 5.0
    km1, km2 = Fraction(185, 48), Fraction(55, 48)
    assert km1 + km2 == 5 and Fraction(231, 10) < 23.125 * 10 / 60 * 6    # 3.8541666 km
    arrive, kg, segs = travel(0, 1, 470.0, inst)
    exp_arrive = 480 + float(km2) / 22.25 * 60
    exp_kg = phi_psi(23.125) * float(km1) + phi_psi(22.25) * float(km2)
    assert arrive == pytest.approx(exp_arrive, abs=1e-9) and arrive == pytest.approx(483.0898876, abs=1e-6)
    assert kg == pytest.approx(exp_kg, rel=1e-12)
    assert len(segs) == 2
    (a0, a1, v1, k1), (b0, b1, v2, k2) = segs
    assert (a0, a1, b0) == (470.0, 480.0, 480.0) and b1 == pytest.approx(exp_arrive)
    assert v1 == pytest.approx(23.125) and v2 == pytest.approx(22.25)
    assert k1 == pytest.approx(float(km1)) and k2 == pytest.approx(float(km2)) and k1 + k2 == pytest.approx(5.0)


def test_leg_inside_one_bin_and_across_many_bins():
    inst = toy_two_nodes(1.0)
    arrive, kg, segs = travel(0, 1, 490.0, inst)                   # 8:10, 1 km trong một ô 8:00-8:15 (22.25 km/h)
    assert len(segs) == 1 and arrive == pytest.approx(490 + 1 / 22.25 * 60) and kg == pytest.approx(phi_psi(22.25))
    far = toy_two_nodes(40.0)                                      # 40 km ở ~22 km/h: nhiều ô liên tiếp
    arrive, kg, segs = travel(0, 1, 480.0, far)
    assert len(segs) > 4 and sum(s[3] for s in segs) == pytest.approx(40.0)
    assert all(abs(s[1] - n[0]) < 1e-12 for s, n in zip(segs, segs[1:]))     # đoạn nối liền nhau
    assert kg == pytest.approx(sum(phi_psi(s[2]) * s[3] for s in segs))
    assert travel(0, 0, 480.0, far)[0] == 480.0 and travel(0, 0, 480.0, far)[2] == ()   # chặng 0 km


# ------------------------------------------------------------ 5. hệ số phát thải
def test_emission_factors_match_readme_numbers():
    em = CFG0["emission"]
    assert emission_factor_at(40.0, em) == pytest.approx(679.44, abs=0.01)      # README: 679 g/km
    # README ghi 1033 g/km ở 22 km/h; công thức đã sửa của nhóm cho 1033.2 (làm tròn 1033), khớp
    assert emission_factor_at(22.0, em) == pytest.approx(1033.2, abs=0.1)
    assert round(emission_factor_at(22.0, em)) == 1033
    # psi dùng v**2: nếu dùng v**3 như bài in thì psi âm ở 40 km/h (README mục 3)
    assert emission_factor_at(40.0, em) == pytest.approx(phi_psi(40.0) * 1000)


# ------------------------------------------------------------ 6. ba nơi dùng cùng giờ đến
class Recorder:
    """Bọc travel trong một module, ghi lại (prev, c, t, kết quả)."""

    def __init__(self, monkeypatch, module):
        self.calls, real = [], module.travel
        monkeypatch.setattr(module, "travel", lambda i, j, t, inst: self._rec(real, i, j, t, inst))

    def _rec(self, real, i, j, t, inst):
        out = real(i, j, t, inst)
        self.calls.append((i, j, t, out[0]))
        return out


def test_split_capacity_time_uses_same_arrivals_as_evaluate(monkeypatch):
    inst = td_case29()
    rng = np.random.default_rng(2)
    for _ in range(25):
        perm = rand_perm(rng, 29)
        rec = Recorder(monkeypatch, decoder)
        routes = split_capacity_time(perm, inst)
        # giờ đến mà split dùng khi nhận khách c vào tuyến = lời gọi CUỐI CÙNG có đích c
        used = {j: a for _, j, _, a in rec.calls}
        monkeypatch.undo()
        arr = evaluate_routes_detail(routes, inst)["arrival_times"]
        for c in perm:
            assert used[c] == arr[c], f"khách {c}"


def test_dp_split_state_uses_same_arrivals_and_terms_as_evaluate():
    inst = td_case29()
    rng = np.random.default_rng(3)
    for _ in range(15):
        perm = rand_perm(rng, 29)
        routes = split(perm, inst)
        d = evaluate_routes_detail(routes, inst)
        t = np.sum([route_cost_terms(r, inst) for r in routes], axis=0)
        assert np.allclose(t, [d["f1"], d["f2"], 1 - d["f3"]], rtol=1e-9, atol=1e-9)
        # từng khách: trạng thái tuyến của dp_split đi cùng giờ đến với decoder
        for r in routes:
            st = dps._RouteState(inst)
            for c in r:
                st.append(c)
                prev_t = st.t
                assert prev_t == max(d["arrival_times"][c], inst.tw_expected[c, 0]) + inst.service_time[c]


def test_time_dependent_changes_f2_but_not_f1_fuel_or_km():
    """Chỉ vận tốc đổi: cùng bộ tuyến thì km, F1 nhiên liệu, F3 giữ nguyên; f2 và phạt giờ đến đổi."""
    td, const = td_case29(), load_instance("case29", 29)
    routes = split(rand_perm(np.random.default_rng(4), 29), const)
    a, b = evaluate_routes_detail(routes, td), evaluate_routes_detail(routes, const)
    assert a["total_km"] == b["total_km"] and a["F3"] == b["F3"] and a["F2"] == b["F2"]
    assert a["f2"] != pytest.approx(b["f2"], rel=1e-3)
    assert a["f2"] > b["f2"]                     # vận tốc <= 40 nên hệ số phát thải >= 679 g/km


# ------------------------------------------------------------ 7. dp_split vẫn tối ưu
def official_scalar(routes, inst, w, sc):
    """Chi phí vô hướng tính bằng decoder chính thức (không dùng _RouteState)."""
    d = evaluate_routes_detail(routes, inst)
    return float(np.dot(w, np.array([d["f1"], d["f2"], 1 - d["f3"]]) / sc))


def brute_force_official(perm, inst, w, sc):
    n, best = len(perm), float("inf")
    for mask in range(1 << (n - 1)):
        routes, cur = [], [perm[0]]
        for k in range(1, n):
            if mask >> (k - 1) & 1:
                routes.append(cur)
                cur = []
            cur.append(perm[k])
        routes.append(cur)
        if any(inst.demand[r].sum() > inst.capacity for r in routes):
            continue
        best = min(best, official_scalar(routes, inst, w, sc))
    return best


@pytest.mark.parametrize("n", [6, 7, 8])
def test_dp_equals_brute_force_time_dependent_case29(n):
    inst = td_case29(n)
    rng = np.random.default_rng(10 + n)
    sc = objective_scales(inst)
    for w in [np.array(x, float) for x in ([1, 0, 0], [0, 1, 0], [0, 0, 1])] + [rng.dirichlet([1, 1, 1])
                                                                              for _ in range(3)]:
        perm = rand_perm(rng, n)
        got = official_scalar(split_dp(perm, inst, w, sc), inst, w, sc)
        assert got == pytest.approx(brute_force_official(perm, inst, w, sc), rel=1e-9, abs=1e-9)


# ------------------------------------------------------------ cấu hình
def test_default_is_constant_and_solomon_needs_day_start():
    assert CFG0["speed_model"]["type"] == "constant"
    assert load_instance("case29", 29).params["speed_profile"].constant
    cfg = td_cfg()
    with pytest.raises(ValueError, match="day_start_hour"):
        load_instance("C102", 25, cfg)
    cfg["speed_model"]["day_start_hour"] = 6
    inst = load_instance("C102", 25, cfg)            # có mốc giờ thì chạy được; phút 0 = 6:00
    assert inst.params["speed_profile"].speed_at(0) == pytest.approx(38.875)    # ô 6:00-6:15, giữa ô 6.125 h: theta = 0.028125
    assert decoder.evaluate_detail(list(range(1, 26)), inst)["f1"] > 0


def test_bad_speed_model_configs():
    for bad in (dict(type="foo"), dict(bin_minutes=7), dict(bin_minutes=0), dict(weather="rain")):
        cfg = td_cfg()
        cfg["speed_model"].update(bad)
        with pytest.raises(ValueError):
            load_instance("case29", 29, cfg)
    with pytest.raises(ValueError, match="giờ 24"):
        load_instance("case29", 29, td_cfg(table=[[0, 12, 0.0, 0.0]]))


def test_model_keys_include_speed_model():
    from src.runner import MODEL_KEYS
    assert "speed_model" in MODEL_KEYS
