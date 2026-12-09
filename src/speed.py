"""Vận tốc và khí thải trên một chặng: hàm `travel` là NƠI DUY NHẤT tính giờ đến và khí thải của một chặng.

Ba chỗ dùng nó: `decoder.evaluate_routes_detail`, `decoder.split_capacity_time` và `dp_split._RouteState`.

Hai mô hình (config `speed_model.type`):
  constant        : v = speed_kmh mọi lúc. Công thức giờ đến `t + d / v * 60` giữ nguyên từng phép tính như
                    trước khi có file này, nên kết quả trùng main từng bit.
  time_dependent  : v(t) = (1 - theta(t)) * base_kmh, theta(t) là hàm từng khúc của Wang et al. 2026
                    (Sustainability 18, 5319, Eq. 8), t là giờ thập phân trong ngày.

Bài Wang không nói chặng vắt qua hai khung theta thì tính giờ thế nào. Quy ước của nhóm (do ta đặt, không phải
của bài): chia ngày thành các ô `bin_minutes` phút; trong một ô vận tốc KHÔNG đổi và bằng v tại GIỮA ô; chặng đi
qua nhiều ô thì lái từng đoạn một. Hệ quả: giờ đến là hàm tăng (không giảm) theo giờ xuất phát (FIFO), vì tốc độ
luôn dương và quãng đường đi được theo thời gian là hàm tăng, tuyến tính từng khúc. Khí thải mỗi đoạn là
phi(v) * psi(v) * km / 1000 [kg], psi dùng v**2 (bản đã sửa, README mục 3), không phải v**3 của bài.

Đơn vị thời gian: phút kể từ mốc của instance. case29 là phút kể từ nửa đêm (rời kho 6:00 = 360). Solomon không có
giờ trong ngày, nên cần `speed_model.day_start_hour` (phút 0 ứng với mấy giờ). Quá 24:00 thì ngày lặp lại.
"""

from __future__ import annotations

import math

MINUTES_PER_HOUR = 60.0
MINUTES_PER_DAY = 1440.0
SPEED_TYPES = ("constant", "time_dependent")
DEPART_RULES = ("fixed", "latest_feasible")


def emission_factor_at(v: float, emission: dict) -> float:
    """phi(v) * psi(v) [g/km] của công thức MEET đã sửa (d2 đi với v**2). v tính km/h."""
    p, q = emission["phi"], emission["psi"]
    phi = p["c0"] + p["c1"] * v**3 + p["c2"] / v
    psi = q["d0"] + q["d1"] * v + q["d2"] * v**2 + q["d3"] / v
    return phi * psi


def theta_at(t_hour: float, table: list) -> float:
    """theta(t) từng khúc: mỗi dòng của bảng là [từ_giờ, đến_giờ, a, b], theta = a * t + b trên [từ, đến)."""
    t_hour = t_hour % 24.0
    for lo, hi, a, b in table:
        if lo <= t_hour < hi:
            return a * t_hour + b
    raise ValueError(f"bảng theta không phủ giờ {t_hour}")


def check_theta_table(table: list) -> None:
    edge = 0.0
    for row in table:
        if len(row) != 4:
            raise ValueError(f"mỗi dòng bảng theta cần [từ_giờ, đến_giờ, a, b], nhận {row!r}")
        lo, hi, _, _ = row
        if lo != edge or hi <= lo:
            raise ValueError(f"bảng theta phải phủ [0, 24) liên tiếp, không hở không chồng: lỗi ở {row!r}")
        edge = hi
    if edge != 24.0:
        raise ValueError(f"bảng theta phải kết thúc ở giờ 24, nhận {edge}")


class SpeedProfile:
    """Vận tốc đã dựng sẵn cho một instance. constant=True: chỉ dùng v và kg_per_km."""
    __slots__ = ("constant", "v", "kg_per_km", "bin_min", "offset_min", "v_bin", "kg_bin", "n_bins",
                 "depart_rule")

    def __init__(self, constant, v, kg_per_km, bin_min=0.0, offset_min=0.0, v_bin=(), kg_bin=(),
                 depart_rule="fixed"):
        self.constant, self.v, self.kg_per_km = constant, v, kg_per_km
        self.depart_rule = depart_rule
        self.bin_min, self.offset_min = bin_min, offset_min
        self.v_bin, self.kg_bin, self.n_bins = tuple(v_bin), tuple(kg_bin), len(v_bin)

    def __eq__(self, other):   # so theo giá trị, để deepcopy(instance) == instance
        return isinstance(other, SpeedProfile) and all(getattr(self, k) == getattr(other, k) for k in self.__slots__)

    __hash__ = None

    def speed_at(self, t_min: float) -> float:
        """Vận tốc (km/h) trong ô chứa thời điểm t_min (phút kể từ mốc instance)."""
        if self.constant:
            return self.v
        return self.v_bin[int((t_min + self.offset_min) // self.bin_min) % self.n_bins]


def constant_profile(speed_kmh: float, emission: dict) -> SpeedProfile:
    return SpeedProfile(True, speed_kmh, emission_factor_at(speed_kmh, emission) / emission["grams_per_kg"])


def build_profile(cfg: dict, kind: str) -> SpeedProfile:
    """Dựng profile từ config. kind = 'solomon' | 'case29' (để xử lý mốc giờ của phút 0)."""
    sm = cfg.get("speed_model") or {"type": "constant"}
    typ = sm["type"]
    if typ not in SPEED_TYPES:
        raise ValueError(f"speed_model.type = {typ!r}, chỉ nhận {SPEED_TYPES}")
    emission = cfg["emission"]
    if typ == "constant":
        if sm.get("depart_rule", "fixed") != "fixed":
            raise ValueError("speed_model.depart_rule = latest_feasible chỉ dùng với type = time_dependent")
        return constant_profile(cfg["speed_kmh"], emission)

    rule = sm.get("depart_rule", "fixed")
    if rule not in DEPART_RULES:
        raise ValueError(f"speed_model.depart_rule = {rule!r}, chỉ nhận {DEPART_RULES}")
    bin_min = float(sm["bin_minutes"])
    n_bins = MINUTES_PER_DAY / bin_min if bin_min > 0 else 0
    if bin_min <= 0 or n_bins != int(n_bins):
        raise ValueError(f"speed_model.bin_minutes = {sm['bin_minutes']!r}: cần số dương chia hết 1440")
    if kind == "case29":
        offset = 0.0                     # giờ trong CSV là giờ thật, phút 0 = nửa đêm
    else:
        start = sm.get("day_start_hour")
        if start is None:
            raise ValueError("speed_model.type = time_dependent trên Solomon cần speed_model.day_start_hour "
                             "(phút 0 của instance ứng với mấy giờ trong ngày); hiện là null. "
                             "Solomon chưa được chọn mốc, hãy chạy case29 hoặc đặt day_start_hour.")
        offset = float(start) * MINUTES_PER_HOUR
    weather = sm["weather"]
    tables = sm["theta_breakpoints"]
    if weather not in tables:
        raise ValueError(f"speed_model.weather = {weather!r} không có trong theta_breakpoints {list(tables)}")
    table = tables[weather]
    check_theta_table(table)
    base = float(sm["base_kmh"])
    v_bin, kg_bin = [], []
    for k in range(int(n_bins)):
        mid_h = (k + 0.5) * bin_min / MINUTES_PER_HOUR          # v tại GIỮA ô, tính theo giờ trong ngày
        v = (1.0 - theta_at(mid_h, table)) * base
        if v <= 0:
            raise ValueError(f"vận tốc không dương ({v}) ở ô {k}: theta phải < 1")
        v_bin.append(v)
        kg_bin.append(emission_factor_at(v, emission) / emission["grams_per_kg"])
    return SpeedProfile(False, base, emission_factor_at(base, emission) / emission["grams_per_kg"],
                        bin_min, offset, v_bin, kg_bin, rule)


def profile_of(params: dict) -> SpeedProfile:
    """Profile của instance. Instance dựng tay (test) không có khoá này thì tạo mô hình hằng từ speed_kmh."""
    prof = params.get("speed_profile")
    if prof is None:
        prof = params["speed_profile"] = constant_profile(params["speed_kmh"], params["emission"])
    return prof


def travel(i: int, j: int, depart_min: float, inst) -> tuple[float, float, tuple]:
    """Đi từ i sang j, rời i lúc depart_min. Trả (giờ đến [phút], khí thải [kg], các đoạn).
    Mỗi đoạn là (từ_phút, đến_phút, v_km/h, km); chặng dài 0 km thì không có đoạn nào.

    Chỉ nhìn tới trước (giờ đến chỉ phụ thuộc giờ xuất phát), nên mọi lời gọi cộng dồn được theo tuyến
    trong O(1) mỗi bước; dp_split dựa vào đó để vẫn chính xác."""
    prof = profile_of(inst.params)
    d = inst.dist[i, j]
    if prof.constant:
        v = inst.params["speed_kmh"]
        arrive = depart_min + d / v * MINUTES_PER_HOUR       # đúng biểu thức cũ, để trùng main từng bit
        return arrive, prof.kg_per_km * d, (((depart_min, arrive, v, float(d)),) if d > 0 else ())

    segs, kg, t, rem = [], 0.0, depart_min, float(d)
    k = int((t + prof.offset_min) // prof.bin_min)            # chỉ số ô; sau đó tăng từng ô, không tính lại
    while rem > 0.0:
        v = prof.v_bin[k % prof.n_bins]
        bin_end = (k + 1) * prof.bin_min - prof.offset_min
        reach = v * (bin_end - t) / MINUTES_PER_HOUR          # km đi được tới hết ô
        if reach >= rem:
            t_next, km = t + rem / v * MINUTES_PER_HOUR, rem
        else:
            t_next, km = bin_end, reach
        segs.append((t, t_next, v, km))
        kg += prof.kg_bin[k % prof.n_bins] * km
        rem -= km
        t = t_next
        k += 1
    return t, kg, tuple(segs)


def latest_departure(i: int, j: int, arrive_target: float, inst) -> float:
    """Giờ rời i muộn nhất để chặng i -> j đến j không muộn hơn arrive_target (đi ngược qua các ô, đối xứng với
    travel). Giờ đến là hàm tăng chặt theo giờ rời (vận tốc > 0), nên nghiệm duy nhất và travel(i, j, kết quả)
    cho đúng arrive_target (sai số làm tròn cỡ 1e-12 phút). Chỉ dùng cho time_dependent."""
    prof = profile_of(inst.params)
    t, rem = float(arrive_target), float(inst.dist[i, j])
    k = math.ceil((t + prof.offset_min) / prof.bin_min) - 1        # ô chứa khoảng ngay TRƯỚC t
    while rem > 0.0:
        v = prof.v_bin[k % prof.n_bins]
        bin_start = k * prof.bin_min - prof.offset_min
        reach = v * (t - bin_start) / MINUTES_PER_HOUR
        if reach >= rem:
            return t - rem / v * MINUTES_PER_HOUR
        rem -= reach
        t = bin_start
        k -= 1
    return t


def route_start(first: int, inst) -> float:
    """Giờ xe rời kho của một tuyến có khách đầu là `first`.
    fixed           : inst.depart_time (hành vi cũ, trùng main từng bit).
    latest_feasible : muộn nhất sao cho đến `first` không sau ETa (đầu khung kỳ vọng), nhưng không bao giờ sớm
                      hơn inst.depart_time; nếu rời đúng depart_time đã đến sau ETa thì rời lúc depart_time.
    Chỉ phụ thuộc khách đầu của tuyến, nên các số hạng của tuyến vẫn độc lập và cộng được (dp_split vẫn chính xác)."""
    prof = profile_of(inst.params)
    if prof.depart_rule == "fixed":
        return inst.depart_time
    return max(inst.depart_time, latest_departure(0, first, inst.tw_expected[first, 0], inst))
