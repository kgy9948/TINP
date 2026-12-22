"""More skills (2026-12-15, user request): 96 destruction beam, 97 barricade (destructible wall), 31 earthquake,
30 cooldown reset and 98 mystery skill (both one-use, no recharge).

- 96: a 60-block beam from the eyes: 12 HP to every enemy on the line, breaks destructible walls (gimmicks.py) on
  the way, stops at other blocks.
- 97: a 5 x 3 bamboo wall 2.5 blocks ahead, across the look direction, for 30 s (t.wls + t.wl5, 6 HP like map walls).
- 31: ground slam: 7 HP + knock-up to enemies within 7 blocks, breaks walls within 8.5.
- 30 (one use): the OTHER skill slot is fully recharged; then this skill is gone. Needs a second skill (double modes).
- 98 (one use): turns into a random skill (full charges) in the same slot.
One-use skills: 1 charge, recharge 99999 s / 999 kills (never in practice); they remove / replace themselves, so
skill/spend is skipped (#skok 0). They come last in SKILLS so the skill/use dispatch never runs a skill twice.
Skill numbers: 30 and 31 were free (30..35), 96..98 are the last before 99 (t.buy 300+n / 500+n, 599 excluded).
"""

# n, key, ko, en, item model, charges, recharge s, kills, description ko, en
ROWS = [
    (96, "dbeam", "파괴 광선", "Destruction Beam", "blaze_rod", 2, 50, 7,
     "바라보는 곳으로 60칸 광선 · 선 위의 모든 적에게 피해 12 · 파괴 가능한 벽을 바로 부숨",
     "A 60-block beam where you look · 12 damage to every enemy on the line · breaks destructible walls at once"),
    (97, "bwall", "방벽 생성", "Barricade", "bamboo_mosaic", 3, 25, 4,
     "앞에 5×3 파괴 가능한 벽 30초 · 총 3발 · 근접 2번 · 폭발에 부서짐",
     "A 5x3 destructible wall in front of you for 30 s · 3 gun hits, 2 melee hits or any explosion break it"),
    (31, "gquake", "지진파", "Earthquake", "heavy_core", 2, 45, 6,
     "땅을 내리쳐 7칸 안의 적에게 피해 7 · 띄움 · 느려짐 · 8칸 안의 파괴 가능한 벽을 부숨",
     "Slam the ground: 7 damage to enemies within 7 blocks, knock-up, slowness · breaks walls within 8 blocks"),
    (30, "creset", "쿨타임 초기화", "Cooldown Reset", "clock", 1, 99999, 999,
     "1회용 · 충전 안 됨 · 다른 스킬 칸의 스킬을 바로 가득 충전 (스킬 칸이 2개일 때)",
     "One use, never recharges · fully recharges your other skill slot (when you have two skill slots)"),
    (98, "mystery", "미스터리 스킬", "Mystery Skill", "ender_eye", 1, 99999, 999,
     "1회용 · 충전 안 됨 · 쓰면 무작위 스킬 하나로 바뀜 (횟수 가득)",
     "One use, never recharges · turns into a random skill with full charges"),
]
ONE_USE = (30, 98)
ENT_LINES = "execute if entity @s[tag=t.wls] run return run function tinp:skill/s97/ent\n"
OBJECTIVES = [("t.wlh", "dummy"), ("t.wlg", "dummy"), ("t.brv", "dummy"), ("t.brhs", "dummy"), ("t.jpt", "dummy")]


def build(p, skills):
    F = p.fn

    def msg(key, ko, en, color):
        return f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'

    # 96 destruction beam ---------------------------------------------------------------
    F("skill/s96/use", f"""
function tinp:skill/me
scoreboard players set #bs t.tmp 120
playsound minecraft:entity.warden.sonic_boom player @a ~ ~ ~ 2 0.7
playsound minecraft:block.beacon.deactivate player @a ~ ~ ~ 1.5 0.6
execute anchored eyes positioned ^ ^ ^0.6 run function tinp:skill/s96/step
tag @e[tag=t.dbh] remove t.dbh
function tinp:skill/unown
{msg("sk8.m96", "파괴 광선", "Destruction beam", "red")}
""")
    F("skill/s96/step", """
scoreboard players remove #bs t.tmp 1
particle minecraft:dust{color:[1.0,0.2,0.1],scale:2.2} ~ ~ ~ 0.08 0.08 0.08 0 2 force @a
particle minecraft:dust{color:[1.0,0.85,0.4],scale:1.0} ~ ~ ~ 0 0 0 0 1 force @a
execute as @e[tag=t.en,tag=!t.dbh,distance=..1.4] run function tinp:skill/s96/hit
execute if block ~ ~ ~ #tinp:breakable as @e[type=minecraft:marker,tag=t.wl,distance=..2.9,sort=nearest,limit=1] at @s run function tinp:wl/break
execute unless block ~ ~ ~ #tinp:ray_pass run return run function tinp:skill/s96/end
execute if score #bs t.tmp matches 1.. positioned ^ ^ ^0.5 run function tinp:skill/s96/step
""")
    F("skill/s96/hit", """
tag @s add t.dbh
scoreboard players set #d t.tmp 120
function tinp:dmg/apply
particle minecraft:lava ~ ~1 ~ 0.2 0.4 0.2 0 6 normal @a
""")
    F("skill/s96/end", """
particle minecraft:explosion ~ ~ ~ 0 0 0 0 1 force @a
particle minecraft:lava ~ ~ ~ 0.3 0.3 0.3 0 10 normal @a
playsound minecraft:entity.generic.explode block @a ~ ~ ~ 1 1.6
""")

    # 97 barricade ---------------------------------------------------------------------
    # facing mostly along x (yaw -135..-45 = east, 45..135 = west) -> the wall spans z, otherwise it spans x
    F("skill/s97/use", f"""
execute if entity @s[y_rotation=-135..-45] run tag @s add t.wlax
execute if entity @s[y_rotation=45..135] run tag @s add t.wlax
execute rotated ~ 0 positioned ^ ^ ^2.5 align xyz positioned ~0.5 ~1 ~0.5 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.wl","t.wls","t.wl5","t.snew","t.wlnew"]}}
execute if entity @s[tag=t.wlax] run tag @e[type=minecraft:marker,tag=t.wlnew] add t.wlz
execute unless entity @s[tag=t.wlax] run tag @e[type=minecraft:marker,tag=t.wlnew] add t.wlx
tag @s remove t.wlax
function tinp:skill/claim {{life:600}}
execute as @e[type=minecraft:marker,tag=t.wlnew] at @s run function tinp:wl/set
playsound minecraft:block.bamboo_wood.place player @a ~ ~ ~ 1.5 0.8
{msg("sk8.m97", "방벽 30초", "Barricade 30 s", "gold")}
""")
    F("skill/s97/ent", """
execute if score @s t.life matches ..0 run function tinp:wl/remove
""")

    # 31 earthquake --------------------------------------------------------------------
    F("skill/s31/use", f"""
function tinp:skill/me
execute as @e[tag=t.en,distance=..7] run function tinp:skill/s31/hit
execute as @e[type=minecraft:marker,tag=t.wl,distance=..8.5] at @s run function tinp:wl/break
function tinp:skill/unown
particle minecraft:explosion_emitter ~ ~ ~ 0 0 0 0 1 force @a
particle minecraft:block{{block_state:"minecraft:dirt"}} ~ ~0.2 ~ 3.5 0.1 3.5 0 150 force @a
particle minecraft:cloud ~ ~0.2 ~ 3 0.1 3 0.05 40 force @a
playsound minecraft:item.mace.smash_ground_heavy player @a ~ ~ ~ 2 0.6
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 1 0.6
{msg("sk8.m31", "지진파", "Earthquake", "gold")}
""")
    F("skill/s31/hit", """
scoreboard players set #d t.tmp 70
function tinp:dmg/apply
effect give @s minecraft:levitation 1 4 true
effect give @s minecraft:slowness 3 1 true
""")

    # 30 cooldown reset (one use) ---------------------------------------------------------
    # skill/use runs with this slot's scores in t.sk..; the other slot is in t.sk2.. (skill/swap exchanges them)
    F("skill/s30/use", f"""
scoreboard players set #skok t.tmp 0
execute unless score @s t.sk2 matches 1.. run return run {msg("sk8.m30n", "다른 스킬 칸이 비어 있어요 (스킬 칸이 2개일 때 써요)", "Your other skill slot is empty", "gray")}
function tinp:skill/swap
scoreboard players operation @s t.skc = @s t.skx
scoreboard players set @s t.skr 0
scoreboard players set @s t.skk 0
function tinp:skill/item
function tinp:skill/swap
function tinp:skill/oneuse_gone
playsound minecraft:block.respawn_anchor.charge player @a ~ ~ ~ 1 1.4
{msg("sk8.m30", "다른 스킬이 가득 충전됐어요", "Your other skill is fully recharged", "aqua")}
""")
    # a one-use skill removes itself from the slot it was used from (t.sw2 = slot 2)
    F("skill/oneuse_gone", """
execute if entity @s[tag=t.sw2] run clear @s *[minecraft:custom_data~{sq2:1b}]
execute unless entity @s[tag=t.sw2] run clear @s *[minecraft:custom_data~{sq1:1b}]
scoreboard players set @s t.sk 0
scoreboard players set @s t.skc 0
scoreboard players set @s t.skx 0
function tinp:skill/item
""")

    # 98 mystery skill (one use): a random other skill, full charges, same slot -----------------
    pool = [s[0] for s in skills if s[0] not in ONE_USE]
    # a random skill in slot 1 (스탠다드 결투전 start, VS 언데드 shop), 2026-12-15
    F("skill/rand_any", "\n".join(
        [f"execute store result score #ri t.tmp run random value 0..{len(pool) - 1}"] +
        [f"execute if score #ri t.tmp matches {i} run return run function tinp:skill/equip_{n}" for i, n in enumerate(pool)]))
    F("skill/s98/use", "\n".join(
        ["scoreboard players set #skok t.tmp 0",
         f"execute store result score #ri t.tmp run random value 0..{len(pool) - 1}"] +
        [f"execute if score #ri t.tmp matches {i} run function tinp:skill/equip_{n}" for i, n in enumerate(pool)] +
        ["playsound minecraft:entity.illusioner.cast_spell player @a ~ ~ ~ 1 1.2",
         "particle minecraft:witch ~ ~1 ~ 0.4 0.6 0.4 0 20 normal @a",
         msg("sk8.m98", "미스터리 스킬: 새 스킬이 생겼어요!", "Mystery skill: you got a new skill!", "light_purple"),
         "function tinp:skill/manual"]))
