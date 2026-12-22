"""Skills 123..136 (2026-12-15 user request: 행운의 카드, 지점 강하 and "다양한 스킬들을 더 많이").

123 행운의 카드 (Lucky Card): never runs out. Shift + right-click starts the shuffle, right-click stops it and draws a
    card (weighted: white the most), right-click throws it (1.5 s reload, the card stays). Shift + right-click while
    shuffling cancels it and keeps the card you had. Hit: red ×1.15 damage, yellow stun, blue glowing, green poison,
    white plain, black blindness.
124 지점 강하 (Point Drop): rise very high, hold right-click to mark the landing spot, release to drop there
    (no fall damage, a shock wave on landing).
125..136: more skills of every category.
137 배신, 해킹, 그리고 내꺼! (2026-12-16): enemy placed skills within 20 blocks become mine (STEAL).
Skill cards now keep the number in 8 bits (dp_items: up to 255).
"""

# n, key, ko, en, item model, charges, recharge s, kills, description ko, en
ROWS = [
    (123, "luckycard", "행운의 카드", "Lucky Card", "paper", 1, 1, 999,
     "무제한 · Shift + 우클릭 셔플, 우클릭으로 멈춰 카드 뽑기, 우클릭으로 던지기(1.5초 장전) · 빨강 피해 ×1.15 · 노랑 기절 · 파랑 발광 · 초록 독 · 하양 보통 · 검정 실명",
     "Unlimited · Shift + right-click shuffles, right-click draws, right-click throws (1.5 s reload) · red ×1.15 damage · yellow stun · blue glow · green poison · white plain · black blind"),
    (124, "droppoint", "지점 강하", "Point Drop", "elytra", 1, 180, 15,
     "아주 높이 떠오른 뒤 우클릭을 꾹 눌러 내릴 곳을 고르고, 떼면 그곳으로 낙하 · 착지 충격파 피해 8 · 낙하 피해 없음",
     "Rise very high, hold right-click to pick the landing spot, release to drop there · 8 damage shock wave on landing · no fall damage"),
    (125, "skybolt", "낙뢰", "Sky Bolt", "lightning_rod", 2, 35, 5,
     "바라보는 방향으로 6 · 11 · 16칸 앞에 0.5초 간격으로 벼락 3번 · 반경 2.5칸 안의 적에게 피해 9",
     "Three bolts strike 6, 11 and 16 blocks ahead, 0.5 s apart · 9 damage within 2.5 blocks"),
    (126, "buzzsaw", "회전 톱날", "Buzzsaw", "stonecutter", 2, 40, 6,
     "5초 동안 톱날이 내 주위를 돎 · 2.8칸 안의 적에게 0.5초마다 피해 3",
     "Saw blades circle you for 5 s · 3 damage every 0.5 s within 2.8 blocks"),
    (127, "gravpull", "중력 붕괴", "Gravity Collapse", "ender_eye", 2, 45, 6,
     "바라보는 곳에 3초 동안 중력점 · 7칸 안의 적을 끌어당기고 1초마다 피해 2",
     "A gravity point where you look for 3 s · pulls enemies within 7 blocks and deals 2 every second"),
    (128, "healtotem", "치유 토템", "Healing Totem", "totem_of_undying", 2, 45, 5,
     "발밑에 8초 토템 · 5칸 안에 있으면 재생 II",
     "A totem at your feet for 8 s · Regeneration II within 5 blocks"),
    (129, "steelskin", "강철 피부", "Steel Skin", "iron_chestplate", 2, 35, 5,
     "5초 동안 받는 피해 크게 줄어듦(저항 III)",
     "Take much less damage for 5 s (Resistance III)"),
    (130, "sprintburst", "순간 질주", "Sprint Burst", "sugar", 3, 25, 3,
     "4초 동안 신속 III · 점프 강화",
     "Speed III and Jump Boost for 4 s"),
    (131, "hookshot", "갈고리 사슬", "Hookshot", "lead", 3, 20, 4,
     "바라보는 곳(30칸)으로 사슬을 걸어 끌려감",
     "Hook where you look (30 blocks) and get pulled there"),
    (132, "poisondart", "독침", "Poison Dart", "spider_eye", 3, 25, 4,
     "40칸 독침 · 처음 맞은 적에게 피해 4 + 5초 독",
     "A 40-block dart · first enemy hit takes 4 and is poisoned for 5 s"),
    (133, "shockleap", "충격 도약", "Shock Leap", "rabbit_foot", 2, 30, 5,
     "높이 뛰어올랐다가 착지할 때 3.5칸 안의 적에게 피해 8 · 띄워 올림",
     "Leap up; on landing 8 damage within 3.5 blocks and knock them up"),
    (134, "reconping", "정찰 신호", "Recon Ping", "spyglass", 2, 40, 5,
     "40칸 안의 적을 6초 동안 발광시킴",
     "Enemies within 40 blocks glow for 6 s"),
    (135, "absorbwall", "흡수 보호막", "Absorb Barrier", "golden_apple", 2, 40, 5,
     "8초 동안 추가 체력 12 (흡수)",
     "12 extra health for 8 s (Absorption)"),
    (136, "timewarp", "시간 가속", "Time Rush", "clock", 2, 40, 6,
     "4초 동안 나만 빨라지고(신속 II) 연사 · 재장전이 2배 빨라짐",
     "For 4 s you speed up (Speed II) and fire and reload twice as fast"),
    # 2026-12-16 (user request): 배신 — enemy placed skills (sentry, mines …) within 20 blocks become mine
    (137, "betray", "배신, 해킹, 그리고 내꺼!", "Betray, Hack, and Mine!", "book", 1, 60, 15,
     "상대의 설치물 또는 스킬을 내 것으로 만듦 · 20칸 안의 적 센트리 터렛 · 지뢰 · 덫 · 곰덫 · 폭발 배럴 · 늑대 · 용병 · 장판 등 · 빼앗을 것이 없으면 횟수를 쓰지 않음",
     "Turns the enemy's placed skills into yours · enemy sentries, mines, traps, bear traps, barrels, wolves, mercenaries and zones within 20 blocks · not used up when there is nothing to take"),
    # 2026-12-16 (user request): 139 체크메이트 · 140 최면 · 142 전술 핵 (138 · 141 are drawn weapons: skill_weapons.NEW_LATE)
    (139, "checkmate", "체크메이트", "Checkmate", "tinp:sk/chess_pawn", 3, 20, 5,
     "들 때마다 체스 기물 하나로 바뀜 · 우클릭하면 그 기물이 움직이는 칸(내 주위 5×5 · 룩은 + 모양 · 나이트는 L자)을 표시하고 바닥에서 송곳니가 솟아오름 · 칸마다 피해 8",
     "Turns into a chess piece every time you hold it · right-click marks the squares that piece moves to (5×5 around you · rook a + shape · knight an L) and fangs burst from the floor · 8 damage each"),
    (140, "hypnosis", "최면", "Hypnosis", "heart_of_the_sea", 1, 42, 42,
     "맵의 모든 플레이어(아군 포함, 나 빼고)의 스킬 횟수를 0으로 만들고 충전을 처음부터 다시 · 15초 동안 총 사용 불가",
     "Every player on the map (allies too, not you) drops to 0 skill charges and starts recharging from zero · guns locked for 15 s"),
    (142, "tacnuke", "전술 핵", "Tactical Nuke", "end_crystal", 1, 999, 45,
     "10초 카운트다운 · 모든 플레이어가 점점 느려지다 완전히 멈춤 · 0이 되면 맵의 모든 플레이어(나 포함)에게 무적을 무시한 피해 999 · 즉사",
     "10 s countdown · every player slows down until they can't move · at 0 every player on the map (you too) takes 999 damage that ignores invulnerability · instant death"),
]

# 139: chess pieces (score t.chp): key, ko, en, symbol, squares (left +x, forward +z) inside the 5x5 around the player
_RK = [(0, 1), (0, 2), (0, -1), (0, -2), (1, 0), (2, 0), (-1, 0), (-2, 0)]
_BS = [(a * d, b * d) for a in (1, -1) for b in (1, -1) for d in (1, 2)]
CHESS = [("pawn", "폰", "Pawn", "♟", [(0, 1), (0, 2), (-1, 1), (1, 1)]),
         ("knight", "나이트", "Knight", "♞", [(1, 2), (-1, 2), (1, -2), (-1, -2), (2, 1), (-2, 1), (2, -1), (-2, -1)]),
         ("bishop", "비숍", "Bishop", "♝", _BS),
         ("rook", "룩", "Rook", "♜", _RK),
         ("queen", "퀸", "Queen", "♛", _RK + _BS),
         ("king", "킹", "King", "♚", [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)])]
assert all(max(abs(a), abs(b)) <= 2 for c in CHESS for a, b in c[4])
# dp_skills: skills whose item model changes: model with $(m), lines that set si.m, extra custom_data
ITEM_DYN = {139: ("tinp:sk/chess_$(m)",
                  ['data modify storage tinp:tmp si.m set value "pawn"'] +
                  [f'execute if score @s t.chp matches {i} run data modify storage tinp:tmp si.m set value "{c[0]}"' for i, c in enumerate(CHESS)],
                  "chs:1b")}
# 142: who the nuke reaches (not the lobby, range or tutorial)
NUKE_V = "@a[gamemode=!spectator,gamemode=!creative,tag=!md.lobby,tag=!md.inr,tag=!md.tut]"


def chess_model(key):
    from models import G
    g = G()
    W, A = "quartz", "gold"
    g.b([4, 0, 4], [12, 1.5, 12], W)
    g.b([5, 1.5, 5], [11, 2.5, 11], A)
    if key == "pawn":
        g.b([6.5, 2.5, 6.5], [9.5, 7, 9.5], W)
        g.b([5.5, 7, 5.5], [10.5, 7.8, 10.5], A)
        g.b([6, 7.8, 6], [10, 11.5, 10], W)
    elif key == "rook":
        g.b([5.5, 2.5, 5.5], [10.5, 10, 10.5], W)
        g.b([4.5, 10, 4.5], [11.5, 11.5, 11.5], W)
        for x in (4.5, 9.5):
            for z in (4.5, 9.5):
                g.b([x, 11.5, z], [x + 2, 13.5, z + 2], A)
    elif key == "bishop":
        g.b([6, 2.5, 6], [10, 9, 10], W)
        g.b([5.5, 9, 5.5], [10.5, 13, 10.5], W)
        g.b([7.6, 10.5, 5.4], [8.4, 12.6, 10.6], "red")
        g.b([7.2, 13, 7.2], [8.8, 15, 8.8], A)
    elif key == "knight":
        g.b([5.5, 2.5, 6], [10.5, 8, 10], W)
        g.b([6, 8, 5.5], [10, 13, 9.5], W)
        g.b([6.5, 10, 2.5], [9.5, 12.5, 6], W)
        g.b([6.5, 13, 8], [7.5, 14.5, 9], W)
        g.b([8.5, 13, 8], [9.5, 14.5, 9], W)
        g.b([7.5, 8, 9.5], [8.5, 13.5, 10.5], A)
        g.b([6.4, 11.4, 4.5], [9.6, 11.9, 5.2], "blk")
    elif key == "queen":
        g.b([6, 2.5, 6], [10, 11, 10], W)
        g.b([5, 11, 5], [11, 12, 11], A)
        for x in (5, 9.5):
            for z in (5, 9.5):
                g.b([x, 12, z], [x + 1.5, 14.5, z + 1.5], A)
        g.b([7, 12, 7], [9, 15, 9], W)
    else:
        g.b([6, 2.5, 6], [10, 12, 10], W)
        g.b([5, 12, 5], [11, 13, 11], A)
        g.b([7.3, 13, 7.3], [8.7, 16.5, 8.7], A)
        g.b([6, 14.5, 7.3], [10, 15.7, 8.7], A)
    return g.E

# 137: what can be stolen = skills placed in the world (tag, ko). Skills that stay on their owner (portable shield,
# blades, healing drone, buzzsaw, point drop, hookshot …) are left out: their owner would move to the thief.
STEAL = [("t.stur", "센트리 터렛"), ("t.smine", "지뢰"), ("t.strap", "덫 와이어"), ("t.s54", "곰덫"), ("t.brl", "폭발 배럴"),
         ("t.smed", "의료 비컨"), ("t.s91", "응원 깃발"), ("t.s59", "정찰 드론"),
         ("t.s109", "자폭 드론"), ("t.swolf", "추적 늑대"), ("t.smerc", "용병"), ("t.s48", "네이팜 지대"),
         ("t.s60", "독가스"), ("t.s92", "정지장"), ("t.s107", "화염 고리"), ("t.s108", "얼음 지대"),
         ("t.s110", "중력 우물"), ("t.s127", "중력 붕괴"), ("t.s68", "블랙홀"), ("t.s99", "화살비")]

ENT_LINES = "".join(f"execute if entity @s[tag=t.s{n}] run return run function tinp:skill/s{n}/ent\n"
                    for n in (123, 124, 125, 126, 127, 131, 133, 136, 139, 142)) + \
            "execute if entity @s[tag=t.s123p] run return run function tinp:skill/s123/fly\n" + \
            "execute if entity @s[tag=t.s139f] run return run function tinp:skill/s139/fent\n"

# categories (skills_v10.CATS gets these)
CAT_ADD = {"special": [123, 137, 140, 142], "move": [124, 130, 131], "ranged": [125], "mixed": [126, 127],
           "support": [135, 136], "close": [133, 139], "weapon": [138, 141]}
# 2026-12-18 (user approved D): 128 · 129 · 132 · 134 removed (dp_skills.REMOVED); 136 is now a self buff (support)

# lucky card colours: id, ko, colour, item, weight (white the most, every card its own chance)
CARDS = [(1, "빨강", "red", "red_stained_glass_pane", 15), (2, "노랑", "yellow", "yellow_stained_glass_pane", 12),
         (3, "파랑", "blue", "blue_stained_glass_pane", 13), (4, "초록", "green", "lime_stained_glass_pane", 11),
         (5, "하양", "white", "white_stained_glass_pane", 41), (6, "검정", "dark_gray", "black_stained_glass_pane", 8)]
assert sum(c[4] for c in CARDS) == 100 and max(CARDS, key=lambda c: c[4])[0] == 5
assert len({c[4] for c in CARDS}) == len(CARDS)
CARD_EN = {1: "Red", 2: "Yellow", 3: "Blue", 4: "Green", 5: "White", 6: "Black"}


def build(p):
    F = p.fn

    def msg(key, ko, en, color):
        return f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'

    # ------------------------------------------------------------ 123 lucky card
    F("skill/s123/use", f"""
scoreboard players set #skok t.tmp 0
execute if entity @s[tag=t.crouch] run return run function tinp:skill/s123/shift
execute if score @s t.lcs matches 1 run return run function tinp:skill/s123/draw
execute unless score @s t.lcc matches 1.. run return run {msg("sk.m123a", "Shift + 우클릭으로 카드를 섞으세요", "Shift + right-click to shuffle", "gray")}
execute if score #tick t.sys < @s t.lct run return run {msg("sk.m123b", "카드 장전 중…", "Reloading the card…", "gray")}
function tinp:skill/s123/throw
""")
    F("skill/s123/shift", f"""
execute if score @s t.lcs matches 1 run return run function tinp:skill/s123/cancel
scoreboard players set @s t.lcs 1
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s123","t.snew"]}}
function tinp:skill/claim {{life:6000}}
playsound minecraft:item.book.page_turn player @a ~ ~ ~ 1 1.4
""")
    F("skill/s123/cancel", f"""
scoreboard players set @s t.lcs 0
playsound minecraft:item.book.put player @s ~ ~ ~ 1 1
execute unless score @s t.lcc matches 1.. run return run {msg("sk.m123c", "셔플 해제", "Shuffle cancelled", "gray")}
{msg("sk.m123d", "셔플 해제 · 원래 카드를 그대로 써요", "Shuffle cancelled · keeping your card", "gray")}
""")
    draw = ["scoreboard players set @s t.lcs 0", "execute store result score #r t.tmp run random value 1..100"]
    lo = 1
    for cid, ko, col, item, w in CARDS:
        draw.append(f"execute if score #r t.tmp matches {lo}..{lo + w - 1} run scoreboard players set @s t.lcc {cid}")
        lo += w
    for cid, ko, col, item, w in CARDS:
        draw.append(f'execute if score @s t.lcc matches {cid} run title @s actionbar [{{"text":"🃏 ","color":"white"}},'
                    f'{{"translate":"{p.t(f"sk.lc{cid}", ko, CARD_EN[cid])}","fallback":"{ko}","color":"{col}","bold":true}},'
                    f'{{"translate":"{p.t("sk.lcget", " 카드!", " card!")}","fallback":" 카드!","color":"white"}}]')
    draw += ["scoreboard players set @s t.lct 0", "playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 1 1.2"]
    F("skill/s123/draw", "\n".join(draw))
    # the shuffle marker: shows the cards running past while the owner shuffles
    show = ["scoreboard players operation #lci t.tmp = #tick t.sys", "scoreboard players set #k t.tmp 18",
            "scoreboard players operation #lci t.tmp %= #k t.tmp", "scoreboard players set #k t.tmp 3",
            "scoreboard players operation #lci t.tmp /= #k t.tmp"]
    for i, (cid, ko, col, item, w) in enumerate(CARDS):
        show.append(f'execute if score #lci t.tmp matches {i} run title @a[tag=t.shooter] actionbar [{{"translate":"{p.t("sk.lcsh", "🃏 셔플 중 · 우클릭으로 뽑기  ", "🃏 Shuffling · right-click to draw  ")}","fallback":"🃏 셔플 중 · 우클릭으로 뽑기  ","color":"gray"}},{{"text":"■■","color":"{col}","bold":true}}]')
    F("skill/s123/ent", "\n".join([
        "scoreboard players operation #own t.tmp = @s t.own",
        "function tinp:skill/own",
        "execute unless entity @a[tag=t.shooter,scores={t.lcs=1}] run return run function tinp:skill/s123/end"] + show +
        ["execute if score #t5 t.sys matches 0 as @a[tag=t.shooter] at @s run playsound minecraft:ui.button.click player @s ~ ~ ~ 0.3 1.8",
         "function tinp:skill/unown"]))
    F("skill/s123/end", "function tinp:skill/unown\nkill @s")
    th = [f'execute if score @s t.lcc matches {cid} anchored eyes positioned ^ ^ ^0.9 run summon minecraft:item_display ~ ~ ~ {{Tags:["t.ske","t.s123p","t.snew"],teleport_duration:1,item:{{id:"minecraft:{item}",count:1}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.45f,0.45f,0.45f]}}}}'
          for cid, ko, col, item, w in CARDS]
    F("skill/s123/throw", "\n".join(th + [
        "scoreboard players operation @e[tag=t.snew] t.lcc = @s t.lcc",
        "execute anchored eyes positioned ^ ^ ^0.9 as @e[tag=t.snew] run tp @s ~ ~ ~ ~ ~",
        "function tinp:skill/claim {life:30}",
        "scoreboard players operation @s t.lct = #tick t.sys",
        "scoreboard players add @s t.lct 30",
        "playsound minecraft:entity.snowball.throw player @a ~ ~ ~ 1 1.6"]))
    step = ("execute if score #lhit t.tmp matches 0 at @s unless block ^ ^ ^0.45 #tinp:ray_pass run scoreboard players set #lhit t.tmp 2\n"
            "execute if score #lhit t.tmp matches 0 at @s run tp @s ^ ^ ^0.45\n"
            "execute if score #lhit t.tmp matches 0 at @s positioned ~ ~-1 ~ as @e[tag=t.en,distance=..1.3,sort=nearest,limit=1] at @s run function tinp:skill/s123/hit\n")
    F("skill/s123/fly", "\n".join([
        "execute if score @s t.life matches ..0 run return run kill @s",
        "scoreboard players operation #own t.tmp = @s t.own",
        "function tinp:skill/own",
        "scoreboard players operation #lc t.tmp = @s t.lcc",
        "scoreboard players set #lhit t.tmp 0"]) + "\n" + step * 4 + "\n".join([
        "execute at @s run particle minecraft:end_rod ~ ~ ~ 0 0 0 0 1 normal @a",
        "function tinp:skill/unown",
        "execute if score #lhit t.tmp matches 1.. run kill @s"]))
    F("skill/s123/hit", """
scoreboard players set #lhit t.tmp 1
scoreboard players set #d t.tmp 60
execute if score #lc t.tmp matches 1 run scoreboard players set #d t.tmp 69
function tinp:dmg/apply
execute if score #lc t.tmp matches 2 if entity @s[type=minecraft:player] run scoreboard players set @s t.stun 30
execute if score #lc t.tmp matches 2 unless entity @s[type=minecraft:player] run effect give @s minecraft:slowness 2 9 true
execute if score #lc t.tmp matches 3 run effect give @s minecraft:glowing 6 0 true
execute if score #lc t.tmp matches 4 run effect give @s minecraft:poison 4 1 true
execute if score #lc t.tmp matches 6 run effect give @s minecraft:blindness 3 0 true
execute if score #lc t.tmp matches 6 run effect give @s minecraft:darkness 3 0 true
particle minecraft:crit ~ ~1.2 ~ 0.3 0.4 0.3 0.2 12 normal @a
playsound minecraft:entity.player.attack.crit player @a ~ ~ ~ 1 1.5
""")

    # ------------------------------------------------------------ 124 point drop
    # marker t.s124 follows the phases in t.pdp: 0 rising (2 s) · 1 hovering, hold right-click to aim (15 s at most)
    # · 2 falling to the mark. Target marker t.s124t. Fall damage off (tinp:pdrop) until landing.
    F("skill/s124/use", f"""
execute if score @s t.pdo matches 1 run return run scoreboard players set #skok t.tmp 0
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s124","t.snew"]}}
function tinp:skill/claim {{life:500}}
scoreboard players set @s t.pdo 1
effect give @s minecraft:levitation 2 30 true
effect give @s minecraft:resistance 4 2 true
attribute @s minecraft:fall_damage_multiplier modifier remove tinp:pdrop
attribute @s minecraft:fall_damage_multiplier modifier add tinp:pdrop -1 add_multiplied_total
playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1.5 0.6
{msg("sk.m124", "지점 강하 · 높이 떠오른 뒤 우클릭을 꾹 눌러 내릴 곳을 고르세요", "Point drop · once up high, hold right-click to pick where to land", "aqua")}
""")
    F("skill/s124/ent", """
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute unless entity @a[tag=t.shooter,gamemode=!spectator] run return run function tinp:skill/s124/stop
execute if score @s t.life matches ..0 run return run function tinp:skill/s124/stop
execute if score @s t.pdp matches 0 if score @s t.life matches ..460 run function tinp:skill/s124/hover
execute if score @s t.pdp matches 1 run function tinp:skill/s124/aim
execute if score @s t.pdp matches 2 run function tinp:skill/s124/fall
function tinp:skill/unown
""")
    F("skill/s124/hover", """
scoreboard players set @s t.pdp 1
scoreboard players set @s t.pda 0
scoreboard players set @s t.life 300
effect clear @a[tag=t.shooter] minecraft:levitation
execute at @a[tag=t.shooter] run tp @s ~ ~ ~
summon minecraft:marker ~ ~ ~ {Tags:["t.ske","t.s124t","t.snew"]}
scoreboard players operation @e[tag=t.snew] t.own = @s t.own
scoreboard players set @e[tag=t.snew] t.life 400
tag @e[tag=t.snew] remove t.snew
""")
    # hovering: the owner stays put; holding right-click (t.hold) moves the mark to the look point; letting go drops
    F("skill/s124/aim", f"""
execute at @s run tp @a[tag=t.shooter] ~ ~ ~
execute as @a[tag=t.shooter] at @s if score @s t.hold matches 1.. run function tinp:skill/s124/mark
execute if score @s t.pda matches 1 as @a[tag=t.shooter] unless score @s t.hold matches 1.. run return run function tinp:skill/s124/go
execute if score @s t.life matches ..1 run return run function tinp:skill/s124/go_any
execute as @a[tag=t.shooter] run {msg("sk.m124b", "우클릭을 꾹 눌러 내릴 곳을 고르고 떼면 낙하", "Hold right-click to aim, release to drop", "aqua")}
""")
    F("skill/s124/mark", """
function tinp:skill/ray {n:240}
execute as @e[type=minecraft:marker,tag=t.s124t] if score @s t.own = #own t.tmp at @e[type=minecraft:marker,tag=t.rayp,limit=1] run tp @s ~ ~ ~
kill @e[type=minecraft:marker,tag=t.rayp]
execute as @e[type=minecraft:marker,tag=t.s124] if score @s t.own = #own t.tmp run scoreboard players set @s t.pda 1
execute as @e[type=minecraft:marker,tag=t.s124t] if score @s t.own = #own t.tmp at @s run particle minecraft:end_rod ~ ~0.5 ~ 0.3 6 0.3 0 30 force @s
execute as @e[type=minecraft:marker,tag=t.s124t] if score @s t.own = #own t.tmp at @s run particle minecraft:flame ~ ~0.2 ~ 1.5 0 1.5 0 20 force @s
""")
    # release: teleport above the mark (same height) and fall
    F("skill/s124/go", f"""
execute as @e[type=minecraft:marker,tag=t.s124t] if score @s t.own = #own t.tmp run function tinp:skill/s124/go_xz
execute as @e[type=minecraft:marker,tag=t.s124] if score @s t.own = #own t.tmp run function tinp:skill/s124/to_fall
playsound minecraft:entity.phantom.swoop player @a ~ ~ ~ 1.5 0.8
{msg("sk.m124c", "낙하!", "Dropping!", "red")}
""")
    F("skill/s124/to_fall", "scoreboard players set @s t.pdp 2\nscoreboard players set @s t.life 300")
    F("skill/s124/go_any", """
execute as @a[tag=t.shooter] run function tinp:skill/s124/go
""")
    F("skill/s124/go_xz", """
execute store result storage tinp:tmp pdx.x double 1 run data get entity @s Pos[0] 1
execute store result storage tinp:tmp pdx.z double 1 run data get entity @s Pos[2] 1
execute as @a[tag=t.shooter] store result storage tinp:tmp pdx.y double 1 run data get entity @s Pos[1] 1
execute as @a[tag=t.shooter] run function tinp:skill/s124/tpxz with storage tinp:tmp pdx
""")
    F("skill/s124/tpxz", "$tp @s $(x) $(y) $(z)")
    # falling: on the ground -> shock wave, fall damage back
    F("skill/s124/fall", """
execute as @a[tag=t.shooter] at @s if block ~ ~-0.3 ~ #tinp:hollow run return 0
execute as @a[tag=t.shooter] at @s run function tinp:skill/s124/land
function tinp:skill/s124/stop
""")
    F("skill/s124/land", """
execute as @e[tag=t.en,distance=..4] at @s run function tinp:skill/s124/hit
particle minecraft:explosion ~ ~0.5 ~ 1.5 0.2 1.5 0 6 force @a
particle minecraft:cloud ~ ~0.3 ~ 2 0.1 2 0.05 30 force @a
playsound minecraft:item.mace.smash_ground_heavy player @a ~ ~ ~ 1.5 0.8
""")
    F("skill/s124/hit", "scoreboard players set #d t.tmp 80\nfunction tinp:dmg/apply")
    F("skill/s124/stop", """
execute as @a[tag=t.shooter] run attribute @s minecraft:fall_damage_multiplier modifier remove tinp:pdrop
execute as @a[tag=t.shooter] run effect clear @s minecraft:levitation
scoreboard players set @a[tag=t.shooter] t.pdo 0
execute as @e[type=minecraft:marker,tag=t.s124t] if score @s t.own = #own t.tmp run kill @s
function tinp:skill/unown
kill @s
""")

    # ------------------------------------------------------------ 125 sky bolt (1 s, then a strike)
    # 2026-12-18 (user approved C5): was one delayed bolt where you look (like 52) -> three bolts in a row ahead
    F("skill/s125/use", f"""
execute rotated ~ 0 positioned ^ ^1 ^6 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s125","t.snew"]}}
execute as @e[type=minecraft:marker,tag=t.snew] at @s run function tinp:skill/drop
function tinp:skill/claim {{life:10}}
execute rotated ~ 0 positioned ^ ^1 ^11 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s125","t.snew"]}}
execute as @e[type=minecraft:marker,tag=t.snew] at @s run function tinp:skill/drop
function tinp:skill/claim {{life:20}}
execute rotated ~ 0 positioned ^ ^1 ^16 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s125","t.snew"]}}
execute as @e[type=minecraft:marker,tag=t.snew] at @s run function tinp:skill/drop
function tinp:skill/claim {{life:30}}
playsound minecraft:item.trident.thunder player @a ~ ~ ~ 0.8 1.6
{msg("sk.m125", "낙뢰", "Sky bolt", "yellow")}
""")
    F("skill/s125/ent", """
particle minecraft:electric_spark ~ ~0.3 ~ 1.5 0.1 1.5 0.05 8 force @a
execute if score @s t.life matches 1.. run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute as @e[tag=t.en,distance=..2.5] at @s run function tinp:skill/s125/hit
function tinp:skill/unown
particle minecraft:electric_spark ~ ~6 ~ 0.2 6 0.2 0.1 120 force @a
playsound minecraft:entity.lightning_bolt.thunder player @a ~ ~ ~ 2 1.2
kill @s
""")
    F("skill/s125/hit", "scoreboard players set #d t.tmp 90\nfunction tinp:dmg/apply")

    # ------------------------------------------------------------ 126 buzzsaw (follows the owner)
    F("skill/s126/use", f"""
summon minecraft:item_display ~ ~1 ~ {{Tags:["t.ske","t.s126","t.snew"],teleport_duration:1,item:{{id:"minecraft:stonecutter",count:1}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.15f,0.6f]}}}}
function tinp:skill/claim {{life:100}}
playsound minecraft:block.grindstone.use player @a ~ ~ ~ 1.5 1.4
{msg("sk.m126", "회전 톱날 5초", "Buzzsaw 5 s", "gold")}
""")
    F("skill/s126/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute unless entity @a[tag=t.shooter] run return run function tinp:skill/s123/end
execute at @a[tag=t.shooter,limit=1] run tp @s ~ ~1 ~ ~15 0
execute at @s run particle minecraft:sweep_attack ^ ^ ^2.2 0 0 0 0 1 normal @a
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players set #k t.tmp 10
scoreboard players operation #tt t.tmp %= #k t.tmp
execute if score #tt t.tmp matches 0 at @s positioned ~ ~-1 ~ as @e[tag=t.en,distance=..2.8] at @s run function tinp:skill/s126/hit
execute if score #tt t.tmp matches 0 at @s run playsound minecraft:block.grindstone.use player @a ~ ~ ~ 0.6 1.8
function tinp:skill/unown
""")
    F("skill/s126/hit", "scoreboard players set #d t.tmp 30\nfunction tinp:dmg/apply")

    # ------------------------------------------------------------ 127 gravity collapse
    F("skill/s127/use", f"""
function tinp:skill/at_look {{tag:"t.s127",life:60}}
playsound minecraft:block.portal.trigger player @a ~ ~ ~ 0.8 1.8
{msg("sk.m127", "중력 붕괴 3초", "Gravity collapse 3 s", "dark_purple")}
""")
    F("skill/s127/ent", """
execute if score @s t.life matches ..0 run return run kill @s
particle minecraft:reverse_portal ~ ~1 ~ 2 1 2 0.2 30 force @a
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute as @e[tag=t.en,distance=1.5..7] at @s facing entity @e[type=minecraft:marker,tag=t.s127,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.3 if block ~ ~0.2 ~ #tinp:ray_pass if block ~ ~1.2 ~ #tinp:ray_pass run tp @s ~ ~ ~
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players set #k t.tmp 20
scoreboard players operation #tt t.tmp %= #k t.tmp
execute if score #tt t.tmp matches 0 as @e[tag=t.en,distance=..7] at @s run function tinp:skill/s127/hit
function tinp:skill/unown
""")
    F("skill/s127/hit", "scoreboard players set #d t.tmp 20\nfunction tinp:dmg/apply")

    # ------------------------------------------------------------ 128 healing totem
    F("skill/s128/use", f"""
summon minecraft:item_display ~ ~0.8 ~ {{Tags:["t.ske","t.s128","t.snew"],billboard:"vertical",item:{{id:"minecraft:totem_of_undying",count:1}}}}
function tinp:skill/claim {{life:160}}
playsound minecraft:item.totem.use player @a ~ ~ ~ 0.6 1.4
{msg("sk.m128", "치유 토템 8초", "Healing totem 8 s", "green")}
""")
    F("skill/s128/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players set #k t.tmp 20
scoreboard players operation #tt t.tmp %= #k t.tmp
execute unless score #tt t.tmp matches 0 run return 0
particle minecraft:happy_villager ~ ~ ~ 2.5 0.5 2.5 0 25 force @a
scoreboard players operation #own t.tmp = @s t.own
execute as @a[distance=..5,gamemode=!spectator] if score @s t.pid = #own t.tmp run effect give @s minecraft:regeneration 2 1 true
""")

    # ------------------------------------------------------------ 129 .. 130 self effects
    F("skill/s129/use", f"""
effect give @s minecraft:resistance 5 2 true
particle minecraft:wax_on ~ ~1 ~ 0.4 0.6 0.4 0 20 normal @a
playsound minecraft:item.armor.equip_netherite player @a ~ ~ ~ 1.5 0.8
{msg("sk.m129", "강철 피부 5초", "Steel skin 5 s", "gray")}
""")
    F("skill/s130/use", f"""
effect give @s minecraft:speed 4 2 true
effect give @s minecraft:jump_boost 4 1 true
particle minecraft:cloud ~ ~0.2 ~ 0.3 0.1 0.3 0.05 15 normal @a
playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 1 1.6
{msg("sk.m130", "순간 질주 4초", "Sprint burst 4 s", "yellow")}
""")

    # ------------------------------------------------------------ 131 hookshot (pull to the look point)
    F("skill/s131/use", f"""
function tinp:skill/ray {{n:60}}
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s131","t.snew"]}}
kill @e[type=minecraft:marker,tag=t.rayp]
function tinp:skill/claim {{life:40}}
playsound minecraft:item.crossbow.shoot player @a ~ ~ ~ 1.5 1.2
{msg("sk.m131", "갈고리 사슬", "Hookshot", "white")}
""")
    F("skill/s131/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute if entity @a[tag=t.shooter,distance=..2] run return run function tinp:skill/s131/end
execute as @a[tag=t.shooter] at @s facing entity @e[type=minecraft:marker,tag=t.s131,sort=nearest,limit=1] feet positioned ^ ^ ^1.3 if block ~ ~0.1 ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass run tp @s ~ ~ ~
execute as @a[tag=t.shooter] at @s run particle minecraft:crit ~ ~1 ~ 0.1 0.1 0.1 0 2 normal @a
function tinp:skill/unown
""")
    F("skill/s131/end", """
effect give @a[tag=t.shooter] minecraft:slow_falling 1 0 true
function tinp:skill/unown
kill @s
""")

    # ------------------------------------------------------------ 132 poison dart (a beam, first enemy)
    F("skill/s132/use", f"""
function tinp:skill/me
scoreboard players set #bs t.tmp 80
scoreboard players set #bh t.tmp 0
playsound minecraft:entity.arrow.shoot player @a ~ ~ ~ 1 1.8
execute anchored eyes positioned ^ ^ ^0.6 run function tinp:skill/s132/step
function tinp:skill/unown
{msg("sk.m132", "독침", "Poison dart", "dark_green")}
""")
    F("skill/s132/step", """
scoreboard players remove #bs t.tmp 1
particle minecraft:item_slime ~ ~ ~ 0.02 0.02 0.02 0 1 force @a
execute as @e[tag=t.en,distance=..1.3,limit=1,sort=nearest] at @s run function tinp:skill/s132/hit
execute if score #bh t.tmp matches 1 run return 0
execute unless block ~ ~ ~ #tinp:ray_pass run return 0
execute if score #bs t.tmp matches 1.. positioned ^ ^ ^0.5 run function tinp:skill/s132/step
""")
    F("skill/s132/hit", """
scoreboard players set #bh t.tmp 1
scoreboard players set #d t.tmp 40
function tinp:dmg/apply
effect give @s minecraft:poison 5 1 true
""")

    # ------------------------------------------------------------ 133 shock leap (lands -> shock wave)
    F("skill/s133/use", f"""
effect give @s minecraft:levitation 1 6 true
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s133","t.snew"]}}
function tinp:skill/claim {{life:80}}
attribute @s minecraft:fall_damage_multiplier modifier remove tinp:pdrop
attribute @s minecraft:fall_damage_multiplier modifier add tinp:pdrop -1 add_multiplied_total
playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1.5 1
{msg("sk.m133", "충격 도약", "Shock leap", "gold")}
""")
    F("skill/s133/ent", """
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute if score @s t.life matches ..0 run return run function tinp:skill/s133/end
execute if score @s t.life matches 62.. run return run function tinp:skill/unown
execute as @a[tag=t.shooter] at @s if block ~ ~-0.3 ~ #tinp:hollow run return run function tinp:skill/unown
execute as @a[tag=t.shooter] at @s run function tinp:skill/s133/land
function tinp:skill/s133/end
""")
    F("skill/s133/land", """
execute as @e[tag=t.en,distance=..3.5] at @s run function tinp:skill/s133/hit
particle minecraft:explosion ~ ~0.5 ~ 1 0.2 1 0 4 force @a
playsound minecraft:item.mace.smash_ground player @a ~ ~ ~ 1.5 0.9
""")
    F("skill/s133/hit", "scoreboard players set #d t.tmp 80\nfunction tinp:dmg/apply\neffect give @s minecraft:levitation 1 4 true")
    F("skill/s133/end", """
execute as @a[tag=t.shooter] run attribute @s minecraft:fall_damage_multiplier modifier remove tinp:pdrop
function tinp:skill/unown
kill @s
""")

    # ------------------------------------------------------------ 134 .. 136
    F("skill/s134/use", f"""
function tinp:skill/me
effect give @e[tag=t.en,distance=..40] minecraft:glowing 6 0 true
execute store result score #c t.tmp if entity @e[tag=t.en,distance=..40]
function tinp:skill/unown
playsound minecraft:block.beacon.activate player @a ~ ~ ~ 1 1.6
title @s actionbar [{{"translate":"{p.t("sk.m134", "정찰 신호 · 드러난 적: %s", "Recon ping · enemies revealed: %s")}","fallback":"정찰 신호 · 드러난 적: %s","with":[{{"score":{{"name":"#c","objective":"t.tmp"}}}}],"color":"aqua","bold":true}}]
""")
    F("skill/s135/use", f"""
effect give @s minecraft:absorption 8 2 true
particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.2 20 normal @a
playsound minecraft:item.armor.equip_gold player @a ~ ~ ~ 1.5 1
{msg("sk.m135", "흡수 보호막 8초", "Absorb barrier 8 s", "gold")}
""")
    # ------------------------------------------------------------ 137 betray (enemy placed skills -> mine)
    # #bp = my t.pid, #bt = my team (0 = none). Teammates' things (same t.team >= 1) and map barrels stay.
    F("skill/s137/use", "\n".join([
        "scoreboard players operation #bp t.tmp = @s t.pid",
        "scoreboard players set #bt t.tmp 0",
        "execute if score @s t.team matches 1.. run scoreboard players operation #bt t.tmp = @s t.team",
        "scoreboard players set #bc t.tmp 0"] +
        [f"execute as @e[tag=t.ske,tag={t},tag=!t.mbrl,distance=..20] unless score @s t.own = #bp t.tmp at @s run function tinp:skill/s137/take"
         for t, ko in STEAL] + [
        "execute if score #bc t.tmp matches 0 run scoreboard players set #skok t.tmp 0",
        f'execute if score #bc t.tmp matches 0 run return run {msg("sk.m137n", "20칸 안에 빼앗을 적 설치물이 없어요", "No enemy placed skill within 20 blocks", "gray")}',
        "particle minecraft:enchant ~ ~1.2 ~ 0.6 0.8 0.6 1 60 normal @a",
        "playsound minecraft:block.enchantment_table.use player @a ~ ~ ~ 1.5 0.8",
        f'title @s actionbar [{{"translate":"{p.t("sk.m137", "배신! 적 설치물 %s개를 빼앗았어요", "Betrayal! You took %s enemy placed skills")}","fallback":"배신! 적 설치물 %s개를 빼앗았어요","with":[{{"score":{{"name":"#bc","objective":"t.tmp"}}}}],"color":"light_purple","bold":true}}]']))
    F("skill/s137/take", f"""
execute unless score @s t.own matches -2147483647.. run return 0
scoreboard players operation #o t.tmp = @s t.own
scoreboard players set #ot2 t.tmp 0
execute as @a if score @s t.pid = #o t.tmp if score @s t.team matches 1.. run scoreboard players operation #ot2 t.tmp = @s t.team
execute if score #bt t.tmp matches 1.. if score #ot2 t.tmp = #bt t.tmp run return 0
execute as @e[type=!minecraft:player,tag=!t.ske,distance=..2.5] if score @s t.own = #o t.tmp run scoreboard players operation @s t.own = #bp t.tmp
scoreboard players operation @s t.own = #bp t.tmp
execute if score @s t.team matches -2147483647.. run scoreboard players operation @s t.team = #bt t.tmp
scoreboard players add #bc t.tmp 1
particle minecraft:enchant ~ ~1 ~ 0.4 0.6 0.4 1 40 force @a
particle minecraft:witch ~ ~0.8 ~ 0.3 0.4 0.3 0 12 force @a
playsound minecraft:block.enchantment_table.use player @a ~ ~ ~ 1 1.6
execute as @a if score @s t.pid = #o t.tmp run {msg("sk.m137v", "설치물을 빼앗겼어요!", "Your placed skill was taken!", "red")}
""")
    # 2026-12-18 (user approved C6): was an enemy slow like 64 / 119 -> a self buff (t.rapid while the marker lives;
    # 37 탄환 폭풍's own timer t.srap keeps the tag if it is still running)
    F("skill/s136/use", f"""
effect give @s minecraft:speed 4 1 true
tag @s add t.rapid
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s136","t.snew"]}}
function tinp:skill/claim {{life:80}}
particle minecraft:portal ~ ~1 ~ 0.6 1 0.6 0.5 60 normal @a
playsound minecraft:block.bell.resonate player @a ~ ~ ~ 1.5 1.5
{msg("sk.m136", "시간 가속 4초", "Time rush 4 s", "light_purple")}
""")
    F("skill/s136/ent", """
execute if score @s t.life matches 1.. run return 0
scoreboard players operation #own t.tmp = @s t.own
execute as @a if score @s t.pid = #own t.tmp unless score @s t.srap matches 1.. run tag @s remove t.rapid
kill @s
""")

    # ------------------------------------------------------------ 139 checkmate
    F("skill/s139/tick", """
execute if entity @s[tag=t.sw2] run return 0
scoreboard players set #ch t.tmp 0
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{chs:1b}] run scoreboard players set #ch t.tmp 1
execute if score #ch t.tmp matches 0 run return run tag @s remove t.chh
execute if entity @s[tag=t.chh] run return 0
tag @s add t.chh
execute store result score @s t.chp run random value 0..5
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sq2:1b}] run function tinp:skill/s139/re2
execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{sq2:1b}] run function tinp:skill/item
function tinp:skill/s139/say
""")
    F("skill/s139/re2", "function tinp:skill/swap\nfunction tinp:skill/item\nfunction tinp:skill/swap")
    F("skill/s139/say", "\n".join(
        f'execute if score @s t.chp matches {i} run title @s actionbar {{"translate":"{p.t(f"sk.chess_{c[0]}", c[3] + " " + c[1], c[3] + " " + c[2])}","fallback":"{c[3]} {c[1]}","color":"gold","bold":true}}'
        for i, c in enumerate(CHESS)))
    F("skill/s139/use", "\n".join(
        [f"execute if score @s t.chp matches {i} run function tinp:skill/s139/p{i}" for i in range(len(CHESS))] +
        ["execute as @e[type=minecraft:marker,tag=t.snew] at @s run function tinp:skill/drop",
         "function tinp:skill/claim {life:22}",
         "playsound minecraft:entity.evoker.prepare_attack player @a ~ ~ ~ 1 1.4",
         "function tinp:skill/s139/say"]))
    for i, c in enumerate(CHESS):
        F(f"skill/s139/p{i}", "\n".join(
            f'execute rotated ~ 0 positioned ^{a} ^ ^{b} run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s139","t.snew"]}}'
            for a, b in c[4]))
    F("skill/s139/ent", """
execute if score @s t.life matches 9.. run particle minecraft:dust{color:[0.9,0.1,0.1],scale:1.4} ~ ~0.15 ~ 0.3 0 0.3 0 2 force @a
execute if score @s t.life matches 8 run function tinp:skill/s139/fang
execute if score @s t.life matches 5.. run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute as @e[tag=t.en,tag=!t.chx,distance=..1] run function tinp:skill/s139/hit
function tinp:skill/unown
kill @s
""")
    # vanilla fangs bite 8 ticks after they appear: they are removed after 5 (t.life), the damage is ours
    F("skill/s139/fang", """
tag @e[tag=t.chx] remove t.chx
summon minecraft:evoker_fangs ~ ~ ~ {Warmup:0,Silent:1b,Tags:["t.ske","t.s139f","t.snew"]}
scoreboard players set @e[tag=t.snew] t.life 5
scoreboard players operation @e[tag=t.snew] t.own = @s t.own
tag @e[tag=t.snew] remove t.snew
playsound minecraft:entity.evoker_fangs.attack player @a ~ ~ ~ 0.6 1
""")
    F("skill/s139/fent", "execute if score @s t.life matches ..0 run kill @s")
    F("skill/s139/hit", """
tag @s add t.chx
scoreboard players set #d t.tmp 80
function tinp:dmg/apply
""")

    # ------------------------------------------------------------ 140 hypnosis
    F("skill/s140/use", f"""
tag @s add t.hyc
execute as @a[tag=!t.hyc,gamemode=!spectator,tag=!md.lobby] at @s run function tinp:skill/s140/hit
tag @s remove t.hyc
playsound minecraft:block.beacon.deactivate player @a ~ ~ ~ 2 0.6
tellraw @a [{{"text":"😵 ","color":"dark_purple"}},{{"selector":"@s","color":"gold"}},{{"translate":"{p.t("sk.m140a", " 님이 최면을 걸었어요 · 모든 스킬이 비었어요", " cast Hypnosis · every skill is empty")}","fallback":" 님이 최면을 걸었어요 · 모든 스킬이 비었어요","color":"light_purple"}}]
""")
    F("skill/s140/hit", f"""
scoreboard players set @s t.skc 0
scoreboard players set @s t.skr 0
scoreboard players set @s t.skk 0
scoreboard players set @s t.swa 0
scoreboard players set @s t.swt 0
scoreboard players set @s t.s2c 0
scoreboard players set @s t.s2r 0
scoreboard players set @s t.s2k 0
scoreboard players set @s t.w2a 0
scoreboard players set @s t.w2t 0
scoreboard players set @s t.jam 300
function tinp:skill/item
execute if score @s t.sk2 matches 1.. run function tinp:skill/s139/re2
effect give @s minecraft:nausea 4 0 true
particle minecraft:witch ~ ~1.8 ~ 0.3 0.3 0.3 0.1 20 normal @a
title @s actionbar {{"translate":"{p.t("sk.m140b", "😵 최면: 스킬 횟수 0 · 15초 동안 총을 쓸 수 없어요", "😵 Hypnosis: 0 skill charges · no guns for 15 s")}","fallback":"😵 최면: 스킬 횟수 0 · 15초 동안 총을 쓸 수 없어요","color":"light_purple","bold":true}}
""")

    # ------------------------------------------------------------ 142 tactical nuke (one at a time)
    F("skill/s142/use", f"""
execute if entity @e[type=minecraft:marker,tag=t.s142] run return run function tinp:skill/s142/busy
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s142","t.snew"]}}
function tinp:skill/claim {{life:200}}
scoreboard players set #nk t.sys 1
execute as @e[type=minecraft:marker,tag=t.s142] run function tinp:skill/s142/sec
tellraw @a [{{"text":"☢ ","color":"red","bold":true}},{{"selector":"@s","color":"gold"}},{{"translate":"{p.t("sk.m142a", " 님이 전술 핵을 사용했어요! 10초 뒤 모두 쓰러집니다", " used a Tactical Nuke! Everyone falls in 10 s")}","fallback":" 님이 전술 핵을 사용했어요! 10초 뒤 모두 쓰러집니다","color":"red","bold":true}}]
execute as @a at @s run playsound minecraft:block.beacon.activate master @s ~ ~ ~ 1 0.5
""")
    F("skill/s142/busy", f"""
scoreboard players set #skok t.tmp 0
{msg("sk.m142b", "이미 전술 핵이 카운트다운 중이에요", "A Tactical Nuke is already counting down", "red")}
""")
    F("skill/s142/ent", """
scoreboard players operation #m t.tmp = @s t.life
scoreboard players operation #m t.tmp %= #20 t.c
execute if score @s t.life matches 1.. unless score #m t.tmp matches 0 run return 0
execute if score @s t.life matches 1.. run return run function tinp:skill/s142/sec
function tinp:skill/s142/boom
""")
    F("skill/s142/sec", f"""
scoreboard players operation #s t.tmp = @s t.life
scoreboard players operation #s t.tmp /= #20 t.c
scoreboard players set #el t.tmp 10
scoreboard players operation #el t.tmp -= #s t.tmp
execute store result storage tinp:tmp nk.v double -0.1 run scoreboard players get #el t.tmp
function tinp:skill/s142/slow with storage tinp:tmp nk
title @a title [{{"text":"☢ ","color":"red"}},{{"score":{{"name":"#s","objective":"t.tmp"}},"color":"red","bold":true}}]
title @a subtitle {{"translate":"{p.t("sk.m142c", "전술 핵", "Tactical Nuke")}","fallback":"전술 핵","color":"gold"}}
execute as @a at @s run playsound minecraft:block.note_block.bell master @s ~ ~ ~ 1 0.6
""")
    F("skill/s142/slow", f"""
execute as {NUKE_V} run attribute @s minecraft:movement_speed modifier remove tinp:nuke
execute as {NUKE_V} run attribute @s minecraft:jump_strength modifier remove tinp:nuke
$execute as {NUKE_V} run attribute @s minecraft:movement_speed modifier add tinp:nuke $(v) add_multiplied_total
$execute as {NUKE_V} run attribute @s minecraft:jump_strength modifier add tinp:nuke $(v) add_multiplied_total
""")
    F("skill/s142/boom", f"""
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
title @a title {{"text":"☢","color":"red","bold":true}}
title @a subtitle ""
execute as @a at @s run playsound minecraft:entity.generic.explode master @s ~ ~ ~ 1 0.5
execute as @a at @s run particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 1 normal @s
execute as {NUKE_V} at @s run function tinp:skill/s142/die
execute as @e[type=minecraft:husk,tag=bot.b] run function tinp:skill/s142/die
function tinp:skill/unown
function tinp:skill/s142/clear
kill @s
""")
    # invulnerability does not help: protection, parry and effects go first, and a survivor is killed outright
    F("skill/s142/die", """
scoreboard players set @s t.prot 0
scoreboard players set @s t.pry 0
effect clear @s
damage @s 999 tinp:skill by @e[tag=t.shooter,limit=1]
scoreboard players set #h t.tmp 0
execute if entity @s[type=minecraft:player] store result score #h t.tmp run data get entity @s Health
execute if entity @s[type=minecraft:player] if score #h t.tmp matches 1.. run kill @s
""")
    F("skill/s142/clear", """
scoreboard players set #nk t.sys 0
execute as @a run attribute @s minecraft:movement_speed modifier remove tinp:nuke
execute as @a run attribute @s minecraft:jump_strength modifier remove tinp:nuke
""")
