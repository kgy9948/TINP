"""Tutorial, three courses (2026-12-24 user request: "훈련장(튜토리얼)을 간단 , 심화 , 고급 으로 나눠서 새로 만들어줘").

The lobby 📘 pedestal opens a dialog (mode:sys/tut_menu, md.act 180..182) with the three courses and a ✔ on the ones the
player finished (md.td1..md.td3). Each course is a row of rooms (one per step) west of the lobby:
    course c: z ZB[c], room i (0-based): x  X_E - 20 i - 16 .. X_E - 20 i,  floor y TY
Player state: md.tc course, md.tst step (1..), md.ttm ticks in the step, md.tpg / md.tsub progress inside a step.
Every step: a room (title + hint on the north wall, 🏠 exit pedestal), a setup function (tp, title, chat hint, items),
a tick function (run as the player each tick while in that step; it calls mode:sys/tut_next when the step is done),
a boss bar per (course, step). TINP marks a few actions with tags the steps wait for (2026-12-24):
    t.tmo menu opened (menu/open, menu/act) · t.trl reload finished (gun/reload_done) · t.tqd weapon dropped with Q
    (gun/drop) · t.tmk medkit used (sup/medkit) · t.tth throwable thrown (tool/throw)
All text: Korean in the files, English in EN (en_strings merges it)."""

X_E, TW, TY = -360, 20, 150
ZB = {1: (-340, -320), 2: (-370, -350), 3: (-400, -380)}
# the whole tutorial area (leaving it = tut_off) and the old 5-room tutorial (cleared once by the build)
AX0, AX1, AZ0, AZ1 = X_E - TW * 7 - 16 - 1, X_E + 17, -401, -319
OLD = (-441, 149, -341, -343, 161, -319)

EN = {}


def K(ko, en):
    EN[ko] = en
    EN[ko.strip()] = en.strip()                   # the English pass matches trimmed text pieces
    return ko


COURSES = {
    1: (K("📗 간단", "📗 Basics"), "green", K("이동 · 메뉴 · 사격 · 장전 · 조준 · 버리기 · 회복 · 사격 시험",
                                         "Moving · menu · shooting · reloading · aiming · dropping · healing · a shooting test")),
    2: (K("📘 심화", "📘 Intermediate"), "aqua", K("스킬 · 스킬 카드 · 증강 · 보급품 · 투척물 · 부착물 · 퍼크 · 무기 강화",
                                              "Skills · skill cards · augments · supplies · throwables · attachments · perks · upgrades")),
    3: (K("📕 고급", "📕 Advanced"), "red", K("결투전 상자 · 자기장 · 돌파전 · 점령전 · 맵 기믹 · 실전 · 최종 도전",
                                         "Duel crates · the zone · Breakthrough · Conquest · map gimmicks · live drill · final challenge")),
}


def room(c, i):
    x1 = X_E - TW * i
    x0 = x1 - 16
    z0, z1 = ZB[c]
    return dict(x0=x0, x1=x1, xc=x0 + 8, z0=z0, z1=z1, zc=(z0 + z1) // 2)


def _mq(x, z, name=None):
    name = name or K("🎯 표적", "🎯 Target")
    return (f'summon minecraft:mannequin {x + 0.5} {TY + 1} {z + 0.5} {{Tags:["md.tub","t.rtg","t.tgt"],Invulnerable:1b,'
            f'NoGravity:1b,immovable:1b,hide_description:1b,Rotation:[0f,0f],CustomName:{{text:"{name}",color:"gold",bold:true}},'
            f'CustomNameVisible:1b}}\nsetblock {x} {TY} {z} minecraft:target')


def _targets(g, xs=(-5, 0, 5), dz=3):
    return [_mq(g["xc"] + dx, g["z0"] + dz) for dx in xs]


def _ring(x, z, r, block):
    out = []
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            d2 = dx * dx + dz * dz
            if (r - 0.5) ** 2 <= d2 <= (r + 0.5) ** 2:
                out.append(f"setblock {x + dx} {TY} {z + dz} minecraft:{block}")
    return out


def _label(x, y, z, text, col, sc=1.0):
    return (f'summon minecraft:text_display {x + 0.5} {y} {z + 0.5} {{Tags:["md.tub"],billboard:"center",background:1073741824,'
            f'shadow:1b,brightness:{{sky:15,block:15}},text:{{text:"{text}",color:"{col}",bold:true}},'
            f'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[{sc}f,{sc}f,{sc}f]}}}}')


def _pad(g):
    """the gold finish pad at the far (north) end and the test 'player is on it'"""
    xc, z0 = g["xc"], g["z0"]
    return (f"fill {xc - 2} {TY} {z0 + 2} {xc + 2} {TY} {z0 + 4} minecraft:gold_block",
            f"if entity @s[x={xc - 2},y={TY},z={z0 + 2},dx=4,dy=3,dz=2]")


def _ab(parts):
    return "title @s actionbar " + "[" + ",".join(parts) + "]"


def _t(text, col="white", bold=False):
    return '{"text":"' + text + '","color":"' + col + '"' + (',"bold":true' if bold else "") + "}"


def _sc(obj, col="white"):
    return '{"score":{"name":"@s","objective":"' + obj + '"},"color":"' + col + '"}'


def _clear_kit():
    return ["clear @s", "function tinp:arena/give_menu"]


NEXT = "function mode:sys/tut_next"


# ------------------------------------------------------------------ steps
def steps(c, idx):
    """{title, hint, col, floor, build, setup, tick, ammo, heal, husk} per step of course c (idx = dp_items/skills data)"""
    S = []

    def st(title, hint, col, floor, build=(), setup=(), tick=(), **kw):
        S.append(dict(title=title, hint=hint, col=col, floor=floor, build=list(build), setup=list(setup), tick=list(tick), **kw))

    i = lambda: len(S)                                # room index of the step being written
    if c == 1:
        g = room(1, i())
        pad, on = _pad(g)
        st(K("🚶 이동 · 점프", "🚶 Move · jump"), K("WASD로 움직이고 스페이스로 턱을 넘어 앞쪽 금빛 발판까지 가세요",
                                                 "Move with WASD, jump the kerbs with Space and reach the gold pad ahead"),
           "green", "lime_concrete",
           build=[f"fill {g['x0'] + 1} {TY + 1} {g['z1'] - 7} {g['x1'] - 1} {TY + 1} {g['z1'] - 7} minecraft:polished_andesite",
                  f"fill {g['x0'] + 1} {TY + 1} {g['z1'] - 12} {g['x1'] - 1} {TY + 1} {g['z1'] - 12} minecraft:polished_andesite", pad],
           tick=[f"execute {on} run {NEXT}"])
        g = room(1, i())
        st(K("📋 메뉴 열기", "📋 Open the menu"),
           K("E로 인벤토리를 열고 오른쪽 위 메뉴 아이템을 클릭하세요 (G키 메뉴에도 같은 버튼이 있어요)",
             "Open the inventory with E and click the menu item at the top right (the G-key menu has the same buttons)"),
           "yellow", "yellow_concrete", setup=["tag @s remove t.tmo"], tick=[f"execute if entity @s[tag=t.tmo] run {NEXT}"])
        g = room(1, i())
        st(K("🔫 사격", "🔫 Shooting"), K("소총을 들고 우클릭으로 사격하세요 · 화면 가운데 조준점을 표적에 맞춰 5번 맞히세요",
                                         "Hold the rifle and right-click to fire · put the crosshair in the middle of the screen on a target and hit it 5 times"),
           "gold", "orange_concrete", build=_targets(g),
           setup=_clear_kit() + ["function tinp:give/w21", "function tinp:give/w1", "function tinp:range/reset"],
           tick=[f"execute if score @s t.rht matches 5.. run {NEXT}"], ammo=True)
        g = room(1, i())
        st(K("🔄 장전", "🔄 Reloading"), K("탄창을 다 쓰고 F를 누르거나 빈 탄창으로 우클릭해 장전하세요 · 장전 모션을 끝까지 지켜보세요",
                                           "Empty the magazine, then press F or right-click with it empty to reload · watch the whole reload"),
           "gold", "orange_terracotta", build=_targets(g), setup=["tag @s remove t.trl"],
           tick=[f"execute if entity @s[tag=t.trl] run {NEXT}"])
        g = room(1, i())
        st(K("🔭 조준", "🔭 Aiming"), K("저격총을 들고 Shift를 누르고 있으면 조준경으로 봐요 · 1초 동안 조준해 보세요",
                                        "Hold the sniper and keep Shift down to look through the scope · aim for one second"),
           "aqua", "light_blue_concrete", build=_targets(g, (-4, 4), 2),
           setup=_clear_kit() + ["function tinp:give/w39", "scoreboard players set @s md.tpg 0"],
           tick=["execute if entity @s[tag=t.scoped] run scoreboard players add @s md.tpg 1",
                 f"execute if score @s md.tpg matches 20.. run {NEXT}"], ammo=True)
        g = room(1, i())
        st(K("🗑 버리기 · 줍기", "🗑 Drop · pick up"), K("총을 든 채 Q로 바닥에 버렸다가 다시 주워서 손에 들어 보세요",
                                                     "Drop the gun on the floor with Q, pick it up again and hold it"),
           "gray", "light_gray_concrete", setup=_clear_kit() + ["function tinp:give/w21", "tag @s remove t.tqd"],
           tick=[f"execute if entity @s[tag=t.tqd] if items entity @s weapon.mainhand *[minecraft:custom_data~{{tw:21}}] run {NEXT}"])
        g = room(1, i())
        st(K("💊 회복", "💊 Healing"), K("체력이 줄었어요 · 구급 상자를 손에 들고 우클릭하세요 (보급품은 상자와 메뉴에서 얻어요)",
                                        "You lost health · hold a medkit and right-click (supplies come from crates and the menu)"),
           "red", "pink_concrete", setup=["effect clear @s", "damage @s 10 minecraft:generic", "function tinp:give/s194", "tag @s remove t.tmk"],
           tick=[f"execute if entity @s[tag=t.tmk] run {NEXT}"], heal=True)
        g = room(1, i())
        st(K("⏱ 사격 시험", "⏱ Shooting test"), K("30초 안에 표적을 10번 맞히세요 · 실패하면 다시 시작해요",
                                                "Hit the targets 10 times within 30 seconds · if time runs out it starts again"),
           "light_purple", "purple_concrete", build=_targets(g, (-6, -2, 2, 6), 3) + _targets(g, (-4, 4), 7),
           setup=_clear_kit() + ["function tinp:give/w21", "function tinp:range/reset"],
           tick=["scoreboard players operation @s md.tpg = #600 md.tmp", "scoreboard players operation @s md.tpg -= @s md.ttm",
                 "scoreboard players operation @s md.tpg /= #20 md.tmp",
                 "execute if score @s md.ttm matches 0..600 if score #t10 md.tmp matches 0 run " +
                 _ab([_t(K("🎯 명중 ", "🎯 Hits "), "gold"), _sc("t.rht"), _t(" / 10    ⏱ ", "gold"), _sc("md.tpg"), _t(K("초", " s"), "gray")]),
                 "execute if score @s t.rht matches 10.. run return run function mode:sys/tut_rec",
                 "execute if score @s md.ttm matches 600.. run function mode:sys/tut_retry"], ammo=True, timed=True)
    elif c == 2:
        g = room(2, i())
        st(K("✦ 스킬", "✦ Skills"), K("9번 칸의 스킬(순간 질주)을 들고 우클릭하세요 · 쓰면 시간이 지나거나 처치할 때 다시 충전돼요",
                                       "Hold the skill in slot 9 (Sprint Burst) and right-click · it recharges over time or with kills"),
           "light_purple", "magenta_concrete", setup=["tag @s add t.skfree", "function tinp:skill/equip_130"],
           tick=[f"execute if score @s md.ttm matches 10.. if score @s t.skc matches ..2 run {NEXT}"])
        g = room(2, i())
        st(K("🃏 스킬 카드", "🃏 Skill cards"),
           K("스킬 카드를 들고 우클릭하면 9번 칸 스킬이 그 스킬로 바뀌어요 · 같은 카드면 횟수 +1 · 스킬 더블 모드에선 스킬 칸이 2개",
             "Hold the skill card and right-click: slot 9 becomes that skill · the same card adds a use · Skill Double modes have 2 skill slots"),
           "light_purple", "purple_terracotta", setup=["tag @s add t.skfree", "function tinp:give/tcard"],
           tick=[f"execute if score @s t.sk matches {idx['card_skill']} run {NEXT}"])
        g = room(2, i())
        st(K("✨ 증강", "✨ Augments"), K("증강 카드를 들고 우클릭한 뒤 3개 중 하나를 고르세요 · 증강은 그 판 동안 계속돼요",
                                         "Hold the augment card, right-click and pick one of the 3 · an augment lasts the whole game"),
           "aqua", "cyan_concrete", setup=["function tinp:aug/card_give"],
           tick=[f"execute if score @s md.ttm matches 10.. if entity @s[tag=t.ag] run {NEXT}"])
        g = room(2, i())
        st(K("🛡 보급품", "🛡 Supplies"), K("방탄복 · 헬멧 · 생명의 심장을 하나씩 들고 우클릭해 모두 쓰세요",
                                         "Hold the vest, the helmet and the heart of life one by one and right-click each"),
           "blue", "blue_concrete", setup=["function tinp:give/s188", "function tinp:give/s203", "function tinp:give/s201"],
           tick=[f"execute if score @s t.kev matches 1.. if score @s t.helm matches 1.. if score @s t.mhp matches 1.. run {NEXT}"])
        g = room(2, i())
        st(K("💣 투척물", "💣 Throwables"), K("수류탄을 들고 우클릭으로 던져 표적 근처에 터뜨리세요",
                                           "Hold the grenade, right-click to throw it and blow it up near the targets"),
           "red", "red_terracotta", build=_targets(g), setup=["tag @s remove t.tth", "function tinp:give/t246"],
           tick=[f"execute if entity @s[tag=t.tth] if score @s md.ttm matches 20.. run {NEXT}"])
        g = room(2, i())
        st(K("🔧 부착물 · 🗄 무기고", "🔧 Attachments · 🗄 Armory"),
           K("총을 손에 들고 메뉴 → 🔧 부착물에서 아무 부착물이나 달아 보세요 · 🗄 무기고에 저장한 부착물은 데스매치·돌파전에서 자동으로 달려요",
             "Hold the gun, open the menu → 🔧 Attachments and put any attachment on · what you save in 🗄 Armory is put on automatically in deathmatch and Breakthrough"),
           "dark_aqua", "light_blue_terracotta", setup=_clear_kit() + ["function tinp:give/w22"],
           tick=[f"execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{tw:22,pa:1b}}] run {NEXT}"])
        g = room(2, i())
        st(K("⭐ 퍼크", "⭐ Perks"),
           K("퍼크 아이템(화염)을 들고 우클릭 → 총을 고르세요 · 퍼크는 장전이 느려지고 탄창 부착물·탄창 강화와 함께 못 써요",
             "Hold the perk item (Fire), right-click and pick the gun · a perk slows reloading and doesn't go with a magazine attachment or upgrade"),
           "gold", "yellow_terracotta", setup=_clear_kit() + ["function tinp:give/w22", "function tinp:att/g386", "function tinp:att/g364"],
           tick=[f"execute if items entity @s hotbar.* *[minecraft:custom_data~{{tw:22,p5:1}}] run {NEXT}"])
        g = room(2, i())
        st(K("⬆ 무기 강화", "⬆ Weapon upgrades"), K("강화 아이템을 들고 우클릭하세요 · 같은 종류의 총 전부에 적용돼요 (5단계까지)",
                                                   "Hold the upgrade item and right-click · it applies to every gun of that class (up to 5 levels)"),
           "green", "green_terracotta", setup=["tag @s remove t.up", f"function tinp:give/u{idx['up']}_1"],
           tick=[f"execute if entity @s[tag=t.up] run {NEXT}"])
    else:
        g = room(3, i())
        st(K("📦 상자 · 부착물 아이템", "📦 Crates · attachment items"),
           K("결투전에선 상자에서 아이템을 얻어요 · 상자를 열어 홀로그램 조준경을 꺼낸 뒤 들고 우클릭 → 총에 다세요",
             "In Duels items come from crates · open the chest, take the holographic sight, hold it, right-click and put it on the gun"),
           "gold", "orange_concrete", build=[f"setblock {g['xc']} {TY + 1} {g['z0'] + 4} minecraft:chest[facing=south]",
                                            _label(g["xc"], TY + 2.4, g["z0"] + 4, "✦", "yellow", 1.2)],
           setup=_clear_kit() + ["function tinp:give/w22",
                                 f"function tinp:br/l{idx['holo']} {{x:{g['xc']},y:{TY + 1},z:{g['z0'] + 4},s:13}}"],
           tick=[f"execute if items entity @s hotbar.* *[minecraft:custom_data~{{tw:22,p2:1}}] run {NEXT}"])
        g = room(3, i())
        st(K("☢ 자기장 · 묘비", "☢ The zone · graves"),
           K("결투전은 자기장이 좁혀지고 밖에선 점점 큰 피해를 받아요 · 자기장 방호복(레깅스)을 우클릭해 입어 보세요 · 죽으면 묘비가 남고 팀원이 우클릭해 부활시켜요",
             "In Duels the zone closes in and hurts more and more outside · right-click the zone suit (leggings) to wear it · when you die a grave stays and a teammate can right-click it to revive you"),
           "dark_green", "green_concrete", setup=["function tinp:give/s196"],
           tick=[f"execute if score @s t.zsh matches 1.. run {NEXT}"])
        g = room(3, i())
        bx, bz = g["xc"], g["z0"] + 7
        st(K("💣 돌파전 · 설치와 해체", "💣 Breakthrough · plant and defuse"),
           K("주황 테두리 안에서 Shift를 3초 누르고 있으면 폭탄 설치 · 그다음 폭탄 옆에서 Shift 5초로 해체하세요",
             "Hold Shift for 3 s inside the orange ring to plant the bomb · then hold Shift next to it for 5 s to defuse it"),
           "gold", "black_concrete", build=_ring(bx, bz, 3, "orange_concrete") + [_label(bx, TY + 3.2, bz, "A", "gold", 2.0)],
           setup=["scoreboard players set @s md.tsub 0", "scoreboard players set @s md.tpg 0", "function mode:sys/tut_bomb_kill"],
           tick=[f"execute if score @s md.tsub matches 0 positioned {bx + 0.5} {TY + 1} {bz + 0.5} if entity @s[distance=..3.6] if predicate tinp:sneaking run return run function mode:sys/tut_plant",
                 f"execute if score @s md.tsub matches 1 if predicate tinp:sneaking at @s if entity @e[type=minecraft:block_display,tag=md.tbm,distance=..2.2] run return run function mode:sys/tut_defuse",
                 "execute if score @s md.tpg matches 1.. run scoreboard players set @s md.tpg 0"])
        g = room(3, i())
        cx, cz = g["xc"], g["zc"] - 2
        st(K("🚩 점령전 · 지점 점령", "🚩 Conquest · capture a point"),
           K("흰 원 안에 서 있으면 지점을 점령해요 · 밖으로 나가면 다시 줄어들어요 · 100%까지 채우세요",
             "Stand inside the white circle to capture the point · it drops again when you step out · fill it to 100%"),
           "white", "gray_concrete", build=_ring(cx, cz, 3, "white_concrete") + [_label(cx, TY + 3.2, cz, "A", "white", 2.0)],
           setup=["scoreboard players set @s md.tpg 0"],
           tick=[f"execute positioned {cx + 0.5} {TY + 1} {cz + 0.5} if entity @s[distance=..3.6] run scoreboard players add @s md.tpg 2",
                 f"execute positioned {cx + 0.5} {TY + 1} {cz + 0.5} unless entity @s[distance=..3.6] if score @s md.tpg matches 1.. run scoreboard players remove @s md.tpg 1",
                 "execute if score #t10 md.tmp matches 0 run " + _ab([_t(K("🚩 점령 ", "🚩 Capture "), "white", True), _sc("md.tpg", "aqua"), _t("%", "aqua")]),
                 f"execute if score @s md.tpg matches 100.. run {NEXT}"])
        g = room(3, i())
        x0, x1, xc, z0, z1 = g["x0"], g["x1"], g["xc"], g["z0"], g["z1"]
        pad, on = _pad(g)
        st(K("🧩 맵 기믹", "🧩 Map gimmicks"),
           K("하늘색 가속 발판 → 초록 점프대로 벽을 넘고 → 대나무 벽(부서지는 벽)을 총으로 부숴 금빛 발판까지 가세요",
             "Light-blue speed pad → green jump pad over the wall → shoot down the bamboo wall (breakable) and reach the gold pad"),
           "green", "smooth_stone",
           build=[f"fill {xc - 1} {TY} {z1 - 8} {xc + 1} {TY} {z1 - 4} minecraft:light_blue_glazed_terracotta",
                  f"fill {xc - 1} {TY} {z0 + 10} {xc + 1} {TY} {z0 + 10} minecraft:lime_glazed_terracotta",
                  f"fill {x0 + 1} {TY + 1} {z0 + 9} {x1 - 1} {TY + 3} {z0 + 9} minecraft:polished_andesite",
                  f"fill {x0 + 1} {TY + 1} {z0 + 5} {x1 - 1} {TY + 9} {z0 + 5} minecraft:stone_bricks",
                  f"fill {xc - 2} {TY + 1} {z0 + 5} {xc + 2} {TY + 3} {z0 + 5} minecraft:air",
                  _label(xc, TY + 1.4, z1 - 6, K("⇧ 가속", "⇧ Speed"), "aqua", 0.9),
                  _label(xc, TY + 1.6, z0 + 11, K("⤒ 점프대", "⤒ Jump pad"), "green", 0.9), pad],
           setup=_clear_kit() + ["function tinp:give/w21", "function mode:sys/tut_wall"],
           tick=[f"execute at @s if block ~ ~-1 ~ minecraft:light_blue_glazed_terracotta run effect give @s minecraft:speed 3 2 true",
                 f"execute at @s if block ~ ~-1 ~ minecraft:lime_glazed_terracotta if score @s md.tpg matches ..0 run function mode:sys/tut_jump",
                 "execute if score @s md.tpg matches 1.. run scoreboard players remove @s md.tpg 1",
                 f"execute {on} run {NEXT}"], ammo=True)
        g = room(3, i())
        st(K("🤖 실전 연습", "🤖 Live drill"), K("다가오는 연습용 적 4명을 모두 쓰러뜨리세요 (맞아도 다치지 않아요)",
                                               "Take down all 4 training enemies coming at you (they can't hurt you)"),
           "red", "red_concrete",
           setup=_clear_kit() + ["function tinp:give/w21", "function tinp:give/w1", "function mode:sys/tut_husks"],
           tick=[f"execute if score @s md.ttm matches 20.. run function mode:sys/tut_kc"], ammo=True, husk=True)
        g = room(3, i())
        x0, x1, xc, z0, z1 = g["x0"], g["x1"], g["xc"], g["z0"], g["z1"]
        pad, on = _pad(g)
        st(K("🏁 최종 도전", "🏁 Final challenge"),
           K("표적 6번을 맞히고 턱 · 점프대 · 벽을 넘어 금빛 발판까지 · 기록에 도전하세요",
             "Hit the targets 6 times, get over the kerbs, the jump pad and the wall to the gold pad · go for a record"),
           "gold", "purple_concrete",
           build=[f"fill {x0 + 1} {TY + 1} {z1 - 6} {x1 - 1} {TY + 1} {z1 - 6} minecraft:polished_andesite",
                  f"fill {x0 + 1} {TY + 1} {z1 - 9} {x1 - 1} {TY + 1} {z1 - 9} minecraft:polished_andesite",
                  f"fill {xc - 1} {TY} {z0 + 9} {xc + 1} {TY} {z0 + 9} minecraft:lime_glazed_terracotta",
                  f"fill {x0 + 1} {TY + 1} {z0 + 7} {x1 - 1} {TY + 3} {z0 + 7} minecraft:polished_andesite", pad,
                  _mq(x0 + 2, z1 - 11), _mq(x1 - 2, z1 - 11), _mq(x0 + 2, z0 + 3), _mq(x1 - 2, z0 + 3)],
           setup=_clear_kit() + ["function tinp:give/w21", "function tinp:range/reset"],
           tick=["scoreboard players operation @s md.tpg = @s md.ttm", "scoreboard players operation @s md.tpg /= #20 md.tmp",
                 "execute if score #t10 md.tmp matches 0 run " +
                 _ab([_t(K("🎯 명중 ", "🎯 Hits "), "gold"), _sc("t.rht"), _t(" / 6    ⏱ ", "gold"), _sc("md.tpg"), _t(K("초", " s"), "gray")]),
                 f"execute at @s if block ~ ~-1 ~ minecraft:lime_glazed_terracotta unless score @s md.tsub matches 1.. run function mode:sys/tut_jump2",
                 "execute if score @s md.tsub matches 1.. run scoreboard players remove @s md.tsub 1",
                 f"execute {on} unless score @s t.rht matches 6.. if score #t10 md.tmp matches 0 run title @s actionbar " +
                 _t(K("표적을 먼저 6번 맞히세요", "Hit the targets 6 times first"), "red"),
                 f"execute {on} if score @s t.rht matches 6.. run function mode:sys/tut_rec"], ammo=True, timed=True)
    return S


def all_steps(idx):
    return {c: steps(c, idx) for c in COURSES}


# ------------------------------------------------------------------ build (static rooms)
def build_cmds(idx):
    out = ["kill @e[tag=md.tub]", "kill @e[type=minecraft:marker,tag=md.tuw]",
           "fill {} {} {} {} {} {} minecraft:air".format(*OLD)]
    for c, S in all_steps(idx).items():
        cname = COURSES[c][0]
        for i, s in enumerate(S):
            g = room(c, i)
            x0, x1, xc, z0, z1 = g["x0"], g["x1"], g["xc"], g["z0"], g["z1"]
            head = K(f"{cname} {i + 1} / {len(S)}  {s['title']}", f"{EN[cname]} {i + 1} / {len(S)}  {EN[s['title']]}")
            out += [f"fill {x0} {TY - 1} {z0} {x1} {TY + 10} {z1} minecraft:air",
                    f"fill {x0} {TY} {z0} {x1} {TY + 9} {z1} minecraft:smooth_quartz hollow",
                    f"fill {x0} {TY + 1} {z0} {x1} {TY + 1} {z1} minecraft:quartz_bricks hollow",
                    f"fill {x0 + 1} {TY + 1} {z0 + 1} {x1 - 1} {TY + 1} {z1 - 1} minecraft:air",
                    f"fill {x0 + 1} {TY} {z0 + 1} {x1 - 1} {TY} {z1 - 1} minecraft:{s['floor']}",
                    f"fill {x0 + 2} {TY} {z0 + 2} {x1 - 2} {TY} {z1 - 2} minecraft:smooth_stone",
                    f"fill {x0} {TY + 10} {z0} {x1} {TY + 10} {z1} minecraft:barrier"]
            out += s["build"]
            # light: a full layer of light blocks under the ceiling (+ walls) - the range lesson: no dark corners
            out += [f"fill {x0 + 1} {TY + 7} {z0 + 1} {x1 - 1} {TY + 7} {z1 - 1} minecraft:light[level=15] replace minecraft:air",
                    f"fill {x0 + 1} {TY + 3} {z0 + 1} {x0 + 1} {TY + 3} {z1 - 1} minecraft:light[level=15] replace minecraft:air",
                    f"fill {x1 - 1} {TY + 3} {z0 + 1} {x1 - 1} {TY + 3} {z1 - 1} minecraft:light[level=15] replace minecraft:air"]
            out.append(f'summon minecraft:text_display {xc + 0.5} {TY + 6.2} {z0 + 1.2} {{Tags:["md.tub"],billboard:"fixed",alignment:"center",'
                       f'line_width:300,background:1073741824,shadow:1b,brightness:{{sky:15,block:15}},text:[{{text:"{head}",color:"{s["col"]}",bold:true}},'
                       f'{{text:"\\n",color:"white"}},{{text:"{s["hint"]}",color:"white",bold:false}}],transformation:{{left_rotation:[0f,0f,0f,1f],'
                       f'right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.2f,1.2f,1.2f]}}}}')
            sx, sz = x0 + 2.5, z1 - 2.5
            lab, sub = K("🏠 나가기", "🏠 Leave"), K("튜토리얼을 그만두고 로비로", "Leave the tutorial for the lobby")
            out += [f'summon minecraft:block_display {sx - 0.5} {TY + 1} {sz - 0.5} {{Tags:["md.tub"],block_state:{{id:"minecraft:iron_block"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0.1f,0f,0.1f],scale:[0.8f,0.8f,0.8f]}}}}',
                    f'summon minecraft:interaction {sx} {TY + 1} {sz} {{Tags:["md.tub","md.lb","md.lbtexit"],width:1.4f,height:2.2f,response:1b}}',
                    f'summon minecraft:text_display {sx} {TY + 2.7} {sz} {{Tags:["md.tub"],billboard:"center",background:1073741824,shadow:1b,brightness:{{sky:15,block:15}},text:[{{text:"{lab}",color:"gray",bold:true}},{{text:"\\n",color:"gray"}},{{text:"{sub}",color:"gray",bold:false}}],transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.7f,0.7f,0.7f]}}}}']
    return "\n".join(out)


# ------------------------------------------------------------------ runtime
def build(p, idx):
    """mode pack functions (p = the mode pack); call from extra2.mode()"""
    AS = all_steps(idx)
    p.fn("mode:sys/tut_build", build_cmds(idx))
    # load: objectives, boss bars, constants
    bars = ["bossbar remove mode:tut" + str(n) for n in range(1, 6)]
    for c, S in AS.items():
        cname, col, _ = COURSES[c]
        for i, s in enumerate(S):
            nm = K(f"{cname} {i + 1} / {len(S)} · {s['title']}", f"{EN[cname]} {i + 1} / {len(S)} · {EN[s['title']]}")
            bid = f"mode:tut_c{c}_{i + 1}"
            bars += [f'bossbar add {bid} {{"text":"{nm}","color":"{col}"}}', f'bossbar set {bid} name {{"text":"{nm}","color":"{col}"}}',
                     f"bossbar set {bid} color {'green' if c == 1 else 'blue' if c == 2 else 'red'}",
                     f"bossbar set {bid} max {len(S)}", f"bossbar set {bid} value {i + 1}"]
    p.fn("mode:sys/tut_load", "\n".join(
        ["scoreboard objectives add md.tst dummy", "scoreboard objectives add md.ttm dummy", "scoreboard objectives add md.tuo dummy",
         "scoreboard objectives add md.tc dummy", "scoreboard objectives add md.tpg dummy", "scoreboard objectives add md.tsub dummy",
         "scoreboard objectives add md.td1 dummy", "scoreboard objectives add md.td2 dummy", "scoreboard objectives add md.td3 dummy",
         "scoreboard objectives add md.tb1 dummy", "scoreboard objectives add md.tb3 dummy",
         "scoreboard players set #600 md.tmp 600", "scoreboard players set #20 md.tmp 20", "scoreboard players set #10 md.tmp 10",
         f"forceload add {AX0} {AZ0} {AX1} {AZ1}"] + bars))
    # the menu: three courses, ✔ on the finished ones
    p.fn("mode:tutorial", "function mode:sys/tut_menu")
    p.fn("mode:sys/lb_tut", "function mode:sys/tut_menu")
    p.fn("mode:sys/tut_menu", "\n".join(
        [f'data modify storage mode:tmp tm.d{c} set value ""' for c in COURSES] +
        [f'execute if score @s md.td{c} matches 1.. run data modify storage mode:tmp tm.d{c} set value "✔ "' for c in COURSES] +
        ["function mode:sys/tut_menu_m with storage mode:tmp tm"]))
    title = K("📘 튜토리얼", "📘 Tutorial")
    body = K("코스를 고르세요 · ✔ = 마친 코스 · 언제든 🏠 나가기로 로비로", "Pick a course · ✔ = finished · 🏠 Leave takes you back to the lobby any time")
    close = K("닫기", "Close")
    acts = []
    for c, (cname, col, desc) in COURSES.items():
        acts.append('{label:[{text:"$(d' + str(c) + ')",color:"green"},{text:"' + cname + '",color:"' + col + '",bold:true}],'
                    'tooltip:{text:"' + desc + '"},width:300,action:{type:"minecraft:run_command",command:"/trigger md.act set ' + str(179 + c) + '"}}')
    acts_d = ",".join(acts)
    p.fn("mode:sys/tut_menu_m",
         '$dialog show @s {type:"minecraft:multi_action",title:{text:"' + title + '",color:"aqua",bold:true},'
         'body:[{type:"minecraft:plain_message",width:320,contents:{text:"' + body + '",color:"gray"}}],columns:1,pause:false,'
         'after_action:"close",can_close_with_escape:true,actions:[' + acts_d + '],exit_action:{label:{text:"' + close + '",color:"gray"},width:200}}')
    # descriptions of the courses (chat, on start)
    p.fn("mode:sys/tut_start", f"""
$scoreboard players set #tc md.tmp $(c)
execute if score #st md.tmp matches 1..2 if entity @s[tag=md.in,tag=!md.out] run return run tellraw @s {{"text":"{K("게임 중에는 튜토리얼에 갈 수 없어요", "You can't go to the tutorial during a game")}","color":"red"}}
execute unless score #lbok md.tmp matches 1 run return run tellraw @s {{"text":"{K("튜토리얼을 짓는 중이에요 · 잠시 뒤 다시", "The tutorial is being built · try again in a moment")}","color":"gray"}}
execute if entity @s[tag=md.tut] run function mode:sys/tut_off
tag @s remove md.lobby
tag @s remove md.inr
tag @s add md.tut
tag @s add t.armed
tag @s add t.tgt
tag @s remove t.dead
clear @s
function tinp:sup/reset
function tinp:skill/remove
function tinp:skill/remove2
function tinp:aug/reset
effect clear @s
gamemode adventure @s
function tinp:arena/give_menu
function mode:sys/lobby_env
scoreboard players operation @s md.tc = #tc md.tmp
scoreboard players set @s md.tst 1
function mode:sys/tut_go
""")
    p.fn("mode:sys/lb_texit", "function mode:sys/to_lobby")
    # step start: dispatch to the step's setup
    p.fn("mode:sys/tut_go", "\n".join(
        ["scoreboard players set @s md.ttm 0", "scoreboard players set @s md.tpg 0", "scoreboard players set @s md.tsub 0",
         "title @s times 5 70 10", "effect give @s minecraft:instant_health 1 4 true"] +
        [f"execute if score @s md.tc matches {c} if score @s md.tst matches {i + 1} run function mode:sys/tut/c{c}s{i + 1}"
         for c, S in AS.items() for i in range(len(S))] +
        # 2026-12-24 (user report "단계가 넘어갈 때 소리가 너무 빨리 끊겨"): one sound per step, played AFTER the setup's tp at
        # the player's new position (a plain ~ ~ ~ is the old room: the sound was left behind and cut off)
        ["function mode:sys/tut_bars",
         "execute if entity @s[tag=md.tlv] at @s run playsound minecraft:entity.player.levelup player @s ~ ~ ~ 1 1.2",
         "execute unless entity @s[tag=md.tlv] at @s run playsound minecraft:block.note_block.chime player @s ~ ~ ~ 1 1.2",
         "tag @s remove md.tlv"]))
    for c, S in AS.items():
        cname, col, _ = COURSES[c]
        for i, s in enumerate(S):
            g = room(c, i)
            p.fn(f"mode:sys/tut/c{c}s{i + 1}", "\n".join(
                [f"tp @s {g['xc'] + 0.5} {TY + 1} {g['z1'] - 2.5} 180 0", f"spawnpoint @s {g['xc']} {TY + 1} {g['z1'] - 3}",
                 f'title @s title {{"text":"{s["title"]}","color":"{s["col"]}","bold":true}}',
                 f'title @s subtitle {{"text":"{K(f"{cname} · {i + 1} / {len(S)}", f"{EN[cname]} · {i + 1} / {len(S)}")}","color":"{col}"}}',
                 f'tellraw @s [{{"text":"{s["title"]}","color":"{s["col"]}","bold":true}},{{"text":"  ","color":"white"}},{{"text":"{s["hint"]}","color":"white"}}]'] +
                s["setup"]))
            p.fn(f"mode:sys/tut/c{c}s{i + 1}t", "\n".join(s["tick"]))
    # per tick (players in the tutorial)
    disp = [f"execute as @a[tag=md.tut,scores={{md.tc={c},md.tst={i + 1}}}] at @s run function mode:sys/tut/c{c}s{i + 1}t"
            for c, S in AS.items() for i in range(len(S))]
    p.fn("mode:sys/tut_tick", "\n".join(
        ["scoreboard players set @a[tag=md.tut] t.prot 3", "scoreboard players add @a[tag=md.tut] md.ttm 1",
         "scoreboard players add #t10 md.tmp 1", "execute if score #t10 md.tmp matches 10.. run scoreboard players set #t10 md.tmp 0",
         f"execute as @a[tag=md.tut] unless entity @s[x={AX0},y={TY - 3},z={AZ0},dx={AX1 - AX0},dy=16,dz={AZ1 - AZ0}] run function mode:sys/tut_off"] + disp))
    p.fn("mode:sys/tut_next", "\n".join(
        ["scoreboard players add @s md.tst 1", "tag @s add md.tlv",
         "function mode:sys/tut_bomb_kill", "function mode:sys/tut_husk_kill"] +
        [f"execute if score @s md.tc matches {c} if score @s md.tst matches {len(S) + 1}.. run return run function mode:sys/tut_done" for c, S in AS.items()] +
        [f'tellraw @s {{"text":"{K("✔ 잘했어요! 다음 단계로 이동해요", "✔ Well done! On to the next step")}","color":"green"}}', "function mode:sys/tut_go"]))
    done_t = K("🎉 코스 완료!", "🎉 Course complete!")
    done_sub = K("로비의 📘 튜토리얼에서 다른 코스도 해 보세요", "Try the other courses at the lobby's 📘 Tutorial")
    p.fn("mode:sys/tut_done", "\n".join(
        [f"execute if score @s md.tc matches {c} run scoreboard players set @s md.td{c} 1" for c in COURSES] +
        ["title @s times 5 70 15", f'title @s title {{"text":"{done_t}","color":"gold","bold":true}}',
         f'title @s subtitle {{"text":"{done_sub}","color":"white"}}'] +
        [f'execute if score @s md.tc matches {c} run tellraw @s [{{"text":"🎉 ","color":"gold"}},{{"text":"{COURSES[c][0]}","color":"{COURSES[c][1]}","bold":true}},'
         f'{{"text":"{K(" 코스를 마쳤어요 · 로비로 돌아갑니다", " course finished · back to the lobby")}","color":"gold"}}]' for c in COURSES] +
        ["tag @s remove md.tlv", "function mode:sys/to_lobby",
         "execute at @s run playsound minecraft:ui.toast.challenge_complete player @s ~ ~ ~ 1 1"]))
    # timed steps (basic 8, advanced 7): record = ticks, best kept per course (md.tb1 / md.tb3)
    rec, best = K("⏱ 기록 ", "⏱ Time "), K("🏆 새 최고 기록!", "🏆 New best!")
    p.fn("mode:sys/tut_rec", "\n".join([
        "scoreboard players operation #s md.tmp = @s md.ttm", "scoreboard players operation #s md.tmp /= #20 md.tmp",
        "scoreboard players operation #f md.tmp = @s md.ttm", "scoreboard players operation #f md.tmp %= #20 md.tmp",
        "scoreboard players operation #f md.tmp /= #2 md.tmp",
        f'tellraw @s [{{"text":"{rec}","color":"gold"}},{{"score":{{"name":"#s","objective":"md.tmp"}},"color":"white"}},{{"text":".","color":"white"}},{{"score":{{"name":"#f","objective":"md.tmp"}},"color":"white"}},{{"text":"{K("초", " s")}","color":"gray"}}]',
        "execute if score @s md.tc matches 1 unless score @s md.tb1 matches 1.. run scoreboard players operation @s md.tb1 = @s md.ttm",
        "execute if score @s md.tc matches 3 unless score @s md.tb3 matches 1.. run scoreboard players operation @s md.tb3 = @s md.ttm",
        f'execute if score @s md.tc matches 1 if score @s md.ttm < @s md.tb1 run tellraw @s {{"text":"{best}","color":"gold","bold":true}}',
        f'execute if score @s md.tc matches 3 if score @s md.ttm < @s md.tb3 run tellraw @s {{"text":"{best}","color":"gold","bold":true}}',
        "execute if score @s md.tc matches 1 if score @s md.ttm < @s md.tb1 run scoreboard players operation @s md.tb1 = @s md.ttm",
        "execute if score @s md.tc matches 3 if score @s md.ttm < @s md.tb3 run scoreboard players operation @s md.tb3 = @s md.ttm",
        NEXT]))
    p.fn("mode:sys/tut_retry", "\n".join([
        f'title @s actionbar {{"text":"{K("⏱ 시간 초과 · 처음부터 다시", "⏱ Time is up · starting again")}","color":"red"}}',
        "playsound minecraft:block.note_block.bass player @s ~ ~ ~ 1 0.6",
        "function tinp:range/reset", "scoreboard players set @s md.ttm 0"]))
    # bomb site (advanced 3)
    p.fn("mode:sys/tut_plant", "\n".join([
        "scoreboard players add @s md.tpg 2",
        "effect give @s minecraft:slowness 1 4 true",
        "execute if score #t10 md.tmp matches 0 run " + _ab([_t(K("💣 설치 중 ", "💣 Planting "), "gold", True), _sc("md.tpg", "gold"), _t(" / 60", "gray")]),
        "execute if score @s md.tpg matches 60.. run function mode:sys/tut_planted"]))
    p.fn("mode:sys/tut_planted", "\n".join([
        "scoreboard players set @s md.tsub 1", "scoreboard players set @s md.tpg 0",
        "scoreboard players operation #me md.tmp = @s t.pid",
        'execute align xz run summon minecraft:block_display ~0.2 ~ ~0.2 {Tags:["md.tbm","md.tbn"],block_state:{id:"minecraft:tnt"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.6f,0.6f]}}',
        "scoreboard players operation @e[type=minecraft:block_display,tag=md.tbn] md.tuo = #me md.tmp",
        "tag @e[type=minecraft:block_display,tag=md.tbn] remove md.tbn",
        "playsound minecraft:block.note_block.pling player @s ~ ~ ~ 1 1.8",
        f'title @s actionbar {{"text":"{K("💣 설치 완료! 이제 폭탄 옆에서 Shift 5초로 해체하세요", "💣 Planted! Now hold Shift next to the bomb for 5 s to defuse it")}","color":"gold"}}',
        f'tellraw @s {{"text":"{K("💣 설치 완료! 실제 돌파전에선 공격팀이 설치하고 수비팀이 해체해요", "💣 Planted! In a real Breakthrough the attackers plant and the defenders defuse")}","color":"gold"}}']))
    p.fn("mode:sys/tut_defuse", "\n".join([
        "scoreboard players add @s md.tpg 2",
        "effect give @s minecraft:slowness 1 6 true",
        "execute if score #t10 md.tmp matches 0 run " + _ab([_t(K("✂ 해체 중 ", "✂ Defusing "), "aqua", True), _sc("md.tpg", "aqua"), _t(" / 100", "gray")]),
        "execute if score @s md.tpg matches 100.. run function mode:sys/tut_next"]))
    p.fn("mode:sys/tut_bomb_kill", "\n".join([
        "scoreboard players operation #me md.tmp = @s t.pid",
        "execute as @e[type=minecraft:block_display,tag=md.tbm] if score @s md.tuo = #me md.tmp run kill @s"]))
    # gimmick room: breakable wall (a TINP wall marker, gimmicks.py wl/*), jump pad
    g = room(3, 4)
    p.fn("mode:sys/tut_wall", f"""
execute positioned {g['xc'] + 0.5} {TY + 2} {g['z0'] + 5.5} unless entity @e[type=minecraft:marker,tag=md.tuw,distance=..1] run summon minecraft:marker ~ ~ ~ {{Tags:["t.wl","t.wlx","t.wl5","md.tuw"]}}
execute positioned {g['xc'] + 0.5} {TY + 2} {g['z0'] + 5.5} as @e[type=minecraft:marker,tag=md.tuw,distance=..1] at @s run function tinp:wl/set
""")
    for nm, sc in (("tut_jump", "md.tpg"), ("tut_jump2", "md.tsub")):
        p.fn(f"mode:sys/{nm}", "\n".join([
            f"scoreboard players set @s {sc} 30",
            "effect give @s minecraft:levitation 1 4 true", "effect give @s minecraft:slow_falling 3 0 true",
            "particle minecraft:cloud ~ ~0.2 ~ 0.3 0.1 0.3 0.05 15 normal @a",
            "playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 1.2"]))
    # live drill: 4 training husks of this player (no damage), the kill check
    g = room(3, 5)
    p.fn("mode:sys/tut_husks", "\n".join(
        ["function mode:sys/tut_husk_kill", "scoreboard players operation #me md.tmp = @s t.pid"] +
        [f'summon minecraft:husk {g["xc"] + dx + 0.5} {TY + 1} {g["z0"] + 3.5} {{Tags:["md.tuz","md.tun"],PersistenceRequired:1b,CustomName:{{text:"{K("연습용 적", "Training enemy")}",color:"red"}},attributes:[{{id:"minecraft:attack_damage",base:0d}},{{id:"minecraft:movement_speed",base:0.17d}}]}}'
         for dx in (-5, -2, 2, 5)] +
        ["scoreboard players operation @e[type=minecraft:husk,tag=md.tun] md.tuo = #me md.tmp",
         "tag @e[type=minecraft:husk,tag=md.tun] remove md.tun"]))
    p.fn("mode:sys/tut_kc", "\n".join([
        "scoreboard players operation #me md.tmp = @s t.pid", "scoreboard players set #tn md.tmp 0",
        "execute as @e[type=minecraft:husk,tag=md.tuz] if score @s md.tuo = #me md.tmp run scoreboard players add #tn md.tmp 1",
        "execute if score #t10 md.tmp matches 0 run " + _ab([_t(K("💀 남은 적 ", "💀 Enemies left "), "red", True), '{"score":{"name":"#tn","objective":"md.tmp"},"color":"white"}']),
        f"execute if score #tn md.tmp matches 0 run {NEXT}"]))
    p.fn("mode:sys/tut_husk_kill", "\n".join([
        "scoreboard players operation #me md.tmp = @s t.pid",
        "execute as @e[type=minecraft:husk,tag=md.tuz] if score @s md.tuo = #me md.tmp at @s run tp @s ~ -200 ~",
        "execute as @e[type=minecraft:husk,tag=md.tuz] if score @s md.tuo = #me md.tmp run kill @s"]))
    # leaving (finished, the exit station, a game took the player, out of the rooms)
    p.fn("mode:sys/tut_off", """
tag @s remove md.tut
function mode:sys/tut_bomb_kill
function mode:sys/tut_husk_kill
scoreboard players set @s md.tst 0
scoreboard players set @s md.tc 0
tag @s remove t.tmo
tag @s remove t.trl
tag @s remove t.tqd
tag @s remove t.tmk
tag @s remove t.tth
execute unless score #st md.tmp matches 1..2 run function tinp:skill/remove
execute unless score #st md.tmp matches 1..2 run function tinp:skill/remove2
execute unless score #st md.tmp matches 1..2 run function tinp:aug/reset
function mode:sys/tut_bars
""")
    bl = []
    for c, S in AS.items():
        for i in range(len(S)):
            bid, sel = f"mode:tut_c{c}_{i + 1}", f"@a[tag=md.tut,scores={{md.tc={c},md.tst={i + 1}}}]"
            bl += [f"execute store result score #tb md.tmp if entity {sel}",
                   f"execute if score #tb md.tmp matches 0 run bossbar set {bid} visible false",
                   f"execute if score #tb md.tmp matches 1.. run bossbar set {bid} players {sel}",
                   f"execute if score #tb md.tmp matches 1.. run bossbar set {bid} visible true"]
    p.fn("mode:sys/tut_bars", "\n".join(bl))
    # once a second: protection (not in the healing step), ammo in shooting steps, cleanup
    heal = [f"md.tc={c},md.tst={i + 1}" for c, S in AS.items() for i, s in enumerate(S) if s.get("heal")]
    ammo = [f"md.tc={c},md.tst={i + 1}" for c, S in AS.items() for i, s in enumerate(S) if s.get("ammo")]
    husk = [f"md.tc={c},md.tst={i + 1}" for c, S in AS.items() for i, s in enumerate(S) if s.get("husk")]
    p.fn("mode:sys/tut_sec", "\n".join(
        ["tag @a[tag=md.tut] add md.tpr"] + [f"tag @a[tag=md.tut,scores={{{h}}}] remove md.tpr" for h in heal] +
        ["execute as @a[tag=md.tpr] run effect give @s minecraft:resistance 2 4 true",
         "execute as @a[tag=md.tpr] run effect give @s minecraft:regeneration 2 3 true", "tag @a remove md.tpr"] +
        [f"execute as @a[tag=md.tut,scores={{{a}}}] run function tinp:range/ammo" for a in ammo] +
        [f"execute as @e[type=minecraft:item,x={AX0},y={TY - 3},z={AZ0},dx={AX1 - AX0},dy=16,dz={AZ1 - AZ0}] unless items entity @s contents *[minecraft:custom_data~{{tg:1b}}] run kill @s",
         "tag @e[type=minecraft:husk,tag=md.tuz] add md.tuk"] +
        [f"execute as @a[tag=md.tut,scores={{{h}}}] run function mode:sys/tut_keep" for h in husk] +
        ["execute as @e[type=minecraft:husk,tag=md.tuk] at @s run tp @s ~ -200 ~", "kill @e[type=minecraft:husk,tag=md.tuk]",
         "tag @e[type=minecraft:block_display,tag=md.tbm] add md.tuk"] +
        [f"execute as @a[tag=md.tut,scores={{md.tc=3}}] run function mode:sys/tut_keep2"] +
        ["kill @e[type=minecraft:block_display,tag=md.tuk]", "function mode:sys/tut_bars"]))
    p.fn("mode:sys/tut_keep", """
scoreboard players operation #me md.tmp = @s t.pid
execute as @e[type=minecraft:husk,tag=md.tuk] if score @s md.tuo = #me md.tmp run tag @s remove md.tuk
""")
    p.fn("mode:sys/tut_keep2", """
scoreboard players operation #me md.tmp = @s t.pid
execute as @e[type=minecraft:block_display,tag=md.tuk] if score @s md.tuo = #me md.tmp run tag @s remove md.tuk
""")


class _Dry:
    """collects the texts (K) without writing anything"""
    def fn(self, *a, **k):
        pass


def tut_idx():
    import dp_items
    import attach
    return {"holo": attach.ITEM_IDS[("optic", attach.OPTS["optic"].index("holo"))], "card_skill": getattr(dp_items, "TUT_CARD", 133), "up": dp_items.up_id(dp_items.AMMO_CLS.index("rifle"), 1)}


def register_all():
    build(_Dry(), tut_idx())
    build_cmds(tut_idx())
