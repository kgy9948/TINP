"""Skills 152..156 (2026-12-17 user request: "원격 제어 폭탄 스킬 … 이외에 다른 게임에서 모티브를 가져온 무기/스킬들").

152 원격 폭탄 (Remote Charge): right-click throws it (an item_display that flies on an arc), it sticks to the floor or
    a wall; right-click again sets off every charge of yours (that click is free, even with 0 charges left:
    skill/use asks USE_PRE first). 20 s · 5 kills · 2 charges.
153 점프 패드 (Jump Pad): a pad on the floor ahead for 20 s that launches anyone who steps on it (a gimmick jump
    pad marker t.jp, so gimmicks' gim/tick handles the jump and its cool-down).
154 빙결 (Cryo Freeze): 3 s in a block of ice: invulnerable (t.prot), healing, can't move or shoot.
155 갈고리 견인 (Chain Pull): a 25-block chain, the first enemy hit is dragged in front of you (131 Hookshot pulls
    you to the wall instead).
156 수면 침 (Sleep Dart): a 40-block dart, the first enemy hit falls asleep for 3 s (can't move, dark screen).
"""

# n, key, ko, en, item model, charges, recharge s, kills, description ko, en
ROWS = [
    (152, "remotec4", "원격 폭탄", "Remote Charge", "tinp:t/c4", 2, 20, 5,
     "우클릭으로 던지면 바닥이나 벽에 붙음 · 한 번 더 우클릭하면 폭파 (피해 14 · 반경 4칸 · 나도 다칠 수 있음) · 60초 뒤 사라짐",
     "Right-click to throw it; it sticks to the floor or a wall · right-click again to set it off (14 damage · radius 4 · can hurt you too) · gone after 60 s"),
    (153, "jumppad", "점프 패드", "Jump Pad", "slime_block", 2, 30, 4,
     "앞 바닥에 20초 동안 점프 패드 · 밟는 사람은 누구나 높이 튀어 오름 (낙하 피해 줄어듦)",
     "A jump pad on the floor ahead for 20 s · anyone who steps on it is launched high (softer landing)"),
    (154, "cryofreeze", "빙결", "Cryo Freeze", "packed_ice", 1, 35, 5,
     "3초 동안 얼음에 갇혀 무적 + 체력 회복 · 그동안 움직이거나 쏠 수 없음",
     "Encase yourself in ice for 3 s: invulnerable and healing · you can't move or shoot meanwhile"),
    (155, "chainpull", "갈고리 견인", "Chain Pull", "fishing_rod", 2, 30, 5,
     "25칸 사슬 · 처음 맞은 적을 내 앞으로 끌어옴 · 피해 3 + 잠깐 느려짐",
     "A 25-block chain · the first enemy hit is dragged right in front of you · 3 damage and a short slow"),
    (156, "sleepdart", "수면 침", "Sleep Dart", "arrow", 1, 30, 5,
     "40칸 수면 침 · 처음 맞은 적은 3초 동안 잠듦(거의 못 움직임 · 화면 어두워짐) · 피해 2",
     "A 40-block dart · the first enemy hit falls asleep for 3 s (barely moves · dark screen) · 2 damage"),
    # 2026-12-18 (user request: "대규모로 좀 많이"): 157..165
    (157, "spycam", "감시 카메라", "Spy Camera", "observer", 2, 35, 5,
     "앞 바닥에 30초 동안 카메라 · 16칸 안의 적을 계속 발광시킴",
     "A camera on the floor ahead for 30 s · keeps enemies within 16 blocks glowing"),
    (158, "tornado", "토네이도", "Tornado", "wind_charge", 2, 35, 5,
     "앞으로 나아가는 회오리 3초 · 닿은 적을 띄우고 0.25초마다 피해 1.5",
     "A whirlwind that travels forward for 3 s · lifts enemies it touches, 1.5 damage every 0.25 s"),
    (159, "boomerang", "부메랑", "Boomerang", "iron_axe", 2, 25, 4,
     "던진 칼날이 1초 날아갔다가 돌아옴 · 가는 길과 오는 길에 닿은 적에게 피해 5",
     "A thrown blade flies out for 1 s and comes back · 5 damage to enemies on the way out and back"),
    (160, "liftwave", "부양 파동", "Lift Wave", "phantom_membrane", 2, 35, 5,
     "7칸 안의 적을 공중으로 띄움 (피해 2 · 떨어지면 낙하 피해)",
     "Throws enemies within 7 blocks into the air (2 damage · they take fall damage)"),
    (161, "endlessmag", "무한 탄창", "Endless Mag", "gunpowder", 1, 40, 6,
     "6초 동안 손에 든 총의 탄창이 줄지 않음",
     "For 6 s the magazine of the gun in your hand never runs down"),
    (162, "shrink", "축소", "Shrink", "brown_mushroom", 1, 35, 5,
     "8초 동안 몸이 절반 크기로 줄고 빨라짐 (맞히기 어려움)",
     "Shrink to half size and move faster for 8 s (much harder to hit)"),
    (163, "stickynade", "점착 수류탄", "Sticky Grenade", "slime_ball", 2, 25, 4,
     "던지면 벽이나 바닥에 붙고 1.5초 뒤 폭발 · 적에게 닿으면 바로 폭발 (피해 10 · 반경 3칸)",
     "Sticks to walls and floors and explodes 1.5 s later · explodes at once on an enemy (10 damage · radius 3)"),
    (164, "beeswarm", "벌떼", "Bee Swarm", "honeycomb", 1, 40, 6,
     "8초 동안 벌떼가 머리 위를 따라다니며 8칸 안의 가장 가까운 적을 0.5초마다 공격 (피해 1.2)",
     "For 8 s a swarm follows above you and stings the nearest enemy within 8 blocks every 0.5 s (1.2 damage)"),
    (165, "weapondrop", "무기 보급", "Weapon Drop", "chest", 1, 60, 8,
     "무작위 주무기 하나를 받고 모든 무기의 탄약을 채움",
     "Get a random primary weapon and refill the ammo of all your weapons"),
]

CAT_ADD = {"special": [152, 157, 165], "move": [153, 162], "support": [154, 161], "ranged": [156, 159, 163, 164],
           "mixed": [155, 158], "close": [160]}

ENT_LINES = "".join(f"execute if entity @s[tag=t.s{n}] run return run function tinp:skill/s{n}/ent\n"
                    for n in (152, 157, 158, 159, 161, 162, 163, 164))

# skill/use: before the "recharging" checks (a placed charge goes off even with 0 charges left)
USE_PRE = ["execute if score @s t.sk matches 152 run function tinp:skill/s152/has",
           "execute if score @s t.sk matches 152 if score #c4 t.tmp matches 1.. run return run function tinp:skill/s152/det"]
OBJECTIVES = ["t.c4s", "t.bmc"]
# skill/reset_state (as the dead / reset player): 162 shrink ends
RESET_LINES = ["attribute @s minecraft:scale modifier remove tinp:shrink",
               "attribute @s minecraft:movement_speed modifier remove tinp:shrink"]


def build(p):
    F = p.fn

    def msg(key, ko, en, color):
        return f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'

    # ------------------------------------------------------------ 152 remote charge
    # item_display t.s152 (t.c4s 0 flying · 1 stuck). Flying: 4 steps of 0.3 a tick along its facing, the pitch drops
    # 5 degrees a tick (an arc); the first solid block ahead stops it.
    F("skill/s152/use", f"""
execute anchored eyes positioned ^ ^ ^0.6 run summon minecraft:item_display ~ ~ ~ {{Tags:["t.ske","t.s152","t.snew"],teleport_duration:1,item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"tinp:t/c4"}}}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.7f,0.7f,0.7f]}}}}
execute anchored eyes positioned ^ ^ ^0.6 as @e[tag=t.snew] run tp @s ~ ~ ~ ~ ~-8
scoreboard players set @e[tag=t.snew] t.c4s 0
function tinp:skill/claim {{life:1200}}
playsound minecraft:entity.snowball.throw player @a ~ ~ ~ 1 0.7
{msg("sk.m152", "원격 폭탄 투척 · 다시 우클릭하면 폭파", "Charge thrown · right-click again to detonate", "red")}
""")
    F("skill/s152/has", """
scoreboard players set #c4 t.tmp 0
scoreboard players operation #own t.tmp = @s t.pid
execute as @e[type=minecraft:item_display,tag=t.s152] if score @s t.own = #own t.tmp run scoreboard players add #c4 t.tmp 1
""")
    F("skill/s152/det", f"""
scoreboard players operation #own t.tmp = @s t.pid
execute as @e[type=minecraft:item_display,tag=t.s152] if score @s t.own = #own t.tmp at @s run function tinp:skill/s152/boom
playsound minecraft:block.note_block.bit player @s ~ ~ ~ 1 2
{msg("sk.m152b", "💥 폭파!", "💥 Detonated!", "red")}
""")
    F("skill/s152/boom", """
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 140
scoreboard players set #prad t.tmp 40
function tinp:skill/boom
kill @s
""")
    step = ("execute if score #c4h t.tmp matches 0 at @s unless block ^ ^ ^0.3 #tinp:ray_pass run function tinp:skill/s152/stick\n"
            "execute if score #c4h t.tmp matches 0 at @s run tp @s ^ ^ ^0.3\n")
    F("skill/s152/ent", """
execute if score @s t.life matches ..0 run return run kill @s
execute if score @s t.c4s matches 1 run return run function tinp:skill/s152/idle
scoreboard players set #c4h t.tmp 0
execute if score @s t.life matches ..1100 run function tinp:skill/s152/stick
""" + step * 4 + """execute if score #c4h t.tmp matches 0 at @s run tp @s ~ ~ ~ ~ ~5
execute if score #c4h t.tmp matches 0 at @s run particle minecraft:smoke ~ ~ ~ 0 0 0 0 1 normal @a
""")
    # floor below: lies flat; otherwise it is on a wall and stands up against it
    F("skill/s152/stick", """
scoreboard players set #c4h t.tmp 1
scoreboard players set @s t.c4s 1
execute at @s unless block ~ ~-0.25 ~ #tinp:ray_pass positioned ~ ~-0.25 ~ align y positioned ~ ~1.1 ~ run tp @s ~ ~ ~ ~ 0
execute at @s if block ~ ~-0.25 ~ #tinp:ray_pass run tp @s ~ ~ ~ ~ -90
playsound minecraft:block.slime_block.place player @a ~ ~ ~ 1 1.4
""")
    F("skill/s152/idle", """
execute if score #t20 t.sys matches 0 at @s run particle minecraft:dust{color:[1.0,0.1,0.1],scale:0.7} ~ ~0.15 ~ 0 0 0 0 1 force @a
execute if score #t20 t.sys matches 0 at @s run playsound minecraft:block.note_block.hat player @a ~ ~ ~ 0.4 2
""")

    # ------------------------------------------------------------ 153 jump pad
    F("skill/s153/use", f"""
scoreboard players set #jpok t.tmp 0
execute rotated ~ 0 positioned ^ ^ ^1.6 if block ~ ~ ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass unless block ~ ~-0.5 ~ #tinp:ray_pass align xz positioned ~0.5 ~ ~0.5 run function tinp:skill/s153/put
execute if score #jpok t.tmp matches 0 align xz positioned ~0.5 ~ ~0.5 run function tinp:skill/s153/put
function tinp:skill/claim {{life:400}}
playsound minecraft:block.slime_block.place player @a ~ ~ ~ 1 0.8
{msg("sk.m153", "점프 패드 설치 (20초)", "Jump pad placed (20 s)", "green")}
""")
    F("skill/s153/put", """
scoreboard players set #jpok t.tmp 1
summon minecraft:marker ~ ~0.05 ~ {Tags:["t.ske","t.s153","t.jp","t.snew"]}
summon minecraft:block_display ~ ~ ~ {Tags:["t.ske","t.s153d","t.snew"],block_state:{id:"minecraft:slime_block"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.45f,0f,-0.45f],scale:[0.9f,0.18f,0.9f]}}
summon minecraft:block_display ~ ~ ~ {Tags:["t.ske","t.s153d","t.snew"],block_state:{id:"minecraft:lime_glazed_terracotta"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.25f,0.18f,-0.25f],scale:[0.5f,0.03f,0.5f]}}
""")

    # ------------------------------------------------------------ 154 cryo freeze
    F("skill/s154/use", f"""
scoreboard players set @s t.prot 60
scoreboard players set @s t.jam 60
effect give @s minecraft:slowness 3 9 true
effect give @s minecraft:regeneration 3 3 true
effect give @s minecraft:fire_resistance 3 0 true
scoreboard players set @s t.burn 0
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.ske","t.s154","t.snew"],block_state:{{id:"minecraft:ice"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.6f,0f,-0.6f],scale:[1.2f,2.1f,1.2f]}}}}
function tinp:skill/claim {{life:60}}
particle minecraft:snowflake ~ ~1 ~ 0.5 0.8 0.5 0.05 30 normal @a
playsound minecraft:block.glass.place player @a ~ ~ ~ 1.5 0.6
{msg("sk.m154", "❄ 빙결 · 3초 무적", "❄ Cryo freeze · invulnerable for 3 s", "aqua")}
""")

    # ------------------------------------------------------------ 155 chain pull (a beam, first enemy comes to you)
    F("skill/s155/use", f"""
function tinp:skill/me
scoreboard players set #bs t.tmp 50
scoreboard players set #bh t.tmp 0
playsound minecraft:item.crossbow.shoot player @a ~ ~ ~ 1.5 0.7
execute anchored eyes positioned ^ ^ ^0.6 run function tinp:skill/s155/step
function tinp:skill/unown
{msg("sk.m155", "갈고리 견인", "Chain pull", "gold")}
""")
    F("skill/s155/step", """
scoreboard players remove #bs t.tmp 1
particle minecraft:dust{color:[0.6,0.6,0.65],scale:0.6} ~ ~ ~ 0 0 0 0 1 force @a
execute as @e[tag=t.en,distance=..1.3,limit=1,sort=nearest] at @s run function tinp:skill/s155/hit
execute if score #bh t.tmp matches 1 run return 0
execute unless block ~ ~ ~ #tinp:ray_pass run return 0
execute if score #bs t.tmp matches 1.. positioned ^ ^ ^0.5 run function tinp:skill/s155/step
""")
    F("skill/s155/hit", """
scoreboard players set #bh t.tmp 1
scoreboard players set #d t.tmp 30
function tinp:dmg/apply
execute if entity @s[tag=t.rtg] run return 0
scoreboard players set #pl t.tmp 0
execute at @a[tag=t.shooter,limit=1] rotated ~ 0 positioned ^ ^ ^1.5 if block ~ ~ ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass run function tinp:skill/s155/move
execute if score #pl t.tmp matches 0 at @a[tag=t.shooter,limit=1] run tp @s ~ ~ ~
effect give @s minecraft:slowness 1 4 true
particle minecraft:crit ~ ~1 ~ 0.3 0.5 0.3 0.2 10 normal @a
playsound minecraft:item.trident.return player @a ~ ~ ~ 1.5 0.8
""")
    F("skill/s155/move", """
scoreboard players set #pl t.tmp 1
tp @s ~ ~ ~
""")

    # ------------------------------------------------------------ 156 sleep dart (a beam, first enemy)
    F("skill/s156/use", f"""
function tinp:skill/me
scoreboard players set #bs t.tmp 80
scoreboard players set #bh t.tmp 0
playsound minecraft:entity.arrow.shoot player @a ~ ~ ~ 1 2
execute anchored eyes positioned ^ ^ ^0.6 run function tinp:skill/s156/step
function tinp:skill/unown
{msg("sk.m156", "수면 침", "Sleep dart", "blue")}
""")
    F("skill/s156/step", """
scoreboard players remove #bs t.tmp 1
particle minecraft:dust{color:[0.5,0.6,1.0],scale:0.5} ~ ~ ~ 0 0 0 0 1 force @a
execute as @e[tag=t.en,distance=..1.3,limit=1,sort=nearest] at @s run function tinp:skill/s156/hit
execute if score #bh t.tmp matches 1 run return 0
execute unless block ~ ~ ~ #tinp:ray_pass run return 0
execute if score #bs t.tmp matches 1.. positioned ^ ^ ^0.5 run function tinp:skill/s156/step
""")
    F("skill/s156/hit", """
scoreboard players set #bh t.tmp 1
scoreboard players set #d t.tmp 20
function tinp:dmg/apply
effect give @s minecraft:slowness 3 9 true
effect give @s minecraft:blindness 3 0 true
effect give @s minecraft:darkness 3 0 true
execute if entity @s[type=minecraft:player] run scoreboard players set @s t.jam 60
particle minecraft:note ~ ~2.2 ~ 0.3 0.2 0.3 1 4 normal @a
playsound minecraft:entity.fox.sleep player @a ~ ~ ~ 1 1
""")

    # ------------------------------------------------------------ 157 spy camera
    F("skill/s157/use", f"""
scoreboard players set #jpok t.tmp 0
execute rotated ~ 0 positioned ^ ^ ^1.6 if block ~ ~ ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass unless block ~ ~-0.5 ~ #tinp:ray_pass align xz positioned ~0.5 ~ ~0.5 run function tinp:skill/s157/put
execute if score #jpok t.tmp matches 0 align xz positioned ~0.5 ~ ~0.5 run function tinp:skill/s157/put
function tinp:skill/claim {{life:600}}
playsound minecraft:block.iron_trapdoor.close player @a ~ ~ ~ 1 1.4
{msg("sk.m157", "감시 카메라 설치 (30초)", "Spy camera placed (30 s)", "aqua")}
""")
    F("skill/s157/put", """
scoreboard players set #jpok t.tmp 1
summon minecraft:marker ~ ~ ~ {Tags:["t.ske","t.s157","t.snew"]}
summon minecraft:block_display ~ ~ ~ {Tags:["t.ske","t.s157d","t.snew"],block_state:{id:"minecraft:observer"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.2f,0f,-0.2f],scale:[0.4f,0.4f,0.4f]}}
""")
    F("skill/s157/ent", """
execute if score @s t.life matches ..0 run return run kill @s
execute unless score #t20 t.sys matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
effect give @e[tag=t.en,distance=..16] minecraft:glowing 2 0 true
particle minecraft:dust{color:[1.0,0.1,0.1],scale:0.6} ~ ~0.5 ~ 0 0 0 0 1 force @a
function tinp:skill/unown
""")

    # ------------------------------------------------------------ 158 tornado (a marker that walks forward)
    F("skill/s158/use", f"""
execute rotated ~ 0 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s158","t.snew"]}}
execute rotated ~ 0 as @e[tag=t.snew] run tp @s ~ ~ ~ ~ 0
function tinp:skill/claim {{life:60}}
playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 1.5 0.8
{msg("sk.m158", "토네이도", "Tornado", "white")}
""")
    F("skill/s158/ent", """
execute if score @s t.life matches ..0 run return run kill @s
execute at @s if block ^ ^ ^0.4 #tinp:ray_pass if block ^ ^1 ^0.4 #tinp:ray_pass run tp @s ^ ^ ^0.4
execute at @s run particle minecraft:cloud ~ ~1 ~ 0.4 0.8 0.4 0.02 6 normal @a
execute at @s run particle minecraft:gust ~ ~0.6 ~ 0.2 0.3 0.2 0 1 normal @a
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players operation #tt t.tmp %= #5 t.c
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
scoreboard players set #d t.tmp 15
execute at @s as @e[tag=t.en,distance=..2.5] run function tinp:skill/s158/hit
function tinp:skill/unown
""")
    F("skill/s158/hit", """
function tinp:dmg/apply
effect give @s minecraft:levitation 1 2 true
""")

    # ------------------------------------------------------------ 159 boomerang (item_display, t.c4s 0 out · 1 back)
    F("skill/s159/use", f"""
execute anchored eyes positioned ^ ^ ^0.6 run summon minecraft:item_display ~ ~ ~ {{Tags:["t.ske","t.s159","t.snew"],teleport_duration:1,item:{{id:"minecraft:iron_axe",count:1}},transformation:{{left_rotation:[0f,0f,0.7071f,0.7071f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.8f,0.8f,0.8f]}}}}
execute anchored eyes positioned ^ ^ ^0.6 as @e[tag=t.snew] run tp @s ~ ~ ~ ~ ~
scoreboard players set @e[tag=t.snew] t.c4s 0
scoreboard players set @e[tag=t.snew] t.bmc 0
function tinp:skill/claim {{life:100}}
playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1 1.2
{msg("sk.m159", "부메랑", "Boomerang", "white")}
""")
    F("skill/s159/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute unless entity @a[tag=t.shooter] run function tinp:skill/unown
execute unless entity @a[tag=t.shooter] run return run kill @s
execute if score @s t.c4s matches 0 if score @s t.life matches ..80 run scoreboard players set @s t.c4s 1
execute if score @s t.c4s matches 0 at @s unless block ^ ^ ^0.6 #tinp:ray_pass run scoreboard players set @s t.c4s 1
execute if score @s t.c4s matches 0 at @s run tp @s ^ ^ ^0.6
execute if score @s t.c4s matches 1 at @s facing entity @a[tag=t.shooter,limit=1] eyes run tp @s ^ ^ ^0.7 ~ ~
execute if score @s t.c4s matches 1 at @s if entity @a[tag=t.shooter,distance=..1.6] run return run function tinp:skill/s159/back
execute at @s run particle minecraft:sweep_attack ~ ~ ~ 0 0 0 0 1 normal @a
execute if score @s t.bmc matches 1.. run scoreboard players remove @s t.bmc 1
scoreboard players set #d t.tmp 50
execute if score @s t.bmc matches 0 at @s if entity @e[tag=t.en,distance=..1.4] run function tinp:skill/s159/hit
function tinp:skill/unown
""")
    F("skill/s159/hit", """
scoreboard players set @s t.bmc 6
execute at @s as @e[tag=t.en,distance=..1.4] run function tinp:dmg/apply
playsound minecraft:entity.player.attack.crit player @a ~ ~ ~ 1 1.3
""")
    F("skill/s159/back", """
function tinp:skill/unown
playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 0.8 1.4
kill @s
""")

    # ------------------------------------------------------------ 160 lift wave
    F("skill/s160/use", f"""
function tinp:skill/me
scoreboard players set #d t.tmp 20
execute as @e[tag=t.en,distance=..7] run function tinp:skill/s160/hit
function tinp:skill/unown
particle minecraft:cloud ~ ~0.3 ~ 3 0.2 3 0.05 60 normal @a
playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1.5 0.6
{msg("sk.m160", "부양 파동", "Lift wave", "aqua")}
""")
    F("skill/s160/hit", """
function tinp:dmg/apply
effect give @s minecraft:levitation 1 9 true
""")

    # ------------------------------------------------------------ 161 endless magazine (marker drives the owner)
    F("skill/s161/use", f"""
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s161","t.snew"]}}
function tinp:skill/claim {{life:120}}
playsound minecraft:item.armor.equip_chain player @a ~ ~ ~ 1 1.6
{msg("sk.m161", "무한 탄창 6초", "Endless mag for 6 s", "gold")}
""")
    F("skill/s161/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #own t.tmp = @s t.own
execute as @a if score @s t.pid = #own t.tmp run function tinp:skill/s161/fill
""")
    F("skill/s161/fill", """
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..349 unless score @s t.held matches 410..421 run return 0
execute store result storage tinp:tmp om.i int 1 run scoreboard players get @s t.held
function tinp:skill/s161/fill_m with storage tinp:tmp om
""")
    F("skill/s161/fill_m", "$execute store result score @s t.a$(i) run data get storage tinp:db w[$(i)].mag")

    # ------------------------------------------------------------ 162 shrink (marker; ends with the owner's modifiers)
    F("skill/s162/use", f"""
attribute @s minecraft:scale modifier remove tinp:shrink
attribute @s minecraft:movement_speed modifier remove tinp:shrink
attribute @s minecraft:scale modifier add tinp:shrink -0.5 add_multiplied_total
attribute @s minecraft:movement_speed modifier add tinp:shrink 0.25 add_multiplied_total
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s162","t.snew"]}}
function tinp:skill/claim {{life:160}}
playsound minecraft:entity.illusioner.mirror_move player @a ~ ~ ~ 1 1.6
{msg("sk.m162", "축소 8초", "Shrunk for 8 s", "light_purple")}
""")
    F("skill/s162/ent", """
execute if score @s t.life matches 1.. run return 0
scoreboard players operation #own t.tmp = @s t.own
execute as @a if score @s t.pid = #own t.tmp run function tinp:skill/s162/off
kill @s
""")
    F("skill/s162/off", """
attribute @s minecraft:scale modifier remove tinp:shrink
attribute @s minecraft:movement_speed modifier remove tinp:shrink
playsound minecraft:entity.illusioner.mirror_move player @a ~ ~ ~ 1 0.8
""")

    # ------------------------------------------------------------ 163 sticky grenade (flies like 152; t.c4s 1 = stuck, fuse)
    F("skill/s163/use", f"""
execute anchored eyes positioned ^ ^ ^0.6 run summon minecraft:item_display ~ ~ ~ {{Tags:["t.ske","t.s163","t.snew"],teleport_duration:1,item:{{id:"minecraft:slime_ball",count:1}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.5f,0.5f,0.5f]}}}}
execute anchored eyes positioned ^ ^ ^0.6 as @e[tag=t.snew] run tp @s ~ ~ ~ ~ ~-8
scoreboard players set @e[tag=t.snew] t.c4s 0
function tinp:skill/claim {{life:200}}
playsound minecraft:entity.snowball.throw player @a ~ ~ ~ 1 0.9
{msg("sk.m163", "점착 수류탄", "Sticky grenade", "green")}
""")
    step3 = ("execute if score #c4h t.tmp matches 0 at @s if entity @e[tag=t.en,distance=..1.0] run scoreboard players set #c4h t.tmp 2\n"
             "execute if score #c4h t.tmp matches 0 at @s unless block ^ ^ ^0.3 #tinp:ray_pass run function tinp:skill/s163/stick\n"
             "execute if score #c4h t.tmp matches 0 at @s run tp @s ^ ^ ^0.3\n")
    F("skill/s163/ent", """
execute if score @s t.c4s matches 1 if score @s t.life matches ..0 run return run function tinp:skill/s163/boom
execute if score @s t.life matches ..0 run return run kill @s
execute if score @s t.c4s matches 1 run return run function tinp:skill/s163/fuse
scoreboard players set #c4h t.tmp 0
execute if score @s t.life matches ..120 run function tinp:skill/s163/stick
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
""" + step3 * 4 + """function tinp:skill/unown
execute if score #c4h t.tmp matches 2 run return run function tinp:skill/s163/boom
execute if score #c4h t.tmp matches 0 at @s run tp @s ~ ~ ~ ~ ~5
""")
    F("skill/s163/stick", """
scoreboard players set #c4h t.tmp 1
scoreboard players set @s t.c4s 1
scoreboard players set @s t.life 30
playsound minecraft:block.slime_block.place player @a ~ ~ ~ 1 1.2
""")
    F("skill/s163/fuse", """
execute if score #t5 t.sys matches 0 at @s run particle minecraft:dust{color:[0.3,1.0,0.3],scale:0.7} ~ ~0.1 ~ 0 0 0 0 1 force @a
execute if score #t5 t.sys matches 0 at @s run playsound minecraft:block.note_block.hat player @a ~ ~ ~ 0.4 2
""")
    F("skill/s163/boom", """
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 100
scoreboard players set #prad t.tmp 30
execute at @s run function tinp:skill/boom
kill @s
""")

    # ------------------------------------------------------------ 164 bee swarm (a marker above the owner)
    F("skill/s164/use", f"""
summon minecraft:marker ~ ~2.2 ~ {{Tags:["t.ske","t.s164","t.snew"]}}
function tinp:skill/claim {{life:160}}
playsound minecraft:entity.bee.loop_aggressive player @a ~ ~ ~ 1 1
{msg("sk.m164", "벌떼 8초", "Bee swarm for 8 s", "yellow")}
""")
    F("skill/s164/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute at @a[tag=t.shooter,limit=1] run tp @s ~ ~2.2 ~
execute at @s run particle minecraft:dust{color:[1.0,0.85,0.1],scale:0.5} ~ ~ ~ 0.5 0.3 0.5 0 4 normal @a
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players operation #tt t.tmp %= #10 t.c
scoreboard players set #d t.tmp 12
execute if score #tt t.tmp matches 0 at @s as @e[tag=t.en,distance=..8,sort=nearest,limit=1] at @s run function tinp:skill/s164/hit
function tinp:skill/unown
""")
    F("skill/s164/hit", """
function tinp:dmg/apply
particle minecraft:dust{color:[1.0,0.85,0.1],scale:0.8} ~ ~1.2 ~ 0.3 0.4 0.3 0 8 normal @a
playsound minecraft:entity.bee.sting player @a ~ ~ ~ 1 1
""")

    # ------------------------------------------------------------ 165 weapon drop
    F("skill/s165/use", f"""
function tinp:aug/w_primary
function tinp:give/refill_all
playsound minecraft:block.chest.open player @a ~ ~ ~ 1 1
{msg("sk.m165", "무기 보급 · 무작위 주무기 + 탄약", "Weapon drop · random primary + ammo", "gold")}
""")


# ------------------------------------------------------------------ skill manual (2026-12-18 user request)
# "시작 스킬이 랜덤으로 제공되는 모드의 경우, 책과 깃펜 아이템을 줘서 설명서를 볼 수 있게": tinp:skill/manual gives a
# written book per skill slot (page 1: name · type (menu category) · cooldown · kill condition · charges, page 2: the
# description), the old manual (custom_data tman) is cleared first. Called by the mode pack where a random skill is
# given (br_kit: 일반 결투전 / 무작위 능력 모드 skill, se_kit), kit/skb_skill (스킬 돌파전 class skill) and 98.
def build_manual(p, skills, cats):
    import json
    F = p.fn
    cat_of = {}
    for key, ko, en, col, ns in cats:
        p.t(f"man.cat.{key}", ko, en)
        for n in ns:
            cat_of.setdefault(n, (key, ko))
    head = {"translate": p.t("man.head", "📘 스킬 설명서", "📘 Skill Manual"), "fallback": "📘 스킬 설명서", "bold": True, "color": "dark_purple"}
    nl = {"text": "\n"}

    def lab(k, ko, en):
        return {"translate": p.t(f"man.{k}", ko, en), "fallback": ko, "color": "dark_gray"}

    def num(k, ko, en, v):
        if v >= 999:
            return {"translate": p.t("man.none", "없음", "none"), "fallback": "없음", "color": "black"}
        return {"translate": p.t(f"man.{k}", ko, en), "fallback": ko, "with": [str(v)], "color": "black"}
    for n, key, ko, en, model, mx, cd, kills, dko, den in skills:
        ck, cko = cat_of.get(n, ("special", "✨ 특수"))
        name = {"translate": f"tinp.sk.{key}", "fallback": "✦ " + ko, "color": "dark_purple", "bold": True}
        p1 = {"text": "", "extra": [head, nl, nl,
                                    lab("l_name", "스킬 명 : ", "Skill: "), name, nl,
                                    lab("l_type", "스킬 방식 : ", "Type: "), {"translate": f"tinp.man.cat.{ck}", "fallback": cko, "color": "black"}, nl,
                                    lab("l_cd", "쿨타임 : ", "Cooldown: "), num("sec", "%s초", "%s s", cd), nl,
                                    lab("l_kill", "킬 수 조건 : ", "Kills to recharge: "), num("kills", "%s킬", "%s kills", kills), nl,
                                    lab("l_cnt", "횟수 : ", "Charges: "), num("cnt", "%s회", "%s", mx), nl, nl,
                                    {"translate": p.t("man.next", "간단한 설명은 다음 쪽 →", "Description on the next page →"),
                                     "fallback": "간단한 설명은 다음 쪽 →", "color": "gray", "italic": True}]}
        p2 = {"text": "", "extra": [name, nl, nl, {"translate": f"tinp.skd.{key}", "fallback": dko, "color": "black"}]}
        pages = ",".join(json.dumps(x, ensure_ascii=False) for x in (p1, p2))
        F(f"skill/man/b{n}", "give @s minecraft:written_book[minecraft:written_book_content={title:\"스킬 설명서\",author:\"TINP\","
                             f"pages:[{pages}]}},minecraft:custom_data={{tman:1b}}] 1")
    F("skill/man/give", "$function tinp:skill/man/b$(n)")
    F("skill/manual", f"""
clear @s minecraft:written_book[minecraft:custom_data~{{tman:1b}}]
execute if score @s t.sk matches 1.. store result storage tinp:tmp man.n int 1 run scoreboard players get @s t.sk
execute if score @s t.sk matches 1.. run function tinp:skill/man/give with storage tinp:tmp man
execute if score @s t.dbl matches 1 if score @s t.sk2 matches 1.. store result storage tinp:tmp man.n int 1 run scoreboard players get @s t.sk2
execute if score @s t.dbl matches 1 if score @s t.sk2 matches 1.. run function tinp:skill/man/give with storage tinp:tmp man
execute if score @s t.sk matches 1.. run tellraw @s {{"translate":"{p.t("man.got", "📘 스킬 설명서를 받았어요 · 인벤토리의 책을 열어 보세요", "📘 You got a skill manual · open the book in your inventory")}","fallback":"📘 스킬 설명서를 받았어요 · 인벤토리의 책을 열어 보세요","color":"light_purple"}}
""")
