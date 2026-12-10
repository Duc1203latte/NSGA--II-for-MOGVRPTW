"""NSGA_II baseline cho MGVRPTW"""

from __future__ import annotations
import time
import numpy as np
from src.decoder import evaluate_detail
from src.instance import Instance
from src.improvements import diversity

CROSSOVERS = ("ox", "obx")
MUTATIONS = ("standard", "always")

def evaluate_population(pop: list[np.ndarray], inst: Instance, W: np.ndarray | None = None,
                        scales: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    '''Trả về F (N x 3, cả ba cực tiểu) và CV (N,) = số xe vượt giới hạn.
    W (N x 3) khác None chỉ khi dp_split bật: chấm từng cá thể bằng evaluate_dp với trọng số của nó.'''
    F = np.empty((len(pop), 3))
    CV = np.zeros(len(pop))
    for i, perm in enumerate(pop):
        if W is None:
            d = evaluate_detail(perm.tolist(), inst)
        else:  # --- TV4 dp_split
            from src.improvements.dp_split import evaluate_dp
            d = evaluate_dp(perm.tolist(), inst, W[i], scales)
        F[i], CV[i] = objective_row(d, inst)
    return F, CV

def objective_row(d: dict, inst: Instance) -> tuple[tuple[float, float, float], float]:
    '''(f1, f2, 1 - f3) và số xe vượt giới hạn của một kết quả decoder.'''
    cv = max(0, d["n_vehicles"] - inst.fleet_size) if inst.fleet_size is not None else 0.0
    return (d["f1"], d["f2"], 1.0 - d["f3"]), cv

def local_search_children(children: list[np.ndarray], ls, rng: np.random.Generator, inst: Instance,
                          W: np.ndarray | None, scales: np.ndarray | None
                          ) -> tuple[np.ndarray, np.ndarray, int]:
    '''--- TV2 local_search. Sửa children tại chỗ. Con đã qua LS dùng lại kết quả chấm chính xác
    LS trả về (cùng evaluator, cùng trọng số DP); con còn lại chấm như baseline.
    Trả F, CV và số lần gọi evaluator, tính cả các lần gọi bên trong LS.'''
    real0 = ls.counters.n_real_model_evals
    F, CV, todo = np.empty((len(children), 3)), np.zeros(len(children)), []
    for k, c in enumerate(children):
        perm, d = ls(c.tolist(), rng, None if W is None else {"dp_weights": W[k]})
        children[k] = np.array(perm, dtype=c.dtype)
        if d is None:
            todo.append(k)
        else:
            F[k], CV[k] = objective_row(d, inst)
    if todo:
        F[todo], CV[todo] = evaluate_population([children[k] for k in todo], inst,
                                                None if W is None else W[todo], scales)
    return F, CV, len(todo) + ls.counters.n_real_model_evals - real0

def route_ls_children(children: list[np.ndarray], hook, rng: np.random.Generator, inst: Instance,
                      W: np.ndarray | None, scales: np.ndarray | None
                      ) -> tuple[np.ndarray, np.ndarray, list, int]:
    """--- TV2 route_ls. Như local_search_children, nhưng con được cải thiện giữ bộ tuyến mới (R[k]) và
    được chấm bằng chính bộ tuyến đó. Trả F, CV, R (None = cắt tuyến bằng decoder) và số lần đánh giá
    (decode ban đầu + mọi ứng viên + lần chấm chính thức của bộ tuyến mới)."""
    cnt = hook.counters
    c0 = cnt.n_real_model_evals + cnt.n_ls_candidate_evals
    F, CV, R, todo = np.empty((len(children), 3)), np.zeros(len(children)), [None] * len(children), []
    for k, c in enumerate(children):
        perm, R[k], d = hook(c.tolist(), rng, None if W is None else {"dp_weights": W[k]})
        children[k] = np.array(perm, dtype=c.dtype)
        if d is None:
            todo.append(k)
        else:
            F[k], CV[k] = objective_row(d, inst)
    if todo:
        F[todo], CV[todo] = evaluate_population([children[k] for k in todo], inst,
                                                None if W is None else W[todo], scales)
    return F, CV, R, len(todo) + cnt.n_real_model_evals + cnt.n_ls_candidate_evals - c0

def final_route_ls(pop: list[np.ndarray], F: np.ndarray, CV: np.ndarray, W: np.ndarray | None,
                   R: list, front: np.ndarray, inst: Instance, hook, rng: np.random.Generator,
                   dp_params: dict | None) -> dict:
    """--- TV2 final_ls. Chạy local search trên bộ tuyến một lần cho mỗi lời giải của front cuối (sau polish
    nếu có), thêm các lời giải được cải thiện vào cuối, bỏ hàng trùng (F, CV) như polish, rồi lấy front mới.
    Bộ tuyến ban đầu: R[i] nếu có, DP với W[i] nếu lời giải do polish sinh ra, ngược lại decoder."""
    from src.improvements.route_ls import flatten
    dp_scales = None
    cnt = hook.counters
    c0 = cnt.n_real_model_evals + cnt.n_ls_candidate_evals
    new_pop, new_F, new_CV, new_R = [], [], [], []
    for i in front:
        perm = [int(x) for x in pop[i]]
        if R[i] is not None:
            routes = R[i]
        elif W is not None and not np.isnan(W[i]).all():
            from src.improvements.dp_split import evaluate_dp, objective_scales
            if dp_scales is None:
                dp_scales = objective_scales(inst, dp_params["g3_scale"])
            routes = evaluate_dp(perm, inst, W[i], dp_scales)["routes"]
            cnt.n_real_model_evals += 1
        else:
            routes = evaluate_detail(perm, inst)["routes"]
            cnt.n_real_model_evals += 1
        r = hook.improve(routes, rng)
        if r.accepted:
            new_pop.append(np.array(flatten(r.routes), dtype=np.asarray(pop[i]).dtype))
            row, cv = objective_row(r.detail, inst)
            new_F.append(row)
            new_CV.append(cv)
            new_R.append(r.routes)
    n_calls = cnt.n_real_model_evals + cnt.n_ls_candidate_evals - c0
    if not new_pop:
        return {"pop": pop, "F": F, "CV": CV, "W": W, "R": R, "front": front, "n_calls": n_calls}
    pool_pop, pool_R = list(pop) + new_pop, list(R) + new_R
    pool_F, pool_CV = np.vstack([F, np.array(new_F)]), np.concatenate([CV, new_CV])
    pool_W = None if W is None else np.vstack([W, np.full((len(new_pop), 3), np.nan)])
    _, uniq = np.unique(np.column_stack([pool_F, pool_CV]), axis=0, return_index=True)
    uniq.sort()
    F2, CV2 = pool_F[uniq], pool_CV[uniq]
    rank, _ = rank_and_crowding(F2, CV2)
    return {"pop": [pool_pop[i] for i in uniq], "F": F2, "CV": CV2,
            "W": None if pool_W is None else pool_W[uniq], "R": [pool_R[i] for i in uniq],
            "front": np.flatnonzero(rank == 0), "n_calls": n_calls}

#Sắp xếp không trội
def domination_matrix(F: np.ndarray, CV: np.ndarray) -> np.ndarray:
    no_worse = np.all(F[:, None, :] <= F[None, :, :], axis=2)
    better = np.any(F[:, None, :] < F[None, :, :], axis=2)
    pareto = no_worse & better
    cv_i, cv_j = CV[:, None], CV[None, :]
    return (cv_i < cv_j) | ((cv_i == cv_j) & pareto)

def non_dominated_sort(F: np.ndarray, CV: np.ndarray) -> np.ndarray:
    D = domination_matrix(F, CV)
    n_dominators = D.sum(axis=0)              # số cá thể trội mình
    rank = np.full(len(F), -1)
    current = np.flatnonzero(n_dominators == 0)
    r = 0
    while current.size > 0:
        rank[current] = r
        n_dominators = n_dominators - D[current].sum(axis=0)   # bỏ front vừa xếp ra
        current = np.flatnonzero((n_dominators == 0) & (rank == -1))
        r += 1
    return rank

def crowding_distance(F: np.ndarray) -> np.ndarray:
    m = len(F)
    if m <= 2:
        return np.full(m, np.inf)
    dist = np.zeros(m)
    for j in range(F.shape[1]):
        order = np.argsort(F[:, j], kind="stable")
        lo, hi = F[order[0], j], F[order[-1], j]
        dist[order[0]] = dist[order[-1]] = np.inf
        if hi > lo:
            dist[order[1:-1]] += (F[order[2:], j] - F[order[:-2], j]) / (hi - lo)
    return dist

def rank_and_crowding(F: np.ndarray, CV: np.ndarray,
                      div: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """div = improvements.diversity_params khi bật diversity: thay crowding bằng điểm thưa SDE/kNN"""
    rank = non_dominated_sort(F, CV)
    crowd = np.zeros(len(F))
    for r in np.unique(rank):
        idx = np.flatnonzero(rank == r)
        crowd[idx] = (crowding_distance(F[idx]) if div is None
                      else diversity.density_score(F[idx], div["density"], div["k"]))
    return rank, crowd

def split_duplicates(pop: list[np.ndarray], W: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Chia chỉ số quần thể thành bản gốc (lần đầu gặp) và bản sao (hoán vị đã gặp trước đó).
    W (mode periodic): cá thể có cờ dp (hàng W không NaN) trùng khi cùng hoán vị VÀ cùng trọng số, vì cùng hoán vị
    khác trọng số là lời giải khác; hàng NaN (split baseline) chỉ so hoán vị như cũ."""
    seen: set[bytes] = set()
    first, dup = [], []
    for i, perm in enumerate(pop):
        key = perm.tobytes()
        if W is not None and not np.isnan(W[i, 0]):
            key += W[i].tobytes()
        (dup if key in seen else first).append(i)
        seen.add(key)
    return np.array(first, dtype=int), np.array(dup, dtype=int)


def select_survivors(pop: list[np.ndarray], F: np.ndarray, CV: np.ndarray,
                     n_keep: int, eliminate_duplicates: bool, div: dict | None = None,
                     W: np.ndarray | None = None) -> np.ndarray:
    """Chọn n_keep cá thể sống sót. Nếu loại trùng: chỉ chọn trong các hoán vị khác nhau,
    bản sao chỉ dùng để lấp chỗ khi không đủ hoán vị khác nhau"""
    if not eliminate_duplicates:
        return environmental_selection(F, CV, n_keep, div)
    first, dup = split_duplicates(pop, W)
    if len(first) >= n_keep:
        return first[environmental_selection(F[first], CV[first], n_keep, div)]
    return np.concatenate([first, dup[: n_keep - len(first)]])

def environmental_selection(F: np.ndarray, CV: np.ndarray, n_keep: int,
                            div: dict | None = None) -> np.ndarray:
    if div is not None:   # TV3: cắt front cuối bằng cách bỏ dần cá thể đông nhất
        rank = non_dominated_sort(F, CV)
        chosen = np.empty(0, dtype=int)
        for r in np.unique(rank):
            idx = np.flatnonzero(rank == r)
            if len(chosen) + len(idx) > n_keep:
                idx = idx[diversity.truncate(F[idx], n_keep - len(chosen), div["density"], div["k"])]
            chosen = np.concatenate([chosen, idx])
            if len(chosen) == n_keep:
                break
        return chosen
    rank, crowd = rank_and_crowding(F, CV)
    chosen: list[int] = []
    for r in np.unique(rank):
        idx = np.flatnonzero(rank == r)
        if len(chosen) + len(idx) <= n_keep:
            chosen.extend(idx.tolist())
        else:
            order = idx[np.argsort(-crowd[idx], kind="stable")]
            chosen.extend(order[: n_keep - len(chosen)].tolist())
            break
    return np.array(chosen)

#Chọn lọc
def tournament(rank: np.ndarray, crowd: np.ndarray, k: int, rng: np.random.Generator) -> int:
    cand = rng.choice(len(rank), size=k, replace=False)
    best = cand[0]
    for c in cand[1:]:
        if rank[c] < rank[best] or (rank[c] == rank[best] and crowd[c] > crowd[best]):
            best = c
    return int(best)

#Lai ghép
def ox(p1: np.ndarray, p2: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    n = len(p1)
    a, b = np.sort(rng.choice(n, size=2, replace=False))
    child = np.empty(n, dtype=p1.dtype)
    child[a:b + 1] = p1[a:b + 1]
    kept = set(p1[a:b + 1].tolist())
    p2_from_b = np.concatenate([p2[b + 1:], p2[:b + 1]])
    fill = [g for g in p2_from_b if g not in kept]
    positions = list(range(b + 1, n)) + list(range(0, a))
    child[positions] = fill
    return child

def obx_with_mask(p1: np.ndarray, p2: np.ndarray, mask: np.ndarray) -> np.ndarray:
    selected = p1[mask]                         # gen được chọn, theo thứ tự trong p1
    child = p2.copy()
    holes = np.isin(p2, selected)               # vị trí của các gen đó trong p2
    child[holes] = selected
    return child

def obx(p1: np.ndarray, p2: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    return obx_with_mask(p1, p2, rng.random(len(p1)) < 0.5)

#Đột biến
def inversion(perm: np.ndarray, rng: np.random.Generator) -> None:
    a, b = np.sort(rng.choice(len(perm), size=2, replace=False))
    perm[a:b + 1] = perm[a:b + 1][::-1]

def swap(perm: np.ndarray, rng: np.random.Generator) -> None:
    a, b = rng.choice(len(perm), size=2, replace=False)
    perm[a], perm[b] = perm[b], perm[a]

def mutate(perm: np.ndarray, pm: float, mode: str, rng: np.random.Generator) -> None:
    if mode == "standard":
        if rng.random() < pm:
            (inversion if rng.random() < 0.5 else swap)(perm, rng)
    else:  # "always"
        (inversion if rng.random() < pm else swap)(perm, rng)

#Vòng lặp chính
def mutation_rate(inst: Instance, cfg: dict) -> float:
    pm = cfg["nsga2"]["pm"]
    return pm["case29"] if inst.name.startswith("case29") else pm["solomon"]

def make_offspring(pop: list[np.ndarray], rank: np.ndarray, crowd: np.ndarray,
                   cfg: dict, pm: float, rng: np.random.Generator,
                   W: np.ndarray | None = None, rate_fn=None,
                   child_W_out: list | None = None, inst: Instance | None = None) -> list[np.ndarray]:
    """W, rate_fn, child_W_out chỉ dùng khi bật cải tiến TV4; để mặc định thì đi đúng đường baseline.
    rate_fn(rank_p1, rank_p2) -> (pc, pm) cho mỗi cặp ghép (adaptive_rates).
    child_W_out: list nhận trọng số DP của từng con (cùng thứ tự với children).
    inst chỉ cần khi bật TV3 route_crossover (BCRC phải cắt tuyến)."""
    p = cfg["nsga2"]
    cross = ox if p["crossover"] == "ox" else obx
    imp = cfg.get("improvements", {})
    if imp.get("route_crossover", False):  # --- TV3 route_crossover: mỗi cặp dùng BCRC với xác suất p_route
        from src.improvements.route_crossover import bcrc
        p_route, base_cross = imp["route_crossover_params"]["p_route"], cross

        def cross(a, b, r):
            return bcrc(a, b, r, inst) if r.random() < p_route else base_cross(a, b, r)
    children: list[np.ndarray] = []
    while len(children) < len(pop):
        i1 = tournament(rank, crowd, p["tournament_size"], rng)
        i2 = tournament(rank, crowd, p["tournament_size"], rng)
        p1, p2 = pop[i1], pop[i2]
        pc_pair, pm_pair = p["pc"], pm
        if rate_fn is not None:  # --- TV4 adaptive_rates
            pc_pair, pm_pair = rate_fn(rank[i1], rank[i2])
        if rng.random() < pc_pair:
            c1, c2 = cross(p1, p2, rng), cross(p2, p1, rng)
        else:
            c1, c2 = p1.copy(), p2.copy()
        for c in (c1, c2):
            mutate(c, pm_pair, p["mutation"], rng)
            if child_W_out is not None:  # --- TV4 dp_split: trọng số con, sau đột biến, trước LS/chấm
                from src.improvements.dp_split import child_weights
                child_W_out.append(child_weights(rng, W[i1], W[i2],
                                                 cfg["improvements"]["dp_split_params"]))
            children.append(c)
    if child_W_out is not None:
        del child_W_out[len(pop):]
    return children[: len(pop)]

def polish_front(pop: list[np.ndarray], F: np.ndarray, CV: np.ndarray, inst: Instance,
                 dp_params: dict, W_pop: np.ndarray | None = None) -> dict:
    """--- TV4 dp_split polish. Chấm lại từng hoán vị của quần thể cuối bằng evaluate_dp với K vector
    trọng số cố định (lưới simplex tất định, không RNG), gộp với quần thể cuối (hàng baseline đứng trước),
    bỏ hàng trùng vector mục tiêu và CV, rồi lấy tập không trội. Dùng chung cho lúc chạy (mode=polish) và
    cho polish ngoại tuyến trên kết quả đã lưu (scripts/tv4_polish_offline.py).
    W_pop (mode periodic): trọng số của các cá thể đã mang cờ dp trong pop; None = mọi hàng là split baseline.
    Trả về pop, F, CV, W (NaN = chấm bằng split baseline), front, n_calls (số lời gọi evaluate_dp thêm)."""
    from src.improvements.dp_split import objective_scales, simplex_lattice
    scales = objective_scales(inst, dp_params["g3_scale"])
    lattice = simplex_lattice(dp_params["polish_k"])
    cand = [x for x in pop for _ in lattice]
    W_cand = np.tile(lattice, (len(pop), 1))
    F_c, CV_c = evaluate_population(cand, inst, W_cand, scales)
    pool_pop, pool_F, pool_CV = list(pop) + cand, np.vstack([F, F_c]), np.concatenate([CV, CV_c])
    pool_W = np.vstack([np.full((len(pop), 3), np.nan) if W_pop is None else W_pop, W_cand])
    _, uniq = np.unique(np.column_stack([pool_F, pool_CV]), axis=0, return_index=True)
    uniq.sort()
    new_pop, new_F, new_CV, new_W = [pool_pop[i] for i in uniq], pool_F[uniq], pool_CV[uniq], pool_W[uniq]
    rank, _ = rank_and_crowding(new_F, new_CV)
    return {"pop": new_pop, "F": new_F, "CV": new_CV, "W": new_W,
            "front": np.flatnonzero(rank == 0), "n_calls": len(cand), "idx": uniq}

def periodic_injection(pop: list[np.ndarray], idx: np.ndarray, F_pool: np.ndarray, CV_pool: np.ndarray,
                       inst: Instance, dp_params: dict, scales: np.ndarray) -> dict:
    """--- TV4 dp_split periodic. Cùng bước polish (K trọng số cố định, evaluate_dp, không RNG) nhưng chỉ cho
    các cá thể pop[idx]; trả các cá thể MỚI để thêm vào pool của thế hệ hiện tại. Mỗi cá thể mang hàng W của nó
    (cờ dp). Bỏ ứng viên có (F, CV) trùng hệt một hàng đã có trong pool (F_pool, CV_pool) hoặc trùng ứng viên
    đứng trước, như polish_front bỏ hàng trùng vector mục tiêu; chúng chỉ làm đầy quần thể bằng điểm giống nhau.
    n_calls đếm MỌI lần gọi evaluate_dp, kể cả ứng viên bị bỏ."""
    from src.improvements.dp_split import simplex_lattice
    lattice = simplex_lattice(dp_params["polish_k"])
    cand = [pop[i] for i in idx for _ in lattice]
    W_cand = np.tile(lattice, (len(idx), 1))
    F_c, CV_c = evaluate_population(cand, inst, W_cand, scales)
    seen = {r.tobytes() for r in np.column_stack([F_pool, CV_pool])}
    keep = []
    for j, r in enumerate(np.column_stack([F_c, CV_c])):
        if r.tobytes() not in seen:
            seen.add(r.tobytes())
            keep.append(j)
    return {"pop": [cand[j] for j in keep], "F": F_c[keep], "CV": CV_c[keep], "W": W_cand[keep],
            "n_calls": len(cand)}

PERIODIC_SCOPES = ("front1", "pop")

def check_config(cfg: dict) -> None:
    p = cfg["nsga2"]
    if p["crossover"] not in CROSSOVERS:
        raise ValueError(f"crossover = {p['crossover']!r}, chỉ nhận {CROSSOVERS}")
    if p["mutation"] not in MUTATIONS:
        raise ValueError(f"mutation = {p['mutation']!r}, chỉ nhận {MUTATIONS}")

def run(inst: Instance, cfg: dict, seed: int) -> dict:
    '''Chạy NSGA-II một lần'''
    t_start = time.perf_counter()
    check_config(cfg)
    p = cfg["nsga2"]
    n_pop, n_gen = p["n_pop"], p["n_gen"]
    pm = mutation_rate(inst, cfg)
    rng = np.random.default_rng(seed)
    imp = cfg.get("improvements", {})
    div = imp["diversity_params"] if imp.get("diversity") else None
    use_archive = div is not None and div["archive"]
    if div is not None:
        diversity.check_params(div)
    if imp.get("route_crossover", False):
        from src.improvements.route_crossover import check_params
        check_params(imp["route_crossover_params"])
    use_dp, use_adaptive = bool(imp.get("dp_split", False)), bool(imp.get("adaptive_rates", False))
    # --- TV4 dp_split có hai chế độ: every_eval (chấm mọi cá thể bằng DP) và polish (chỉ sau thế hệ cuối)
    use_polish = use_periodic = False
    if use_dp:
        dp_mode = imp["dp_split_params"].get("mode", "every_eval")
        if dp_mode not in ("every_eval", "polish", "periodic"):
            raise ValueError(f"dp_split_params.mode = {dp_mode!r}, chỉ nhận every_eval | polish | periodic")
        use_polish, use_dp = dp_mode in ("polish", "periodic"), dp_mode == "every_eval"   # polish: tiến hoá như baseline
        use_periodic = dp_mode == "periodic"
        if use_periodic:
            dpp = imp["dp_split_params"]
            if dpp["dp_period"] != int(dpp["dp_period"]) or int(dpp["dp_period"]) < 1:
                raise ValueError(f"dp_period = {dpp['dp_period']!r}, cần số nguyên >= 1")
            if dpp["dp_scope"] not in PERIODIC_SCOPES:
                raise ValueError(f"dp_scope = {dpp['dp_scope']!r}, chỉ nhận {PERIODIC_SCOPES}")
            if use_archive:   # archive không giữ trọng số DP, cá thể dp sẽ không còn tái chấm được
                raise ValueError("mode = periodic chưa hỗ trợ diversity_params.archive = true")

    init_sources = None
    if imp.get("init_smart", False):  # --- TV2 init_smart: nhóm random dùng đúng dòng sinh của baseline
        from src.improvements.tv2_hooks import smart_initial_population
        ids = np.arange(1, inst.n + 1)
        perms, init_sources = smart_initial_population(imp, inst, n_pop, rng,
                                                       lambda r: r.permutation(ids).tolist())
        pop = [np.array(x, dtype=ids.dtype) for x in perms]
    else:
        pop = [rng.permutation(np.arange(1, inst.n + 1)) for _ in range(n_pop)]
    # --- TV4 dp_split: trọng số khởi tạo, bốc SAU các hoán vị để dãy hoán vị giống baseline.
    # W song song với pop (N x 3): đi theo pop qua khởi tạo, con cái, merged và chỉ số keep.
    W = scales = None
    n_dp_calls = 0
    if use_dp:
        from src.improvements.dp_split import objective_scales, sample_weights
        dp_params = imp["dp_split_params"]
        W = np.array([sample_weights(rng, dp_params) for _ in range(n_pop)])
        scales = objective_scales(inst, dp_params["g3_scale"])   # một lần mỗi run
        n_dp_calls += n_pop
    # --- TV4 adaptive_rates: tham số và tracker, một lần mỗi run
    rate_log = []
    if use_adaptive:
        from src.improvements.adaptive import StagnationTracker, adaptive_rates, resolve_params
        ad_params = resolve_params(imp["adaptive_params"], p, case29=inst.name.startswith("case29"))
        tracker = StagnationTracker(ad_params["stagnation_gens"], ad_params["boost"])
    ls = None
    if imp.get("local_search", False):  # --- TV2 local_search: evaluator của LS = evaluator chấm con
        from src.improvements.tv2_hooks import LocalSearchHook

        def ls_eval(perm, meta):
            if use_dp:
                from src.improvements.dp_split import evaluate_dp
                return evaluate_dp(perm, inst, meta["dp_weights"], scales)
            return evaluate_detail(perm, inst)
        # DP (every_eval) được phép cắt lại tuyến; polish tiến hoá bằng split baseline nên vẫn kiểm drift
        ls = LocalSearchHook.from_config({**imp, "dp_split": use_dp}, inst, ls_eval,
                                         baseline_detail_fn=lambda q: evaluate_detail(q, inst))
    # --- TV2 route_ls / final_ls: local search trên bộ tuyến. Cá thể được cải thiện mang bộ tuyến riêng
    # R[i] (None = cắt tuyến bằng decoder), R đi theo pop như W. Cờ tắt thì R = None, không dựng gì.
    rls = R = None
    if imp.get("route_ls", False) or imp.get("final_ls", False):
        from src.improvements.tv2_hooks import RouteLSHook

        def child_decode(perm, meta):
            if use_dp:
                from src.improvements.dp_split import evaluate_dp
                return evaluate_dp(perm, inst, meta["dp_weights"], scales)
            return evaluate_detail(perm, inst)
        R = [None] * n_pop
        if imp.get("route_ls", False):
            if ls is not None:
                raise ValueError("local_search và route_ls không bật cùng lúc")
            if use_archive:
                raise ValueError("route_ls chưa hỗ trợ archive: archive không giữ bộ tuyến của cá thể")
            rls = RouteLSHook.from_config(imp["route_ls_params"], inst, child_decode,
                                            baseline_detail_fn=lambda q: evaluate_detail(q, inst))
    F, CV = evaluate_population(pop, inst, W, scales)
    n_evals = n_pop
    if use_periodic:   # W song song với pop; NaN = chấm bằng split baseline, hàng không NaN = cờ dp
        from src.improvements.dp_split import objective_scales
        scales = objective_scales(inst, imp["dp_split_params"]["g3_scale"])
        W = np.full((n_pop, 3), np.nan)
    history = []
    if use_archive:
        arc = diversity.update_archive([], np.empty((0, 3)), np.empty(0), pop, F, CV,
                                       div["archive_size"], div["density"], div["k"])

    for gen in range(n_gen):
        rank, crowd = rank_and_crowding(F, CV, div)
        history.append(arc[1].copy() if use_archive else F[rank == 0].copy())

        rate_fn, pcs, pms = None, [], []
        if use_adaptive:  # --- TV4 adaptive_rates: pc/pm theo hạng cha mẹ từng cặp
            front1_fraction = float(np.mean(rank == 0))
            boost = tracker.update(F[rank == 0])
            max_rank = int(rank.max())

            def rate_fn(rank_a, rank_b):
                pc_, pm_ = adaptive_rates(rank_a, rank_b, max_rank, ad_params, front1_fraction, boost)
                pcs.append(pc_)
                pms.append(pm_)
                return pc_, pm_

        child_W = [] if use_dp else None
        children = make_offspring(pop, rank, crowd, cfg, pm, rng, W, rate_fn, child_W, inst)
        W_child = np.array(child_W) if use_dp else None
        R_child = None
        if rls is not None:  # --- TV2 route_ls: sau đột biến và trọng số DP, trước khi chấm
            F_child, CV_child, R_child, n_child_evals = route_ls_children(children, rls, rng, inst,
                                                                          W_child, scales)
            n_evals += n_child_evals
        elif ls is None:
            F_child, CV_child = evaluate_population(children, inst, W_child, scales)
            n_evals += len(children)
        else:  # --- TV2 local_search: sau đột biến và trọng số DP, trước khi chấm
            F_child, CV_child, n_child_evals = local_search_children(children, ls, rng, inst,
                                                                     W_child, scales)
            n_evals += n_child_evals
        if use_archive:
            arc = diversity.update_archive(*arc, children, F_child, CV_child,
                                           div["archive_size"], div["density"], div["k"])
        if use_dp:
            n_dp_calls += len(children)
        if use_adaptive:
            rate_log.append({"front1_fraction": front1_fraction, "pc": pcs, "pm": pms})

        merged = pop + children
        F_all = np.vstack([F, F_child])
        CV_all = np.concatenate([CV, CV_child])
        W_all = None
        if use_periodic:   # --- TV4 periodic: con chấm baseline (W = NaN); mỗi N thế hệ thêm cá thể DP vào pool
            W_all = np.vstack([W, np.full((len(children), 3), np.nan)])
            dpp = imp["dp_split_params"]
            if (gen + 1) % int(dpp["dp_period"]) == 0:
                scope = np.flatnonzero(rank == 0) if dpp["dp_scope"] == "front1" else np.arange(len(pop))
                inj = periodic_injection(pop, scope, F_all, CV_all, inst, dpp, scales)
                merged = merged + inj["pop"]
                F_all, CV_all = np.vstack([F_all, inj["F"]]), np.concatenate([CV_all, inj["CV"]])
                W_all = np.vstack([W_all, inj["W"]])
                n_evals += inj["n_calls"]
                n_dp_calls += inj["n_calls"]
        # Loại trùng chỉ so byte của hoán vị: cùng hoán vị khác trọng số DP vẫn tính là trùng.
        keep = select_survivors(merged, F_all, CV_all, n_pop, p["eliminate_duplicates"], div, W_all)
        pop = [merged[i] for i in keep]
        F, CV = F_all[keep], CV_all[keep]
        if use_dp:  # --- TV4 dp_split: W đi theo keep, luôn thẳng hàng với pop
            W = np.vstack([W, W_child])[keep]
        elif use_periodic:
            W = W_all[keep]
        if R is not None:  # --- TV2: bộ tuyến riêng đi theo keep
            R_all = R + (R_child if R_child is not None else [None] * len(children))
            R_all += [None] * (len(merged) - len(R_all))   # cá thể DP do periodic chèn thêm: cắt tuyến bằng DP
            R = [R_all[i] for i in keep]

    rank, _ = rank_and_crowding(F, CV, div)
    if use_archive:   # TV3: kết quả cuối là archive, không phải front của quần thể cuối
        pop, F, CV = arc
        front = np.arange(len(pop))
        history.append(F.copy())
        if use_dp:    # archive không giữ trọng số DP, nên W không còn thẳng hàng với pop
            W = None
        if R is not None:  # chỉ final_ls tới được đây (route_ls + archive bị chặn), mọi R đều None
            R = [None] * len(pop)
    else:
        history.append(F[rank == 0].copy())
        front = np.flatnonzero(rank == 0)
    pre_polish = None
    if use_polish:  # --- TV4 dp_split polish: DP với K trọng số cố định cho từng hoán vị cuối, không RNG
        pre_polish = {"pop": [x.tolist() for x in pop], "F": F.copy(), "CV": CV.copy(), "front": front.copy()}
        if use_periodic:
            pre_polish["W"] = W.copy()
        pol = polish_front(pop, F, CV, inst, imp["dp_split_params"], W if use_periodic else None)
        pop, F, CV, W, front = pol["pop"], pol["F"], pol["CV"], pol["W"], pol["front"]
        n_evals += pol["n_calls"]
        n_dp_calls += pol["n_calls"]
        if R is not None:
            R_pool = R + [None] * pol["n_calls"]
            R = [R_pool[i] for i in pol["idx"]]
    fls = None
    if imp.get("final_ls", False):  # --- TV2 final_ls: local search một lần trên front cuối, như polish
        fls = RouteLSHook.from_config(imp["final_ls_params"], inst, lambda q, m: evaluate_detail(q, inst))
        fin = final_route_ls(pop, F, CV, W, R, front, inst, fls, rng, imp.get("dp_split_params"))
        pop, F, CV, W, R, front = fin["pop"], fin["F"], fin["CV"], fin["W"], fin["R"], fin["front"]
        n_evals += fin["n_calls"]
    return {
        "pop": [x.tolist() for x in pop],
        "F": F,                     # cực tiểu: (f1, f2, 1 - f3)
        "CV": CV,
        "front": front,             # chỉ số các cá thể ở front tốt nhất
        "history": history,         # front tốt nhất của từng thế hệ, n_gen + 1 phần tử
        "n_evals": n_evals,
        "seed": seed,
        "pm": pm,
        # --- TV4: thông tin thêm, không ảnh hưởng thuật toán
        "W": W,                     # trọng số DP (N x 3) thẳng hàng với pop; None khi dp_split tắt
        "n_dp_calls": n_dp_calls,
        "dp_mask": None if W is None else ~np.isnan(W[:, 0]),   # cờ dp: hàng W không NaN
        "rate_log": rate_log,       # mỗi thế hệ {"front1_fraction", "pc": [...], "pm": [...]}
        "feasible_frac_pop": float(np.mean(CV == 0)),     # tỉ lệ nghiệm không vượt đội xe
        "feasible_frac_front": float(np.mean(CV[front] == 0)),
        "wall_time_s": time.perf_counter() - t_start,
        "dp_mode": ("periodic" if use_periodic else "polish") if use_polish else ("every_eval" if use_dp else None),
        "pre_polish": pre_polish,   # polish: quần thể/F/CV/front trước khi polish (bằng baseline cùng seed)
        # --- TV2: thông tin thêm, không ảnh hưởng thuật toán
        "init_sources": init_sources,                       # nhãn nguồn quần thể đầu; None khi tắt
        "ls_counters": None if ls is None else {**ls.counters.as_dict(), "n_evals_total": n_evals},
        "R": R,                     # bộ tuyến riêng thẳng hàng với pop (None = cắt bằng decoder/DP); None khi tắt
        "route_ls_counters": None if rls is None else rls.counters.as_dict(),
        "final_ls_counters": None if fls is None else fls.counters.as_dict(),
    }
