"""Variant modes 변형 모드 (2026-12-16: listed in the mode pack's 🕹 아케이드 존 and merged into the final datapack again -
user: "변형 모드들을 기존 데이터팩에 통합시켜줘"; 32 혼돈 데스매치 added, 스피드업 kill rewards).
Variant modes pack 변형 모드 (TINP_Variants_datapack, namespace vx, needs There Is No Player + the mode pack).
Added 2026-12-16 (user request: 원 샷, 원 킬, "변형 PVP나 배틀로얄 규칙을 응용하여 2~3개", 인질전 · 방어전 · 스피드업,
then "변형 모드들도 별도 데이터팩으로 일단 나눠줘"). Shipped as its own zip, also next to the final editions
(out/final/<ver>/<lang>/TINP_Variants_datapack.zip) - not merged into the all-in-one datapack.

Every variant is a base game of the mode pack plus hooks (the mode pack calls them dynamically, nothing happens
without this pack):
- vx:start {v,mode,kind}: #vxq md.tmp = v, then mode:start {mode,kind}. mode:start copies it to #vx md.tmp.
- vx:hook/flags (in mode:start, before new_game), vx:hook/go (end of mode:sys/go), vx:hook/spawn (as a player who
  respawned or joined late), vx:hook/tick (every tick while the game runs), vx:hook/again (the end menu's 다시 시작).
- #vxnr md.tmp 1: no deathmatch regeneration. #vxw md.tmp 1: this pack decides the winner (team variants).
  #vxg md.tmp = kill goal of the deathmatch variants (mode:sys/chk_goal).
- vx:sys/tick cleans up by itself once the game is over (vx:sys/halt): bossbars, hostage / cores, haste.

Variants (v = number):
 25 원 샷, 원 킬   deathmatch (1), only the one-shot pistol (TINP weapon 310: 1 round, 9 spare, 5 s reload, 999)
 26 셔플 모드 deathmatch (1), one shared random weapon for everyone, a new one every 45 s (knife always)
 27 흡혈 데스매치 deathmatch (1), no regeneration, every kill heals fully + absorption
 28 스페이스 모드 결투전 solo (13), jump boost always, slow falling while standing on something
 29 인질전        team deathmatch (2): red escorts the hostage (blue side) to the extraction point (red side);
                  blue wins when the time runs out
 30 방어전        team deathmatch (2): each team has a core on its side; enemies standing next to it with no
                  defender there wear it down; a destroyed core loses, at the end of the time more HP wins
 31 스피드업      deathmatch (1) at double speed: movement ×2, fire rate and reload ×2 (TINP t.rapid), the game
                  clock (time limit, respawn wait) ×2. (/tick rate needs permission level 3: datapacks can't)
"""
import json

from extra import _base, _help, _panel, mode_desc, desc_prep

PACKS = {"vx": ("TINP_Variants_datapack.zip", "TINP 변형 모드", "/function vx:help")}

# v, base mode, sizes (kinds: 2 small, 1 medium, 4 large), title, colour, menu tooltip, goal (kills) default,
# time default (minutes), description lines (placeholders until the user sends theirs; 25 is the user's)
VARIANTS = [
    (25, 1, (2, 1), "💥 원 샷, 원 킬", "red", "탄창 1발 · 예비탄 15발 · 장전 5초 · 피해 999 권총 하나만 · 개인 데스매치", 15, 10,
     ["한 발짜리 권총, 한 방의 데미지."]),
    (26, 1, (2, 1, 4), "🎰 셔플 모드", "light_purple", "45초마다 모두의 무기가 같은 무작위 무기로 바뀜 (칼은 늘 있음) · 개인 데스매치", 20, 10,
     ["45초마다 모두의 무기가 같은 무작위 무기로 바뀝니다."]),
    (27, 1, (2, 1, 4), "🩸 흡혈 데스매치", "dark_red", "체력이 저절로 회복되지 않음 · 처치하면 체력을 모두 회복 + 흡수 체력 · 부활할 때마다 무작위 장비", 20, 10,
     ["체력이 저절로 회복되지 않습니다. 적을 처치해 체력을 되찾으세요."]),
    (28, 13, (3,), "🪶 스페이스 모드", "aqua", "결투전 솔로 + 낮은 중력: 높이 뛰고 천천히 떨어짐 · 마지막 1명", 0, 0,
     ["중력이 약해졌습니다. 높이 뛰어 최후의 1인이 되세요."]),
    (29, 2, (2, 1, 4), "🧑 인질전", "gold", "레드: 블루 진영의 인질에게 다가가 데려와 레드 진영의 탈출 지점까지 호송 · 블루: 시간이 끝날 때까지 막기 · 죽으면 3초 뒤 부활", 0, 5,
     ["레드 팀은 인질을 탈출 지점까지 호송하세요.", "블루 팀은 시간이 끝날 때까지 막아내세요."]),
    (30, 2, (2, 1, 4), "🏰 방어전", "dark_aqua", "팀마다 자기 진영에 코어 · 상대 코어 옆에 서 있으면 코어가 깎임(지키는 사람이 있으면 멈춤) · 코어를 부수면 승리 · 죽으면 3초 뒤 부활", 0, 10,
     ["우리 코어를 지키고 상대 코어를 파괴하세요.", "시간이 끝나면 코어 체력이 많은 팀이 승리합니다."]),
    # 2026-12-16 (user request): + every kill gives a random weapon, or (low chance) a random skill that never recharges
    (31, 1, (2, 1, 4), "⚡ 스피드업", "yellow", "이동 속도 2배 · 연사 · 장전 2배 · 시간 제한과 부활 대기가 2배로 빠르게 흐름 · 처치할 때마다 무작위 무기, 낮은 확률로 무작위 스킬(충전 없음) · 개인 데스매치", 25, 10,
     ["모든 것이 두 배로 빠릅니다. 이동, 연사, 장전, 시간까지.", "처치할 때마다 무작위 무기, 운이 좋으면 무작위 스킬을 얻습니다."]),
    # 2026-12-16 (user request, text from the user): supermix (11) + two random skills, 1 s recharge, kill requirement
    # -75 %, the one-shot pistol can come with the random weapons (the only mode where it does)
    (32, 11, (2, 1, 4), "🌪 혼돈 데스매치", "dark_purple", "스킬 칸 2개(무작위 스킬 2개로 시작) · 스킬 충전 무조건 1초 · 스킬별 요구 킬 75% 감소 · 처치할 때마다 증강 · 무작위 무기에 원 샷, 원 킬 권총도 나옴 · 개인전", 20, 10,
     ["스킬 쿨타임 1초, 스킬 두개, 증강, 한 방 권총까지."]),
    # 2026-12-18 (user request: "대규모로 좀 많이"): one weapon class only (WKIT), a new random one at every respawn
    (33, 1, (2, 1, 4), "🔪 “칼” 전", "gray", "근접 무기만 · 부활할 때마다 무작위 근접 무기 · 개인 데스매치", 15, 10,
     ["총은 없습니다. 근접 무기 하나로 싸우세요."]),
    (34, 1, (2, 1, 4), "🔫 권총잡이", "white", "칼 + 권총만 · 부활할 때마다 무작위 권총 · 개인 데스매치", 20, 10,
     ["주무기 없이 권총 하나로 승부하세요."]),
    (35, 1, (2, 1), "💥 브레이커스", "gold", "칼 + 산탄총만 · 부활할 때마다 무작위 산탄총 · 개인 데스매치", 20, 10,
     ["가까이 붙어서 한 방에 끝내세요."]),
    (36, 1, (1, 4), "🧨 폭발물 장인들", "red", "칼 + 발사기만 · 부활할 때마다 무작위 발사기 · 개인 데스매치", 15, 10,
     ["모두가 폭발물을 듭니다. 발밑을 조심하세요."]),
]
# 33..36: v -> weapon classes of the random weapon (33 has no knife: the melee weapon is the weapon)
WKIT = {33: ("melee",), 34: ("pistol",), 35: ("shotgun",), 36: ("launcher",)}
DESC_TITLE = {32: "혼돈 데스매치 개인전"}
HASTE_SKILL = 15                      # % of haste kills that give a skill instead of a weapon
CHAOS_VERDICT = 20                    # % of chaos spawns that get the one-shot pistol in the pistol slot
BY_V = {r[0]: r for r in VARIANTS}
RULE_TRIGGERS = []
KIND_NAME = {2: ("소형 맵 · 64×64", "green"), 1: ("중형 맵 · 128×128", "yellow"), 4: ("대형 맵 · 256×256", "red")}
SIZE_CODE = {2: 1, 1: 2, 4: 3}        # vx.act = v * 10 + this
ZONE_MIN = (5, 10, 15)                # 스페이스 모드: zone time choices (vx.act 281..283)
# the mode pack's 아케이드 존 lists these (button = /trigger vx.act set v*10) and its 목표 · 시간 menu these rows
ARCADE = [(v, t, c, tip + " · 맵: " + (" · ".join(KIND_NAME[k][0].split(" ")[0] for k in kinds) if base != 13 else "초대형(결투전)"))
          for v, base, kinds, t, c, tip, g, tm, tx in VARIANTS]
# 2026-12-25 (user: 흡혈 · 혼돈 데스매치 삭제 -> only hidden from the menus)
HIDDEN = (27, 32)
RULE_ROWS = [(v, t, c) for v, base, kinds, t, c, tip, g, tm, tx in VARIANTS if (g or tm) and v not in HIDDEN]
GOALS = (5, 10, 15, 20, 25, 30, 40, 50)
TIMES = (0, 3, 5, 8, 10, 15, 20, 30)
CORE_HP = 120
HOS_RETURN = 400                      # a dropped hostage goes home after 20 s


def _b(label, code, color="white", tip=None, w=150):
    d = {"label": {"text": label, "color": color}, "width": w,
         "action": {"type": "minecraft:run_command", "command": f"/trigger vx.act set {code}"}}
    if tip:
        d["tooltip"] = {"text": tip}
    return d


def _dlg(title, color, body, acts, cols=2, back=None):
    d = {"type": "minecraft:multi_action", "title": {"text": title, "color": color, "bold": True},
         "body": [{"type": "minecraft:plain_message", "width": 310, "contents": {"text": t, "color": "gray"}}
                  for t in body.split("\n")],
         "columns": cols, "pause": False, "after_action": "close", "can_close_with_escape": True, "actions": acts}
    d["exit_action"] = ({"label": {"text": back, "color": "gray"}, "width": 200,
                         "action": {"type": "minecraft:run_command", "command": f"/trigger md.act set {87 if back.endswith('존') else 390}"}} if back
                        else {"label": {"text": "닫기", "color": "gray"}, "width": 200})
    return d


def vx(p):
    _base(p, "vx", *PACKS["vx"][1:])
    F = p.fn
    goal_defaults = [f"execute unless score #g{v} vx.tmp matches 1.. run scoreboard players set #g{v} vx.tmp {g}"
                     for v, *_r in VARIANTS for g in [BY_V[v][6]] if g]
    time_defaults = [f"execute unless score #t{v} vx.tmp matches 0.. run scoreboard players set #t{v} vx.tmp {t}"
                     for v, *_r in VARIANTS for t in [BY_V[v][7]] if BY_V[v][7] or BY_V[v][6]]
    F("vx:sys/load", "\n".join([
        "scoreboard objectives add vx.tmp dummy",
        "scoreboard objectives add vx.act trigger",
        "scoreboard objectives add vx.kp dummy",
        "scoreboard objectives add vx.hp dummy",
        # objectives of the mode pack / TINP read here (each pack adds what it reads)
        "scoreboard objectives add md.tmp dummy",
        "scoreboard objectives add md.k playerKillCount",
        "scoreboard objectives add md.rsp dummy",
        "scoreboard objectives add t.sys dummy",
        "scoreboard players set #1200 vx.tmp 1200",
        "scoreboard players set #20 vx.tmp 20",
        "scoreboard players set #2 vx.tmp 2",
        "scoreboard players set #4 vx.tmp 4",
        "scoreboard objectives add vx.q1 dummy",
        "scoreboard objectives add vx.q2 dummy",
        "scoreboard objectives add t.sk dummy", "scoreboard objectives add t.sk2 dummy",
        "scoreboard objectives add t.skd dummy", "scoreboard objectives add t.s2d dummy",
        "scoreboard objectives add t.skq dummy", "scoreboard objectives add t.s2q dummy",
        "scoreboard objectives add t.skc dummy", "scoreboard objectives add t.skx dummy",
        "scoreboard objectives add t.swa dummy"] +
        [f"scoreboard objectives add vx.rg{r[0]} trigger" for r in VARIANTS if r[6]] +
        [f"scoreboard objectives add vx.rt{r[0]} trigger" for r in VARIANTS if r[6] or r[7]] + goal_defaults + time_defaults))
    F("vx:sys/ping", "return 1")
    F("vx:sys/call", "$function $(f)")
    F("vx:sys/tick", """
scoreboard players enable @a vx.act
execute as @a[scores={vx.act=1..}] run function vx:sys/act
function vx:sys/rules_enable
execute as @a run function vx:sys/rule_in
# a variant game is over (or another game started): clean up once
execute if score #on vx.tmp matches 1 unless score #st md.tmp matches 2 run function vx:sys/halt
execute if score #on vx.tmp matches 1 unless score #vx md.tmp matches 25.. run function vx:sys/halt
""")
    F("vx:sys/mk", "$summon minecraft:marker $(cx) 120 $(cz) {Tags:[\"vx.e\",\"vx.new\"]}")
    F("vx:sys/halt", """
scoreboard players set #on vx.tmp 0
bossbar remove vx:rlt
bossbar remove vx:time
bossbar remove vx:cr
bossbar remove vx:cb
kill @e[tag=vx.e]
tag @a remove vx.car
execute if score #hst vx.tmp matches 1 run function vx:haste/off
""")

    # ------------------------------------------------------------------ menu
    for v, base, kinds, title, col, tip, g, t, texts in VARIANTS:
        if base == 13:
            sa = [_b(f"자기장 {m}분", v * 10 + 1 + i, "red", f"자기장이 {m}분 동안 줄어듦", w=200) for i, m in enumerate(ZONE_MIN)]
            body = "결투전 자기장 시간"
        else:
            sa = [_b(KIND_NAME[k][0], v * 10 + SIZE_CODE[k], KIND_NAME[k][1], w=260) for k in kinds]
            body = "어느 크기의 맵에서 할까요? 고른 크기의 맵 중 하나가 무작위로 골라져요"
        p.json(f"data/vx/dialog/m{v}.json", _dlg(title, col, f"{tip}\n{body}", sa, cols=1, back="← 모드 선택"))
    # 2026-12-16 (user: "변형 모드들을 기존 데이터팩에 통합"): the menu is the mode pack's 아케이드 존
    F("vx:menu", "dialog show @s mode:menu")
    # vx.act: 1 menu · v*10 mode dialog · v*10+1..3 start · 900 rules · 910+ presets
    act = ["scoreboard players operation #a vx.tmp = @s vx.act", "scoreboard players set @s vx.act 0",
           "execute if score #a vx.tmp matches 1 run return run dialog show @s mode:menu",
           "execute if score #a vx.tmp matches 900..999 run return run function vx:sys/rule",
           "execute if score #a vx.tmp matches 1000..2999 run return run function vx:sys/rule2"]
    for v, base, kinds, title, col, tip, g, t, texts in VARIANTS:
        act.append(f"execute if score #a vx.tmp matches {v * 10} run return run dialog show @s vx:m{v}")
        if base == 13:
            for i, m in enumerate(ZONE_MIN):
                act.append(f"execute if score #a vx.tmp matches {v * 10 + 1 + i} run return run function vx:sys/br_go {{v:{v},sec:{m * 60}}}")
        else:
            for k in kinds:
                act.append(f"execute if score #a vx.tmp matches {v * 10 + SIZE_CODE[k]} run return run function vx:start {{v:{v},mode:{base},kind:{k}}}")
    F("vx:sys/act", "\n".join(act))
    # 결투전 base: the mode pack's zone time (#brm, seconds) and solo settings, like its own dialog would set them
    F("vx:sys/br_go", """
$scoreboard players set #brm md.tmp $(sec)
scoreboard players set #tsz md.tmp 0
scoreboard players set #tbr md.tmp 0
$function vx:start {v:$(v),mode:13,kind:3}
""")
    F("vx:start", """
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임이 진행 중이에요 · 끝난 뒤에 시작해 주세요","color":"red"}
$data modify storage vx:tmp last set value {v:$(v),mode:$(mode),kind:$(kind)}
$scoreboard players set #vxq md.tmp $(v)
$function vx:sys/call {f:"mode:start {mode:$(mode),kind:$(kind)}"}
""")
    F("vx:hook/again", "function vx:start with storage vx:tmp last")

    # ------------------------------------------------------------------ goals / times
    # one page per mode, opened from the mode pack's 목표 · 시간 menu (vx.act 900 + v); presets vx.act 1000 + 40 v + j
    # (goal) / + 20 + j (time); typed numbers: triggers vx.rg<v> / vx.rt<v>
    ropen, rl, rin, rsay, rdef, trs = [], [], [], [], [], []
    for v, base, kinds, title, col, tip, g, t, texts in VARIANTS:
        if not (g or t):
            continue
        name = title.split(" ", 1)[1]
        acts, inputs, bse = [], [], 1000 + 40 * v
        if g:
            acts += [_b(f"{n}킬", bse + j, "white", w=90) for j, n in enumerate(GOALS)]
            acts.append({"label": {"text": "✔ 직접 입력한 목표로", "color": "green"}, "width": 190,
                         "action": {"type": "minecraft:dynamic/run_command", "template": f"/trigger vx.rg{v} set $(n)"}})
            rl += [f"execute if score #a vx.tmp matches {bse + j} run scoreboard players set #g{v} vx.tmp {n}" for j, n in enumerate(GOALS)]
            inputs.append({"type": "minecraft:text", "key": "n", "label": {"text": "목표 직접 입력 (킬)"}, "width": 200, "max_length": 5})
            rin.append(f"execute if score @s vx.rg{v} matches 0.. run function vx:sys/rin {{v:\"#g{v}\",o:\"vx.rg{v}\",lo:1,hi:9999}}")
            rdef.append(f"scoreboard players set #g{v} vx.tmp {g}")
            trs.append(f"vx.rg{v}")
        times = TIMES if (g or v == 30) else TIMES[1:]
        acts += [_b("시간 없음" if m == 0 else f"⏱ {m}분", bse + 20 + j, "aqua", w=90) for j, m in enumerate(times)]
        acts.append({"label": {"text": "✔ 직접 입력한 시간으로", "color": "aqua"}, "width": 190,
                     "action": {"type": "minecraft:dynamic/run_command", "template": f"/trigger vx.rt{v} set $(t)"}})
        rl += [f"execute if score #a vx.tmp matches {bse + 20 + j} run scoreboard players set #t{v} vx.tmp {m}" for j, m in enumerate(times)]
        inputs.append({"type": "minecraft:text", "key": "t", "label": {"text": "시간 직접 입력 (분" + (", 0 = 없음)" if times[0] == 0 else ")")}, "width": 200, "max_length": 3})
        rin.append(f"execute if score @s vx.rt{v} matches 0.. run function vx:sys/rin {{v:\"#t{v}\",o:\"vx.rt{v}\",lo:{times[0] and 1},hi:180}}")
        rdef.append(f"scoreboard players set #t{v} vx.tmp {t}")
        trs.append(f"vx.rt{v}")
        note = ("목표에 먼저 닿으면 우승 · 시간이 끝나면 가장 많이 처치한 사람이 우승" if g else
                {29: "시간이 끝날 때까지 인질이 탈출하지 못하면 블루 승리", 30: "시간이 끝나면 코어 체력이 많은 팀이 승리"}[v])
        d = _dlg(f"🏆 {name}", col, note, acts, cols=5, back="← 목표 · 시간")
        d["inputs"] = inputs
        p.json(f"data/vx/dialog/rule_{v}.json", d)
        part = ([{"text": "목표 ", "color": "gray"}, {"score": {"name": f"#g{v}", "objective": "vx.tmp"}, "color": "white", "bold": True}, {"text": "킬 · ", "color": "gray"}] if g else [])
        say = "tellraw @s " + json.dumps([{"text": f"{name}: ", "color": col}] + part +
                                         [{"text": "시간 ", "color": "gray"}, {"score": {"name": f"#t{v}", "objective": "vx.tmp"}, "color": "white"}, {"text": "분", "color": "gray"}], ensure_ascii=False)
        rsay.append(say)
        F(f"vx:sys/rule_o{v}", f"dialog show @s vx:rule_{v}\n{say}")
        ropen.append(f"execute if score #a vx.tmp matches {900 + v} run return run function vx:sys/rule_o{v}")
    F("vx:sys/rule", "\n".join(ropen))
    F("vx:sys/rule2", "\n".join(['execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 바꿀 수 없어요","color":"red"}'] +
                               rl + ["function vx:sys/rules_say"]))
    F("vx:sys/rules_say", "\n".join(rsay))
    F("vx:sys/rules_def", "\n".join(rdef))
    F("vx:sys/rule_in", "\n".join(rin))
    F("vx:sys/rin", """
$scoreboard players operation #v vx.tmp = @s $(o)
$scoreboard players set @s $(o) -1
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 바꿀 수 없어요","color":"red"}
$execute unless score #v vx.tmp matches $(lo)..$(hi) run return run tellraw @s {"text":"$(lo)부터 $(hi)까지의 수를 써 주세요","color":"red"}
$scoreboard players operation $(v) vx.tmp = #v vx.tmp
function vx:sys/rules_say
""")
    # a player without a score would read 0 after "enable" (= typed 0): start them at -1 (as the mode pack)
    F("vx:sys/rules_enable", "\n".join(
        [f"execute as @a unless score @s {o} matches -2147483648..2147483647 run scoreboard players set @s {o} -1" for o in trs] +
        [f"scoreboard players enable @a {o}" for o in trs]))
    RULE_TRIGGERS[:] = trs

    # ------------------------------------------------------------------ hooks
    F("vx:hook/flags", """
execute if score #vx md.tmp matches 25..26 run scoreboard players set #kitmode t.sys 4
execute if score #vx md.tmp matches 33..36 run scoreboard players set #kitmode t.sys 4
execute if score #vx md.tmp matches 27 run scoreboard players set #vxnr md.tmp 1
execute if score #vx md.tmp matches 29..30 run scoreboard players set #vxw md.tmp 1
# 스피드업 (2026-12-16): skills are on (kill rewards), but nobody starts with one (#dblc: not even the menu's)
execute if score #vx md.tmp matches 31 run scoreboard players set #skon t.sys 1
execute if score #vx md.tmp matches 31 run scoreboard players set #dblc t.sys 1
""")
    go = ["scoreboard players set #on vx.tmp 1",
          "scoreboard players set #vxg md.tmp 2000000000"]
    for v, base, kinds, title, col, tip, g, t, texts in VARIANTS:
        if g:
            go.append(f"execute if score #vx md.tmp matches {v} run scoreboard players operation #vxg md.tmp = #g{v} vx.tmp")
        if g or t:
            go += [f"execute if score #vx md.tmp matches {v} run scoreboard players operation #tl md.tmp = #t{v} vx.tmp",
                   f"execute if score #vx md.tmp matches {v} run scoreboard players operation #tl md.tmp *= #1200 vx.tmp",
                   f"execute if score #vx md.tmp matches {v} if score #t{v} vx.tmp matches 0 run scoreboard players set #tl md.tmp 2000000000"]
    go += [desc_prep("vx:tmp")]
    for v, base, kinds, title, col, tip, g, t, texts in VARIANTS:
        win = (("승리 킬 수", (f"#g{v}", "vx.tmp")) if g else
               ("승리 조건", {28: "끝까지 생존", 29: "인질 호송 (레드) · 시간까지 막기 (블루)", 30: "상대 코어 파괴"}[v]))
        mode_desc(p, f"vx:desc/d{v}", DESC_TITLE.get(v, title.split(" ", 1)[1]), None, win, texts)
        go.append(f"execute if score #vx md.tmp matches {v} run function vx:desc/d{v} with storage vx:tmp ds")
    go += ["execute if score #vx md.tmp matches 25 as @a[tag=md.in] run function vx:hvy/kit",
           "execute if score #vx md.tmp matches 33..36 as @a[tag=md.in] run function vx:wkit/kit",
           "execute if score #vx md.tmp matches 26 run function vx:rlt/roll",
           "execute if score #vx md.tmp matches 27 as @a[tag=md.in] run scoreboard players operation @s vx.kp = @s md.k",
           "execute if score #vx md.tmp matches 31..32 as @a[tag=md.in] run scoreboard players operation @s vx.kp = @s md.k",
           "execute if score #vx md.tmp matches 32 as @a[tag=md.in] run function vx:chaos/spawn",
           "execute if score #vx md.tmp matches 29 run function vx:hos/setup",
           "execute if score #vx md.tmp matches 30 run function vx:core/setup",
           "execute if score #vx md.tmp matches 31 run function vx:haste/on",
           "execute if score #vx md.tmp matches 29..30 run function vx:sys/timebar"]
    subs = {25: "한 발 · 한 방", 26: "45초마다 무기 교체", 27: "회복은 처치로만", 28: "낮은 중력 · 높이 뛰고 천천히 떨어짐 · 마지막 1명",
            29: "레드: 인질을 탈출 지점으로 · 블루: 시간까지 막기", 30: "상대 코어 옆에 서서 파괴 · 우리 코어를 지키기", 31: "모든 것이 두 배 빠르게",
            32: "스킬 2개 · 1초 충전 · 처치마다 증강", 33: "근접 무기만", 34: "권총만", 35: "산탄총만", 36: "발사기만"}
    for v, s in subs.items():
        if BY_V[v][6]:
            go.append(f'execute if score #vx md.tmp matches {v} run title @a subtitle [{{"text":"{s} · 먼저 ","color":"gray"}},{{"score":{{"name":"#g{v}","objective":"vx.tmp"}},"color":"yellow"}},{{"text":"킬","color":"gray"}}]')
        else:
            go.append(f'execute if score #vx md.tmp matches {v} run title @a subtitle {{"text":"{s}","color":"gray"}}')
    F("vx:hook/go", "\n".join(go))
    F("vx:hook/spawn", """
execute if score #vx md.tmp matches 25 run function vx:hvy/kit
execute if score #vx md.tmp matches 33..36 run function vx:wkit/kit
execute if score #vx md.tmp matches 26 run function vx:rlt/kit
execute if score #vx md.tmp matches 27 run scoreboard players operation @s vx.kp = @s md.k
execute if score #vx md.tmp matches 31 run function vx:haste/skgone
execute if score #vx md.tmp matches 31..32 run scoreboard players operation @s vx.kp = @s md.k
execute if score #vx md.tmp matches 32 run function vx:chaos/spawn
""")
    F("vx:hook/tick", """
scoreboard players add #s vx.tmp 1
execute if score #s vx.tmp matches 20.. run scoreboard players set #s vx.tmp 0
execute if score #vx md.tmp matches 26 run function vx:rlt/tick
execute if score #vx md.tmp matches 27 as @a[tag=md.in] unless score @s md.k = @s vx.kp run function vx:vmp/kill
execute if score #vx md.tmp matches 28 if score #s vx.tmp matches 0 as @a[tag=md.in,tag=!md.out,gamemode=!spectator] at @s run function vx:lowg/tick
execute if score #vx md.tmp matches 29 run function vx:hos/tick
execute if score #vx md.tmp matches 30 if score #s vx.tmp matches 0 run function vx:core/sec
execute if score #vx md.tmp matches 31 run function vx:haste/tick
execute if score #vx md.tmp matches 31 as @a[tag=md.in,gamemode=!spectator] unless score @s md.k = @s vx.kp run function vx:haste/kill
execute if score #vx md.tmp matches 31 as @a[tag=vx.hsk,scores={t.skc=..0}] unless score @s t.swa matches 1.. run function vx:haste/skgone
execute if score #vx md.tmp matches 32 as @a[tag=md.in] run function vx:chaos/tick
execute if score #vx md.tmp matches 29..30 if score #s vx.tmp matches 0 run function vx:sys/timebar
""")
    # remaining time bossbar (team variants)
    F("vx:sys/timebar", """
bossbar add vx:time {"text":"⏱ 남은 시간","color":"white"}
bossbar set vx:time players @a
scoreboard players operation #sec vx.tmp = #tl md.tmp
scoreboard players operation #sec vx.tmp /= #20 vx.tmp
execute store result bossbar vx:time max run scoreboard players get #tmax vx.tmp
execute store result bossbar vx:time value run scoreboard players get #sec vx.tmp
""")

    # ------------------------------------------------------------------ 25 원 샷, 원 킬
    F("vx:hvy/kit", """
clear @s
function tinp:arena/give_menu
function tinp:give/w310
function tinp:give/refill_all
""")
    # ------------------------------------------------------------------ 33..36 one weapon class
    from weapons import WEAPONS
    kit = ["clear @s", "function tinp:arena/give_menu"]
    for v, cls in WKIT.items():
        ids = [w.id for w in WEAPONS if w.cls in cls]
        F(f"vx:wkit/k{v}", "\n".join([f"execute store result score #r vx.tmp run random value 0..{len(ids) - 1}"] +
                                     [f"execute if score #r vx.tmp matches {j} run function tinp:give/w{i}" for j, i in enumerate(ids)]))
        if v != 33:
            kit.append(f"execute if score #vx md.tmp matches {v} run function tinp:give/w73")
        kit.append(f"execute if score #vx md.tmp matches {v} run function vx:wkit/k{v}")
    F("vx:wkit/kit", "\n".join(kit + ["function tinp:give/refill_all"]))
    # ------------------------------------------------------------------ 26 셔플
    F("vx:rlt/roll", """
function tinp:give/rand_ws
data modify storage vx:tmp rl.id set from storage tinp:tmp bw.id
scoreboard players set #rlc vx.tmp 900
bossbar add vx:rlt {"text":"🎰 다음 무기 교체","color":"light_purple"}
bossbar set vx:rlt color purple
bossbar set vx:rlt max 900
bossbar set vx:rlt players @a
execute as @a[tag=md.in,tag=!md.wait,tag=!md.out,gamemode=!spectator] run function vx:rlt/kit
execute as @a[tag=md.in] at @s run playsound minecraft:block.note_block.chime master @s ~ ~ ~ 1 1.2
tellraw @a[tag=md.in] {"text":"🎰 무기 교체!","color":"light_purple","bold":true}
""")
    F("vx:rlt/kit", """
clear @s
function tinp:arena/give_menu
function tinp:give/w73
function tinp:give/w with storage vx:tmp rl
function tinp:give/refill_all
""")
    F("vx:rlt/tick", """
scoreboard players remove #rlc vx.tmp 1
execute store result bossbar vx:rlt value run scoreboard players get #rlc vx.tmp
execute if score #rlc vx.tmp matches ..0 run function vx:rlt/roll
""")
    # ------------------------------------------------------------------ 27 흡혈
    F("vx:vmp/kill", """
scoreboard players operation @s vx.kp = @s md.k
execute if entity @s[gamemode=spectator] run return 0
effect give @s minecraft:instant_health 1 3 true
effect give @s minecraft:absorption 10 1 true
execute at @s run particle minecraft:damage_indicator ~ ~1 ~ 0.4 0.5 0.4 0.1 12 normal @a
execute at @s run playsound minecraft:entity.player.burp player @a ~ ~ ~ 1 0.6
""")
    # ------------------------------------------------------------------ 28 저중력 (the airship glide is unchanged:
    # slow falling only while standing on something)
    F("vx:lowg/tick", """
effect give @s minecraft:jump_boost 2 2 true
execute unless block ~ ~-0.3 ~ #minecraft:air run effect give @s minecraft:slow_falling 3 0 true
""")

    # ------------------------------------------------------------------ 29 인질전
    # hostage = mannequin vx.hos (t.notgt: TINP never makes it a target) at a blue spawn (map pool ct), home marker
    # vx.hh; extraction point vx.ex at a red spawn (t). A living red player within 1.8 takes it (tag vx.car), it
    # follows him; he is slowed. Carrier dies -> it stays there; a blue player touching it or 20 s -> home.
    F("vx:hos/setup", """
kill @e[tag=vx.e]
function vx:sys/mk with storage tinp:map cur
tag @e[type=minecraft:marker,tag=vx.new] add vx.hh
execute as @e[type=minecraft:marker,tag=vx.new] run function tinp:map/tp {l:"ct"}
tag @e[tag=vx.new] remove vx.new
function vx:sys/mk with storage tinp:map cur
tag @e[type=minecraft:marker,tag=vx.new] add vx.ex
execute as @e[type=minecraft:marker,tag=vx.new] run function tinp:map/tp {l:"t"}
tag @e[tag=vx.new] remove vx.new
execute at @e[type=minecraft:marker,tag=vx.hh,limit=1] run summon minecraft:mannequin ~ ~ ~ {Tags:["vx.e","vx.hos","t.notgt"],Invulnerable:1b,immovable:1b,Glowing:1b,hide_description:1b,CustomName:{text:"🧑 인질",color:"gold",bold:true},CustomNameVisible:1b}
execute at @e[type=minecraft:marker,tag=vx.ex,limit=1] run summon minecraft:text_display ~ ~2.5 ~ {Tags:["vx.e"],billboard:"center",background:1073741824,text:{text:"🚁 탈출 지점",color:"green",bold:true},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.5f,1.5f,1.5f]}}
tag @a remove vx.car
scoreboard players set #hdt vx.tmp 0
scoreboard players operation #tmax vx.tmp = #tl md.tmp
scoreboard players operation #tmax vx.tmp /= #20 vx.tmp
tellraw @a [{"text":"🧑 인질전 · ","color":"gold","bold":true},{"text":"레드","color":"red"},{"text":"는 인질(빛나는 사람)을 데려와 ","color":"gray"},{"text":"🚁 탈출 지점","color":"green"},{"text":"까지 · ","color":"gray"},{"text":"블루","color":"blue"},{"text":"는 시간이 끝날 때까지 막기","color":"gray"}]
""")
    F("vx:hos/tick", f"""
tag @a[tag=vx.car,gamemode=spectator] remove vx.car
tag @a[tag=vx.car,tag=!md.in] remove vx.car
execute if score #s vx.tmp matches 0 at @e[type=minecraft:marker,tag=vx.ex] run particle minecraft:happy_villager ~ ~0.5 ~ 1.5 1 1.5 0 30 force @a
execute if score #s vx.tmp matches 0 at @e[type=minecraft:marker,tag=vx.ex] run particle minecraft:end_rod ~ ~ ~ 0.1 8 0.1 0 20 force @a
execute as @e[type=minecraft:mannequin,tag=vx.hos,limit=1] at @s run function vx:hos/ent
execute if score #tl md.tmp matches ..0 run function vx:hos/timeout
""")
    F("vx:hos/ent", f"""
execute if entity @a[tag=vx.car] run return run function vx:hos/carry
execute as @a[team=md_red,tag=md.in,gamemode=!spectator,distance=..1.8,sort=nearest,limit=1] run function vx:hos/pick
execute if entity @a[tag=vx.car] run return 0
execute if entity @e[type=minecraft:marker,tag=vx.hh,distance=..1] run return run scoreboard players set #hdt vx.tmp 0
execute if entity @a[team=md_blue,tag=md.in,gamemode=!spectator,distance=..1.8] run return run function vx:hos/home
scoreboard players add #hdt vx.tmp 1
execute if score #hdt vx.tmp matches {HOS_RETURN}.. run function vx:hos/home
""")
    F("vx:hos/pick", """
tag @s add vx.car
scoreboard players set #hdt vx.tmp 0
tellraw @a [{"selector":"@s","color":"red"},{"text":" 님이 인질을 데리고 가요! (🚁 탈출 지점으로)","color":"gold"}]
execute as @a at @s run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 1.4
""")
    F("vx:hos/carry", """
execute at @a[tag=vx.car,limit=1] rotated as @a[tag=vx.car,limit=1] rotated ~ 0 run tp @s ^ ^ ^-1.1 ~ 0
effect give @a[tag=vx.car] minecraft:slowness 1 0 true
execute as @a[tag=vx.car] at @s if entity @e[type=minecraft:marker,tag=vx.ex,distance=..3] run function vx:hos/win
""")
    F("vx:hos/home", """
scoreboard players set #hdt vx.tmp 0
execute at @e[type=minecraft:marker,tag=vx.hh,limit=1] run tp @s ~ ~ ~
tellraw @a {"text":"🧑 인질이 블루 진영으로 돌아갔어요","color":"blue"}
""")
    F("vx:hos/win", """
tellraw @a [{"text":"🚁 ","color":"green"},{"selector":"@s","color":"red"},{"text":" 님이 인질을 구출했어요!","color":"green","bold":true}]
function vx:sys/call {f:"mode:sys/win_red"}
""")
    F("vx:hos/timeout", """
tellraw @a {"text":"⏱ 시간 종료 · 블루 팀이 인질을 지켜냈어요!","color":"blue","bold":true}
function vx:sys/call {f:"mode:sys/win_blue"}
""")

    # ------------------------------------------------------------------ 30 방어전
    # cores: marker vx.core + vx.cr (red, at a red spawn) / vx.cb (blue), vx.hp. Every second an undefended core
    # loses 2 per enemy within 5 blocks (a defender there stops it). Bossbars vx:cr / vx:cb.
    F("vx:core/setup", f"""
kill @e[tag=vx.e]
function vx:sys/mk with storage tinp:map cur
tag @e[type=minecraft:marker,tag=vx.new] add vx.core
tag @e[type=minecraft:marker,tag=vx.new] add vx.cr
execute as @e[type=minecraft:marker,tag=vx.new] run function tinp:map/tp {{l:"t"}}
tag @e[tag=vx.new] remove vx.new
function vx:sys/mk with storage tinp:map cur
tag @e[type=minecraft:marker,tag=vx.new] add vx.core
tag @e[type=minecraft:marker,tag=vx.new] add vx.cb
execute as @e[type=minecraft:marker,tag=vx.new] run function tinp:map/tp {{l:"ct"}}
tag @e[tag=vx.new] remove vx.new
scoreboard players set @e[type=minecraft:marker,tag=vx.core] vx.hp {CORE_HP}
execute at @e[type=minecraft:marker,tag=vx.cr] run summon minecraft:block_display ~-0.5 ~ ~-0.5 {{Tags:["vx.e"],block_state:{{id:"minecraft:red_stained_glass"}},Glowing:1b,glow_color_override:16711680,transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1f,2f,1f]}}}}
execute at @e[type=minecraft:marker,tag=vx.cb] run summon minecraft:block_display ~-0.5 ~ ~-0.5 {{Tags:["vx.e"],block_state:{{id:"minecraft:blue_stained_glass"}},Glowing:1b,glow_color_override:3355647,transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1f,2f,1f]}}}}
execute at @e[type=minecraft:marker,tag=vx.cr] run summon minecraft:text_display ~ ~2.6 ~ {{Tags:["vx.e"],billboard:"center",background:1073741824,text:{{text:"🟥 레드 코어",color:"red",bold:true}}}}
execute at @e[type=minecraft:marker,tag=vx.cb] run summon minecraft:text_display ~ ~2.6 ~ {{Tags:["vx.e"],billboard:"center",background:1073741824,text:{{text:"🟦 블루 코어",color:"blue",bold:true}}}}
bossbar add vx:cr {{"text":"🟥 레드 코어","color":"red"}}
bossbar set vx:cr color red
bossbar set vx:cr max {CORE_HP}
bossbar add vx:cb {{"text":"🟦 블루 코어","color":"blue"}}
bossbar set vx:cb color blue
bossbar set vx:cb max {CORE_HP}
scoreboard players operation #tmax vx.tmp = #tl md.tmp
scoreboard players operation #tmax vx.tmp /= #20 vx.tmp
function vx:core/bars
tellraw @a [{{"text":"🏰 방어전 · ","color":"dark_aqua","bold":true}},{{"text":"상대 코어 옆(5칸)에 서 있으면 코어가 깎여요 · 지키는 사람이 있으면 멈춰요 · 상대 코어를 부수면 승리","color":"gray"}}]
""")
    F("vx:core/sec", """
execute unless entity @e[type=minecraft:marker,tag=vx.cr] run return 0
execute unless entity @e[type=minecraft:marker,tag=vx.cb] run return 0
execute as @e[type=minecraft:marker,tag=vx.cr] at @s run function vx:core/hit {e:"md_blue",d:"md_red"}
execute as @e[type=minecraft:marker,tag=vx.cb] at @s run function vx:core/hit {e:"md_red",d:"md_blue"}
function vx:core/bars
execute if score #crh vx.tmp matches ..0 run return run function vx:core/end {w:"blue",t:"🟦 블루 팀이 레드 코어를 파괴했어요!",c:"blue"}
execute if score #cbh vx.tmp matches ..0 run return run function vx:core/end {w:"red",t:"🟥 레드 팀이 블루 코어를 파괴했어요!",c:"red"}
execute if score #tl md.tmp matches 1.. run return 0
execute if score #crh vx.tmp > #cbh vx.tmp run return run function vx:core/end {w:"red",t:"⏱ 시간 종료 · 레드 코어가 더 튼튼해요",c:"red"}
execute if score #cbh vx.tmp > #crh vx.tmp run return run function vx:core/end {w:"blue",t:"⏱ 시간 종료 · 블루 코어가 더 튼튼해요",c:"blue"}
function vx:sys/call {f:"mode:sys/draw"}
""")
    F("vx:core/hit", """
$execute store result score #en vx.tmp if entity @a[team=$(e),tag=md.in,gamemode=!spectator,distance=..5]
$execute store result score #df vx.tmp if entity @a[team=$(d),tag=md.in,gamemode=!spectator,distance=..5]
execute if score #en vx.tmp matches 0 run return 0
execute if score #df vx.tmp matches 1.. run return run particle minecraft:crit ~ ~1 ~ 1 1 1 0 6 force @a
scoreboard players operation #en vx.tmp *= #2 vx.tmp
scoreboard players operation @s vx.hp -= #en vx.tmp
particle minecraft:explosion ~ ~1 ~ 0.3 0.6 0.3 0 1 force @a
playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.6 0.6
""")
    F("vx:core/bars", """
scoreboard players set #crh vx.tmp 0
scoreboard players set #cbh vx.tmp 0
scoreboard players operation #crh vx.tmp = @e[type=minecraft:marker,tag=vx.cr,limit=1] vx.hp
scoreboard players operation #cbh vx.tmp = @e[type=minecraft:marker,tag=vx.cb,limit=1] vx.hp
execute store result bossbar vx:cr value run scoreboard players get #crh vx.tmp
execute store result bossbar vx:cb value run scoreboard players get #cbh vx.tmp
bossbar set vx:cr players @a
bossbar set vx:cb players @a
""")
    F("vx:core/end", """
$tellraw @a {"text":"$(t)","color":"$(c)","bold":true}
$function vx:sys/call {f:"mode:sys/win_$(w)"}
""")

    # ------------------------------------------------------------------ 31 스피드업
    # movement ×2 (vx:haste), TINP t.rapid (cooldown and reload halved), the time limit and the respawn wait run
    # twice as fast (one more tick taken off every tick)
    F("vx:haste/on", """
scoreboard players set #hst vx.tmp 1
tellraw @a {"text":"⚡ 스피드업 · 이동 2배 · 연사 · 장전 2배 · 시간 2배","color":"yellow","bold":true}
""")
    F("vx:haste/tick", """
scoreboard players remove #tl md.tmp 1
scoreboard players remove @a[tag=md.wait,scores={md.rsp=2..}] md.rsp 1
execute unless score #s vx.tmp matches 0 run return 0
tag @a[tag=md.in] add t.rapid
execute as @a[tag=md.in] run attribute @s minecraft:movement_speed modifier remove vx:haste
execute as @a[tag=md.in] run attribute @s minecraft:movement_speed modifier add vx:haste 1 add_multiplied_base
""")
    F("vx:haste/off", """
scoreboard players set #hst vx.tmp 0
tag @a remove t.rapid
execute as @a run attribute @s minecraft:movement_speed modifier remove vx:haste
execute as @a[tag=vx.hsk] run function vx:haste/skgone
""")
    # kill reward (2026-12-16): a random weapon (its slot is replaced, full ammo) or, HASTE_SKILL %, a random skill
    # with one use that never recharges (only when the player has none: otherwise a weapon)
    F("vx:haste/kill", f"""
scoreboard players operation @s vx.kp = @s md.k
execute store result score #r vx.tmp run random value 1..100
execute if score #r vx.tmp matches ..{HASTE_SKILL} unless score @s t.sk matches 1.. run return run function vx:haste/skill
function tinp:give/rand_ws
function tinp:give/w with storage tinp:tmp bw
playsound minecraft:entity.item.pickup player @s ~ ~ ~ 1 1.2
title @s actionbar {{"text":"⚡ 처치 보상 · 무작위 무기","color":"yellow","bold":true}}
""")
    F("vx:haste/skill", """
function tinp:skill/rand_any
scoreboard players set @s t.skd 2000000000
scoreboard players set @s t.skq 2000000000
scoreboard players set @s t.skc 1
scoreboard players set @s t.skx 1
function tinp:skill/item
tag @s add vx.hsk
playsound minecraft:entity.player.levelup player @s ~ ~ ~ 1 1.6
title @s actionbar {"text":"⚡ 처치 보상 · 무작위 스킬 (1번, 충전 없음)","color":"light_purple","bold":true}
""")
    F("vx:haste/skgone", """
tag @s remove vx.hsk
function tinp:skill/remove
""")

    # ------------------------------------------------------------------ 32 혼돈 데스매치 (supermix 11 underneath)
    # start / join with two random skills (slot 1, then slot 2 through TINP skill/swap); every respawn may give the
    # one-shot pistol (pistol slot); every tick: recharge time 20 ticks, kill requirement = round(base / 4), min 1
    F("vx:chaos/spawn", f"""
execute unless score @s t.sk matches 1.. run function tinp:skill/rand_any
execute unless score @s t.sk2 matches 1.. run function vx:chaos/skill2
execute store result score #r vx.tmp run random value 1..100
execute if score #r vx.tmp matches ..{CHAOS_VERDICT} run function tinp:give/w310
""")
    F("vx:chaos/skill2", """
function tinp:skill/swap
function tinp:skill/rand_any
function tinp:skill/swap
""")
    F("vx:chaos/tick", """
scoreboard players set @s[scores={t.skd=21..}] t.skd 20
scoreboard players set @s[scores={t.s2d=21..}] t.s2d 20
execute if score @s t.sk matches 1.. unless score @s t.skq = @s vx.q1 run function vx:chaos/q1
execute if score @s t.sk2 matches 1.. unless score @s t.s2q = @s vx.q2 run function vx:chaos/q2
""")
    for n, o in (("1", "t.skq"), ("2", "t.s2q")):
        F(f"vx:chaos/q{n}", f"""
scoreboard players add @s {o} 2
scoreboard players operation @s {o} /= #4 vx.tmp
execute if score @s {o} matches ..0 run scoreboard players set @s {o} 1
scoreboard players operation @s vx.q{n} = @s {o}
""")

    _help(p, "vx", "변형 모드", [
        ("/function vx:menu", "모드 선택 메뉴"),
        ("/function vx:start {v:25,mode:1,kind:1}", "바로 시작 (v: 25 원 샷, 원 킬 · 26 셔플 · 27 흡혈 · 29 인질전(mode:2) · 30 방어전(mode:2) · 31 스피드업 · 32 혼돈 데스매치(mode:11), kind: 2 소형 · 1 중형 · 4 대형)"),
        ("규칙", "기본 모드(개인 데스매치 · 팀 데스매치 · 결투전 · 슈퍼믹스)에 규칙을 더한 모드들 · 모드 선택 → 대결 모드"),
    ])


def vx_panel(p):
    rows = [("🧪 변형 모드 메뉴", "/function vx:menu", "light_purple"), ("? 도움말", "/function vx:help", "gray")]
    _panel(p, "vx", "변형 모드", rows)


PANELS = {"vx": vx_panel}
FEEDBACK = {}
