"""Arena: map building (18 medium maps), menu, free weapon selection, spawn / respawn.

Matches, bots, buying, lobby and range were removed on 2026-12-13 (user: weapons + arena maps only).
"""
import json
from pack import comp, T
from dp_core import cdata
from weapons import WEAPONS, TOOLS, CLASS_KO, CLASS_ORDER
import maps
import maps_more

KIT = (73, 21, 1)          # knife, Caracal AR, Saber P9 for a new player
# team match / bomb kits (#kitmode 2, player choice t.kit): n, key, ko, en, primary, pistol, tools, vest type, helmet, desc
KITS = [
    (1, "assault", "돌격", "Assault", 22, 1, (246, 246), 2, 1, "Aquilor R4 · Vallix P9 · 파편 수류탄 2 · 방탄복 · 헬멧"),
    (2, "rush", "돌진", "Rush", 16, 3, (248, 248), 1, 0, "Vektral X · Skarn MP-3 · 섬광탄 2 · 경형 방탄복 (빠름)"),
    (3, "sniper", "저격", "Sniper", 39, 5, (247,), 1, 0, "Longvane BA · Brontar R6 · 연막탄 · 경형 방탄복"),
    (4, "breach", "돌파", "Breacher", 45, 2, (248, 249), 3, 1, "Breachor P8 · Corvane .45 · 섬광탄 · 화염병 · 중기갑 방탄복 · 헬멧"),
    (5, "marksman", "지정사수", "Marksman", 33, 4, (247,), 2, 0, "Marksel D14 · Hushwell S4 · 연막탄 · 방탄복"),
    (6, "support", "지원", "Support", 54, 1, (246,), 4, 1, "Mambra LMG · Vallix P9 · 파편 수류탄 · 고효율 방탄복 · 헬멧"),
]
# 스킬 돌파전 classes (2026-12-16 user request: 3 shared + 5 attack-only + 5 defence-only = 13; attackers pick from
# 5 + 3, defenders from 5 + 3). t.kit 11..23 (t.buy 711..723) while #skbk t.sys 1; attackers carry the tag t.atk (the
# mode pack sets it every round). Each class: weapons, armour and one class skill (kit/skb_skill, given at the round
# start by the mode pack and when the class is changed in the first 15 s).
# n, key, ko, en, side (c shared · a attack · d defence), primary, pistol, tools, vest, helmet, skill
SKB_KITS = [
    (11, "vanguard", "선봉", "Vanguard", "c", 22, 1, (246,), 2, 1, 12),
    (12, "medic", "의무병", "Medic", "c", 13, 3, (247,), 2, 0, 10),
    (13, "scout", "정찰병", "Scout", "c", 34, 4, (248,), 1, 0, 59),
    (14, "breacher", "돌파병", "Breacher", "a", 45, 2, (248, 249), 3, 1, 18),
    (15, "demo", "폭파병", "Demolisher", "a", 21, 1, (246, 246), 2, 1, 63),
    (16, "infil", "침투조", "Infiltrator", "a", 15, 4, (247, 247), 1, 0, 42),
    (17, "raider", "돌격대", "Raider", "a", 16, 3, (248,), 2, 0, 13),
    (18, "fire", "화력 지원", "Fire Support", "a", 54, 1, (246,), 4, 1, 9),
    (19, "sentinel", "파수꾼", "Sentinel", "d", 57, 1, (246,), 4, 1, 1),
    (20, "engineer", "공병", "Engineer", "d", 48, 2, (249,), 3, 1, 7),
    (21, "trapper", "함정 전문가", "Trapper", "d", 12, 3, (248,), 2, 0, 8),
    (22, "watcher", "감시병", "Watcher", "d", 39, 5, (247,), 1, 0, 6),
    (23, "warden", "방패병", "Warden", "d", 23, 2, (246,), 4, 1, 45),
]
assert [k[4] for k in SKB_KITS].count("c") == 3 and [k[4] for k in SKB_KITS].count("a") == 5 and [k[4] for k in SKB_KITS].count("d") == 5
TOOL_KO = {246: "파편 수류탄", 247: "연막탄", 248: "섬광탄", 249: "화염병", 250: "투척 칼", 251: "투척 도끼"}
VEST_KO = {1: "경형 방탄복", 2: "방탄복", 3: "중기갑 방탄복", 4: "고효율 방탄복"}


# deathmatch random gear (#kitmode 1): weapon ids by role
def _ids(*classes):
    from weapons import WEAPONS
    return [w.id for w in WEAPONS if w.cls in classes]


def L(p, key, ko, en, **st):
    return T(p, key, ko, en, **st)


def btn(label, cmd, tip=None, width=200):
    d = {"label": label, "width": width, "action": {"type": "minecraft:run_command", "command": cmd}}
    if tip is not None:
        d["tooltip"] = tip
    return d


def dbtn(label, dlg, tip=None, width=200):
    """a button that opens a dialog file on the client (no server round trip)"""
    d = btn(label, "/trigger t.buy set 0", tip, width)
    d["action"] = {"type": "minecraft:show_dialog", "dialog": dlg}
    return d


def dialog(p, title, body, actions, columns=2, exit_cmd=None):
    d = {"type": "minecraft:multi_action", "title": title,
         "body": [{"type": "minecraft:plain_message", "contents": b, "width": 320} for b in body],
         "columns": columns, "pause": False, "after_action": "close", "can_close_with_escape": True,
         "actions": actions}
    close = L(p, "ui.close", "닫기", "Close", color="gray")
    d["exit_action"] = {"label": close, "width": 200}
    return comp(d)




def build(p, metas):
    _maps(p, metas)
    _arena(p)
    _menu(p, metas)
    _weapons_menu(p)


# ------------------------------------------------------------------ maps
def force_squares(ox, oz, size):
    """forceload ranges of at most 16 x 16 chunks (the command's limit is 256), counted in chunks (2026-12-15: a
    256-block square that does not start on a chunk edge covers 17 x 17 chunks, and the command failed)."""
    out = []
    cx0, cx1, cz0, cz1 = ox >> 4, (ox + size - 1) >> 4, oz >> 4, (oz + size - 1) >> 4
    for a in range(cx0, cx1 + 1, 16):
        for b in range(cz0, cz1 + 1, 16):
            x1, z1 = max(ox, a * 16), max(oz, b * 16)
            x2, z2 = min(ox + size - 1, min(a + 15, cx1) * 16 + 15), min(oz + size - 1, min(b + 15, cz1) * 16 + 15)
            out.append(f"{x1} {z1} {x2} {z2}")
    return out


def _maps(p, metas):
    n = len(metas)
    names = ",".join(f'{{k:{i + 1},key:"{m["key"]}",ko:"{m["ko"]}"}}' for i, m in enumerate(metas))
    p.fn("map/db", f"""
data modify storage tinp:maps list set value [{names}]
scoreboard players set #nmaps t.sys {n}
""")
    for i, m in enumerate(metas):
        k = i + 1
        L(p, f"map.{m['key']}", m["ko"], m["en"])
        if m.get("desc"):
            L(p, f"mapd.{m['key']}", m["desc"], m["desc_en"])      # 2026-12-16: map picker tooltip
        ox, oz, size = m["ox"], m["oz"], m["size"]
        nt = size // maps.TILE
        tiles = [(a, b) for a in range(nt) for b in range(nt)]
        # forceload in squares of at most 16 x 16 chunks (the command's limit is 256 chunks)
        fl = force_squares(ox, oz, size)
        big = m["kind"] == "b"
        # 2026-12-15: the large area stays forceloaded only while a large map is the current one; old 160 / 96 maps
        # left a strip outside the new 128 / 64 ones (map/clean_old, once per world)
        pre = []
        if m["kind"] != "l":
            pre.append("function tinp:map/unforce_large")
        # 2026-12-18 (user approved D9): map/clean_old (the old 160 / 96 maps' strips, once per world) is gone
        p.fn(f"map/m{k}/build", f"""
scoreboard players set #mapready t.sys 0
scoreboard players set #built t.sys 0
{chr(10).join(pre)}
{chr(10).join("forceload add " + f for f in fl)}
schedule function tinp:map/m{k}/p0 {20 if big else 2}t
""")
        import gimmicks
        for s, (a, b) in enumerate(tiles):
            x, z = ox + a * maps.TILE, oz + b * maps.TILE
            # 2026-12-16: pits (gimmicks.place_more) - no barrier under them, 12 blocks of air down
            holes = []
            for (px1, pz1, px2, pz2) in m.get("pits", []):
                hx1, hz1 = max(ox + px1, x), max(oz + pz1, z)
                hx2, hz2 = min(ox + px2, x + 31), min(oz + pz2, z + 31)
                if hx1 <= hx2 and hz1 <= hz2:
                    holes.append(f"fill {hx1} {maps.AY - 12} {hz1} {hx2} {maps.AY - 1} {hz2} minecraft:air")
            nxt = (f"schedule function tinp:map/m{k}/p{s + 1} 1t" if s + 1 < len(tiles)
                   else f"function tinp:map/m{k}/done")
            # a chunk that is not loaded yet: try the same tile again next tick
            p.fn(f"map/m{k}/p{s}", f"""
execute unless loaded {x} {maps.AY} {z} run return run schedule function tinp:map/m{k}/p{s} 1t
execute unless loaded {x + 31} {maps.AY} {z + 31} run return run schedule function tinp:map/m{k}/p{s} 1t
fill {x} {maps.AY} {z} {x + 31} {maps.AY + 31} {z + 31} minecraft:air
fill {x} {maps.AY - 1} {z} {x + 31} {maps.AY - 1} {z + 31} minecraft:barrier
{chr(10).join(holes)}
place template tinp:m{k}/t{a}_{b} {x} {maps.AY} {z}
fillbiome {x} {maps.AY} {z} {x + 31} {maps.AY + 31} {z + 31} minecraft:{m["env"][0]}
{nxt}
""")
        p.fn(f"map/m{k}/done", f"""
{chr(10).join(gimmicks.gx_cmds(m))}
scoreboard players set #built t.sys {k}
function tinp:map/m{k}/data
scoreboard players set #mapready t.sys 1
""")
        if big:
            # after arena/ready has placed the crates (they need loaded chunks)
            p.fn(f"map/m{k}/unforce", "\n".join("forceload remove " + f for f in fl))
            p.fn(f"map/m{k}/force", "\n".join("forceload add " + f for f in fl))
        p.fn(f"map/m{k}/data", maps.map_data_fn(k, m) if m["kind"] in ("m", "l") else maps_more.data_fn(k, m))
    lf = force_squares(maps.LX, maps.LZ, maps.LS)
    p.fn("map/unforce_large", "\n".join("forceload remove " + f for f in lf))
    p.fn("map/ensure", """
execute if score #map t.sys = #built t.sys run function tinp:map/data_cur
execute if score #map t.sys = #built t.sys run return run scoreboard players set #mapready t.sys 1
execute store result storage tinp:tmp ml.k int 1 run scoreboard players get #map t.sys
function tinp:map/build_m with storage tinp:tmp ml
tellraw @a [{"translate":"tinp.msg.building","fallback":"맵을 짓는 중... (몇 초)","color":"gray"}]
""")
    L(p, "msg.building", "맵을 짓는 중... (몇 초)", "Building the map... (a few seconds)")
    p.fn("map/build_m", "$function tinp:map/m$(k)/build")
    p.fn("map/data_cur", """
execute store result storage tinp:tmp ml.k int 1 run scoreboard players get #map t.sys
function tinp:map/data_m with storage tinp:tmp ml
""")
    p.fn("map/data_m", "$function tinp:map/m$(k)/data")
    # spawn helpers: tinp:map/tp {l:"t"|"ct"|"ffa"}
    p.fn("map/tp", """
$execute store result score #n t.tmp run data get storage tinp:map cur.n$(l)
execute store result storage tinp:tmp sp.i int 1 run random value 0..9999
execute store result score #i t.tmp run data get storage tinp:tmp sp.i
scoreboard players add #n t.tmp 1
scoreboard players operation #i t.tmp %= #n t.tmp
execute store result storage tinp:tmp sp.i int 1 run scoreboard players get #i t.tmp
$data modify storage tinp:tmp sp.l set value "$(l)"
function tinp:map/tp_m with storage tinp:tmp sp
""")
    p.fn("map/tp_m", """
$data modify storage tinp:tmp pt set from storage tinp:map cur.$(l)[$(i)]
function tinp:map/tp_xyz with storage tinp:tmp pt
""")
    # a player's respawn point follows him to the map spawn he was sent to (never the world spawn on another map)
    p.fn("map/tp_xyz", """
$tp @s $(x) $(y) $(z) $(r) 0
execute if entity @s[type=minecraft:player] at @s run spawnpoint @s ~ ~ ~
""")
    # different spawn points for several players (points are reused only when all are taken)
    p.fn("map/pool", """
$data modify storage tinp:tmp pool set value {l:"$(l)",p:[]}
$data modify storage tinp:tmp pool.p set from storage tinp:map cur.$(l)
""")
    p.fn("map/tp_pool", """
execute unless data storage tinp:tmp pool.p[0] run function tinp:map/pool with storage tinp:tmp pool
execute unless data storage tinp:tmp pool.p[0] run return run function tinp:map/tp {l:"ffa"}
execute store result score #n t.tmp run data get storage tinp:tmp pool.p
scoreboard players remove #n t.tmp 1
execute store result storage tinp:tmp pi.n int 1 run scoreboard players get #n t.tmp
function tinp:map/pool_pick with storage tinp:tmp pi
""")
    p.fn("map/pool_pick", """
$execute store result storage tinp:tmp pi.i int 1 run random value 0..$(n)
function tinp:map/pool_take with storage tinp:tmp pi
""")
    p.fn("map/pool_take", """
$data modify storage tinp:tmp pt set from storage tinp:tmp pool.p[$(i)]
$data remove storage tinp:tmp pool.p[$(i)]
function tinp:map/tp_xyz with storage tinp:tmp pt
"""),
    # #maprand: 1 medium, 2 quick, 3 battle royale. Map numbers of one kind are not contiguous (newer maps are
    # appended at the end), so pick an index into the kind's list and map it to k.
    # 2026-12-16 (user request): a map chosen in the mode menu (#mapf = k) wins when it is of the kind being built
    lines = ["scoreboard players set #mok t.tmp 0"]
    # 2026-12-24: 5 = tactical medium maps (meta tac, kind "m"), which the medium pool (1) leaves out
    def _in(m, n_):
        return (m["kind"] == "m" and m.get("tac")) if n_ == 5 else (m["kind"] == {1: "m", 2: "q", 3: "b", 4: "l"}[n_] and not m.get("tac"))
    for n_ in (1, 2, 3, 4, 5):
        lines += [f"execute if score #maprand t.sys matches {n_} if score #mapf t.sys matches {i + 1} run scoreboard players set #mok t.tmp 1"
                  for i, m in enumerate(metas) if _in(m, n_)]
    lines += ["execute if score #mok t.tmp matches 1 run scoreboard players operation #map t.sys = #mapf t.sys",
              "scoreboard players set #mapf t.sys 0",
              "execute if score #mok t.tmp matches 1 run return 1"]
    for n_ in (1, 2, 3, 4, 5):
        ks = [i + 1 for i, m in enumerate(metas) if _in(m, n_)]
        lines.append(f"execute if score #maprand t.sys matches {n_} store result score #ri t.tmp run random value 0..{len(ks) - 1}")
        lines += [f"execute if score #maprand t.sys matches {n_} if score #ri t.tmp matches {j} run scoreboard players set #map t.sys {k}"
                  for j, k in enumerate(ks)]
    p.fn("map/random", "\n".join(lines))
    # battle royale: supply crates (right-click = random weapon) and the shrinking border
    # 2026-12-14: when the map was already built (second round on the same map) its chunks are not loaded, and
    # setblock in an unloaded chunk fails, so only the crates near players were refreshed. Forceload the map,
    # place every crate whose chunk is loaded (at most 120 a tick), retry the rest every 2 ticks (at most 10 s), then unforce.
    p.fn("br/crates", """
kill @e[tag=t.crate]
data modify storage tinp:tmp cr set from storage tinp:map cur.crates
scoreboard players set #crt t.sys 0
scoreboard players add #crr t.sys 1
function tinp:map/force_m with storage tinp:map cur
function tinp:br/crates_go
""")
    p.fn("br/crates_go", """
execute unless data storage tinp:map cur{kind:"b"} run return 0
data modify storage tinp:tmp crr set value []
scoreboard players set #cn t.tmp 0
function tinp:br/chest_next
scoreboard players add #crt t.sys 1
execute if data storage tinp:tmp crr[0] if score #crt t.sys matches ..100 run return run function tinp:br/crates_retry
function tinp:map/unforce_m with storage tinp:map cur
""")
    p.fn("br/crates_retry", """
data modify storage tinp:tmp cr set from storage tinp:tmp crr
schedule function tinp:br/crates_go 2t replace
""")
    p.fn("map/force_m", "$function tinp:map/m$(k)/force")
    p.fn("br/crate_next", """
execute unless data storage tinp:tmp cr[0] run return 0
function tinp:br/crate_one with storage tinp:tmp cr[0]
data remove storage tinp:tmp cr[0]
function tinp:br/crate_next
""")
    p.fn("br/crate_one", """
$summon minecraft:block_display $(x) $(y) $(z) {Tags:["t.crate"],block_state:{id:"minecraft:barrel",Properties:{facing:"up"}},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.45f,0f,-0.45f],scale:[0.9f,0.9f,0.9f]}}
$summon minecraft:interaction $(x) $(y) $(z) {Tags:["t.crate","t.crateh"],width:1.0f,height:1.0f,response:1b}
""")
    p.fn("br/crate_click", """
execute on target run function tinp:br/crate_give
execute at @s run kill @e[type=minecraft:block_display,tag=t.crate,distance=..0.6]
execute at @s run particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 12 normal @a
execute at @s run playsound minecraft:block.barrel.open player @a ~ ~ ~ 1 1
kill @s
""")
    from weapons import gun_random
    p.fn("give/rand_w", gun_random("storage tinp:tmp bw.id int 1"))
    # 2026-12-24 night: random-weapon modes (kit_rand, 셔플, 스피드업) - SPEC_PCT % a special weapon (weapons.SPEC_RANGE);
    # BR crates keep give/rand_w (no specials)
    from weapons import SPEC_RANGE, SPEC_PCT
    p.fn("give/rand_ws", f"""
function tinp:give/rand_w
execute store result score #spr t.tmp run random value 1..100
execute if score #spr t.tmp matches ..{SPEC_PCT} store result storage tinp:tmp bw.id int 1 run random value {SPEC_RANGE[0]}..{SPEC_RANGE[1]}
""")
    p.fn("give/spec_maybe", f"""
execute store result score #spr t.tmp run random value 1..100
execute if score #spr t.tmp matches {SPEC_PCT + 1}.. run return 0
execute store result storage tinp:tmp bw.id int 1 run random value {SPEC_RANGE[0]}..{SPEC_RANGE[1]}
function tinp:give/w with storage tinp:tmp bw
""")
    p.fn("br/crate_give", """
function tinp:give/rand_w
function tinp:give/w with storage tinp:tmp bw
execute store result score #cr t.tmp run random value 1..8
execute if score #cr t.tmp matches 1 run function tinp:give/t246
execute if score #cr t.tmp matches 2 run function tinp:give/t247
execute if score #cr t.tmp matches 3 run function tinp:give/t248
execute if score #cr t.tmp matches 4 run function tinp:give/t249
execute if score #cr t.tmp matches 5..6 run function tinp:give/refill_all
execute if score #cr t.tmp matches 7 run effect give @s minecraft:absorption 30 1 true
tellraw @s {"translate":"tinp.msg.crate","fallback":"보급 상자: 무기를 얻었어요","color":"gold"}
""")
    L(p, "msg.crate", "보급 상자: 무기를 얻었어요", "Supply crate: you got a weapon")
    p.fn("br/zone", """
execute unless data storage tinp:map cur{kind:"b"} run return run tellraw @s {"translate":"tinp.msg.zone_no","fallback":"자기장은 배틀로얄 맵에서만 쓸 수 있어요","color":"red"}
function tinp:br/zone_menu
""")
    L(p, "msg.zone_no", "자기장은 배틀로얄 맵에서만 쓸 수 있어요", "The zone only works on battle royale maps")




# ------------------------------------------------------------------ arena flow
def _arena(p):
    cx, cy, cz = maps.AX + 80, maps.AY + 1, maps.AZ + 80
    menu_name = L(p, "item.menu", "메뉴 (우클릭)", "Menu (right-click)", italic=False, color="aqua")
    # menu item: top-right of the inventory (inventory.8, 2026-12-14). Whatever was there is moved to a free slot first.
    p.fn("arena/give_menu", """
clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{tw:200}]
execute if items entity @s inventory.8 * at @s run function tinp:skill/evict {sl:"inventory.8"}
function tinp:arena/give_menu_m
""")
    p.fn("arena/give_menu_m", f'item replace entity @s inventory.8 with minecraft:carrot_on_a_stick[minecraft:item_model="tinp:ui/menu",minecraft:custom_name={comp(menu_name)},minecraft:custom_data={cdata(200)}]')
    # first world load: build map 1
    p.fn("arena/first_load", f"""
forceload add {maps.AX} {maps.AZ} {maps.AX + maps.MS - 1} {maps.AZ + maps.MS - 1}
setworldspawn {cx} {cy} {cz}
scoreboard players set #map t.sys 1
function tinp:arena/go
""")
    # request the current #map; arena/ready runs from sys/tick when it is built
    p.fn("arena/go", """
execute if score #maprand t.sys matches 1..5 run function tinp:map/random
scoreboard players set #pend t.sys 1
scoreboard players set #zt t.sys -1
bossbar remove tinp:zone
function tinp:arena/border_off
function tinp:map/ensure
""")
    p.fn("arena/ready", """
kill @e[type=minecraft:marker,tag=bomb.site]
kill @e[type=minecraft:text_display,tag=bomb.lbl]
kill @e[type=minecraft:block_display,tag=bomb.sfx]
scoreboard players set #pend t.sys 0
function tinp:ship/stop
scoreboard players set #zt t.sys -1
scoreboard players set #zon t.sys 0
bossbar remove tinp:zone
function tinp:arena/env with storage tinp:map cur
kill @e[tag=t.crate]
execute if data storage tinp:map cur{kind:"b"} run function tinp:br/crates
execute unless score #skfix t.sys matches 1 run scoreboard players set #skon t.sys 0
execute unless score #skfix t.sys matches 1 if data storage tinp:map cur{kind:"b"} run scoreboard players set #skon t.sys 1
function tinp:arena/new_game
execute unless score #notp t.sys matches 1 as @a run function tinp:arena/spawn
scoreboard players set #notp t.sys 0
# 2026-12-15: the map's own event and the map info in the chat
function tinp:ev/ready
function tinp:map/info
""")
    p.fn("map/unforce_m", "$function tinp:map/m$(k)/unforce")
    # 2026-12-14: lift the border (a finished battle royale leaves it at 24 blocks around the old map, so players in
    # the lobby / waiting for the next map died over and over until the new map was built)
    p.fn("arena/border_off", """
scoreboard players set #zon t.sys 0
worldborder damage amount 0
worldborder center 0 0
worldborder set 59999968
""")
    p.fn("arena/env", """
$time set $(time)
$weather $(wx)
function tinp:arena/border_map with storage tinp:map cur
""")
    # 2026-12-14 (user request): every map has a world border of its own size, so nobody can leave the map.
    # The border's own damage stays 0 (players waiting in the far lobby are outside it; the zone uses tinp:zone).
    # Not while a battle royale zone is closing (#zt >= 0). Back in the lobby with no game: mode pack border_max.
    p.fn("arena/border_map", """
execute if score #zt t.sys matches 0.. run return 0
worldborder damage amount 0
worldborder damage buffer 0
worldborder warning distance 3
$worldborder center $(cx) $(cz)
$worldborder set $(size)
""")
    # new player (or rejoin): kit + menu, then spawn on the map (or wait above it while it builds)
    # fresh start for one player: empty inventory, no armour / extra hearts, the starting kit, full ammo
    p.fn("arena/kit", f"""
tag @s add t.armed
tag @s add t.tgt
tag @s remove t.dead
tag @s remove t.scoped
clear @s
effect clear @s
function tinp:sup/reset
posteffect clear @s
execute if score #kitmode t.sys matches 1 run function tinp:arena/kit_rand
execute if score #kitmode t.sys matches 3 run function tinp:arena/kit_rand
execute if score #kitmode t.sys matches 2 run function tinp:arena/kit_sel
execute unless score #kitmode t.sys matches 1..3 run function tinp:arena/kit_def
function tinp:arena/give_menu
# #kitmode 3 (skill PvP, 2026-12-14): random gear at every spawn, but the skills earned so far stay (t.keepsk)
execute if entity @s[tag=t.keepsk] run function tinp:skill/items_all
execute unless entity @s[tag=t.keepsk] run function tinp:skill/base
execute unless entity @s[tag=t.keepsk] run function tinp:skill/base2
function tinp:give/refill_all
""")
    p.fn("arena/kit_def", "\n".join([f"function tinp:give/w{i}" for i in KIT] + ["function tinp:give/t246"]))
    # deathmatch: random melee + primary + pistol, random vest (1..4) + helmet, at every spawn
    roles = [("m", _ids("melee")), ("p", _ids("smg", "rifle", "dmr", "sniper", "shotgun", "lmg")), ("s", _ids("pistol"))]
    lines = []
    for r, ids in roles:
        lines.append(f"execute store result score #r t.tmp run random value 0..{len(ids) - 1}")
        lines += [f"execute if score #r t.tmp matches {i} run function tinp:give/w{w}" for i, w in enumerate(ids)]
    lines += ["execute store result storage tinp:tmp ka.v int 1 run random value 1..4",
              "function tinp:sup/auto_armor with storage tinp:tmp ka",
              "function tinp:sup/auto_helm",
              "function tinp:att/rand_all",          # 2026-12-24: 0..2 random attachments per gun
              "function tinp:give/spec_maybe"]       # 2026-12-24 night: now and then a special weapon (its slot)
    p.fn("arena/kit_rand", "\n".join(lines))
    # team match / bomb: the kit the player picked (t.kit, default 1)
    sel = ["execute if score #skbk t.sys matches 1 run return run function tinp:arena/kit_skbsel",
           "execute unless score @s t.kit matches 1..6 run scoreboard players set @s t.kit 1",
           "function tinp:give/w73"]
    for k in KITS:
        n, key, ko, en, prim, pis, tools, vest, helm, desc = k
        sub = [f"function tinp:give/w{prim}", f"function tinp:give/w{pis}"] + [f"function tinp:give/t{t}" for t in tools] + \
              [f"function tinp:sup/auto_armor {{v:{vest}}}"] + (["function tinp:sup/auto_helm"] if helm else []) + \
              [f"function tinp:att/kit{n}"]          # 2026-12-24: the kit's fixed attachments (attach.KIT_ATT)
        p.fn(f"arena/kit_{n}", "\n".join(sub))
        sel.append(f"execute if score @s t.kit matches {n} run function tinp:arena/kit_{n}")
    sel += ["tag @s add t.kitok", "scoreboard players set @s t.kitt 300",
            "execute unless entity @s[tag=t.kitnd] unless entity @s[tag=md.lobby] unless score #kitnm t.sys matches 1 run function tinp:kit/menu",
            "tag @s remove t.kitnd"]
    p.fn("arena/kit_sel", "\n".join(sel))
    # 스킬 돌파전 classes (SKB_KITS): a class the player's side can't use falls back to 선봉 (11)
    from weapons import BY_ID
    from dp_skills import SKILLS
    sk_name = {r[0]: r[2] for r in SKILLS}
    def skb_desc(k):
        n, key, ko, en, side, prim, pis, tools, vest, helm, sk = k
        tl = {}
        for t in tools:
            tl[t] = tl.get(t, 0) + 1
        parts = [BY_ID[prim].ko, BY_ID[pis].ko] + [TOOL_KO[t] + (f" {c}" if c > 1 else "") for t, c in tl.items()] + \
                [VEST_KO[vest]] + (["헬멧"] if helm else []) + [f"스킬: {sk_name[sk]}"]
        return " · ".join(parts)
    ssel = ["execute unless score @s t.kit matches 11..23 run scoreboard players set @s t.kit 11"]
    for k in SKB_KITS:
        if k[4] == "a":
            ssel.append(f"execute unless entity @s[tag=t.atk] if score @s t.kit matches {k[0]} run scoreboard players set @s t.kit 11")
        if k[4] == "d":
            ssel.append(f"execute if entity @s[tag=t.atk] if score @s t.kit matches {k[0]} run scoreboard players set @s t.kit 11")
    ssel.append("function tinp:give/w73")
    sk_lines = ["function tinp:skill/reset_state", "function tinp:skill/remove", "tag @s add t.keepsk"]
    for k in SKB_KITS:
        n, key, ko, en, side, prim, pis, tools, vest, helm, sk = k
        sub = [f"function tinp:give/w{prim}", f"function tinp:give/w{pis}"] + [f"function tinp:give/t{t}" for t in tools] + \
              [f"function tinp:sup/auto_armor {{v:{vest}}}"] + (["function tinp:sup/auto_helm"] if helm else []) + \
              [f"function tinp:att/kit{n}"]          # 2026-12-24: the kit's fixed attachments (attach.KIT_ATT)
        p.fn(f"arena/kit_{n}", "\n".join(sub))
        ssel.append(f"execute if score @s t.kit matches {n} run function tinp:arena/kit_{n}")
        sk_lines.append(f"execute if score @s t.kit matches {n} run function tinp:skill/equip_{sk}")
    ssel += ["tag @s add t.kitok", "scoreboard players set @s t.kitt 300",
             "execute unless entity @s[tag=t.kitnd] unless entity @s[tag=md.lobby] unless score #kitnm t.sys matches 1 run function tinp:kit/menu",
             "tag @s remove t.kitnd"]
    p.fn("arena/kit_skbsel", "\n".join(ssel))
    p.fn("kit/skb_skill", "\n".join(sk_lines + ["function tinp:skill/manual"]))
    side_name = {"c": "공용", "a": "공격 전용", "d": "수비 전용"}
    side_col = {"c": "white", "a": "red", "d": "aqua"}
    for side in ("a", "d"):
        ks = [k for k in SKB_KITS if k[4] in ("c", side)]
        acts = [btn({"text": f"{'⚔' if k[4] == 'a' else '🛡' if k[4] == 'd' else '◆'} {k[2]}", "color": side_col[k[4]]},
                    f"/trigger t.buy set {700 + k[0]}", {"text": f"{side_name[k[4]]} · {skb_desc(k)}"}, width=150) for k in ks]
        title = "스킬 돌파전 · 공격 직업" if side == "a" else "스킬 돌파전 · 수비 직업"
        body = "공용 3 · " + ("공격 전용 5" if side == "a" else "수비 전용 5") + " · 직업마다 무기 · 방어구 · 직업 스킬 · 라운드 시작 15초 안에 바꾸면 바로 바뀌어요"
        p.json(f"data/tinp/dialog/kit_skb_{side}.json", {"type": "minecraft:multi_action",
            "title": {"text": title, "color": "red" if side == "a" else "aqua", "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 310, "contents": {"text": body, "color": "gray"}}],
            "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True, "actions": acts,
            "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}})
    acts = [btn({"translate": f"tinp.kit.{k[1]}", "fallback": "⚔ " + k[2]}, f"/trigger t.buy set {700 + k[0]}",
                {"translate": f"tinp.kitd.{k[1]}", "fallback": k[9]}, width=150) for k in KITS]
    for k in KITS:
        p.t(f"kit.{k[1]}", "⚔ " + k[2], "⚔ " + k[3])
        p.t(f"kitd.{k[1]}", k[9], k[9])
    p.fn("kit/menu", "execute if score #skbk t.sys matches 1 if entity @s[tag=t.atk] run return run dialog show @s tinp:kit_skb_a\n"
                     "execute if score #skbk t.sys matches 1 run return run dialog show @s tinp:kit_skb_d\n"
                     f"dialog show @s {dialog(p, L(p, 'ui.kit', '키트 고르기', 'Choose a kit', bold=True), [L(p, 'ui.kit_b', '팀 매치 · 폭탄전에서 쓰는 장비 · 라운드 시작 15초 안에 바꾸면 바로 바뀌고, 그 뒤에는 다음 라운드부터', 'Gear for team match / bomb · changes at once within 15 s of a round start, otherwise next round')], acts, columns=3)}")
    p.fn("kit/pick", "\n".join(
        # 스킬 돌파전 classes: only the player's side (t.atk = attack) and only while #skbk; normal kits never then
        ["execute if score #skbk t.sys matches 1 if score #b t.tmp matches 701..710 run return run function tinp:kit/menu",
         "execute unless score #skbk t.sys matches 1 if score #b t.tmp matches 711.. run return run function tinp:kit/menu"] +
        [f'execute if score #skbk t.sys matches 1 unless entity @s[tag=t.atk] if score #b t.tmp matches {700 + k[0]} run return run tellraw @s {{"text":"{k[2]}: 공격 전용 직업이라 수비 팀은 고를 수 없어요","color":"red"}}' for k in SKB_KITS if k[4] == "a"] +
        [f'execute if score #skbk t.sys matches 1 if entity @s[tag=t.atk] if score #b t.tmp matches {700 + k[0]} run return run tellraw @s {{"text":"{k[2]}: 수비 전용 직업이라 공격 팀은 고를 수 없어요","color":"red"}}' for k in SKB_KITS if k[4] == "d"] +
        ["scoreboard players operation @s t.kit = #b t.tmp", "scoreboard players remove @s t.kit 700", "tag @s add t.kitpk"] +
        [f'execute if score @s t.kit matches {k[0]} run tellraw @s {{"text":"키트: {k[2]} · {k[9]}","color":"gold"}}' for k in KITS] +
        [f'execute if score @s t.kit matches {k[0]} run tellraw @s {{"text":"직업: {k[2]} · {skb_desc(k)}","color":"gold"}}' for k in SKB_KITS] +
        ["execute unless score #kitmode t.sys matches 2 run return 0",
         "execute if entity @s[tag=md.lobby] run return 0",
         "execute unless entity @s[tag=t.kitok] run return run tellraw @s " + comp(L(p, "msg.kit_next", "다음 라운드부터 이 키트로 시작해요", "You'll start the next round with this kit", color="gray")),
         "tag @s add t.kitnd",
         "function tinp:arena/kit",
         "execute if score #skbk t.sys matches 1 run function tinp:kit/skb_skill"]))
    p.fn("kit/no", "tellraw @s " + comp(L(p, "msg.kit_no", "이 모드에서는 무기·보급품을 고를 수 없어요 (데스매치·스킬 PvP는 무작위 장비, 팀 매치는 키트)", "Weapons and supplies can't be picked in this mode", color="gray")))
    # every new game (map change, mode start, kd / bomb start): nobody keeps items from the last game
    p.fn("arena/new_game", """
kill @e[type=minecraft:item]
tag @a remove t.dbl2
execute as @a run function tinp:aug/reset
execute as @a run function tinp:arena/kit
# map gimmicks back to the start: destructible walls rebuilt, barrels and jump pads placed again (2026-12-15)
function tinp:gim/reset
""")
    p.fn("arena/join", f"""
gamemode adventure @s
function tinp:arena/kit
execute if score #mapready t.sys matches 1 unless score #pend t.sys matches 1 run return run function tinp:arena/spawn
tp @s {cx} {maps.AY + 40} {cz}
effect give @s minecraft:slow_falling 15 0 true
""")
    p.fn("arena/spawn", """
execute if score #mapready t.sys matches 1 run function tinp:arena/border_map with storage tinp:map cur
# augment cards not used yet survive the random kit (augment modes)
execute store result score @s t.axcn run clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{tw:199}] 0
execute if score #kitmode t.sys matches 1 run function tinp:arena/kit
execute if score #kitmode t.sys matches 3 run tag @s add t.keepsk
execute if score #kitmode t.sys matches 3 run function tinp:arena/kit
execute if score @s t.axcn matches 1.. run function tinp:aug/card_back
tag @s remove t.keepsk
tag @s add t.armed
tag @s add t.tgt
tag @s remove t.dead
gamemode adventure @s
effect clear @s minecraft:slow_falling
effect give @s minecraft:saturation infinite 0 true
effect give @s minecraft:instant_health 1 10 true
function tinp:give/refill_all
execute if entity @s[tag=t.ag] run function tinp:aug/spawn
function tinp:map/tp {l:"ffa"}
""")
    # death: immediate respawn, refill ammo, random spot on the same map
    p.fn("arena/respawn", """
effect give @s minecraft:saturation infinite 0 true
execute if score #mapready t.sys matches 1 run function tinp:arena/spawn
""")
    p.fn("arena/to_spot", """
function tinp:map/tp {l:"ffa"}
""")


# ------------------------------------------------------------------ menu
def _menu(p, metas):
    # static dialog for ESC / quick actions
    open_lbl = L(p, "ui.open_menu", "메뉴 열기", "Open menu", color="aqua")
    p.json("data/tinp/dialog/menu.json", {
        "type": "minecraft:multi_action",
        "title": {"text": "There Is No Player", "color": "aqua", "bold": True},
        "external_title": {"text": "There Is No Player"},
        "body": [{"type": "minecraft:plain_message", "contents": {"text": "Re:START", "color": "gray"}}],
        "columns": 1, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [btn(open_lbl, "/trigger t.menu set 1")]})
    p.json("data/minecraft/tags/dialog/pause_screen_additions.json", {"values": ["tinp:menu"]})
    # 2026-12-15 (user request, later): the G key opens the same menu as the menu item (tinp:quick = its first page), so a
    # player who closed it while dead can open it again; the admin password is a button in ⚙ 설정 (t.menu 900)
    p.json("data/minecraft/tags/dialog/quick_actions.json", {"values": ["tinp:quick"]})

    title = {"text": "There Is No Player", "color": "aqua", "bold": True}
    acts = [
        btn(L(p, "ui.buy", "무기 고르기", "Choose weapons", color="gold"), "/trigger t.buy set 200",
            L(p, "ui.buy_tip", "모든 무기와 투척물을 무료로", "Every weapon and throwable, free")),
        btn(L(p, "ui.maps", "맵 고르기", "Choose map", color="green"), "/trigger t.menu set 2",
            L(p, "ui.maps_tip", "고르면 맵을 짓고 모두 그 맵으로 이동", "Builds the map and moves everyone there")),
        btn(L(p, "ui.refill", "탄약 채우기", "Refill ammo"), "/trigger t.menu set 3"),
        btn(L(p, "ui.sup", "보급품", "Supplies", color="aqua"), "/trigger t.buy set 400",
            L(p, "ui.sup_tip", "탄약 상자 · 방탄복 · 헬멧 · 체력 · 구급 상자 (무료)", "Ammo boxes · vests · helmet · hearts · medkits (free)")),
        btn(L(p, "ui.spot", "무작위 위치로", "Random spot"), "/trigger t.menu set 4"),
        dbtn(L(p, "ui.skills", "스킬 고르기", "Choose skill", color="light_purple"), "tinp:skills1",
            L(p, "ui.skills_tip", "스킬 하나를 스킬 칸에 (스킬 칸이 1개면 9번 칸, 2개면 8번 칸)", "One skill in your skill slot (slot 9, or slot 8 when you have two)")),
        dbtn(L(p, "ui.skills2b", "두 번째 스킬", "Second skill", color="light_purple"), "tinp:skills2",
            L(p, "ui.skills2_tip", "스킬 더블 배틀로얄 · 스킬 PvP용 (9번 칸)", "For Skill Double battle royale and Skill PvP (slot 9)")),
        btn(L(p, "ui.kitb", "키트 고르기", "Choose kit", color="gold"), "/trigger t.buy set 700",
            L(p, "ui.kit_tip", "팀 매치 · 폭탄전 장비 (돌격 · 돌진 · 저격 · 돌파 · 지정사수 · 지원)", "Team match / bomb gear")),
        btn(L(p, "ui.zone", "자기장 시작 (배틀로얄)", "Start zone (battle royale)", color="red"), "/trigger t.menu set 5"),
        btn(L(p, "ui.bots", "🤖 봇 (혼자일 때)", "🤖 Bots (when alone)", color="red"), "/trigger t.menu set 71",
            L(p, "ui.bots_tip", "혼자일 때 봇과 싸우기 켜기 · 끄기 · 수 · 난이도 (봇 데이터팩 필요)", "Bot matches when alone: on / off, count, level (needs the bot pack)")),
        btn(L(p, "ui.help", "도움말", "Help"), "/trigger t.menu set 70"),
    ]
    # bot pack (TINP_Bot, optional): its menu, called by name so TINP works without it
    p.fn("menu/bots", """
scoreboard players set #has t.tmp 0
execute store result score #has t.tmp run function tinp:menu/ret {f:"bot:sys/ping"}
execute unless score #has t.tmp matches 1 run return run tellraw @s {"translate":"tinp.msg.nobot","fallback":"봇은 TINP_Bot 데이터팩이 있어야 해요","color":"red"}
function tinp:menu/ret {f:"bot:menu"}
""")
    L(p, "msg.nobot", "봇은 TINP_Bot 데이터팩이 있어야 해요", "Bots need the TINP_Bot datapack")
    p.fn("menu/ret", "$return run function $(f)")
    p.fn("menu/call", "$function $(f)")
    # ---------------------------------------------------------------- 2026-12-15 (user request)
    # Inventory menu item: three groups (in-game / training / settings). The old full menu (maps, zone, bots, help ...)
    # is the admin menu behind the G-key password (tinp:admin_tinp, in the #tinp:admin list).
    p.fn("menu/open", """
tag @s add t.tmo
function tinp:menu/info
function tinp:menu/open_m with storage tinp:tmp mi
""")
    info_body = {"translate": p.t("ui.info2", "맵: %s", "Map: %s"), "fallback": "맵: %s",
                 "with": [{"translate": "tinp.map.$(key)", "fallback": "$(ko)"}], "color": "gray"}
    back = btn(L(p, "ui.back", "메뉴로", "Back"), "/trigger t.menu set 1")
    top = [btn(L(p, "ui.g_game", "🎮 게임 내 메뉴", "🎮 In-game", color="gold"), "/trigger t.menu set 10",
               L(p, "ui.g_game_tip", "키트 고르기 · 게임 끝내고 로비로", "Choose kit · end the game and go to the lobby")),
           btn(L(p, "ui.g_train", "🎯 훈련장 메뉴", "🎯 Training", color="aqua"), "/trigger t.menu set 11",
               L(p, "ui.g_train_tip", "무기 · 탄약 · 보급품 · 스킬", "Weapons · ammo · supplies · skills")),
           # 2026-12-24: gun attachments (gen/attach.py), opened on the client (dbtn: no lost first click)
           btn(L(p, "att.ui.btn", "🔧 부착물", "🔧 Attachments", color="aqua"), "/trigger t.buy set 6160",
                L(p, "att.ui.btn_tip", "손에 든 총의 개머리판 · 총구 · 조준경 · 손잡이 · 탄창 (무료)", "Stock · muzzle · optic · grip · magazine of the gun in your hand (free)")),
           dbtn(L(p, "arm.ui.btn", "🗄 무기고", "🗄 Armory", color="gold"), "tinp:armory",
                L(p, "arm.ui.btn_tip", "총마다 부착물을 저장해 두면 게임에서 받을 때 그대로 (결투전 · 저격수 대결 빼고)", "Saved attachments per gun, used whenever a game gives you that gun")),
           btn(L(p, "ui.g_set", "⚙ 설정", "⚙ Settings", color="gray"), "/trigger t.menu set 12",
               L(p, "ui.g_set_tip", "봇 난이도", "Bot level"))]
    p.fn("menu/open_m", f"$dialog show @s {dialog(p, title, [info_body], top, columns=1)}")
    p.json("data/tinp/dialog/quick.json", {"type": "minecraft:multi_action", "title": title,
                                           "external_title": {"text": "There Is No Player"},
                                           "columns": 1, "pause": False, "after_action": "close",
                                           "can_close_with_escape": True, "actions": top})
    p.fn("menu/game", f"""dialog show @s {dialog(p, L(p, "ui.g_game", "🎮 게임 내 메뉴", "🎮 In-game", bold=True, color="gold"), [],
        [btn(L(p, "ui.kitb", "키트 고르기", "Choose kit", color="gold"), "/trigger t.buy set 700",
             L(p, "ui.kit_tip", "팀 매치 · 폭탄전 장비 (돌격 · 돌진 · 저격 · 돌파 · 지정사수 · 지원)", "Team match / bomb gear")),
         btn(L(p, "ui.g_dfshop", "🛒 VS 언데드 상점", "🛒 Defense shop", color="gold"), "/trigger t.menu set 17",
             L(p, "ui.g_dfshop_tip", "VS 언데드 중에 자금으로 무기 · 스킬 · 탄약 · 회복 사기", "Buy weapons, skills, ammo and healing during Defense")),
         btn(L(p, "ui.g_mode", "⚔ 모드 선택", "⚔ Choose mode", color="gold"), "/trigger t.menu set 18",
             L(p, "ui.g_mode_tip", "데스매치 · 팀전 · 결투전 · 특수 모드를 고름", "Pick a deathmatch, team, battle royale or special mode")),
         btn(L(p, "ui.g_lobby", "🏠 나만 로비로", "🏠 Go to the lobby (me)", color="aqua"), "/trigger t.menu set 19",
             L(p, "ui.g_lobby_tip", "나만 메인 로비로 (게임 중이면 막힐 수 있어요)", "Just you to the main lobby (may be blocked during a game)")),
         btn(L(p, "ui.g_end", "🏠 게임 종료 후 로비로 이동", "🏠 End the game, go to the lobby", color="red"), "/trigger t.menu set 13",
             L(p, "ui.g_end_tip", "진행 중인 게임을 끝내고 모두 메인 로비로 (두 번 확인해요)", "Ends the running game and sends everyone to the main lobby (asks twice)")),
         back], columns=1)}""")
    p.fn("menu/train", f"""dialog show @s {dialog(p, L(p, "ui.g_train", "🎯 훈련장 메뉴", "🎯 Training", bold=True, color="aqua"), [],
        [btn(L(p, "ui.buy", "무기 고르기", "Choose weapons", color="gold"), "/trigger t.buy set 200",
             L(p, "ui.buy_tip", "모든 무기와 투척물을 무료로", "Every weapon and throwable, free")),
         btn(L(p, "ui.refill", "탄약 채우기", "Refill ammo"), "/trigger t.menu set 3"),
         btn(L(p, "ui.sup", "보급품", "Supplies", color="aqua"), "/trigger t.buy set 400",
             L(p, "ui.sup_tip", "탄약 상자 · 방탄복 · 헬멧 · 체력 · 구급 상자 (무료)", "Ammo boxes · vests · helmet · hearts · medkits (free)")),
         dbtn(L(p, "ui.skills", "스킬 고르기", "Choose skill", color="light_purple"), "tinp:skills1",
             L(p, "ui.skills_tip", "스킬 하나를 스킬 칸에 (스킬 칸이 1개면 9번 칸, 2개면 8번 칸)", "One skill in your skill slot (slot 9, or slot 8 when you have two)")),
         dbtn(L(p, "ui.skills2b", "두 번째 스킬", "Second skill", color="light_purple"), "tinp:skills2",
             L(p, "ui.skills2_tip", "스킬 더블 배틀로얄 · 스킬 PvP용 (9번 칸)", "For Skill Double battle royale and Skill PvP (slot 9)")),
         back], columns=2)}""")
    p.fn("menu/settings", f"""dialog show @s {dialog(p, L(p, "ui.g_set", "⚙ 설정", "⚙ Settings", bold=True), [],
        [btn(L(p, "ui.g_botlv", "🤖 봇 난이도 설정", "🤖 Bot level", color="red"), "/trigger t.menu set 16",
             L(p, "ui.g_botlv_tip", "봇이 쓰는 무기와 정확도 (봇 데이터팩 필요)", "The bots' weapons and aim (needs the bot pack)")),
         btn(L(p, "ui.g_admin", "🔒 관리자 메뉴", "🔒 Admin menu", color="dark_gray"), "/trigger t.menu set 900",
             L(p, "ui.g_admin_tip", "비밀번호가 필요해요", "Needs the password")),
         back], columns=1)}""")
    # ending the game asks twice; the tags make sure the two steps came first (no shortcut with /trigger)
    # defense pack (df) shop, called by name so TINP works without it
    # merged edition (TINP_ONE): the mode select and the lobby from the inventory menu (no ESC / G-key panels)
    p.fn("menu/modesel", """
scoreboard players set #has t.tmp 0
execute store result score #has t.tmp run function tinp:menu/ret {f:"mode:sys/ping"}
execute unless score #has t.tmp matches 1 run return run tellraw @s {"translate":"tinp.msg.nomode","fallback":"로비는 모드 데이터팩이 있어야 해요","color":"red"}
function tinp:menu/call {f:"mode:menu"}
""")
    p.fn("menu/lobbyme", """
scoreboard players set #has t.tmp 0
execute store result score #has t.tmp run function tinp:menu/ret {f:"mode:sys/ping"}
execute unless score #has t.tmp matches 1 run return run tellraw @s {"translate":"tinp.msg.nomode","fallback":"로비는 모드 데이터팩이 있어야 해요","color":"red"}
function tinp:menu/call {f:"mode:lobby_me"}
""")
    p.fn("menu/dfshop", """
scoreboard players set #has t.tmp 0
execute store result score #has t.tmp run function tinp:menu/ret {f:"df:sys/ping"}
execute unless score #has t.tmp matches 1 run return run tellraw @s {"translate":"tinp.msg.nodf","fallback":"VS 언데드 상점은 TINP_Defense 데이터팩이 있어야 해요","color":"red"}
function tinp:menu/call {f:"df:shop"}
""")
    L(p, "msg.nodf", "VS 언데드 상점은 TINP_Defense 데이터팩이 있어야 해요", "The Defense shop needs the TINP_Defense datapack")
    p.fn("menu/end1", f"""
tag @s add t.cf1
tag @s remove t.cf2
dialog show @s {dialog(p, L(p, "ui.g_end_q1", "게임을 끝낼까요?", "End the game?", bold=True, color="red"),
        [L(p, "ui.g_end_b1", "진행 중인 게임을 끝내고 모두 메인 로비로 이동해요", "Ends the running game and moves everyone to the main lobby")],
        [btn(L(p, "ui.g_yes", "예", "Yes", color="red"), "/trigger t.menu set 14"),
         btn(L(p, "ui.g_no", "아니요", "No", color="gray"), "/trigger t.menu set 10")])}
""")
    p.fn("menu/end2", f"""
execute unless entity @s[tag=t.cf1] run return run function tinp:menu/game
tag @s remove t.cf1
tag @s add t.cf2
dialog show @s {dialog(p, L(p, "ui.g_end_q2", "정말 끝낼까요? (마지막 확인)", "Really end it? (last check)", bold=True, color="dark_red"),
        [L(p, "ui.g_end_b2", "모든 플레이어의 게임이 끝나요 · 되돌릴 수 없어요", "The game ends for every player · this cannot be undone")],
        [btn(L(p, "ui.g_end_go", "끝내고 로비로", "End and go to the lobby", color="red"), "/trigger t.menu set 15"),
         btn(L(p, "ui.g_cancel", "취소", "Cancel", color="gray"), "/trigger t.menu set 10")])}
""")
    p.fn("menu/end3", """
execute unless entity @s[tag=t.cf2] run return run function tinp:menu/game
tag @s remove t.cf2
scoreboard players set #has t.tmp 0
execute store result score #has t.tmp run function tinp:menu/ret {f:"mode:sys/ping"}
execute unless score #has t.tmp matches 1 run return run tellraw @s {"translate":"tinp.msg.nomode","fallback":"로비는 모드 데이터팩이 있어야 해요","color":"red"}
tellraw @a [{"selector":"@s","color":"yellow"},{"translate":"tinp.msg.g_ended","fallback":" 님이 게임을 끝냈어요 · 모두 로비로 이동","color":"gray"}]
function tinp:menu/call {f:"mode:sys/end_lobby"}
""")
    L(p, "msg.nomode", "로비는 모드 데이터팩이 있어야 해요", "The lobby needs the mode datapack")
    L(p, "msg.g_ended", " 님이 게임을 끝냈어요 · 모두 로비로 이동", " ended the game · everyone goes to the lobby")
    # bot level (bot pack; its scoreboard bot.tmp #lv)
    p.fn("menu/botlv", """
scoreboard players set #has t.tmp 0
execute store result score #has t.tmp run function tinp:menu/ret {f:"bot:sys/ping"}
execute unless score #has t.tmp matches 1 run return run tellraw @s {"translate":"tinp.msg.nobot","fallback":"봇은 TINP_Bot 데이터팩이 있어야 해요","color":"red"}
data modify storage tinp:tmp bl set value {lv:2,on:"꺼짐",oc:"red"}
execute store result storage tinp:tmp bl.lv int 1 run scoreboard players get #lv bot.tmp
# on / off (2026-12-15 user request): the bot pack's "혼자일 때 봇" (#auto) or always (#force)
execute if score #auto bot.tmp matches 1 run data modify storage tinp:tmp bl.on set value "켜짐"
execute if score #force bot.tmp matches 1 run data modify storage tinp:tmp bl.on set value "켜짐"
execute if data storage tinp:tmp bl{on:"켜짐"} run data modify storage tinp:tmp bl.oc set value "green"
function tinp:menu/botlv_m with storage tinp:tmp bl
""")
    lv_body = {"translate": p.t("ui.g_botlv_now", "지금 난이도: %s", "Current level: %s"), "fallback": "지금 난이도: %s",
               "with": [{"text": "$(lv)", "color": "gold", "bold": True}], "color": "gray"}
    on_body = {"translate": p.t("ui.g_bot_now", "봇: %s (혼자일 때 맵에 봇이 나와요 · 결투전 자유 모드는 꺼져 있어도 봇 20마리)",
                                "Bots: %s (bots join when you are alone · the Duel free mode always has 20 bots)"),
               "fallback": "봇: %s (혼자일 때 맵에 봇이 나와요 · 결투전 자유 모드는 꺼져 있어도 봇 20마리)",
               "with": [{"text": "$(on)", "color": "$(oc)", "bold": True}], "color": "gray"}
    p.fn("menu/botlv_m", f"""$dialog show @s {dialog(p, L(p, "ui.g_botlv", "🤖 봇 난이도 설정", "🤖 Bot level", bold=True, color="red"),
        [on_body, lv_body, L(p, "ui.g_botlv_b", "난이도마다 봇이 쓰는 무기가 달라요 · 체력은 같아요 · 바꾸면 맵의 봇이 새로 나와요", "Each level gives the bots other weapons · same health · bots on the map come back with the new level")],
        [btn(L(p, "ui.g_bot_on", "▶ 봇 활성화", "▶ Bots on", color="green"), "/trigger t.menu set 34",
             L(p, "ui.g_bot_on_tip", "혼자일 때 맵에 봇이 나와요", "Bots join when you are alone")),
         btn(L(p, "ui.g_bot_off", "■ 봇 비활성화", "■ Bots off", color="red"), "/trigger t.menu set 35",
             L(p, "ui.g_bot_off_tip", "지금 있는 봇을 없애고 더 나오지 않아요", "Removes the bots and no more come")),
         btn(L(p, "ui.g_lv0", "0 · 근접", "0 · Melee", color="gray"), "/trigger t.menu set 30",
             L(p, "ui.g_lv0_tip", "근접 무기만 들고 달려와서 때려요 · 총을 쏘지 않아요", "Melee weapons only · runs at you and hits · never shoots")),
         btn(L(p, "ui.g_lv1", "1 · 쉬움", "1 · Easy", color="green"), "/trigger t.menu set 31",
             L(p, "ui.g_lv1_tip", "권총 · 기관단총 · 느린 사격 · 많이 빗나감", "Pistols, SMGs · slow fire · misses a lot")),
         btn(L(p, "ui.g_lv2", "2 · 보통", "2 · Normal", color="yellow"), "/trigger t.menu set 32",
             L(p, "ui.g_lv2_tip", "기관단총 · 돌격소총 · 산탄총", "SMGs, rifles, shotguns")),
         btn(L(p, "ui.g_lv3", "3 · 어려움", "3 · Hard", color="red"), "/trigger t.menu set 33",
             L(p, "ui.g_lv3_tip", "돌격소총 · 지정사수 소총 · 기관총 · 저격총 · 정확함", "Rifles, DMRs, LMGs, snipers · accurate")),
         btn(L(p, "ui.back", "메뉴로", "Back"), "/trigger t.menu set 12")], columns=2)}""")
    p.fn("menu/botlv_set", """
scoreboard players operation #blv t.tmp = #m t.tmp
scoreboard players remove #blv t.tmp 30
execute store result storage tinp:tmp bl.lv int 1 run scoreboard players get #blv t.tmp
data modify storage tinp:tmp bl.f set value "bot:level"
function tinp:menu/botlv_c with storage tinp:tmp bl
playsound minecraft:ui.button.click player @s ~ ~ ~ 0.6 1.2
function tinp:menu/botlv
""")
    p.fn("menu/botlv_c", "$function $(f) {lv:$(lv)}")
    p.fn("menu/bot_sw", """
execute if score #m t.tmp matches 34 run function tinp:menu/ret {f:"bot:on"}
execute if score #m t.tmp matches 35 run function tinp:menu/ret {f:"bot:off"}
playsound minecraft:ui.button.click player @s ~ ~ ~ 0.6 1.2
function tinp:menu/botlv
""")

    # ---------------------------------------------------------------- G key: password (claude), then the admin list
    # The typed text becomes part of a trigger name: only "claude" gives t.pwclaude, which exists. That trigger is
    # enabled only while the password window is open (30 s, or until it closes), so /trigger suggestions don't show it.
    p.json("data/tinp/dialog/gate.json", {
        "type": "minecraft:multi_action",
        "title": {"text": "🔒 관리자 메뉴", "color": "gold", "bold": True},
        "external_title": {"text": "There Is No Player 🔒"},
        "body": [{"type": "minecraft:plain_message", "contents": {"text": "비밀번호가 필요해요", "color": "gray"}}],
        "columns": 1, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [btn({"text": "🔑 비밀번호 입력", "color": "gold"}, "/trigger t.menu set 900")]})
    p.json("data/tinp/dialog/pw.json", {
        "type": "minecraft:multi_action",
        "title": {"text": "🔑 비밀번호", "color": "gold", "bold": True},
        "body": [{"type": "minecraft:plain_message", "contents": {"text": "관리자 메뉴 비밀번호를 입력하세요", "color": "gray"}}],
        "inputs": [{"type": "minecraft:text", "key": "pw", "label": {"text": "비밀번호"}, "width": 200, "max_length": 32}],
        "columns": 1, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [{"label": {"text": "✔ 확인", "color": "green"}, "width": 200,
                     "action": {"type": "minecraft:dynamic/run_command", "template": "/trigger t.pw$(pw) set 1"}}],
        "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200,
                        "action": {"type": "minecraft:run_command", "command": "/trigger t.menu set 901"}}})
    p.fn("menu/pw_ask", """
scoreboard players enable @s t.pwclaude
scoreboard players set @s t.pwt 600
dialog show @s tinp:pw
""")
    p.fn("menu/pw_lock", """
scoreboard players reset @s t.pwclaude
scoreboard players set @s t.pwt 0
""")
    # player/tick: right password, or the window timed out
    p.fn("menu/pw_tick", """
execute if score @s t.pwclaude matches 1.. run return run function tinp:menu/pw_ok
scoreboard players remove @s t.pwt 1
execute if score @s t.pwt matches ..0 run function tinp:menu/pw_lock
""")
    p.fn("menu/pw_ok", """
function tinp:menu/pw_lock
tag @s add t.admin
playsound minecraft:block.iron_door.open player @s ~ ~ ~ 0.8 1.2
dialog show @s tinp:admin
""")
    p.fn("menu/locked", 'tellraw @s {"translate":"tinp.msg.admin_only","fallback":"관리자 메뉴(G키, 비밀번호)에서만 쓸 수 있어요","color":"red"}')
    L(p, "msg.admin_only", "관리자 메뉴(G키, 비밀번호)에서만 쓸 수 있어요", "Only from the admin menu (G key, password)")
    p.json("data/tinp/dialog/admin_tinp.json", json.loads(dialog(p, title, [L(p, "ui.admin_b", "관리자 메뉴 · 맵 · 자기장 · 봇 · 무기 · 스킬", "Admin menu · maps · zone · bots · weapons · skills")], acts)) | {
        "external_title": {"text": "There Is No Player 관리"}})
    admin = [{"id": "tinp:admin_tinp", "required": False}, {"id": "mode:menu", "required": False}]
    admin += [{"id": f"{ns}:panel", "required": False} for ns in ("mode", "tmap", "timer", "kd", "shop", "rtp", "zone", "bomb", "bot", "inf", "cq", "df")]
    p.json("data/tinp/tags/dialog/admin.json", {"values": admin})
    p.json("data/tinp/dialog/admin.json", {
        "type": "minecraft:dialog_list", "title": {"text": "🔓 관리자 메뉴", "color": "gold", "bold": True},
        "dialogs": "#tinp:admin", "columns": 2, "button_width": 150,
        "pause": False, "can_close_with_escape": True,
        "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}})
    p.fn("menu/info", """
execute store result storage tinp:tmp ml.k int 1 run scoreboard players get #map t.sys
function tinp:menu/info_m with storage tinp:tmp ml
""")
    p.fn("menu/info_m", """
$data modify storage tinp:tmp mi.key set from storage tinp:maps list[{k:$(k)}].key
$data modify storage tinp:tmp mi.ko set from storage tinp:maps list[{k:$(k)}].ko
""")
    # 2026-12-15 (user report: the counts were old): map counts come from the built maps
    def _nk(kd):
        return sum(1 for m in metas if m["kind"] == kd and not m.get("tac"))
    kinds = [("m", 6, 99, L(p, "ui.kind_m", "중형 맵", "Medium maps", color="green"),
              L(p, "ui.kind_m_body", f"160×160칸 · {_nk('m')}종 · 일반 경기", f"160×160 · {_nk('m')} maps · regular games")),
             ("q", 7, 96, L(p, "ui.kind_q", "빠른 플레이 (소형)", "Quick play (small)", color="aqua"),
              L(p, "ui.kind_q_body", f"96×96칸 · {_nk('q')}종 · 금방 만나는 좁은 맵", f"96×96 · {_nk('q')} maps · tight, fast fights")),
             ("b", 8, 97, L(p, "ui.kind_b", "배틀로얄 (대형)", "Battle royale (large)", color="red"),
              L(p, "ui.kind_b_body", f"512×512칸 · {_nk('b')}종 · 보급 상자(우클릭) · 메뉴의 자기장 시작 · 짓는 데 15초쯤", f"512×512 · {_nk('b')} maps · supply crates (right-click) · start the zone from the menu · about 15 s to build"))]
    p.fn("menu/maps_d", f"""dialog show @s {dialog(p, L(p, "ui.maps", "맵 고르기", "Choose map", bold=True),
        [L(p, "ui.maps_body4", "고르면 맵만 새로 짓고 아무도 이동하지 않아요 (모드를 시작하거나 죽으면 새 맵으로 감)", "Builds the map without moving anyone (starting a mode or respawning takes you there)")],
        [btn(lab, f"/trigger t.menu set {tv}", body) for kd, tv, rv, lab, body in kinds], columns=1)}""")
    for kd, tv, rv, lab, body in kinds:
        map_btns = [btn(L(p, "ui.map_random", "무작위", "Random", color="yellow"), f"/trigger t.menu set {rv}")]
        for i, m in enumerate(metas):
            if m["kind"] == kd and not m.get("tac"):          # 2026-12-24: tactical maps only through their modes
                map_btns.append(btn({"translate": f"tinp.map.{m['key']}", "fallback": m["ko"]}, f"/trigger t.menu set {100 + i + 1}"))
        map_btns.append(btn(L(p, "ui.back_maps", "맵 종류로", "Back"), "/trigger t.menu set 2"))
        p.fn(f"menu/maps_{kd}", f"dialog show @s {dialog(p, dict(lab, bold=True), [body], map_btns, columns=3)}")
    help_lines = [L(p, "help.1", "사격: 우클릭 (누르고 있으면 연사) · 조준: 웅크리기", "Fire: right-click (hold for auto) · Aim: sneak"),
                  L(p, "help.2", "재장전: F, 또는 탄창이 비었을 때 우클릭", "Reload: F, or right-click with an empty magazine"),
                  L(p, "help.3", "무기 버리기: Q (바닥의 무기는 주울 수 있어요)", "Drop weapon: Q (weapons on the ground can be picked up)"),
                  L(p, "help.4", "메뉴: 인벤토리(E) 오른쪽 위의 메뉴 아이템 클릭, 또는 ESC 화면의 There Is No Player 버튼", "Menu: click the menu item at the top right of your inventory (E), or the There Is No Player button on the ESC screen")]
    p.fn("menu/help", f"""dialog show @s {dialog(p, L(p, "ui.help", "도움말", "Help", bold=True), help_lines,
        [btn(L(p, "ui.back", "메뉴로", "Back"), "/trigger t.menu set 1")])}""")
    p.fn("menu/act", """
tag @s add t.tmo
scoreboard players operation #m t.tmp = @s t.menu
scoreboard players set @s t.menu 0
execute if score #m t.tmp matches 1 run return run function tinp:menu/open
execute if score #m t.tmp matches 10 run return run function tinp:menu/game
execute if score #m t.tmp matches 11 run return run function tinp:menu/train
execute if score #m t.tmp matches 12 run return run function tinp:menu/settings
execute if score #m t.tmp matches 13 run return run function tinp:menu/end1
execute if score #m t.tmp matches 14 run return run function tinp:menu/end2
execute if score #m t.tmp matches 15 run return run function tinp:menu/end3
execute if score #m t.tmp matches 16 run return run function tinp:menu/botlv
execute if score #m t.tmp matches 17 run return run function tinp:menu/dfshop
execute if score #m t.tmp matches 18 run return run function tinp:menu/modesel
execute if score #m t.tmp matches 19 run return run function tinp:menu/lobbyme
execute if score #m t.tmp matches 30..33 run return run function tinp:menu/botlv_set
execute if score #m t.tmp matches 34..35 run return run function tinp:menu/bot_sw
execute if score #m t.tmp matches 900 run return run function tinp:menu/pw_ask
execute if score #m t.tmp matches 901 run return run function tinp:menu/pw_lock
# admin menu only (G key + password)
execute unless entity @s[tag=t.admin] if score #m t.tmp matches 2 run return run function tinp:menu/locked
execute unless entity @s[tag=t.admin] if score #m t.tmp matches 4..8 run return run function tinp:menu/locked
execute unless entity @s[tag=t.admin] if score #m t.tmp matches 51..60 run return run function tinp:menu/locked
execute unless entity @s[tag=t.admin] if score #m t.tmp matches 71 run return run function tinp:menu/locked
execute unless entity @s[tag=t.admin] if score #m t.tmp matches 96..199 run return run function tinp:menu/locked
execute if score #m t.tmp matches 2 run return run function tinp:menu/maps_d
execute if score #m t.tmp matches 3 run return run function tinp:menu/refill
execute if score #m t.tmp matches 4 if score #mapready t.sys matches 1 run return run function tinp:arena/to_spot
execute if score #m t.tmp matches 5 run return run function tinp:br/zone
execute if score #m t.tmp matches 6 run return run function tinp:menu/maps_m
execute if score #m t.tmp matches 7 run return run function tinp:menu/maps_q
execute if score #m t.tmp matches 8 run return run function tinp:menu/maps_b
execute if score #m t.tmp matches 96..98 run return run function tinp:menu/map_random
execute if score #m t.tmp matches 70 run return run function tinp:menu/help
execute if score #m t.tmp matches 71 run return run function tinp:menu/bots
execute if score #m t.tmp matches 51..60 run return run function tinp:br/pick
execute if score #m t.tmp matches 99 run return run function tinp:menu/map_random
execute if score #m t.tmp matches 101..199 run return run function tinp:menu/setmap
""")
    p.fn("menu/refill", """
function tinp:give/refill_all
playsound minecraft:item.armor.equip_iron player @s ~ ~ ~ 0.8 1.3
""")
    p.fn("menu/setmap", """
execute if score #pend t.sys matches 1 run return run tellraw @s {"translate":"tinp.msg.busy","fallback":"맵을 짓는 중이에요","color":"red"}
scoreboard players operation #map t.sys = #m t.tmp
scoreboard players remove #map t.sys 100
scoreboard players set #maprand t.sys 0
function tinp:menu/info
function tinp:menu/map_say with storage tinp:tmp mi
# 2026-12-14 user request: changing the map from the menu moves nobody (arena/ready reads #notp)
scoreboard players set #notp t.sys 1
function tinp:arena/go
""")
    L(p, "msg.busy", "맵을 짓는 중이에요", "A map is being built")
    p.fn("menu/map_random", """
execute if score #pend t.sys matches 1 run return run tellraw @s {"translate":"tinp.msg.busy","fallback":"맵을 짓는 중이에요","color":"red"}
scoreboard players set #maprand t.sys 1
execute if score #m t.tmp matches 96 run scoreboard players set #maprand t.sys 2
execute if score #m t.tmp matches 97 run scoreboard players set #maprand t.sys 3
scoreboard players set #notp t.sys 1
function tinp:arena/go
scoreboard players set #maprand t.sys 0
function tinp:menu/info
function tinp:menu/map_say with storage tinp:tmp mi
""")
    p.fn("menu/map_say", """
$tellraw @a [{"translate":"tinp.msg.map2","fallback":"\\"%s\\" 맵으로 변경되었습니다.","with":[{"translate":"tinp.map.$(key)","fallback":"$(ko)","color":"gold"}],"color":"yellow"}]
""")
    L(p, "msg.map2", '"%s" 맵으로 변경되었습니다.', 'Map changed to "%s".')


# ------------------------------------------------------------------ weapon selection (free)
def _weapons_menu(p):
    # 2026-12-15 (user request): hovering a weapon / class button shows what it is like
    CLS_TIP = {"pistol": ("보조무기(3번 칸) · 가볍고 빠르게 꺼냄 · 탄창이 작음", "Secondary (slot 3) · light and quick · small magazine"),
               "smg": ("주무기(2번 칸) · 연사가 아주 빠름 · 가까운 거리에서 강함", "Primary (slot 2) · very fast fire · strong up close"),
               "rifle": ("주무기 · 연사 · 중거리에서 두루 강함", "Primary · automatic · good at mid range"),
               "dmr": ("주무기 · 반자동 · 한 발이 강함 · 중·장거리", "Primary · semi-auto · hard hits · mid to long range"),
               "sniper": ("주무기 · 한 발이 아주 강함 · 웅크리면 조준경 · 연사가 느림", "Primary · very hard hits · sneak to scope · slow fire"),
               "shotgun": ("주무기 · 한 번에 여러 알 · 가까울수록 강함", "Primary · many pellets at once · deadly up close"),
               "lmg": ("주무기 · 큰 탄창 · 오래 쏘기 · 재장전이 느림", "Primary · big magazine · long bursts · slow reload"),
               "special": ("주무기 · 전격 · 레이저 · 화염 같은 특수 효과", "Primary · shock, laser, fire and other effects"),
               "launcher": ("주무기 · 폭발 투사체 · 범위 피해 · 나도 다칠 수 있음", "Primary · explosive projectiles · area damage · can hurt you"),
               "melee": ("근접 무기(1번 칸) · 탄약 없음 · 가까이 붙어서 공격", "Melee (slot 1) · no ammo · hit from close by")}
    cls_btns = []
    for ci, c in enumerate(CLASS_ORDER):
        ct = CLS_TIP.get(c)
        cls_btns.append(btn({"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c]}, f"/trigger t.buy set {201 + ci}",
                            L(p, f"ui.clstip.{c}", ct[0], ct[1]) if ct else None))
        acts = []
        for w in (w for w in WEAPONS if w.cls == c):
            stat = {"translate": "tinp.lore.stat" if w.mag else "tinp.lore.melee", "fallback": "",
                    "with": [f"{w.dmg / 10:g}" + (f"×{w.pel}" if w.pel > 1 else ""), f"{w.head / 10:g}"] + ([str(w.mag)] if w.mag else [])}
            tip = [stat] + [x for i, line in enumerate(w.desc)
                            for x in ({"text": "\n"}, {"translate": f"tinp.wd.{w.key}.{i}", "fallback": line, "color": "gray"})]
            # 2026-12-16 fix: weapons 252.. are t.buy 4000 + id (300..309 were also the skill list (300) and the
            # skills 1..9 (301..309): picking one of those skills gave the weapon of the same number)
            acts.append(btn({"translate": f"tinp.w.{w.key}", "fallback": w.ko}, f"/trigger t.buy set {w.id if w.id < 252 else 4000 + w.id}", tip))
        acts.append(btn(L(p, "ui.back_w", "무기 목록으로", "Back"), "/trigger t.buy set 200"))
        p.fn(f"buy/page_{201 + ci}", f"dialog show @s {dialog(p, {'translate': f'tinp.cls.{c}', 'fallback': CLASS_KO[c], 'bold': True}, [L(p, 'ui.slot_body', '같은 칸의 무기는 바뀝니다 (근접 1번 · 주무기 2번 · 보조무기 3번)', 'Replaces the weapon in the same slot (melee 1 · primary 2 · secondary 3)')], acts, columns=2)}")
    # 2026-12-24 (user request "훈련장에도 신규 특수무기들을 넣어주고"): ★ special weapons (weapons.SPEC_RANGE), page 211,
    # t.buy 4000 + id; given only in the shooting range (tag md.inr) - elsewhere they stay out of every pick
    from weapons import ALL_WEAPONS as _ALLW
    sacts = []
    for w in (w for w in _ALLW if getattr(w, "spec", False)):
        tip = [x for i, line in enumerate(w.desc) for x in (({"text": "\n"},) if i else ()) + ({"translate": f"tinp.wd.{w.key}.{i}", "fallback": line, "color": "gray"},)]
        sacts.append(btn({"translate": f"tinp.w.{w.key}", "fallback": w.ko, "color": "gold"}, f"/trigger t.buy set {4000 + w.id}", tip))
    sacts.append(btn(L(p, "ui.back_w", "무기 목록으로", "Back"), "/trigger t.buy set 200"))
    p.fn("buy/page_211", f"dialog show @s {dialog(p, L(p, 'ui.spec_w', '★ 특수 무기', '★ Special weapons', bold=True, color='gold'), [L(p, 'ui.spec_body', '사격장에서만 받을 수 있어요 · 게임에서는 무작위 무기 모드와 증강에서 가끔 나와요', 'Only in the shooting range · in games they show up now and then in random-weapon modes and from augments')], sacts, columns=2)}")
    cls_btns.append(btn(L(p, "ui.spec_w", "★ 특수 무기", "★ Special weapons", color="gold"), "/trigger t.buy set 211",
                        L(p, "ui.spec_tip", "사격장 전용 · 다른 게임의 유명한 무기를 오마주한 12종", "Shooting range only · 12 homages to famous game weapons")))
    p.fn("buy/weapon_spec", f"""
execute unless entity @s[tag=md.inr] run return run tellraw @s {{"translate":"{p.t("msg.spec_range", "★ 특수 무기는 사격장에서만 받을 수 있어요", "★ Special weapons can only be taken in the shooting range")}","fallback":"★ 특수 무기는 사격장에서만 받을 수 있어요","color":"red"}}
scoreboard players remove #b t.tmp 4000
function tinp:buy/weapon
function tinp:give/refill_all
""")
    tools = [btn({"translate": f"tinp.tool.{key}", "fallback": ko}, f"/trigger t.buy set {tid}",
                 {"translate": p.t("ui.tooltip_t", "투척물 · 우클릭으로 던짐 · 최대 %s개", "Throwable · right-click to throw · up to %s"),
                  "fallback": f"투척물 · 우클릭으로 던짐 · 최대 {mx}개", "with": [str(mx)]}) for tid, key, ko, en, price, mx in TOOLS]
    p.fn("buy/main", f"dialog show @s {dialog(p, L(p, 'ui.buy', '무기 고르기', 'Choose weapons', bold=True), [L(p, 'ui.buy_free', '모두 무료', 'All free')], cls_btns + tools, columns=2)}")
    p.fn("buy/dlg_later", "$scoreboard players set @s t.dlgk $(k)\nscoreboard players set @s t.dlgw 3")
    p.fn("buy/dlg_tick", """
scoreboard players remove @s t.dlgw 1
execute if score @s t.dlgw matches 1.. run return 0
execute if score @s t.dlgk matches 1 run function tinp:buy/skills
execute if score @s t.dlgk matches 2 run function tinp:buy/skills2
execute if score @s t.dlgk matches 10..29 run function tinp:att/dlg
scoreboard players set @s t.dlgk 0
""")
    p.fn("buy/act", """
scoreboard players operation #b t.tmp = @s t.buy
scoreboard players set @s t.buy 0
execute if score #b t.tmp matches 200 run return run function tinp:buy/main
execute if score #b t.tmp matches 201..210 store result storage tinp:tmp bp.p int 1 run scoreboard players get #b t.tmp
execute if score #b t.tmp matches 201..210 run return run function tinp:buy/page with storage tinp:tmp bp
execute if score #b t.tmp matches 211 run return run function tinp:buy/page_211
execute if score #b t.tmp matches 701..799 run return run function tinp:kit/pick
# 2026-12-24: attachments (menu 6000..6099, attachment item -> hotbar gun 6100..6108)
execute if score #b t.tmp matches 6098 run return run function tinp:arm/save_held
execute if score #b t.tmp matches 6099 run return run function tinp:att/menu_set
execute if score #b t.tmp matches 6000..6119 run return run function tinp:att/menu_set
execute if score #b t.tmp matches 6150..6160 run return run function tinp:att/ui_req
execute if score #b t.tmp matches 6170..6179 run return run function tinp:arm/cls_req
execute if score #b t.tmp matches 20000..89999 run return run function tinp:arm/set
execute if score #b t.tmp matches 6200..6208 run return run function tinp:att/item_apply
execute if score #b t.tmp matches 700 run return run function tinp:kit/menu
execute if score #kitmode t.sys matches 1..4 if score #b t.tmp matches 1..119 run return run function tinp:kit/no
execute if score #kitmode t.sys matches 1..4 if score #b t.tmp matches 4252..4349 run return run function tinp:kit/no
execute if score #kitmode t.sys matches 1..4 if score #b t.tmp matches 4410..4421 run return run function tinp:kit/no
execute if score #kitmode t.sys matches 1..4 if score #b t.tmp matches 246..251 run return run function tinp:kit/no
execute if score #kitmode t.sys matches 1..4 if score #b t.tmp matches 160..198 run return run function tinp:kit/no
execute if score #kitmode t.sys matches 1..4 if score #b t.tmp matches 451..456 run return run function tinp:kit/no
execute if score #b t.tmp matches 451..456 run return run function tinp:sup/buy2
execute if score #b t.tmp matches 1..119 run return run function tinp:buy/weapon
execute if score #b t.tmp matches 4252..4349 run return run function tinp:buy/weapon_hi
execute if score #b t.tmp matches 4410..4421 run return run function tinp:buy/weapon_spec
execute if score #b t.tmp matches 246..251 run return run function tinp:buy/tool
# 2026-12-15 (user report: from the G-key training menu the skill list often did not open): shown 3 ticks later, so
# the menu that sent the click has closed first (buy/dlg_tick)
execute if score #b t.tmp matches 300 run return run function tinp:buy/dlg_later {k:1}
execute if score #b t.tmp matches 301..399 run return run function tinp:buy/skill
execute if score #b t.tmp matches 500 run return run function tinp:buy/dlg_later {k:2}
execute if score #b t.tmp matches 501..599 run return run function tinp:buy/skill2
execute if score #b t.tmp matches 1099..1199 run return run function tinp:buy/skill
execute if score #b t.tmp matches 2099..2199 run return run function tinp:buy/skill2
execute if score #b t.tmp matches 3901..3919 run return run function tinp:buy/skcat
execute if score #b t.tmp matches 400 run return run function tinp:sup/menu
execute if score #b t.tmp matches 160..194 run return run function tinp:sup/buy
execute if score #b t.tmp matches 196..198 run return run function tinp:sup/buy
execute if score #b t.tmp matches 801..804 run return run function tinp:aug/act
""")
    p.fn("buy/page", "$function tinp:buy/page_$(p)")
    p.fn("buy/weapon_hi", "scoreboard players remove #b t.tmp 4000\nfunction tinp:buy/weapon")
    p.fn("buy/weapon", """
execute store result storage tinp:tmp bw.id int 1 run scoreboard players get #b t.tmp
function tinp:give/w with storage tinp:tmp bw
playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 0.8 1.4
""")
    lines = []
    for tid, key, ko, en, price, mx in TOOLS:
        lines.append(f"execute if score #b t.tmp matches {tid} store result score @s t.g{tid} run clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{tid}}}] 0")
        lines.append(f"execute if score #b t.tmp matches {tid} if score @s t.g{tid} matches {mx}.. run return run tellraw @s {{\"translate\":\"tinp.msg.full2\",\"fallback\":\"이미 최대 개수(%s개)를 가지고 있어요\",\"with\":[\"{mx}\"],\"color\":\"red\"}}")
        lines.append(f"execute if score #b t.tmp matches {tid} run function tinp:give/t{tid}")
    p.fn("buy/tool", "\n".join(lines) + "\nplaysound minecraft:item.armor.equip_chain player @s ~ ~ ~ 0.8 1.4")
    L(p, "msg.full", "더 가질 수 없어요", "You can't carry more")
    L(p, "msg.full2", "이미 최대 개수(%s개)를 가지고 있어요", "You already carry the maximum (%s)")
