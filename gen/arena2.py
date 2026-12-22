"""Map scaffold (2026-12-16 map redesign, user request: "맵 디자인이 너무 비슷비슷해. 맵을 완전히 새로 짜고, 중복되는
디자인이 없게 전부 다른 디자인+구성+기믹으로").

Every small (64), medium (128) and large (256) map has its own compose function (mapreg.COMPOSE[key], written in
maps_small*.py / maps_medium*.py / maps_large.py) that draws the whole map on a mapkit.Kit. This file holds the map
list (k order: build.map_sources walks these lists in the old slots, so map numbers stay) and does what every map
needs: spawns, bomb sites, conquest points, drop spots, gimmicks (gimmicks.pick / place_more), void holes (pits),
lights and checks. The meta it returns is the same as the old generators' (maps.map_data_fn / maps_more.data_fn).
"""
import numpy as np

import mapkit
from mapreg import COMPOSE
import maps
from maps import walk_mask, reach, pick_caps, add_lights

H = 32

# key, ko, en, (biome, time, weather), short description ko / en (map picker tooltip)
SMALL_A = [   # k 19-25 (old QUICK)
    ("scrapyard", "고철 처리장", "Scrap Yard", ("plains", 10000, "clear"), "폐차 더미 · 압축기 · 크레인", "Car wrecks · crusher · crane"),
    ("garage", "지하 주차장", "Underground Garage", ("plains", 6000, "clear"), "낮은 천장 · 경사로 · 주차된 차", "Low ceiling · ramps · parked cars"),
    ("colosseum", "투기장", "Colosseum", ("desert", 5000, "clear"), "원형 투기장 · 관중석 · 철창 문", "Round arena · stands · iron gates"),
    ("windmill", "풍차 농장", "Windmill Farm", ("meadow", 1000, "clear"), "밀밭 · 헛간 · 풍차", "Wheat fields · barn · windmill"),
    ("aquarium", "수족관", "Aquarium", ("warm_ocean", 6000, "clear"), "유리 수조 · 수중 터널 · 산호", "Glass tanks · underwater tunnel · coral"),
    ("quarry", "채석장", "Stone Quarry", ("windswept_hills", 9000, "clear"), "계단식 채굴장 · 크레인 · 갱도", "Stepped pit · crane · mine shafts"),
    ("frost", "얼음 낚시터", "Ice Fishing Camp", ("snowy_plains", 3000, "rain"), "얼어붙은 호수 · 낚시 오두막", "Frozen lake · fishing huts"),
]
SMALL_B = [   # k 29-33 (old QUICK2)
    ("maze", "생울타리 미로", "Hedge Maze", ("flower_forest", 6000, "clear"), "미로 · 가운데 분수", "Maze · fountain in the middle"),
    ("skybridge", "하늘 다리", "Sky Bridges", ("plains", 23500, "clear"), "공중 섬 · 다리 · 낙사", "Floating islands · bridges · deadly drops"),
    ("trench", "참호 전선", "Trench Line", ("plains", 11000, "rain"), "참호 · 무인지대 · 철조망", "Trenches · no man's land · barbed wire"),
    ("rooftop", "옥상 결투", "Rooftop Duel", ("plains", 13500, "clear"), "옥상 · 건물 사이 낙사 · 판자 다리", "Rooftops · deadly gaps · plank bridges"),
    ("treehouse", "나무 위 마을", "Treetop Village", ("jungle", 6000, "rain"), "거대한 나무 · 흔들다리 · 사다리", "Giant trees · rope bridges · ladders"),
]
SMALL_C = [   # k 36-39 (old QUICK3)
    ("funpark", "놀이공원", "Fun Park", ("plains", 13000, "clear"), "회전목마 · 관람차 · 노점", "Carousel · Ferris wheel · stalls"),
    ("library", "대도서관", "Grand Library", ("plains", 6000, "clear"), "책장 통로 · 2층 회랑", "Bookshelf aisles · upper gallery"),
    ("bamboo", "대나무 정원", "Bamboo Garden", ("bamboo_jungle", 4000, "clear"), "대나무 숲 · 신사 · 연못", "Bamboo forest · shrine · pond"),
    ("market", "야시장", "Night Market", ("plains", 18000, "clear"), "노점 골목 · 천막 · 등불", "Stall alleys · awnings · lanterns"),
]
MED_A = [     # k 1-18 (old THEMES)
    ("dune", "사막 성채", "Dune Citadel", ("desert", 6000, "clear"), "성벽 · 안뜰 · 망루", "Walls · courtyards · watchtowers"),
    ("reactor", "원자로 9호", "Reactor Nine", ("plains", 1000, "rain"), "냉각탑 · 터빈 홀", "Cooling towers · turbine hall"),
    ("canal", "운하 도시", "Canal City", ("plains", 12300, "clear"), "운하 · 아치 다리 · 광장", "Canals · arched bridges · squares"),
    ("dam", "수력 댐", "Hydro Dam", ("river", 7000, "clear"), "댐 벽 · 방수로 · 발전소", "Dam wall · spillway · power house"),
    ("vault", "금고 지구", "Vaultline", ("plains", 6000, "clear"), "은행 · 대형 금고 · 기둥 홀", "Bank · giant vault · pillar hall"),
    ("glasshouse", "온실 단지", "Glasshouse", ("flower_forest", 4000, "clear"), "유리 돔 · 화단 · 분수", "Glass domes · flower beds · fountain"),
    ("forge", "제철소", "Forge Works", ("plains", 14000, "thunder"), "용광로 · 굴뚝 · 철골 통로", "Blast furnaces · chimneys · catwalks"),
    ("skiresort", "스키 리조트", "Ski Resort", ("snowy_slopes", 9000, "rain"), "슬로프 · 산장 · 리프트", "Slopes · lodge · ski lift"),
    ("casino", "카지노", "Lucky Casino", ("plains", 20000, "clear"), "슬롯 · 카드 테이블 · 네온", "Slots · card tables · neon"),
    ("jungle", "정글 사원", "Jungle Temple", ("jungle", 2000, "rain"), "계단 피라미드 · 덩굴 · 폐허", "Step pyramid · vines · ruins"),
    ("neon", "네온 골목", "Neon Alley", ("plains", 18000, "rain"), "좁은 골목 · 간판 · 육교", "Narrow alleys · signs · footbridges"),
    ("canyon", "협곡 철도", "Canyon Rail", ("badlands", 11500, "clear"), "협곡 · 철교 · 열차", "Canyon · rail bridge · train"),
    ("sakura", "벚꽃 정원", "Sakura Court", ("cherry_grove", 23800, "clear"), "연못 · 탑 · 돌다리", "Pond · pagoda · stone bridges"),
    ("construct", "건설 현장", "Construction Site", ("plains", 8000, "clear"), "철골 · 비계 · 타워 크레인", "Steel frames · scaffolding · tower crane"),
    ("metro", "지하철 환승역", "Metro Junction", ("plains", 16000, "clear"), "승강장 · 선로 · 지하도", "Platforms · tracks · underpass"),
    ("launch", "우주 발사장", "Launch Site", ("beach", 4000, "clear"), "로켓 · 발사대 · 벙커", "Rocket · launch pad · bunkers"),
    ("western", "서부 마을", "Frontier Town", ("wooded_badlands", 7000, "clear"), "큰길 · 술집 · 급수탑", "Main street · saloon · water tower"),
    ("bay", "난파선 만", "Shipwreck Bay", ("beach", 22500, "thunder"), "해변 · 난파선 · 등대", "Beach · shipwrecks · lighthouse"),
]
MED_B = [     # k 40-43 (old MED2)
    ("oilrig", "해상 시추선", "Oil Rig", ("deep_ocean", 12500, "rain"), "갑판 · 파이프 · 바다로 낙사", "Decks · pipes · drops to the sea"),
    ("monastery", "산중 수도원", "Mountain Monastery", ("taiga", 5000, "clear"), "회랑 · 종탑 · 계단 정원", "Cloister · bell tower · terraced garden"),
    ("safari", "사파리 캠프", "Safari Camp", ("savanna", 8000, "clear"), "천막 · 물웅덩이 · 바위 언덕", "Tents · water hole · rocky hills"),
    ("cathedral", "대성당 광장", "Cathedral Square", ("plains", 11000, "clear"), "신랑 · 종탑 · 광장", "Nave · bell tower · square"),
]
LARGE = [     # k 44-51
    ("megacity", "메가시티", "Megacity", ("plains", 14500, "clear"), "고층 빌딩 · 고가 도로", "High-rises · elevated road"),
    ("railyard", "대륙 조차장", "Continental Railyard", ("plains", 7000, "rain"), "선로 · 화물칸 · 기관차 차고", "Tracks · freight cars · engine shed"),
    ("crater", "운석 충돌구", "Meteor Crater", ("desert", 13000, "clear"), "충돌구 · 연구 기지 · 운석", "Crater · research base · meteorite"),
    ("harbor", "대형 항만", "Grand Harbor", ("beach", 1000, "clear"), "부두 · 컨테이너 · 화물선", "Piers · containers · cargo ship"),
    ("campus", "대학 캠퍼스", "University Campus", ("forest", 9000, "clear"), "강의동 · 운동장 · 시계탑", "Lecture halls · field · clock tower"),
    ("hillside", "언덕 마을", "Hillside Village", ("meadow", 3000, "clear"), "계단식 언덕 · 골목 · 풍차", "Terraced hill · alleys · windmill"),
    ("airbase", "공군 기지", "Air Base", ("plains", 12000, "clear"), "활주로 · 격납고 · 관제탑", "Runway · hangars · control tower"),
    ("ancient", "고대 도시", "Ancient City", ("deep_dark", 18000, "clear"), "거대 석상 · 다리 · 스컬크", "Giant statue · bridges · sculk"),
]
# 2026-12-24 (user request "돌파전(폭파전) / 섬멸전 전용 2~3층 맵 ... 전략용 중형 맵"): tactical medium maps, k after the
# huge maps (appended), map kind "m" with meta tac=1 - only 돌파전 · 스킬 돌파전 · 섬멸전 (#maprand 5), never in the
# medium random pool / pickers (maps_tactical.py)
TAC = [
    ("cityannex", "시청 별관", "City Hall Annex", ("plains", 6000, "clear"), "3층 + 지하 기록 보관실 · 광장 분수 · 옥상 해치", "3 floors + basement archive · plaza fountain · roof hatch"),
    ("broadcast", "방송국", "Broadcast Station", ("plains", 13000, "clear"), "3층 유리 건물 · 옥상 안테나 · 비계로 옥상", "3-floor glass block · roof antenna · scaffold to the roof"),
    ("museum", "미술관", "Art Museum", ("forest", 6000, "clear"), "2층 + 지하 수장고 · 가운데 아트리움 · 조각 정원", "2 floors + storage vault · central atrium · sculpture garden"),
    ("yachtclub", "요트 클럽", "Yacht Club", ("beach", 11000, "clear"), "2층 클럽하우스 · 바깥 데크 · 부두와 보트", "2-floor clubhouse · outside deck · piers and boats"),
    ("winery", "와이너리 저택", "Winery Manor", ("meadow", 12500, "clear"), "2층 + 와인 저장고 · 포도밭 · 압착 창고", "2 floors + wine cellar · vineyard · press shed"),
]
TAC_EV = {"cityannex": 10, "broadcast": 13, "museum": 9, "yachtclub": 15, "winery": 8}
ALL = SMALL_A + SMALL_B + SMALL_C + MED_A + MED_B + LARGE + TAC
_keys = [d[0] for d in ALL]
assert len(_keys) == len(set(_keys))

# origins (same as before)
QX, QZ, QS = 500, 1000, 64
MX, MZ, MS = maps.AX, maps.AZ, maps.MS
LX, LZ, LS = maps.LX, maps.LZ, maps.LS


MODULES = ("maps_small", "maps_small2", "maps_medium", "maps_medium2", "maps_medium3", "maps_large", "maps_tactical")
LOAD_ERRORS = {}


def _load():
    """Import the compose modules (each registers its maps). One broken module does not stop the others."""
    import importlib
    import traceback
    for m in MODULES:
        if m in LOAD_ERRORS or m in __import__("sys").modules:
            continue
        try:
            importlib.import_module(m)
        except Exception:          # noqa: BLE001
            LOAD_ERRORS[m] = traceback.format_exc()


def _rects(mask):
    """Cover a boolean (x, z) mask with rectangles (x1, z1, x2, z2), greedy."""
    m = mask.copy()
    out = []
    sx, sz = m.shape
    for x in range(sx):
        z = 0
        while z < sz:
            if not m[x, z]:
                z += 1
                continue
            z2 = z
            while z2 + 1 < sz and m[x, z2 + 1]:
                z2 += 1
            x2 = x
            while x2 + 1 < sx and m[x2 + 1, z:z2 + 1].all():
                x2 += 1
            m[x:x2 + 1, z:z2 + 1] = False
            out.append((x, z, x2, z2))
            z = z2 + 1
    return out


def design_check(k, key):
    """Rules a compose function must keep (also run by mapcheck.py)."""
    names = [n.split(":")[1] for n, _ in k.g.pal]
    present = set(np.unique(k.a))
    bad = [n for i, n in enumerate(names) if i in present and (n in mapkit.GIMMICK_BLOCKS or n in mapkit.RESERVED)]
    if bad:
        raise ValueError(f"{key}: the design uses gimmick / reserved blocks {sorted(set(bad))}")


class Scaffold:
    def __init__(self, k, key, size):
        self.k, self.key, self.S = k, key, size
        self.g, self.a, self.r = k.g, k.a, k.r

    def clear_spot(self, x, z):
        a = self.a
        return 0 < x < self.S - 1 and 0 < z < self.S - 1 and a[x, 0, z] != 0 and not a[x, 1:3, z].any() and reach(self.g, x, z)

    def open3(self, x, z):
        return self.clear_spot(x, z) and not self.a[x - 1:x + 2, 1:3, z - 1:z + 2].any()

    def pick(self, n, xr, zr, dmin, tries=8000, strict=True):
        pts = []
        for _ in range(tries):
            if len(pts) >= n:
                break
            x, z = self.r.randint(*xr), self.r.randint(*zr)
            ok = self.open3(x, z) if strict else self.clear_spot(x, z)
            if ok and all((x - a) ** 2 + (z - b) ** 2 >= dmin * dmin for a, b in pts):
                pts.append((x, z))
        return pts

    def pick_n(self, n, need, xr, zr, dmins):
        """Try decreasing spacings until at least `need` points."""
        best = []
        for d in dmins:
            for strict in (True, False):
                pts = self.pick(n, xr, zr, d, strict=strict)
                if len(pts) > len(best):
                    best = pts
                if len(best) >= n:
                    return best
        if len(best) < need:
            raise ValueError(f"{self.key}: only {len(best)} spawn points in x {xr} z {zr} (need {need})")
        return best

    def open_score(self, x, z, r):
        a = self.a
        x1, x2, z1, z2 = max(x - r, 1), min(x + r, self.S - 2), max(z - r, 1), min(z + r, self.S - 2)
        floor = a[x1:x2 + 1, 0, z1:z2 + 1] != 0
        free = ~a[x1:x2 + 1, 1:3, z1:z2 + 1].any(axis=1)
        return float((floor & free).mean())

    def auto_site(self, xr, zr):
        best, bs = None, -1
        for _ in range(2500):
            x, z = self.r.randint(*xr), self.r.randint(*zr)
            if not self.open3(x, z):
                continue
            s = self.open_score(x, z, 5)
            if s > bs:
                best, bs = (x, z), s
        if best is None or bs < 0.45:
            raise ValueError(f"{self.key}: no open bomb site in x {xr} z {zr} (best {bs:.2f})")
        return best

    def paint_site(self, x, z, letter, accent):
        a, g = self.a, self.g
        acc = g.b(accent)
        L = {"a": ["01110", "10001", "11111", "10001", "10001"], "b": ["11110", "10001", "11110", "10001", "11110"]}[letter]

        def ok(px, pz):
            if not (0 < px < self.S - 1 and 0 < pz < self.S - 1):
                return False
            nm = g.pal[a[px, 0, pz]][0]
            return a[px, 0, pz] != 0 and nm != "minecraft:water" and not a[px, 1, pz]
        for px in range(x - 7, x + 8):
            for pz in range(z - 7, z + 8):
                d2 = (px - x) ** 2 + (pz - z) ** 2
                if 36 <= d2 <= 50 and ok(px, pz):
                    a[px, 0, pz] = acc
        for r_, row in enumerate(L):
            for c_, ch in enumerate(row):
                if ch == "1" and ok(x - 2 + c_, z - 2 + r_):
                    a[x - 2 + c_, 0, z - 2 + r_] = acc


def _finish(sc, meta, avoid, n_walls, n_barrels, n_pads, avoid_r=()):
    """avoid: (x, z) spots gimmicks keep away from; avoid_r: (x, z, radius) for the terrain gimmicks (bomb sites)."""
    import gimmicks
    k, g, S, key = sc.k, sc.g, sc.S, sc.key
    meta["gim"] = gimmicks.pick(g, S, key, avoid, n_walls, n_barrels, n_pads)
    gm = meta["gim"]
    gimmicks.place_more(g, S, key, avoid + list(avoid_r) + meta["drops"] + [(w[0], w[1]) for w in gm["bw"]] + gm["brl"] + gm["jp"], meta)
    # every column without a floor block is a hole to the void (design voids + pit gimmicks): no barrier under it
    holes = g.a[:, 0, :] == 0
    meta["pits"] = _rects(holes)
    meta["vd"] = 1 if holes.any() else 0
    add_lights(g)
    g.check_gravity(key)


def _compose(key, size):
    _load()
    if key not in COMPOSE:
        raise KeyError(f"map {key}: no compose function" + "".join(f"\n--- {m}:\n{e}" for m, e in LOAD_ERRORS.items()))
    k = mapkit.Kit(size, H, "map-" + key)
    notes = COMPOSE[key](k) or {}
    mapkit.connect(k.g)
    design_check(k, key)
    return k, notes


def _team_map(d, kind, ox, oz, S):
    key, ko, en, env, desc, desc_en = d
    k, notes = _compose(key, S)
    sc = Scaffold(k, key, S)
    walk_mask(k.g)
    big = S >= 200
    dep = max(9, int(S * 0.1))
    xr = (int(S * 0.1), int(S * 0.9))
    ct = notes.get("ct") or sc.pick_n(12 if big else 10, 8, xr, (3, dep), (6, 5, 4, 3))
    t = notes.get("t") or sc.pick_n(12 if big else 10, 8, xr, (S - 1 - dep, S - 4), (6, 5, 4, 3))
    site = notes.get("site")
    if not site:
        zr = (int(S * 0.14), int(S * 0.42))
        site = {"a": sc.auto_site((int(S * 0.08), int(S * 0.36)), zr), "b": sc.auto_site((int(S * 0.64), int(S * 0.92)), zr)}
    for nm, (x, z) in site.items():
        if not sc.clear_spot(x, z):
            raise ValueError(f"{key}: bomb site {nm} at {(x, z)} is not open reachable floor")
        # 2026-12-24 (user report): not painted into the floor any more - 돌파전 shows the site with displays (bomb:site)
    import bomb_layout                              # 2026-12-22: sites clear of walls, one base per team
    lay = bomb_layout.layout(k.g, S, site, t)
    site = lay["site"]
    nffa, need = (40, 30) if big else (24, 18)
    ffa = sc.pick_n(nffa, need, (5, S - 6), (5, S - 6), (25, 21, 18, 15, 12, 10) if big else (15, 13, 11, 9, 7))
    drops = sc.pick(24 if big else 12, (8, S - 9), (8, S - 9), 34 if big else 20) or sc.pick(12, (8, S - 9), (8, S - 9), 12)
    caps = pick_caps(k.g, S, "z", key)
    hostage = ct[:2]
    meta = dict(key=key, ko=ko, en=en, desc=desc, desc_en=desc_en, t=t, ct=ct, ffa=ffa, hostage=hostage, drops=drops, kind=kind, ox=ox, oz=oz,
                size=S, env=env, caps=caps, site=site, dom={"a": caps[0], "c": caps[1], "b": caps[2]},
                rescue=(int(S * 0.35), S - dep, int(S * 0.65), S - 3))
    _bomb_meta(key, meta, lay)
    a2 = (S / 128) ** 2
    avoid = t + ct + ffa + hostage + caps + list(site.values()) + lay["bt"] + lay["bct"]
    _finish(sc, meta, avoid, int(12 * a2), max(2, int(4 * a2)), max(2, int(4 * a2)), [(x, z, 9) for x, z in site.values()])
    return k.g, meta


def _bomb_meta(key, meta, lay):
    import bomb_layout
    meta.update(site=lay["site"], sr=lay["sr"], bt=lay["bt"], bct=lay["bct"], bomb=lay["info"])
    bad = bomb_layout.problems(key, meta)
    if bad:
        raise ValueError(f"{key}: 돌파전 layout: " + "; ".join(bad))


def gen_medium(idx, d):
    return _team_map(d, "m", MX, MZ, MS)


def gen_large(idx, d):
    return _team_map(d, "l", LX, LZ, LS)


def gen_small(idx, d):
    key, ko, en, env, desc, desc_en = d
    S = QS
    k, notes = _compose(key, S)
    sc = Scaffold(k, key, S)
    walk_mask(k.g)
    ffa = notes.get("ffa") or sc.pick_n(12, 10, (4, S - 5), (4, S - 5), (12, 11, 10, 9, 8, 7, 6))
    drops = sc.pick(8, (5, S - 6), (5, S - 6), 14) or sc.pick(8, (5, S - 6), (5, S - 6), 8)
    caps = pick_caps(k.g, S, "x", key)
    meta = dict(key=key, ko=ko, en=en, desc=desc, desc_en=desc_en, kind="q", ox=QX, oz=QZ, size=S, ffa=ffa, env=env, crates=[], drops=drops,
                caps=caps)
    _finish(sc, meta, ffa + caps, 5, 2, 2)
    return k.g, meta


def gen_tactical(idx, d):
    """tactical medium map (maps_tactical): every point comes from the compose function (3D: x, z, feet layer) and
    must be standable and reachable from the first attacker spawn (3D walk check: stairs, ladders, drops)."""
    import maps_tactical as MT
    key, ko, en, env, desc, desc_en = d
    S = MS
    k, notes = _compose(key, S)
    g = k.g
    seen = MT.reachable(g, notes["t"][0])
    for nm in ("t", "ct", "ffa", "drops"):
        if len(notes[nm]) < {"t": 8, "ct": 6, "ffa": 12, "drops": 4}[nm]:
            raise ValueError(f"{key}: only {len(notes[nm])} {nm} points")
        for x, z, y in notes[nm]:
            if not seen[x, y, z]:
                raise ValueError(f"{key}: {nm} point {(x, z, y)} is not reachable")
    for nm, (x, z, y) in notes["site"].items():
        if not seen[x, y, z] or g.a[x - 1:x + 2, y:y + 2, z - 1:z + 2].any():
            raise ValueError(f"{key}: bomb site {nm} {(x, z, y)} is not open reachable floor")
    t, ct = notes["t"], notes["ct"]
    caps = [(x, z) for x, z, _ in t[:3]]
    meta = dict(key=key, ko=ko, en=en, desc=desc, desc_en=desc_en, t=t, ct=ct, ffa=notes["ffa"], hostage=ct[:2],
                drops=notes["drops"], kind="m", ox=MX, oz=MZ, size=S, env=env, caps=caps, site=notes["site"],
                dom={"a": caps[0], "c": caps[1], "b": caps[2]}, rescue=(int(S * 0.35), S - 12, int(S * 0.65), S - 3),
                tac=1, floors=notes["floors"], base=notes["base"])
    import bomb_layout
    _bomb_meta(key, meta, bomb_layout.layout(g, S, notes["site"], t, True, notes["floors"], notes["base"]))
    meta["gim"] = {"bw": notes["bw"], "brl": [], "jp": []}
    meta["ev"] = TAC_EV[key]
    meta["gs"] = []
    holes = g.a[:, 0, :] == 0
    meta["pits"] = _rects(holes)
    meta["vd"] = 1 if holes.any() else 0
    add_lights(g, spacing=4)
    g.check_gravity(key)
    g.seen = seen                                   # mapcheck: 3D reachable cells, floor pictures
    g.walk = seen.any(axis=1)
    return g, meta
