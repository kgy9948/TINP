"""Conquest pack (TINP_Conquest_datapack, needs There Is No Player). Added 2026-12-15 (user request).

Red vs blue on a random medium or small map. Every map has its own three capture points A / B / C (map data
cur.caps, chosen per map by maps.pick_caps along the axis the teams face each other on).
- cq:start {kind:1|2}: stops other games, builds a random medium (1) or small (2) map (tinp:arena/go, #maprand).
- Standing on a point (radius 4.5) moves its progress (cq.pr, -100 blue .. 100 red) by #rate per player (more of
  one team than the other; equal = contested) every 5 ticks. At 100 / -100 the team owns it, at 0 it is neutral again.
- Every second each team scores 1 per point it owns. First to #goal (default 200) wins; when the time (#gmin
  minutes, default 10) runs out the higher score wins.
- Team kits (TINP #kitmode 2, kit menu), no skills. Death: TINP respawns the player, then this pack moves them to
  their team's side (map pool t = red, ct = blue) with their kit and 2 s spawn protection.
Teams: vanilla cq_red / cq_blue (friendly fire off) and TINP t.team 1 / 2 (bullets and explosions skip teammates).
States #st cq.tmp: 0 off, 1 building the map, 2 running, 3 ended.
KO conquest (cq:start_ko {kind}, #ko cq.tmp 1, 2026-12-15 user request): everyone spawns with one random melee
weapon only. Taking a point gives the capturing team's player nearest to it a random pistol (slot 2); it is gone
after death (the respawn kit clears the inventory; keep_inventory means nothing drops).
"""
from extra import _base, _help, _panel, mode_desc, desc_prep
from weapons import WEAPONS

PACKS = {"cq": ("TINP_Conquest_datapack.zip", "TINP 점령전", "/function cq:help")}
MELEE = [w.id for w in WEAPONS if w.cls == "melee"]
PISTOL = [w.id for w in WEAPONS if w.cls == "pistol"]
COL = {0: ("white", "[1.0,1.0,1.0]"), 1: ("red", "[1.0,0.2,0.2]"), 2: ("blue", "[0.3,0.5,1.0]")}


def cq(p):
    _base(p, "cq", *PACKS["cq"][1:])
    p.fn("cq:sys/load", """
scoreboard objectives add cq.tmp dummy
scoreboard objectives add t.sys dummy
scoreboard objectives add cq.pk trigger
scoreboard objectives add cq.dt minecraft.custom:minecraft.damage_taken
scoreboard objectives add cq.reg dummy
scoreboard players set #2 cq.tmp 2
scoreboard objectives add inf.tmp dummy
scoreboard objectives add cq.dc deathCount
scoreboard objectives add cq.pr dummy
scoreboard objectives add cq.own dummy
scoreboard objectives add cq.id dummy
scoreboard players set #20 cq.tmp 20
scoreboard players set #1200 cq.tmp 1200
scoreboard players set #5 cq.tmp 5
scoreboard players set #-1 cq.tmp -1
team add cq_red {"text":"레드","color":"red"}
team modify cq_red color red
team modify cq_red friendlyFire false
team add cq_blue {"text":"블루","color":"blue"}
team modify cq_blue color blue
team modify cq_blue friendlyFire false
execute unless score #init cq.tmp matches 1 run function cq:sys/first
""")
    p.fn("cq:sys/first", """
scoreboard players set #init cq.tmp 1
scoreboard players set #st cq.tmp 0
scoreboard players set #goal cq.tmp 200
scoreboard players set #gmin cq.tmp 10
scoreboard players set #rate cq.tmp 4
scoreboard players set #ko cq.tmp 0
scoreboard players set #kon cq.tmp 0
""")
    p.fn("cq:sys/call", "$function $(f)")
    p.fn("cq:sys/ping", "return 1")
    p.fn("cq:sys/tick", """
# site waypoints only while a conquest runs (2026-12-15 user report: A / B / C stayed on the locator bar in other
# modes - stands left in chunks that were unloaded when the game ended come back with the chunk)
execute unless score #st cq.tmp matches 1..2 run kill @e[type=minecraft:armor_stand,tag=cq.wp]
execute if score #st cq.tmp matches 1 run function cq:sys/t_build
execute if score #st cq.tmp matches 2 run function cq:sys/t_run
""")

    # ------------------------------------------------------------ start / map
    p.fn("cq:start", """
scoreboard players set #kon cq.tmp 0
$function cq:sys/start {kind:$(kind)}
""")
    # KO conquest: melee only, capture rewards a pistol
    p.fn("cq:start_ko", """
scoreboard players set #kon cq.tmp 1
$function cq:sys/start {kind:$(kind)}
""")
    p.fn("cq:sys/start", """
execute unless data storage tinp:map cur run return run tellraw @s {"text":"There Is No Player 데이터팩이 필요해요","color":"red"}
scoreboard players set #in cq.tmp 0
$scoreboard players set #in cq.tmp $(kind)
execute unless score #in cq.tmp matches 1..4 run return run tellraw @s {"text":"kind는 1(중형 맵) · 2(소형 맵) · 4(대형 맵)이에요","color":"red"}
execute if score #in cq.tmp matches 3 run return run tellraw @s {"text":"kind는 1(중형 맵) · 2(소형 맵) · 4(대형 맵)이에요","color":"red"}
scoreboard players operation #kind cq.tmp = #in cq.tmp
function cq:sys/call {f:"mode:sys/reset_all"}
function cq:sys/call {f:"bomb:stop"}
execute if score #st inf.tmp matches 1..4 run function cq:sys/call {f:"inf:sys/halt"}
function cq:sys/halt
scoreboard players operation #ko cq.tmp = #kon cq.tmp
function cq:sys/flags_on
function cq:sys/call {f:"mode:lobby"}
# odd number of players (2026-12-15 user request): pick red / blue / spectate while the map is built
execute store result score #np cq.tmp if entity @a
scoreboard players operation #odd cq.tmp = #np cq.tmp
scoreboard players operation #odd cq.tmp %= #2 cq.tmp
execute if score #odd cq.tmp matches 1 run function cq:sys/pick_open
scoreboard players set #st cq.tmp 1
scoreboard players operation #maprand t.sys = #kind cq.tmp
function tinp:arena/go
scoreboard players set #maprand t.sys 0
title @a times 5 60 10
execute if score #ko cq.tmp matches 0 run title @a title {"text":"🚩 점령전","color":"gold","bold":true}
execute if score #ko cq.tmp matches 1 run title @a title {"text":"🔪 근접 점령전","color":"gold","bold":true}
title @a subtitle {"text":"맵을 짓는 중 · 잠시 기다려 주세요","color":"gray"}
""")
    # TINP: team kits (kit menu), no skills, no weapons / supplies from the menu
    p.fn("cq:sys/flags_on", """
scoreboard players set #skfix t.sys 1
scoreboard players set #skon t.sys 0
scoreboard players set #dblc t.sys 0
scoreboard players set #sklock t.sys 0
scoreboard players set #kitmode t.sys 2
# KO: the pack gives the gear (#kitmode 4 = no kit menu, no weapons / supplies from the TINP menu)
execute if score #ko cq.tmp matches 1 run scoreboard players set #kitmode t.sys 4
scoreboard players set #skpvp t.sys 0
function tinp:skill/double {on:0}
""")
    p.json("data/cq/dialog/teampick.json", {"type": "minecraft:multi_action", "title": {"text": "팀 고르기", "color": "gold", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": "인원이 홀수라 직접 팀을 골라요 · 관전을 고르면 게임을 지켜봐요 · 고르지 않으면 시작할 때 사람이 적은 팀으로 들어가요", "color": "gray"}}],
        "columns": 3, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [{"label": {"text": l, "color": c}, "width": 100, "action": {"type": "minecraft:run_command", "command": f"/trigger cq.pk set {v}"}}
                    for l, c, v in (("🟥 레드 팀", "red", 1), ("🟦 블루 팀", "blue", 2), ("👁 관전", "gray", 3))]})
    p.fn("cq:sys/pick_open", """
scoreboard players enable @a cq.pk
dialog show @a cq:teampick
tellraw @a {"text":"👥 인원이 홀수예요 · 레드 / 블루 팀을 고르거나 관전하세요 (고르지 않으면 사람이 적은 팀으로)","color":"gold"}
""")
    p.fn("cq:sys/pick", """
scoreboard players operation #pk cq.tmp = @s cq.pk
scoreboard players set @s cq.pk 0
scoreboard players enable @s cq.pk
function cq:sys/reset_me
execute if score #pk cq.tmp matches 1 run tag @s add cq.in
execute if score #pk cq.tmp matches 1 run return run function cq:sys/join_red
execute if score #pk cq.tmp matches 2 run tag @s add cq.in
execute if score #pk cq.tmp matches 2 run return run function cq:sys/join_blue
tag @s add cq.spec
tellraw @s {"text":"👁 관전으로 들어가요","color":"gray"}
""")
    p.fn("cq:sys/spec_go", """
tag @s remove md.lobby
gamemode spectator @s
function tinp:map/tp {l:"ffa"}
""")
    p.fn("cq:sys/t_build", """
execute as @a[scores={cq.pk=1..}] run function cq:sys/pick
execute if score #pend t.sys matches 1 run return 0
execute unless score #mapready t.sys matches 1 run return 0
function cq:sys/go
""")
    # mode description in chat when the game starts (2026-12-15 user request)
    W = ("승리 조건", "점령 후 목표 점수 도달")
    mode_desc(p, "cq:sys/desc_n", "점령전", None, W, ["점령지를 확보하고 목표 점수에 도달하세요."])
    mode_desc(p, "cq:sys/desc_kq", "근접 점령전", "TINP v4 KO", W, ["점령지를 확보하고 목표 점수에 도달하세요.", "점령지 확보시 무작위 보조 무기를 획득합니다."])
    mode_desc(p, "cq:sys/desc_km", "근접 점령전", "TINP v4 KO", W, ["점령지 확보시 무작위 보조 무기를 획득합니다."])
    p.fn("cq:sys/desc", desc_prep("cq:tmp") + """
execute if score #ko cq.tmp matches 0 run return run function cq:sys/desc_n with storage cq:tmp ds
execute if data storage tinp:map cur{kind:"q"} run return run function cq:sys/desc_kq with storage cq:tmp ds
function cq:sys/desc_km with storage cq:tmp ds
""")
    p.fn("cq:sys/go", """
function cq:sys/desc
scoreboard players set #st cq.tmp 2
function cq:sys/flags_on
kill @e[tag=cq.e]
scoreboard players set #sr cq.tmp 0
scoreboard players set #sb cq.tmp 0
scoreboard players set #clk cq.tmp 0
data remove storage cq:tmp caps
data modify storage cq:tmp caps set from storage tinp:map cur.caps
execute unless data storage cq:tmp caps[2] run function cq:sys/caps_ffa
data modify storage cq:tmp caps[0].i set value 0
data modify storage cq:tmp caps[1].i set value 1
data modify storage cq:tmp caps[2].i set value 2
function cq:sys/point with storage cq:tmp caps[0]
function cq:sys/point with storage cq:tmp caps[1]
function cq:sys/point with storage cq:tmp caps[2]
execute as @a[sort=random,tag=!cq.in,tag=!cq.spec] run function cq:sys/assign
execute as @a[tag=cq.spec] run function cq:sys/spec_go
function tinp:arena/new_game
execute as @a[tag=cq.in] run function cq:sys/spawn
scoreboard players operation #tl cq.tmp = #gmin cq.tmp
scoreboard players operation #tl cq.tmp *= #1200 cq.tmp
bossbar remove cq:bar
bossbar add cq:bar {"text":"점령전"}
bossbar set cq:bar color yellow
bossbar set cq:bar players @a
execute store result bossbar cq:bar max run scoreboard players get #tl cq.tmp
# 2026-12-16 (user request): 5 s countdown before the game starts (everyone held still, nothing ticks)
scoreboard players set #cct cq.tmp 100
execute as @a[tag=cq.in] run function cq:sys/frz_on
title @a times 0 25 5
""")
    p.fn("cq:sys/go_title", """
title @a times 5 60 10
title @a title {"text":"🚩 점령 시작!","color":"gold","bold":true}
execute if score #ko cq.tmp matches 0 run title @a subtitle [{"text":"A · B · C 지점을 점령하세요 · 먼저 ","color":"gray"},{"score":{"name":"#goal","objective":"cq.tmp"},"color":"yellow"},{"text":"점","color":"gray"}]
execute if score #ko cq.tmp matches 1 run title @a subtitle {"text":"근접 무기만 · 지점을 점령하면 가장 가까운 팀원에게 권총","color":"gray"}
execute if score #ko cq.tmp matches 1 run tellraw @a {"text":"🔪 근접 점령전 · 근접 무기로 시작 · 지점을 점령하면 그 지점에 가장 가까운 우리 팀원이 무작위 권총을 받아요 (죽으면 사라짐)","color":"gold"}
""")
    p.fn("cq:sys/cd", """
scoreboard players remove #cct cq.tmp 1
scoreboard players set @a[tag=cq.in] t.prot 3
execute if score #cct cq.tmp matches 99 run title @a subtitle {"text":"게임 시작까지","color":"gray"}
execute if score #cct cq.tmp matches 99 run title @a title {"text":"5","color":"yellow","bold":true}
execute if score #cct cq.tmp matches 80 run title @a title {"text":"4","color":"yellow","bold":true}
execute if score #cct cq.tmp matches 60 run title @a title {"text":"3","color":"gold","bold":true}
execute if score #cct cq.tmp matches 40 run title @a title {"text":"2","color":"gold","bold":true}
execute if score #cct cq.tmp matches 20 run title @a title {"text":"1","color":"red","bold":true}
execute if score #cct cq.tmp matches ..0 run function cq:sys/cd_end
""")
    p.fn("cq:sys/cd_end", """
scoreboard players set #cct cq.tmp 0
execute as @a run function cq:sys/frz_off
function cq:sys/go_title
""")
    p.fn("cq:sys/frz_on", """
attribute @s minecraft:movement_speed modifier remove cq:hold
attribute @s minecraft:movement_speed modifier add cq:hold -1 add_multiplied_total
attribute @s minecraft:jump_strength modifier remove cq:hold
attribute @s minecraft:jump_strength modifier add cq:hold -1 add_multiplied_total
""")
    p.fn("cq:sys/frz_off", """
attribute @s minecraft:movement_speed modifier remove cq:hold
attribute @s minecraft:jump_strength modifier remove cq:hold
""")
    # a map without capture points (an older map build): three FFA spawn points
    p.fn("cq:sys/caps_ffa", """
data modify storage cq:tmp caps set value []
data modify storage cq:tmp caps append from storage tinp:map cur.ffa[0]
data modify storage cq:tmp caps append from storage tinp:map cur.ffa[1]
data modify storage cq:tmp caps append from storage tinp:map cur.ffa[-1]
data modify storage cq:tmp caps[0].n set value "A"
data modify storage cq:tmp caps[1].n set value "B"
data modify storage cq:tmp caps[2].n set value "C"
""")
    p.fn("cq:sys/point", """
$summon minecraft:marker $(x) $(y) $(z) {Tags:["cq.e","cq.pt","cq.new"],data:{n:"$(n)"}}
$execute positioned $(x) $(y) $(z) run summon minecraft:text_display ~ ~3.2 ~ {Tags:["cq.e","cq.lab","cq.new"],billboard:"center",background:0,shadow:1b,brightness:{sky:15,block:15},text:{text:"$(n)",color:"white",bold:true},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[2.5f,2.5f,2.5f]}}
$execute positioned $(x) $(y) $(z) run summon minecraft:block_display ~ ~ ~ {Tags:["cq.e","cq.pole","cq.new"],block_state:{id:"minecraft:white_concrete"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.1f,0f,-0.1f],scale:[0.2f,2.6f,0.2f]}}
$execute if score #wpv t.sys matches 1 positioned $(x) $(y) $(z) run summon minecraft:armor_stand ~ ~1 ~ {Tags:["cq.e","cq.wp","cq.new"],Invisible:1b,Marker:1b,NoGravity:1b,Invulnerable:1b,Silent:1b}
attribute @e[type=minecraft:armor_stand,tag=cq.new,limit=1] minecraft:waypoint_transmit_range base set 100000
$execute if entity @e[type=minecraft:armor_stand,tag=cq.new,limit=1] run waypoint modify @e[type=minecraft:armor_stand,tag=cq.new,limit=1] style set tinp:site_$(i)
execute if entity @e[type=minecraft:armor_stand,tag=cq.new,limit=1] run waypoint modify @e[type=minecraft:armor_stand,tag=cq.new,limit=1] color white
$scoreboard players set @e[tag=cq.new] cq.id $(i)
scoreboard players set @e[tag=cq.new] cq.pr 0
scoreboard players set @e[tag=cq.new] cq.own 0
tag @e[tag=cq.new] remove cq.new
""")
    p.fn("cq:sys/assign", """
function cq:sys/reset_me
tag @s add cq.in
scoreboard players set @s cq.dc 0
execute store result score #r cq.tmp if entity @a[team=cq_red]
execute store result score #b cq.tmp if entity @a[team=cq_blue]
execute if score #r cq.tmp <= #b cq.tmp run return run function cq:sys/join_red
function cq:sys/join_blue
""")
    p.fn("cq:sys/join_red", """
team join cq_red @s
scoreboard players set @s t.team 1
""")
    p.fn("cq:sys/join_blue", """
team join cq_blue @s
scoreboard players set @s t.team 2
""")
    # to the team's side of the map: red = map pool t, blue = map pool ct
    p.fn("cq:sys/spawn", """
tag @s remove md.lobby
tag @s remove md.inr
gamemode adventure @s
function tinp:arena/spawn
execute if entity @s[team=cq_red] run function tinp:map/pool {l:"t"}
execute if entity @s[team=cq_red] run function tinp:map/tp_pool
execute if entity @s[team=cq_blue] run function tinp:map/pool {l:"ct"}
execute if entity @s[team=cq_blue] run function tinp:map/tp_pool
function tinp:arena/kit
execute if score #ko cq.tmp matches 1 run function cq:sys/ko_kit
scoreboard players set @s t.prot 40
""")
    # KO: one random melee weapon + the menu (the pistol from a capture is gone: clear)
    p.fn("cq:sys/ko_kit", "\n".join(
        ["clear @s", f"execute store result score #r cq.tmp run random value 0..{len(MELEE) - 1}"] +
        [f"execute if score #r cq.tmp matches {i} run function tinp:give/w{w}" for i, w in enumerate(MELEE)] +
        ["function tinp:arena/give_menu", "function tinp:give/refill_all"]))
    # KO capture reward: a random pistol in slot 2 (give/w replaces the slot, so a second capture swaps it)
    p.fn("cq:sys/ko_give", "\n".join(
        [f"execute store result score #r cq.tmp run random value 0..{len(PISTOL) - 1}"] +
        [f"execute if score #r cq.tmp matches {i} run function tinp:give/w{w}" for i, w in enumerate(PISTOL)] +
        ["function tinp:give/refill_all",
         'tellraw @a [{"text":"🔫 ","color":"gold"},{"selector":"@s"},{"text":" 님이 점령 보상으로 권총을 받았어요 (죽으면 사라짐)","color":"gray"}]',
         "playsound minecraft:item.armor.equip_iron master @s ~ ~ ~ 1 1.2"]))

    # ------------------------------------------------------------ running
    p.fn("cq:sys/t_run", """
execute if score #cct cq.tmp matches 1.. run return run function cq:sys/cd
scoreboard players add #clk cq.tmp 1
execute as @a[tag=cq.in,scores={cq.dc=1..}] run function cq:sys/died
execute as @a[tag=cq.rek,tag=!t.rsp] run function cq:sys/rek_chk
execute as @a[tag=!cq.in,tag=!cq.spec] run function cq:sys/late
execute as @a[tag=cq.in,tag=md.lobby] run function cq:sys/spawn
# natural recovery (2026-12-15 user request): 5 s without damage -> regeneration II until hit again
execute as @a[tag=cq.in,scores={cq.dt=1..}] run function cq:sys/regen_hit
scoreboard players add @a[tag=cq.in,gamemode=!spectator] cq.reg 1
execute as @a[tag=cq.in,gamemode=!spectator,tag=!cq.rg,scores={cq.reg=100..}] run function cq:sys/regen_on
scoreboard players operation #c20 cq.tmp = #clk cq.tmp
scoreboard players operation #c20 cq.tmp %= #20 cq.tmp
scoreboard players operation #c5 cq.tmp = #clk cq.tmp
scoreboard players operation #c5 cq.tmp %= #5 cq.tmp
execute if score #c5 cq.tmp matches 0 as @e[type=minecraft:marker,tag=cq.pt] at @s run function cq:sys/pt_tick
scoreboard players remove #tl cq.tmp 1
execute store result bossbar cq:bar value run scoreboard players get #tl cq.tmp
execute if score #c20 cq.tmp matches 0 run function cq:sys/second
""")
    p.fn("cq:sys/regen_hit", """
scoreboard players set @s cq.dt 0
scoreboard players set @s cq.reg 0
execute if entity @s[tag=cq.rg] run function cq:sys/regen_off
""")
    p.fn("cq:sys/regen_on", """
tag @s add cq.rg
effect give @s minecraft:regeneration infinite 1 true
title @s actionbar {"text":"✚ 회복 중","color":"green"}
""")
    p.fn("cq:sys/regen_off", """
tag @s remove cq.rg
effect clear @s minecraft:regeneration
""")
    p.fn("cq:sys/died", """
scoreboard players set @s cq.dc 0
tag @s add cq.rek
""")
    # TINP has respawned the player (t.rsp gone, health > 0): move to the team's side
    p.fn("cq:sys/rek_chk", """
execute store result score #hp cq.tmp run data get entity @s Health
execute if score #hp cq.tmp matches ..0 run return 0
tag @s remove cq.rek
function cq:sys/spawn
""")
    p.fn("cq:sys/late", """
function cq:sys/assign
function cq:sys/spawn
tellraw @a [{"selector":"@s"},{"text":" 님이 점령전에 들어왔어요","color":"gray"}]
""")
    # one capture point (every 5 ticks)
    p.fn("cq:sys/pt_tick", """
execute store result score #nr cq.tmp if entity @a[team=cq_red,distance=..4.5,gamemode=!spectator]
execute store result score #nb cq.tmp if entity @a[team=cq_blue,distance=..4.5,gamemode=!spectator]
scoreboard players operation #dl cq.tmp = #nr cq.tmp
scoreboard players operation #dl cq.tmp -= #nb cq.tmp
execute if score #dl cq.tmp matches 4.. run scoreboard players set #dl cq.tmp 3
execute if score #dl cq.tmp matches ..-4 run scoreboard players set #dl cq.tmp -3
scoreboard players operation #dl cq.tmp *= #rate cq.tmp
scoreboard players operation @s cq.pr += #dl cq.tmp
execute if score @s cq.pr matches 101.. run scoreboard players set @s cq.pr 100
execute if score @s cq.pr matches ..-101 run scoreboard players set @s cq.pr -100
execute if score @s cq.pr matches 100 unless score @s cq.own matches 1 run function cq:sys/take {t:1,team:"레드",c:"red",tn:"cq_red"}
execute if score @s cq.pr matches -100 unless score @s cq.own matches 2 run function cq:sys/take {t:2,team:"블루",c:"blue",tn:"cq_blue"}
execute if score @s cq.own matches 1 if score @s cq.pr matches ..0 run function cq:sys/lost
execute if score @s cq.own matches 2 if score @s cq.pr matches 0.. run function cq:sys/lost
execute if score #c20 cq.tmp matches 0 run function cq:sys/ring
execute if score #c20 cq.tmp matches 10 run function cq:sys/ring
function cq:sys/label
""")
    p.fn("cq:sys/take", """
$scoreboard players set @s cq.own $(t)
scoreboard players operation #pid cq.tmp = @s cq.id
$execute as @e[type=minecraft:armor_stand,tag=cq.wp] if score @s cq.id = #pid cq.tmp run waypoint modify @s color $(c)
data modify storage cq:tmp tk.n set from entity @s data.n
$data modify storage cq:tmp tk.team set value "$(team)"
$data modify storage cq:tmp tk.c set value "$(c)"
function cq:sys/take_m with storage cq:tmp tk
playsound minecraft:block.beacon.power_select master @a ~ ~ ~ 3 1.4
$execute if score #ko cq.tmp matches 1 as @a[team=$(tn),gamemode=!spectator,sort=nearest,limit=1] run function cq:sys/ko_give
""")
    p.fn("cq:sys/take_m", '$tellraw @a [{"text":"🚩 ","color":"gold"},{"text":"$(team) 팀","color":"$(c)","bold":true},{"text":"이 ","color":"gray"},{"text":"$(n)","color":"$(c)","bold":true},{"text":" 지점을 점령했어요","color":"gray"}]')
    p.fn("cq:sys/lost", """
scoreboard players set @s cq.own 0
scoreboard players operation #pid cq.tmp = @s cq.id
execute as @e[type=minecraft:armor_stand,tag=cq.wp] if score @s cq.id = #pid cq.tmp run waypoint modify @s color white
data modify storage cq:tmp tk.n set from entity @s data.n
function cq:sys/lost_m with storage cq:tmp tk
playsound minecraft:block.beacon.deactivate master @a ~ ~ ~ 3 1.2
""")
    p.fn("cq:sys/lost_m", '$tellraw @a [{"text":"⚑ ","color":"gray"},{"text":"$(n)","color":"white","bold":true},{"text":" 지점이 중립이 됐어요","color":"gray"}]')
    # ring of particles in the owner's colour
    ring = []
    for k, (cname, rgb) in COL.items():
        for i in range(20):
            a = i * 360 / 20
            ring.append(f"execute if score @s cq.own matches {k} rotated {a:.0f} 0 run particle minecraft:dust{{color:{rgb},scale:1.4}} ^ ^0.2 ^4.5 0 0 0 0 1 force @a")
    p.fn("cq:sys/ring", "\n".join(ring))
    # label: letter in the owner's colour + progress (% toward the team pushing it)
    p.fn("cq:sys/label", """
data modify storage cq:tmp lb.n set from entity @s data.n
data modify storage cq:tmp lb.c set value "white"
execute if score @s cq.own matches 1 run data modify storage cq:tmp lb.c set value "red"
execute if score @s cq.own matches 2 run data modify storage cq:tmp lb.c set value "blue"
scoreboard players operation #pa cq.tmp = @s cq.pr
execute if score #pa cq.tmp matches ..-1 run scoreboard players operation #pa cq.tmp *= #-1 cq.tmp
execute store result storage cq:tmp lb.p int 1 run scoreboard players get #pa cq.tmp
data modify storage cq:tmp lb.pc set value "gray"
execute if score @s cq.pr matches 1.. run data modify storage cq:tmp lb.pc set value "red"
execute if score @s cq.pr matches ..-1 run data modify storage cq:tmp lb.pc set value "blue"
data modify storage cq:tmp lb.w set value ""
execute if score #nr cq.tmp matches 1.. if score #nb cq.tmp matches 1.. run data modify storage cq:tmp lb.w set value " ⚔"
execute as @e[type=minecraft:text_display,tag=cq.lab,distance=..4,limit=1] run function cq:sys/label_m with storage cq:tmp lb
""")
    p.fn("cq:sys/label_m", '$data modify entity @s text set value [{text:"$(n)",color:"$(c)",bold:true},{text:" $(p)%$(w)",color:"$(pc)"}]')
    # every second: score, bar, win check
    p.fn("cq:sys/second", """
execute store result score #or cq.tmp if entity @e[type=minecraft:marker,tag=cq.pt,scores={cq.own=1}]
execute store result score #ob cq.tmp if entity @e[type=minecraft:marker,tag=cq.pt,scores={cq.own=2}]
scoreboard players operation #sr cq.tmp += #or cq.tmp
scoreboard players operation #sb cq.tmp += #ob cq.tmp
function cq:sys/bar
execute if score #sr cq.tmp >= #goal cq.tmp if score #sr cq.tmp > #sb cq.tmp run return run function cq:sys/win {t:"레드",c:"red"}
execute if score #sb cq.tmp >= #goal cq.tmp if score #sb cq.tmp > #sr cq.tmp run return run function cq:sys/win {t:"블루",c:"blue"}
execute if score #tl cq.tmp matches 1.. run return 0
execute if score #sr cq.tmp > #sb cq.tmp run return run function cq:sys/win {t:"레드",c:"red"}
execute if score #sb cq.tmp > #sr cq.tmp run return run function cq:sys/win {t:"블루",c:"blue"}
function cq:sys/draw
""")
    cols = []
    for i in range(3):
        cols.append(f'data modify storage cq:tmp b.c{i} set value "gray"')
        cols.append(f'execute if entity @e[type=minecraft:marker,tag=cq.pt,scores={{cq.id={i},cq.own=1}}] run data modify storage cq:tmp b.c{i} set value "red"')
        cols.append(f'execute if entity @e[type=minecraft:marker,tag=cq.pt,scores={{cq.id={i},cq.own=2}}] run data modify storage cq:tmp b.c{i} set value "blue"')
    p.fn("cq:sys/bar", "\n".join(cols + [
        "execute store result storage cq:tmp b.r int 1 run scoreboard players get #sr cq.tmp",
        "execute store result storage cq:tmp b.b int 1 run scoreboard players get #sb cq.tmp",
        "execute store result storage cq:tmp b.g int 1 run scoreboard players get #goal cq.tmp",
        "scoreboard players operation #s cq.tmp = #tl cq.tmp",
        "scoreboard players operation #s cq.tmp /= #20 cq.tmp",
        "execute store result storage cq:tmp b.s int 1 run scoreboard players get #s cq.tmp",
        "function cq:sys/bar_m with storage cq:tmp b"]))
    p.fn("cq:sys/bar_m", '$bossbar set cq:bar name [{"text":"레드 $(r)","color":"red","bold":true},{"text":"   "},{"text":"A","color":"$(c0)","bold":true},{"text":" "},{"text":"B","color":"$(c1)","bold":true},{"text":" "},{"text":"C","color":"$(c2)","bold":true},{"text":"   "},{"text":"$(b) 블루","color":"blue","bold":true},{"text":"   목표 $(g) · $(s)초","color":"gray"}]')

    # ------------------------------------------------------------ end
    p.fn("cq:sys/win", """
scoreboard players set #st cq.tmp 3
function tinp:ev/off
title @a times 5 80 20
$title @a title {"text":"🚩 $(t) 팀 승리","color":"$(c)","bold":true}
title @a subtitle [{"text":"레드 ","color":"red"},{"score":{"name":"#sr","objective":"cq.tmp"},"color":"red","bold":true},{"text":" : ","color":"gray"},{"score":{"name":"#sb","objective":"cq.tmp"},"color":"blue","bold":true},{"text":" 블루","color":"blue"}]
function cq:sys/ended
""")
    p.fn("cq:sys/draw", """
scoreboard players set #st cq.tmp 3
function tinp:ev/off
title @a times 5 80 20
title @a title {"text":"🚩 무승부","color":"yellow","bold":true}
title @a subtitle [{"text":"레드 ","color":"red"},{"score":{"name":"#sr","objective":"cq.tmp"},"color":"red","bold":true},{"text":" : ","color":"gray"},{"score":{"name":"#sb","objective":"cq.tmp"},"color":"blue","bold":true},{"text":" 블루","color":"blue"}]
function cq:sys/ended
""")
    p.fn("cq:sys/ended", """
bossbar remove cq:bar
execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
schedule function cq:sys/finish 8s replace
""")
    p.fn("cq:sys/finish", """
execute unless score #st cq.tmp matches 3 run return 0
function cq:stop
""")
    # ending: everyone to the lobby (mode pack). The mode pack's "게임 끝내기" / "메인 로비로" call this while it runs.
    p.fn("cq:stop", """
function cq:sys/halt
function tinp:arena/new_game
function cq:sys/call {f:"mode:lobby"}
tag @a[tag=md.lobby] remove t.rsp
""")
    # state only (no lobby): other games call this before they start
    p.fn("cq:sys/halt", """
scoreboard players set #st cq.tmp 0
scoreboard players set #cct cq.tmp 0
execute as @a run function cq:sys/frz_off
bossbar remove cq:bar
kill @e[tag=cq.e]
execute as @a run function cq:sys/reset_me
scoreboard players set #kitmode t.sys 0
scoreboard players set #skfix t.sys 0
scoreboard players set #skon t.sys 0
execute if data storage tinp:map cur{kind:"b"} run scoreboard players set #skon t.sys 1
""")
    p.fn("cq:sys/reset_me", """
execute if entity @s[tag=cq.rg] run function cq:sys/regen_off
scoreboard players set @s cq.reg 0
execute if entity @s[tag=cq.spec] run gamemode adventure @s
tag @s remove cq.spec
tag @s remove cq.in
tag @s remove cq.rek
execute if entity @s[team=cq_red] run team leave @s
execute if entity @s[team=cq_blue] run team leave @s
scoreboard players set @s t.team 0
""")

    # ------------------------------------------------------------ settings
    for fn, var, arg, lo, hi in (("goal", "#goal", "n", 20, 5000), ("time", "#gmin", "min", 1, 60), ("speed", "#rate", "n", 1, 25)):
        p.fn(f"cq:{fn}", f"""
scoreboard players set #in cq.tmp -1
$scoreboard players set #in cq.tmp $({arg})
execute unless score #in cq.tmp matches {lo}..{hi} run return run tellraw @s {{"text":"숫자는 {lo}부터 {hi}까지 써 주세요","color":"red"}}
scoreboard players operation {var} cq.tmp = #in cq.tmp
""")
    p.fn("cq:status", """
tellraw @s {"text":"── 점령전 설정 ──","color":"gold"}
tellraw @s [{"text":"목표 점수 ","color":"gray"},{"score":{"name":"#goal","objective":"cq.tmp"},"color":"white"},{"text":" · 시간 ","color":"gray"},{"score":{"name":"#gmin","objective":"cq.tmp"},"color":"white"},{"text":"분 · 점령 속도 ","color":"gray"},{"score":{"name":"#rate","objective":"cq.tmp"},"color":"white"}]
""")
    _help(p, "cq", "점령전", [
        ("/function cq:start {kind:1}", "중형 맵을 무작위로 지어 시작 (kind:2 = 소형 맵) · 다른 게임은 멈춤"),
        ("/function cq:start_ko {kind:1}", "근접 점령전: 근접 무기만 · 지점을 점령하면 가장 가까운 팀원에게 무작위 권총 (죽으면 사라짐)"),
        ("/function cq:stop", "바로 끝내기 (모두 로비로)"),
        ("규칙", "레드 대 블루 · 맵마다 다른 A·B·C 지점 · 지점 위(반경 4.5칸)에 상대보다 많이 서 있으면 점령이 진행됨"),
        ("점수", "가진 지점 하나마다 1초에 1점 · 목표 점수에 먼저 닿거나, 시간이 끝났을 때 점수가 높은 팀 승리"),
        ("부활", "죽으면 바로 우리 팀 진영에서 부활 (키트 그대로 · 2초 보호) · 키트는 TINP 메뉴에서 바꿈"),
        ("/function cq:goal {n:200}", "목표 점수"),
        ("/function cq:time {min:10}", "시간 제한(분)"),
        ("/function cq:speed {n:4}", "점령 속도 (1명이 0→100%까지 0.25초마다 n%)"),
        ("/function cq:status", "지금 설정 보기"),
    ])


def cq_panel(p):
    rows = [("▶ 점령전 · 중형 맵", "/function cq:start {kind:1}", "green"),
            ("▶ 점령전 · 소형 맵", "/function cq:start {kind:2}", "green"),
            ("🔪 근접 점령전 · 중형 맵", "/function cq:start_ko {kind:1}", "gold"),
            ("🔪 근접 점령전 · 소형 맵", "/function cq:start_ko {kind:2}", "gold"),
            ("■ 끝내기", "/function cq:stop", "red")]
    rows += [(f"🎯 목표 {n}점", f"/function cq:goal {{n:{n}}}", "yellow") for n in (100, 200, 300, 500)]
    rows += [(f"⏱ 시간 {m}분", f"/function cq:time {{min:{m}}}", "aqua") for m in (5, 10, 15, 20)]
    rows += [(f"⚑ 점령 속도 {n}", f"/function cq:speed {{n:{n}}}", "gold") for n in (2, 4, 8)]
    rows += [("📋 지금 설정", "/function cq:status", "white"), ("? 도움말", "/function cq:help", "gray")]
    _panel(p, "cq", "점령전", rows)


PANELS = {"cq": cq_panel}

FEEDBACK = {
    "cq:goal": '$tellraw @s {"text":"점령전 목표 점수: $(n)","color":"green"}',
    "cq:time": '$tellraw @s {"text":"점령전 시간: $(min)분","color":"green"}',
    "cq:speed": '$tellraw @s {"text":"점령 속도: $(n)","color":"green"}',
    "cq:stop": 'tellraw @a {"text":"점령전 끝","color":"yellow"}',
}
