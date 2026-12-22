"""Melee skills (2026-12-15, user request: "근접 공격 (Ex. 발도술) 관련 스킬들도 더 추가해 줘"): 32 iaido dash,
33 whirlwind slash, 34 sword wave, 35 parry. Numbers 32..35 were the last free ones below 99.

- 32 발도술: dash up to 7 blocks where you look (stops at walls); every enemy within 1.6 blocks of the path takes 9.
- 33 회오리 베기: 7 damage to enemies within 4 blocks, pushed 1.5 blocks away.
- 34 검기: a blade wave flies 20 blocks (1 block a tick), through enemies (8 each), stops at walls.
- 35 받아치기: for 1.5 s every gun / skill hit is blocked (dmg/apply -> skill/s35/chk, t.pry = game time it ends);
  an attacker within 6 blocks takes 6 back (at most every 0.5 s, t.prc).
They come before skills_v8's rows in SKILLS: v8 has the one-use skills that must stay last (skill/use dispatch).
"""

# n, key, ko, en, item model, charges, recharge s, kills, description ko, en
ROWS = [
    (32, "iaido", "발도술", "Iaido Dash", "iron_sword", 3, 25, 4,
     "바라보는 쪽으로 7칸 순간 돌진하며 베기 · 지나간 길의 적에게 피해 9 · 벽에서 멈춤",
     "Dash 7 blocks where you look and cut · 9 damage to every enemy on the way · stops at walls"),
    (33, "whirl", "회오리 베기", "Whirlwind Slash", "diamond_axe", 2, 35, 5,
     "제자리에서 한 바퀴 베기 · 4칸 안의 적에게 피해 7 · 밀쳐 냄",
     "Spin and cut · 7 damage to enemies within 4 blocks · pushes them back"),
    (34, "bladewave", "검기", "Blade Wave", "netherite_sword", 3, 30, 5,
     "바라보는 쪽으로 검기를 날림 · 20칸 · 적을 꿰뚫고 맞은 적마다 피해 8 · 벽에서 사라짐",
     "Send a blade wave where you look · 20 blocks · pierces, 8 damage to each enemy hit · stops at walls"),
    (35, "parry", "받아치기", "Parry", "shield", 2, 30, 4,
     "1.5초 동안 받는 총·스킬 피해를 모두 막음 · 6칸 안에서 때린 상대에게 피해 6으로 반격",
     "For 1.5 s every gun / skill hit is blocked · an attacker within 6 blocks takes 6 damage back"),
]
ENT_LINES = "execute if entity @s[tag=t.s34] run return run function tinp:skill/s34/ent\n"


def build(p):
    F = p.fn

    def msg(key, ko, en, color):
        return f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'

    # 32 iaido dash -------------------------------------------------------------------------
    F("skill/s32/use", f"""
function tinp:skill/me
scoreboard players set #bs t.tmp 14
playsound minecraft:item.trident.riptide_1 player @a ~ ~ ~ 1 1.4
execute rotated ~ 0 run function tinp:skill/s32/step
execute as @e[tag=t.dbh] at @s run function tinp:skill/s32/hit
tag @e[tag=t.dbh] remove t.dbh
function tinp:skill/unown
playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1.2 0.8
{msg("sk.m32", "발도술", "Iaido", "white")}
""")
    # moves 0.5 a step while feet and head are free; the last free spot is where the player ends up
    F("skill/s32/step", """
particle minecraft:sweep_attack ~ ~1 ~ 0 0 0 0 1 force @a
particle minecraft:crit ~ ~1 ~ 0.2 0.3 0.2 0.1 3 normal @a
tag @e[tag=t.en,tag=!t.dbh,distance=..1.6] add t.dbh
scoreboard players remove #bs t.tmp 1
execute if score #bs t.tmp matches ..0 run return run tp @s ~ ~ ~
execute positioned ^ ^ ^0.5 unless block ~ ~0.2 ~ #tinp:ray_pass run return run tp @s ~ ~ ~
execute positioned ^ ^ ^0.5 unless block ~ ~1.2 ~ #tinp:ray_pass run return run tp @s ~ ~ ~
execute positioned ^ ^ ^0.5 run function tinp:skill/s32/step
""")
    F("skill/s32/hit", """
scoreboard players set #d t.tmp 90
function tinp:dmg/apply
particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.4 0.2 0.1 4 normal @a
""")

    # 33 whirlwind slash ---------------------------------------------------------------------
    F("skill/s33/use", "\n".join(
        ["function tinp:skill/me",
         "execute as @e[tag=t.en,distance=..4] at @s run function tinp:skill/s33/hit",
         "function tinp:skill/unown"] +
        [f"execute rotated {a} 0 run particle minecraft:sweep_attack ^ ^1 ^2.2 0 0 0 0 1 force @a" for a in range(0, 360, 30)] +
        ["playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1.5 0.6",
         "playsound minecraft:item.trident.throw player @a ~ ~ ~ 1 0.7",
         msg("sk.m33", "회오리 베기", "Whirlwind slash", "white")]))
    F("skill/s33/hit", """
scoreboard players set #d t.tmp 70
function tinp:dmg/apply
execute facing entity @a[tag=t.shooter,limit=1] feet rotated ~ 0 positioned ^ ^ ^-1.5 if block ~ ~0.2 ~ #tinp:ray_pass if block ~ ~1.2 ~ #tinp:ray_pass run tp @s ~ ~ ~
""")

    # 34 blade wave ---------------------------------------------------------------------------
    F("skill/s34/use", f"""
execute anchored eyes positioned ^ ^-0.3 ^0.8 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s34","t.snew"]}}
execute anchored eyes positioned ^ ^-0.3 ^0.8 run tp @e[type=minecraft:marker,tag=t.snew,limit=1] ~ ~ ~ ~ ~
function tinp:skill/claim {{life:20}}
playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1.5 1.3
playsound minecraft:item.trident.throw player @a ~ ~ ~ 1 1.4
{msg("sk.m34", "검기", "Blade wave", "white")}
""")
    F("skill/s34/ent", "\n".join(
        ["execute if score @s t.life matches ..0 run return run function tinp:skill/s34/end",
         "execute unless block ~ ~ ~ #tinp:ray_pass run return run function tinp:skill/s34/end",
         "scoreboard players operation #own t.tmp = @s t.own",
         "function tinp:skill/own",
         "execute as @e[tag=t.en,tag=!t.s34h,distance=..1.5] at @s run function tinp:skill/s34/hit",
         "function tinp:skill/unown"] +
        [f"particle minecraft:dust{{color:[0.85,0.95,1.0],scale:1.3}} ^{x:.1f} ^{abs(x) * 0.3:.2f} ^ 0 0 0 0 1 force @a" for x in (-1.0, -0.5, 0.0, 0.5, 1.0)] +
        ["particle minecraft:sweep_attack ~ ~ ~ 0 0 0 0 1 force @a",
         "tp @s ^ ^ ^1"]))
    F("skill/s34/hit", """
tag @s add t.s34h
scoreboard players set #d t.tmp 80
function tinp:dmg/apply
particle minecraft:crit ~ ~1 ~ 0.3 0.4 0.3 0.2 10 normal @a
""")
    F("skill/s34/end", """
particle minecraft:sweep_attack ~ ~ ~ 0.3 0.3 0.3 0 3 force @a
tag @e[tag=t.s34h] remove t.s34h
kill @s
""")

    # 35 parry ---------------------------------------------------------------------------------
    F("skill/s35/use", f"""
execute store result score @s t.pry run time query gametime
scoreboard players add @s t.pry 30
particle minecraft:enchanted_hit ~ ~1 ~ 0.4 0.6 0.4 0.2 20 normal @a
playsound minecraft:item.shield.block player @a ~ ~ ~ 1 0.8
{msg("sk.m35", "받아치기 1.5초", "Parry 1.5 s", "gold")}
""")
    # dmg/apply (as the one hit): blocked while the parry lasts (#pry 1), a close attacker takes 6 back
    F("skill/s35/chk", """
execute store result score #gt t.tmp run time query gametime
execute if score #gt t.tmp > @s t.pry run return run scoreboard players set @s t.pry 0
scoreboard players set #pry t.tmp 1
particle minecraft:enchanted_hit ~ ~1.2 ~ 0.3 0.4 0.3 0.3 12 normal @a
playsound minecraft:item.shield.block player @a ~ ~ ~ 1 1.4
execute if score @s t.prc > #gt t.tmp run return 0
scoreboard players operation @s t.prc = #gt t.tmp
scoreboard players add @s t.prc 10
tag @s add t.pryme
execute at @s as @e[tag=t.shooter,tag=!t.pryme,distance=..6,limit=1] at @s run function tinp:skill/s35/counter
tag @s remove t.pryme
""")
    F("skill/s35/counter", """
damage @s 6 tinp:skill by @e[tag=t.pryme,limit=1]
particle minecraft:sweep_attack ~ ~1 ~ 0 0 0 0 1 force @a
playsound minecraft:entity.player.attack.crit player @a ~ ~ ~ 1 1.2
""")
