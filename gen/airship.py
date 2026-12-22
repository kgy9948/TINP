"""Shared battle-royale airship + elytra drop, generated into any namespace.

Flow (all functions under <ns>:ship/...):
  ship/start {x,z,r,h}  : players tagged <tag>.ride are held at the start of a random straight route across the
                          square (center x,z, half size r) for 3 s, then ride an item_display seat (with a blimp
                          model riding it too) that flies 1 block per tick at height h.
  Shift (vanilla dismount) jumps; the route end drops everyone. A jumper gets an elytra (if the chest slot is free,
  else slow falling), no fall damage, and loses both on landing.
  Hooks the caller must define: <ns>:ship/done (route finished), <ns>:ship/pre_jump, <ns>:ship/landed (as player).

Facts checked on a 26.3 server (2026-12-13): teleporting a vehicle carries its passengers; an item_display takes
several passengers; a marker summoned in an unloaded chunk can be read through @s in the same command but is not
selectable later (so the route start is computed that way and the seat is only summoned after players arrived).
"""


def build(p, ns, tmp, tag, hollow, cnt):
    """ns: namespace · tmp: dummy objective (fake players) · tag: tag prefix ('t' -> t.ride) · hollow: block tag
    for air-like blocks · cnt: per-player dummy objective (air time)."""
    R, G, SHIP, SEAT = f"{tag}.ride", f"{tag}.glide", f"{tag}.ship", f"{tag}.seat"
    S = f"{ns}:ship"
    p.fn(f"{ns}:ship/start", f"""
execute if score #ship {tmp} matches 1.. run return run tellraw @s {{"text":"비행선이 이미 떠 있어요","color":"red"}}
$data modify storage {S} c set value {{x:$(x),z:$(z),r:$(r),h:$(h)}}
$scoreboard players set #L {tmp} $(r)
scoreboard players operation #o {tmp} = #L {tmp}
scoreboard players set #k {tmp} 9
scoreboard players operation #L {tmp} *= #k {tmp}
scoreboard players set #k {tmp} 10
scoreboard players operation #L {tmp} /= #k {tmp}
scoreboard players set #k {tmp} 4
scoreboard players operation #o {tmp} *= #k {tmp}
scoreboard players set #k {tmp} 10
scoreboard players operation #o {tmp} /= #k {tmp}
execute store result storage {S} c.L int 1 run scoreboard players get #L {tmp}
execute store result storage {S} c.hi int 1 run scoreboard players get #o {tmp}
scoreboard players set #k {tmp} -1
scoreboard players operation #o {tmp} *= #k {tmp}
execute store result storage {S} c.lo int 1 run scoreboard players get #o {tmp}
execute store result storage {S} c.yaw int 1 run random value 0..359
function {ns}:ship/rand with storage {S} c
function {ns}:ship/xyz with storage {S} c
scoreboard players operation #len {tmp} = #L {tmp}
scoreboard players operation #len {tmp} += #L {tmp}
scoreboard players set #ship {tmp} 1
scoreboard players set #bt {tmp} 60
effect give @a[tag={R}] minecraft:resistance 5 4 true
title @a[tag={R}] times 5 50 10
title @a[tag={R}] title {{"text":"✈ 비행선 탑승","color":"aqua","bold":true}}
title @a[tag={R}] subtitle {{"text":"Shift: 뛰어내리기 · 스페이스: 겉날개 활강","color":"gray"}}
""")
    p.fn(f"{ns}:ship/rand", f"$execute store result storage {S} c.off int 1 run random value $(lo)..$(hi)")
    p.fn(f"{ns}:ship/xyz", f"$execute positioned $(x) $(h) $(z) rotated $(yaw) 0 positioned ^$(off) ^ ^-$(L) summon minecraft:marker run function {ns}:ship/read")
    p.fn(f"{ns}:ship/read", f"""
execute store result storage {S} c.sx int 1 run data get entity @s Pos[0]
execute store result storage {S} c.sz int 1 run data get entity @s Pos[2]
kill @s
""")
    p.fn(f"{ns}:ship/tick", f"""
execute if score #ship {tmp} matches 1 run return run function {ns}:ship/board
function {ns}:ship/fly
""")
    p.fn(f"{ns}:ship/board", f"""
function {ns}:ship/hold with storage {S} c
scoreboard players remove #bt {tmp} 1
execute if score #bt {tmp} matches 40 run title @a[tag={R}] actionbar {{"text":"출발까지 2","color":"yellow"}}
execute if score #bt {tmp} matches 20 run title @a[tag={R}] actionbar {{"text":"출발까지 1","color":"yellow"}}
execute if score #bt {tmp} matches ..0 run function {ns}:ship/launch with storage {S} c
""")
    p.fn(f"{ns}:ship/hold", f"$tp @a[tag={R}] $(sx) $(h) $(sz)")
    parts = [("light_gray_wool", (-1.75, 2.6, -5.0), (3.5, 3.0, 10.0)),
             ("white_wool", (-1.25, 3.1, -5.6), (2.5, 2.0, 0.6)),
             ("white_wool", (-1.25, 3.1, 5.0), (2.5, 2.0, 0.6)),
             ("red_wool", (-0.1, 5.6, 3.0), (0.2, 1.6, 2.4)),
             ("red_wool", (-1.9, 3.8, 3.0), (3.8, 0.2, 2.4)),
             ("dark_oak_planks", (-1.2, -0.6, -2.0), (2.4, 0.3, 4.0)),
             ("iron_chain", (-1.1, -0.3, -1.8), (0.15, 2.9, 0.15)),
             ("iron_chain", (0.95, -0.3, -1.8), (0.15, 2.9, 0.15)),
             ("iron_chain", (-1.1, -0.3, 1.8), (0.15, 2.9, 0.15)),
             ("iron_chain", (0.95, -0.3, 1.8), (0.15, 2.9, 0.15))]
    summ = []
    for blk, (tx, ty, tz), (sx, sy, sz) in parts:
        summ.append(f'$summon minecraft:block_display $(sx) $(h) $(sz) {{Tags:["{SHIP}","{tag}.part"],Rotation:[$(yaw)f,0f],'
                    f'teleport_duration:2,block_state:{{id:"minecraft:{blk}"}},transformation:{{left_rotation:[0f,0f,0f,1f],'
                    f'right_rotation:[0f,0f,0f,1f],translation:[{tx}f,{ty}f,{tz}f],scale:[{sx}f,{sy}f,{sz}f]}}}}')
    p.fn(f"{ns}:ship/launch", f"""
$summon minecraft:item_display $(sx) $(h) $(sz) {{Tags:["{SHIP}","{SEAT}"],Rotation:[$(yaw)f,0f],teleport_duration:2}}
{chr(10).join(summ)}
execute as @e[type=minecraft:block_display,tag={tag}.part] run ride @s mount @e[type=minecraft:item_display,tag={SEAT},limit=1]
execute as @a[tag={R}] run ride @s mount @e[type=minecraft:item_display,tag={SEAT},limit=1]
scoreboard players set #ship {tmp} 2
scoreboard players operation #bt {tmp} = #len {tmp}
playsound minecraft:entity.breeze.wind_burst master @a[tag={R}] ~ ~ ~ 1 0.6
title @a[tag={R}] actionbar {{"text":"Shift: 뛰어내리기","color":"aqua","bold":true}}
""")
    p.fn(f"{ns}:ship/fly", f"""
execute as @e[type=minecraft:item_display,tag={SEAT}] at @s run tp @s ^ ^ ^1
execute at @e[type=minecraft:item_display,tag={SEAT},limit=1] run particle minecraft:cloud ^ ^2 ^-6 0.6 0.6 0.6 0.01 2 normal @a
execute as @a[tag={R}] run function {ns}:ship/check
execute unless entity @a[tag={R}] run return run function {ns}:ship/end
scoreboard players remove #bt {tmp} 1
scoreboard players operation #bs {tmp} = #bt {tmp}
scoreboard players set #k {tmp} 20
scoreboard players operation #bs {tmp} /= #k {tmp}
execute store result storage {S} c.left int 1 run scoreboard players get #bs {tmp}
function {ns}:ship/bar with storage {S} c
execute if score #bt {tmp} matches ..0 run function {ns}:ship/end
""")
    p.fn(f"{ns}:ship/bar", f'$title @a[tag={R}] actionbar [{{"text":"Shift: 뛰어내리기","color":"aqua","bold":true}},{{"text":"   자동 낙하까지 $(left)초","color":"gray"}}]')
    p.fn(f"{ns}:ship/check", f"""
scoreboard players set #onv {tmp} 0
execute on vehicle if entity @s[tag={SEAT}] run scoreboard players set #onv {tmp} 1
execute if score #onv {tmp} matches 0 at @s run function {ns}:ship/jump
""")
    p.fn(f"{ns}:ship/end", f"""
execute as @a[tag={R}] run ride @s dismount
execute as @a[tag={R}] at @s run function {ns}:ship/jump
kill @e[tag={SHIP}]
scoreboard players set #ship {tmp} 0
function {ns}:ship/done
""")
    p.fn(f"{ns}:ship/sweep", f"""
execute if score #ship {tmp} matches 1.. run return 0
execute if entity @e[tag={SHIP},limit=1] run kill @e[tag={SHIP}]
""")
    p.fn(f"{ns}:ship/stop", f"""
execute as @a[tag={R}] run ride @s dismount
tag @a remove {R}
kill @e[tag={SHIP}]
scoreboard players set #ship {tmp} 0
""")
    p.fn(f"{ns}:ship/jump", f"""
tag @s remove {R}
tag @s add {G}
function {ns}:ship/pre_jump
execute unless items entity @s armor.chest * run item replace entity @s armor.chest with minecraft:elytra[minecraft:unbreakable={{}},minecraft:custom_data={{tdrop:1b}},minecraft:enchantment_glint_override=true]
execute unless items entity @s armor.chest minecraft:elytra[minecraft:custom_data~{{tdrop:1b}}] run effect give @s minecraft:slow_falling 60 0 true
attribute @s minecraft:fall_damage_multiplier modifier remove {ns}:drop
attribute @s minecraft:fall_damage_multiplier modifier add {ns}:drop -1 add_multiplied_total
tp @s ~ ~-2 ~
scoreboard players set @s {cnt} 0
playsound minecraft:entity.phantom.flap master @s ~ ~ ~ 1 1
title @s actionbar {{"text":"스페이스를 눌러 겉날개를 펼치세요","color":"yellow","bold":true}}
""")
    # landing: on something solid (or water), after at least 1 s in the air
    p.fn(f"{ns}:ship/glide", f"""
scoreboard players add @s {cnt} 1
execute if score @s {cnt} matches ..20 run return 0
execute if block ~ ~-0.3 ~ #{hollow} run return 0
tag @s remove {G}
execute if items entity @s armor.chest minecraft:elytra[minecraft:custom_data~{{tdrop:1b}}] run item replace entity @s armor.chest with minecraft:air
effect clear @s minecraft:slow_falling
attribute @s minecraft:fall_damage_multiplier modifier remove {ns}:drop
scoreboard players reset @s {cnt}
function {ns}:ship/landed
title @s actionbar {{"text":"착지!","color":"green","bold":true}}
""")
    # called on death / reset
    p.fn(f"{ns}:ship/clear", f"""
tag @s remove {R}
tag @s remove {G}
execute if items entity @s armor.chest minecraft:elytra[minecraft:custom_data~{{tdrop:1b}}] run item replace entity @s armor.chest with minecraft:air
attribute @s minecraft:fall_damage_multiplier modifier remove {ns}:drop
""")
