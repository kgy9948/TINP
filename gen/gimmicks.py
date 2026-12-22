"""Map gimmicks (2026-12-15, user request).

- Destructible walls: free-standing 3 x 3 panels of bamboo mosaic (#tinp:breakable) on medium and small maps, chosen per
  map (map data cur.bw). Each panel is one marker (t.wl + t.wlm, t.wlx / t.wlz = the axis it spans) with t.wlh 6:
  a gun hit takes 2 (3 hits, once per game tick so a shotgun blast counts once), a melee hit 3 (2 hits), explosions,
  the destruction beam (96) and the earthquake (31) break it at once. Skill 97 makes 5-wide walls (t.wls + t.wl5) that
  vanish after 30 s. gim/reset (arena/ready, arena/new_game = every new game / round) rebuilds all map walls and
  removes skill walls.
- Explosive barrels on the map (cur.brl): the skill-29 barrel (t.brl) with t.mbrl, no owner.
- Jump pads (cur.jp): a slime block + marker t.jp; standing on it launches the player up (levitation + slow falling).
- Rolling barrels: hold right-click on any explosive barrel -> an arrow shows the direction you face; let go and it
  rolls that way, slows down and stops at walls (skill/s29/grab, called from skill/s29/ent).
"""
import random

from maps import AY, reach

WALL = "minecraft:bamboo_mosaic"


def pick(g, size, key, avoid, n_walls, n_barrels, n_pads):
    """Gimmick spots in map coordinates: walls [(x, z, axis)], barrels [(x, z)], pads [(x, z)]. Call before add_lights."""
    r = random.Random("gim-" + key)
    a = g.a

    def far(x, z, d, pts):
        return all((x - px) ** 2 + (z - pz) ** 2 >= d * d for px, pz in pts)

    def open_floor(x, z, h):
        return a[x, 0, z] != 0 and not a[x, 1:h + 1, z].any() and reach(g, x, z)

    walls = []
    for _ in range(8000):
        if len(walls) >= n_walls:
            break
        x, z, ax = r.randint(8, size - 9), r.randint(8, size - 9), r.choice("xz")
        cells = [(x + d, z) for d in (-1, 0, 1)] if ax == "x" else [(x, z + d) for d in (-1, 0, 1)]
        if not all(open_floor(cx, cz, 4) for cx, cz in cells):
            continue
        # stands in the open: both faces and both ends free
        if ax == "x":
            ring = [(cx, cz + s) for cx, cz in cells for s in (-1, 1)] + [(x - 2, z), (x + 2, z)]
        else:
            ring = [(cx + s, cz) for cx, cz in cells for s in (-1, 1)] + [(x, z - 2), (x, z + 2)]
        if any(a[sx, 1:3, sz].any() for sx, sz in ring):
            continue
        if far(x, z, 5, avoid) and far(x, z, 10, [(w[0], w[1]) for w in walls]):
            walls.append((x, z, ax))
    wpts = [(w[0], w[1]) for w in walls]
    barrels = []
    for _ in range(4000):
        if len(barrels) >= n_barrels:
            break
        x, z = r.randint(8, size - 9), r.randint(8, size - 9)
        if open_floor(x, z, 3) and far(x, z, 6, avoid) and far(x, z, 4, wpts) and far(x, z, 14, barrels):
            barrels.append((x, z))
    pads = []
    for _ in range(4000):
        if len(pads) >= n_pads:
            break
        x, z = r.randint(8, size - 9), r.randint(8, size - 9)
        if (open_floor(x, z, min(12, g.sy - 1)) and not a[x - 1:x + 2, 1:3, z - 1:z + 2].any()
                and far(x, z, 6, avoid) and far(x, z, 4, wpts + barrels) and far(x, z, 22, pads)):
            pads.append((x, z))
    return dict(bw=walls, brl=barrels, jp=pads)


# ====================================================================== map-own gimmicks (2026-12-16, user request:
# "각 맵별로 독특한 기믹 · 낙사/공허 · 함정 · 부쉬 · 안개 · 모래 폭풍 ... 맵별로 다 달라야 해")
# Every medium / small / large map gets one timed event (EVENTS) and two terrain gimmicks (TERRAIN); every huge map
# two events. PLAN assert: no two maps share the same set.
TERRAIN = {
    "pit": ("🕳 낙사 구멍", "노란·검은 테두리의 구멍 · 떨어지면 즉사"),
    "bush": ("🌿 부쉬", "키 큰 풀숲 안에 있으면 투명해져요"),
    "trap": ("⚠ 가시 함정", "돌 발판을 밟으면 가시가 솟아요 (피해 · 느려짐)"),
    "vent": ("🔥 화염 분사구", "5초마다 불길이 솟아요 (연기 → 불꽃 경고)"),
    "tele": ("🌀 순간이동 포탈", "보라색 발판 두 곳이 서로 이어져요"),
    "boost": ("💨 가속 발판", "하늘색 발판을 밟으면 빨라져요"),
    "ice": ("🧊 빙판", "파란 얼음 위는 미끄러워요"),
    "acid": ("☣ 산성 웅덩이", "초록 웅덩이에 들어가면 계속 피해를 입어요"),
    # 2026-12-16 map redesign: vanilla blocks, no runtime code
    "mud": ("🟫 진흙탕", "영혼 모래 진흙 위에서는 느려져요"),
    "honey": ("🍯 끈끈이 바닥", "꿀 블록 위에서는 느려지고 낮게 뛰어요"),
    "web": ("🕸 거미줄", "거미줄에 걸리면 크게 느려져요 (총알은 지나가요)"),
}
PLAN = {
    # 2026-12-16 map redesign (arena2): every map has its own pair of terrain gimmicks (no two maps share a pair)
    # small
    "scrapyard": (1, ("acid", "vent")), "garage": (7, ("boost", "honey")), "colosseum": (14, ("pit", "trap")),
    "windmill": (15, ("bush", "mud")), "aquarium": (4, ("tele", "ice")), "quarry": (5, ("pit", "web")),
    "frost": (3, ("ice", "pit")), "maze": (9, ("bush", "tele")), "skybridge": (11, ("boost", "tele")),
    "trench": (12, ("mud", "web")), "rooftop": (10, ("vent", "boost")), "treehouse": (4, ("bush", "web")),
    "funpark": (15, ("tele", "honey")), "library": (13, ("trap", "tele")), "bamboo": (14, ("bush", "trap")),
    "market": (8, ("trap", "honey")),
    # medium
    "dune": (2, ("mud", "trap")), "reactor": (13, ("acid", "tele")), "canal": (9, ("tele", "mud")),
    "dam": (10, ("pit", "boost")), "vault": (8, ("trap", "vent")), "glasshouse": (4, ("bush", "acid")),
    "forge": (6, ("vent", "pit")), "skiresort": (3, ("ice", "boost")), "casino": (8, ("boost", "trap")),
    "jungle": (7, ("bush", "pit")), "neon": (10, ("acid", "boost")), "canyon": (5, ("pit", "tele")),
    "sakura": (15, ("bush", "boost")), "construct": (12, ("pit", "acid")), "metro": (1, ("tele", "vent")),
    "launch": (11, ("vent", "ice")), "western": (14, ("mud", "pit")), "bay": (10, ("mud", "boost")),
    "oilrig": (9, ("vent", "honey")), "monastery": (5, ("web", "tele")), "safari": (2, ("bush", "vent")),
    "cathedral": (14, ("trap", "ice")),
    # large
    "megacity": (8, ("trap", "acid")), "railyard": (12, ("vent", "mud")), "crater": (5, ("acid", "mud")),
    "harbor": (10, ("pit", "honey")), "campus": (4, ("bush", "honey")), "hillside": (15, ("mud", "honey")),
    "airbase": (1, ("boost", "web")), "ancient": (9, ("trap", "web")),
}
# huge maps: (event, second event)
PLAN_BR = {"isle": (1, 11), "dustbowl": (2, 10), "tundra": (3, 12), "archipelago": (4, 15), "autumn": (5, 14),
           "volcano": (6, 13), "swamp": (7, 9), "mushroom": (8, 7)}
_sets = [(e, frozenset(t)) for e, t in PLAN.values()] + [frozenset(v) for v in PLAN_BR.values()]
assert len(_sets) == len(set(_sets)), "two maps share the same gimmicks"
_pairs = [frozenset(t) for _, t in PLAN.values()]
assert len(_pairs) == len(set(_pairs)), "two maps share the same terrain gimmick pair"
assert all(len(set(t)) == 2 and all(k in TERRAIN for k in t) for _, t in PLAN.values())

PAD = "minecraft:light_blue_glazed_terracotta"    # boost pad (checked under the feet)
TELE = "minecraft:crying_obsidian"


def place_more(g, size, key, avoid, meta):
    """The map's two TERRAIN gimmicks (PLAN): blocks go into the grid, markers / pit squares into meta["gx"] /
    meta["pits"] (map coordinates). Call after pick(), before add_lights."""
    ev, kinds = PLAN[key]
    meta["ev"] = ev
    meta["gs"] = list(kinds)
    r = random.Random("gim2-" + key)
    a = g.a
    f = size / 128                                   # 0.5 small · 1 medium · 2 large
    pts = list(avoid)

    def far(x, z, d):                                # (x, z) keep d away; (x, z, r) keep at least r away
        return all((x - p[0]) ** 2 + (z - p[1]) ** 2 >= max(d, p[2] if len(p) == 3 else 0) ** 2 for p in pts)

    def open_cell(x, z):
        return 0 <= x < size and 0 <= z < size and a[x, 0, z] != 0 and not a[x, 1:4, z].any() and reach(g, x, z)

    def open_sq(x, z, h):
        return all(open_cell(x + dx, z + dz) for dx in range(-h, h + 1) for dz in range(-h, h + 1))

    def spots(n, h, d_own, d_avoid, tries=6000):
        out = []
        # 2026-12-16: crowded small maps found no room -> relax the distances step by step until something fits
        for relax in (1.0, 0.7, 0.5):
            for _ in range(tries):
                if len(out) >= n:
                    break
                x, z = r.randint(6 + h, size - 7 - h), r.randint(6 + h, size - 7 - h)
                if open_sq(x, z, h) and far(x, z, max(2, d_avoid * relax)) and \
                        all((x - px) ** 2 + (z - pz) ** 2 >= (d_own * relax) ** 2 for px, pz in out):
                    out.append((x, z))
            if out:
                break
        pts.extend(out)
        return out

    gx, pits = [], []
    for kind in kinds:
        if kind == "pit":
            h = 2 if size >= 128 else 1                # pit 3 x 3 (small) / 5 x 5, + 1 rim
            for x, z in spots(max(2, int(4 * f)), h + 2, 26 * max(f, 0.6), h + 6):
                for dx in range(-h - 1, h + 2):
                    for dz in range(-h - 1, h + 2):
                        if max(abs(dx), abs(dz)) <= h:
                            a[x + dx, 0, z + dz] = 0
                        else:
                            a[x + dx, 0, z + dz] = g.b("yellow_concrete" if (dx + dz) % 2 == 0 else "black_concrete")
                pits.append((x - h, z - h, x + h, z + h))
        elif kind == "bush":
            lo, up, gr = g.b("tall_grass", half="lower"), g.b("tall_grass", half="upper"), g.b("grass_block")
            for x, z in spots(max(3, int(6 * f)), 2, 14 * max(f, 0.6), 5):
                rad = r.choice((2, 2, 3))
                for dx in range(-rad, rad + 1):
                    for dz in range(-rad, rad + 1):
                        if dx * dx + dz * dz <= rad * rad + 1 and open_cell(x + dx, z + dz):
                            a[x + dx, 0, z + dz] = gr
                            a[x + dx, 1, z + dz] = lo
                            a[x + dx, 2, z + dz] = up
        elif kind == "trap":
            plate = g.b("polished_blackstone_pressure_plate")
            for x, z in spots(max(4, int(8 * f)), 0, 10 * max(f, 0.6), 4):
                a[x, 1, z] = plate
                gx.append(("trap", x, z))
        elif kind == "vent":
            bs, mg = g.b("polished_blackstone"), g.b("magma_block")
            for x, z in spots(max(3, int(5 * f)), 1, 16 * max(f, 0.6), 5):
                g.fill(x - 1, 0, z - 1, x + 1, 0, z + 1, bs)
                a[x, 0, z] = mg
                gx.append(("vent", x, z))
        elif kind == "acid":
            ac, rim = g.b("lime_concrete"), g.b("green_terracotta")
            for x, z in spots(max(2, int(4 * f)), 2, 18 * max(f, 0.6), 6):
                for dx in range(-2, 3):
                    for dz in range(-2, 3):
                        if dx * dx + dz * dz <= 5:
                            a[x + dx, 0, z + dz] = ac if dx * dx + dz * dz <= 2 else rim
                gx.append(("acid", x, z))
        elif kind == "boost":
            assert all(nm != PAD for nm, _ in g.pal), f"{key}: the map already uses the boost pad block"
            pad = g.b(PAD.split(":")[1])
            for x, z in spots(max(3, int(6 * f)), 1, 14 * max(f, 0.6), 4):
                g.fill(x - 1, 0, z - 1, x + 1, 0, z + 1, pad)
        elif kind == "ice":
            ice = g.b("blue_ice")
            for x, z in spots(max(2, int(4 * f)), 2, 18 * max(f, 0.6), 5):
                rad = r.choice((3, 4, 5))
                for dx in range(-rad, rad + 1):
                    for dz in range(-rad, rad + 1):
                        if dx * dx + dz * dz <= rad * rad and open_cell(x + dx, z + dz):
                            a[x + dx, 0, z + dz] = ice
        elif kind in ("mud", "honey"):
            blk = g.b("soul_sand" if kind == "mud" else "honey_block")
            for x, z in spots(max(3, int(5 * f)), 2, 16 * max(f, 0.6), 5):
                rad = r.choice((2, 3, 3, 4))
                for dx in range(-rad, rad + 1):
                    for dz in range(-rad, rad + 1):
                        if dx * dx + dz * dz <= rad * rad + 1 and open_cell(x + dx, z + dz):
                            a[x + dx, 0, z + dz] = blk
                gx.append(("vis", x, z))
        elif kind == "web":
            wb = g.b("cobweb")
            for x, z in spots(max(3, int(6 * f)), 1, 14 * max(f, 0.6), 4):
                for dx in range(-2, 3):
                    for dz in range(-2, 3):
                        if r.random() < (0.75 if abs(dx) + abs(dz) <= 1 else 0.3) and open_cell(x + dx, z + dz):
                            a[x + dx, 1, z + dz] = wb
                            if r.random() < 0.35:
                                a[x + dx, 2, z + dz] = wb
                gx.append(("vis", x, z))
        elif kind == "tele":
            pad = g.b(TELE.split(":")[1])
            for _ in range(max(1, int(2 * f))):
                one = spots(1, 1, 0, 5)
                if not one:
                    continue
                x1, z1 = one[0]
                two = []
                for _t in range(3000):
                    x, z = r.randint(8, size - 9), r.randint(8, size - 9)
                    if (x - x1) ** 2 + (z - z1) ** 2 >= (size * 0.45) ** 2 and open_sq(x, z, 1) and far(x, z, 5):
                        two = [(x, z)]
                        break
                if not two:
                    pts.pop()
                    continue
                pts.extend(two)
                x2, z2 = two[0]
                for x, z in ((x1, z1), (x2, z2)):
                    g.fill(x - 1, 0, z - 1, x + 1, 0, z + 1, pad)
                gx.append(("tele", x1, z1, x2, z2))
                gx.append(("tele", x2, z2, x1, z1))
    for kind in kinds:
        n = sum(1 for e in gx if e[0] == kind) if kind in ("trap", "vent", "acid", "tele") else -1
        assert n != 0, f"{key}: no {kind} could be placed"
    assert "pit" not in kinds or pits, f"{key}: no pits"
    assert not any(k in ("mud", "honey", "web") for k in kinds) or any(e[0] == "vis" for e in gx), f"{key}: no {kinds} placed"
    meta["gx"], meta["pits"] = [e for e in gx if e[0] != "vis"], pits


def gx_cmds(meta):
    """Summon commands for the map's gimmick markers (map/m<k>/done: the map area is forceloaded there)."""
    ox, oz, y = meta["ox"], meta["oz"], AY + 1
    tags = {"trap": "t.gtr", "vent": "t.gvt", "acid": "t.gac", "tele": "t.gtp"}
    out = ["kill @e[type=minecraft:marker,tag=t.gx]", "kill @e[type=minecraft:block_display,tag=t.gsp]"]
    for e in meta.get("gx", []):
        x, z = ox + e[1] + 0.5, oz + e[2] + 0.5
        data = f",data:{{x:{ox + e[3] + 0.5}d,y:{y}d,z:{oz + e[4] + 0.5}d}}" if e[0] == "tele" else ""
        out.append(f'summon minecraft:marker {x} {y} {z} {{Tags:["t.gx","{tags[e[0]]}"]{data}}}')
    return out


def gs_snbt(meta):
    """',ev2:..,gs:{pit:1b,..}' for the map data."""
    gs = ",".join(f"{k}:1b" for k in meta.get("gs", []))
    vd = ",vd:1b" if meta.get("vd") else ""          # 2026-12-16: the design has holes to the void (deadly falls)
    return f",ev2:{meta.get('ev2', 0)},gs:{{{gs}}}{vd}"


def snbt(gim, ox, oz):
    """',bw:[..],brl:[..],jp:[..]' for the map data (absolute world coordinates)."""
    if not gim:
        return ",bw:[],brl:[],jp:[]"
    # a wall is (x, z, axis) with its middle block at AY + 2, or (x, z, axis, layer) on the tactical maps (2026-12-24)
    bw = ",".join(f'{{x:{ox + w[0] + 0.5}d,y:{AY + (w[3] if len(w) > 3 else 2)}d,z:{oz + w[1] + 0.5}d,a:"{w[2]}"}}' for w in gim["bw"])
    brl = ",".join(f"{{x:{ox + x + 0.5}d,y:{AY + 1}d,z:{oz + z + 0.5}d}}" for x, z in gim["brl"])
    jp = ",".join(f"{{x:{ox + x},y:{AY},z:{oz + z},mx:{ox + x + 0.5}d,my:{AY + 1}d,mz:{oz + z + 0.5}d}}" for x, z in gim["jp"])
    return f",bw:[{bw}],brl:[{brl}],jp:[{jp}]"


def build(p):
    F = p.fn
    build_events(p)
    build_info(p)
    # #tinp:breakable (bamboo mosaic / planks / stripped block) is written by dp_core
    # blocks a wall may be put into (skill walls never replace the map)
    p.json("data/tinp/tags/block/wall_ok.json", {"values": [
        "minecraft:air", "minecraft:cave_air", "minecraft:light", "minecraft:short_grass", "minecraft:tall_grass",
        "minecraft:fern", "minecraft:dead_bush", "minecraft:snow", "#minecraft:wool_carpets", "#minecraft:flowers"]})

    # ------------------------------------------------------------ reset (every new game / round, map ready)
    F("gim/reset", """
execute as @e[type=minecraft:marker,tag=t.wls] at @s run function tinp:wl/remove
kill @e[type=minecraft:marker,tag=t.wlm]
kill @e[tag=t.mbrl]
kill @e[type=minecraft:marker,tag=t.jp]
# battle royale maps have no gimmick lists: start from empty lists so the last map's spots are not reused
data modify storage tinp:tmp gpb set value []
data modify storage tinp:tmp gpr set value []
data modify storage tinp:tmp gpj set value []
data modify storage tinp:tmp gpb set from storage tinp:map cur.bw
data modify storage tinp:tmp gpr set from storage tinp:map cur.brl
data modify storage tinp:tmp gpj set from storage tinp:map cur.jp
scoreboard players set #gimp t.sys 1
function tinp:gim/pending
""")
    # placed lazily: players may still be in the lobby (map chunks not loaded). Every 10 ticks (sys/tick) the spots
    # whose chunk is loaded are placed, the rest wait (a chunk loads long before a player gets close).
    F("gim/pending", """
scoreboard players set #gimp t.sys 0
data modify storage tinp:tmp gl set from storage tinp:tmp gpb
data modify storage tinp:tmp gr set value []
function tinp:gim/bw_loop
data modify storage tinp:tmp gpb set from storage tinp:tmp gr
data modify storage tinp:tmp gl set from storage tinp:tmp gpr
data modify storage tinp:tmp gr set value []
function tinp:gim/brl_loop
data modify storage tinp:tmp gpr set from storage tinp:tmp gr
data modify storage tinp:tmp gl set from storage tinp:tmp gpj
data modify storage tinp:tmp gr set value []
function tinp:gim/jp_loop
data modify storage tinp:tmp gpj set from storage tinp:tmp gr
execute if data storage tinp:tmp gpb[0] run scoreboard players set #gimp t.sys 1
execute if data storage tinp:tmp gpr[0] run scoreboard players set #gimp t.sys 1
execute if data storage tinp:tmp gpj[0] run scoreboard players set #gimp t.sys 1
""")
    for k in ("bw", "brl", "jp"):
        F(f"gim/{k}_loop", f"""
execute unless data storage tinp:tmp gl[0] run return 0
scoreboard players set #ok t.tmp 0
execute store result score #ok t.tmp run function tinp:gim/{k}_try with storage tinp:tmp gl[0]
execute unless score #ok t.tmp matches 1 run data modify storage tinp:tmp gr append from storage tinp:tmp gl[0]
data remove storage tinp:tmp gl[0]
function tinp:gim/{k}_loop
""")
    F("gim/bw_try", """
$execute positioned $(x) $(y) $(z) unless loaded ~ ~ ~ run return 0
$function tinp:gim/bw_one {x:$(x),y:$(y),z:$(z),a:"$(a)"}
return 1
""")
    F("gim/brl_try", """
$execute positioned $(x) $(y) $(z) unless loaded ~ ~ ~ run return 0
$execute positioned $(x) $(y) $(z) run function tinp:gim/brl_spawn
return 1
""")
    F("gim/jp_try", """
$execute unless loaded $(x) $(y) $(z) run return 0
$function tinp:gim/jp_one {x:$(x),y:$(y),z:$(z),mx:$(mx),my:$(my),mz:$(mz)}
return 1
""")
    F("gim/bw_one", """
$summon minecraft:marker $(x) $(y) $(z) {Tags:["t.wl","t.wlm","t.wl$(a)","t.wlnew"]}
execute as @e[type=minecraft:marker,tag=t.wlnew] at @s run function tinp:wl/set
""")
    F("gim/brl_spawn", """
summon minecraft:interaction ~ ~ ~ {Tags:["t.ske","t.brl","t.tgt","t.mbrl","t.gnew"],width:0.9f,height:1.0f}
summon minecraft:block_display ~ ~ ~ {Tags:["t.brlp","t.mbrl"],block_state:{id:"minecraft:tnt"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.45f,0f,-0.45f],scale:[0.9f,0.9f,0.9f]}}
scoreboard players set @e[tag=t.gnew] t.life 2000000000
scoreboard players set @e[tag=t.gnew] t.own 0
tag @e[tag=t.gnew] remove t.gnew
""")
    F("gim/jp_one", """
$setblock $(x) $(y) $(z) minecraft:slime_block
$summon minecraft:marker $(mx) $(my) $(mz) {Tags:["t.jp"]}
""")
    # jump pads (sys/tick while any exist)
    F("gim/tick", """
execute as @a[tag=t.jpc] run function tinp:gim/jp_cool
execute as @e[type=minecraft:marker,tag=t.jp] at @s as @a[distance=..0.9,gamemode=!spectator,tag=!t.jpc] run function tinp:gim/jump
execute if score #t20 t.sys matches 0 as @e[type=minecraft:marker,tag=t.jp] at @s run particle minecraft:happy_villager ~ ~0.2 ~ 0.3 0.05 0.3 0 3 normal @a
""")
    F("gim/jp_cool", """
scoreboard players remove @s t.jpt 1
execute if score @s t.jpt matches ..0 run tag @s remove t.jpc
""")
    F("gim/jump", """
tag @s add t.jpc
scoreboard players set @s t.jpt 30
effect give @s minecraft:levitation 1 13 true
effect give @s minecraft:slow_falling 5 0 true
particle minecraft:cloud ~ ~0.2 ~ 0.3 0.1 0.3 0.05 15 normal @a
playsound minecraft:block.slime_block.fall player @a ~ ~ ~ 1.5 0.8
playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 1.2
""")

    # ------------------------------------------------------------ walls
    # marker at the middle block of the panel: 3 x 3 (t.wl5: 5 x 3) along x (t.wlx) or z (t.wlz)
    F("wl/set", """
tag @s remove t.wlnew
scoreboard players set @s t.wlh 6
scoreboard players set @s t.wlg 0
execute if entity @s[tag=t.wlx,tag=!t.wl5] run fill ~-1 ~-1 ~ ~1 ~1 ~ minecraft:bamboo_mosaic replace #tinp:wall_ok
execute if entity @s[tag=t.wlz,tag=!t.wl5] run fill ~ ~-1 ~-1 ~ ~1 ~1 minecraft:bamboo_mosaic replace #tinp:wall_ok
execute if entity @s[tag=t.wlx,tag=t.wl5] run fill ~-2 ~-1 ~ ~2 ~1 ~ minecraft:bamboo_mosaic replace #tinp:wall_ok
execute if entity @s[tag=t.wlz,tag=t.wl5] run fill ~ ~-1 ~-2 ~ ~1 ~2 minecraft:bamboo_mosaic replace #tinp:wall_ok
""")
    F("wl/clear", """
execute if entity @s[tag=t.wlx,tag=!t.wl5] run fill ~-1 ~-1 ~ ~1 ~1 ~ minecraft:air replace #tinp:breakable
execute if entity @s[tag=t.wlz,tag=!t.wl5] run fill ~ ~-1 ~-1 ~ ~1 ~1 minecraft:air replace #tinp:breakable
execute if entity @s[tag=t.wlx,tag=t.wl5] run fill ~-2 ~-1 ~ ~2 ~1 ~ minecraft:air replace #tinp:breakable
execute if entity @s[tag=t.wlz,tag=t.wl5] run fill ~ ~-1 ~-2 ~ ~1 ~2 minecraft:air replace #tinp:breakable
""")
    # broken (hits, explosion, beam): debris + sound, then gone
    F("wl/break", """
particle minecraft:block{block_state:"minecraft:bamboo_mosaic"} ~ ~ ~ 1 1 1 0 60 force @a
particle minecraft:poof ~ ~ ~ 1 1 1 0.02 10 normal @a
playsound minecraft:block.bamboo_wood.break block @a ~ ~ ~ 2 0.7
playsound minecraft:entity.zombie.break_wooden_door block @a ~ ~ ~ 1 1.2
function tinp:wl/clear
kill @s
""")
    # skill wall timed out / reset: just gone
    F("wl/remove", """
particle minecraft:poof ~ ~ ~ 1 1 1 0.01 6 normal @a
function tinp:wl/clear
kill @s
""")
    # a bullet / melee swing stopped in a breakable block (shot/impact, at the block)
    F("wl/shot", """
execute as @e[type=minecraft:marker,tag=t.wl,distance=..2.9,sort=nearest,limit=1] run function tinp:wl/hit
""")
    F("wl/hit", """
execute store result score #now t.tmp run time query gametime
execute if score @s t.wlg = #now t.tmp run return 0
scoreboard players operation @s t.wlg = #now t.tmp
execute if score #range t.tmp matches ..24 run scoreboard players remove @s t.wlh 3
execute unless score #range t.tmp matches ..24 run scoreboard players remove @s t.wlh 2
execute at @s run particle minecraft:block{block_state:"minecraft:bamboo_mosaic"} ~ ~ ~ 0.6 0.6 0.6 0 12 normal @a
execute at @s run playsound minecraft:block.bamboo_wood.hit block @a ~ ~ ~ 1.5 0.8
execute if score @s t.wlh matches ..0 at @s run function tinp:wl/break
""")

    # ------------------------------------------------------------ rolling barrels (from skill/s29/ent, as / at the barrel)
    # holding right-click repeats the interaction every 4 ticks: a fresh timestamp = still held
    F("skill/s29/grab", """
execute store result score #ts t.tmp run data get entity @s interaction.timestamp
execute store result score #now t.tmp run time query gametime
scoreboard players operation #ts t.tmp -= #now t.tmp
execute if score @s t.brv matches 1.. run return 0
execute if score #ts t.tmp matches -6.. run return run function tinp:skill/s29/holding
execute if entity @s[tag=t.brg] run function tinp:skill/s29/release
""")
    F("skill/s29/holding", """
execute unless entity @s[tag=t.brg] run scoreboard players operation @s t.brhs = #now t.tmp
tag @s add t.brg
tag @s add t.brme
execute on target rotated as @s as @e[tag=t.brme,limit=1] run tp @s ~ ~ ~ ~ 0
tag @s remove t.brme
execute rotated as @s run function tinp:skill/s29/arrow
execute on target run title @s actionbar {"translate":"tinp.msg.brl_roll","fallback":"➜ 놓으면 바라보는 방향으로 굴러가요","color":"gold"}
""")
    p.t("msg.brl_roll", "➜ 놓으면 바라보는 방향으로 굴러가요", "➜ Let go to roll it the way you face")
    F("skill/s29/arrow", "\n".join(
        [f"particle minecraft:dust{{color:[1.0,0.8,0.1],scale:1.0}} ^ ^0.5 ^{d:.1f} 0 0 0 0 1 force @a" for d in (0.8, 1.3, 1.8, 2.3, 2.8)] +
        [f"particle minecraft:dust{{color:[1.0,0.4,0.1],scale:1.2}} ^{s:.1f} ^0.5 ^{2.8 - abs(s):.1f} 0 0 0 0 1 force @a" for s in (-0.5, -0.25, 0.25, 0.5)]))
    # a short click (under half a second) does nothing; a long press rolls it
    F("skill/s29/release", """
tag @s remove t.brg
scoreboard players operation #hd t.tmp = #now t.tmp
scoreboard players operation #hd t.tmp -= @s t.brhs
execute if score #hd t.tmp matches ..15 run return 0
scoreboard players set @s t.brv 26
playsound minecraft:block.wood.hit player @a ~ ~ ~ 1 0.6
""")
    F("skill/s29/roll", """
scoreboard players remove @s t.brv 1
execute if score @s t.brv matches 18.. run function tinp:skill/s29/mv {d:"0.4"}
execute if score @s t.brv matches 9..17 run function tinp:skill/s29/mv {d:"0.25"}
execute if score @s t.brv matches 1..8 run function tinp:skill/s29/mv {d:"0.12"}
execute at @s if block ~ ~-0.1 ~ #tinp:ray_pass if block ~ ~-0.4 ~ #tinp:ray_pass run tp @s ~ ~-0.35 ~
execute at @s run tp @e[type=minecraft:block_display,tag=t.brlp,distance=..1.4,sort=nearest,limit=1] ~ ~ ~
execute at @s run particle minecraft:block{block_state:"minecraft:tnt"} ~ ~0.1 ~ 0.2 0 0.2 0 2 normal @a
""")
    F("skill/s29/mv", """
$execute rotated as @s positioned ^ ^ ^$(d) if block ~ ~0.2 ~ #tinp:ray_pass if block ~ ~0.8 ~ #tinp:ray_pass run return run tp @s ~ ~ ~
scoreboard players set @s t.brv 0
playsound minecraft:block.wood.hit player @a ~ ~ ~ 1 1.2
""")


# ====================================================================== map events (2026-12-15 user request)
# Every huge (battle royale) map has its own event, four large maps too (meta "ev", map data cur.ev). They run while
# a player is on the current map (t.evp = inside the map square), timed by #evt t.sys (seconds).
EVENTS = {
    1: ("📦 보급 투하", "60초마다 플레이어 근처에 보급 상자가 떨어져요 (좌표 안내)"),
    2: ("🌪 모래 폭풍", "100초마다 20초 동안 시야가 가려져요"),
    3: ("❄ 눈보라", "90초마다 20초 동안 느려져요"),
    4: ("💚 회복의 샘", "맵에 샘 3곳 · 근처에 서 있으면 회복 · 2분마다 자리가 바뀌어요"),
    5: ("🪨 낙석", "40초마다 플레이어 근처에 바위가 떨어져요 (3초 전 경고)"),
    6: ("🌋 용암 분출", "35초마다 플레이어 근처에서 용암이 솟아요 (3초 전 경고)"),
    7: ("☣ 독안개", "80초마다 20초 동안 독안개 구역이 생겨요"),
    8: ("🎆 조명탄", "60초마다 모두의 위치가 6초 동안 드러나요"),
    # 2026-12-16
    9: ("🌫 짙은 안개", "늘 옅은 안개 · 80초마다 20초 동안 앞이 거의 안 보여요"),
    10: ("⚡ 뇌우", "45초마다 플레이어 근처에 벼락이 떨어져요 (2초 전 불꽃 경고)"),
    11: ("🪐 저중력", "70초마다 15초 동안 높이 뛰고 천천히 떨어져요"),
    12: ("💣 폭격", "55초마다 한 줄로 폭탄이 떨어져요 (3초 전 빨간 경고)"),
    13: ("📡 전자기 폭풍", "80초마다 12초 동안 스킬을 쓸 수 없어요"),
    14: ("🎯 현상금", "90초마다 한 명이 20초 동안 빛나는 표적이 돼요"),
    15: ("🌬 질풍", "60초마다 15초 동안 모두 빨라져요"),
}


def build_events(p):
    F = p.fn
    # each event has its own timer #et<i> (a huge map runs two events, cur.ev + cur.ev2); #e<i> 1 = on this map
    F("ev/ready", "\n".join([
        "execute as @e[type=minecraft:marker,tag=t.evc] at @s if block ~ ~ ~ minecraft:chest run setblock ~ ~ ~ minecraft:air",
        "kill @e[tag=t.ev]",
        "scoreboard players set #ev t.sys 0"] +
        [f"scoreboard players set #e{i} t.sys 0\nscoreboard players set #et{i} t.sys 0" for i in EVENTS] + [
        "execute store result score #ea t.tmp run data get storage tinp:map cur.ev",
        "execute store result score #eb t.tmp run data get storage tinp:map cur.ev2"] +
        [f"execute if score #ea t.tmp matches {i} run scoreboard players set #e{i} t.sys 1\n"
         f"execute if score #eb t.tmp matches {i} run scoreboard players set #e{i} t.sys 1" for i in EVENTS] + [
        "execute if score #ea t.tmp matches 1.. run scoreboard players set #ev t.sys 1",
        "execute if score #eb t.tmp matches 1.. run scoreboard players set #ev t.sys 1",
        "execute store result score #evs t.tmp run data get storage tinp:map cur.size",
        "execute store result score #evx t.tmp run data get storage tinp:map cur.cx",
        "execute store result score #evz t.tmp run data get storage tinp:map cur.cz",
        "scoreboard players operation #evh t.tmp = #evs t.tmp",
        "scoreboard players operation #evh t.tmp /= #2 t.c",
        "scoreboard players operation #evx t.tmp -= #evh t.tmp",
        "scoreboard players operation #evz t.tmp -= #evh t.tmp",
        "execute store result storage tinp:tmp evr.x int 1 run scoreboard players get #evx t.tmp",
        "execute store result storage tinp:tmp evr.z int 1 run scoreboard players get #evz t.tmp",
        "execute store result storage tinp:tmp evr.s int 1 run scoreboard players get #evs t.tmp",
        "function tinp:gim/flags"]))
    # 2026-12-16: a finished mode game (end screen) left the map's events running on the players still there
    # (the user's log: 질풍 every 75 s for 20 minutes). mode:sys/end / reset_all call this; the next ev/ready turns them back on.
    F("ev/off", "\n".join([
        "execute as @e[type=minecraft:marker,tag=t.evc] at @s if block ~ ~ ~ minecraft:chest run setblock ~ ~ ~ minecraft:air",
        "kill @e[tag=t.ev]",
        "scoreboard players set #ev t.sys 0"] +
        [f"scoreboard players set #e{i} t.sys 0" for i in EVENTS]))
    F("ev/onmap", "$tag @a[gamemode=!spectator,x=$(x),y=-64,z=$(z),dx=$(s),dy=400,dz=$(s)] add t.evp")
    F("ev/sec", "\n".join(["tag @a remove t.evp", "function tinp:ev/onmap with storage tinp:tmp evr",
                           "execute unless entity @a[tag=t.evp] run return 0"] +
                          [f"execute if score #e{i} t.sys matches 1 run function tinp:ev/e{i}" for i in EVENTS]))
    # a spot of the map 25..120 blocks from a player there, in a loaded chunk (8 tries) -> marker tagged t.evn, or none
    F("ev/spot", """
execute at @r[tag=t.evp] run summon minecraft:marker ~ ~ ~ {Tags:["t.ev","t.evn"]}
scoreboard players set #evtry t.tmp 0
execute as @e[type=minecraft:marker,tag=t.evn,limit=1] run function tinp:ev/spot_try
""")
    F("ev/spot_try", """
scoreboard players add #evtry t.tmp 1
function tinp:map/tp {l:"ffa"}
execute at @s if loaded ~ ~ ~ if entity @a[tag=t.evp,distance=..120] unless entity @a[tag=t.evp,distance=..25] run return 1
execute if score #evtry t.tmp matches ..7 run return run function tinp:ev/spot_try
kill @s
""")
    # 1 airdrop
    F("ev/e1", """
scoreboard players add #et1 t.sys 1
execute if score #et1 t.sys matches 50 run function tinp:ev/drop_pick
execute at @e[type=minecraft:marker,tag=t.evd] run particle minecraft:end_rod ~ ~10 ~ 0.2 10 0.2 0 40 force @a
execute if score #et1 t.sys matches 60.. run function tinp:ev/drop_land
""")
    F("ev/drop_pick", """
function tinp:ev/spot
execute unless entity @e[type=minecraft:marker,tag=t.evn] run return run scoreboard players set #et1 t.sys 0
tag @e[type=minecraft:marker,tag=t.evn] add t.evd
execute as @e[type=minecraft:marker,tag=t.evd,limit=1] run function tinp:ev/drop_say
tag @e[type=minecraft:marker,tag=t.evn] remove t.evn
""")
    F("ev/drop_say", """
execute store result storage tinp:tmp evp.x int 1 run data get entity @s Pos[0]
execute store result storage tinp:tmp evp.z int 1 run data get entity @s Pos[2]
tellraw @a[tag=t.evp] [{"text":"📦 10초 뒤 보급품이 떨어져요! ","color":"gold","bold":true},{"text":"x ","color":"gray"},{"storage":"tinp:tmp","nbt":"evp.x","color":"white"},{"text":" z ","color":"gray"},{"storage":"tinp:tmp","nbt":"evp.z","color":"white"},{"text":" (하늘의 빛 기둥)","color":"gray"}]
""")
    F("ev/drop_land", """
execute as @e[type=minecraft:marker,tag=t.evd] at @s align xyz run function tinp:ev/drop_put
kill @e[type=minecraft:marker,tag=t.evd]
scoreboard players set #et1 t.sys 0
""")
    F("ev/drop_put", """
setblock ~ ~ ~ minecraft:air
setblock ~ ~ ~ minecraft:chest[facing=north]
summon minecraft:marker ~ ~ ~ {Tags:["t.ev","t.evc"]}
execute positioned ~0.5 ~ ~0.5 run function tinp:br/label
execute store result storage tinp:tmp lt.x int 1 run data get entity @s Pos[0]
execute store result storage tinp:tmp lt.y int 1 run data get entity @s Pos[1]
execute store result storage tinp:tmp lt.z int 1 run data get entity @s Pos[2]
scoreboard players set #rolls t.tmp 5
function tinp:br/rolls
particle minecraft:explosion ~0.5 ~1 ~0.5 0.5 0.5 0.5 0 6 force @a
playsound minecraft:entity.generic.explode master @a ~ ~ ~ 1.5 1.2
tellraw @a[tag=t.evp] {"text":"📦 보급품이 도착했어요!","color":"gold"}
""")
    # 2 sandstorm / 3 blizzard
    F("ev/e2", """
scoreboard players add #et2 t.sys 1
execute if score #et2 t.sys matches 75 run tellraw @a[tag=t.evp] {"text":"🌪 5초 뒤 모래 폭풍이 불어와요!","color":"gold","bold":true}
execute if score #et2 t.sys matches 80..99 run effect give @a[tag=t.evp] minecraft:darkness 3 0 true
execute if score #et2 t.sys matches 80..99 at @a[tag=t.evp] run particle minecraft:ash ~ ~1 ~ 8 3 8 0 300 normal @a
execute if score #et2 t.sys matches 100.. run scoreboard players set #et2 t.sys 0
""")
    F("ev/e3", """
scoreboard players add #et3 t.sys 1
execute if score #et3 t.sys matches 65 run tellraw @a[tag=t.evp] {"text":"❄ 5초 뒤 눈보라가 몰아쳐요!","color":"aqua","bold":true}
execute if score #et3 t.sys matches 70..89 run effect give @a[tag=t.evp] minecraft:slowness 2 0 true
execute if score #et3 t.sys matches 70..89 at @a[tag=t.evp] run particle minecraft:snowflake ~ ~2 ~ 8 3 8 0.05 250 normal @a
execute if score #et3 t.sys matches 90.. run scoreboard players set #et3 t.sys 0
""")
    # 4 healing springs (3, moved every 120 s)
    F("ev/e4", """
scoreboard players add #et4 t.sys 1
execute if score #et4 t.sys matches 1 run function tinp:ev/spring3
execute if score #et4 t.sys matches 120.. run kill @e[type=minecraft:marker,tag=t.evs]
execute if score #et4 t.sys matches 120.. run scoreboard players set #et4 t.sys 0
execute as @e[type=minecraft:marker,tag=t.evs] at @s run function tinp:ev/spring
""")
    F("ev/spring3", """
function tinp:ev/spring1
function tinp:ev/spring1
function tinp:ev/spring1
tellraw @a[tag=t.evp] {"text":"💚 회복의 샘이 새로 솟았어요 (초록 빛 기둥)","color":"green"}
""")
    F("ev/spring1", """
function tinp:ev/spot
tag @e[type=minecraft:marker,tag=t.evn] add t.evs
tag @e[type=minecraft:marker,tag=t.evn] remove t.evn
""")
    F("ev/spring", """
particle minecraft:happy_villager ~ ~0.5 ~ 2 0.3 2 0 25 force @a
particle minecraft:composter ~ ~6 ~ 0.2 6 0.2 0 30 force @a
effect give @a[distance=..4,gamemode=!spectator] minecraft:regeneration 2 1 true
""")
    # 2026-12-16 (user request): bots (husk bot.b, not the waiting zombies bot.zw) take every gimmick / event damage too
    # 5 rockfall / 6 eruption / 10 lightning: warning ring, then a hit near some players (marker tag t.evr<i>)
    for i, per, lead, n, warn, part, dmg, typ, r, snd in (
            (5, 40, 3, 6, "minecraft:crit", "minecraft:explosion", 6, "minecraft:falling_block", 3, "minecraft:entity.generic.explode"),
            (6, 35, 3, 6, "minecraft:flame", "minecraft:lava", 5, "minecraft:in_fire", 4, "minecraft:entity.generic.explode"),
            (10, 45, 2, 4, "minecraft:electric_spark", "minecraft:end_rod", 6, "minecraft:lightning_bolt", 3, "minecraft:entity.lightning_bolt.thunder")):
        F(f"ev/e{i}", f"""
scoreboard players add #et{i} t.sys 1
execute if score #et{i} t.sys matches {per - lead} as @a[tag=t.evp,limit={n},sort=random] at @s run function tinp:ev/rock_mark {{t:"t.evr{i}"}}
execute at @e[type=minecraft:marker,tag=t.evr{i}] run particle {warn} ~ ~0.3 ~ {r - 1}.5 0 {r - 1}.5 0 40 force @a
execute if score #et{i} t.sys matches {per}.. as @e[type=minecraft:marker,tag=t.evr{i}] at @s run function tinp:ev/hit{i}
execute if score #et{i} t.sys matches {per}.. run scoreboard players set #et{i} t.sys 0
""")
        col = "particle minecraft:end_rod ~ ~6 ~ 0.05 6 0.05 0 80 force @a\n" if i == 10 else ""
        F(f"ev/hit{i}", f"""
{col}particle {part} ~ ~1 ~ 1 1 1 0 30 force @a
particle minecraft:explosion ~ ~1 ~ 1 0.5 1 0 3 force @a
playsound {snd} master @a ~ ~ ~ 1.5 0.8
execute as @a[distance=..{r},gamemode=!spectator] run damage @s {dmg} {typ}
execute as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=..{r}] run damage @s {dmg} {typ}
kill @s
""")
    F("ev/rock_mark", """
$summon minecraft:marker ~ ~ ~ {Tags:["t.ev","$(t)","t.evrn"]}
execute store result storage tinp:tmp evo.x int 1 run random value -9..9
execute store result storage tinp:tmp evo.z int 1 run random value -9..9
execute as @e[type=minecraft:marker,tag=t.evrn] run function tinp:ev/rock_off with storage tinp:tmp evo
tag @e[type=minecraft:marker,tag=t.evrn] remove t.evrn
""")
    F("ev/rock_off", "$tp @s ~$(x) ~ ~$(z)")
    # 7 toxic fog
    F("ev/e7", """
scoreboard players add #et7 t.sys 1
execute if score #et7 t.sys matches 58 as @r[tag=t.evp] at @s run function tinp:ev/fog_make
execute if score #et7 t.sys matches 58 run tellraw @a[tag=t.evp] {"text":"☣ 2초 뒤 근처에 독안개가 퍼져요! (초록 연기 밖으로)","color":"dark_green","bold":true}
execute if score #et7 t.sys matches 60..79 at @e[type=minecraft:marker,tag=t.evf] run particle minecraft:sneeze ~ ~1 ~ 9 1.5 9 0.01 250 force @a
execute if score #et7 t.sys matches 60..79 at @e[type=minecraft:marker,tag=t.evf] run effect give @a[distance=..12,gamemode=!spectator] minecraft:poison 2 0 true
execute if score #et7 t.sys matches 60..79 at @e[type=minecraft:marker,tag=t.evf] as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=..12] run damage @s 1 minecraft:magic
execute if score #et7 t.sys matches 80.. run kill @e[type=minecraft:marker,tag=t.evf]
execute if score #et7 t.sys matches 80.. run scoreboard players set #et7 t.sys 0
""")
    F("ev/fog_make", """
summon minecraft:marker ~ ~ ~ {Tags:["t.ev","t.evf","t.evrn"]}
execute store result storage tinp:tmp evo.x int 1 run random value -10..10
execute store result storage tinp:tmp evo.z int 1 run random value -10..10
execute as @e[type=minecraft:marker,tag=t.evrn] run function tinp:ev/rock_off with storage tinp:tmp evo
tag @e[type=minecraft:marker,tag=t.evrn] remove t.evrn
""")
    # 8 flare
    F("ev/e8", """
scoreboard players add #et8 t.sys 1
execute if score #et8 t.sys matches 57 run tellraw @a[tag=t.evp] {"text":"🎆 3초 뒤 조명탄이 터져요 · 모두의 위치가 드러나요!","color":"yellow","bold":true}
execute if score #et8 t.sys matches 60.. run effect give @a[tag=t.evp] minecraft:glowing 6 0 true
execute if score #et8 t.sys matches 60.. at @a[tag=t.evp] run particle minecraft:firework ~ ~20 ~ 4 1 4 0.1 30 force @a
execute if score #et8 t.sys matches 60.. as @a[tag=t.evp] at @s run playsound minecraft:entity.firework_rocket.large_blast master @s ~ ~10 ~ 1 1
execute if score #et8 t.sys matches 60.. run scoreboard players set #et8 t.sys 0
""")
    # 9 fog: always a light mist, every 80 s 20 s of thick fog (blindness)
    F("ev/e9", """
scoreboard players add #et9 t.sys 1
execute at @a[tag=t.evp] run particle minecraft:white_smoke ~ ~1.5 ~ 7 1.5 7 0.002 30 normal @a
execute if score #et9 t.sys matches 55 run tellraw @a[tag=t.evp] {"text":"🌫 5초 뒤 짙은 안개가 깔려요!","color":"gray","bold":true}
execute if score #et9 t.sys matches 60..79 run effect give @a[tag=t.evp] minecraft:blindness 2 0 true
execute if score #et9 t.sys matches 60..79 at @a[tag=t.evp] run particle minecraft:cloud ~ ~1 ~ 5 1 5 0.005 60 normal @a
execute if score #et9 t.sys matches 80.. run scoreboard players set #et9 t.sys 0
""")
    # 11 low gravity
    F("ev/e11", """
scoreboard players add #et11 t.sys 1
execute if score #et11 t.sys matches 65 run tellraw @a[tag=t.evp] {"text":"🪐 5초 뒤 중력이 약해져요!","color":"light_purple","bold":true}
execute if score #et11 t.sys matches 70..84 run effect give @a[tag=t.evp] minecraft:jump_boost 2 2 true
execute if score #et11 t.sys matches 70..84 run effect give @a[tag=t.evp] minecraft:slow_falling 2 0 true
execute if score #et11 t.sys matches 70..84 at @a[tag=t.evp] run particle minecraft:end_rod ~ ~0.5 ~ 2 1 2 0.01 8 normal @a
execute if score #et11 t.sys matches 85.. run tellraw @a[tag=t.evp] {"text":"🪐 중력이 돌아왔어요","color":"gray"}
execute if score #et11 t.sys matches 85.. run scoreboard players set #et11 t.sys 0
""")
    # 12 bombardment: a line of 7 strikes (x -12..12) across a random player's spot
    F("ev/e12", """
scoreboard players add #et12 t.sys 1
execute if score #et12 t.sys matches 52 as @r[tag=t.evp] at @s run function tinp:ev/bomb_line
execute if score #et12 t.sys matches 52 run tellraw @a[tag=t.evp] {"text":"💣 3초 뒤 폭격이 시작돼요! (빨간 연기 밖으로)","color":"red","bold":true}
execute at @e[type=minecraft:marker,tag=t.evr12] run particle minecraft:dust{color:[1.0,0.1,0.1],scale:2.0} ~ ~0.3 ~ 2.5 0 2.5 0 30 force @a
execute if score #et12 t.sys matches 55.. as @e[type=minecraft:marker,tag=t.evr12] at @s run function tinp:ev/hit12
execute if score #et12 t.sys matches 55.. run scoreboard players set #et12 t.sys 0
""")
    F("ev/bomb_line", "\n".join(
        ["execute store result storage tinp:tmp evo.x int 1 run random value -4..4",
         "execute store result storage tinp:tmp evo.z int 1 run random value -6..6"] +
        [f'summon minecraft:marker ~{dx} ~ ~ {{Tags:["t.ev","t.evr12","t.evrn"]}}' for dx in range(-12, 13, 4)] +
        ["execute as @e[type=minecraft:marker,tag=t.evrn] at @s run function tinp:ev/rock_off with storage tinp:tmp evo",
         "tag @e[type=minecraft:marker,tag=t.evrn] remove t.evrn"]))
    F("ev/hit12", """
particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 1 force @a
particle minecraft:large_smoke ~ ~1 ~ 1 1 1 0.02 20 force @a
playsound minecraft:entity.generic.explode master @a ~ ~ ~ 2 0.7
execute as @a[distance=..3.5,gamemode=!spectator] run damage @s 7 minecraft:explosion
execute as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=..3.5] run damage @s 7 minecraft:explosion
kill @s
""")
    # 13 EMP: skills off 12 s (t.sdis counts down in skill/tick)
    F("ev/e13", """
scoreboard players add #et13 t.sys 1
execute if score #et13 t.sys matches 75 run tellraw @a[tag=t.evp] {"text":"📡 5초 뒤 전자기 폭풍 · 12초 동안 스킬을 못 써요!","color":"aqua","bold":true}
execute if score #et13 t.sys matches 80.. run scoreboard players set @a[tag=t.evp] t.sdis 240
execute if score #et13 t.sys matches 80.. at @a[tag=t.evp] run particle minecraft:electric_spark ~ ~1 ~ 1 1 1 0.2 30 normal @a
execute if score #et13 t.sys matches 80.. as @a[tag=t.evp] at @s run playsound minecraft:block.beacon.deactivate master @s ~ ~ ~ 1 0.7
execute if score #et13 t.sys matches 80.. run scoreboard players set #et13 t.sys 0
""")
    # 14 bounty: one random player glows 20 s
    F("ev/e14", """
scoreboard players add #et14 t.sys 1
execute if score #et14 t.sys matches 90.. as @r[tag=t.evp] run tag @s add t.evb
execute if score #et14 t.sys matches 90.. run effect give @a[tag=t.evb] minecraft:glowing 20 0 true
execute if score #et14 t.sys matches 90.. run tellraw @a[tag=t.evp] [{"text":"🎯 현상금 표적: ","color":"red","bold":true},{"selector":"@a[tag=t.evb]"},{"text":" · 20초 동안 빛나요","color":"gray"}]
execute if score #et14 t.sys matches 90.. as @a[tag=t.evb] at @s run playsound minecraft:entity.wither.spawn master @s ~ ~ ~ 0.5 1.6
tag @a remove t.evb
execute if score #et14 t.sys matches 90.. run scoreboard players set #et14 t.sys 0
""")
    # 15 gale: everyone fast 15 s
    F("ev/e15", """
scoreboard players add #et15 t.sys 1
execute if score #et15 t.sys matches 55 run tellraw @a[tag=t.evp] {"text":"🌬 5초 뒤 질풍이 불어요 · 모두 빨라져요!","color":"white","bold":true}
execute if score #et15 t.sys matches 60..74 run effect give @a[tag=t.evp] minecraft:speed 2 1 true
execute if score #et15 t.sys matches 60..74 at @a[tag=t.evp] run particle minecraft:gust ~ ~1 ~ 3 1 3 0 2 normal @a
execute if score #et15 t.sys matches 75.. run scoreboard players set #et15 t.sys 0
""")
    build_terrain(p)


def build_terrain(p):
    """Runtime of TERRAIN (2026-12-16). Flags #gpit / #gbush / #gbst / #gx from cur.gs (ev/ready -> gim/flags)."""
    F = p.fn
    F("gim/flags", """
scoreboard players set #gpit t.sys 0
scoreboard players set #gbush t.sys 0
scoreboard players set #gbst t.sys 0
execute if data storage tinp:map cur.gs.pit run scoreboard players set #gpit t.sys 1
execute if data storage tinp:map cur{vd:1b} run scoreboard players set #gpit t.sys 1
execute if data storage tinp:map cur.gs.bush run scoreboard players set #gbush t.sys 1
execute if data storage tinp:map cur.gs.boost run scoreboard players set #gbst t.sys 1
""")
    # every tick from sys/tick when any terrain gimmick is on
    F("gim/tick2", f"""
# 2026-12-16: the y/dy box needs "at @s" (without x/z it was a 1x1 column at the world spawn, so nobody ever fell)
execute if score #gpit t.sys matches 1 as @a[gamemode=!spectator,gamemode=!creative,tag=!t.rsp] at @s if entity @s[y=-300,dy={AY - 5 + 300}] run function tinp:gim/fall
execute if score #gpit t.sys matches 1 as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw] at @s if entity @s[y=-300,dy={AY - 5 + 300}] run damage @s 1000 minecraft:out_of_world
execute if score #gbush t.sys matches 1 if score #t5 t.sys matches 0 as @a[gamemode=!spectator] at @s if block ~ ~ ~ minecraft:tall_grass run function tinp:gim/bush
execute if score #gbst t.sys matches 1 run function tinp:gim/boost_all
execute if entity @e[type=minecraft:marker,tag=t.gx,limit=1] run function tinp:gim/gx
""")
    F("gim/fall", """
tellraw @a [{"selector":"@s","color":"white"},{"text":" 님이 구멍에 떨어졌어요","color":"gray"}]
damage @s 1000 minecraft:out_of_world
""")
    F("gim/bush", """
effect give @s minecraft:invisibility 1 0 true
execute if score #t20 t.sys matches 0 run particle minecraft:composter ~ ~1.2 ~ 0.4 0.4 0.4 0 3 normal @a
""")
    F("gim/boost_all", f"""
execute as @a[tag=t.gbc] at @s unless block ~ ~-0.3 ~ {PAD} run tag @s remove t.gbc
execute as @a[gamemode=!spectator,tag=!t.gbc] at @s if block ~ ~-0.3 ~ {PAD} run function tinp:gim/boost
""")
    F("gim/boost", """
tag @s add t.gbc
effect give @s minecraft:speed 3 2 true
particle minecraft:gust ~ ~0.3 ~ 0.3 0.1 0.3 0 1 normal @a
playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 0.8 1.4
""")
    F("gim/gx", """
scoreboard players add #gvc t.sys 1
execute if score #gvc t.sys matches 100.. run scoreboard players set #gvc t.sys 0
execute as @e[type=minecraft:marker,tag=t.gvt] at @s run function tinp:gim/vent
execute as @e[type=minecraft:marker,tag=t.gtr] at @s run function tinp:gim/trap
execute if score #t20 t.sys matches 0 as @e[type=minecraft:marker,tag=t.gac] at @s run function tinp:gim/acid
execute as @a[tag=t.gtc] at @s unless entity @e[type=minecraft:marker,tag=t.gtp,distance=..1.8] run tag @s remove t.gtc
execute as @e[type=minecraft:marker,tag=t.gtp] at @s run function tinp:gim/tele
execute as @e[type=minecraft:block_display,tag=t.gsp] run function tinp:gim/spike_t
""")
    # fire vent: 0..59 smoke, 60..69 warning, 70..99 flames (2 damage every 5 ticks within 1.8)
    F("gim/vent", """
execute if score #t20 t.sys matches 0 if score #gvc t.sys matches ..59 run particle minecraft:smoke ~ ~0.3 ~ 0.3 0.2 0.3 0.01 8 normal @a
execute if score #gvc t.sys matches 60 run playsound minecraft:block.fire.ambient block @a ~ ~ ~ 2 0.6
execute if score #gvc t.sys matches 60..69 run particle minecraft:small_flame ~ ~0.3 ~ 0.4 0.1 0.4 0.01 4 normal @a
execute if score #gvc t.sys matches 70 run playsound minecraft:item.firecharge.use block @a ~ ~ ~ 2 0.7
execute if score #gvc t.sys matches 70..99 run particle minecraft:flame ~ ~1.5 ~ 0.3 1.2 0.3 0.04 12 force @a
execute if score #gvc t.sys matches 70..99 if score #t5 t.sys matches 0 as @a[distance=..1.8,gamemode=!spectator] run damage @s 2 minecraft:in_fire
execute if score #gvc t.sys matches 70..99 if score #t5 t.sys matches 0 as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=..1.8] run damage @s 2 minecraft:in_fire
""")
    # spike trap: someone on the plate -> spikes (damage 6, slowness), then 3 s rest
    F("gim/trap", """
execute if score @s t.gcd matches 1.. run return run scoreboard players remove @s t.gcd 1
execute unless entity @a[distance=..0.9,gamemode=!spectator] unless entity @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=..0.9] run return 0
scoreboard players set @s t.gcd 60
summon minecraft:block_display ~-0.4 ~-0.2 ~-0.4 {Tags:["t.gsp","t.gspn"],block_state:{id:"minecraft:pointed_dripstone"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.8f,1.2f,0.8f]}}
scoreboard players set @e[type=minecraft:block_display,tag=t.gspn] t.gcd 20
tag @e[type=minecraft:block_display,tag=t.gspn] remove t.gspn
particle minecraft:crit ~ ~0.5 ~ 0.4 0.4 0.4 0.3 30 normal @a
playsound minecraft:block.pointed_dripstone.land block @a ~ ~ ~ 1.5 0.7
playsound minecraft:entity.player.hurt_sweet_berry_bush player @a ~ ~ ~ 1 1
effect give @a[distance=..0.9,gamemode=!spectator] minecraft:slowness 3 2 true
execute as @a[distance=..0.9,gamemode=!spectator] run damage @s 6 minecraft:cactus
execute as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=..0.9] run damage @s 6 minecraft:cactus
""")
    F("gim/spike_t", """
scoreboard players remove @s t.gcd 1
execute if score @s t.gcd matches ..0 run kill @s
""")
    # acid pool: 2 damage a second within 2.4
    F("gim/acid", """
particle minecraft:sneeze ~ ~0.3 ~ 1.3 0.1 1.3 0.01 15 normal @a
execute as @a[distance=..2.4,gamemode=!spectator] run damage @s 2 minecraft:magic
execute as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=..2.4] run damage @s 2 minecraft:magic
""")
    # teleporter pads (pairs): stand on one -> the other; t.gtc until you step off
    F("gim/tele", """
execute if score #t5 t.sys matches 0 run particle minecraft:reverse_portal ~ ~0.3 ~ 0.5 0.3 0.5 0.02 12 normal @a
execute as @a[distance=..1,gamemode=!spectator,tag=!t.gtc] run function tinp:gim/tele_go with entity @e[type=minecraft:marker,tag=t.gtp,sort=nearest,limit=1] data
""")
    F("gim/tele_go", """
tag @s add t.gtc
particle minecraft:portal ~ ~1 ~ 0.3 0.6 0.3 0.5 40 normal @a
playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 1
$tp @s $(x) $(y) $(z)
$playsound minecraft:entity.enderman.teleport player @a $(x) $(y) $(z) 1 1.2
""")


def build_info(p):
    F = p.fn
    # ---- map info in the chat (arena/ready): name, size class, sites, drop spots, crates, event
    import json as _j
    sizes = {"q": "소형 · 64×64", "m": "중형 · 128×128", "l": "대형 · 256×256", "b": "초대형 · 512×512"}
    L = ['tellraw @a {"text":"━━━━━━ 🗺 맵 정보 ━━━━━━","color":"aqua"}',
         'tellraw @a [{"text":"맵: ","color":"gray"},{"storage":"tinp:map","nbt":"cur.ko","color":"white","bold":true}]']
    L += [f'execute if data storage tinp:map cur{{kind:"{k}"}}' + (' unless data storage tinp:map cur{tac:1b}' if k == "m" else "") +
          f' run tellraw @a [{{"text":"규격: ","color":"gray"}},{{"text":"{v}","color":"white"}}]' for k, v in sizes.items()]
    # 2026-12-24: tactical medium maps
    L.append('execute if data storage tinp:map cur{tac:1b} run tellraw @a [{"text":"규격: ","color":"gray"},{"text":"전략용 중형 맵 · 128×128 · 여러 층","color":"gold"}]')
    L += ['execute store result score #ic t.tmp run data get storage tinp:map cur.nffa',
          'scoreboard players add #ic t.tmp 1',
          'tellraw @a [{"text":"스폰 지점: ","color":"gray"},{"score":{"name":"#ic","objective":"t.tmp"},"color":"white"},{"text":"곳","color":"gray"}]',
          'execute if data storage tinp:map cur.caps[2] run tellraw @a [{"text":"📍 점령지: ","color":"gray"},{"text":"A · B · C","color":"gold"}]',
          'execute if data storage tinp:map cur{sites:1} run tellraw @a [{"text":"💣 폭파지: ","color":"gray"},{"text":"A · B","color":"light_purple"}]',
          'execute if data storage tinp:map cur.drops[0] run tellraw @a [{"text":"🃏 스킬 · 아이템 드롭 지점: ","color":"gray"},{"storage":"tinp:map","nbt":"cur.cdrops","color":"white"},{"text":"곳","color":"gray"}]',
          'execute store result score #ic t.tmp run data get storage tinp:map cur.crates',
          'execute if score #ic t.tmp matches 1.. run tellraw @a [{"text":"📦 보급 상자: ","color":"gray"},{"score":{"name":"#ic","objective":"t.tmp"},"color":"white"},{"text":"개","color":"gray"}]',
          'execute if data storage tinp:map cur.bw[0] run tellraw @a [{"text":"🧱 맵 기믹: ","color":"gray"},{"text":"부서지는 벽 · 폭발 배럴 · 점프대","color":"white"}]']
    L.append('execute if data storage tinp:map cur{vd:1b} unless data storage tinp:map cur.gs.pit run tellraw @a [{"text":"🧩 지형: ","color":"gray"},{"text":"🕳 낙사 지형","color":"red","bold":true},{"text":" · 맵 밖이나 구멍으로 떨어지면 즉사해요","color":"white"}]')
    for k, (nm, ds) in TERRAIN.items():
        L.append(f'execute if data storage tinp:map cur.gs.{k} run tellraw @a [{{"text":"🧩 지형 기믹: ","color":"gray"}},{{"text":"{nm}","color":"green","bold":true}},{{"text":" · {ds}","color":"white"}}]')
    for i, (nm, ds) in EVENTS.items():
        L.append(f'execute if score #e{i} t.sys matches 1 run tellraw @a [{{"text":"🎲 특수 기믹: ","color":"gray"}},{{"text":"{nm}","color":"yellow","bold":true}},{{"text":" · {ds}","color":"white"}}]')
    L.append('tellraw @a {"text":"━━━━━━━━━━━━━━━━━━━━━","color":"aqua"}')
    F("map/info", "\n".join(L))
