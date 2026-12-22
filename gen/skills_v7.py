"""More skills (2026-12-15, user request): effect skills 91-95. The new skill weapons 87-90 are in skill_weapons.py.

91 rally banner (heal zone for the user and teammates), 92 stasis field (enemies inside cannot move or shoot),
93 shadow strike (teleport behind the nearest enemy), 94 second wind (heal, more when low), 95 hunter's mark
(the nearest enemy glows and takes 30% more gun / skill damage for 10 s: dmg/apply -> skill/s95/amp, t.mkt = game
time the mark ends).
Skill entities (markers with t.ske) tick in skill/ent: ENT_LINES are added there by dp_skills.
"""

# n, key, ko, en, item model, charges, recharge s, kills, description ko, en
ROWS = [
    (91, "rally", "응원 깃발", "Rally Banner", "white_banner", 2, 50, 7,
     "발밑에 깃발 12초 · 반경 6칸 안의 나와 같은 팀은 1초마다 재생 II · 저항",
     "A banner at your feet for 12 s · you and teammates within 6 blocks get Regeneration II and Resistance"),
    (92, "stasis", "정지장", "Stasis Field", "end_crystal", 2, 55, 8,
     "바라보는 곳에 4초 정지장 · 반경 3.5칸 안의 적은 거의 못 움직이고 총을 못 쏨",
     "A stasis field where you look for 4 s · enemies within 3.5 blocks can barely move and cannot shoot"),
    (93, "shadow", "그림자 습격", "Shadow Strike", "echo_shard", 3, 30, 5,
     "16칸 안의 가장 가까운 적 바로 뒤로 순간 이동 (그 적을 바라봄) · 2초 신속 II",
     "Teleport right behind the nearest enemy within 16 blocks, facing them · Speed II for 2 s"),
    (94, "secondwind", "재기", "Second Wind", "totem_of_undying", 2, 45, 6,
     "바로 회복 · 체력이 4칸 이하면 크게 회복 + 재생 + 흡수 · 기절·화상·느려짐 해제",
     "Heal at once · at 4 hearts or less a big heal + regeneration + absorption · clears stun, burn and slowness"),
    (95, "hunter", "사냥꾼의 표식", "Hunter's Mark", "spectral_arrow", 2, 40, 6,
     "30칸 안의 가장 가까운 적에게 10초 표식 · 발광 · 느려짐 · 표식 동안 받는 총·스킬 피해 +30%",
     "Mark the nearest enemy within 30 blocks for 10 s · glowing · slowed · takes 30% more gun and skill damage"),
]
ENT_LINES = ("execute if entity @s[tag=t.s91] run return run function tinp:skill/s91/ent\n"
             "execute if entity @s[tag=t.s92] run return run function tinp:skill/s92/ent\n")
OBJECTIVES = [("t.mkt", "dummy")]


def build(p):
    F = p.fn

    def msg(key, ko, en, color):
        return f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'

    # 91 rally banner
    F("skill/s91/use", f"""
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s91","t.snew"]}}
function tinp:skill/claim {{life:240}}
scoreboard players operation @e[type=minecraft:marker,tag=t.s91,scores={{t.life=240}}] t.team = @s t.team
summon minecraft:item_display ~ ~1.2 ~ {{Tags:["t.ske","t.s91v","t.snew"],item:{{id:"minecraft:lime_banner",count:1}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.6f,1.6f,1.6f]}}}}
function tinp:skill/claim {{life:240}}
playsound minecraft:item.goat_horn.sound.1 player @a ~ ~ ~ 1.5 1.3
{msg("sk.m91", "응원 깃발 12초", "Rally banner 12 s", "green")}
""")
    F("skill/s91/ent", """
execute if score @s t.life matches ..0 run return run kill @s
execute if score #t20 t.sys matches 0 run particle minecraft:happy_villager ~ ~0.3 ~ 3 0.2 3 0 30 normal @a
execute unless score #t20 t.sys matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
scoreboard players operation #tm t.tmp = @s t.team
execute as @a[distance=..6,gamemode=!spectator] run function tinp:skill/s91/ally
""")
    F("skill/s91/ally", """
execute if score @s t.pid = #own t.tmp run return run function tinp:skill/s91/buff
execute if score #tm t.tmp matches 1.. if score @s t.team = #tm t.tmp run function tinp:skill/s91/buff
""")
    F("skill/s91/buff", """
effect give @s minecraft:regeneration 2 1 true
effect give @s minecraft:resistance 2 0 true
""")
    # 92 stasis field
    F("skill/s92/use", f"""
function tinp:skill/at_look {{tag:"t.s92",life:80}}
playsound minecraft:block.beacon.activate player @a ~ ~ ~ 1 1.8
{msg("sk.m92", "정지장 4초", "Stasis field 4 s", "aqua")}
""")
    F("skill/s92/ent", """
execute if score @s t.life matches ..0 run return run kill @s
particle minecraft:reverse_portal ~ ~1 ~ 2 0.8 2 0 10 force @a
particle minecraft:dust{color:[0.4,0.9,1.0],scale:1.5} ~ ~0.2 ~ 2.5 0 2.5 0 6 force @a
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute as @e[tag=t.en,distance=..3.5] run function tinp:skill/s92/hold
function tinp:skill/unown
""")
    F("skill/s92/hold", """
effect give @s minecraft:slowness 1 6 true
execute unless score @s t.jam matches 5.. run scoreboard players set @s t.jam 5
""")
    # 93 shadow strike
    F("skill/s93/use", f"""
function tinp:skill/me
scoreboard players set #sh t.tmp 0
execute as @e[tag=t.en,distance=..16,sort=nearest,limit=1] at @s rotated ~ 0 positioned ^ ^ ^-1.5 if block ~ ~ ~ #minecraft:air if block ~ ~1 ~ #minecraft:air run function tinp:skill/s93/go
function tinp:skill/unown
execute if score #sh t.tmp matches 0 run scoreboard players set #skok t.tmp 0
execute if score #sh t.tmp matches 0 run return run {msg("sk.m93n", "16칸 안에 뒤로 갈 수 있는 적이 없어요", "No enemy within 16 blocks to get behind", "gray")}
effect give @s minecraft:speed 2 1 true
playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 0.6
""")
    F("skill/s93/go", """
particle minecraft:large_smoke ~ ~1 ~ 0.3 0.6 0.3 0.02 20 normal @a
tp @a[tag=t.shooter,limit=1] ~ ~ ~ facing entity @s eyes
scoreboard players set #sh t.tmp 1
""")
    # 94 second wind
    F("skill/s94/use", f"""
execute store result score #hp t.tmp run data get entity @s Health
execute if score #hp t.tmp matches ..8 run function tinp:skill/s94/big
execute if score #hp t.tmp matches 9.. run effect give @s minecraft:instant_health 1 0 true
execute if score #hp t.tmp matches 9.. run effect give @s minecraft:regeneration 3 0 true
scoreboard players set @s t.stun 0
scoreboard players set @s t.burn 0
effect clear @s minecraft:slowness
effect clear @s minecraft:poison
effect clear @s minecraft:wither
effect clear @s minecraft:darkness
effect clear @s minecraft:blindness
particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.3 30 normal @a
playsound minecraft:item.totem.use player @a ~ ~ ~ 0.6 1.4
{msg("sk.m94", "재기!", "Second wind!", "gold")}
""")
    F("skill/s94/big", """
effect give @s minecraft:instant_health 1 1 true
effect give @s minecraft:regeneration 5 1 true
effect give @s minecraft:absorption 10 1 true
""")
    # 95 hunter's mark
    F("skill/s95/use", f"""
function tinp:skill/me
scoreboard players set #sh t.tmp 0
execute store result score #now t.tmp run time query gametime
execute as @e[tag=t.en,distance=..30,sort=nearest,limit=1] at @s run function tinp:skill/s95/mark
function tinp:skill/unown
execute if score #sh t.tmp matches 0 run scoreboard players set #skok t.tmp 0
execute if score #sh t.tmp matches 0 run return run {msg("sk.m95n", "30칸 안에 적이 없어요", "No enemy within 30 blocks", "gray")}
playsound minecraft:entity.arrow.hit_player player @s ~ ~ ~ 1 0.6
{msg("sk.m95", "표식! 10초 동안 받는 피해 +30%", "Marked! +30% damage taken for 10 s", "red")}
""")
    F("skill/s95/mark", """
scoreboard players set #sh t.tmp 1
scoreboard players operation @s t.mkt = #now t.tmp
scoreboard players add @s t.mkt 200
effect give @s minecraft:glowing 10 0 true
effect give @s minecraft:slowness 4 0 true
particle minecraft:crit ~ ~2.2 ~ 0.2 0.2 0.2 0.2 20 normal @a
""")
    # called from dmg/apply on the victim (@s) while #d holds the damage
    F("skill/s95/amp", """
execute store result score #now t.tmp run time query gametime
execute unless score @s t.mkt > #now t.tmp run return run scoreboard players reset @s t.mkt
scoreboard players set #k13 t.tmp 13
scoreboard players operation #d t.tmp *= #k13 t.tmp
scoreboard players operation #d t.tmp /= #10 t.c
particle minecraft:crit ~ ~1.5 ~ 0.2 0.3 0.2 0.1 4 normal @a
""")
