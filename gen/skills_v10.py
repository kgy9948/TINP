"""More skills (2026-12-15, user request: "스킬을 카테고리화 시키고, 더 많이 (원거리 / 근거리 / 혼합 / 무기 / 지원 /
특수능력 등) 늘리고"). Skills 99..122 and the category of every skill (CATS, used by the skill menu).

Skill numbers above 98 do not fit the old t.buy codes (300+n / 500+n), so the menu uses 1000+n / 2000+n for them
(dp_skills._menu, dp_modes buy/act). Skill cards keep the number in 7 bits (up to 127).
"""

# n, key, ko, en, item model, charges, recharge s, kills, description ko, en
ROWS = [
    # ranged
    (99, "arrowrain", "화살비", "Arrow Rain", "arrow", 2, 45, 6,
     "바라보는 곳에 2초 동안 화살비 · 반경 4칸 안의 적에게 0.2초마다 피해 2",
     "Arrows rain where you look for 2 s · 2 damage every 0.2 s within 4 blocks"),
    (100, "spear", "관통 창", "Piercing Spear", "trident", 3, 30, 5,
     "바라보는 쪽으로 창을 던짐 · 30칸 · 선 위의 모든 적에게 피해 15 · 벽에서 멈춤",
     "Throw a spear where you look · 30 blocks · 15 damage to every enemy on the line · stops at walls"),
    (101, "icelance", "얼음 창", "Ice Lance", "ice", 3, 25, 4,
     "40칸 얼음 창 · 처음 맞은 적에게 피해 8 + 3초 크게 느려짐",
     "A 40-block ice lance · first enemy hit takes 8 and is heavily slowed for 3 s"),
    (102, "scatter", "산탄 폭발", "Scatter Blast", "fire_charge", 2, 35, 5,
     "앞쪽 부채꼴(8칸)의 적에게 피해 9 · 밀쳐 냄",
     "9 damage to enemies in a cone 8 blocks ahead · pushes them back"),
    # close
    (103, "smash", "강타", "Smash", "mace", 3, 25, 4,
     "앞 3칸 안의 적에게 피해 12 · 공중으로 띄움",
     "12 damage to enemies within 3 blocks ahead · knocks them up"),
    (104, "flurry", "연속 찌르기", "Flurry", "iron_sword", 3, 20, 4,
     "3.5칸 안의 가장 가까운 적을 3번 찌름 · 한 번에 피해 5",
     "Stab the nearest enemy within 3.5 blocks 3 times · 5 damage each"),
    (105, "vampstrike", "흡혈 일격", "Vampiric Strike", "redstone", 2, 30, 5,
     "3.5칸 안의 가장 가까운 적에게 피해 10 · 내 체력 4 회복",
     "10 damage to the nearest enemy within 3.5 blocks · heal 4"),
    (106, "bash", "방패 밀치기", "Shield Bash", "shield", 3, 25, 4,
     "앞 3칸 안의 적에게 피해 6 · 3칸 밀쳐 냄 · 2초 느려짐",
     "6 damage to enemies within 3 blocks ahead · pushed 3 blocks · slowed 2 s"),
    # mixed (zones, summons)
    (107, "firering", "화염 고리", "Ring of Fire", "blaze_powder", 2, 45, 6,
     "발밑에 6초 화염 고리 · 반경 5칸 안의 적에게 1초마다 피해 2 + 불",
     "A ring of fire at your feet for 6 s · enemies within 5 blocks take 2 every second and burn"),
    (108, "frostfield", "얼음 지대", "Frost Field", "packed_ice", 2, 45, 6,
     "바라보는 곳에 5초 얼음 지대 · 반경 4칸 안의 적은 크게 느려지고 1초마다 피해 1",
     "A frost field where you look for 5 s · enemies within 4 blocks are slowed a lot and take 1 every second"),
    (109, "kamikaze", "자폭 드론", "Kamikaze Drone", "tnt_minecart", 2, 50, 7,
     "가장 가까운 적(25칸)을 쫓아가 터지는 드론 · 폭발 피해 8 · 6초 뒤 그 자리에서 터짐",
     "A drone chases the nearest enemy (25 blocks) and explodes · 8 blast damage · blows up after 6 s anyway"),
    (110, "gravwell", "중력 우물", "Gravity Well", "crying_obsidian", 2, 50, 7,
     "바라보는 곳에 4초 중력 우물 · 반경 6칸 안의 적을 가운데로 끌어당기고 1초마다 피해 1",
     "A gravity well where you look for 4 s · pulls enemies within 6 blocks to the middle, 1 damage every second"),
    # support
    (111, "healpulse", "치유 파동", "Healing Pulse", "glistering_melon_slice", 2, 40, 6,
     "나와 6칸 안의 같은 팀 체력 6 회복 + 5초 재생",
     "Heal you and teammates within 6 blocks by 6 · 5 s regeneration"),
    (112, "guard", "방어 진형", "Guard Formation", "iron_chestplate", 2, 45, 6,
     "나와 6칸 안의 같은 팀이 6초 동안 받는 피해 -40% (저항 II)",
     "You and teammates within 6 blocks take 40% less damage for 6 s (Resistance II)"),
    (113, "ammodrop", "탄약 보급", "Ammo Drop", "chest", 2, 40, 5,
     "나와 6칸 안의 같은 팀의 모든 총 탄창 · 예비탄을 가득 채움",
     "Refill every gun's magazine and reserve for you and teammates within 6 blocks"),
    (114, "bubble", "보호막 생성", "Shield Bubble", "light_blue_stained_glass", 2, 40, 6,
     "10초 동안 흡수 체력 4칸",
     "4 absorption hearts for 10 s"),
    # movement
    (115, "leap", "도약", "Leap", "rabbit_foot", 3, 15, 3,
     "앞으로 낮고 멀리 날아감 (약 12칸) · 벽에 막히면 멈춤 · 낙하 피해 없음",
     "Fly low and far forward (about 12 blocks) · stops at walls · no fall damage"),
    (116, "flashstep", "섬광 이동", "Flash Step", "ender_pearl", 3, 20, 4,
     "바라보는 쪽으로 10칸 순간 이동 (벽에서 멈춤)",
     "Teleport 10 blocks where you look (stops at walls)"),
    (117, "glide", "활공", "Glide", "phantom_membrane", 2, 30, 4,
     "8초 동안 천천히 떨어지고 신속 I",
     "Slow falling and Speed I for 8 s"),
    # special
    (118, "vanish", "사라지기", "Vanish", "glass", 2, 40, 6,
     "6초 동안 투명 · 발광 해제",
     "Invisible for 6 s · removes glowing"),
    (119, "timestop", "시간 정지", "Time Stop", "clock", 1, 60, 8,
     "10칸 안의 적이 2.5초 동안 거의 멈추고 총을 쏘지 못함",
     "Enemies within 10 blocks almost freeze and cannot shoot for 2.5 s"),
    (120, "mirror", "거울 분신", "Mirror Image", "armor_stand", 2, 45, 6,
     "내 앞에 미끼 인형 2개 (적의 총알을 받아 냄)",
     "Two decoys in front of you (they soak up enemy bullets)"),
    (121, "curse", "약화 저주", "Weakening Curse", "fermented_spider_eye", 2, 40, 6,
     "8칸 안의 적에게 6초 동안 나약함 II · 느려짐 · 발광",
     "Enemies within 8 blocks get Weakness II, slowness and glowing for 6 s"),
    (122, "lifelink", "생명 연결", "Life Link", "heart_of_the_sea", 2, 45, 6,
     "8초 동안 재생 II + 흡수 체력 2칸",
     "Regeneration II for 8 s + 2 absorption hearts"),
]
ENT_LINES = ("execute if entity @s[tag=t.s99] run return run function tinp:skill/s99/ent\n"
             "execute if entity @s[tag=t.s115] run return run function tinp:skill/s115/ent\n"
             "execute if entity @s[tag=t.s107] run return run function tinp:skill/s107/ent\n"
             "execute if entity @s[tag=t.s108] run return run function tinp:skill/s108/ent\n"
             "execute if entity @s[tag=t.s109] run return run function tinp:skill/s109/ent\n"
             "execute if entity @s[tag=t.s110] run return run function tinp:skill/s110/ent\n")

# skill menu categories: key, ko, en, color, skill numbers (every skill must be in exactly one)
CATS = [
    ("ranged", "🏹 원거리 공격", "🏹 Ranged attack", "red",
     [3, 9, 26, 27, 28, 39, 52, 53, 63, 67, 69, 71, 75, 76, 96, 34, 99, 100, 101, 102]),
    ("close", "⚔ 근거리 공격", "⚔ Close attack", "gold",
     [18, 24, 31, 32, 33, 35, 58, 61, 70, 93, 103, 104, 105, 106]),
    ("mixed", "🌀 혼합 (설치 · 소환 · 범위)", "🌀 Mixed (placed, summons, areas)", "dark_purple",
     [1, 2, 8, 11, 20, 22, 23, 29, 40, 43, 46, 47, 48, 50, 51, 54, 60, 68, 92, 107, 108, 109, 110]),
    ("weapon", "🔫 스킬 무기", "🔫 Skill weapons", "aqua", list(range(79, 91))),
    ("support", "✚ 지원 (회복 · 방어)", "✚ Support (heal, defend)", "green",
     [4, 5, 7, 10, 12, 14, 21, 25, 38, 41, 45, 55, 62, 66, 73, 74, 77, 91, 94, 97, 111, 112, 113, 114]),
    ("move", "💨 이동", "💨 Movement", "yellow", [13, 15, 16, 36, 56, 57, 65, 115, 116, 117]),
    ("special", "✦ 특수 능력", "✦ Special", "light_purple",
     [6, 17, 19, 30, 37, 42, 44, 49, 59, 64, 72, 78, 95, 98, 118, 119, 120, 121, 122]),
]


def build(p):
    F = p.fn

    def msg(key, ko, en, color):
        return f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'

    def hits(n, d, sel, extra=""):
        """skill n: as the user, hurt the enemies matched by sel (relative to the current position) by d."""
        F(f"skill/s{n}/hit", f"scoreboard players set #d t.tmp {d}\nfunction tinp:dmg/apply\n{extra}")
        return (f"function tinp:skill/me\nexecute as @e[tag=t.en,{sel}] at @s run function tinp:skill/s{n}/hit\n"
                f"function tinp:skill/unown")

    def zone(n, life, tag_look, per, r, d, extra_hit, fx):
        """a marker zone (at the look point or the feet) that hurts enemies within r every per ticks."""
        F(f"skill/s{n}/ent", f"""
execute if score @s t.life matches ..0 run return run kill @s
{fx}
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players set #k t.tmp {per}
scoreboard players operation #tt t.tmp %= #k t.tmp
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute as @e[tag=t.en,distance=..{r}] at @s run function tinp:skill/s{n}/zhit
function tinp:skill/unown
""")
        F(f"skill/s{n}/zhit", f"scoreboard players set #d t.tmp {d}\nfunction tinp:dmg/apply\n{extra_hit}")

    # ---------------------------------------------------------------- ranged
    F("skill/s99/use", f"""
function tinp:skill/at_look {{tag:"t.s99",life:40}}
playsound minecraft:entity.arrow.shoot player @a ~ ~ ~ 1.5 0.6
{msg("sk.m99", "화살비", "Arrow rain", "red")}
""")
    zone(99, 40, True, 4, 4, 20, "", "particle minecraft:crit ~ ~4 ~ 3 0.5 3 0.6 20 force @a\nexecute if score #t5 t.sys matches 0 run playsound minecraft:entity.arrow.hit ambient @a ~ ~ ~ 1 1.2")
    # beams: recursive 0.5 steps, #bs steps, hit enemies within 1.4 once (t.dbh), stop at walls
    for n, steps, d, extra, part in ((100, 60, 150, "", "minecraft:crit"),
                                    (101, 80, 80, "effect give @s minecraft:slowness 3 3 true", "minecraft:snowflake")):
        first = n == 101
        F(f"skill/s{n}/use", f"""
function tinp:skill/me
scoreboard players set #bs t.tmp {steps}
scoreboard players set #bh t.tmp 0
playsound minecraft:item.trident.throw player @a ~ ~ ~ 1.5 {1.4 if first else 0.8}
execute anchored eyes positioned ^ ^ ^0.6 run function tinp:skill/s{n}/step
tag @e[tag=t.dbh] remove t.dbh
function tinp:skill/unown
{msg(f"sk.m{n}", "얼음 창" if first else "관통 창", "Ice lance" if first else "Piercing spear", "aqua" if first else "white")}
""")
        F(f"skill/s{n}/step", f"""
scoreboard players remove #bs t.tmp 1
particle {part} ~ ~ ~ 0.05 0.05 0.05 0 2 force @a
execute as @e[tag=t.en,tag=!t.dbh,distance=..1.4] at @s run function tinp:skill/s{n}/bhit
{"execute if score #bh t.tmp matches 1 run return 0" if first else ""}
execute unless block ~ ~ ~ #tinp:ray_pass run return run particle minecraft:poof ~ ~ ~ 0.1 0.1 0.1 0.02 6 normal @a
execute if score #bs t.tmp matches 1.. positioned ^ ^ ^0.5 run function tinp:skill/s{n}/step
""")
        F(f"skill/s{n}/bhit", f"""
tag @s add t.dbh
scoreboard players set #bh t.tmp 1
scoreboard players set #d t.tmp {d}
function tinp:dmg/apply
{extra}
""")
    F("skill/s102/use", hits(102, 90, "distance=..8", "execute facing entity @a[tag=t.shooter,limit=1] feet rotated ~ 0 positioned ^ ^ ^-1.5 if block ~ ~0.2 ~ #tinp:ray_pass if block ~ ~1.2 ~ #tinp:ray_pass run tp @s ~ ~ ~")
      .replace("execute as @e[tag=t.en,distance=..8]", "execute positioned ^ ^ ^4 as @e[tag=t.en,distance=..4.5]") + f"""
particle minecraft:flame ^ ^1 ^3 1.5 0.6 1.5 0.05 40 force @a
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 1 1.6
{msg("sk.m102", "산탄 폭발", "Scatter blast", "red")}
""")

    # ---------------------------------------------------------------- close
    F("skill/s103/use", hits(103, 120, "distance=..3", "effect give @s minecraft:levitation 1 6 true")
      .replace("execute as @e[tag=t.en,distance=..3]", "execute positioned ^ ^ ^1.5 as @e[tag=t.en,distance=..2.2]") + f"""
particle minecraft:explosion ^ ^1 ^1.5 0 0 0 0 1 force @a
playsound minecraft:item.mace.smash_ground player @a ~ ~ ~ 1.5 1
{msg("sk.m103", "강타", "Smash", "gold")}
""")
    F("skill/s104/use", hits(104, 150, "distance=..3.5,sort=nearest,limit=1", "particle minecraft:sweep_attack ~ ~1 ~ 0.3 0.3 0.3 0 3 normal @a") + f"""
playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1 1.6
playsound minecraft:entity.player.attack.crit player @a ~ ~ ~ 1 1.3
{msg("sk.m104", "연속 찌르기", "Flurry", "gold")}
""")
    F("skill/s105/use", hits(105, 100, "distance=..3.5,sort=nearest,limit=1", "particle minecraft:damage_indicator ~ ~1 ~ 0.3 0.4 0.3 0.1 6 normal @a") + f"""
effect give @s minecraft:instant_health 1 0 true
particle minecraft:heart ~ ~2 ~ 0.3 0.2 0.3 0 4 normal @a
playsound minecraft:entity.player.attack.crit player @a ~ ~ ~ 1 0.7
{msg("sk.m105", "흡혈 일격", "Vampiric strike", "dark_red")}
""")
    F("skill/s106/use", hits(106, 60, "distance=..3", "effect give @s minecraft:slowness 2 1 true\nexecute facing entity @a[tag=t.shooter,limit=1] feet rotated ~ 0 positioned ^ ^ ^-3 if block ~ ~0.2 ~ #tinp:ray_pass if block ~ ~1.2 ~ #tinp:ray_pass run tp @s ~ ~ ~")
      .replace("execute as @e[tag=t.en,distance=..3]", "execute positioned ^ ^ ^1.5 as @e[tag=t.en,distance=..2.2]") + f"""
playsound minecraft:item.shield.block player @a ~ ~ ~ 1.5 0.7
{msg("sk.m106", "방패 밀치기", "Shield bash", "gold")}
""")

    # ---------------------------------------------------------------- mixed
    F("skill/s107/use", f"""
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s107","t.snew"]}}
function tinp:skill/claim {{life:120}}
playsound minecraft:item.firecharge.use player @a ~ ~ ~ 1.5 0.8
{msg("sk.m107", "화염 고리 6초", "Ring of fire 6 s", "red")}
""")
    ring = "\n".join(f"execute if score #t5 t.sys matches 0 rotated {a} 0 run particle minecraft:flame ^ ^0.2 ^5 0 0.1 0 0 2 force @a" for a in range(0, 360, 24))
    zone(107, 120, False, 20, 5, 20, "data merge entity @s {Fire:60s}", ring)
    F("skill/s108/use", f"""
function tinp:skill/at_look {{tag:"t.s108",life:100}}
playsound minecraft:block.glass.break player @a ~ ~ ~ 1.5 0.6
{msg("sk.m108", "얼음 지대 5초", "Frost field 5 s", "aqua")}
""")
    zone(108, 100, True, 20, 4, 10, "effect give @s minecraft:slowness 2 3 true",
         "execute if score #t5 t.sys matches 0 run particle minecraft:snowflake ~ ~0.4 ~ 3 0.3 3 0.01 30 force @a\nexecute as @e[tag=t.en,distance=..4] run effect give @s minecraft:slowness 1 3 true")
    F("skill/s109/use", f"""
execute anchored eyes positioned ^ ^ ^1 run summon minecraft:item_display ~ ~ ~ {{Tags:["t.ske","t.s109","t.snew"],item:{{id:"minecraft:tnt_minecart",count:1}},teleport_duration:2,transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.6f,0.6f]}}}}
function tinp:skill/claim {{life:120}}
playsound minecraft:entity.bee.loop player @a ~ ~ ~ 1 1.6
{msg("sk.m109", "자폭 드론", "Kamikaze drone", "red")}
""")
    F("skill/s109/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s109/boom
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute if entity @e[tag=t.en,distance=..1.5] run return run function tinp:skill/s109/boom
execute if entity @e[tag=t.en,distance=..25] facing entity @e[tag=t.en,distance=..25,sort=nearest,limit=1] eyes positioned ^ ^ ^0.5 if block ~ ~ ~ #tinp:ray_pass run tp @s ~ ~ ~ ~ ~
function tinp:skill/unown
particle minecraft:smoke ~ ~ ~ 0.05 0.05 0.05 0.01 2 normal @a
""")
    F("skill/s109/boom", """
function tinp:skill/unown
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 80
scoreboard players set #prad t.tmp 30
function tinp:skill/boom
kill @s
""")
    F("skill/s110/use", f"""
function tinp:skill/at_look {{tag:"t.s110",life:80}}
playsound minecraft:block.respawn_anchor.charge player @a ~ ~ ~ 1.5 0.5
{msg("sk.m110", "중력 우물 4초", "Gravity well 4 s", "dark_purple")}
""")
    zone(110, 80, True, 20, 6, 10, "",
         "particle minecraft:reverse_portal ~ ~1 ~ 2.5 1 2.5 0.1 25 force @a\n"
         "scoreboard players operation #own t.tmp = @s t.own\nfunction tinp:skill/own\n"
         "execute as @e[tag=t.en,distance=1.2..6] at @s facing entity @e[type=minecraft:marker,tag=t.s110,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.25 if block ~ ~0.2 ~ #tinp:ray_pass if block ~ ~1.2 ~ #tinp:ray_pass run tp @s ~ ~ ~\n"
         "function tinp:skill/unown")

    # ---------------------------------------------------------------- support (me + teammates within 6)
    def allies(n, body):
        F(f"skill/s{n}/ally", f"""
execute if score @s t.pid = #own t.tmp run return run function tinp:skill/s{n}/buff
execute if score #tm t.tmp matches 1.. if score @s t.team = #tm t.tmp run function tinp:skill/s{n}/buff
""")
        F(f"skill/s{n}/buff", body)
        return """scoreboard players operation #own t.tmp = @s t.pid
scoreboard players operation #tm t.tmp = @s t.team
execute as @a[distance=..6,gamemode=!spectator] run function tinp:skill/s""" + str(n) + "/ally"
    F("skill/s111/use", allies(111, "effect give @s minecraft:instant_health 1 1 true\neffect give @s minecraft:regeneration 5 1 true\nparticle minecraft:heart ~ ~2 ~ 0.3 0.2 0.3 0 4 normal @a") + f"""
playsound minecraft:block.beacon.power_select player @a ~ ~ ~ 1 1.6
{msg("sk.m111", "치유 파동", "Healing pulse", "green")}
""")
    F("skill/s112/use", allies(112, "effect give @s minecraft:resistance 6 1 true\nparticle minecraft:enchanted_hit ~ ~1 ~ 0.3 0.5 0.3 0.1 10 normal @a") + f"""
playsound minecraft:item.armor.equip_netherite player @a ~ ~ ~ 1 1
{msg("sk.m112", "방어 진형 6초", "Guard formation 6 s", "green")}
""")
    F("skill/s113/use", allies(113, "function tinp:range/ammo\nplaysound minecraft:item.armor.equip_chain player @s ~ ~ ~ 1 1.4") + f"""
{msg("sk.m113", "탄약 보급", "Ammo drop", "green")}
""")
    F("skill/s114/use", f"""
effect give @s minecraft:absorption 10 1 true
particle minecraft:end_rod ~ ~1 ~ 0.5 0.8 0.5 0.02 20 normal @a
playsound minecraft:block.amethyst_block.resonate player @a ~ ~ ~ 1 1.4
{msg("sk.m114", "보호막 10초", "Shield bubble 10 s", "aqua")}
""")

    # ---------------------------------------------------------------- movement
    # 2026-12-18 (user approved C9): was a high jump like 57 로켓 점프 -> a low, long flight forward (marker t.s115
    # moves its owner 0.9 a tick for 13 ticks: rising for the first 6)
    F("skill/s115/use", f"""
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s115","t.snew"]}}
function tinp:skill/claim {{life:14}}
effect give @s minecraft:slow_falling 3 0 true
particle minecraft:cloud ~ ~0.2 ~ 0.4 0.1 0.4 0.05 12 normal @a
playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 1.2
{msg("sk.m115", "도약", "Leap", "yellow")}
""")
    F("skill/s115/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #lf t.tmp = @s t.life
scoreboard players operation #own t.tmp = @s t.own
execute as @a if score @s t.pid = #own t.tmp at @s run function tinp:skill/s115/fly
""")
    F("skill/s115/fly", """
execute if entity @s[gamemode=spectator] run return 0
execute if score #lf t.tmp matches 8.. rotated ~ 0 if block ^ ^0.3 ^0.9 #tinp:ray_pass if block ^ ^1.3 ^0.9 #tinp:ray_pass run return run tp @s ^ ^0.3 ^0.9
execute if score #lf t.tmp matches ..7 rotated ~ 0 if block ^ ^ ^0.9 #tinp:ray_pass if block ^ ^1 ^0.9 #tinp:ray_pass run tp @s ^ ^ ^0.9
particle minecraft:cloud ~ ~0.5 ~ 0.2 0.2 0.2 0.01 2 normal @a
""")
    F("skill/s116/use", f"""
scoreboard players set #bs t.tmp 20
particle minecraft:portal ~ ~1 ~ 0.3 0.6 0.3 0.5 25 normal @a
execute rotated ~ 0 run function tinp:skill/s116/step
playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 1.3
{msg("sk.m116", "섬광 이동", "Flash step", "yellow")}
""")
    F("skill/s116/step", """
scoreboard players remove #bs t.tmp 1
execute if score #bs t.tmp matches ..0 run return run tp @s ~ ~ ~
execute positioned ^ ^ ^0.5 unless block ~ ~0.2 ~ #tinp:ray_pass run return run tp @s ~ ~ ~
execute positioned ^ ^ ^0.5 unless block ~ ~1.2 ~ #tinp:ray_pass run return run tp @s ~ ~ ~
execute positioned ^ ^ ^0.5 run function tinp:skill/s116/step
""")
    F("skill/s117/use", f"""
effect give @s minecraft:slow_falling 8 0 true
effect give @s minecraft:speed 8 0 true
playsound minecraft:entity.phantom.flap player @a ~ ~ ~ 1 1
{msg("sk.m117", "활공 8초", "Glide 8 s", "yellow")}
""")

    # ---------------------------------------------------------------- special
    F("skill/s118/use", f"""
effect give @s minecraft:invisibility 6 0 true
effect clear @s minecraft:glowing
particle minecraft:large_smoke ~ ~1 ~ 0.3 0.6 0.3 0.02 20 normal @a
playsound minecraft:entity.illusioner.mirror_move player @a ~ ~ ~ 1 1
{msg("sk.m118", "사라지기 6초", "Vanish 6 s", "light_purple")}
""")
    F("skill/s119/use", hits(119, 0, "distance=..10", "") .replace("function tinp:skill/s119/hit", "function tinp:skill/s119/freeze") + f"""
particle minecraft:end_rod ~ ~1 ~ 5 1 5 0 60 force @a
playsound minecraft:block.bell.resonate player @a ~ ~ ~ 2 0.5
{msg("sk.m119", "시간 정지", "Time stop", "light_purple")}
""")
    F("skill/s119/freeze", """
effect give @s minecraft:slowness 3 6 true
effect give @s minecraft:mining_fatigue 3 4 true
scoreboard players set @s t.jam 50
particle minecraft:end_rod ~ ~1 ~ 0.3 0.6 0.3 0 8 normal @a
""")
    F("skill/s120/use", f"""
execute rotated ~-35 0 run function tinp:skill/s72/use
execute rotated ~35 0 run function tinp:skill/s72/use
{msg("sk.m120", "거울 분신", "Mirror image", "light_purple")}
""")
    F("skill/s121/use", hits(121, 0, "distance=..8", "").replace("function tinp:skill/s121/hit", "function tinp:skill/s121/curse") + f"""
particle minecraft:witch ~ ~1 ~ 4 1 4 0 40 force @a
playsound minecraft:entity.evoker.prepare_wololo player @a ~ ~ ~ 1 0.8
{msg("sk.m121", "약화 저주", "Weakening curse", "dark_purple")}
""")
    F("skill/s121/curse", """
effect give @s minecraft:weakness 6 1 true
effect give @s minecraft:slowness 6 0 true
effect give @s minecraft:glowing 6 0 true
""")
    F("skill/s122/use", f"""
effect give @s minecraft:regeneration 8 1 true
effect give @s minecraft:absorption 8 0 true
particle minecraft:heart ~ ~2 ~ 0.4 0.3 0.4 0 6 normal @a
playsound minecraft:block.beacon.activate player @a ~ ~ ~ 1 1.6
{msg("sk.m122", "생명 연결", "Life link", "red")}
""")
