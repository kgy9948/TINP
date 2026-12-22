"""More stand-alone utility datapacks (2026-12-13), same conventions as extra.py.

  rtp  : random safe teleport inside named areas ("maps"), optional auto-teleport on respawn; the name "tinp"
         always means the There Is No Player map that is built right now
  zone : named spawn point sets (attack / defence spawns ...), team teleports, sky drops and an airship flight
  bomb : bomb mode (plant / defuse on sites, round timer, fuse, explosion, win commands)
  mode : mode select for There Is No Player (needs the TINP pack): free-for-all / team deathmatch (respawn after
         3 s), team match and battle royale (dead players spectate), bomb mode (needs the bomb pack)
"""
import tutorial
import json
import math

import airship
from extra import _base, _help, _panel, _msg

PACKS = {
    "rtp": ("TINP_RandomTP_datapack.zip", "TINP 랜덤 텔레포트", "/function rtp:help"),
    "zone": ("TINP_Zone_datapack.zip", "TINP 구역 텔레포트 · 낙하", "/function zone:help"),
    "bomb": ("TINP_Bomb_datapack.zip", "TINP 폭탄전", "/function bomb:help"),
    "mode": ("TINP_Mode_datapack.zip", "TINP 모드 선택", "/function mode:help"),
}
TINP_TOP = 95          # TINP maps: ground y 64, 32 blocks high


def J(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))


# ====================================================================== rtp
def rtp(p):
    _base(p, "rtp", *PACKS["rtp"][1:])
    p.json("data/rtp/tags/block/hollow.json", {"values": ["minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:light"]})
    p.fn("rtp:sys/load", """
scoreboard objectives add rtp.dc deathCount
scoreboard objectives add rtp.tmp dummy
scoreboard players set #2 rtp.tmp 2
execute unless data storage rtp:data maps run data modify storage rtp:data maps set value []
execute unless score #gap rtp.tmp matches 0.. run scoreboard players set #gap rtp.tmp 6
execute unless score #auto rtp.tmp matches 0.. run scoreboard players set #auto rtp.tmp 0
""")
    p.fn("rtp:sys/tick", "execute as @e[type=minecraft:player,scores={rtp.dc=1..}] run function rtp:sys/respawned")
    p.fn("rtp:sys/respawned", """
scoreboard players set @s rtp.dc 0
execute if score #auto rtp.tmp matches 1 run function rtp:sys/me with storage rtp:data auto
""")
    # rtp:tmp m <- the area {x,z,r,top}; returns 1 when found
    p.fn("rtp:sys/get", """
data remove storage rtp:tmp m
$data modify storage rtp:tmp q set value {n:"$(name)"}
execute if data storage rtp:tmp q{n:"tinp"} run return run function rtp:sys/get_tinp
$data modify storage rtp:tmp m set from storage rtp:data maps[{name:"$(name)"}]
execute unless data storage rtp:tmp m run return 0
return 1
""")
    p.fn("rtp:sys/get_tinp", f"""
execute unless data storage tinp:map cur.cx run return 0
data modify storage rtp:tmp m set value {{top:{TINP_TOP}}}
data modify storage rtp:tmp m.x set from storage tinp:map cur.cx
data modify storage rtp:tmp m.z set from storage tinp:map cur.cz
execute store result score #r rtp.tmp run data get storage tinp:map cur.size
scoreboard players operation #r rtp.tmp /= #2 rtp.tmp
scoreboard players remove #r rtp.tmp 4
execute store result storage rtp:tmp m.r int 1 run scoreboard players get #r rtp.tmp
return 1
""")
    p.fn("rtp:sys/me", """
$execute store result score #ok rtp.tmp run function rtp:sys/get {name:"$(name)"}
execute if score #ok rtp.tmp matches 1 if data storage rtp:tmp q{n:"tinp"} run return run function tinp:map/tp {l:"ffa"}
execute if score #ok rtp.tmp matches 1 run function rtp:sys/one with storage rtp:tmp m
""")
    p.fn("rtp:sys/one", """
$execute store success score #ok rtp.tmp run spreadplayers $(x) $(z) 0 $(r) under $(top) false @s
execute at @s run function rtp:sys/sink
""")
    p.fn("rtp:sys/spread", """
$execute store success score #ok rtp.tmp run spreadplayers $(x) $(z) $(gap) $(r) under $(top) false $(who)
$execute if score #ok rtp.tmp matches 0 as $(who) run function rtp:sys/one with storage rtp:tmp m
$execute as $(who) at @s run function rtp:sys/sink
""")
    # spreadplayers stands on the first non-air block, which can be an invisible light block: step down
    p.fn("rtp:sys/sink", """
scoreboard players set #d rtp.tmp 0
execute if block ~ ~-1 ~ minecraft:light run function rtp:sys/down
""")
    p.fn("rtp:sys/down", """
scoreboard players add #d rtp.tmp 1
tp @s ~ ~-1 ~
execute if score #d rtp.tmp matches ..24 at @s if block ~ ~-1 ~ #rtp:hollow run function rtp:sys/down
""")
    nomap = 'tellraw @s {"text":"그런 맵이 없어요 · /function rtp:list","color":"red"}'
    p.fn("rtp:me", f"""
$execute store result score #ok rtp.tmp run function rtp:sys/get {{name:"$(name)"}}
execute if score #ok rtp.tmp matches 0 run return run {nomap}
execute if data storage rtp:tmp q{{n:"tinp"}} run return run function tinp:map/tp {{l:"ffa"}}
function rtp:sys/one with storage rtp:tmp m
execute if score #ok rtp.tmp matches 0 run return run tellraw @s {{"text":"안전한 자리를 찾지 못했어요 (범위 r · 높이 top 확인)","color":"red"}}
""")
    p.fn("rtp:tp", f"""
$execute store result score #ok rtp.tmp run function rtp:sys/get {{name:"$(name)"}}
execute if score #ok rtp.tmp matches 0 run return run {nomap}
$data modify storage rtp:tmp m.who set value '$(who)'
execute if data storage rtp:tmp q{{n:"tinp"}} run return run function rtp:sys/tinp_all with storage rtp:tmp m
execute store result storage rtp:tmp m.gap int 1 run scoreboard players get #gap rtp.tmp
function rtp:sys/spread with storage rtp:tmp m
""")
    p.fn("rtp:sys/tinp_all", """
function tinp:map/pool {l:"ffa"}
$execute as $(who) run function tinp:map/tp_pool
""")
    p.fn("rtp:sys/set", """
$data remove storage rtp:data maps[{name:"$(name)"}]
$data modify storage rtp:data maps append value {name:"$(name)",x:$(x),z:$(z),r:$(r),top:$(top)}
""")
    p.fn("rtp:set", '$function rtp:sys/set {name:"$(name)",x:$(x),z:$(z),r:$(r),top:$(top)}')
    p.fn("rtp:here", """
execute store result storage rtp:tmp h.x int 1 run data get entity @s Pos[0]
execute store result storage rtp:tmp h.z int 1 run data get entity @s Pos[2]
execute store result score #y rtp.tmp run data get entity @s Pos[1]
scoreboard players add #y rtp.tmp 20
execute store result storage rtp:tmp h.top int 1 run scoreboard players get #y rtp.tmp
$data modify storage rtp:tmp h.name set value "$(name)"
$data modify storage rtp:tmp h.r set value $(r)
function rtp:sys/set with storage rtp:tmp h
""")
    p.fn("rtp:remove", '$data remove storage rtp:data maps[{name:"$(name)"}]')
    p.fn("rtp:list", """
tellraw @s [{"text":"맵: ","color":"aqua"},{"nbt":"maps[].name","storage":"rtp:data","color":"yellow"},{"text":"  (+ tinp = 지금 There Is No Player 맵)","color":"gray"}]
""")
    p.fn("rtp:gap", "$scoreboard players set #gap rtp.tmp $(blocks)")
    p.fn("rtp:auto", f"""
$execute store result score #ok rtp.tmp run function rtp:sys/get {{name:"$(name)"}}
execute if score #ok rtp.tmp matches 0 run return run {nomap}
$data modify storage rtp:data auto set value {{name:"$(name)"}}
scoreboard players set #auto rtp.tmp 1
""")
    p.fn("rtp:auto_off", "scoreboard players set #auto rtp.tmp 0")
    _help(p, "rtp", "랜덤 텔레포트", [
        ('/function rtp:here {name:"arena",r:60}', "지금 위치를 가운데로 반지름 60칸 맵 저장 (높이: 지금 +20칸 아래에서 찾음)"),
        ('/function rtp:set {name:"arena",x:0,z:0,r:60,top:100}', "좌표로 맵 저장 · top 아래의 가장 높은 땅에 내려줌"),
        ('/function rtp:tp {name:"arena",who:"@a"}', "여러 명을 서로 떨어뜨려 무작위 위치로 (간격 rtp:gap)"),
        ('/function rtp:me {name:"arena"}', "나만 무작위 위치로"),
        ('/function rtp:auto {name:"arena"}', "죽었다 살아나면 자동으로 그 맵의 무작위 위치 · rtp:auto_off 끄기"),
        ('/function rtp:gap {blocks:8}', "여러 명을 보낼 때 서로의 최소 거리 (기본 6)"),
        ("/function rtp:list", "저장된 맵 · rtp:remove {name:\"arena\"} 지우기"),
        ("맵 이름 tinp", "지금 지어진 There Is No Player 맵의 스폰 지점 (맵 안 바닥에만, 여러 명이면 서로 다른 지점)"),
    ])


# ====================================================================== zone
def zone(p):
    _base(p, "zone", *PACKS["zone"][1:])
    p.json("data/zone/tags/block/hollow.json", {"values": ["minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:light"]})
    p.fn("zone:sys/load", """
scoreboard objectives add zn.tmp dummy
scoreboard objectives add zn.gl dummy
scoreboard objectives add zn.dc deathCount
scoreboard players set #2 zn.tmp 2
execute unless data storage zone:data zones run data modify storage zone:data zones set value []
""")
    p.fn("zone:sys/tick", """
execute if score #ship zn.tmp matches 1.. run function zone:ship/tick
execute if entity @e[tag=zn.ship,limit=1] run function zone:ship/sweep
execute as @a[tag=zn.glide] at @s run function zone:ship/glide
execute as @a[scores={zn.dc=1..}] run function zone:sys/died
""")
    p.fn("zone:sys/died", """
scoreboard players set @s zn.dc 0
function zone:ship/clear
effect clear @s minecraft:slow_falling
""")
    airship.build(p, "zone", "zn.tmp", "zn", "zone:hollow", "zn.gl")
    p.fn("zone:ship/pre_jump", "return 0")
    p.fn("zone:ship/landed", "return 0")
    p.fn("zone:ship/done", 'tellraw @a {"text":"비행 끝 · 모두 뛰어내렸어요","color":"gray"}')
    # points
    p.fn("zone:add", """
$execute unless data storage zone:data zones[{name:"$(name)"}] run data modify storage zone:data zones append value {name:"$(name)",pts:[]}
data modify storage zone:tmp p set value {}
execute store result storage zone:tmp p.x int 1 run data get entity @s Pos[0]
execute store result storage zone:tmp p.y int 1 run data get entity @s Pos[1]
execute store result storage zone:tmp p.z int 1 run data get entity @s Pos[2]
execute store result storage zone:tmp p.yaw int 1 run data get entity @s Rotation[0]
data modify storage zone:tmp p.dim set value "minecraft:overworld"
data modify storage zone:tmp p.dim set from entity @s Dimension
$data modify storage zone:data zones[{name:"$(name)"}].pts append from storage zone:tmp p
$execute store result score #n zn.tmp run data get storage zone:data zones[{name:"$(name)"}].pts
particle minecraft:happy_villager ~ ~0.5 ~ 0.3 0.5 0.3 0 15 normal @s
""")
    p.fn("zone:undo", '$data remove storage zone:data zones[{name:"$(name)"}].pts[-1]')
    p.fn("zone:clear", '$data remove storage zone:data zones[{name:"$(name)"}]')
    p.fn("zone:list", 'tellraw @s [{"text":"구역: ","color":"aqua"},{"nbt":"zones[].name","storage":"zone:data","color":"yellow"}]')
    p.fn("zone:show", """
kill @e[type=minecraft:text_display,tag=zn.lbl]
$data modify storage zone:tmp sl set from storage zone:data zones[{name:"$(name)"}].pts
$data modify storage zone:tmp nm set value {name:"$(name)"}
scoreboard players set #k zn.tmp 0
function zone:sys/show_each
schedule function zone:sys/hide 10s replace
""")
    p.fn("zone:sys/show_each", """
execute unless data storage zone:tmp sl[0] run return 0
data modify storage zone:tmp p set from storage zone:tmp sl[0]
data remove storage zone:tmp sl[0]
scoreboard players add #k zn.tmp 1
execute store result storage zone:tmp p.k int 1 run scoreboard players get #k zn.tmp
data modify storage zone:tmp p.name set from storage zone:tmp nm.name
function zone:sys/show_one with storage zone:tmp p
function zone:sys/show_each
""")
    p.fn("zone:sys/show_one", '$execute in $(dim) run summon minecraft:text_display $(x) $(y) $(z) {Tags:["zn.lbl"],billboard:"center",see_through:1b,text:{text:"$(name) #$(k)",color:"yellow",bold:true},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,1.5f,0f],scale:[1.5f,1.5f,1.5f]}}')
    p.fn("zone:sys/hide", "kill @e[type=minecraft:text_display,tag=zn.lbl]")
    # teleport targets over the points: each player takes a random unused point, then the points are reused
    nopts = 'tellraw @s {"text":"그 구역에 지점이 없어요 · zone:add 로 만드세요","color":"red"}'
    p.fn("zone:tp", f"""
data remove storage zone:tmp pool
$data modify storage zone:tmp pool set from storage zone:data zones[{{name:"$(name)"}}].pts
execute unless data storage zone:tmp pool[0] run return run {nopts}
$data modify storage zone:tmp nm set value {{name:"$(name)"}}
scoreboard players set #h zn.tmp -9999
$execute as $(who) run function zone:sys/send
""")
    p.fn("zone:team", '$function zone:tp {name:"$(name)",who:"@a[team=$(team)]"}')
    p.fn("zone:drop_at", f"""
data remove storage zone:tmp pool
$data modify storage zone:tmp pool set from storage zone:data zones[{{name:"$(name)"}}].pts
execute unless data storage zone:tmp pool[0] run return run {nopts}
$data modify storage zone:tmp nm set value {{name:"$(name)"}}
$scoreboard players set #h zn.tmp $(height)
$execute as $(who) run function zone:sys/send
""")
    p.fn("zone:sys/send", """
execute unless data storage zone:tmp pool[0] run function zone:sys/refill with storage zone:tmp nm
execute store result score #n zn.tmp run data get storage zone:tmp pool
scoreboard players remove #n zn.tmp 1
data modify storage zone:tmp r.i set value 0
execute store result storage zone:tmp r.n int 1 run scoreboard players get #n zn.tmp
execute if score #n zn.tmp matches 1.. run function zone:sys/pick with storage zone:tmp r
function zone:sys/take with storage zone:tmp r
""")
    p.fn("zone:sys/refill", '$data modify storage zone:tmp pool set from storage zone:data zones[{name:"$(name)"}].pts')
    p.fn("zone:sys/pick", "$execute store result storage zone:tmp r.i int 1 run random value 0..$(n)")
    p.fn("zone:sys/take", """
$data modify storage zone:tmp p set from storage zone:tmp pool[$(i)]
$data remove storage zone:tmp pool[$(i)]
execute store result storage zone:tmp p.h int 1 run scoreboard players get #h zn.tmp
execute if score #h zn.tmp matches -9999 run return run function zone:sys/go with storage zone:tmp p
function zone:sys/go_h with storage zone:tmp p
""")
    p.fn("zone:sys/go", "$execute in $(dim) run tp @s $(x) $(y) $(z) $(yaw) 0")
    p.fn("zone:sys/go_h", """
$execute in $(dim) run tp @s $(x) $(h) $(z) $(yaw) 0
execute at @s run function zone:ship/jump
""")
    # sky drop / airship
    p.fn("zone:drop", """
$execute store success score #ok zn.tmp run spreadplayers $(x) $(z) 6 $(r) under $(height) false $(who)
$execute if score #ok zn.tmp matches 0 run spreadplayers $(x) $(z) 0 $(r) under $(height) false $(who)
$execute as $(who) at @s run tp @s ~ $(height) ~
$execute as $(who) at @s run function zone:ship/jump
""")
    p.fn("zone:drop_here", """
execute store result storage zone:tmp d.x int 1 run data get entity @s Pos[0]
execute store result storage zone:tmp d.z int 1 run data get entity @s Pos[2]
execute store result score #y zn.tmp run data get entity @s Pos[1]
scoreboard players add #y zn.tmp 80
execute store result storage zone:tmp d.height int 1 run scoreboard players get #y zn.tmp
$data modify storage zone:tmp d.r set value $(r)
$data modify storage zone:tmp d.who set value '$(who)'
function zone:drop with storage zone:tmp d
""")
    p.fn("zone:bus", """
execute if score #ship zn.tmp matches 1.. run return run tellraw @s {"text":"비행선이 이미 떠 있어요 · zone:bus_stop","color":"red"}
tag @a remove zn.ride
$tag $(who) add zn.ride
$function zone:ship/start {x:$(x),z:$(z),r:$(r),h:$(height)}
""")
    p.fn("zone:bus_stop", "function zone:ship/stop")
    notinp = 'tellraw @s {"text":"There Is No Player 맵이 아직 없어요","color":"red"}'
    for name, target, h in (("drop_tinp", "zone:drop", 160), ("bus_tinp", "zone:bus", 150)):
        p.fn(f"zone:{name}", f"""
execute unless data storage tinp:map cur.cx run return run {notinp}
data modify storage zone:tmp d set value {{height:{h}}}
data modify storage zone:tmp d.x set from storage tinp:map cur.cx
data modify storage zone:tmp d.z set from storage tinp:map cur.cz
execute store result score #r zn.tmp run data get storage tinp:map cur.size
scoreboard players operation #r zn.tmp /= #2 zn.tmp
scoreboard players remove #r zn.tmp 4
execute store result storage zone:tmp d.r int 1 run scoreboard players get #r zn.tmp
$data modify storage zone:tmp d.who set value '$(who)'
function {target} with storage zone:tmp d
""")
    _help(p, "zone", "구역 텔레포트 · 낙하", [
        ('/function zone:add {name:"atk"}', "지금 위치(바라보는 방향 포함)를 구역 atk의 지점으로 추가 · 여러 개 가능"),
        ('/function zone:tp {name:"atk",who:"@a[team=red]"}', "대상을 구역의 지점들에 나눠 보냄 (겹치지 않게, 모자라면 다시 사용)"),
        ('/function zone:team {name:"def",team:"blue"}', "팀 전체를 구역으로"),
        ('/function zone:show {name:"atk"}', "지점 번호를 10초 동안 보여줌 · zone:undo 마지막 지점 지우기 · zone:clear 구역 지우기"),
        ('/function zone:drop {who:"@a",x:0,z:0,r:200,height:180}', "하늘 무작위 지점에서 낙하 (겉날개 활강 · 낙하 피해 없음)"),
        ('/function zone:drop_at {name:"drops",who:"@a",height:180}', "구역 지점들 위 하늘에서 낙하"),
        ('/function zone:bus {who:"@a",x:0,z:0,r:200,height:180}', "비행선이 맵을 가로지름 · Shift로 뛰어내리기 · 스페이스로 겉날개"),
        ('/function zone:bus_tinp {who:"@a"}', "지금 There Is No Player 맵 위로 비행선 · drop_tinp 는 바로 낙하"),
        ("/function zone:list", "구역 목록 · zone:bus_stop 비행 멈춤"),
    ])


# ====================================================================== bomb
BOMB_ITEM = ('minecraft:carrot_on_a_stick[minecraft:item_model="minecraft:tnt",'
             'minecraft:custom_name={"text":"💣 폭탄","color":"red","bold":true,"italic":false},'
             'minecraft:lore=[{"text":"설치 구역 안에서 Shift 또는 우클릭을 누르고 있으면 설치","color":"gray","italic":false}],'
             'minecraft:custom_data={bomb:1b},minecraft:enchantment_glint_override=true]')


def bomb(p):
    _base(p, "bomb", *PACKS["bomb"][1:])
    p.json("data/bomb/tags/block/hollow.json", {"values": ["minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:light"]})
    p.fn("bomb:sys/load", """
scoreboard objectives add bomb.tmp dummy
scoreboard objectives add t.sys dummy
scoreboard objectives add bomb.sn minecraft.custom:minecraft.sneak_time
scoreboard objectives add bomb.use minecraft.used:minecraft.carrot_on_a_stick
scoreboard objectives add bomb.hold dummy
scoreboard objectives add bomb.pg dummy
scoreboard objectives add bomb.dc deathCount
scoreboard objectives add bomb.win dummy {"text":"폭탄전 승리","color":"gold","bold":true}
scoreboard players set #2 bomb.tmp 2
scoreboard players set #10 bomb.tmp 10
scoreboard players set #20 bomb.tmp 20
scoreboard players set #60 bomb.tmp 60
execute unless score #init bomb.tmp matches 1 run function bomb:sys/first
bossbar add bomb:bar {"text":"폭탄전"}
""")
    p.fn("bomb:sys/first", """
scoreboard players set #init bomb.tmp 1
scoreboard players set #round bomb.tmp 120
scoreboard players set #fuse bomb.tmp 40
scoreboard players set #plant bomb.tmp 4
scoreboard players set #defuse bomb.tmp 7
scoreboard players set #elim bomb.tmp 1
scoreboard players set #st bomb.tmp 0
data modify storage bomb:cfg boom set value {kill:6,hurt:12}
data modify storage bomb:cfg wa set value {cmd:""}
data modify storage bomb:cfg wd set value {cmd:""}
""")
    p.fn("bomb:sys/ping", "return 1")
    p.fn("bomb:sys/tick", """
scoreboard players add #clk bomb.tmp 1
scoreboard players operation #c10 bomb.tmp = #clk bomb.tmp
scoreboard players operation #c10 bomb.tmp %= #10 bomb.tmp
scoreboard players operation #c20 bomb.tmp = #clk bomb.tmp
scoreboard players operation #c20 bomb.tmp %= #20 bomb.tmp
execute as @a[scores={bomb.use=1..}] run scoreboard players set @s bomb.hold 5
scoreboard players reset @a bomb.use
execute if score #c10 bomb.tmp matches 0 as @e[type=minecraft:marker,tag=bomb.site] at @s run function bomb:sys/ring with entity @s data
execute if score #st bomb.tmp matches 1 run function bomb:sys/t_round
execute if score #st bomb.tmp matches 2 run function bomb:sys/t_planted
execute as @a[scores={bomb.hold=1..}] run scoreboard players remove @s bomb.hold 1
scoreboard players reset @a bomb.sn
scoreboard players reset @a[scores={bomb.dc=1..}] bomb.dc
""")
    ring = []
    for i in range(16):
        ring.append(f'$execute rotated {i * 22.5} 0 run particle minecraft:dust{{color:[1.0,0.55,0.1],scale:1.6}} ^ ^0.15 ^$(r) 0 0 0 0 1 force')
    p.fn("bomb:sys/ring", "\n".join(ring))
    p.fn("bomb:sys/t_round", """
scoreboard players remove #t bomb.tmp 1
execute if score #c10 bomb.tmp matches 0 run function bomb:sys/bar
execute if score #t bomb.tmp matches ..0 run return run function bomb:sys/win_def {why:"시간 종료 · 폭탄 설치 실패"}
execute as @a[scores={bomb.dc=1..}] run function bomb:sys/died
execute as @e[type=minecraft:item] if items entity @s contents *[minecraft:custom_data~{bomb:1b}] at @s run function bomb:sys/item_drop
execute as @e[type=minecraft:item_display,tag=bomb.drop] at @s run function bomb:sys/pick
execute as @e[type=minecraft:player,tag=bomb.a] if items entity @s weapon.mainhand *[minecraft:custom_data~{bomb:1b}] at @s run function bomb:sys/plant_try
execute as @e[type=minecraft:player,scores={bomb.pg=1..}] unless items entity @s weapon.mainhand *[minecraft:custom_data~{bomb:1b}] run scoreboard players set @s bomb.pg 0
execute if score #st bomb.tmp matches 1 if score #c20 bomb.tmp matches 0 run function bomb:sys/lost_check
execute if score #c20 bomb.tmp matches 0 run function bomb:sys/teams with storage bomb:cfg
execute if score #st bomb.tmp matches 1 if score #elim bomb.tmp matches 1 run function bomb:sys/elim
""")
    p.fn("bomb:sys/elim", """
execute if score #na bomb.tmp matches 1.. unless entity @e[type=minecraft:player,tag=bomb.a,gamemode=!spectator] run return run function bomb:sys/win_def {why:"공격팀 전멸"}
execute if score #nd bomb.tmp matches 1.. unless entity @e[type=minecraft:player,tag=bomb.d,gamemode=!spectator] run return run function bomb:sys/win_atk {why:"수비팀 전멸"}
""")
    p.fn("bomb:sys/teams", """
tag @a remove bomb.a
tag @a remove bomb.d
$tag @a[team=$(atk)] add bomb.a
$tag @a[team=$(def)] add bomb.d
""")
    # the carrier died: the bomb falls where he died (keep_inventory would otherwise keep it)
    p.fn("bomb:sys/died", """
scoreboard players set @s bomb.pg 0
execute unless items entity @s container.* *[minecraft:custom_data~{bomb:1b}] unless items entity @s weapon.offhand *[minecraft:custom_data~{bomb:1b}] run return 0
clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{bomb:1b}]
execute store result storage bomb:tmp dl.x int 1 run data get entity @s LastDeathLocation.pos[0]
execute store result storage bomb:tmp dl.y int 1 run data get entity @s LastDeathLocation.pos[1]
execute store result storage bomb:tmp dl.z int 1 run data get entity @s LastDeathLocation.pos[2]
function bomb:sys/drop_at with storage bomb:tmp dl
""")
    p.fn("bomb:sys/drop_at", "$execute positioned $(x) $(y) $(z) run function bomb:sys/drop_here")
    p.fn("bomb:sys/item_drop", """
function bomb:sys/drop_here
kill @s
""")
    p.fn("bomb:sys/drop_here", """
scoreboard players set #d bomb.tmp 0
function bomb:sys/settle
tellraw @a[tag=bomb.a] [{"text":"💣 폭탄이 떨어졌어요! ","color":"gold","bold":true},{"text":"빛나는 폭탄 위를 지나가면 주워요","color":"gray"}]
""")
    p.fn("bomb:sys/settle", """
scoreboard players add #d bomb.tmp 1
execute if score #d bomb.tmp matches ..48 if block ~ ~-1 ~ #bomb:hollow positioned ~ ~-1 ~ run return run function bomb:sys/settle
summon minecraft:item_display ~ ~0.3 ~ {Tags:["bomb.e","bomb.drop"],item:{id:"minecraft:tnt",count:1},Glowing:1b,glow_color_override:16766720,transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.6f,0.6f]}}
""")
    p.fn("bomb:sys/pick", """
scoreboard players add @s bomb.pg 1
execute if score @s bomb.pg matches ..20 run return 0
execute unless entity @e[type=minecraft:player,tag=bomb.a,gamemode=!spectator,distance=..1.6] run return 0
execute as @e[type=minecraft:player,tag=bomb.a,gamemode=!spectator,distance=..1.6,sort=nearest,limit=1] run function bomb:sys/give
kill @s
""")
    p.fn("bomb:sys/give", f"""
give @s {BOMB_ITEM}
tellraw @a[tag=bomb.a] [{{"selector":"@s","color":"white"}},{{"text":" 님이 폭탄을 들었어요","color":"gold"}}]
title @s actionbar {{"text":"💣 설치 구역에서 Shift 또는 우클릭을 누르고 있으면 설치","color":"gold"}}
""")
    p.fn("bomb:sys/lost_check", """
execute if entity @e[type=minecraft:item_display,tag=bomb.drop] run return 0
execute store result score #h bomb.tmp run clear @a minecraft:carrot_on_a_stick[minecraft:custom_data~{bomb:1b}] 0
execute if score #h bomb.tmp matches 1.. run return 0
execute as @r[tag=bomb.a,gamemode=!spectator] run function bomb:sys/give
""")
    # planting
    p.fn("bomb:sys/plant_try", """
tag @s add bomb.me
scoreboard players set #in bomb.tmp 0
execute as @e[type=minecraft:marker,tag=bomb.site] run function bomb:sys/site_chk with entity @s data
tag @s remove bomb.me
scoreboard players set #act bomb.tmp 0
execute if score @s bomb.sn matches 1.. run scoreboard players set #act bomb.tmp 1
execute if score @s bomb.hold matches 1.. run scoreboard players set #act bomb.tmp 1
execute if score #in bomb.tmp matches 0 if score #act bomb.tmp matches 1 run title @s actionbar {"text":"설치 구역(주황 테두리) 안에서만 설치할 수 있어요","color":"red"}
execute if score #in bomb.tmp matches 0 run return run scoreboard players set @s bomb.pg 0
execute if score #act bomb.tmp matches 0 if score @s bomb.pg matches 1.. run title @s actionbar {"text":"설치 취소","color":"gray"}
execute if score #act bomb.tmp matches 0 run return run scoreboard players set @s bomb.pg 0
execute if score @s bomb.pg matches 0 run playsound minecraft:block.note_block.hat player @a ~ ~ ~ 1 0.6
scoreboard players add @s bomb.pg 1
effect give @s minecraft:slowness 1 4 true
scoreboard players operation #need bomb.tmp = #plant bomb.tmp
scoreboard players operation #need bomb.tmp *= #20 bomb.tmp
function bomb:sys/progress {kind:"💣 설치 중",color:"gold"}
execute if score @s bomb.pg >= #need bomb.tmp run function bomb:sys/planted
""")
    # 2026-12-22: only on the site's own floor (tactical maps: the floor above / below counted too)
    p.fn("bomb:sys/site_chk", '$execute at @s if entity @a[tag=bomb.me,distance=..$(r)] positioned ~-20 ~-1.5 ~-20 if entity @a[tag=bomb.me,dx=40,dy=3,dz=40] run function bomb:sys/site_in {name:"$(name)"}')
    p.fn("bomb:sys/site_in", """
scoreboard players set #in bomb.tmp 1
$data modify storage bomb:tmp s.site set value "$(name)"
""")
    prog = ["scoreboard players operation #seg bomb.tmp = @s bomb.pg",
            "scoreboard players operation #seg bomb.tmp *= #10 bomb.tmp",
            "scoreboard players operation #seg bomb.tmp /= #need bomb.tmp"]
    for k in range(11):
        prog.append(f'$execute if score #seg bomb.tmp matches {k} run title @s actionbar [{{"text":"$(kind)  ","color":"$(color)","bold":true}},'
                    f'{{"text":"{"■" * k}","color":"$(color)"}},{{"text":"{"■" * (10 - k)}","color":"dark_gray"}}]')
    p.fn("bomb:sys/progress", "\n".join(prog))
    p.fn("bomb:sys/planted", """
clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{bomb:1b}]
scoreboard players set @s bomb.pg 0
scoreboard players set #st bomb.tmp 2
scoreboard players operation #t bomb.tmp = #fuse bomb.tmp
scoreboard players operation #t bomb.tmp *= #20 bomb.tmp
execute store result storage bomb:tmp s.fuse int 1 run scoreboard players get #fuse bomb.tmp
scoreboard players set #d bomb.tmp 0
execute align xz positioned ~0.5 ~ ~0.5 run function bomb:sys/settle_p
bossbar set bomb:bar color red
execute store result bossbar bomb:bar max run scoreboard players get #t bomb.tmp
title @a times 5 40 10
title @a title {"text":"💣 폭탄 설치됨","color":"red","bold":true}
function bomb:sys/plant_msg with storage bomb:tmp s
tellraw @a [{"selector":"@s","color":"white"},{"text":" 님이 폭탄을 설치했어요","color":"red"}]
execute as @a at @s run playsound minecraft:block.anvil.land master @s ~ ~ ~ 0.6 1.6
""")
    p.fn("bomb:sys/plant_msg", '$title @a subtitle {"text":"$(site) 구역 · $(fuse)초 뒤 폭발 · 수비는 폭탄 옆에서 Shift로 해체","color":"gray"}')
    p.fn("bomb:sys/settle_p", """
scoreboard players add #d bomb.tmp 1
execute if score #d bomb.tmp matches ..48 if block ~ ~-1 ~ #bomb:hollow positioned ~ ~-1 ~ run return run function bomb:sys/settle_p
summon minecraft:marker ~ ~ ~ {Tags:["bomb.e","bomb.p"]}
summon minecraft:item_display ~ ~0.3 ~ {Tags:["bomb.e"],item:{id:"minecraft:tnt",count:1},Glowing:1b,glow_color_override:16711680,transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.6f,0.6f]}}
summon minecraft:text_display ~ ~1.3 ~ {Tags:["bomb.e","bomb.txt"],billboard:"center",see_through:1b,text:{text:"",color:"red",bold:true}}
""")
    p.fn("bomb:sys/t_planted", """
scoreboard players remove #t bomb.tmp 1
execute if score #c10 bomb.tmp matches 0 run function bomb:sys/bar
scoreboard players operation #bb bomb.tmp = #t bomb.tmp
scoreboard players operation #bb bomb.tmp %= #20 bomb.tmp
execute if score #t bomb.tmp matches 401.. if score #bb bomb.tmp matches 0 run function bomb:sys/beep
scoreboard players operation #bb bomb.tmp = #t bomb.tmp
scoreboard players operation #bb bomb.tmp %= #10 bomb.tmp
execute if score #t bomb.tmp matches 201..400 if score #bb bomb.tmp matches 0 run function bomb:sys/beep
scoreboard players operation #bb bomb.tmp = #t bomb.tmp
scoreboard players operation #bb bomb.tmp %= #2 bomb.tmp
execute if score #t bomb.tmp matches ..200 if score #bb bomb.tmp matches 0 run function bomb:sys/beep
execute as @e[type=minecraft:player,tag=bomb.d] at @s run function bomb:sys/defuse_try
execute if score #st bomb.tmp matches 2 if score #t bomb.tmp matches ..0 run return run function bomb:sys/explode
execute if score #st bomb.tmp matches 2 if score #elim bomb.tmp matches 1 if score #nd bomb.tmp matches 1.. unless entity @e[type=minecraft:player,tag=bomb.d,gamemode=!spectator] run return run function bomb:sys/win_atk {why:"수비팀 전멸"}
execute if score #c20 bomb.tmp matches 0 run function bomb:sys/teams with storage bomb:cfg
""")
    p.fn("bomb:sys/beep", "execute at @e[type=minecraft:marker,tag=bomb.p] run playsound minecraft:block.note_block.pling master @a ~ ~ ~ 2 1.8")
    p.fn("bomb:sys/defuse_try", """
execute unless entity @e[type=minecraft:marker,tag=bomb.p,distance=..2] run return run function bomb:sys/def_reset
execute unless score @s bomb.sn matches 1.. run return run function bomb:sys/def_reset
execute if score @s bomb.pg matches 0 run playsound minecraft:block.iron_trapdoor.open player @a ~ ~ ~ 1 1.4
scoreboard players add @s bomb.pg 1
effect give @s minecraft:slowness 1 6 true
scoreboard players operation #need bomb.tmp = #defuse bomb.tmp
scoreboard players operation #need bomb.tmp *= #20 bomb.tmp
function bomb:sys/progress {kind:"✂ 해체 중",color:"aqua"}
execute if score @s bomb.pg >= #need bomb.tmp run function bomb:sys/defused
""")
    p.fn("bomb:sys/def_reset", """
execute if score @s bomb.pg matches 1.. run title @s actionbar {"text":"해체 취소","color":"gray"}
scoreboard players set @s bomb.pg 0
""")
    p.fn("bomb:sys/defused", """
scoreboard players set @s bomb.pg 0
tellraw @a [{"selector":"@s","color":"white"},{"text":" 님이 폭탄을 해체했어요","color":"aqua"}]
function bomb:sys/win_def {why:"폭탄 해체"}
""")
    p.fn("bomb:sys/explode", """
execute at @e[type=minecraft:marker,tag=bomb.p] run function bomb:sys/blast with storage bomb:cfg boom
function bomb:sys/win_atk {why:"폭탄 폭발"}
""")
    p.fn("bomb:sys/blast", """
particle minecraft:explosion_emitter ~ ~1 ~ 2 1 2 0 6 force @a
execute as @a at @s run playsound minecraft:entity.generic.explode master @s ~ ~ ~ 1 0.6
$execute as @e[type=minecraft:player,distance=..$(kill)] run damage @s 1000 minecraft:explosion
$execute as @e[type=minecraft:player,distance=$(kill)..$(hurt)] run damage @s 10 minecraft:explosion
""")
    for side, ko, col, store, holder in (("atk", "공격팀", "red", "wa", "공격팀"), ("def", "수비팀", "aqua", "wd", "수비팀")):
        p.fn(f"bomb:sys/win_{side}", f"""
scoreboard players set #st bomb.tmp 0
scoreboard players add {holder} bomb.win 1
title @a times 5 60 20
title @a title {{"text":"{ko} 승리","color":"{col}","bold":true}}
$title @a subtitle {{"text":"$(why)","color":"gray"}}
bossbar set bomb:bar name {{"text":"{ko} 승리","color":"{col}","bold":true}}
execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
function bomb:sys/clean_round
execute unless data storage bomb:cfg {store}{{cmd:""}} run function bomb:sys/run with storage bomb:cfg {store}
""")
    p.fn("bomb:sys/run", "$execute run $(cmd)")
    p.fn("bomb:sys/call", "$function $(f)")
    p.fn("bomb:sys/clean_round", """
kill @e[tag=bomb.e]
clear @a minecraft:carrot_on_a_stick[minecraft:custom_data~{bomb:1b}]
execute as @e[type=minecraft:item] if items entity @s contents *[minecraft:custom_data~{bomb:1b}] run kill @s
scoreboard players set @a bomb.pg 0
schedule function bomb:sys/bar_hide 5s replace
""")
    p.fn("bomb:sys/bar_hide", "execute if score #st bomb.tmp matches 0 run bossbar set bomb:bar visible false")
    p.fn("bomb:sys/bar", """
execute store result bossbar bomb:bar value run scoreboard players get #t bomb.tmp
scoreboard players operation #s bomb.tmp = #t bomb.tmp
scoreboard players add #s bomb.tmp 19
scoreboard players operation #s bomb.tmp /= #20 bomb.tmp
execute store result storage bomb:tmp d.sec int 1 run scoreboard players get #s bomb.tmp
scoreboard players operation #m bomb.tmp = #s bomb.tmp
scoreboard players operation #m bomb.tmp /= #60 bomb.tmp
scoreboard players operation #s bomb.tmp %= #60 bomb.tmp
execute store result storage bomb:tmp d.m int 1 run scoreboard players get #m bomb.tmp
execute store result storage bomb:tmp d.s int 1 run scoreboard players get #s bomb.tmp
data modify storage bomb:tmp d.z set value ""
execute if score #s bomb.tmp matches ..9 run data modify storage bomb:tmp d.z set value "0"
execute if score #st bomb.tmp matches 1 run function bomb:sys/bar1 with storage bomb:tmp d
execute if score #st bomb.tmp matches 2 run function bomb:sys/bar2 with storage bomb:tmp d
""")
    score = '{"text":"   공격 ","color":"red"},{"score":{"name":"공격팀","objective":"bomb.win"},"color":"red"},{"text":" : ","color":"gray"},{"score":{"name":"수비팀","objective":"bomb.win"},"color":"aqua"},{"text":" 수비","color":"aqua"}'
    p.fn("bomb:sys/bar1", '$bossbar set bomb:bar name [{"text":"💣 설치 전  ","color":"gold","bold":true},{"text":"$(m):$(z)$(s)","color":"white","bold":true},' + score + ']')
    p.fn("bomb:sys/bar2", """
$bossbar set bomb:bar name [{"text":"💣 폭발까지  ","color":"red","bold":true},{"text":"$(m):$(z)$(s)","color":"white","bold":true},""" + score + """]
$data merge entity @e[type=minecraft:text_display,tag=bomb.txt,limit=1] {text:{text:"$(sec)",color:"red",bold:true}}
""")
    # ---- public
    p.fn("bomb:start", """
execute unless data storage bomb:cfg atk run return run tellraw @s {"text":"먼저 팀을 정하세요: bomb:make_teams 또는 bomb:teams","color":"red"}
execute unless entity @e[type=minecraft:marker,tag=bomb.site] run return run tellraw @s {"text":"설치 구역이 없어요: bomb:site (가까이 있어야 보여요)","color":"red"}
function bomb:sys/teams with storage bomb:cfg
execute unless entity @a[tag=bomb.a] run return run tellraw @s {"text":"공격팀에 아무도 없어요","color":"red"}
function bomb:sys/call {f:"tinp:arena/new_game"}
function bomb:sys/clean_round
execute store result score #na bomb.tmp if entity @a[tag=bomb.a]
execute store result score #nd bomb.tmp if entity @a[tag=bomb.d]
scoreboard players set #st bomb.tmp 1
scoreboard players operation #t bomb.tmp = #round bomb.tmp
scoreboard players operation #t bomb.tmp *= #20 bomb.tmp
bossbar set bomb:bar players @a
bossbar set bomb:bar visible true
bossbar set bomb:bar color white
execute store result bossbar bomb:bar max run scoreboard players get #t bomb.tmp
scoreboard players add 공격팀 bomb.win 0
scoreboard players add 수비팀 bomb.win 0
execute as @r[tag=bomb.a,gamemode=!spectator] run function bomb:sys/give
title @a times 5 50 10
title @a title {"text":"💣 라운드 시작","color":"gold","bold":true}
title @a subtitle {"text":"공격: 구역에 폭탄 설치 · 수비: 막거나 Shift로 해체","color":"gray"}
""")
    p.fn("bomb:stop", """
scoreboard players set #st bomb.tmp 0
function bomb:sys/clean_round
bossbar set bomb:bar visible false
""")
    p.fn("bomb:make_teams", """
team add atk {"text":"공격","color":"red"}
team add def {"text":"수비","color":"aqua"}
team modify atk color red
team modify def color aqua
team modify atk friendlyFire false
team modify def friendlyFire false
data modify storage bomb:cfg atk set value "atk"
data modify storage bomb:cfg def set value "def"
""")
    p.fn("bomb:join_atk", "team join atk @s")
    p.fn("bomb:join_def", "team join def @s")
    p.fn("bomb:teams", """
$data modify storage bomb:cfg atk set value "$(atk)"
$data modify storage bomb:cfg def set value "$(def)"
""")
    p.fn("bomb:time", """
$scoreboard players set #round bomb.tmp $(round)
$scoreboard players set #fuse bomb.tmp $(fuse)
$scoreboard players set #plant bomb.tmp $(plant)
$scoreboard players set #defuse bomb.tmp $(defuse)
""")
    p.fn("bomb:power", "$data modify storage bomb:cfg boom set value {kill:$(kill),hurt:$(hurt)}")
    p.fn("bomb:on_win", """
$data modify storage bomb:cfg wa set value {cmd:'$(atk)'}
$data modify storage bomb:cfg wd set value {cmd:'$(def)'}
""")
    p.fn("bomb:elim", "$scoreboard players set #elim bomb.tmp $(on)")
    p.fn("bomb:site", """
$kill @e[tag=bomb.sx_$(name)]
$execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:marker ~ ~ ~ {Tags:["bomb.site","bomb.sx_$(name)"],data:{name:"$(name)",r:$(r)}}
# locator-bar edition (#wpv t.sys 1, out/wp): the site shows on the locator bar (A gold, B aqua)
$execute if score #wpv t.sys matches 1 align xz positioned ~0.5 ~ ~0.5 run summon minecraft:armor_stand ~ ~1 ~ {Tags:["bomb.wp","bomb.sx_$(name)","bomb.wpnew"],Invisible:1b,Marker:1b,NoGravity:1b,Invulnerable:1b,Silent:1b}
attribute @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] minecraft:waypoint_transmit_range base set 100000
execute if entity @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] run waypoint modify @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] color gold
$data modify storage bomb:tmp wpn set value "$(name)"
execute if entity @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] if data storage bomb:tmp {wpn:"A"} run waypoint modify @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] style set tinp:site_0
execute if entity @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] if data storage bomb:tmp {wpn:"B"} run waypoint modify @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] style set tinp:site_1
execute if entity @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] if data storage bomb:tmp {wpn:"B"} run waypoint modify @e[type=minecraft:armor_stand,tag=bomb.wpnew,limit=1] color aqua
tag @e[type=minecraft:armor_stand,tag=bomb.wpnew] remove bomb.wpnew
$execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:text_display ~ ~2.5 ~ {Tags:["bomb.lbl","bomb.sx_$(name)"],billboard:"center",see_through:1b,text:{text:"💣 $(name)",color:"gold",bold:true},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[2f,2f,2f]}}
# 2026-12-24 (user report "폭파전이 아닌데 설치 구역이 떠"): the ring and the letter are no longer painted into the map
# floor; they are thin block displays that exist only with the site (bomb.sfx, removed with it)
$execute align xz positioned ~0.5 ~ ~0.5 run function bomb:sys/sfx_ring {r:$(r),name:"$(name)"}
execute if data storage bomb:tmp {wpn:"A"} align xz positioned ~0.5 ~ ~0.5 run function bomb:sys/sfx_a
execute if data storage bomb:tmp {wpn:"B"} align xz positioned ~0.5 ~ ~0.5 run function bomb:sys/sfx_b
""")
    p.fn("bomb:sys/sfx_ring", "\n".join(
        f'$execute rotated {i * 15} 0 positioned ^ ^ ^$(r) run summon minecraft:block_display ~-0.5 ~0.01 ~-0.5 {{Tags:["bomb.sfx","bomb.sx_$(name)"],block_state:{{id:"minecraft:orange_concrete"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1f,0.05f,1f]}}}}'
        for i in range(24)))
    for nm, rows in {'A': ['01110', '10001', '11111', '10001', '10001'], 'B': ['11110', '10001', '11110', '10001', '11110']}.items():
        cells = [(c - 2, r - 2) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "1"]
        p.fn(f"bomb:sys/sfx_{nm.lower()}", "\n".join(
            f'summon minecraft:block_display ~{dx - 0.5} ~0.01 ~{dz - 0.5} {{Tags:["bomb.sfx","bomb.sx_{nm}"],block_state:{{id:"minecraft:orange_concrete"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1f,0.05f,1f]}}}}'
            for dx, dz in cells))
    p.fn("bomb:site_remove", "$kill @e[tag=bomb.sx_$(name)]")
    p.fn("bomb:sites_clear", """
kill @e[type=minecraft:marker,tag=bomb.site]
kill @e[type=minecraft:text_display,tag=bomb.lbl]
kill @e[type=minecraft:armor_stand,tag=bomb.wp]
kill @e[type=minecraft:block_display,tag=bomb.sfx]
""")
    p.fn("bomb:show_score", "scoreboard objectives setdisplay sidebar bomb.win")
    p.fn("bomb:hide_score", "scoreboard objectives setdisplay sidebar")
    p.fn("bomb:reset_score", "scoreboard players reset * bomb.win")
    p.fn("bomb:set_score", """
$scoreboard players set 공격팀 bomb.win $(atk)
$scoreboard players set 수비팀 bomb.win $(def)
""")
    _help(p, "bomb", "폭탄전", [
        ("/function bomb:make_teams", "팀 atk(공격, 빨강) · def(수비, 파랑) 만들고 사용 · 들어가기: bomb:join_atk / bomb:join_def"),
        ('/function bomb:teams {atk:"red",def:"blue"}', "이미 있는 팀을 공격·수비로 쓰기"),
        ('/function bomb:site {name:"A",r:5}', "지금 위치에 설치 구역 (반지름 5칸) · site_remove · sites_clear"),
        ("/function bomb:start", "라운드 시작: 공격팀 한 명이 폭탄을 받음"),
        ('/function bomb:time {round:120,fuse:40,plant:4,defuse:7}', "라운드 · 폭발까지 · 설치 · 해체 시간(초)"),
        ('/function bomb:on_win {atk:"say 공격 승리",def:"say 수비 승리"}', "이긴 쪽에 따라 명령 실행 (/ 없이)"),
        ('/function bomb:power {kill:6,hurt:12}', "폭발: 6칸 안 즉사 · 12칸 안 피해 10"),
        ('/function bomb:elim {on:1}', "한 팀이 모두 관전 모드면 상대 승리 (0 = 끄기)"),
        ("/function bomb:show_score", "사이드바에 승리 수 · hide_score · reset_score · bomb:stop 라운드 중지"),
        ("조작", "설치: 폭탄을 들고 구역 안에서 Shift(또는 우클릭)를 누르고 있기 · 해체: 수비가 폭탄 옆에서 Shift"),
    ])


# ====================================================================== mode
# 2026-12-15 (user request): battle royale = 결투전, team match = 섬멸전, bomb = 돌파전, skill PvP = 스킬 일반 데스매치
MODES = {1: "개인 데스매치", 2: "팀 데스매치", 3: "섬멸전", 4: "무작위 능력 모드", 5: "돌파전", 6: "무작위 능력 모드", 7: "스킬 일반 데스매치", 8: "스킬 더블 결투전",
         9: "증강 모드 결투전", 10: "증강 모드 데스매치", 11: "슈퍼믹스 모드"}
# requested mode numbers that start another mode with flags (mode:start): title shown instead of MODES
REQ_TITLES = {12: "스킬 돌파전", 13: "스킬 일반 결투전", 14: "스킬 일반 결투전", 15: "믹스 모드 결투전", 16: "믹스 모드 결투전",
              18: "하드코어 결투전", 19: "스타트업 모드", 20: "스킬 더블 데스매치",
              # 2026-12-15 (user request): 21 step-up deathmatch, 22 sniper deathmatch (name ours), 23 / 24 casual 결투전
              21: "스텝업", 22: "저격수 대결", 23: "투핸드 모드", 24: "투핸드 모드",
              # 2026-12-16 (user request): duo versions and the classic 결투전 (no skills, no augments)
              32: "하드코어 결투전", 33: "스킬 더블 결투전", 34: "증강 모드 결투전", 35: "일반 결투전", 36: "일반 결투전"}
# team battle royale (#mode 6): duo / squad make ceil(players / size) teams, up to 8
TEAMS = [("md_red", "레드", "red"), ("md_blue", "블루", "blue"), ("md_green", "그린", "green"), ("md_yellow", "옐로", "yellow"),
         ("md_aqua", "아쿠아", "aqua"), ("md_purple", "퍼플", "light_purple"), ("md_gold", "골드", "gold"), ("md_white", "화이트", "white")]
LOBBY = (-300, 150, -300)
# lobby stations: id, label, line 2, block under the label, colour
STATIONS = [("mode", "⚔ 모드 선택", "결투 모드 · 대결 모드 · 협동 모드", "gold_block", "gold"),
            ("kit", "⚔ 키트 고르기", "섬멸전 · 돌파전 장비", "iron_block", "white"),
            ("range", "🎯 사격장", "표적 · 피해량 · 무한 탄약", "target", "red"),
            ("help", "? 도움말", "모드 · 명령어", "quartz_block", "gray"),
            ("credits", "📜 크레딧", "There Is No Player · 만든 사람", "chiseled_quartz_block", "aqua"),
            ("tut", "📘 튜토리얼", "간단 · 심화 · 고급 세 코스", "lapis_block", "blue"),
            ("armory", "🗄 무기고", "총마다 부착물 저장", "smithing_table", "gold")]   # 2026-12-24 (gen/attach.py)
# shooting range (2026-12-14): a lane hall north of the lobby; stations at the back wall (built by mode:sys/range_build)
RX0, RX1, RZ0, RZ1, RY, RYC = -345, -255, -500, -403, 150, 180
RSTATIONS = [("rexit", "🏠 로비로", "메인 로비로 돌아가기", -309),
             ("rgun", "🔫 무기 고르기", "118종 · 무료", -303),
             ("rsk", "✦ 스킬 고르기", "훈련장에서는 횟수 무한", -297),
             ("rreset", "↺ 기록 지우기", "명중 · 헤드샷 · 누적", -291),
             ("rmq", "↺ 마네킹 초기화", "모든 표적 · 마네킹을 처음 자리로", -285)]
# 2026-12-15 (user request): attack zone (west back corner): mannequins md.ratk shoot a player standing inside the
# red lines, stop when he leaves; killable mannequins md.rkl (east back corner, 20 HP, TINP range/khit) come back 3 s
# after they fall (spawner markers md.rks)
RAZ = (-344, -418, -318, -404)          # x0, z0, x1, z1 of the attack zone
RATK = [(-340.5, -420.5), (-331.5, -420.5), (-322.5, -420.5)]
RKL = [(-280.5, -415.5), (-274.5, -415.5), (-268.5, -415.5), (-262.5, -415.5)]


def _range_build():
    """Shooting range + skill training hall (2026-12-15). Lanes in the middle, skill areas on both sides."""
    out = ["kill @e[tag=md.rng]"]
    mqs = []      # every mannequin: mode:sys/range_mq (also the "↺ 마네킹 초기화" station)

    def fills(x0, y0, z0, x1, y1, z1, blk):
        area = (x1 - x0 + 1) * (z1 - z0 + 1)
        step = max(1, 32768 // area)
        y = y0
        while y <= y1:
            ye = min(y1, y + step - 1)
            out.append(f"fill {x0} {y} {z0} {x1} {ye} {z1} {blk}")
            y = ye + 1

    def mq(x, y, z, mv=False):
        tags = '"md.rng","md.rmv","t.rtg","t.tgt"' if mv else '"md.rng","t.rtg","t.tgt"'
        mqs.append(f"summon minecraft:mannequin {x} {y} {z} {{Tags:[{tags}],Invulnerable:1b,NoGravity:1b,immovable:1b,hide_description:1b,Rotation:[0f,0f]}}")

    def td(x, y, z, title, sub, col="yellow", sc=1.5):
        txt = f'{{text:"{title}",color:"{col}",bold:true}}' if not sub else f'[{{text:"{title}",color:"{col}",bold:true}},{{text:"\\n{sub}",color:"gray",bold:false}}]'
        out.append(f'summon minecraft:text_display {x} {y} {z} {{Tags:["md.rng"],billboard:"center",background:0,shadow:1b,brightness:{{sky:15,block:15}},text:{txt},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[{sc}f,{sc}f,{sc}f]}}}}')

    # shell: clear, floor, walls, ceiling (fills split to stay under the 32768-block limit)
    fills(RX0, RY, RZ0, RX1, RYC + 1, RZ1, "minecraft:air")
    fills(RX0, RY, RZ0, RX1, RY, RZ1, "minecraft:polished_deepslate")
    fills(RX0 + 1, RY, RZ0 + 1, RX1 - 1, RY, RZ1 - 1, "minecraft:smooth_stone")
    for x0, z0, x1, z1, blk in ((RX0, RZ0, RX0, RZ1, "light_gray_concrete"), (RX1, RZ0, RX1, RZ1, "light_gray_concrete"),
                                (RX0, RZ1, RX1, RZ1, "light_gray_concrete"), (RX0, RZ0, RX1, RZ0, "gray_concrete")):
        fills(x0, RY + 1, z0, x1, RYC - 1, z1, f"minecraft:{blk}")
        fills(x0, RY + 1, z0, x1, RY + 1, z1, "minecraft:polished_deepslate")
    fills(RX0, RYC, RZ0, RX1, RYC, RZ1, "minecraft:smooth_stone")
    fills(RX0, RYC + 1, RZ0, RX1, RYC + 1, RZ1, "minecraft:barrier")
    for x in range(RX0 + 5, RX1 - 2, 9):
        for z in range(RZ0 + 5, RZ1 - 2, 9):
            out.append(f"setblock {x} {RYC} {z} minecraft:sea_lantern")
    # lanes (x -310..-290): firing line at z -412, distance lines, the old targets
    fills(-310, RY, RZ1 - 8, -290, RY, RZ1 - 1, "minecraft:polished_andesite")
    fills(-311, RY, RZ0 + 1, -311, RY, RZ1 - 10, "minecraft:light_gray_concrete")
    fills(-289, RY, RZ0 + 1, -289, RY, RZ1 - 10, "minecraft:light_gray_concrete")
    fills(-310, RY + 1, -412, -290, RY + 1, -412, "minecraft:polished_andesite_slab")
    lanes = {10: (-305.5, -299.5, -293.5), 20: (-302.5, -296.5), 30: (-305.5, -299.5, -293.5), 45: (-302.5, -296.5),
             60: (-299.5,), 80: (-302.5, -296.5)}
    for m, xs in lanes.items():
        z = -412 - m
        fills(-310, RY, z, -290, RY, z, "minecraft:yellow_concrete")
        td(-310.4, RY + 3, z + 0.5, f"{m}m", "")
        td(-288.6, RY + 3, z + 0.5, f"{m}m", "")
        for x in xs:
            mq(x, RY + 1, z + 0.5)
    mq(-305.75, RY + 1, -436.5, mv=True)
    # skill areas: platforms (rocket jump / grapple / shockwave), cover walls, target groups. East mirrors west (x' = -600 - x)
    plats = [(-337, -424, 8), (-327, -454, 15), (-339, -484, 22), (-320, -490, 11)]
    for side in (1, -1):
        X = (lambda x: x) if side == 1 else (lambda x: -600 - x)
        for px, pz, h in plats:
            cx = X(px)
            fills(cx - 1, RY + 1, pz - 1, cx + 1, RY + h - 1, pz + 1, "minecraft:stone_bricks")
            fills(cx - 3, RY + h, pz - 3, cx + 3, RY + h, pz + 3, "minecraft:polished_blackstone")
            fills(cx - 3, RY + h + 1, pz - 3, cx + 3, RY + h + 1, pz + 3, "minecraft:polished_blackstone_wall")
            fills(cx - 2, RY + h + 1, pz - 2, cx + 2, RY + h + 1, pz + 2, "minecraft:air")
            mq(cx + 0.5, RY + h + 1, pz + 0.5)
            td(cx + 0.5, RY + h + 4, pz + 0.5, f"{h}칸", "", "aqua", 1.2)
        # cover walls (3 high) with a target behind each
        for wx0, wx1, wz in ((-336, -330, -466), (-324, -318, -474), (-342, -336, -446)):
            a, b = sorted((X(wx0), X(wx1)))
            fills(a, RY + 1, wz, b, RY + 3, wz, "minecraft:stone_bricks")
            mq((a + b) / 2 + 0.5, RY + 1, wz - 2.5)
        # a crowd (area skills, chain lightning, gas, air strike)
        for dx, dz in ((0, 0), (2, 1), (-2, 1), (1, -2), (-1, -2), (0, 3)):
            mq(X(-328) + dx + 0.5, RY + 1, -436 + dz + 0.5)
        # far wall group
        for dx in (-4, 0, 4):
            mq(X(-330) + dx + 0.5, RY + 1, RZ0 + 3.5)
    td(-328, RY + 6, RZ1 - 6, "✦ 스킬 훈련장", "발판 위 표적은 로켓 점프 · 그래플 훅 · 충격파로 · 가운데 무리는 범위 스킬", "light_purple", 1.4)
    td(-272, RY + 6, RZ1 - 6, "✦ 스킬 훈련장", "엄폐물 뒤 표적 · 맞은편 발판 · 천장까지 30칸", "light_purple", 1.4)
    # light: invisible light rows (2026-12-24 user report "사격장이 부분적으로 어두워": the hall is 30 high with a
    # ceiling, so no sky light; rows only at +4 / +18 left the top third and the ceiling at light 8..10) - now rows
    # every 4 blocks across, at +3, +9, +15, +21, +27 (just under the ceiling), and along both side walls
    for h in (3, 9, 15, 21, 27):
        for x in range(RX0 + 2 + (h // 3) % 2 * 2, RX1, 4):
            out.append(f"fill {x} {RY + h} {RZ0 + 1} {x} {RY + h} {RZ1 - 1} minecraft:light[level=15] replace minecraft:air")
        for xw in (RX0 + 1, RX1 - 1):
            out.append(f"fill {xw} {RY + h} {RZ0 + 1} {xw} {RY + h} {RZ1 - 1} minecraft:light[level=15] replace minecraft:air")
    # stations at the back wall
    # 2026-12-25 (user report "엇나간 상호작용 블럭"): on block centres (x + 0.5), not on block edges
    for sid, label, sub, x in RSTATIONS:
        x = x + 0.5
        out.append(f'summon minecraft:block_display {x - 0.4} {RY + 1} {RZ1 - 1.9} {{Tags:["md.rng"],block_state:{{id:"minecraft:target"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.8f,0.8f,0.8f]}}}}')
        out.append(f'summon minecraft:interaction {x} {RY + 1} {RZ1 - 1.5} {{Tags:["md.rng","md.lb","md.lb{sid}"],width:1.4f,height:2.2f,response:1b}}')
        out.append(f'summon minecraft:text_display {x} {RY + 2.7} {RZ1 - 1.5} {{Tags:["md.rng"],billboard:"center",background:1073741824,shadow:1b,brightness:{{sky:15,block:15}},text:[{{text:"{label}",color:"gold",bold:true}},{{text:"\\n{sub}",color:"gray",bold:false}}],transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.85f,0.85f,0.85f]}}}}')
    td(-299.5, RY + 6, -411.5, "🎯 사격장 · 스킬 훈련장", "표적은 죽지 않아요 · 피해량이 떠올라요 · 25m 표적은 움직여요 · 탄약과 스킬 횟수 무한", "gold", 1.6)
    # attack zone: red lines on the floor, attackers just north of it facing south
    x0, z0, x1, z1 = RAZ
    for a in ((x0, z0, x1, z0), (x0, z1, x1, z1), (x0, z0, x0, z1), (x1, z0, x1, z1)):
        fills(a[0], RY, a[1], a[2], RY, a[3], "minecraft:red_concrete")
    for x, z in RATK:
        mqs.append(f'summon minecraft:mannequin {x} {RY + 1} {z} {{Tags:["md.rng","md.ratk","t.rtg","t.tgt"],Invulnerable:1b,NoGravity:1b,immovable:1b,hide_description:1b,Rotation:[0f,0f],CustomName:{{text:"⚔ 반격",color:"red",bold:true}},CustomNameVisible:1b}}')
    td((x0 + x1) / 2 + 0.5, RY + 4.2, z0 - 3.5, "⚔ 반격 마네킹", "빨간 선 안에 들어오면 나를 쏨 · 나가면 멈춤 · 체력 3칸 이하면 쏘지 않음", "red", 1.3)
    # killable mannequins: spawner markers (the mannequin itself is summoned by mode:sys/rk_spawn)
    for x, z in RKL:
        mqs.append(f'summon minecraft:marker {x} {RY + 1} {z} {{Tags:["md.rng","md.rks"]}}')
    mqs.append("execute as @e[type=minecraft:marker,tag=md.rks] at @s run function mode:sys/rk_spawn")
    td(-271.5, RY + 4.2, -411.5, "❤ 체력 마네킹", "체력 20 · 쓰러뜨리면 3초 뒤 다시 나와요", "green", 1.3)
    out.append("function mode:sys/range_mq")
    return "\n".join(out) + "\n", "\n".join(["kill @e[type=minecraft:mannequin,tag=md.rng]", "kill @e[type=minecraft:marker,tag=md.rks]",
                                                "scoreboard players set #rmt md.tmp 0"] + mqs) + "\n"


# credits room (2026-12-15 user request): south of the lobby, x CX0..CX1, z CZ0 (screen wall) .. CZ1 (entrance)
CX0, CX1, CZ0, CZ1, CY, CYC = -314, -286, -266, -236, 150, 162
CSTATIONS = [("cexit", "🏠 로비로", "메인 로비로 돌아가기", -300)]
# tutorial (2026-12-24: three courses, gen/tutorial.py); its exit pedestals (md.lbtexit) go through lb_click
TSTATIONS = [("texit", "🏠 나가기", "튜토리얼을 그만두고 로비로", 0)]


CREDITS_BODY = ["AI를 응용하여 예전에 만들었던 배틀로얄 시리즈를 새롭게 개편 시켰습니다.",      # 2026-12-25 user text
                "버그가 많을수도 있으나 최대한 전부 찾아서 해결하려고 노력하고 있습니다.",
                "오늘도 플레이 해주셔서 감사합니다."]
CLAUDE_COL = "#D97757"


def _credits_build():
    """Credits room: title / version / authors and the author's note on the north wall, player heads of Jukchang
    and Claude on pedestals, an exit station by the entrance."""
    out = ["kill @e[tag=md.crd]"]
    NL = "\\n"

    def td(x, y, z, comp, sc, width=200, bg=0):
        out.append(f'summon minecraft:text_display {x} {y} {z} {{Tags:["md.crd"],billboard:"vertical",alignment:"center",'
                   f'line_width:{width},background:{bg},shadow:1b,brightness:{{sky:15,block:15}},text:{comp},'
                   f'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[{sc}f,{sc}f,{sc}f]}}}}')

    out += [f"fill {CX0} {CY} {CZ0} {CX1} {CYC + 1} {CZ1} minecraft:air",
            f"fill {CX0} {CY} {CZ0} {CX1} {CY} {CZ1} minecraft:polished_blackstone",
            f"fill {CX0 + 1} {CY} {CZ0 + 1} {CX1 - 1} {CY} {CZ1 - 1} minecraft:black_concrete",
            f"fill {CX0} {CY + 1} {CZ0} {CX1} {CYC - 1} {CZ1} minecraft:polished_blackstone_bricks hollow",
            f"fill {CX0} {CY + 1} {CZ0} {CX1} {CY + 1} {CZ1} minecraft:chiseled_polished_blackstone hollow",
            f"fill {CX0} {CYC - 1} {CZ0} {CX1} {CYC - 1} {CZ1} minecraft:gilded_blackstone hollow",
            f"fill {CX0 + 1} {CY + 1} {CZ0 + 1} {CX1 - 1} {CYC - 1} {CZ1 - 1} minecraft:air",
            f"fill {CX0} {CYC} {CZ0} {CX1} {CYC} {CZ1} minecraft:smooth_quartz",
            f"fill {CX0} {CYC + 1} {CZ0} {CX1} {CYC + 1} {CZ1} minecraft:barrier",
            # gold-edged aisle from the entrance to the pedestals
            f"fill -302 {CY} {CZ0 + 11} -298 {CY} {CZ1 - 1} minecraft:gold_block",
            f"fill -301 {CY} {CZ0 + 11} -299 {CY} {CZ1 - 1} minecraft:smooth_quartz",
            # the screen: a dark glass panel on the north wall
            f"fill {CX0 + 3} {CY + 2} {CZ0 + 1} {CX1 - 3} {CYC - 2} {CZ0 + 1} minecraft:black_stained_glass"]
    for x in range(CX0 + 4, CX1 - 1, 6):
        for z in range(CZ0 + 4, CZ1 - 1, 6):
            out.append(f"setblock {x} {CYC} {z} minecraft:sea_lantern")
    out.append(f"fill {CX0 + 1} {CY + 5} {CZ0 + 3} {CX1 - 1} {CY + 5} {CZ1 - 1} minecraft:light[level=12] replace minecraft:air")
    zt = CZ0 + 2.6
    td(-299.5, CY + 8.4, zt, '{text:"There Is No Player",color:"aqua",bold:true}', 3.2, 300)
    td(-299.5, CY + 7.3, zt, '{text:"Ver. 1.1.0",color:"gold",bold:true}', 1.8)
    td(-299.5, CY + 6.2, zt, '[{text:"Made By ",color:"gray"},{text:"Jukchang",color:"white",bold:true},'
                             '{text:"     Map by ",color:"gray"},{text:"Claude",color:"' + CLAUDE_COL + '",bold:true}]', 1.4, 400)
    body = ",".join('{text:"' + (NL if i else "") + t + '",color:"white"}' for i, t in enumerate(CREDITS_BODY))
    td(-299.5, CY + 3.6, zt, "[" + body + "]", 1.0, 380, 1073741824)
    td(-299.5, CY + 2.5, zt, "{text:'Jukchang \"KIM\" 올림',color:\"gold\",italic:true}", 1.2)
    # player heads on pedestals (rotation 0 = facing south, toward the entrance)
    for x, name, col in ((-304, "Jukchang", "white"), (-296, "Claude", CLAUDE_COL)):
        out += [f"fill {x - 1} {CY} {CZ0 + 7} {x + 1} {CY} {CZ0 + 9} minecraft:gold_block",
                f"setblock {x} {CY + 1} {CZ0 + 8} minecraft:quartz_pillar",
                f"setblock {x} {CY + 2} {CZ0 + 8} minecraft:chiseled_quartz_block",
                f'setblock {x} {CY + 3} {CZ0 + 8} minecraft:player_head[rotation=8]{{profile:{{name:"{name}"}}}}']
        td(x + 0.5, CY + 4.4, CZ0 + 8.5, f'{{text:"{name}",color:"{col}",bold:true}}', 1.0)
    for sid, label, sub, x in CSTATIONS:
        x = x + 0.5                     # 2026-12-25: block centre, in the middle of the gold aisle (-301..-299)
        out.append(f'summon minecraft:block_display {x - 0.4} {CY + 1} {CZ1 - 1.9} {{Tags:["md.crd"],block_state:{{id:"minecraft:chiseled_quartz_block"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.8f,0.8f,0.8f]}}}}')
        out.append(f'summon minecraft:interaction {x} {CY + 1} {CZ1 - 1.5} {{Tags:["md.crd","md.lb","md.lb{sid}"],width:1.4f,height:2.2f,response:1b}}')
        out.append(f'summon minecraft:text_display {x} {CY + 2.7} {CZ1 - 1.5} {{Tags:["md.crd"],billboard:"center",background:1073741824,shadow:1b,brightness:{{sky:15,block:15}},text:[{{text:"{label}",color:"gold",bold:true}},{{text:"{NL}{sub}",color:"gray",bold:false}}],transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.85f,0.85f,0.85f]}}}}')
    return "\n".join(out) + "\n"


def mode(p):
    _base(p, "mode", *PACKS["mode"][1:])
    lx, ly, lz = LOBBY
    p.fn("mode:sys/load", f"""
scoreboard objectives add md.tmp dummy
# read from the infection pack (#st inf.tmp); adding an existing objective changes nothing
scoreboard objectives add inf.tmp dummy
scoreboard objectives add cq.tmp dummy
scoreboard objectives add df.tmp dummy
scoreboard objectives add md.dc deathCount
# 탈출 모드: right-click with the key (2026-12-15)
scoreboard objectives add md.ku minecraft.used:minecraft.carrot_on_a_stick
scoreboard objectives add md.ect dummy
scoreboard objectives add md.eid dummy
# 2026-12-15 new modes: step-up given level (md.sw), casual revival used (md.cl); the TINP airship state
scoreboard objectives add md.sw dummy
scoreboard objectives add md.cl dummy
scoreboard objectives add md.bpl dummy
scoreboard objectives add t.ship dummy
execute unless score #gsnp md.tmp matches 1.. run scoreboard players set #gsnp md.tmp 20
scoreboard objectives add md.k playerKillCount
scoreboard objectives add md.rsp dummy
scoreboard objectives add md.dt minecraft.custom:minecraft.damage_taken
scoreboard objectives add md.rkt dummy
scoreboard objectives add t.rhp dummy
scoreboard objectives add t.dbl dummy
scoreboard objectives add t.tmp dummy
scoreboard objectives add md.reg dummy
scoreboard objectives add t.sys dummy
execute unless score #st md.tmp matches 1..2 run function mode:sys/skill_free
scoreboard objectives add md.act trigger
scoreboard objectives add md.gf trigger
scoreboard objectives add md.gt trigger
scoreboard objectives add md.gs trigger
scoreboard objectives add md.gw trigger
scoreboard objectives add md.gm trigger
function mode:sys/rules_init
scoreboard players set #1200 md.tmp 1200
execute unless score #gtm md.tmp matches 1.. run scoreboard players set #gtm md.tmp 1
execute unless score #tlm md.tmp matches 0.. run scoreboard players set #tlm md.tmp 10
scoreboard objectives add md.tk dummy {{"text":"팀 킬","color":"gold","bold":true}}
scoreboard objectives modify md.k displayname {{"text":"킬","color":"gold","bold":true}}
# 2026-12-16 (user request): the step-up sidebar shows the step (1..25), not kills
scoreboard objectives add md.stl dummy {{"text":"📈 스텝업 단계","color":"green","bold":true}}
scoreboard players set #2 md.tmp 2
scoreboard players set #4 md.tmp 4
scoreboard players set #6 md.tmp 6
scoreboard players set #20 md.tmp 20
scoreboard objectives add md.gid dummy
scoreboard objectives add md.gpid dummy
{chr(10).join(f'team add {t} {{"text":"{ko}","color":"{c}"}}{chr(10)}team modify {t} color {c}{chr(10)}team modify {t} friendlyFire false' for t, ko, c in TEAMS)}
execute unless score #init md.tmp matches 1 run function mode:sys/first
scoreboard objectives add md.left minecraft.custom:minecraft.leave_game
forceload add {lx - 20} {lz - 20} {lx + 20} {lz + 20}
forceload add {RX0 - 1} {RZ0 - 1} {RX1 + 1} {RZ1 + 1}
forceload add {CX0 - 1} {CZ0 - 1} {CX1 + 1} {CZ1 + 1}
# 2026-12-24: the three-course tutorial (gen/tutorial.py)
function mode:sys/tut_load
scoreboard players set #lbok md.tmp 0
schedule function mode:sys/lobby 3s replace
""")
    p.fn("mode:sys/first", """
scoreboard players set #init md.tmp 1
scoreboard players set #mode md.tmp 0
scoreboard players set #st md.tmp 0
scoreboard players set #gffa md.tmp 25
scoreboard players set #gtdm md.tmp 50
scoreboard players set #brm md.tmp 600
scoreboard players set #gsk md.tmp 15
scoreboard players set #gtm md.tmp 1
scoreboard players set #tlm md.tmp 10
""")
    # ---- main lobby (2026-12-14): a 33 x 33 hall with stations (interaction + label) for every menu
    R = 16
    st = []
    for i, (sid, label, sub, blk, color) in enumerate(STATIONS):
        # 2026-12-15 (user request): the first station (mode select) is in front of where players arrive
        # (they stand at lz + 4 facing north, -z), the rest go round from there
        a = -math.pi / 2 + i * 2 * math.pi / len(STATIONS)
        sx, sz = round(lx + 10 * math.cos(a)) + 0.5, round(lz + 10 * math.sin(a)) + 0.5
        st.append(f'summon minecraft:block_display {sx - 0.5} {ly + 1} {sz - 0.5} {{Tags:["md.lbe"],block_state:{{id:"minecraft:{blk}"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0.1f,0f,0.1f],scale:[0.8f,0.8f,0.8f]}}}}')
        st.append(f'summon minecraft:interaction {sx} {ly + 1} {sz} {{Tags:["md.lbe","md.lb","md.lb{sid}"],width:1.4f,height:2.2f,response:1b}}')
        st.append(f'summon minecraft:text_display {sx} {ly + 2.7} {sz} {{Tags:["md.lbe"],billboard:"center",background:1073741824,shadow:1b,brightness:{{sky:15,block:15}},text:[{{text:"{label}",color:"{color}",bold:true}},{{text:"\\n{sub}",color:"gray",bold:false}}],transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.9f,0.9f,0.9f]}}}}')
    p.fn("mode:sys/lobby", f"""
fill {lx - R} {ly} {lz - R} {lx + R} {ly + 12} {lz + R} minecraft:air
fill {lx - R} {ly} {lz - R} {lx + R} {ly} {lz + R} minecraft:polished_deepslate
fill {lx - R + 1} {ly} {lz - R + 1} {lx + R - 1} {ly} {lz + R - 1} minecraft:smooth_quartz
fill {lx - 12} {ly} {lz - 12} {lx + 12} {ly} {lz + 12} minecraft:polished_deepslate hollow
fill {lx - 5} {ly} {lz - 5} {lx + 5} {ly} {lz + 5} minecraft:cyan_terracotta
fill {lx - 4} {ly} {lz - 4} {lx + 4} {ly} {lz + 4} minecraft:smooth_quartz
fill {lx - 1} {ly} {lz - 1} {lx + 1} {ly} {lz + 1} minecraft:sea_lantern
fill {lx - R} {ly + 1} {lz - R} {lx + R} {ly + 5} {lz + R} minecraft:smooth_quartz hollow
fill {lx - R} {ly + 1} {lz - R} {lx + R} {ly + 1} {lz + R} minecraft:polished_deepslate hollow
fill {lx - R} {ly + 3} {lz - R} {lx + R} {ly + 3} {lz + R} minecraft:sea_lantern hollow
fill {lx - R} {ly + 6} {lz - R} {lx + R} {ly + 6} {lz + R} minecraft:smooth_quartz_slab hollow
fill {lx - R} {ly + 7} {lz - R} {lx + R} {ly + 30} {lz + R} minecraft:barrier hollow
fill {lx - R + 1} {ly + 1} {lz - R + 1} {lx + R - 1} {ly + 5} {lz + R - 1} minecraft:air
fill {lx - R + 1} {ly + 7} {lz - R + 1} {lx + R - 1} {ly + 29} {lz + R - 1} minecraft:air
fill {lx - R + 1} {ly + 30} {lz - R + 1} {lx + R - 1} {ly + 30} {lz + R - 1} minecraft:barrier
# 2026-12-25 (user request "로비의 벽을 유리가 아니라 다른걸로, 어둡지 않게 조명도"): quartz walls with pillars and a
# sea-lantern band at eye height, light blocks at two heights
fill {lx + -16} {ly + 1} {lz + -16} {lx + -16} {ly + 5} {lz + -16} minecraft:quartz_pillar
fill {lx + -16} {ly + 1} {lz + 16} {lx + -16} {ly + 5} {lz + 16} minecraft:quartz_pillar
fill {lx + -8} {ly + 1} {lz + -16} {lx + -8} {ly + 5} {lz + -16} minecraft:quartz_pillar
fill {lx + -8} {ly + 1} {lz + 16} {lx + -8} {ly + 5} {lz + 16} minecraft:quartz_pillar
fill {lx + 0} {ly + 1} {lz + -16} {lx + 0} {ly + 5} {lz + -16} minecraft:quartz_pillar
fill {lx + 0} {ly + 1} {lz + 16} {lx + 0} {ly + 5} {lz + 16} minecraft:quartz_pillar
fill {lx + 8} {ly + 1} {lz + -16} {lx + 8} {ly + 5} {lz + -16} minecraft:quartz_pillar
fill {lx + 8} {ly + 1} {lz + 16} {lx + 8} {ly + 5} {lz + 16} minecraft:quartz_pillar
fill {lx + 16} {ly + 1} {lz + -16} {lx + 16} {ly + 5} {lz + -16} minecraft:quartz_pillar
fill {lx + 16} {ly + 1} {lz + 16} {lx + 16} {ly + 5} {lz + 16} minecraft:quartz_pillar
fill {lx + -16} {ly + 1} {lz + -8} {lx + -16} {ly + 5} {lz + -8} minecraft:quartz_pillar
fill {lx + -16} {ly + 1} {lz + 0} {lx + -16} {ly + 5} {lz + 0} minecraft:quartz_pillar
fill {lx + -16} {ly + 1} {lz + 8} {lx + -16} {ly + 5} {lz + 8} minecraft:quartz_pillar
fill {lx + 16} {ly + 1} {lz + -8} {lx + 16} {ly + 5} {lz + -8} minecraft:quartz_pillar
fill {lx + 16} {ly + 1} {lz + 0} {lx + 16} {ly + 5} {lz + 0} minecraft:quartz_pillar
fill {lx + 16} {ly + 1} {lz + 8} {lx + 16} {ly + 5} {lz + 8} minecraft:quartz_pillar
fill {lx - R + 1} {ly + 4} {lz - R + 1} {lx + R - 1} {ly + 4} {lz + R - 1} minecraft:light[level=15] replace minecraft:air
fill {lx - R + 1} {ly + 2} {lz - R + 1} {lx + R - 1} {ly + 2} {lz - R + 1} minecraft:light[level=15] replace minecraft:air
fill {lx - R + 1} {ly + 2} {lz + R - 1} {lx + R - 1} {ly + 2} {lz + R - 1} minecraft:light[level=15] replace minecraft:air
fill {lx - R + 1} {ly + 2} {lz - R + 1} {lx - R + 1} {ly + 2} {lz + R - 1} minecraft:light[level=15] replace minecraft:air
fill {lx + R - 1} {ly + 2} {lz - R + 1} {lx + R - 1} {ly + 2} {lz + R - 1} minecraft:light[level=15] replace minecraft:air
{chr(10).join(f"setblock {lx + dx} {ly} {lz + dz} minecraft:sea_lantern" for dx in range(-14, 15, 7) for dz in range(-14, 15, 7) if abs(dx) == 14 or abs(dz) == 14)}
setblock {lx} {ly - 1} {lz} minecraft:barrel
kill @e[tag=md.lbe]
summon minecraft:text_display {lx} {ly + 6.5} {lz} {{Tags:["md.lbe"],billboard:"center",background:0,shadow:1b,brightness:{{sky:15,block:15}},text:[{{text:"There Is No Player",color:"aqua",bold:true}},{{text:"\\nVer. 1.1.0",color:"gold",bold:true}}],transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[2.5f,2.5f,2.5f]}}}}
summon minecraft:text_display {lx} {ly + 3.2} {lz - R + 1.2} {{Tags:["md.lbe"],billboard:"vertical",background:1073741824,shadow:1b,brightness:{{sky:15,block:15}},text:[{{text:"There Is No Player",color:"aqua",bold:true}},{{text:"\\nVersion 1.1.0 / Season ReStart",color:"gold",bold:false}}],transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[2.2f,2.2f,2.2f]}}}}
{chr(10).join(st)}
function mode:sys/range_build
function mode:sys/credits_build
function mode:sys/tut_build
scoreboard players set #lbok md.tmp 1
""")
    # shooting range + skill training hall (2026-12-15 user request: room for skills and rocket jumps, a ceiling).
    # x RX0..RX1, z RZ0 (far wall) .. RZ1 (back wall), floor RY, ceiling RYC. Lanes in the middle (x -310..-290),
    # skill areas with platforms, cover and target groups on both sides. Every target is a mannequin (t.rtg).
    _rb, _rmq = _range_build()
    p.fn("mode:sys/range_build", _rb)
    p.fn("mode:sys/range_mq", _rmq)
    p.fn("mode:sys/lb_rmq", """
function mode:sys/range_mq
tellraw @s {"text":"↺ 사격장 마네킹을 모두 처음 자리로 되돌렸어요","color":"yellow"}
playsound minecraft:block.beacon.activate player @s ~ ~ ~ 0.6 1.5
""")
    p.fn("mode:sys/rk_spawn", f"""
summon minecraft:mannequin ~ ~ ~ {{Tags:["md.rng","md.rkl","t.rtg","t.tgt","md.rknew"],Invulnerable:1b,NoGravity:1b,immovable:1b,hide_description:1b,Rotation:[0f,0f],CustomName:{{text:"❤ 20.0",color:"red",bold:true}},CustomNameVisible:1b}}
scoreboard players set @e[type=minecraft:mannequin,tag=md.rknew] t.rhp 200
tag @e[type=minecraft:mannequin,tag=md.rknew] remove md.rknew
scoreboard players set @s md.rkt 0
particle minecraft:totem_of_undying ~ ~1 ~ 0.3 0.6 0.3 0.2 15 normal @a
""")
    p.fn("mode:sys/rk_wait", """
scoreboard players add @s md.rkt 1
execute if score @s md.rkt matches 3.. run function mode:sys/rk_spawn
""")
    # attacker: the nearest player inside the zone (and above 3 hearts) gets shot with TINP's own raycast
    ax0, az0, ax1, az1 = RAZ
    zsel = f"x={ax0},y={RY - 1},z={az0},dx={ax1 - ax0},dy=12,dz={az1 - az0}"
    p.fn("mode:sys/ratk", f"""
tag @a remove md.rtg2
tag @a[tag=md.inr,gamemode=!spectator,{zsel},sort=nearest,limit=1] add md.rtg2
execute unless entity @a[tag=md.rtg2] run return 0
execute store result score #h md.tmp run data get entity @a[tag=md.rtg2,limit=1] Health
execute if score #h md.tmp matches ..6 run return 0
execute store result score #rr md.tmp run random value 1..3
execute if score #rr md.tmp matches 1 run return 0
tp @s ~ ~ ~ facing entity @a[tag=md.rtg2,limit=1] feet
tag @s add t.shooter
scoreboard players set #skd t.tmp 0
scoreboard players set #range t.tmp 160
scoreboard players set #pc t.tmp 1
scoreboard players set #fx t.tmp 0
scoreboard players set #tr t.tmp 0
scoreboard players set #steam t.tmp 0
scoreboard players set #anyhit t.tmp 0
scoreboard players set #headhit t.tmp 0
scoreboard players set #dmg t.tmp 20
scoreboard players set #head t.tmp 30
execute store result score #rr md.tmp run random value 1..3
execute if score #rr md.tmp matches 1 anchored eyes positioned ^ ^ ^0.8 facing entity @a[tag=md.rtg2,limit=1] eyes rotated ~3 ~2 run function tinp:shot/start
execute unless score #rr md.tmp matches 1 anchored eyes positioned ^ ^ ^0.8 facing entity @a[tag=md.rtg2,limit=1] eyes run function tinp:shot/start
tag @s remove t.shooter
particle minecraft:small_flame ^ ^1.4 ^0.6 0 0 0 0.01 2 normal @a
playsound minecraft:entity.firework_rocket.blast hostile @a ~ ~ ~ 1 1.5
tag @a remove md.rtg2
""")
    p.fn("mode:range", f"""
execute if score #st md.tmp matches 1..2 if entity @s[tag=md.in,tag=!md.out] run return run tellraw @s {{"text":"게임 중에는 사격장에 갈 수 없어요","color":"red"}}
execute unless score #lbok md.tmp matches 1 run return run tellraw @s {{"text":"사격장을 짓는 중이에요 · 잠시 뒤 다시","color":"gray"}}
tag @s remove md.lobby
tag @s add md.inr
execute unless score #st md.tmp matches 1..2 run function mode:sys/lobby_env
# skills work here even outside a game (TINP checks t.skfree next to #skon), charges refill every second
tag @s add t.skfree
clear @s
function tinp:sup/reset
effect clear @s
gamemode adventure @s
function tinp:give/w73
function tinp:give/w1
function tinp:give/w21
function tinp:arena/give_menu
function tinp:skill/base
function tinp:skill/base2
tp @s -299.5 151 {RZ1 - 4.5} 180 0
spawnpoint @s -300 151 {RZ1 - 5}
title @s times 5 40 10
title @s title {{"text":"🎯 사격장 · 스킬 훈련장","color":"gold","bold":true}}
title @s subtitle {{"text":"탄약 · 스킬 무한 · 받침대로 무기 · 스킬 고르기","color":"gray"}}
""")
    p.fn("mode:sys/lb_range", "function mode:range")
    p.fn("mode:sys/lb_rexit", "function mode:sys/to_lobby")
    p.fn("mode:sys/lb_rgun", "function tinp:buy/main")
    p.fn("mode:sys/lb_rreset", "function tinp:range/reset")
    p.fn("mode:sys/lb_rsk", "function tinp:buy/skills")
    # credits room (2026-12-15): players there keep md.lobby (empty inventory, protected by lobby_tick)
    p.fn("mode:sys/credits_build", _credits_build())
    p.fn("mode:credits", f"""
execute if score #st md.tmp matches 1..2 if entity @s[tag=md.in,tag=!md.out,tag=!md.lobby] run return run tellraw @s {{"text":"게임 중에는 크레딧 룸에 갈 수 없어요","color":"red"}}
execute unless score #lbok md.tmp matches 1 run return run tellraw @s {{"text":"로비를 짓는 중이에요 · 잠시 뒤 다시","color":"gray"}}
function mode:sys/to_lobby
tp @s -299.5 {CY + 1} {CZ1 - 3.5} 180 0
title @s times 5 40 10
title @s title {{"text":"There Is No Player","color":"aqua","bold":true}}
title @s subtitle {{"text":"Ver. 1.1.0","color":"gold"}}
""")
    p.fn("mode:sys/lb_credits", "function mode:credits")
    # ---- tutorial: three courses (2026-12-24 user request, gen/tutorial.py; was 5 rooms since 2026-12-16)
    tutorial.build(p, tutorial.tut_idx())
    p.fn("mode:sys/lb_cexit", "function mode:sys/to_lobby")
    p.fn("mode:sys/range_tick", f"""
scoreboard players add #rmt md.tmp 1
execute if score #rmt md.tmp matches 300.. run scoreboard players set #rmt md.tmp 0
execute if score #rmt md.tmp matches ..149 as @e[type=minecraft:mannequin,tag=md.rmv] at @s run tp @s ~0.09 ~ ~
execute if score #rmt md.tmp matches 150.. as @e[type=minecraft:mannequin,tag=md.rmv] at @s run tp @s ~-0.09 ~ ~
# 2026-12-15 (user request: "훈련장에선 무적"): everyone in the range is protected, the counter-attack zone too (its
# mannequins still shoot, without damage) - t.prot for TINP damage, Resistance V (refreshed below) for the rest
scoreboard players set @a[tag=md.inr] t.prot 3
scoreboard players operation #r20 md.tmp = #rmt md.tmp
scoreboard players operation #r20 md.tmp %= #20 md.tmp
scoreboard players operation #r10 md.tmp = #rmt md.tmp
scoreboard players operation #r10 md.tmp %= #10 md.tmp
execute if score #r10 md.tmp matches 0 as @e[type=minecraft:mannequin,tag=md.ratk] at @s run function mode:sys/ratk
execute if score #r20 md.tmp matches 0 as @e[type=minecraft:marker,tag=md.rks] at @s unless entity @e[type=minecraft:mannequin,tag=md.rkl,distance=..1] run function mode:sys/rk_wait
execute if score #r20 md.tmp matches 0 as @a[tag=md.inr] run effect give @s minecraft:regeneration 2 3 true
execute if score #r20 md.tmp matches 0 as @a[tag=md.inr] run effect give @s minecraft:resistance 2 4 true
execute if score #r20 md.tmp matches 0 as @a[tag=md.inr] run function tinp:range/ammo
execute if score #r20 md.tmp matches 0 as @a[tag=md.inr] if score @s t.skc < @s t.skx run function tinp:skill/refill
execute if score #r20 md.tmp matches 0 as @a[tag=md.inr] if score @s t.s2c < @s t.s2x run function tinp:skill/refill
execute as @a[tag=md.inr] unless entity @s[x={RX0 - 2},y={RY - 1},z={RZ0 - 2},dx={RX1 - RX0 + 4},dy={RYC - RY + 2},dz={RZ1 - RZ0 + 4}] run function mode:sys/range_back
""")
    p.fn("mode:sys/range_back", f"""
execute if entity @s[x={RX0 - 2},y=90,z={RZ0 - 2},dx={RX1 - RX0 + 4},dy={RY - 91},dz={RZ1 - RZ0 + 4}] run return run tp @s -299.5 151 {RZ1 - 4.5} 180 0
tag @s remove md.inr
execute if entity @s[tag=t.skfree] run function mode:sys/range_clean
""")
    # 2026-12-15 (user request): leaving the range removes the skills' placed things and resets the skills
    p.fn("mode:sys/range_clean", """
tag @s remove t.skfree
function tinp:skill/clean_own
""")

    # right-click on a station: run it as the player who clicked
    p.fn("mode:sys/lb_click", "\n".join(
        ["execute on target run tag @s add md.lbc"] +
        [f"execute if entity @s[tag=md.lb{sid}] as @a[tag=md.lbc,limit=1] at @s run function mode:sys/lb_{sid}" for sid, *_ in STATIONS + RSTATIONS + CSTATIONS + TSTATIONS] +
        ["tag @a remove md.lbc", "data remove entity @s interaction", "data remove entity @s attack"]))
    p.fn("mode:sys/lb_mode", "dialog show @s mode:menu")
    p.fn("mode:sys/lb_kit", "function tinp:kit/menu")
    p.fn("mode:sys/lb_armory", "dialog show @s tinp:armory")
    p.fn("mode:sys/lb_gun", "function tinp:buy/main")
    p.fn("mode:sys/lb_sk", "function tinp:buy/skills")
    p.fn("mode:sys/lb_sk2", "function tinp:buy/skills2")
    p.fn("mode:sys/lb_sup", "function tinp:sup/menu")
    p.fn("mode:sys/lb_help", "function mode:help")
    # to the lobby (everyone / one player); players in the lobby cannot be hurt
    p.fn("mode:lobby", "execute as @a run function mode:sys/to_lobby")
    p.fn("mode:sys/to_lobby", f"""
tag @s add md.lobby
tag @s remove md.inr
execute if entity @s[tag=md.tut] run function mode:sys/tut_off
execute if entity @s[tag=t.skfree] run function mode:sys/range_clean
execute unless score #st md.tmp matches 1..2 unless entity @a[tag=!md.lobby,tag=!md.inr,tag=!md.tut] run function mode:sys/border_max
execute unless score #st md.tmp matches 1..2 run function mode:sys/lobby_env
clear @s
function tinp:sup/reset
effect clear @s
gamemode adventure @s
effect give @s minecraft:instant_health 1 10 true
tp @s {lx} {ly + 1} {lz + 4} 180 0
spawnpoint @s {lx} {ly + 1} {lz + 4}
""")
    # 2026-12-24 (user report: the range was dark): time and weather are global, so the last map's night / rain stayed in
    # the lobby and the range and the distance fog turned near black. With no game running they go back to day.
    p.fn("mode:sys/lobby_env", "time set 6000\nweather clear")
    # back in the lobby with no game running: world border to the maximum again, any leftover zone stopped (2026-12-14)
    p.fn("mode:sys/border_max", """
function tinp:ship/stop
scoreboard players set #zt t.sys -1
bossbar remove tinp:zone
function tinp:arena/border_off
""")
    p.fn("mode:sys/border_chk", """
execute store result score #wb md.tmp run worldborder get
execute if score #wb md.tmp matches ..59999967 run function mode:sys/border_max
""")
    # infection running (inf pack): alone in it -> end it (everyone to the lobby); otherwise refused like a mode game
    p.fn("mode:lobby_me", f"""
execute store result score #ni md.tmp if entity @a[tag=inf.in]
execute if score #st inf.tmp matches 1..4 if entity @s[tag=inf.in] if score #ni md.tmp matches ..1 run return run function mode:sys/call {{f:"inf:stop"}}
execute store result score #nc md.tmp if entity @a[tag=cq.in]
execute if score #st cq.tmp matches 1..3 if entity @s[tag=cq.in] if score #nc md.tmp matches ..1 run return run function mode:sys/call {{f:"cq:stop"}}
execute if score #st cq.tmp matches 1..3 if entity @s[tag=cq.in] run return run tellraw @s {{"text":"점령전 중에는 로비로 갈 수 없어요 · 끝내려면 ■ 게임 끝내기","color":"red"}}
execute store result score #nd md.tmp if entity @a[tag=df.in]
execute if score #st df.tmp matches 1..4 if entity @s[tag=df.in] if score #nd md.tmp matches ..1 run return run function mode:sys/call {{f:"df:stop"}}
execute if score #st df.tmp matches 1..4 if entity @s[tag=df.in] run return run tellraw @s {{"text":"VS 언데드 중에는 로비로 갈 수 없어요 · 끝내려면 ■ 게임 끝내기","color":"red"}}
execute if score #st inf.tmp matches 1..4 if entity @s[tag=inf.in] run return run tellraw @s {{"text":"VS 플레이어 중에는 로비로 갈 수 없어요 · 끝내려면 ■ 게임 끝내기","color":"red"}}
execute if score #st md.tmp matches 2 if entity @s[tag=md.in,tag=!md.out] run return run tellraw @s {{"text":"게임 중에는 로비로 갈 수 없어요","color":"red"}}
function mode:sys/to_lobby
""")
    p.fn("mode:sys/lobby_tick", f"""
execute as @a[x={lx - R},y={ly - 8},z={lz - R},dx={2 * R},dy=40,dz={2 * R}] run scoreboard players set @s t.prot 3
execute as @a[x={CX0},y={CY - 2},z={CZ0},dx={CX1 - CX0},dy={CYC - CY + 2},dz={CZ1 - CZ0}] run scoreboard players set @s t.prot 3
execute as @a[tag=md.lobby,x={lx - R},y={ly - 30},z={lz - R},dx={2 * R},dy=21,dz={2 * R}] run tp @s {lx} {ly + 1} {lz + 4}
execute as @e[type=minecraft:interaction,tag=md.lb] if data entity @s interaction run function mode:sys/lb_click
execute if score #t20 t.sys matches 0 unless score #st md.tmp matches 1..2 unless entity @a[tag=!md.lobby,tag=!md.inr,tag=!md.tut] run function mode:sys/border_chk
execute if score #lbok md.tmp matches 1 as @a[tag=!md.seen] run function mode:sys/first_join
execute if score #lbok md.tmp matches 1 as @a[scores={{md.left=1..}}] run function mode:sys/rejoin
clear @a[tag=md.lobby]
""")
    # 2026-12-14: joining the world (first time or again) goes to the lobby when no game is running; during a game
    # mode:sys/late puts the player into the game (or spectating). Waits until the lobby is built (#lbok).
    p.fn("mode:sys/rejoin", """
scoreboard players reset @s md.left
execute if score #st md.tmp matches 1..2 run return 0
function mode:sys/to_lobby
""")
    p.fn("mode:sys/first_join", """
tag @s add md.seen
scoreboard players reset @s md.left
execute unless score #st md.tmp matches 1..2 run function mode:sys/to_lobby
""")
    p.fn("mode:sys/ping", "return 1")
    # a player killed a TINP bot (bot pack): counts as a kill in deathmatch / skill PvP
    p.fn("mode:sys/bot_kill", "execute if score #st md.tmp matches 2 if entity @s[tag=md.in] run scoreboard players add @s md.k 1")
    # kept in its own function: 26.4 validates item modifiers run from commands, a failure stays in this one line
    p.fn("mode:sys/grave_name", f"item modify block {lx} {ly - 1} {lz} container.0 mode:name")
    p.fn("mode:sys/call", "$function $(f)")
    # 2026-12-16: variant modes live in the TINP_Variants pack (vx)
    # 2026-12-14: "store ... run function" only stores when the function returns, so pass the return value through
    p.fn("mode:sys/ret", "$return run function $(f)")
    p.fn("mode:sys/call2", "$function $(f) $(a)")
    p.fn("mode:sys/tick", f"""
scoreboard players add #s20 md.tmp 1
execute if score #s20 md.tmp matches 20.. run function mode:sys/sec
# 탈출 모드: key right-click (at the player - 2026-12-15 user report: it never escaped, the distance to the exit was
# measured from the world spawn), standing in the exit starts the escape (30 s without a key, 10 s with one)
execute if score #esc md.tmp matches 1 if score #st md.tmp matches 2 as @a[scores={{md.ku=1..}}] at @s run function mode:sys/esc_use
execute if score #esc md.tmp matches 1 if score #st md.tmp matches 2 as @a[tag=md.in,tag=!md.out,tag=!md.esc,gamemode=!spectator] at @s if entity @e[type=minecraft:marker,tag=md.ezm,distance=..5] run function mode:sys/esc_start
execute if score #esc md.tmp matches 1 if score #st md.tmp matches 2 as @a[tag=md.esc] at @s run function mode:sys/esc_hold
scoreboard players reset @a md.ku
scoreboard players enable @a md.act
function mode:sys/rules_enable
execute as @a[scores={{md.act=1..}}] run function mode:sys/act
execute as @a run function mode:sys/rule_in
execute if score #st md.tmp matches 1 run function mode:sys/t_wait
function mode:sys/lobby_tick
execute if entity @a[tag=md.inr,limit=1] run function mode:sys/range_tick
execute if entity @a[tag=md.tut,limit=1] run function mode:sys/tut_tick
execute if score #t20 t.sys matches 0 run function mode:sys/tut_sec
execute as @a[tag=t.skfree,tag=!md.inr,tag=!md.tut] run function mode:sys/range_clean
execute if score #st md.tmp matches 2 run function mode:sys/t_run
gamemode spectator @a[tag=md.out,gamemode=!spectator]
gamemode spectator @a[tag=md.wait,gamemode=!spectator]
scoreboard players reset @a[scores={{md.dc=1..}},tag=!md.in] md.dc
""")
    # ---- menu (trigger md.act)
    def b(label, val, color="white", tip=None, w=150):
        d = {"label": {"text": label, "color": color}, "width": w, "action": {"type": "minecraft:run_command", "command": f"/trigger md.act set {val}"}}
        if tip:
            d["tooltip"] = {"text": tip}
        return d
    # categories (2026-12-14 user request): the main menu lists categories, each opens its own dialog (md.act 83..88)
    # 2026-12-16 (user request): three categories - 결투전 · 개인 / 팀 대결 · 아케이드 존. A 결투전 button asks the team
    # size (only the sizes that mode has) and then the zone time; modes with two kinds open a small choice dialog.
    def vxb(label, v, color, tip):
        return {"label": {"text": label, "color": color}, "width": 150, "tooltip": {"text": tip},
                "action": {"type": "minecraft:run_command", "command": f"/trigger vx.act set {v * 10}"}}
    # 2026-12-25 (user request: "모드 선택을 새롭게 바꿔줘"): categories 결투 모드 · 대결 모드 · 협동 모드, each mode group in
    # its own dialog; then team size (only when the mode has more than one) -> map size / zone time -> 🎲 or a map.
    # Old names are not shown. vx modes: md.act 200 + v (mode:sys/vx_sel) go through the same size / map pickers.
    import extra7  # variant modes (vx)
    VXK = {v: kinds for v, base, kinds, *_ in extra7.VARIANTS}

    def vxm(label, v, color, tip):
        return b(label, 200 + v, color, tip)
    CATS = {
        "c_br": ("🪂 결투 모드", "red", "비행선에서 뛰어내려 상자에서 장비를 모으고, 줄어드는 자기장 안에서 마지막까지 살아남는 모드", [
            b("🪂 결투전", 184, "red", "기본적인 규칙을 가진 모드입니다."),
            b("✦ 확장 결투전", 185, "light_purple", "스킬 시스템이 추가된 모드입니다."),
            b("🌀 변형 결투전", 186, "aqua", "변형 규칙이 추가된 모드입니다."),
            b("🔑 탈출 모드", 177, "gold", "공공의 적으로부터 도망치고 살아남거나 탈출하세요."),
            b("🔫 결투전 시작 무기 설정", 69, "yellow", "결투전을 시작할 때 들고 있는 무기 (일부 게임 미적용)")]),
        "c_vs": ("⚔ 대결 모드", "yellow", "다른 플레이어와 겨루는 모드", [
            b("⚔ 데스매치", 187, "yellow", "처치해서 목표를 채우는 모드들"),
            b("👥 팀 대결", 191, "aqua", "팀으로 목표를 겨루는 모드들")]),
        "c_co": ("🤝 협동 모드", "green", "함께 버티는 모드", [
            b("🧟 VS 플레이어", 57, "dark_green", "감염 모드입니다. 감염체는 모든 생존자를 감염시켜야 하며, 생존자는 감염체로부터 버텨야 합니다."),
            b("🛡 VS 언데드", 176, "gold", "생존 모드입니다. 웨이브를 버티며 끝까지 팀원과 생존해야 합니다.")]),
    }
    SUBS = {
        # 결투 모드
        "c_brb": ("🪂 결투전", "red", "기본적인 규칙을 가진 모드입니다.", 85, "← 결투 모드", [
            b("🎖 일반 결투전", 167, "white", "일반적인 배틀로얄 모드입니다. · 솔로 · 듀오 · 스쿼드"),
            b("🎯 하드코어 결투전", 162, "gray", "조금 더 현실적인 배틀로얄 모드입니다. 스킬 · 무기 강화 · 증강 없음, 무기 파츠는 나옴 · 솔로 · 듀오 · 스쿼드")]),
        "c_bre": ("✦ 확장 결투전", "light_purple", "스킬 시스템이 추가된 모드입니다.", 85, "← 결투 모드", [
            b("✦ 스킬 일반", 160, "light_purple", "무작위 스킬을 1개 가지고 시작합니다. · 솔로 · 듀오"),
            b("✦✦ 스킬 더블", 164, "light_purple", "스킬 슬롯이 2개로 늘어납니다. · 솔로 · 듀오"),
            b("✨ 증강 모드", 165, "aqua", "증강 시스템이 추가된 모드입니다. · 솔로 · 듀오"),
            b("🌀 믹스 모드", 166, "gold", "증강 및 스킬 시스템이 같이 나옵니다. · 솔로 · 듀오")]),
        "c_brv": ("🌀 변형 결투전", "aqua", "변형 규칙이 추가된 모드입니다.", 85, "← 결투 모드", [
            b("💫 투핸드 모드", 161, "green", "한번의 기회를 더 줍니다. · 솔로 · 듀오"),
            b("🎲 무작위 능력 모드", 163, "light_purple", "무작위 능력을 가지고 시작합니다. · 솔로"),
            b("⚡ 스타트업 모드", 168, "aqua", "무작위 무장을 가지고 시작합니다. · 솔로"),
            b("🪶 스페이스 모드", 178, "aqua", "중력이 낮아진 상태로 시작합니다. · 솔로")]),
        # 대결 모드 > 데스매치
        "c_dm": ("⚔ 데스매치", "yellow", "처치해서 목표를 채우는 모드들", 84, "← 대결 모드", [
            b("⚔ 데스매치", 170, "yellow", "기본적인 규칙을 가진 데스매치 입니다."),
            b("🔒 고정 데스매치", 188, "gold", "고정된 무기로 진행하는 데스매치 입니다."),
            b("✦ 확장 데스매치", 189, "light_purple", "스킬 · 증강이 더해진 데스매치"),
            b("🌀 변형 데스매치", 190, "aqua", "규칙을 바꾼 데스매치")]),
        "c_dmx": ("⚔ 데스매치", "yellow", "기본적인 규칙을 가진 데스매치 입니다.", 187, "← 데스매치", [
            b("⚔ 개인 데스매치", 140, "yellow", "일반적인 개인 데스매치 모드입니다."),
            b("👥 팀 데스매치", 141, "gold", "일반적인 팀 데스매치 모드입니다.")]),
        "c_dmf": ("🔒 고정 데스매치", "gold", "고정된 무기로 진행하는 데스매치 입니다.", 187, "← 데스매치", [
            vxm("🔪 “칼” 전", 33, "gray", "근접 무기만 허용됩니다. · 개인전"),
            vxm("🔫 권총잡이", 34, "white", "보조 무기만 허용됩니다. · 개인전"),
            b("🎯 저격수 대결", 114, "aqua", "저격소총만 허용됩니다. · 개인전"),
            vxm("💥 브레이커스", 35, "gold", "산탄총만 허용됩니다. · 개인전"),
            vxm("🧨 폭발물 장인들", 36, "red", "런처 계열의 무기만 허용됩니다. · 개인전")]),
        "c_dme": ("✦ 확장 데스매치", "light_purple", "스킬 · 증강이 더해진 데스매치", 187, "← 데스매치", [
            b("✦ 스킬 일반", 148, "light_purple", "필드에 스킬이 드롭됩니다. · 개인전"),
            b("✦✦ 스킬 더블", 149, "light_purple", "필드에 스킬이 드롭되며, 스킬 슬롯이 두개로 늘어납니다. · 개인전"),
            b("✨ 증강 모드", 150, "aqua", "적 처치시 증강을 획득합니다. · 개인전"),
            b("🌀 슈퍼믹스 모드", 151, "gold", "적 처치시 증강을 얻으며, 필드에 스킬이 드롭됩니다. · 개인전")]),
        "c_dmv": ("🌀 변형 데스매치", "aqua", "규칙을 바꾼 데스매치", 187, "← 데스매치", [
            b("📈 스텝업", 152, "green", "적 처치시 레벨이 오르며, 25레벨 달성시 승리합니다. · 개인전"),
            vxm("⚡ 스피드업", 31, "yellow", "게임 진행 속도가 어어엄청 빨라집니다. · 개인전"),
            vxm("💥 원 샷, 원 킬.", 25, "red", "한 발 권총을 줍니다만, 데미지는 막대합니다. · 개인전"),
            vxm("🎰 셔플 모드", 26, "light_purple", "시간이 지날때 마다 무기가 바뀝니다. · 개인전")]),
        # 대결 모드 > 팀 대결
        "c_tm": ("👥 팀 대결", "aqua", "팀으로 목표를 겨루는 모드들", 84, "← 대결 모드", [
            b("🛡 섬멸전", 142, "aqua", "모든 적을 제거하면 승리합니다. · 팀"),
            b("💣 돌파전", 172, "light_purple", "모든 적을 제거하거나, 목표 지점을 폭파/보호 해야 합니다. · 팀"),
            b("🚩 점령전", 145, "gold", "지점을 점령하여 목표 점수에 도달해야 합니다. · 팀"),
            b("🔪 근접 점령전", 146, "gold", "지점을 점령하는건 똑같으나, 점령에 성공할 시 총기를 줍니다. · 팀"),
            vxm("🧑 인질전", 29, "gold", "인질을 보호하거나, 목표 지점까지 호송해야 합니다. · 팀"),
            vxm("🏰 방어전", 30, "dark_aqua", "아군의 기지를 방어하고, 적군의 기지를 파괴해야 합니다. · 팀")]),
        "c_bmx": ("💣 돌파전", "light_purple", "일반 또는 스킬", 191, "← 팀 대결", [
            b("💣 돌파전", 143, "light_purple", "모든 적을 제거하거나, 목표 지점을 폭파/보호 해야 합니다."),
            b("💥 스킬 돌파전", 144, "light_purple", "돌파전 + 직업 13종(공용 3 · 공격 전용 5 · 수비 전용 5): 직업마다 무기 · 방어구 · 직업 스킬")]),
        # 협동 모드
        "c_dfx": ("🛡 VS 언데드", "gold", "생존 모드입니다. 웨이브를 버티며 끝까지 팀원과 생존해야 합니다.", 87, "← 협동 모드", [
            b("🛡 언데드 스탠다드", 147, "gold", "50 웨이브를 버티면 종료됩니다. 끝까지 생존하세요."),
            b("☠ 언데드 하드코어", 174, "dark_red", "100 웨이브를 버티면 종료됩니다만, 난이도가 꽤 높으니 숙련된 자에게 추천합니다.")]),
    }
    cat_act = {"c_br": 85, "c_vs": 84, "c_co": 87}
    acts = [b(t, cat_act[k], c, tip, w=220) for k, (t, c, tip, _a) in CATS.items()]
    acts += [b("🏆 목표 · 시간 설정", 390, "green", "모드마다 목표(킬 · 라운드 · 점수)와 시간 제한", w=220),
             b("■ 게임 종료", 96, "gray", "진행 중인 게임을 끝내고 모두 메인 로비로", w=220),
             b("🏠 로비로 이동", 95, "aqua", "무기 · 스킬 · 모드를 고르는 곳 (로비에서는 다치지 않아요)", w=220)]
    menu = {"type": "minecraft:multi_action", "title": {"text": "모드 선택", "color": "gold", "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 310, "contents": {"text": "카테고리 → 모드 → 팀 인원 → 맵 크기 → 맵 · 모드를 고르면 맵을 새로 짓고 시작해요 (짓는 동안 로비)", "color": "gray"}}],
            "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True, "actions": acts,
            "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}}
    p.json("data/mode/dialog/menu.json", menu)
    for k, (t, c, tip, a) in CATS.items():
        p.json(f"data/mode/dialog/{k}.json", dict(menu, title={"text": t, "color": c, "bold": True}, columns=1,
               body=[{"type": "minecraft:plain_message", "width": 310, "contents": {"text": tip, "color": "gray"}}], actions=[dict(x, width=260) for x in a],
               exit_action={"label": {"text": "← 모드 선택", "color": "gray"}, "width": 200,
                            "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 82"}}))
    for k, (t, c, tip, back, blab, a) in SUBS.items():
        p.json(f"data/mode/dialog/{k}.json", dict(menu, title={"text": t, "color": c, "bold": True}, columns=1,
               body=[{"type": "minecraft:plain_message", "width": 310, "contents": {"text": tip, "color": "gray"}}],
               actions=[dict(x, width=260) for x in a],
               exit_action={"label": {"text": blab, "color": "gray"}, "width": 200,
                            "action": {"type": "minecraft:run_command", "command": f"/trigger md.act set {back}"}}))
    # vx modes through the mode pack's size / map pickers: md.act 200 + v -> #szr 200 + v, the size dialog of its kinds
    SZD = {(2, 1): "sm", (2, 1, 4): "sml", (1, 4): "ml", (1,): "m"}
    p.fn("mode:sys/vx_sel", "\n".join(
        ["scoreboard players operation #szr md.tmp = #a md.tmp"] +
        [f"execute if score #a md.tmp matches {200 + v} run return run dialog show @s mode:sz_{SZD[tuple(k)]}" for v, k in VXK.items()
         if tuple(k) in SZD]))
    p.fn("mode:sys/vx_go", "\n".join(
        [f"execute if score #szr md.tmp matches {200 + v} run data modify storage mode:tmp vg set value {{v:{v},mode:{base}}}"
         for v, base, kinds, *_ in extra7.VARIANTS] +
        ["execute store result storage mode:tmp vg.kind int 1 run scoreboard players get #kd md.tmp",
         "function mode:sys/vx_go2 with storage mode:tmp vg"]))
    p.fn("mode:sys/vx_go2", '$function mode:sys/call {f:"vx:start {v:$(v),mode:$(mode),kind:$(kind)}"}')
    # 스페이스 모드 (vx 28, 결투전 base): the 결투전 zone time and map pickers, then vx:start (mode:sys/br_pick)
    p.fn("mode:sys/space_sel", """
scoreboard players set #vsp md.tmp 1
scoreboard players set #tsz md.tmp 0
scoreboard players set #tbr md.tmp 0
dialog show @s mode:br
""")
    p.fn("mode:sys/space_go", """
scoreboard players set #vsp md.tmp 0
function mode:sys/call {f:"vx:start {v:28,mode:13,kind:3}"}
""")
    # 결투전 team size (2026-12-16): md.act 125 solo · 126 duo · 127 squad, then the zone-time dialog
    for k, sizes in (("tsz_sd", (0, 2)), ("tsz_sds", (0, 2, 4))):
        names = {0: ("👤 솔로", "white", "혼자 · 마지막 1명"), 2: ("👥 듀오", "aqua", "2인 팀 · 같은 팀은 서로 공격 불가 · 묘비로 팀원 부활 · 마지막 한 팀"),
                 4: ("👥👥 스쿼드", "gold", "3~4인 팀 · 같은 팀은 서로 공격 불가 · 묘비로 팀원 부활 · 마지막 한 팀")}
        p.json(f"data/mode/dialog/{k}.json", dict(menu, title={"text": "결투전 · 팀 인원", "color": "red", "bold": True}, columns=1,
               body=[{"type": "minecraft:plain_message", "width": 310, "contents": {"text": "혼자 할까요, 팀으로 할까요? 다음은 자기장 시간", "color": "gray"}}],
               actions=[b(names[t][0], 125 + t // 2 if t < 4 else 127, names[t][1], names[t][2], w=260) for t in sizes],
               exit_action={"label": {"text": "← 결투전", "color": "gray"}, "width": 200,
                            "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 85"}}))
    # 2026-12-15 (user request): recommended player count next to each zone time
    REC = {5: "5인 이내", 10: "6~10인", 15: "11~15인", 20: "16~20인", 25: "21인 이상"}
    bra = [b(f"{m}분 ({REC[m]})", 40 + i + 1, "red", f"자기장이 {m}분 동안 줄어 24칸이 됨 · 권장 인원 {REC[m]}") for i, m in enumerate((5, 10, 15, 20, 25))]
    p.json("data/mode/dialog/br.json", dict(menu, title={"text": "결투전 · 자기장 시간", "color": "red", "bold": True},
                                            body=[{"type": "minecraft:plain_message", "width": 310, "contents": {"text": "자기장이 줄어드는 시간", "color": "gray"}}],
                                            actions=bra, columns=3))
    end = dict(menu, title={"text": "게임 끝", "color": "gold", "bold": True},
               body=[{"type": "minecraft:plain_message", "width": 310, "contents": {"text": "다음 게임을 골라 주세요", "color": "gray"}}],
               actions=[b("▶ 다시 시작", 81, "green", w=200), b("☰ 다른 모드", 82, "yellow", w=200), b("🏠 로비로 이동", 96, "aqua", w=200)],
               columns=1)
    p.json("data/mode/dialog/end.json", end)
    p.json("data/minecraft/tags/dialog/pause_screen_additions.json", {"values": ["mode:menu"]})
    p.fn("mode:menu", "dialog show @s mode:menu")
    p.fn("mode:sys/act", """
scoreboard players operation #a md.tmp = @s md.act
scoreboard players set @s md.act 0
execute if score #a md.tmp matches 300..399 run return run function mode:sys/rule_act
execute if score #a md.tmp matches 120..122 run return run function mode:sys/pick
# map size (2026-12-15 user request): one button per mode -> size dialog (131 small · 132 medium · 133 large)
execute if score #a md.tmp matches 176 run return run dialog show @s mode:c_dfx
execute if score #a md.tmp matches 147 run scoreboard players set #dfx md.tmp 0
execute if score #a md.tmp matches 174 run scoreboard players set #dfx md.tmp 1
execute if score #a md.tmp matches 174 run scoreboard players set #a md.tmp 147
execute if score #a md.tmp matches 140..152 run return run function mode:sys/size_open
execute if score #a md.tmp matches 131..133 run return run function mode:sys/size_pick
execute if score #a md.tmp matches 135 run return run function mode:sys/size_pick
# 2026-12-16 (user request): after the size (or the 결투전 zone time) choose 🎲 random or one map (134 / 3000 + k)
execute if score #a md.tmp matches 134 run return run function mode:sys/mp_go
execute if score #a md.tmp matches 3001..3999 run return run function mode:sys/mp_set
execute if score #a md.tmp matches 1000..1499 run return run function mode:sys/rule2
execute if score #a md.tmp matches 123..124 run return run function mode:sys/solo
execute if score #a md.tmp matches 177 run return run function mode:sys/esc_mode
# 2026-12-24 tutorial courses (gen/tutorial.py)
execute if score #a md.tmp matches 180 run return run function mode:sys/tut_start {c:1}
execute if score #a md.tmp matches 181 run return run function mode:sys/tut_start {c:2}
execute if score #a md.tmp matches 182 run return run function mode:sys/tut_start {c:3}
# battle royale buttons (2026-12-15 결투전): #dup = kind (0 skill · 1 double-up · 2 augment · 3 classic · 4 asura ·
# 5 standard · 6 realism), #tsz = team size (0 solo · 2 duo · 4 squad), then the zone-time dialog (41..45 -> br_pick)
execute if score #a md.tmp matches 40 run return run function mode:sys/brv {d:0,t:0}
execute if score #a md.tmp matches 62 run return run function mode:sys/brv {d:0,t:2}
execute if score #a md.tmp matches 64 run return run function mode:sys/brv {d:0,t:4}
execute if score #a md.tmp matches 66 run return run function mode:sys/brv {d:1,t:0}
execute if score #a md.tmp matches 67 run return run function mode:sys/brv {d:2,t:0}
execute if score #a md.tmp matches 68 run return run function mode:sys/brv {d:3,t:0}
execute if score #a md.tmp matches 63 run return run function mode:sys/brv {d:3,t:2}
execute if score #a md.tmp matches 65 run return run function mode:sys/brv {d:3,t:4}
execute if score #a md.tmp matches 74 run return run function mode:sys/brv {d:4,t:0}
execute if score #a md.tmp matches 75 run return run function mode:sys/brv {d:4,t:2}
execute if score #a md.tmp matches 77 run return run function mode:sys/brv {d:6,t:0}
execute if score #a md.tmp matches 78 run return run function mode:sys/brv {d:7,t:0}
execute if score #a md.tmp matches 116 run return run function mode:sys/brv {d:8,t:0}
execute if score #a md.tmp matches 117 run return run function mode:sys/brv {d:8,t:2}
execute if score #a md.tmp matches 113 run return run function mode:start {mode:21,kind:1}
execute if score #a md.tmp matches 114 run return run function mode:sys/size_open_r {r:22,s:"ml"}
execute if score #a md.tmp matches 88 run return run dialog show @s mode:c_br
execute if score #a md.tmp matches 58 run return run function mode:sys/df_go {k:1}
execute if score #a md.tmp matches 59 run return run function mode:sys/df_go {k:2}
# battle royale start weapon (2026-12-15): 69 opens the dialog, 46..49 pick
execute if score #a md.tmp matches 69 run return run function mode:sys/brk_menu
execute if score #a md.tmp matches 46..49 run return run function mode:sys/brk_pick
execute if score #a md.tmp matches 83..84 run return run dialog show @s mode:c_vs
execute if score #a md.tmp matches 86 run return run dialog show @s mode:c_vs
execute if score #a md.tmp matches 85 run return run dialog show @s mode:c_br
execute if score #a md.tmp matches 87 run return run dialog show @s mode:c_co
# 2026-12-25 new mode menu: groups, 스페이스 모드 (178), vx modes (200 + v)
execute if score #a md.tmp matches 184 run return run dialog show @s mode:c_brb
execute if score #a md.tmp matches 185 run return run dialog show @s mode:c_bre
execute if score #a md.tmp matches 186 run return run dialog show @s mode:c_brv
execute if score #a md.tmp matches 187 run return run dialog show @s mode:c_dm
execute if score #a md.tmp matches 188 run return run dialog show @s mode:c_dmf
execute if score #a md.tmp matches 189 run return run dialog show @s mode:c_dme
execute if score #a md.tmp matches 190 run return run dialog show @s mode:c_dmv
execute if score #a md.tmp matches 191 run return run dialog show @s mode:c_tm
execute if score #a md.tmp matches 178 run return run function mode:sys/space_sel
execute if score #a md.tmp matches 200..299 run return run function mode:sys/vx_sel
execute if score #a md.tmp matches 170 run return run dialog show @s mode:c_dmx
execute if score #a md.tmp matches 172 run return run dialog show @s mode:c_bmx
# 결투전 (2026-12-16): #dup kind, then the team-size dialog (s: 0 solo only · 1 solo/duo · 2 solo/duo/squad)
execute if score #a md.tmp matches 160 run return run function mode:sys/brsel {d:3,s:1}
execute if score #a md.tmp matches 161 run return run function mode:sys/brsel {d:8,s:1}
execute if score #a md.tmp matches 162 run return run function mode:sys/brsel {d:6,s:2}
execute if score #a md.tmp matches 163 run return run function mode:sys/brsel {d:0,s:0}
execute if score #a md.tmp matches 164 run return run function mode:sys/brsel {d:1,s:1}
execute if score #a md.tmp matches 165 run return run function mode:sys/brsel {d:2,s:1}
execute if score #a md.tmp matches 166 run return run function mode:sys/brsel {d:4,s:1}
execute if score #a md.tmp matches 167 run return run function mode:sys/brsel {d:9,s:2}
execute if score #a md.tmp matches 168 run return run function mode:sys/brsel {d:7,s:0}
execute if score #a md.tmp matches 125..127 run return run function mode:sys/tsz
execute if score #a md.tmp matches 101 run return run function mode:start {mode:10,kind:1}
execute if score #a md.tmp matches 102 run return run function mode:start {mode:10,kind:2}
execute if score #a md.tmp matches 111 run return run function mode:start {mode:11,kind:1}
execute if score #a md.tmp matches 112 run return run function mode:start {mode:11,kind:2}
execute if score #a md.tmp matches 71 run return run function mode:start {mode:7,kind:1}
execute if score #a md.tmp matches 72 run return run function mode:start {mode:7,kind:2}
execute if score #a md.tmp matches 73 run return run function mode:start {mode:20,kind:1}
execute if score #a md.tmp matches 79 run return run function mode:start {mode:20,kind:2}
execute if score #a md.tmp matches 82 run return run dialog show @s mode:menu
execute if score #a md.tmp matches 90 run return run function mode:stop
execute if score #a md.tmp matches 95 run return run function mode:lobby_me
execute if score #a md.tmp matches 96 run return run function mode:sys/end_lobby
execute if score #a md.tmp matches 81 run return run function mode:sys/again
execute if score #a md.tmp matches 11 run return run function mode:start {mode:1,kind:1}
execute if score #a md.tmp matches 12 run return run function mode:start {mode:1,kind:2}
execute if score #a md.tmp matches 21 run return run function mode:start {mode:2,kind:1}
execute if score #a md.tmp matches 22 run return run function mode:start {mode:2,kind:2}
execute if score #a md.tmp matches 31 run return run function mode:start {mode:3,kind:1}
execute if score #a md.tmp matches 32 run return run function mode:start {mode:3,kind:2}
execute if score #a md.tmp matches 51 run return run function mode:start {mode:5,kind:1}
execute if score #a md.tmp matches 52 run return run function mode:start {mode:12,kind:1}
execute if score #a md.tmp matches 57 run return run function mode:sys/inf_go
execute if score #a md.tmp matches 53 run return run function mode:sys/cq_go {k:1}
execute if score #a md.tmp matches 54 run return run function mode:sys/cq_go {k:2}
execute if score #a md.tmp matches 55 run return run function mode:sys/cqko_go {k:1}
execute if score #a md.tmp matches 56 run return run function mode:sys/cqko_go {k:2}
execute if score #a md.tmp matches 41..45 run function mode:sys/br_time
""")
    # ---- 승리 조건 (2026-12-14): goals per mode, team match rounds, time limit. Buttons = md.act 300..399,
    # typed numbers = one trigger per setting (md.gf / md.gt / md.gs / md.gw / md.gm, read when 0..). Not while a game runs.
    p.json("data/mode/dialog/r_ffa.json", {"type": "minecraft:multi_action", "title": {"text": '개인 데스매치 · 목표 킬', "color": "green", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": '가장 먼저 이만큼 처치하면 우승 (시간이 끝나면 최다 킬) · 직접 쓰려면 1–9999', "color": "gray"}}],
        "inputs": [{"type": "minecraft:text", "key": "n", "label": {"text": '직접 입력 (킬)'}, "width": 200, "max_length": 6}],
        "columns": 5, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b('10킬', 300, "white", w=90), b('15킬', 301, "white", w=90), b('20킬', 302, "white", w=90), b('25킬', 303, "white", w=90), b('30킬', 304, "white", w=90), b('40킬', 305, "white", w=90), b('50킬', 306, "white", w=90), b('75킬', 307, "white", w=90), b('100킬', 308, "white", w=90), b('150킬', 309, "white", w=90), {"label": {"text": "✔ 직접 입력한 수로", "color": "green"}, "width": 190, "action": {"type": "minecraft:dynamic/run_command", "template": "/trigger md.gf set $(n)"}}],
        "exit_action": {"label": {"text": "← 목표 · 시간", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 390"}}})
    p.fn("mode:sys/rin_ffa", """
scoreboard players operation #v md.tmp = @s md.gf
scoreboard players set @s md.gf -1
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}
execute unless score #v md.tmp matches 1..9999 run return run tellraw @s {"text":"1부터 9999까지의 수를 써 주세요","color":"red"}
scoreboard players operation #gffa md.tmp = #v md.tmp
function mode:sys/rules_say
""")
    p.json("data/mode/dialog/r_tdm.json", {"type": "minecraft:multi_action", "title": {"text": '팀 데스매치 · 팀 합계 킬', "color": "green", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": '팀원 처치 합계가 먼저 이만큼 되면 우승 · 직접 쓰려면 1–99999', "color": "gray"}}],
        "inputs": [{"type": "minecraft:text", "key": "n", "label": {"text": '직접 입력 (킬)'}, "width": 200, "max_length": 6}],
        "columns": 5, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b('20킬', 320, "white", w=90), b('30킬', 321, "white", w=90), b('50킬', 322, "white", w=90), b('75킬', 323, "white", w=90), b('100킬', 324, "white", w=90), b('150킬', 325, "white", w=90), b('200킬', 326, "white", w=90), b('300킬', 327, "white", w=90), b('500킬', 328, "white", w=90), b('1000킬', 329, "white", w=90), {"label": {"text": "✔ 직접 입력한 수로", "color": "green"}, "width": 190, "action": {"type": "minecraft:dynamic/run_command", "template": "/trigger md.gt set $(n)"}}],
        "exit_action": {"label": {"text": "← 목표 · 시간", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 390"}}})
    p.fn("mode:sys/rin_tdm", """
scoreboard players operation #v md.tmp = @s md.gt
scoreboard players set @s md.gt -1
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}
execute unless score #v md.tmp matches 1..99999 run return run tellraw @s {"text":"1부터 99999까지의 수를 써 주세요","color":"red"}
scoreboard players operation #gtdm md.tmp = #v md.tmp
function mode:sys/rules_say
""")
    p.json("data/mode/dialog/r_skp.json", {"type": "minecraft:multi_action", "title": {"text": '스킬 일반 데스매치 · 목표 킬', "color": "green", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": '가장 먼저 이만큼 처치하면 우승 · 직접 쓰려면 1–9999', "color": "gray"}}],
        "inputs": [{"type": "minecraft:text", "key": "n", "label": {"text": '직접 입력 (킬)'}, "width": 200, "max_length": 6}],
        "columns": 5, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b('5킬', 340, "white", w=90), b('10킬', 341, "white", w=90), b('15킬', 342, "white", w=90), b('20킬', 343, "white", w=90), b('25킬', 344, "white", w=90), b('30킬', 345, "white", w=90), b('40킬', 346, "white", w=90), b('50킬', 347, "white", w=90), b('75킬', 348, "white", w=90), b('100킬', 349, "white", w=90), {"label": {"text": "✔ 직접 입력한 수로", "color": "green"}, "width": 190, "action": {"type": "minecraft:dynamic/run_command", "template": "/trigger md.gs set $(n)"}}],
        "exit_action": {"label": {"text": "← 목표 · 시간", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 390"}}})
    p.fn("mode:sys/rin_skp", """
scoreboard players operation #v md.tmp = @s md.gs
scoreboard players set @s md.gs -1
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}
execute unless score #v md.tmp matches 1..9999 run return run tellraw @s {"text":"1부터 9999까지의 수를 써 주세요","color":"red"}
scoreboard players operation #gsk md.tmp = #v md.tmp
function mode:sys/rules_say
""")
    p.json("data/mode/dialog/r_tm.json", {"type": "minecraft:multi_action", "title": {"text": '섬멸전 · 이겨야 하는 라운드', "color": "green", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": '한 팀을 모두 쓰러뜨리면 라운드 승리 · 먼저 이만큼 이기면 우승 (1 = 한 판) · 직접 쓰려면 1–99', "color": "gray"}}],
        "inputs": [{"type": "minecraft:text", "key": "n", "label": {"text": '직접 입력 (승)'}, "width": 200, "max_length": 6}],
        "columns": 5, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b('1승', 360, "white", w=90), b('2승', 361, "white", w=90), b('3승', 362, "white", w=90), b('4승', 363, "white", w=90), b('5승', 364, "white", w=90), b('6승', 365, "white", w=90), b('7승', 366, "white", w=90), b('10승', 367, "white", w=90), b('13승', 368, "white", w=90), b('15승', 369, "white", w=90), {"label": {"text": "✔ 직접 입력한 수로", "color": "green"}, "width": 190, "action": {"type": "minecraft:dynamic/run_command", "template": "/trigger md.gw set $(n)"}}],
        "exit_action": {"label": {"text": "← 목표 · 시간", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 390"}}})
    p.fn("mode:sys/rin_tm", """
scoreboard players operation #v md.tmp = @s md.gw
scoreboard players set @s md.gw -1
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}
execute unless score #v md.tmp matches 1..99 run return run tellraw @s {"text":"1부터 99까지의 수를 써 주세요","color":"red"}
scoreboard players operation #gtm md.tmp = #v md.tmp
function mode:sys/rules_say
""")
    p.json("data/mode/dialog/r_time.json", {"type": "minecraft:multi_action", "title": {"text": '시간 제한 (개인·팀 데스매치 · 스킬 일반 데스매치)', "color": "green", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": '시간이 끝나면 킬이 가장 많은 쪽이 우승 · 0 = 시간 제한 없음 · 직접 쓰려면 0–600', "color": "gray"}}],
        "inputs": [{"type": "minecraft:text", "key": "n", "label": {"text": '직접 입력 (분)'}, "width": 200, "max_length": 6}],
        "columns": 5, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b('제한 없음', 380, "white", w=90), b('3분', 381, "white", w=90), b('5분', 382, "white", w=90), b('10분', 383, "white", w=90), b('15분', 384, "white", w=90), b('20분', 385, "white", w=90), b('30분', 386, "white", w=90), b('45분', 387, "white", w=90), b('60분', 388, "white", w=90), b('90분', 389, "white", w=90), {"label": {"text": "✔ 직접 입력한 수로", "color": "green"}, "width": 190, "action": {"type": "minecraft:dynamic/run_command", "template": "/trigger md.gm set $(n)"}}],
        "exit_action": {"label": {"text": "← 목표 · 시간", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 390"}}})
    p.fn("mode:sys/rin_time", """
scoreboard players operation #v md.tmp = @s md.gm
scoreboard players set @s md.gm -1
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}
execute unless score #v md.tmp matches 0..600 run return run tellraw @s {"text":"0부터 600까지의 수를 써 주세요","color":"red"}
scoreboard players operation #tlm md.tmp = #v md.tmp
function mode:sys/rules_say
""")
    # ---- map size choice (2026-12-15): #szr = route (mode number for mode:start, 101 conquest, 102 KO conquest,
    # 103 defense); kinds: 2 small (64), 1 medium (128), 4 large (256)
    p.fn("mode:sys/size_open", "\n".join(['execute if score #a md.tmp matches 140 run scoreboard players set #szr md.tmp 1', 'execute if score #a md.tmp matches 140 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 141 run scoreboard players set #szr md.tmp 2', 'execute if score #a md.tmp matches 141 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 142 run scoreboard players set #szr md.tmp 3', 'execute if score #a md.tmp matches 142 run return run dialog show @s mode:sz_smlt', 'execute if score #a md.tmp matches 143 run scoreboard players set #szr md.tmp 5', 'execute if score #a md.tmp matches 143 run return run dialog show @s mode:sz_mlt', 'execute if score #a md.tmp matches 144 run scoreboard players set #szr md.tmp 12', 'execute if score #a md.tmp matches 144 run return run dialog show @s mode:sz_mlt', 'execute if score #a md.tmp matches 145 run scoreboard players set #szr md.tmp 101', 'execute if score #a md.tmp matches 145 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 146 run scoreboard players set #szr md.tmp 102', 'execute if score #a md.tmp matches 146 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 147 run scoreboard players set #szr md.tmp 103', 'execute if score #a md.tmp matches 147 run return run dialog show @s mode:sz_sm', 'execute if score #a md.tmp matches 148 run scoreboard players set #szr md.tmp 7', 'execute if score #a md.tmp matches 148 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 149 run scoreboard players set #szr md.tmp 20', 'execute if score #a md.tmp matches 149 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 150 run scoreboard players set #szr md.tmp 10', 'execute if score #a md.tmp matches 150 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 151 run scoreboard players set #szr md.tmp 11', 'execute if score #a md.tmp matches 151 run return run dialog show @s mode:sz_sml', 'execute if score #a md.tmp matches 152 run scoreboard players set #szr md.tmp 21', 'execute if score #a md.tmp matches 152 run return run dialog show @s mode:sz_sml']))
    SZB = {"s": ("소형 맵 · 64×64", 131, "green", "2~6명에게 알맞아요 · 빠른 교전"),
           "m": ("중형 맵 · 128×128", 132, "yellow", "4~10명에게 알맞아요 · 기본 크기"),
           "l": ("대형 맵 · 256×256", 133, "red", "8명 이상에게 알맞아요 · 넓은 시가지와 높은 건물"),
           # 2026-12-24: tactical medium maps (돌파전 · 스킬 돌파전 · 섬멸전 only)
           "t": ("🏢 전략용 중형 맵 · 여러 층", 135, "gold", "2~3층 건물 · 계단 · 사다리 · 부서지는 벽 · 공격은 바깥에서, 수비는 안에서 시작")}
    for sz in ("sml", "ml", "sm", "mlt", "smlt"):
        p.json(f"data/mode/dialog/sz_{sz}.json", {"type": "minecraft:multi_action", "title": {"text": "🗺 맵 크기", "color": "gold", "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 310, "contents": {"text": "어느 크기의 맵에서 할까요? 다음 창에서 무작위 또는 맵을 골라요", "color": "gray"}}],
            "columns": 1, "pause": False, "after_action": "close", "can_close_with_escape": True,
            "actions": [b(SZB[c][0], SZB[c][1], SZB[c][2], SZB[c][3], w=260) for c in sz],
            "exit_action": {"label": {"text": "← 모드 선택", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 82"}}})
    # a size dialog for one route directly (저격수 대결: medium · large, 2026-12-15 user request)
    p.fn("mode:sys/size_open_r", "$scoreboard players set #szr md.tmp $(r)\n$dialog show @s mode:sz_$(s)")
    p.fn("mode:sys/size_pick", """
scoreboard players set #kd md.tmp 1
execute if score #a md.tmp matches 131 run scoreboard players set #kd md.tmp 2
execute if score #a md.tmp matches 133 run scoreboard players set #kd md.tmp 4
execute if score #a md.tmp matches 135 run scoreboard players set #kd md.tmp 5
scoreboard players set #mpn md.tmp 1
scoreboard players set #mapf t.sys 0
execute if score #kd md.tmp matches 5 run return run dialog show @s mode:mp_t
execute if score #kd md.tmp matches 1 run return run dialog show @s mode:mp_m
execute if score #kd md.tmp matches 2 run return run dialog show @s mode:mp_q
dialog show @s mode:mp_l
""")
    p.fn("mode:sys/br_time", """
scoreboard players operation #brt md.tmp = #a md.tmp
scoreboard players set #mpn md.tmp 2
scoreboard players set #mapf t.sys 0
dialog show @s mode:mp_b
""")
    p.fn("mode:sys/mp_set", """
scoreboard players operation #mapf t.sys = #a md.tmp
scoreboard players remove #mapf t.sys 3000
function mode:sys/mp_go
""")
    p.fn("mode:sys/mp_go", """
execute if score #mpn md.tmp matches 1 run return run function mode:sys/size_go
execute unless score #mpn md.tmp matches 2 run return 0
scoreboard players operation #a md.tmp = #brt md.tmp
function mode:sys/br_pick
""")
    # map list dialogs (TINP map/random uses #mapf when it is a map of the size being built, then clears it)
    MPK = {"q": ("소형 맵", "green"), "m": ("중형 맵", "yellow"), "l": ("대형 맵", "red"), "b": ("결투전 맵", "aqua"),
           "t": ("전략용 중형 맵", "gold")}

    for kd, (kt, kc) in MPK.items():
        acts = [b("🎲 무작위 맵", 134, "gold", f"{kt} 중 하나를 무작위로 골라요", w=150)]
        for i, m in enumerate(METAS):
            # 2026-12-24: "t" = the tactical medium maps (kind "m" + tac); the medium list leaves them out
            if (kd == "t") != bool(m.get("tac")) or (m.get("kind") != kd and not (kd == "t" and m.get("kind") == "m")):
                continue
            tip = [{"text": str(len(m.get("ffa", [])))}, {"text": " 스폰 지점"}]
            if m.get("caps"):
                tip.append({"text": " · 점령지 A·B·C"})
            if m.get("site"):
                tip.append({"text": " · 폭파지 A·B"})
            if m.get("desc"):
                tip += [{"text": "\n"}, {"translate": f"tinp.mapd.{m['key']}", "fallback": m["desc"]}]
            acts.append({"label": {"translate": f"tinp.map.{m['key']}", "fallback": m["ko"], "color": "white"}, "width": 150,
                         "tooltip": tip,
                         "action": {"type": "minecraft:run_command", "command": f"/trigger md.act set {3000 + i + 1}"}})
        p.json(f"data/mode/dialog/mp_{kd}.json", {"type": "minecraft:multi_action", "title": {"text": f"🗺 {kt} 고르기", "color": kc, "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 310, "contents": {"text": "무작위로 할까요, 맵을 고를까요?", "color": "gray"}}],
            "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True, "actions": acts,
            "exit_action": {"label": {"text": "← 모드 선택", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 82"}}})
    p.fn("mode:sys/size_go", """
execute store result storage mode:tmp sg.kind int 1 run scoreboard players get #kd md.tmp
execute store result storage mode:tmp sg.k int 1 run scoreboard players get #kd md.tmp
execute store result storage mode:tmp sg.mode int 1 run scoreboard players get #szr md.tmp
execute if score #szr md.tmp matches ..99 run return run function mode:start with storage mode:tmp sg
execute if score #szr md.tmp matches 101 run return run function mode:sys/cq_go with storage mode:tmp sg
execute if score #szr md.tmp matches 102 run return run function mode:sys/cqko_go with storage mode:tmp sg
execute if score #szr md.tmp matches 103 run return run function mode:sys/df_go with storage mode:tmp sg
execute if score #szr md.tmp matches 200..299 run return run function mode:sys/vx_go
""")
    # ---- 승리 조건 탭 (2026-12-15 user request: per mode, time / kills etc.). md.act 1000 + 40 i (+0.. goal presets,
    # +20.. time presets, +39 open); typed numbers: triggers md.rg<i> (goal) / md.rt<i> (time, minutes, 0 = none).
    # Older buttons 300..397 still work. RULES rows: key, title, colour, goal var, unit, presets, default, time var, default
    RULES = [("ffa", "개인 데스매치", "yellow", "#gffa", "킬", [10, 15, 20, 25, 30, 40, 50, 75, 100], 25, "#tm1", 10),
             ("tdm", "팀 데스매치", "gold", "#gtdm", "킬(팀 합계)", [20, 30, 50, 75, 100, 150, 200, 300, 500], 50, "#tm2", 10),
             ("skp", "스킬 일반 데스매치 · 스킬 더블", "light_purple", "#gsk", "킬", [5, 10, 15, 20, 25, 30, 40, 50], 15, "#tm7", 10),
             ("aug", "증강 모드 데스매치", "aqua", "#gaug", "킬", [10, 15, 20, 25, 30, 40, 50], 25, "#tm10", 10),
             ("mix", "슈퍼믹스 모드", "gold", "#gmix", "킬", [5, 10, 15, 20, 25, 30, 40], 15, "#tm11", 10),
             ("stp", "스텝업", "green", None, "25킬(고정)", [], 25, "#tm21", 15),
             ("snp", "저격수 대결", "aqua", "#gsnp", "킬", [5, 10, 15, 20, 25, 30, 40], 20, "#tm22", 10),
             ("tm", "섬멸전", "aqua", "#gtm", "승(라운드)", [1, 2, 3, 4, 5, 7, 10], 1, "#tm3", 10),
             ("bomb", "돌파전 · 스킬 돌파전", "light_purple", "#gbw", "승(라운드)", [2, 3, 4, 5, 6, 7], 5, None, 0),
             ("cq", "점령전 · 근접 점령전", "gold", "#gcq", "점", [100, 150, 200, 300, 400, 500, 1000], 200, "#tmcq", 10)]
    TIMES = [0, 3, 5, 10, 15, 20, 30, 45, 60]
    rl, ropen, rin, rdef, rsay = [], [], [], [], ['tellraw @s {"text":"── 승리 조건 (모드별) ──","color":"green"}']
    for i, (key, title, col, gv, unit, pres, gdef, tv, tdef) in enumerate(RULES):
        base = 1000 + 40 * i
        times = [t for t in TIMES if t > 0] if key == "cq" else TIMES
        acts = []
        if gv:
            acts += [b(f"{v}{unit.split('(')[0]}", base + j, "white", w=90) for j, v in enumerate(pres)]
            acts.append({"label": {"text": "✔ 직접 입력한 목표로", "color": "green"}, "width": 190,
                         "action": {"type": "minecraft:dynamic/run_command", "template": f"/trigger md.rg{i} set $(n)"}})
            rl += [f"execute if score #a md.tmp matches {base + j} run scoreboard players set {gv} md.tmp {v}" for j, v in enumerate(pres)]
            rdef.append(f"scoreboard players set {gv} md.tmp {gdef}")
            rin.append(f"execute if score @s md.rg{i} matches 0.. run function mode:sys/rin2 {{v:\"{gv}\",o:\"md.rg{i}\",lo:1,hi:9999}}")
        if tv:
            acts += [b("시간 없음" if t == 0 else f"⏱ {t}분", base + 20 + j, "aqua", w=90) for j, t in enumerate(times)]
            acts.append({"label": {"text": "✔ 직접 입력한 시간으로", "color": "aqua"}, "width": 190,
                         "action": {"type": "minecraft:dynamic/run_command", "template": f"/trigger md.rt{i} set $(t)"}})
            rl += [f"execute if score #a md.tmp matches {base + 20 + j} run scoreboard players set {tv} md.tmp {t}" for j, t in enumerate(times)]
            rdef.append(f"scoreboard players set {tv} md.tmp {tdef}")
            lo = 1 if key == "cq" else 0
            rin.append(f"execute if score @s md.rt{i} matches 0.. run function mode:sys/rin2 {{v:\"{tv}\",o:\"md.rt{i}\",lo:{lo},hi:180}}")
        inputs = []
        if gv:
            inputs.append({"type": "minecraft:text", "key": "n", "label": {"text": f"목표 직접 입력 ({unit})"}, "width": 200, "max_length": 5})
        if tv:
            inputs.append({"type": "minecraft:text", "key": "t", "label": {"text": "시간 직접 입력 (분" + (", 0 = 없음)" if key != "cq" else ")")}, "width": 200, "max_length": 3})
        note = {"stp": "목표는 25킬(최종 근접 무기 처치)로 정해져 있어요 · 시간이 끝나면 가장 높은 단계가 우승",
                "bomb": "먼저 이만큼 라운드를 이기면 우승 · 절반이 지나면 공수 교대 · 라운드 시간은 돌파전 규칙",
                "cq": "점령한 지점마다 1초에 1점 · 목표 점수 또는 시간이 끝났을 때 높은 팀"}.get(key, "목표에 먼저 닿으면 우승 · 시간이 끝나면 가장 높은 쪽이 우승")
        p.json(f"data/mode/dialog/rule_{key}.json", {"type": "minecraft:multi_action",
            "title": {"text": f"🏆 {title}", "color": col, "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 310, "contents": {"text": note, "color": "gray"}}],
            "inputs": inputs, "columns": 5, "pause": False, "after_action": "close", "can_close_with_escape": True,
            "actions": acts,
            "exit_action": {"label": {"text": "← 목표 · 시간", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 390"}}})
        g_part = ({"score": {"name": gv, "objective": "md.tmp"}, "color": "white", "bold": True} if gv else {"text": "25", "color": "white", "bold": True})
        t_part = ([{"text": " · 시간 ", "color": "gray"}, {"score": {"name": tv, "objective": "md.tmp"}, "color": "white"}, {"text": "분", "color": "gray"}] if tv else [])
        say = json.dumps([{"text": f"{title}: ", "color": col}, {"text": "목표 ", "color": "gray"}, g_part, {"text": unit.replace("25킬(고정)", "킬(고정)"), "color": "gray"}] + t_part, ensure_ascii=False)
        rsay.append("tellraw @s " + say)
        p.fn(f"mode:sys/rule_o{i}", f"dialog show @s mode:rule_{key}\ntellraw @s {say}")
        ropen.append(f"execute if score #a md.tmp matches {base + 39} run return run function mode:sys/rule_o{i}")
    rsay.append('tellraw @s {"text":"(시간 0 = 없음 · 결투전은 고른 자기장 시간)","color":"dark_gray"}')
    p.fn("mode:sys/rule2", "\n".join(ropen + ['execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}'] + rl + ["function mode:sys/rules_say"]))
    p.fn("mode:sys/rule_in2", "\n".join(rin))
    p.fn("mode:sys/rin2", """
$scoreboard players operation #v md.tmp = @s $(o)
$scoreboard players set @s $(o) -1
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}
$execute unless score #v md.tmp matches $(lo)..$(hi) run return run tellraw @s {"text":"$(lo)부터 $(hi)까지의 수를 써 주세요","color":"red"}
$scoreboard players operation $(v) md.tmp = #v md.tmp
function mode:sys/rules_say
""")
    p.fn("mode:sys/rules_def2", "\n".join(rdef))
    p.fn("mode:sys/rules_init", "\n".join(
        # worlds where the bug above set every time limit to 0: back to the defaults once
        ["execute unless score #rv md.tmp matches 2 run function mode:sys/rules_def2", "scoreboard players set #rv md.tmp 2"] +
        [f"execute unless score {gv} md.tmp matches 0.. run scoreboard players set {gv} md.tmp {gdef}" for _k, _t, _c, gv, _u, _p, gdef, _tv, _td in RULES if gv] +
        [f"execute unless score {tv} md.tmp matches 0.. run scoreboard players set {tv} md.tmp {td}" for _k, _t, _c, _g, _u, _p, _gd, tv, td in RULES if tv] +
        [f"scoreboard objectives add md.rg{i} trigger" for i in range(len(RULES))] +
        [f"scoreboard objectives add md.rt{i} trigger" for i in range(len(RULES))]))
    # 2026-12-15 fix: a player without a score got 0 from "enable", which counted as typed in (time 0 was applied to
    # every mode and the chat filled up when someone joined) -> start them at -1 first
    _trs = [f"md.rg{i}" for i in range(len(RULES))] + [f"md.rt{i}" for i in range(len(RULES))] + ["md.gf", "md.gt", "md.gs", "md.gw", "md.gm"]
    p.fn("mode:sys/rules_enable", "\n".join(
        [f"execute as @a unless score @s {o} matches -2147483648..2147483647 run scoreboard players set @s {o} -1" for o in _trs] +
        [f"scoreboard players enable @a {o}" for o in _trs]))
    p.json("data/mode/dialog/rules.json", {"type": "minecraft:multi_action", "title": {"text": "🏆 목표 · 시간", "color": "green", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 310, "contents": {"text": "모드마다 목표(킬 · 라운드 · 점수)와 시간 제한을 따로 정해요 · 다음 게임부터 적용", "color": "gray"}}],
        "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b(f"{r[1]} ▸", 1000 + 40 * i + 39, r[2], w=150) for i, r in enumerate(RULES)] +
                   # 2026-12-16 (user: one goals · time menu): the arcade-zone modes (vx) open their own page
                   [{"label": {"text": f"{t} ▸", "color": c}, "width": 150,
                     "action": {"type": "minecraft:run_command", "command": f"/trigger vx.act set {900 + v}"}} for v, t, c in extra7.RULE_ROWS] +
                   [b("📋 지금 설정 보기", 396, "aqua", w=150), b("↺ 모두 기본값으로", 397, "gray", w=150)],
        "exit_action": {"label": {"text": "← 모드 선택", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 82"}}})
    p.fn("mode:sys/rule_act", "\n".join(['execute if score #a md.tmp matches 390 run return run dialog show @s mode:rules', 'execute if score #a md.tmp matches 395 run return run dialog show @s mode:r_time', 'execute if score #a md.tmp matches 394 run return run dialog show @s mode:r_tm', 'execute if score #a md.tmp matches 393 run return run dialog show @s mode:r_skp', 'execute if score #a md.tmp matches 392 run return run dialog show @s mode:r_tdm', 'execute if score #a md.tmp matches 391 run return run dialog show @s mode:r_ffa', 'execute if score #a md.tmp matches 396 run return run function mode:sys/rules_say', 'execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 승리 조건을 바꿀 수 없어요","color":"red"}', 'execute if score #a md.tmp matches 397 run return run function mode:sys/rules_default', 'execute if score #a md.tmp matches 300 run scoreboard players set #gffa md.tmp 10', 'execute if score #a md.tmp matches 301 run scoreboard players set #gffa md.tmp 15', 'execute if score #a md.tmp matches 302 run scoreboard players set #gffa md.tmp 20', 'execute if score #a md.tmp matches 303 run scoreboard players set #gffa md.tmp 25', 'execute if score #a md.tmp matches 304 run scoreboard players set #gffa md.tmp 30', 'execute if score #a md.tmp matches 305 run scoreboard players set #gffa md.tmp 40', 'execute if score #a md.tmp matches 306 run scoreboard players set #gffa md.tmp 50', 'execute if score #a md.tmp matches 307 run scoreboard players set #gffa md.tmp 75', 'execute if score #a md.tmp matches 308 run scoreboard players set #gffa md.tmp 100', 'execute if score #a md.tmp matches 309 run scoreboard players set #gffa md.tmp 150', 'execute if score #a md.tmp matches 320 run scoreboard players set #gtdm md.tmp 20', 'execute if score #a md.tmp matches 321 run scoreboard players set #gtdm md.tmp 30', 'execute if score #a md.tmp matches 322 run scoreboard players set #gtdm md.tmp 50', 'execute if score #a md.tmp matches 323 run scoreboard players set #gtdm md.tmp 75', 'execute if score #a md.tmp matches 324 run scoreboard players set #gtdm md.tmp 100', 'execute if score #a md.tmp matches 325 run scoreboard players set #gtdm md.tmp 150', 'execute if score #a md.tmp matches 326 run scoreboard players set #gtdm md.tmp 200', 'execute if score #a md.tmp matches 327 run scoreboard players set #gtdm md.tmp 300', 'execute if score #a md.tmp matches 328 run scoreboard players set #gtdm md.tmp 500', 'execute if score #a md.tmp matches 329 run scoreboard players set #gtdm md.tmp 1000', 'execute if score #a md.tmp matches 340 run scoreboard players set #gsk md.tmp 5', 'execute if score #a md.tmp matches 341 run scoreboard players set #gsk md.tmp 10', 'execute if score #a md.tmp matches 342 run scoreboard players set #gsk md.tmp 15', 'execute if score #a md.tmp matches 343 run scoreboard players set #gsk md.tmp 20', 'execute if score #a md.tmp matches 344 run scoreboard players set #gsk md.tmp 25', 'execute if score #a md.tmp matches 345 run scoreboard players set #gsk md.tmp 30', 'execute if score #a md.tmp matches 346 run scoreboard players set #gsk md.tmp 40', 'execute if score #a md.tmp matches 347 run scoreboard players set #gsk md.tmp 50', 'execute if score #a md.tmp matches 348 run scoreboard players set #gsk md.tmp 75', 'execute if score #a md.tmp matches 349 run scoreboard players set #gsk md.tmp 100', 'execute if score #a md.tmp matches 360 run scoreboard players set #gtm md.tmp 1', 'execute if score #a md.tmp matches 361 run scoreboard players set #gtm md.tmp 2', 'execute if score #a md.tmp matches 362 run scoreboard players set #gtm md.tmp 3', 'execute if score #a md.tmp matches 363 run scoreboard players set #gtm md.tmp 4', 'execute if score #a md.tmp matches 364 run scoreboard players set #gtm md.tmp 5', 'execute if score #a md.tmp matches 365 run scoreboard players set #gtm md.tmp 6', 'execute if score #a md.tmp matches 366 run scoreboard players set #gtm md.tmp 7', 'execute if score #a md.tmp matches 367 run scoreboard players set #gtm md.tmp 10', 'execute if score #a md.tmp matches 368 run scoreboard players set #gtm md.tmp 13', 'execute if score #a md.tmp matches 369 run scoreboard players set #gtm md.tmp 15', 'execute if score #a md.tmp matches 380 run scoreboard players set #tlm md.tmp 0', 'execute if score #a md.tmp matches 381 run scoreboard players set #tlm md.tmp 3', 'execute if score #a md.tmp matches 382 run scoreboard players set #tlm md.tmp 5', 'execute if score #a md.tmp matches 383 run scoreboard players set #tlm md.tmp 10', 'execute if score #a md.tmp matches 384 run scoreboard players set #tlm md.tmp 15', 'execute if score #a md.tmp matches 385 run scoreboard players set #tlm md.tmp 20', 'execute if score #a md.tmp matches 386 run scoreboard players set #tlm md.tmp 30', 'execute if score #a md.tmp matches 387 run scoreboard players set #tlm md.tmp 45', 'execute if score #a md.tmp matches 388 run scoreboard players set #tlm md.tmp 60', 'execute if score #a md.tmp matches 389 run scoreboard players set #tlm md.tmp 90', 'function mode:sys/rules_say']))
    p.fn("mode:sys/rule_in", "\n".join(['function mode:sys/rule_in2', 'execute if score @s md.gf matches 0.. run function mode:sys/rin_ffa', 'execute if score @s md.gt matches 0.. run function mode:sys/rin_tdm', 'execute if score @s md.gs matches 0.. run function mode:sys/rin_skp', 'execute if score @s md.gw matches 0.. run function mode:sys/rin_tm', 'execute if score @s md.gm matches 0.. run function mode:sys/rin_time']))
    p.fn("mode:sys/rules_default", "function mode:sys/rules_def2\nfunction mode:sys/call {f:\"vx:sys/rules_def\"}")
    p.fn("mode:sys/rules_say", "\n".join(rsay + ['function mode:sys/call {f:"vx:sys/rules_say"}']))
    # command versions
    p.fn("mode:goal_skp", "$scoreboard players set #gsk md.tmp $(kills)")
    p.fn("mode:rounds", "$scoreboard players set #gtm md.tmp $(wins)")
    p.fn("mode:time", "$scoreboard players set #tlm md.tmp $(min)")
    p.fn("mode:rules", "dialog show @s mode:rules")
    # infection (separate pack TINP_Infection, 2026-12-14): started through its own inf:start
    p.fn("mode:sys/inf_go", """
scoreboard players set #hasi md.tmp 0
execute store result score #hasi md.tmp run function mode:sys/ret {f:"inf:sys/ping"}
execute unless score #hasi md.tmp matches 1 run return run tellraw @s {"text":"VS 플레이어는 TINP_Infection 데이터팩이 있어야 해요","color":"red"}
function mode:sys/call {f:"inf:start"}
""")
    # conquest (separate pack TINP_Conquest, 2026-12-15): started through cq:start {kind}
    p.fn("mode:sys/cq_go", """
scoreboard players operation #goal cq.tmp = #gcq md.tmp
scoreboard players operation #gmin cq.tmp = #tmcq md.tmp
scoreboard players set #hasc md.tmp 0
execute store result score #hasc md.tmp run function mode:sys/ret {f:"cq:sys/ping"}
execute unless score #hasc md.tmp matches 1 run return run tellraw @s {"text":"점령전은 TINP_Conquest 데이터팩이 있어야 해요","color":"red"}
$function mode:sys/call {f:"cq:start {kind:$(k)}"}
""")
    # defense (separate pack TINP_Defense, 2026-12-15): started through df:start {kind}
    p.fn("mode:sys/df_go", """
scoreboard players set #hasd md.tmp 0
execute store result score #hasd md.tmp run function mode:sys/ret {f:"df:sys/ping"}
execute unless score #hasd md.tmp matches 1 run return run tellraw @s {"text":"VS 언데드는 TINP_Defense 데이터팩이 있어야 해요","color":"red"}
scoreboard players set #dfe md.tmp 0
execute if score #dfx md.tmp matches 1 run scoreboard players set #dfe md.tmp 1
scoreboard players set #dfx md.tmp 0
$execute if score #dfe md.tmp matches 0 run function mode:sys/call {f:"df:start {kind:$(k)}"}
$execute if score #dfe md.tmp matches 1 run function mode:sys/call {f:"df:start_ex {kind:$(k)}"}
""")
    p.fn("mode:sys/cqko_go", """
scoreboard players operation #goal cq.tmp = #gcq md.tmp
scoreboard players operation #gmin cq.tmp = #tmcq md.tmp
scoreboard players set #hasc md.tmp 0
execute store result score #hasc md.tmp run function mode:sys/ret {f:"cq:sys/ping"}
execute unless score #hasc md.tmp matches 1 run return run tellraw @s {"text":"근접 점령전은 TINP_Conquest 데이터팩이 있어야 해요","color":"red"}
$function mode:sys/call {f:"cq:start_ko {kind:$(k)}"}
""")
    # battle royale start weapon (#brk md.tmp): 0 fixed (knife + Saber P9), 1 knife + random pistol, 2 random melee
    # only, 3 nothing (menu only). Used by every battle royale mode (4, 6, 8, 9, classic).
    p.json("data/mode/dialog/brk.json", {"type": "minecraft:multi_action", "title": {"text": "결투전 · 시작 무기", "color": "yellow", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": "결투전을 시작할 때 처음 가지고 있는 무기 (모든 결투전에 적용)", "color": "gray"}}],
        "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b("🔫 고정 권총", 46, "white", "칼 + 세이버 P9 (기본)"), b("🎲 무작위 권총", 47, "aqua", "칼 + 권총 14종 중 하나"),
                    b("🔪 근접 무기만", 48, "gold", "근접 무기 10종 중 하나만"), b("✋ 없음", 49, "gray", "아무 무기 없이 시작 · 상자에서 찾기")],
        "exit_action": {"label": {"text": "← 결투전", "color": "gray"}, "width": 200, "action": {"type": "minecraft:run_command", "command": "/trigger md.act set 85"}}})
    p.fn("mode:sys/brk_menu", """
function mode:sys/brk_say
dialog show @s mode:brk
""")
    p.fn("mode:sys/brv", """
$scoreboard players set #dup md.tmp $(d)
$scoreboard players set #tsz md.tmp $(t)
scoreboard players set #tbr md.tmp 0
execute if score #tsz md.tmp matches 2.. run scoreboard players set #tbr md.tmp 2
dialog show @s mode:br
""")
    # 2026-12-17 (user request): alone in the lobby -> warn (not enough players) and point to 탈출 모드 first
    p.fn("mode:sys/brsel", """
$data modify storage mode:tmp bs set value {d:$(d),s:$(s)}
execute store result score #np md.tmp if entity @a
execute if score #np md.tmp matches 1 unless score #sok md.tmp matches 1 run return run function mode:sys/solo_warn
scoreboard players set #sok md.tmp 0
scoreboard players set #vsp md.tmp 0
$scoreboard players set #dup md.tmp $(d)
$scoreboard players set #bsz md.tmp $(s)
scoreboard players set #tsz md.tmp 0
scoreboard players set #tbr md.tmp 0
execute if score #bsz md.tmp matches 1 run return run dialog show @s mode:tsz_sd
execute if score #bsz md.tmp matches 2 run return run dialog show @s mode:tsz_sds
dialog show @s mode:br
""")
    p.fn("mode:sys/tsz", """
scoreboard players set #tsz md.tmp 0
scoreboard players set #tbr md.tmp 0
execute if score #a md.tmp matches 126 run scoreboard players set #tsz md.tmp 2
execute if score #a md.tmp matches 127 run scoreboard players set #tsz md.tmp 4
execute if score #tsz md.tmp matches 2.. run scoreboard players set #tbr md.tmp 2
dialog show @s mode:br
""")
    p.fn("mode:sys/brk_pick", """
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"게임 중에는 시작 무기를 바꿀 수 없어요","color":"red"}
scoreboard players operation #brk md.tmp = #a md.tmp
scoreboard players remove #brk md.tmp 46
function mode:sys/brk_say
""")
    p.fn("mode:sys/brk_say", """
execute unless score #brk md.tmp matches 1..3 run tellraw @s {"text":"결투전 시작 무기: 🔫 고정 권총 (칼 + 세이버 P9)","color":"yellow"}
execute if score #brk md.tmp matches 1 run tellraw @s {"text":"결투전 시작 무기: 🎲 무작위 권총 (칼 + 권총 하나)","color":"yellow"}
execute if score #brk md.tmp matches 2 run tellraw @s {"text":"결투전 시작 무기: 🔪 근접 무기만","color":"yellow"}
execute if score #brk md.tmp matches 3 run tellraw @s {"text":"결투전 시작 무기: ✋ 없음","color":"yellow"}
""")
    p.fn("mode:br_kit", """
scoreboard players set #brk md.tmp -1
$scoreboard players set #brk md.tmp $(k)
execute unless score #brk md.tmp matches 0..3 run scoreboard players set #brk md.tmp 0
""")
    p.fn("mode:sys/br_pick", """
scoreboard players operation #brm md.tmp = #a md.tmp
scoreboard players remove #brm md.tmp 40
scoreboard players set #k md.tmp 300
scoreboard players operation #brm md.tmp *= #k md.tmp
execute if score #vsp md.tmp matches 1 run return run function mode:sys/space_go
execute if score #tsz md.tmp matches 2.. if score #dup md.tmp matches 8 run return run function mode:sys/br_ask {mode:24}
execute if score #tsz md.tmp matches 2.. if score #dup md.tmp matches 3 run return run function mode:sys/br_ask {mode:14}
execute if score #tsz md.tmp matches 2.. if score #dup md.tmp matches 4 run return run function mode:sys/br_ask {mode:16}
execute if score #tsz md.tmp matches 2.. if score #dup md.tmp matches 6 run return run function mode:sys/br_ask {mode:32}
execute if score #tsz md.tmp matches 2.. if score #dup md.tmp matches 1 run return run function mode:sys/br_ask {mode:33}
execute if score #tsz md.tmp matches 2.. if score #dup md.tmp matches 2 run return run function mode:sys/br_ask {mode:34}
execute if score #tsz md.tmp matches 2.. if score #dup md.tmp matches 9 run return run function mode:sys/br_ask {mode:36}
execute if score #tsz md.tmp matches 2.. run return run function mode:sys/br_ask {mode:6}
execute if score #dup md.tmp matches 1 run return run function mode:sys/br_ask {mode:8}
execute if score #dup md.tmp matches 2 run return run function mode:sys/br_ask {mode:9}
execute if score #dup md.tmp matches 3 run return run function mode:sys/br_ask {mode:13}
execute if score #dup md.tmp matches 4 run return run function mode:sys/br_ask {mode:15}
execute if score #dup md.tmp matches 6 run return run function mode:sys/br_ask {mode:18}
execute if score #dup md.tmp matches 7 run return run function mode:sys/br_ask {mode:19}
execute if score #dup md.tmp matches 8 run return run function mode:sys/br_ask {mode:23}
execute if score #dup md.tmp matches 9 run return run function mode:sys/br_ask {mode:35}
function mode:sys/br_ask {mode:4}
""")
    # alone (2026-12-15 user request): ask about 탈출 모드 = this 결투전 with keys in 8..10 chests (2026-12-15: was 5..7), an exit and 30..35 bots
    p.fn("mode:sys/br_ask", """
$data modify storage mode:tmp bp set value {mode:$(mode),kind:3}
function mode:start with storage mode:tmp bp
""")
    p.fn("mode:sys/solo_warn", """
tellraw @s {"text":"⚠ 플레이어가 부족해요 · 결투전은 여러 명이 함께 하는 모드예요 · 혼자라면 🪂 결투 모드의 🔑 탈출 모드를 해 보세요","color":"gold"}
playsound minecraft:block.note_block.bass master @s ~ ~ ~ 1 0.8
dialog show @s mode:solo
""")
    # md.act 123 = 탈출 모드, 124 = the 결투전 anyway (the team size / zone time dialogs of brsel, without the warning)
    p.fn("mode:sys/solo", """
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"이미 게임이 진행 중이에요","color":"red"}
execute if score #a md.tmp matches 123 run return run function mode:sys/esc_mode
execute unless data storage mode:tmp bs.d run return 0
scoreboard players set #sok md.tmp 1
function mode:sys/brsel with storage mode:tmp bs
""")
    p.fn("mode:sys/again", """
# variant modes (vx pack) start again through vx:start
execute if score #vx md.tmp matches 1.. run return run function mode:sys/call {f:"vx:hook/again"}
# 탈출 모드 again (2026-12-17: its own mode, the same rules)
execute if score #esc md.tmp matches 1 run return run function mode:sys/esc_mode
execute store result storage mode:tmp a.mode int 1 run scoreboard players get #mode md.tmp
execute store result storage mode:tmp a.kind int 1 run scoreboard players get #kind md.tmp
# 2026-12-15: the number that was asked for (12..18 start another mode with flags)
execute if score #req md.tmp matches 1.. store result storage mode:tmp a.mode int 1 run scoreboard players get #req md.tmp
function mode:start with storage mode:tmp a
""")
    # ---- start: everyone to the lobby, build a random map of the kind, wait
    p.fn("mode:start", f"""
scoreboard players set #vx md.tmp 0
execute if score #vxq md.tmp matches 1.. run scoreboard players operation #vx md.tmp = #vxq md.tmp
scoreboard players set #vxq md.tmp 0
execute unless data storage tinp:map cur run return run tellraw @s {{"text":"There Is No Player 데이터팩이 필요해요","color":"red"}}
$scoreboard players set #want md.tmp $(mode)
execute if score #want md.tmp matches 12 run scoreboard players set #want md.tmp 5
execute if score #want md.tmp matches 13.. run scoreboard players set #want md.tmp 4
scoreboard players set #hasb md.tmp 0
execute if score #want md.tmp matches 5 store result score #hasb md.tmp run function mode:sys/ret {{f:"bomb:sys/ping"}}
execute if score #want md.tmp matches 5 unless score #hasb md.tmp matches 1 run return run tellraw @s {{"text":"돌파전은 TINP_Bomb 데이터팩이 있어야 해요","color":"red"}}
function mode:sys/reset_all
$scoreboard players set #want md.tmp $(mode)
scoreboard players operation #req md.tmp = #want md.tmp
# 탈출 모드 (2026-12-15 user request, alone): asked for by mode:sys/solo / again (#erq); the bot pack keeps 30..35 bots
scoreboard players set #esc md.tmp 0
execute if score #erq md.tmp matches 1 run scoreboard players set #esc md.tmp 1
scoreboard players set #erq md.tmp 0
# 2026-12-15 new modes: 21 step-up (personal deathmatch 1 + #stp), 22 롱샷 (1 + #snp, snipers + melee only),
# 23 / 24 casual 결투전 (the normal 결투전 13 / 14 + #cas: one revival on an airship)
scoreboard players set #stp md.tmp 0
scoreboard players set #snp md.tmp 0
scoreboard players set #cas md.tmp 0
# 2026-12-16 variant modes (separate pack TINP_Variants, vx): vx:start puts its number in #vxq and starts a base
# mode here; #vx = that number for this game (0 = a normal game). The hooks below call vx functions dynamically
# (nothing happens without the pack). #vxnr 1 = no deathmatch regeneration, #vxw 1 = the vx pack decides the winner.
scoreboard players set #vxnr md.tmp 0
scoreboard players set #vxw md.tmp 0
execute if score #want md.tmp matches 21 run scoreboard players set #stp md.tmp 1
execute if score #want md.tmp matches 22 run scoreboard players set #snp md.tmp 1
execute if score #want md.tmp matches 21..22 run scoreboard players set #want md.tmp 1
execute if score #want md.tmp matches 23..24 run scoreboard players set #cas md.tmp 1
execute if score #want md.tmp matches 23 run scoreboard players set #want md.tmp 13
execute if score #want md.tmp matches 24 run scoreboard players set #want md.tmp 14
# skill bomb (12, 2026-12-14): the bomb mode (5) with #skb 1 = one random skill weapon per round
scoreboard players set #skb md.tmp 0
scoreboard players set #skbk t.sys 0
execute if score #want md.tmp matches 12 run scoreboard players set #skb md.tmp 1
# 2026-12-16 (user request): skill bomb classes (TINP SKB_KITS, 3 shared + 5 attack + 5 defence)
execute if score #want md.tmp matches 12 run scoreboard players set #skbk t.sys 1
execute if score #want md.tmp matches 12 run scoreboard players set #want md.tmp 5
# 2026-12-16 (user report: the kit window opened twice): in the bomb mode the mode pack opens the kit window itself
# (bomb_kits), so TINP's arena/kit does not open it again when bomb:start gives the kits
scoreboard players set #kitnm t.sys 0
execute if score #want md.tmp matches 5 run scoreboard players set #kitnm t.sys 1
# classic battle royale (13, 2026-12-15): mode 4 with #brc 1 = no skills, no augments, no skill cards in chests
scoreboard players set #brc md.tmp 0
scoreboard players set #brcl t.sys 0
execute if score #want md.tmp matches 13 run scoreboard players set #brc md.tmp 1
execute if score #want md.tmp matches 13 run scoreboard players set #want md.tmp 4
# 2026-12-15 결투전: 14 classic duo/squad · 15 asura solo · 16 asura duo · 17 standard (random skill, no cards) ·
# 18 realism (no skills, augments, cards, hearts, zone suits, upgrades: TINP #brr)
scoreboard players set #brr t.sys 0
scoreboard players set #brmix t.sys 0
execute if score #want md.tmp matches 15..16 run scoreboard players set #brmix t.sys 1
execute if score #want md.tmp matches 14 run scoreboard players set #brc md.tmp 1
execute if score #want md.tmp matches 14 run scoreboard players set #want md.tmp 6
execute if score #want md.tmp matches 15..16 run scoreboard players set #augon t.sys 1
execute if score #want md.tmp matches 15 run scoreboard players set #want md.tmp 4
execute if score #want md.tmp matches 16 run scoreboard players set #want md.tmp 6
execute if score #want md.tmp matches 18 run scoreboard players set #brc md.tmp 1
execute if score #want md.tmp matches 18 run scoreboard players set #brcl t.sys 1
execute if score #want md.tmp matches 18 run scoreboard players set #brr t.sys 1
execute if score #want md.tmp matches 18 run scoreboard players set #want md.tmp 4
# 19 SE (2026-12-15): one skill slot + random weapon kinds at the start + one random skill (mode:sys/se_kit)
scoreboard players set #se md.tmp 0
execute if score #want md.tmp matches 19 run scoreboard players set #se md.tmp 1
execute if score #want md.tmp matches 19 run scoreboard players set #want md.tmp 4
# 2026-12-16 (user request): 32 realism duo · 33 double-up duo · 34 augment duo · 35 / 36 classic solo / duo (no
# skills at all, no skill cards in the chests, no augments). #nosk 1 = skills off for this game, #cls 1 = classic
scoreboard players set #nosk md.tmp 0
scoreboard players set #cls md.tmp 0
execute if score #want md.tmp matches 32 run scoreboard players set #brc md.tmp 1
execute if score #want md.tmp matches 32 run scoreboard players set #brcl t.sys 1
execute if score #want md.tmp matches 32 run scoreboard players set #brr t.sys 1
execute if score #want md.tmp matches 33 run function tinp:skill/double {{on:1}}
execute if score #want md.tmp matches 34 run scoreboard players set #augon t.sys 1
execute if score #want md.tmp matches 34 run scoreboard players set #nosk md.tmp 1
execute if score #want md.tmp matches 35..36 run scoreboard players set #brc md.tmp 1
execute if score #want md.tmp matches 35..36 run scoreboard players set #brcl t.sys 1
execute if score #want md.tmp matches 35..36 run scoreboard players set #nosk md.tmp 1
execute if score #want md.tmp matches 35..36 run scoreboard players set #cls md.tmp 1
execute if score #want md.tmp matches 35 run scoreboard players set #want md.tmp 4
execute if score #want md.tmp matches 32..36 run scoreboard players set #want md.tmp 6
# 무작위 능력 모드 (2026-12-15, the old 스킬 결투전 = requested 4 / 6): a random special ability at the start (br_kit)
scoreboard players set #ext md.tmp 0
# 2026-12-15 user report: checked on #want, so every 결투전 (13..19 are 4 / 6 by now) got the 확장 roll -> #req
execute if score #req md.tmp matches 4 run scoreboard players set #ext md.tmp 1
execute if score #req md.tmp matches 6 run scoreboard players set #ext md.tmp 1
# 일반 결투전 (13 solo · 14 duo / squad, 2026-12-15 user correction): starts with one random skill (br_kit)
scoreboard players set #rsk md.tmp 0
execute if score #req md.tmp matches 13..14 run scoreboard players set #rsk md.tmp 1
execute if score #req md.tmp matches 23..24 run scoreboard players set #rsk md.tmp 1
# 20 double-up skill deathmatch (2026-12-15): skill deathmatch (7) with two skill slots
scoreboard players set #dsk md.tmp 0
execute if score #want md.tmp matches 20 run scoreboard players set #dsk md.tmp 1
execute if score #want md.tmp matches 20 run scoreboard players set #want md.tmp 7
execute if score #dsk md.tmp matches 1 run function tinp:skill/double {{on:1}}
# skill slots (2026-12-15 user list): none = realism, augment deathmatch, augment 결투전; two (slots 8 · 9) =
# double-up, asura 결투전, supermix; every other skill mode has one (slot 9)
execute if score #want md.tmp matches 8 run function tinp:skill/double {{on:1}}
execute if score #brmix t.sys matches 1 run function tinp:skill/double {{on:1}}
execute if score #want md.tmp matches 11 run function tinp:skill/double {{on:1}}
execute if score #want md.tmp matches 7 run scoreboard players set #skpvp t.sys 1
execute if score #want md.tmp matches 11 run scoreboard players set #skpvp t.sys 1
# augments (TINP aug/*): 9 battle royale chests give augment cards, 10 / 11 one card per kill
execute if score #want md.tmp matches 9..11 run scoreboard players set #augon t.sys 1
execute if score #want md.tmp matches 10..11 run scoreboard players set #augkill t.sys 1
scoreboard players set #skfix t.sys 1
scoreboard players set #skon t.sys 0
execute if score #want md.tmp matches 4 run scoreboard players set #skon t.sys 1
execute if score #want md.tmp matches 6..8 run scoreboard players set #skon t.sys 1
execute if score #want md.tmp matches 11 run scoreboard players set #skon t.sys 1
execute if score #skb md.tmp matches 1 run scoreboard players set #skon t.sys 1
execute if score #brr t.sys matches 1 run scoreboard players set #skon t.sys 0
execute if score #nosk md.tmp matches 1 run scoreboard players set #skon t.sys 0
scoreboard players operation #dblc t.sys = #skon t.sys
# classic / realism (#brc): no skill at all, not even the one picked in the menu (#dblc 1 -> TINP skill/base removes it)
execute if score #brc md.tmp matches 1 run scoreboard players set #dblc t.sys 1
scoreboard players operation #sklock t.sys = #skon t.sys
execute if score #want md.tmp matches 1..2 run scoreboard players set #kitmode t.sys 1
execute if score #want md.tmp matches 3 run scoreboard players set #kitmode t.sys 2
execute if score #want md.tmp matches 5 run scoreboard players set #kitmode t.sys 2
execute if score #want md.tmp matches 7 run scoreboard players set #kitmode t.sys 3
execute if score #want md.tmp matches 10 run scoreboard players set #kitmode t.sys 1
execute if score #want md.tmp matches 11 run scoreboard players set #kitmode t.sys 3
# step-up / 롱샷: this pack gives the gear (kitmode 4: no TINP kit, no menu weapons)
execute if score #stp md.tmp matches 1 run scoreboard players set #kitmode t.sys 4
execute if score #snp md.tmp matches 1 run scoreboard players set #kitmode t.sys 4
execute if score #vx md.tmp matches 1.. run function mode:sys/call {{f:"vx:hook/flags"}}
function tinp:arena/new_game
scoreboard players operation #mode md.tmp = #want md.tmp
$scoreboard players set #kind md.tmp $(kind)
scoreboard players set #st md.tmp 1
scoreboard players set #lt md.tmp 200
tag @a remove md.in
tag @a add md.in
scoreboard players reset * md.k
scoreboard players set @a md.k 0
scoreboard players reset * md.tk
scoreboard players set @a md.dc 0
# 2026-12-15 (user request): an odd number of players in a team mode -> everyone picks red / blue / spectate
# (dialog mode:teampick, md.act 120..122, while the map is built); nobody who has not picked is left out (mode:sys/go)
tag @a remove md.spec
tag @a remove md.pick
execute store result score #np md.tmp if entity @a
scoreboard players operation #odd md.tmp = #np md.tmp
scoreboard players operation #odd md.tmp %= #2 md.tmp
execute if score #mode md.tmp matches 2..3 if score #odd md.tmp matches 0 as @a[sort=random] run function mode:sys/assign
execute if score #mode md.tmp matches 5 if score #odd md.tmp matches 0 as @a[sort=random] run function mode:sys/assign
execute if score #mode md.tmp matches 2..3 if score #odd md.tmp matches 1 run function mode:sys/pick_open
execute if score #mode md.tmp matches 5 if score #odd md.tmp matches 1 run function mode:sys/pick_open
execute if score #mode md.tmp matches 6 run function mode:sys/tbr_n
execute if score #mode md.tmp matches 6 as @a[sort=random] run function mode:sys/assign4
gamemode adventure @a
execute as @a run function mode:sys/to_lobby
$scoreboard players set #maprand t.sys $(kind)
function tinp:arena/go
scoreboard players set #maprand t.sys 0
function mode:sys/say_mode
function mode:sys/say_req
title @a times 5 60 10
title @a subtitle {{"text":"맵을 짓는 중 · 로비에서 기다려 주세요","color":"gray"}}
""")
    p.fn("mode:sys/say_mode", "\n".join(
        f'execute if score #mode md.tmp matches {k} run title @a title {{"text":"{v}","color":"gold","bold":true}}' for k, v in MODES.items()))
    tl = []
    for k, v in REQ_TITLES.items():
        tl.append(f'execute if score #req md.tmp matches {k} run title @a title {{"text":"{v}","color":"gold","bold":true}}')
    for k in (6, 14, 16, 24, 32, 33, 34, 36):
        v = REQ_TITLES.get(k, MODES[6])
        for t, lab in ((2, "듀오"), (4, "스쿼드")):
            tl.append(f'execute if score #req md.tmp matches {k} if score #tsz md.tmp matches {t} run title @a title {{"text":"{v} · {lab}","color":"gold","bold":true}}')
    tl.append('execute if score #esc md.tmp matches 1 run title @a title {"text":"🔑 탈출 모드","color":"gold","bold":true}')
    p.fn("mode:sys/say_req", "\n".join(tl))
    # team battle royale (2026-12-15): ceil(players / team size) teams, 2..8
    p.fn("mode:sys/tbr_n", f"""
execute unless score #tsz md.tmp matches 1.. run scoreboard players set #tsz md.tmp 2
execute store result score #tbr md.tmp if entity @a
scoreboard players operation #tbr md.tmp += #tsz md.tmp
scoreboard players remove #tbr md.tmp 1
scoreboard players operation #tbr md.tmp /= #tsz md.tmp
execute if score #tbr md.tmp matches ..1 run scoreboard players set #tbr md.tmp 2
execute if score #tbr md.tmp matches {len(TEAMS) + 1}.. run scoreboard players set #tbr md.tmp {len(TEAMS)}
""")
    # join the team (of the first #tbr) with the fewest players
    p.fn("mode:sys/assign4", "\n".join(
        [f"execute store result score #c{i} md.tmp if entity @a[team={t}]" for i, (t, ko, c) in enumerate(TEAMS)] +
        [f"execute if score #tbr md.tmp matches ..{i} run scoreboard players set #c{i} md.tmp 9999" for i in range(2, len(TEAMS))] +
        ["scoreboard players operation #min md.tmp = #c0 md.tmp"] +
        [f"scoreboard players operation #min md.tmp < #c{i} md.tmp" for i in range(1, len(TEAMS))] +
        [f"execute if score #c{i} md.tmp = #min md.tmp run return run team join {t} @s" for i, (t, ko, c) in enumerate(TEAMS)]))
    p.fn("mode:sys/assign", """
execute store result score #r md.tmp if entity @a[team=md_red]
execute store result score #b md.tmp if entity @a[team=md_blue]
execute if score #r md.tmp <= #b md.tmp run return run team join md_red @s
team join md_blue @s
""")
    # waiting: hold players in the lobby until TINP finished the map and at least 10 s passed
    p.fn("mode:sys/t_wait", f"""
scoreboard players remove #lt md.tmp 1
execute as @a[tag=md.in] unless entity @s[x={lx - 16},y={ly - 5},z={lz - 16},dx=32,dy=30,dz=32] run tp @s {lx} {ly + 1} {lz + 4}
execute if score #lt md.tmp matches 1.. run return 0
execute if score #pend t.sys matches 1 run return 0
function mode:sys/go
""")

    # ---- mode descriptions in chat when the game starts (2026-12-15 user request; texts from the user)
    from extra import mode_desc, desc_prep
    KILLS = "승리 킬 수"
    WIN = "승리 조건"
    SKILL_SLOT = "(우클릭시 8번 슬롯 / Shift + 우클릭시 9번 슬롯에 스킬 등록)"
    DESCS = [
        ("1", None, "개인 데스매치", None, (KILLS, ("#gffa", "md.tmp")), ["클레식 데스매치 입니다. 사망 후 부활시 무작위 무기를 가지고 시작합니다."]),
        ("2", None, "팀 데스매치", None, ("팀 승리 킬 수", ("#gtdm", "md.tmp")), ["레드 대 블루 팀전입니다. 사망 후 3초 뒤 부활합니다.", "팀 합계 목표 킬을 먼저 채우세요."]),
        ("3", None, "섬멸전", None, (WIN, "상대 팀 전멸"), ["사망 시 부활하지 않습니다. 상대를 전부 섬멸하세요."]),
        ("5", None, "돌파전", None, (WIN, "목표물 파괴 / 보호 또는 상대 팀 전멸"), ["사망 시 부활하지 않습니다. 상대를 전부 섬멸하거나 목표를 파괴 / 보호하세요."]),
        ("12", None, "스킬 돌파전", None, (WIN, "목표물 파괴/보호 또는 상대 팀 전멸"), ["사망 시 부활하지 않습니다. 상대를 전부 섬멸하거나 목표를 파괴 / 보호하세요.", "스킬을 가지고 전투합니다. 전투에 맞게 응용하세요."]),
        ("21", None, "스텝업", None, (WIN, "최종 무기로 적 처치 (도합 25킬)"), ["킬을 할 때마다 무기가 바뀝니다.", "25킬을 먼저 달성하면 승리합니다."]),
        ("22", None, "저격수 대결", None, (KILLS, ("#gsnp", "md.tmp")), ["저격소총만 쓸 수 있습니다. 완벽한 저격수가 되어보세요."]),
        ("23", None, "투핸드 모드 솔로", None, (WIN, "끝까지 생존"), ["한번의 기회를 더 줍니다. 생존하세요."]),
        ("24", "2", "투핸드 모드 듀오", None, (WIN, "끝까지 생존"), ["한번의 기회를 더 줍니다. 생존하세요."]),
        ("13", None, "스킬 일반 결투전 솔로", "TINP R v1", (WIN, "끝까지 생존"), ["최후의 1인이 되어 승자의 맛을 느끼세요."]),
        ("14", "2", "스킬 일반 결투전 듀오", "TINP R v1", (WIN, "끝까지 생존"), ["최후의 2인이 되어 승자의 맛을 느끼세요."]),
        ("18", None, "하드코어 결투전 솔로", None, (WIN, "끝까지 생존"), ["조금 더 현실적인 배틀로얄 입니다. 스킬 · 무기 강화 · 증강은 없고, 무기 파츠는 나옵니다.", "오직 실력만으로 승부를 봅니다."]),
        ("4", None, "무작위 능력 모드 솔로", None, (WIN, "끝까지 생존"), ["시작할 때 특수 능력을 받습니다. 잘 응용해서 끝까지 살아남으세요."]),
        ("6", "2", "무작위 능력 모드 듀오", None, (WIN, "끝까지 생존"), ["시작할 때 특수 능력을 받습니다. 잘 응용해서 끝까지 살아남으세요."]),
        ("6", "4", "무작위 능력 모드 스쿼드", None, (WIN, "끝까지 생존"), ["시작할 때 특수 능력을 받습니다. 잘 응용해서 끝까지 살아남으세요."]),
        ("8", None, "스킬 더블 결투전 솔로", "TINP v2 SE", (WIN, "끝까지 생존"), ["2개의 스킬 슬롯을 가지고 시작합니다.", "재미도 두배, 효율도 두배, 응용도 두배.", SKILL_SLOT]),
        ("9", None, "증강 모드 결투전 솔로", "TINP v2 SE", (WIN, "끝까지 생존"), ["다양한 증강을 이용하여 최후의 1인이 되세요."]),
        ("15", None, "믹스 모드 결투전 솔로", None, (WIN, "끝까지 생존"), ["스킬 + 증강 시스템이 합쳐진 믹스 모드입니다.", "모든 시스템을 응용하여 최후의 1인이 되세요."]),
        ("16", None, "믹스 모드 결투전 듀오", None, (WIN, "끝까지 생존"), ["스킬 + 증강 시스템이 합쳐진 믹스 모드입니다.", "모든 시스템을 응용하여 최후의 1팀이 되세요."]),
        ("7", None, "스킬 일반 데스매치", None, (KILLS, ("#gsk", "md.tmp")), ["스킬 카드가 맵 전체에 떨어집니다. 최대한 많은 적을 처치하세요.", "(우클릭시 9번 슬롯에 스킬 등록)"]),
        ("20", None, "스킬 더블 데스매치", None, (KILLS, ("#gsk", "md.tmp")), ["스킬 카드가 맵 전체에 떨어집니다. 최대한 많은 적을 처치하세요.", SKILL_SLOT]),
        ("10", None, "증강 모드 데스매치", None, (KILLS, ("#gffa", "md.tmp")), ["적을 처치할 때 마다 증강 카드를 획득합니다."]),
        ("11", None, "슈퍼믹스 모드", None, (KILLS, ("#gsk", "md.tmp")), ["스킬이 맵에 떨어지고, 적 처치시 증강을 획득합니다.", "이게 바로 제대로 된 믹스 모드 아니겠어요?", SKILL_SLOT]),
        ("32", "4", "하드코어 결투전 스쿼드", None, (WIN, "끝까지 생존"), ["조금 더 현실적인 배틀로얄 입니다. 스킬 · 무기 강화 · 증강은 없고, 무기 파츠는 나옵니다.", "최후의 팀이 되세요."]),
        ("36", "4", "일반 결투전 스쿼드", None, (WIN, "끝까지 생존"), ["스킬도 증강도 없는 결투전입니다.", "총과 보급품만으로 최후의 팀이 되세요."]),
        ("32", None, "하드코어 결투전 듀오", None, (WIN, "끝까지 생존"), ["조금 더 현실적인 배틀로얄 입니다. 스킬 · 무기 강화 · 증강은 없고, 무기 파츠는 나옵니다.", "오직 실력만으로 승부를 봅니다."]),
        ("33", None, "스킬 더블 결투전 듀오", "TINP v2 SE", (WIN, "끝까지 생존"), ["2개의 스킬 슬롯을 가지고 시작합니다.", "재미도 두배, 효율도 두배, 응용도 두배.", SKILL_SLOT]),
        ("34", None, "증강 모드 결투전 듀오", "TINP v2 SE", (WIN, "끝까지 생존"), ["다양한 증강을 이용하여 최후의 1팀이 되세요."]),
        ("35", None, "일반 결투전 솔로", None, (WIN, "끝까지 생존"), ["스킬도 증강도 없는 결투전입니다.", "총과 보급품만으로 끝까지 살아남으세요."]),
        ("36", None, "일반 결투전 듀오", None, (WIN, "끝까지 생존"), ["스킬도 증강도 없는 결투전입니다.", "총과 보급품만으로 끝까지 살아남으세요."]),
        ("19", None, "스타트업 모드 솔로", "TINP v2 SE", (WIN, "끝까지 생존"), ["독특한 시스템을 가진 버전에서 가져왔습니다.", "어짜피 1명만 살아남으니 신경쓰지 마세요."]),
    ]
    # variant modes (vx pack) print their own description (vx:hook/go)
    disp = ["execute if score #vx md.tmp matches 1.. run return 0", desc_prep("mode:tmp")]
    mode_desc(p, "mode:sys/desc_esc", "탈출 모드", None, (WIN, "탈출 성공"),
              ["상자에서 지도를 찾아 탈출 지점을 여세요.", "몰려오는 봇을 피해 자기장이 닫히기 전에 탈출하세요."])
    disp.append("execute if score #esc md.tmp matches 1 run return run function mode:sys/desc_esc with storage mode:tmp ds")
    for req, tsz, title, ver, win, texts in DESCS:
        fid = req + ("t" + tsz if tsz else "")
        mode_desc(p, f"mode:sys/desc_{fid}", title, ver, win, texts)
        cond = f"if score #req md.tmp matches {req}" + (f" if score #tsz md.tmp matches {tsz}" if tsz else "")
        disp.append(f"execute {cond} run return run function mode:sys/desc_{fid} with storage mode:tmp ds")
    # duo / squad numbers with an unexpected team size: the squad text
    disp += ["execute if score #req md.tmp matches 14 run return run function mode:sys/desc_14t2 with storage mode:tmp ds",
             "execute if score #req md.tmp matches 6 run return run function mode:sys/desc_6t4 with storage mode:tmp ds"]
    p.fn("mode:sys/desc", "\n".join(disp))
    p.fn("mode:sys/go", f"""
execute if score #mode md.tmp matches 2..3 as @a[tag=md.in,team=] run function mode:sys/assign
execute if score #mode md.tmp matches 5 as @a[tag=md.in,team=] run function mode:sys/assign
execute as @a[tag=md.spec] run function mode:sys/spec_go
function mode:sys/desc
scoreboard players set #st md.tmp 2
# battle royale: no winner in the first 3 s, so the bot pack (every second) can join its bots first
scoreboard players set #grc md.tmp 60
execute if score #esc md.tmp matches 1 run function mode:sys/esc_go
tag @a remove md.lobby
tag @a remove md.inr
# time limit (승리 조건, minutes; 0 = none)
# per-mode time limit (승리 조건 탭, 2026-12-15): #tm<mode> minutes, 0 = none
scoreboard players set #tlm md.tmp 0
execute if score #req md.tmp matches 1 run scoreboard players operation #tlm md.tmp = #tm1 md.tmp
execute if score #req md.tmp matches 2 run scoreboard players operation #tlm md.tmp = #tm2 md.tmp
execute if score #req md.tmp matches 3 run scoreboard players operation #tlm md.tmp = #tm3 md.tmp
execute if score #req md.tmp matches 7 run scoreboard players operation #tlm md.tmp = #tm7 md.tmp
execute if score #req md.tmp matches 20 run scoreboard players operation #tlm md.tmp = #tm7 md.tmp
execute if score #req md.tmp matches 10 run scoreboard players operation #tlm md.tmp = #tm10 md.tmp
execute if score #req md.tmp matches 11 run scoreboard players operation #tlm md.tmp = #tm11 md.tmp
execute if score #req md.tmp matches 21 run scoreboard players operation #tlm md.tmp = #tm21 md.tmp
execute if score #req md.tmp matches 22 run scoreboard players operation #tlm md.tmp = #tm22 md.tmp
scoreboard players operation #tl md.tmp = #tlm md.tmp
scoreboard players operation #tl md.tmp *= #1200 md.tmp
execute if score #tlm md.tmp matches 0 run scoreboard players set #tl md.tmp 2000000000
scoreboard players set #tmr md.tmp 0
scoreboard players set #tmb md.tmp 0
scoreboard players set #tmw md.tmp 0
execute as @a[tag=md.in] run function tinp:arena/spawn
function tinp:map/pool {{l:"ffa"}}
execute as @a[tag=md.in] run function tinp:map/tp_pool
execute if score #mode md.tmp matches 1 run scoreboard objectives setdisplay sidebar md.k
scoreboard players reset * md.stl
execute if score #stp md.tmp matches 1 run scoreboard objectives setdisplay sidebar md.stl
execute if score #mode md.tmp matches 2 run scoreboard objectives setdisplay sidebar md.tk
execute if score #mode md.tmp matches 2 run scoreboard players set 레드 md.tk 0
execute if score #mode md.tmp matches 2 run scoreboard players set 블루 md.tk 0
execute if score #mode md.tmp matches 2..3 run function mode:sys/sides
execute if score #mode md.tmp matches 4 run function mode:sys/br_go
execute if score #mode md.tmp matches 6 run function mode:sys/br_go
execute if score #mode md.tmp matches 8 run function mode:sys/br_go
execute if score #mode md.tmp matches 9 run function mode:sys/br_go
execute if score #mode md.tmp matches 10..11 run scoreboard objectives setdisplay sidebar md.k
execute if score #mode md.tmp matches 10 as @a[tag=md.in] run function tinp:arena/kit
execute if score #mode md.tmp matches 11 as @a[tag=md.in] run function mode:sys/skp_kit
execute if score #mode md.tmp matches 11 run function mode:sys/skp_cards_start
execute if score #mode md.tmp matches 7 run scoreboard objectives setdisplay sidebar md.k
execute if score #mode md.tmp matches 1..3 as @a[tag=md.in] run function tinp:arena/kit
scoreboard players set @a md.sw -1
scoreboard players set @a md.cl 0
execute if score #stp md.tmp matches 1 as @a[tag=md.in] run function mode:sys/stp_kit
execute if score #snp md.tmp matches 1 as @a[tag=md.in] run function mode:sys/snp_kit
execute if score #mode md.tmp matches 7 as @a[tag=md.in] run function mode:sys/skp_kit
execute if score #mode md.tmp matches 7 run function mode:sys/skp_cards_start
execute if score #mode md.tmp matches 5 run function mode:sys/bomb_go
scoreboard players set #dmc md.tmp 0
execute if score #mode md.tmp matches 1..2 run function mode:sys/dm_cd_on
execute if score #mode md.tmp matches 7 run function mode:sys/dm_cd_on
execute if score #mode md.tmp matches 10..11 run function mode:sys/dm_cd_on
execute unless score #dmc md.tmp matches 1.. run function mode:sys/go_title
execute if score #mode md.tmp matches 6 as @a[tag=md.in] run function mode:sys/say_team
execute if score #vx md.tmp matches 1.. run function mode:sys/call {{f:"vx:hook/go"}}
""")
    p.fn("mode:sys/go_title", """
title @a times 5 40 10
title @a title {"text":"시작!","color":"green","bold":true}
execute if score #mode md.tmp matches 1 run title @a subtitle [{"text":"먼저 ","color":"gray"},{"score":{"name":"#gffa","objective":"md.tmp"},"color":"yellow"},{"text":"킬 · 죽으면 3초 뒤 부활","color":"gray"}]
execute if score #mode md.tmp matches 2 run title @a subtitle [{"text":"팀 합계 ","color":"gray"},{"score":{"name":"#gtdm","objective":"md.tmp"},"color":"yellow"},{"text":"킬 · 죽으면 3초 뒤 부활","color":"gray"}]
execute if score #mode md.tmp matches 3 run title @a subtitle [{"text":"죽으면 관전 · 상대 팀을 모두 쓰러뜨리세요 · 먼저 ","color":"gray"},{"score":{"name":"#gtm","objective":"md.tmp"},"color":"yellow"},{"text":"승","color":"gray"}]
execute if score #mode md.tmp matches 4 run title @a subtitle {"text":"Shift로 뛰어내리고 스페이스로 활강 · 마지막 1명","color":"gray"}
execute if score #mode md.tmp matches 4 if score #brr t.sys matches 1 run title @a subtitle {"text":"스킬 · 증강 없음 · 총과 보급품만 · 마지막 1명","color":"gray"}
execute if score #mode md.tmp matches 4 if score #cls md.tmp matches 1 run title @a subtitle {"text":"스킬 · 증강 없음 · 총 · 보급품 · 무기 강화 · 마지막 1명","color":"gray"}
execute if score #mode md.tmp matches 4 if score #brc md.tmp matches 1 unless score #brr t.sys matches 1 unless score #cls md.tmp matches 1 run title @a subtitle {"text":"무작위 스킬 1개로 시작 · 스킬 카드를 주우면 교체 · 증강 없음 · 마지막 1명","color":"gray"}
execute if score #mode md.tmp matches 6 run title @a subtitle {"text":"Shift로 뛰어내리고 스페이스로 활강 · 마지막 한 팀","color":"gray"}
execute if score #mode md.tmp matches 7 run title @a subtitle [{"text":"스킬로 싸우세요 · 처치하거나 기다리면 스킬 +1 · 먼저 ","color":"gray"},{"score":{"name":"#gsk","objective":"md.tmp"},"color":"yellow"},{"text":"킬","color":"gray"}]
execute if score #mode md.tmp matches 8 run title @a subtitle {"text":"스킬 2개 · 8번·9번 칸 · 마지막 1명","color":"gray"}
execute if score #mode md.tmp matches 9 run title @a subtitle {"text":"상자에서 증강 카드 · 우클릭해서 증강 고르기 · 마지막 1명","color":"gray"}
execute if score #mode md.tmp matches 10 run title @a subtitle [{"text":"처치하면 증강 카드 · 우클릭해서 고르기 · 먼저 ","color":"gray"},{"score":{"name":"#gffa","objective":"md.tmp"},"color":"yellow"},{"text":"킬","color":"gray"}]
execute if score #mode md.tmp matches 11 run title @a subtitle [{"text":"스킬 2개 + 처치마다 증강 카드 · 먼저 ","color":"gray"},{"score":{"name":"#gsk","objective":"md.tmp"},"color":"yellow"},{"text":"킬","color":"gray"}]
""")
    p.fn("mode:sys/dm_cd_on", """
scoreboard players set #dmc md.tmp 100
execute as @a[tag=md.in] run function mode:sys/frz_on
title @a[tag=md.in] times 0 25 5
""")
    p.fn("mode:sys/dm_count", """
scoreboard players remove #dmc md.tmp 1
scoreboard players set @a[tag=md.in] t.prot 3
execute if score #dmc md.tmp matches 99 run title @a[tag=md.in] subtitle {"text":"게임 시작까지","color":"gray"}
execute if score #dmc md.tmp matches 99 run title @a[tag=md.in] title {"text":"5","color":"yellow","bold":true}
execute if score #dmc md.tmp matches 80 run title @a[tag=md.in] title {"text":"4","color":"yellow","bold":true}
execute if score #dmc md.tmp matches 60 run title @a[tag=md.in] title {"text":"3","color":"gold","bold":true}
execute if score #dmc md.tmp matches 40 run title @a[tag=md.in] title {"text":"2","color":"gold","bold":true}
execute if score #dmc md.tmp matches 20 run title @a[tag=md.in] title {"text":"1","color":"red","bold":true}
execute if score #dmc md.tmp matches ..0 run function mode:sys/dm_go
""")
    p.fn("mode:sys/dm_go", """
scoreboard players set #dmc md.tmp 0
execute as @a run function mode:sys/frz_off
function mode:sys/go_title
""")
    # team sides: red on the map's attack spawns (t), blue on its defence spawns (ct); every map has both lists
    p.fn("mode:sys/sides", """
function tinp:map/pool {l:"t"}
execute as @a[team=md_red,tag=md.in,tag=!md.out,tag=!md.wait] run function tinp:map/tp_pool
function tinp:map/pool {l:"ct"}
execute as @a[team=md_blue,tag=md.in,tag=!md.out,tag=!md.wait] run function tinp:map/tp_pool
""")
    p.fn("mode:sys/side_me", """
execute if entity @s[team=md_red] run function tinp:map/tp {l:"t"}
execute if entity @s[team=md_blue] run function tinp:map/tp {l:"ct"}
""")
    # battle royale: knife + pistol + menu, airship, the zone time chosen in the dialog
    p.fn("mode:sys/br_go", """
execute as @a[tag=md.in] run function mode:sys/br_kit
execute store result storage mode:tmp bz.m int 1 run scoreboard players get #brm md.tmp
data modify storage mode:tmp bz.ship set value 1
function tinp:br/begin with storage mode:tmp bz
""")
    # skill PvP start / late join: no skills yet (cards only) + random gear (#kitmode 3: tinp:arena/kit -> kit_rand,
    # menu, full ammo). Before 2026-12-14 this cleared the inventory and gave only a knife, so the random gear from
    # tinp:arena/spawn was lost at the start (respawns were already random).
    p.fn("mode:sys/skp_kit", """
function tinp:skill/remove
function tinp:skill/remove2
function tinp:arena/kit
function tinp:skill/items_all
""")
    # skill PvP: skills come from skill cards dropped on the map spawn points (8 at most, one every 5 s)
    p.fn("mode:sys/skp_cards", """
scoreboard players add #cdt md.tmp 1
# 2026-12-14 (user request: more cards): every 2 s, up to 16 on the map, 8 at the start
execute if score #cdt md.tmp matches ..39 run return 0
scoreboard players set #cdt md.tmp 0
execute store result score #cc md.tmp if entity @e[type=minecraft:item,tag=t.cd]
execute if score #cc md.tmp matches 16.. run return 0
function mode:sys/skp_card1
""")
    p.fn("mode:sys/skp_card1", """
execute at @r[tag=md.in] run summon minecraft:marker ~ ~ ~ {Tags:["md.cdm"]}
# 2026-12-15: the map's own drop spots (cur.drops), else the spawn points
execute if data storage tinp:map cur.drops[0] as @e[type=minecraft:marker,tag=md.cdm] run function tinp:map/tp {l:"drops"}
execute unless data storage tinp:map cur.drops[0] as @e[type=minecraft:marker,tag=md.cdm] run function tinp:map/tp {l:"ffa"}
execute at @e[type=minecraft:marker,tag=md.cdm,limit=1] run function tinp:sup/card_drop
kill @e[type=minecraft:marker,tag=md.cdm]
""")
    p.fn("mode:sys/skp_cards_start", """
scoreboard players set #cdt md.tmp 0
function mode:sys/skp_card1
function mode:sys/skp_card1
function mode:sys/skp_card1
function mode:sys/skp_card1
function mode:sys/skp_card1
function mode:sys/skp_card1
function mode:sys/skp_card1
function mode:sys/skp_card1
""")
    # start weapon (#brk, 2026-12-15 user request): 0 knife + Saber P9, 1 knife + random pistol, 2 random melee, 3 none
    from weapons import WEAPONS as _W
    _mel = [w.id for w in _W if w.cls == "melee"]
    _pis = [w.id for w in _W if w.cls == "pistol"]
    p.fn("mode:sys/br_kit", """
execute if score #se md.tmp matches 1 run return run function mode:sys/se_kit
clear @s
execute unless score #brk md.tmp matches 1..3 run function tinp:give/w73
execute unless score #brk md.tmp matches 1..3 run function tinp:give/w1
execute if score #brk md.tmp matches 1 run function tinp:give/w73
execute if score #brk md.tmp matches 1 run function mode:sys/br_pis
execute if score #brk md.tmp matches 2 run function mode:sys/br_mel
function tinp:arena/give_menu
function tinp:skill/items_all
execute if score #ext md.tmp matches 1 run function mode:sys/ext_roll
# classic / realism: no starting skill in either slot
execute if score #brc md.tmp matches 1 run function tinp:skill/remove
execute if score #brc md.tmp matches 1 run function tinp:skill/remove2
execute if score #rsk md.tmp matches 1 run function tinp:skill/rand_any
execute if score #rsk md.tmp matches 1 run tag @s add t.mann
function tinp:give/refill_all
# 2026-12-18 (user request): a random starting skill comes with its manual (written book)
execute if entity @s[tag=t.mann] run function tinp:skill/manual
tag @s remove t.mann
""")
    # 스타트업 모드 (2026-12-15 user request): 1..3 of melee / secondary / primary / primary 2 / throwable, picked at
    # random for each player (never throwables alone); a second primary goes to hotbar slot 4. Skill Double skill rules
    # (two slots filled by skill cards) + one random skill from the start.
    _pri = [w.id for w in _W if w.cls in ("smg", "rifle", "dmr", "sniper", "shotgun", "lmg")]
    from weapons import TOOLS as _T
    se_names = {1: "🔪 근접 무기", 2: "🔫 보조무기", 3: "🎯 주무기", 4: "🎯 주무기 2", 5: "💣 투척무기"}
    p.fn("mode:sys/se_kit", "\n".join(
        ["clear @s", "scoreboard players set #sel md.tmp 0", "function mode:sys/se_roll",
         "execute if score #c1 md.tmp matches 1 run function mode:sys/br_mel",
         "execute if score #c2 md.tmp matches 1 run function mode:sys/br_pis",
         "execute if score #c3 md.tmp matches 1 run function mode:sys/se_pri",
         "execute if score #c3 md.tmp matches 1 if score #c4 md.tmp matches 1 run item replace entity @s hotbar.3 from entity @s hotbar.1",
         "execute if score #c4 md.tmp matches 1 run function mode:sys/se_pri",
         "execute if score #c5 md.tmp matches 1 run function mode:sys/se_thr",
         "function tinp:arena/give_menu", "function tinp:skill/items_all", "function tinp:skill/rand_any",
         "function tinp:give/refill_all", "function tinp:skill/manual",
         'tellraw @s {"text":"⚡ 스타트업 모드 시작 장비","color":"aqua","bold":true}'] +
        [f'execute if score #c{k} md.tmp matches 1 run tellraw @s {{"text":"  · {v}","color":"white"}}' for k, v in se_names.items()]))
    p.fn("mode:sys/se_roll", "\n".join(
        [f"scoreboard players set #c{k} md.tmp 0" for k in range(1, 6)] +
        ["execute store result score #sk md.tmp run random value 1..3",
         "scoreboard players set #sn md.tmp 0",
         "function mode:sys/se_pick",
         "scoreboard players add #sel md.tmp 1",
         "execute if score #sel md.tmp matches ..20 if score #sn md.tmp matches 1 if score #c5 md.tmp matches 1 run function mode:sys/se_roll"]))
    p.fn("mode:sys/se_pick", "\n".join(
        ["execute if score #sn md.tmp >= #sk md.tmp run return 0",
         "execute store result score #p md.tmp run random value 1..5"] +
        [f"execute if score #p md.tmp matches {k} run scoreboard players set #c{k} md.tmp 1" for k in range(1, 6)] +
        ["scoreboard players set #sn md.tmp 0"] +
        [f"scoreboard players operation #sn md.tmp += #c{k} md.tmp" for k in range(1, 6)] +
        ["function mode:sys/se_pick"]))
    p.fn("mode:sys/se_pri", "\n".join([f"execute store result score #r md.tmp run random value 0..{len(_pri) - 1}"] +
        [f"execute if score #r md.tmp matches {i} run function tinp:give/w{w}" for i, w in enumerate(_pri)]))
    # throwables: one random kind, two of it
    p.fn("mode:sys/se_thr", "\n".join([f"execute store result score #r md.tmp run random value 0..{len(_T) - 1}"] +
        [f"execute if score #r md.tmp matches {i} run function tinp:give/t{t[0]}" for i, t in enumerate(_T)] +
        [f"execute if score #r md.tmp matches {i} run function tinp:give/t{t[0]}" for i, t in enumerate(_T)]))
    # 무작위 능력 모드 start ability: augment 15% · skill 15% · two skill slots 10% · weapon 15% · passive (100 kinds) 45%
    p.fn("mode:sys/ext_roll", """
execute store result score #r md.tmp run random value 1..100
execute if score #r md.tmp matches 1..15 run return run function mode:sys/ext_aug
execute if score #r md.tmp matches 16..30 run return run function mode:sys/ext_skill
execute if score #r md.tmp matches 31..40 run return run function mode:sys/ext_dbl
execute if score #r md.tmp matches 41..55 run return run function mode:sys/ext_wpn
function mode:sys/ext_pas
""")
    p.fn("mode:sys/ext_aug", """
tellraw @s {"text":"🎁 시작 능력: 무작위 증강 1개","color":"gold","bold":true}
function tinp:aug/grant_rand {lo:1,hi:165}
""")
    p.fn("mode:sys/ext_skill", """
function tinp:skill/rand_any
tag @s add t.mann
tellraw @s {"text":"🎁 시작 능력: 무작위 스킬 1개 (9번 칸)","color":"gold","bold":true}
""")
    p.fn("mode:sys/ext_dbl", """
tag @s add t.dbl2
scoreboard players set @s t.dbl 1
tellraw @s {"text":"🎁 시작 능력: 스킬 칸 2개 (스킬 카드 우클릭 8번 · Shift + 우클릭 9번)","color":"gold","bold":true}
""")
    p.fn("mode:sys/ext_wpn", """
function tinp:aug/w_primary
tellraw @s {"text":"🎁 시작 능력: 무작위 주무기 1자루","color":"gold","bold":true}
""")
    p.fn("mode:sys/ext_pas", """
tellraw @s {"text":"🎁 시작 능력: 무작위 패시브 (100종 중 1개)","color":"gold","bold":true}
function tinp:aug/grant_rand {lo:166,hi:295}
""")
    p.fn("mode:sys/br_pis", "\n".join([f"execute store result score #r md.tmp run random value 0..{len(_pis) - 1}"] +
        [f"execute if score #r md.tmp matches {i} run function tinp:give/w{w}" for i, w in enumerate(_pis)]))
    p.fn("mode:sys/br_mel", "\n".join([f"execute store result score #r md.tmp run random value 0..{len(_mel) - 1}"] +
        [f"execute if score #r md.tmp matches {i} run function tinp:give/w{w}" for i, w in enumerate(_mel)]))
    # ---- realism 결투전 inventory (2026-12-15 user request): only the hotbar, backpacks (boots, TINP dp_items.BACKPACKS)
    # open the rows from the bottom: 1 = inventory.18..26, 2 = + 9..17, 3 = + 0..7 (8 is the menu). A closed slot holds a
    # lock item (lk); an item that ends up there (smaller backpack) is dropped, never deleted.
    LOCK = 'minecraft:gray_stained_glass_pane[minecraft:custom_data={lk:1b},minecraft:item_name={text:"🔒 잠긴 칸",color:"dark_gray"},minecraft:lore=[{text:"배낭(신발 칸)을 신으면 열려요",color:"gray",italic:false}]]'
    p.fn("mode:sys/bp_l0", """
execute unless items entity @s inventory.0 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:0}
execute unless items entity @s inventory.1 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:1}
execute unless items entity @s inventory.2 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:2}
execute unless items entity @s inventory.3 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:3}
execute unless items entity @s inventory.4 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:4}
execute unless items entity @s inventory.5 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:5}
execute unless items entity @s inventory.6 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:6}
execute unless items entity @s inventory.7 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:7}
execute unless items entity @s inventory.9 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:9}
execute unless items entity @s inventory.10 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:10}
execute unless items entity @s inventory.11 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:11}
execute unless items entity @s inventory.12 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:12}
execute unless items entity @s inventory.13 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:13}
execute unless items entity @s inventory.14 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:14}
execute unless items entity @s inventory.15 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:15}
execute unless items entity @s inventory.16 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:16}
execute unless items entity @s inventory.17 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:17}
execute unless items entity @s inventory.18 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:18}
execute unless items entity @s inventory.19 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:19}
execute unless items entity @s inventory.20 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:20}
execute unless items entity @s inventory.21 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:21}
execute unless items entity @s inventory.22 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:22}
execute unless items entity @s inventory.23 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:23}
execute unless items entity @s inventory.24 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:24}
execute unless items entity @s inventory.25 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:25}
execute unless items entity @s inventory.26 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:26}
""")
    p.fn("mode:sys/bp_l1", """
execute unless items entity @s inventory.0 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:0}
execute unless items entity @s inventory.1 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:1}
execute unless items entity @s inventory.2 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:2}
execute unless items entity @s inventory.3 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:3}
execute unless items entity @s inventory.4 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:4}
execute unless items entity @s inventory.5 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:5}
execute unless items entity @s inventory.6 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:6}
execute unless items entity @s inventory.7 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:7}
execute unless items entity @s inventory.9 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:9}
execute unless items entity @s inventory.10 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:10}
execute unless items entity @s inventory.11 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:11}
execute unless items entity @s inventory.12 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:12}
execute unless items entity @s inventory.13 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:13}
execute unless items entity @s inventory.14 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:14}
execute unless items entity @s inventory.15 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:15}
execute unless items entity @s inventory.16 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:16}
execute unless items entity @s inventory.17 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:17}
execute if items entity @s inventory.18 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.18 with minecraft:air
execute if items entity @s inventory.19 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.19 with minecraft:air
execute if items entity @s inventory.20 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.20 with minecraft:air
execute if items entity @s inventory.21 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.21 with minecraft:air
execute if items entity @s inventory.22 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.22 with minecraft:air
execute if items entity @s inventory.23 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.23 with minecraft:air
execute if items entity @s inventory.24 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.24 with minecraft:air
execute if items entity @s inventory.25 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.25 with minecraft:air
execute if items entity @s inventory.26 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.26 with minecraft:air
""")
    p.fn("mode:sys/bp_l2", """
execute unless items entity @s inventory.0 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:0}
execute unless items entity @s inventory.1 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:1}
execute unless items entity @s inventory.2 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:2}
execute unless items entity @s inventory.3 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:3}
execute unless items entity @s inventory.4 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:4}
execute unless items entity @s inventory.5 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:5}
execute unless items entity @s inventory.6 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:6}
execute unless items entity @s inventory.7 *[minecraft:custom_data~{lk:1b}] run function mode:sys/bp_lock {s:7}
execute if items entity @s inventory.9 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.9 with minecraft:air
execute if items entity @s inventory.10 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.10 with minecraft:air
execute if items entity @s inventory.11 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.11 with minecraft:air
execute if items entity @s inventory.12 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.12 with minecraft:air
execute if items entity @s inventory.13 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.13 with minecraft:air
execute if items entity @s inventory.14 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.14 with minecraft:air
execute if items entity @s inventory.15 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.15 with minecraft:air
execute if items entity @s inventory.16 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.16 with minecraft:air
execute if items entity @s inventory.17 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.17 with minecraft:air
execute if items entity @s inventory.18 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.18 with minecraft:air
execute if items entity @s inventory.19 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.19 with minecraft:air
execute if items entity @s inventory.20 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.20 with minecraft:air
execute if items entity @s inventory.21 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.21 with minecraft:air
execute if items entity @s inventory.22 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.22 with minecraft:air
execute if items entity @s inventory.23 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.23 with minecraft:air
execute if items entity @s inventory.24 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.24 with minecraft:air
execute if items entity @s inventory.25 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.25 with minecraft:air
execute if items entity @s inventory.26 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.26 with minecraft:air
""")
    p.fn("mode:sys/bp_l3", """
execute if items entity @s inventory.0 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.0 with minecraft:air
execute if items entity @s inventory.1 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.1 with minecraft:air
execute if items entity @s inventory.2 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.2 with minecraft:air
execute if items entity @s inventory.3 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.3 with minecraft:air
execute if items entity @s inventory.4 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.4 with minecraft:air
execute if items entity @s inventory.5 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.5 with minecraft:air
execute if items entity @s inventory.6 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.6 with minecraft:air
execute if items entity @s inventory.7 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.7 with minecraft:air
execute if items entity @s inventory.9 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.9 with minecraft:air
execute if items entity @s inventory.10 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.10 with minecraft:air
execute if items entity @s inventory.11 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.11 with minecraft:air
execute if items entity @s inventory.12 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.12 with minecraft:air
execute if items entity @s inventory.13 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.13 with minecraft:air
execute if items entity @s inventory.14 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.14 with minecraft:air
execute if items entity @s inventory.15 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.15 with minecraft:air
execute if items entity @s inventory.16 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.16 with minecraft:air
execute if items entity @s inventory.17 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.17 with minecraft:air
execute if items entity @s inventory.18 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.18 with minecraft:air
execute if items entity @s inventory.19 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.19 with minecraft:air
execute if items entity @s inventory.20 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.20 with minecraft:air
execute if items entity @s inventory.21 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.21 with minecraft:air
execute if items entity @s inventory.22 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.22 with minecraft:air
execute if items entity @s inventory.23 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.23 with minecraft:air
execute if items entity @s inventory.24 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.24 with minecraft:air
execute if items entity @s inventory.25 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.25 with minecraft:air
execute if items entity @s inventory.26 *[minecraft:custom_data~{lk:1b}] run item replace entity @s inventory.26 with minecraft:air
""")
    p.fn("mode:sys/bp_tick", "\n".join(
        ["scoreboard players operation #bpo md.tmp = @s md.bpl",
         "scoreboard players set @s md.bpl 0"] +
        [f"execute if items entity @s armor.feet *[minecraft:custom_data~{{bp{l}:1b}}] run scoreboard players set @s md.bpl {l}" for l in (1, 2, 3)] +
        [f"execute if score @s md.bpl matches {l} run function mode:sys/bp_l{l}" for l in (0, 1, 2, 3)] +
        [f"execute if items entity @s hotbar.{i} *[minecraft:custom_data~{{lk:1b}}] run item replace entity @s hotbar.{i} with minecraft:air" for i in range(9)] +
        ["execute if items entity @s weapon.offhand *[minecraft:custom_data~{lk:1b}] run item replace entity @s weapon.offhand with minecraft:air",
         "execute if items entity @s player.cursor *[minecraft:custom_data~{lk:1b}] run item replace entity @s player.cursor with minecraft:air",
         'execute unless score @s md.bpl = #bpo md.tmp run title @s actionbar [{"text":"🎒 배낭 ","color":"gold"},{"score":{"name":"@s","objective":"md.bpl"},"color":"white","bold":true},{"text":"단계 · 인벤토리 ","color":"gray"},{"text":"칸이 바뀌었어요","color":"gray"}]']))
    p.fn("mode:sys/bp_lock", f"""
$execute if items entity @s inventory.$(s) * run function mode:sys/bp_drop {{s:$(s)}}
$item replace entity @s inventory.$(s) with {LOCK}
""")
    p.fn("mode:sys/bp_drop", """
summon minecraft:item ~ ~1 ~ {Item:{id:"minecraft:stone",count:1},Tags:["md.bpd"],PickupDelay:40}
$item replace entity @e[type=minecraft:item,tag=md.bpd,limit=1] contents from entity @s inventory.$(s)
tag @e[type=minecraft:item,tag=md.bpd] remove md.bpd
""")
    # ---- 스텝업 개인전 데스매치 (2026-12-15 user request): kill = next weapon, easy to hard; 24 kills -> a random melee
    # weapon, the 25th kill wins. Gear only from here (#kitmode 4); md.sw = the kill count the gear was given for.
    STEP = [69, 58, 56, 93, 48, 45, 46, 17, 14, 12, 16, 23, 24, 21, 27, 65, 36, 34, 35, 40, 39, 5, 6, 1]
    assert len(STEP) == 24 and all(any(w.id == i for w in _W) for i in STEP)
    p.fn("mode:sys/stp_kit", "\n".join(
        ["scoreboard players operation @s md.sw = @s md.k",
         "clear @s",
         "function tinp:arena/give_menu",
         "execute if score @s md.k matches 24.. run function mode:sys/br_mel"] +
        [f"execute if score @s md.k matches {i} run function tinp:give/w{w}" for i, w in enumerate(STEP)] +
        ["function tinp:att/rand_all",          # 2026-12-24: random attachments (gen/attach.py)
         "function tinp:give/refill_all",
         "scoreboard players operation #sl md.tmp = @s md.k",
         "scoreboard players add #sl md.tmp 1",
         "execute if score #sl md.tmp matches 26.. run scoreboard players set #sl md.tmp 25",
         "scoreboard players operation @s md.stl = #sl md.tmp",
         # 2026-12-16 (user request): each player's own boss bar with the step progress (mode:stp<t.pid>)
         "execute store result storage mode:tmp sb.id int 1 run scoreboard players get @s t.pid",
         "function mode:sys/stp_bar with storage mode:tmp sb",
         'title @s actionbar [{"text":"📈 스텝업 ","color":"green","bold":true},{"score":{"name":"#sl","objective":"md.tmp"},"color":"white"},{"text":" / 25단계","color":"gray"}]',
         'execute if score @s md.k matches 24.. run title @s title {"text":"🔪 최종 단계","color":"gold","bold":true}',
         'execute if score @s md.k matches 24.. run title @s subtitle {"text":"근접 무기로 처치하면 우승!","color":"yellow"}',
         "execute if score @s md.k matches 1.. at @s run playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.6 1.4"]))
    p.fn("mode:sys/stp_bar", """
$bossbar add mode:stp$(id) {"text":"📈 스텝업"}
$bossbar set mode:stp$(id) max 25
$execute store result bossbar mode:stp$(id) value run scoreboard players get #sl md.tmp
$bossbar set mode:stp$(id) name [{"text":"📈 스텝업 ","color":"green","bold":true},{"score":{"name":"#sl","objective":"md.tmp"},"color":"white"},{"text":" / 25단계","color":"gray"}]
$bossbar set mode:stp$(id) color green
$execute if score #sl md.tmp matches 25 run bossbar set mode:stp$(id) color yellow
$bossbar set mode:stp$(id) players @s
$bossbar set mode:stp$(id) visible true
""")
    # removed at the end of the game / reset (every player's bar; a player who left keeps nothing visible)
    p.fn("mode:sys/stp_bars_off", """
execute as @a run function mode:sys/stp_bar_rm
""")
    p.fn("mode:sys/stp_bar_rm", """
execute store result storage mode:tmp sb.id int 1 run scoreboard players get @s t.pid
function mode:sys/stp_bar_rm2 with storage mode:tmp sb
""")
    p.fn("mode:sys/stp_bar_rm2", "$bossbar remove mode:stp$(id)")
    p.fn("mode:sys/chk_stp", """
execute as @a[tag=md.in] if score @s md.k matches 25.. run return run function mode:sys/win_me
execute if score #tl md.tmp matches ..0 run function mode:sys/ffa_time
""")
    # ---- 저격수 대결 (sniper deathmatch, name ours): a random sniper rifle + a random melee weapon at every spawn
    _snp = [w.id for w in _W if w.cls == "sniper"]
    p.fn("mode:sys/snp_w", "\n".join([f"execute store result score #r md.tmp run random value 0..{len(_snp) - 1}"] +
        [f"execute if score #r md.tmp matches {i} run function tinp:give/w{w}" for i, w in enumerate(_snp)]))
    p.fn("mode:sys/snp_kit", """
clear @s
function tinp:arena/give_menu
function mode:sys/br_mel
scoreboard players set #armno t.sys 1
function mode:sys/snp_w
scoreboard players set #armno t.sys 0
function tinp:att/snp {k:1}
function tinp:give/refill_all
""")
    p.fn("mode:sys/chk_snp", """
execute as @a[tag=md.in] if score @s md.k >= #gsnp md.tmp run return run function mode:sys/win_me
execute if score #tl md.tmp matches ..0 run function mode:sys/ffa_time
""")
    # ---- 투핸드 모드: the first death -> 3 s, then the airship (TINP ship/start over the current zone) and a new
    # start kit; the grave keeps what was carried. md.cw = waiting, md.cr = ready for the next airship.
    p.fn("mode:sys/cas_revive", """
scoreboard players set @s md.cl 1
tag @s add md.cw
scoreboard players set @s md.rsp 60
gamemode spectator @s
title @s times 5 50 10
title @s title {"text":"한 번 더!","color":"green","bold":true}
title @s subtitle {"text":"잠시 뒤 비행선을 타고 다시 내려갑니다 · 아이템은 묘비에","color":"gray"}
tellraw @a [{"selector":"@s","color":"yellow"},{"text":" 님이 한 번 더 기회를 써요 (비행선으로 다시 착지)","color":"gray"}]
""")
    p.fn("mode:sys/cas_wait", """
scoreboard players remove @s md.rsp 1
execute if score @s md.rsp matches ..0 run tag @s add md.cr
""")
    p.fn("mode:sys/cas_ship", """
execute as @a[tag=md.cr] run function mode:sys/cas_board
data modify storage mode:tmp csh set value {x:0,z:0,r:24,h:134}
data modify storage mode:tmp csh.x set from storage tinp:map cur.cx
data modify storage mode:tmp csh.z set from storage tinp:map cur.cz
execute store result score #r md.tmp run worldborder get
scoreboard players set #k md.tmp 2
scoreboard players operation #r md.tmp /= #k md.tmp
execute if score #r md.tmp matches ..23 run scoreboard players set #r md.tmp 24
execute store result storage mode:tmp csh.r int 1 run scoreboard players get #r md.tmp
function tinp:ship/start with storage mode:tmp csh
""")
    p.fn("mode:sys/cas_board", """
tag @s remove md.cr
tag @s remove md.cw
gamemode adventure @s
function mode:sys/br_kit
tag @s add t.ride
""")
    # bomb mode (2026-12-14): best of 9 rounds, first team to 5 wins. Red attacks first, sides swap after round 4.
    # Sites: the A / B pads drawn on medium maps (map data sax..sbz); maps without pads get two defence spawn points.
    p.fn("mode:sys/bomb_go", """
function mode:sys/call {f:"bomb:reset_score"}
scoreboard players set #rr md.tmp 0
scoreboard players set #rb md.tmp 0
scoreboard players set #rnd md.tmp 0
scoreboard players set #bsw md.tmp 0
function mode:sys/call2 {f:"bomb:teams",a:'{atk:"md_red",def:"md_blue"}'}
function mode:sys/call2 {f:"bomb:on_win",a:'{atk:"function mode:sys/bomb_wa",def:"function mode:sys/bomb_wd"}'}
function mode:sys/call {f:"bomb:sites_clear"}
execute if data storage tinp:map cur.sax run function mode:sys/bomb_sites_map with storage tinp:map cur
execute unless data storage tinp:map cur.sax run function mode:sys/bomb_sites_rand
tellraw @a [{"text":"💣 돌파전 · 먼저 ","color":"gold","bold":true},{"score":{"name":"#gbw","objective":"md.tmp"},"color":"white","bold":true},{"text":"승 · 절반이 지나면 공수 교대","color":"gold","bold":true}]
execute if score #skb md.tmp matches 1 run tellraw @a {"text":"💥 스킬 돌파전 · 라운드마다 9번 칸에 무작위 스킬 무기 · 우클릭으로 사용","color":"light_purple","bold":true}
# 2026-12-15 (user request): the first round waits until every player picked a kit (at most 30 s), then 5 s
tag @a remove t.kitpk
scoreboard players set #bfirst md.tmp 1
function mode:sys/bomb_round
""")
    p.fn("mode:sys/bomb_sites_map", """
$execute positioned $(sax) $(say) $(saz) run function mode:sys/call2 {f:"bomb:site",a:'{name:"A",r:$(sr)}'}
$execute positioned $(sbx) $(sby) $(sbz) run function mode:sys/call2 {f:"bomb:site",a:'{name:"B",r:$(sr)}'}
""")
    # every round: players at their sides, held still; first round: kit choice, then (every round) a 5 s countdown
    p.fn("mode:sys/bomb_round", """
function mode:sys/bomb_sides
execute as @a[tag=md.in,tag=!md.out] run function mode:sys/frz_on
execute if score #bfirst md.tmp matches 1 run return run function mode:sys/bomb_kits
function mode:sys/bomb_cd
""")
    p.fn("mode:sys/bomb_kits", """
scoreboard players set #bfirst md.tmp 0
scoreboard players set #bph md.tmp 1
scoreboard players set #bwt md.tmp 600
function mode:sys/skb_side
execute as @a[tag=md.in,tag=!md.out] run function tinp:kit/menu
tellraw @a {"text":"⚔ 키트를 고르세요 · 모두 고르면 5초 뒤 시작해요 (최대 30초)","color":"gold","bold":true}
""")
    p.fn("mode:sys/bomb_cd", """
scoreboard players set #bph md.tmp 2
scoreboard players set #bct md.tmp 100
title @a[tag=md.in] times 0 25 5
""")
    p.fn("mode:sys/bomb_hold", """
execute if score #bph md.tmp matches 1 run return run function mode:sys/bomb_wait
function mode:sys/bomb_count
""")
    p.fn("mode:sys/bomb_wait", """
scoreboard players remove #bwt md.tmp 1
execute store result score #nk md.tmp if entity @a[tag=md.in,tag=!md.out,tag=!t.kitpk]
execute if score #nk md.tmp matches 0 run return run function mode:sys/bomb_cd
execute if score #bwt md.tmp matches ..0 run return run function mode:sys/bomb_cd
scoreboard players operation #bws md.tmp = #bwt md.tmp
scoreboard players operation #bws md.tmp /= #20 md.tmp
title @a[tag=md.in] actionbar [{"text":"⚔ 키트를 고르세요 · ","color":"gold"},{"score":{"name":"#nk","objective":"md.tmp"},"color":"white","bold":true},{"text":"명 남음 · 최대 ","color":"gold"},{"score":{"name":"#bws","objective":"md.tmp"},"color":"white"},{"text":"초","color":"gold"}]
""")
    p.fn("mode:sys/bomb_count", """
scoreboard players remove #bct md.tmp 1
execute if score #bct md.tmp matches 80 run title @a[tag=md.in] title {"text":"4","color":"yellow","bold":true}
execute if score #bct md.tmp matches 99 run title @a[tag=md.in] title {"text":"5","color":"yellow","bold":true}
execute if score #bct md.tmp matches 60 run title @a[tag=md.in] title {"text":"3","color":"gold","bold":true}
execute if score #bct md.tmp matches 40 run title @a[tag=md.in] title {"text":"2","color":"gold","bold":true}
execute if score #bct md.tmp matches 20 run title @a[tag=md.in] title {"text":"1","color":"red","bold":true}
execute if score #bct md.tmp matches 99 run title @a[tag=md.in] subtitle {"text":"라운드 시작까지","color":"gray"}
execute if score #bct md.tmp matches ..0 run function mode:sys/bomb_begin
""")
    p.fn("mode:sys/bomb_begin", """
scoreboard players set #bph md.tmp 0
execute as @a run function mode:sys/frz_off
function mode:sys/skb_side
function mode:sys/call {f:"bomb:start"}
execute if score #skb md.tmp matches 1 as @a[tag=md.in,tag=!md.out] run function mode:sys/skb_give
""")
    # held still before a round (no moving, no jumping)
    p.fn("mode:sys/frz_on", """
attribute @s minecraft:movement_speed modifier remove mode:hold
attribute @s minecraft:movement_speed modifier add mode:hold -1 add_multiplied_total
attribute @s minecraft:jump_strength modifier remove mode:hold
attribute @s minecraft:jump_strength modifier add mode:hold -1 add_multiplied_total
""")
    p.fn("mode:sys/frz_off", """
attribute @s minecraft:movement_speed modifier remove mode:hold
attribute @s minecraft:jump_strength modifier remove mode:hold
""")
    # skill bomb: a new random skill weapon (full charges) for everyone each round, after bomb:start (its new_game
    # gives the kits). t.keepsk makes a kit change during the round keep the skill (TINP arena/kit).
    # 2026-12-16 (user request): the class skill of the chosen 스킬 돌파전 class (was a random skill weapon)
    p.fn("mode:sys/skb_give", "function tinp:kit/skb_skill")
    # attackers carry t.atk (TINP shows them the attack classes): red attacks unless the sides were swapped (#bsw 1)
    p.fn("mode:sys/skb_side", """
tag @a remove t.atk
execute unless score #bsw md.tmp matches 1 run tag @a[team=md_red] add t.atk
execute if score #bsw md.tmp matches 1 run tag @a[team=md_blue] add t.atk
""")
    # attackers spawn on the map's attack side (t), defenders on the defence side (ct, where the sites are)
    # 2026-12-22 (user: "스폰도 다 다른곳에서 해"): each team starts together at its base (map data bt / bct, bomb_layout.py);
    # t / ct are spread over the whole width of the map
    p.fn("mode:sys/bomb_sides", """
function tinp:map/pool {l:"bt"}
execute if score #bsw md.tmp matches 0 as @a[team=md_red,tag=md.in,tag=!md.out] run function tinp:map/tp_pool
execute if score #bsw md.tmp matches 1 as @a[team=md_blue,tag=md.in,tag=!md.out] run function tinp:map/tp_pool
function tinp:map/pool {l:"bct"}
execute if score #bsw md.tmp matches 0 as @a[team=md_blue,tag=md.in,tag=!md.out] run function tinp:map/tp_pool
execute if score #bsw md.tmp matches 1 as @a[team=md_red,tag=md.in,tag=!md.out] run function tinp:map/tp_pool
""")
    p.fn("mode:sys/bomb_wa", """
execute if score #bsw md.tmp matches 0 run scoreboard players add #rr md.tmp 1
execute if score #bsw md.tmp matches 1 run scoreboard players add #rb md.tmp 1
function mode:sys/bomb_after
""")
    p.fn("mode:sys/bomb_wd", """
execute if score #bsw md.tmp matches 0 run scoreboard players add #rb md.tmp 1
execute if score #bsw md.tmp matches 1 run scoreboard players add #rr md.tmp 1
function mode:sys/bomb_after
""")
    p.fn("mode:sys/bomb_after", """
scoreboard players add #rnd md.tmp 1
tellraw @a [{"text":"💣 ","color":"gold"},{"text":"레드 ","color":"red","bold":true},{"score":{"name":"#rr","objective":"md.tmp"},"color":"red","bold":true},{"text":" : ","color":"gray"},{"score":{"name":"#rb","objective":"md.tmp"},"color":"blue","bold":true},{"text":" 블루","color":"blue","bold":true},{"text":"  (먼저 ","color":"gray"},{"score":{"name":"#gbw","objective":"md.tmp"},"color":"white"},{"text":"승)","color":"gray"}]
execute if score #rr md.tmp >= #gbw md.tmp run return run function mode:sys/win_red
execute if score #rb md.tmp >= #gbw md.tmp run return run function mode:sys/win_blue
# sides swap after (wins to win - 1) rounds (승리 조건 탭 #gbw, default 5: after round 4)
scoreboard players operation #bsr md.tmp = #gbw md.tmp
scoreboard players remove #bsr md.tmp 1
execute if score #rnd md.tmp = #bsr md.tmp run function mode:sys/bomb_swap
function mode:sys/bomb_sync
schedule function mode:sys/bomb_next 5s replace
""")
    # the bomb pack's bar shows attack : defence, so keep its two scores equal to the colour that holds each side
    p.fn("mode:sys/bomb_sync", """
execute if score #bsw md.tmp matches 0 store result storage mode:tmp bs.a int 1 run scoreboard players get #rr md.tmp
execute if score #bsw md.tmp matches 0 store result storage mode:tmp bs.d int 1 run scoreboard players get #rb md.tmp
execute if score #bsw md.tmp matches 1 store result storage mode:tmp bs.a int 1 run scoreboard players get #rb md.tmp
execute if score #bsw md.tmp matches 1 store result storage mode:tmp bs.d int 1 run scoreboard players get #rr md.tmp
function mode:sys/bomb_sync_m with storage mode:tmp bs
""")
    p.fn("mode:sys/bomb_sync_m", """$function mode:sys/call2 {f:"bomb:set_score",a:'{atk:$(a),def:$(d)}'}""")
    p.fn("mode:sys/bomb_swap", """
scoreboard players set #bsw md.tmp 1
function mode:sys/call2 {f:"bomb:teams",a:'{atk:"md_blue",def:"md_red"}'}
tellraw @a {"text":"🔄 공수 교대 · 이제 블루 팀이 공격합니다","color":"yellow","bold":true}
execute if score #skb md.tmp matches 1 run tag @a remove t.kitpk
execute if score #skb md.tmp matches 1 run scoreboard players set #bfirst md.tmp 1
""")
    p.fn("mode:sys/bomb_next", """
execute unless score #st md.tmp matches 2 run return 0
execute unless score #mode md.tmp matches 5 run return 0
execute as @a[tag=md.in,tag=md.out] run function mode:sys/bomb_revive
function mode:sys/bomb_round
""")
    p.fn("mode:sys/bomb_revive", """
tag @s remove md.out
gamemode adventure @s
effect give @s minecraft:instant_health 1 10 true
""")
    p.fn("mode:sys/bomb_sites_rand", """
kill @e[type=minecraft:marker,tag=md.sm]
execute at @r[tag=md.in] run summon minecraft:marker ~ ~ ~ {Tags:["md.sm","md.sa"]}
execute at @r[tag=md.in] run summon minecraft:marker ~ ~ ~ {Tags:["md.sm","md.sb"]}
function tinp:map/pool {l:"ct"}
execute as @e[type=minecraft:marker,tag=md.sm] run function tinp:map/tp_pool
execute at @e[type=minecraft:marker,tag=md.sa,limit=1] run function mode:sys/call2 {f:"bomb:site",a:'{name:"A",r:5}'}
execute at @e[type=minecraft:marker,tag=md.sb,limit=1] run function mode:sys/call2 {f:"bomb:site",a:'{name:"B",r:5}'}
kill @e[type=minecraft:marker,tag=md.sm]
""")
    p.fn("mode:sys/win_red", """
data modify storage mode:tmp w set value {t:"레드 팀 승리",c:"red"}
function mode:sys/end
""")
    p.fn("mode:sys/win_blue", """
data modify storage mode:tmp w set value {t:"블루 팀 승리",c:"blue"}
function mode:sys/end
""")
    for t, ko, c in TEAMS[2:]:
        p.fn(f"mode:sys/win_{c}", f"""
data modify storage mode:tmp w set value {{t:"{ko} 팀 승리",c:"{c}"}}
function mode:sys/end
""")
    p.fn("mode:sys/say_team", "\n".join(
        f'execute if entity @s[team={t}] run tellraw @s [{{"text":"내 팀: ","color":"gray"}},{{"text":"{ko}","color":"{c}","bold":true}},{{"text":" · 팀원: ","color":"gray"}},{{"selector":"@a[team={t}]","color":"{c}"}}]'
        for t, ko, c in TEAMS))
    # team battle royale ends when players of only one team are still alive
    p.fn("mode:sys/chk_tbr", "\n".join(
        ["execute if score #grc md.tmp matches 1.. run return 0",
         "execute if score #esc md.tmp matches 1 run return run function mode:sys/esc_chk",
         "scoreboard players set #alive md.tmp 0"] +
        [f"execute if entity @a[team={t},tag=md.in,tag=!md.out] run scoreboard players add #alive md.tmp 1" for t, ko, c in TEAMS] +
        # bots (bot pack) count as one more side
        ["execute if score #alive md.tmp matches 0 if entity @e[type=minecraft:husk,tag=bot.b] run return run function mode:sys/bot_win",
         "execute if entity @e[type=minecraft:husk,tag=bot.b] run scoreboard players add #alive md.tmp 1",
         "execute if score #alive md.tmp matches 0 run return run function mode:sys/draw",
         "execute if score #alive md.tmp matches 2.. run return 0"] +
        [f"execute if entity @a[team={t},tag=md.in,tag=!md.out] run return run function mode:sys/win_{c}" for t, ko, c in TEAMS]))
    # ---- running
    p.fn("mode:sys/t_run", """
# 2026-12-16 (user request): deathmatch games start after a 5 s countdown (everyone held still, nothing ticks)
execute if score #dmc md.tmp matches 1.. run return run function mode:sys/dm_count
execute if score #bph md.tmp matches 1.. run function mode:sys/bomb_hold
# step-up: a new kill -> the next weapon (alive players only)
execute if score #stp md.tmp matches 1 as @a[tag=md.in,tag=!md.wait,gamemode=!spectator] unless score @s md.k = @s md.sw run function mode:sys/stp_kit
# realism: hotbar + backpack rows (every 4 ticks)
execute if score #brr t.sys matches 1 if score #s20 md.tmp matches 0 as @a[tag=md.in,tag=!md.out,tag=!md.cw,gamemode=!spectator] at @s run function mode:sys/bp_tick
execute if score #brr t.sys matches 1 if score #s20 md.tmp matches 4 as @a[tag=md.in,tag=!md.out,tag=!md.cw,gamemode=!spectator] at @s run function mode:sys/bp_tick
execute if score #brr t.sys matches 1 if score #s20 md.tmp matches 8 as @a[tag=md.in,tag=!md.out,tag=!md.cw,gamemode=!spectator] at @s run function mode:sys/bp_tick
execute if score #brr t.sys matches 1 if score #s20 md.tmp matches 12 as @a[tag=md.in,tag=!md.out,tag=!md.cw,gamemode=!spectator] at @s run function mode:sys/bp_tick
execute if score #brr t.sys matches 1 if score #s20 md.tmp matches 16 as @a[tag=md.in,tag=!md.out,tag=!md.cw,gamemode=!spectator] at @s run function mode:sys/bp_tick
# 2026-12-16 variant modes (vx pack): every tick
execute if score #vx md.tmp matches 1.. run function mode:sys/call {f:"vx:hook/tick"}
# casual 결투전: revivals waiting for the airship
execute if score #cas md.tmp matches 1 as @a[tag=md.cw] run function mode:sys/cas_wait
execute if score #cas md.tmp matches 1 if entity @a[tag=md.cr] unless score #ship t.ship matches 1.. run function mode:sys/cas_ship
execute as @a[scores={md.dc=1..},tag=md.in] run function mode:sys/died
execute as @a[tag=md.wait] run function mode:sys/wait_tick
execute as @a[tag=!md.in,tag=!md.spec] run function mode:sys/late
execute if score #mode md.tmp matches 7 run function mode:sys/skp_cards
execute if score #mode md.tmp matches 11 run function mode:sys/skp_cards
execute if score #mode md.tmp matches 1..2 unless score #vxnr md.tmp matches 1 run function mode:sys/regen
execute if score #mode md.tmp matches 10 run function mode:sys/regen
# 2026-12-15 (user request): also skill deathmatch (7, double-up 20 = 7) and supermix (11)
execute if score #mode md.tmp matches 7 run function mode:sys/regen
execute if score #mode md.tmp matches 11 run function mode:sys/regen
scoreboard players remove #tl md.tmp 1
execute if score #mode md.tmp matches 1 run function mode:sys/chk_ffa
execute if score #mode md.tmp matches 2 unless score #vxw md.tmp matches 1 run function mode:sys/chk_tdm
execute if score #mode md.tmp matches 3 run function mode:sys/chk_team
execute if score #grc md.tmp matches 1.. run scoreboard players remove #grc md.tmp 1
execute if score #mode md.tmp matches 4 run function mode:sys/chk_br
execute if score #mode md.tmp matches 6 run function mode:sys/chk_tbr
execute if score #mode md.tmp matches 7 run function mode:sys/chk_skp
execute if score #mode md.tmp matches 8..9 run function mode:sys/chk_br
execute if score #mode md.tmp matches 10 run function mode:sys/chk_ffa
execute if score #mode md.tmp matches 11 run function mode:sys/chk_skp
execute as @e[type=minecraft:interaction,tag=md.gi] if data entity @s interaction at @s run function mode:sys/grave_open
""")
    p.fn("mode:sys/died", """
scoreboard players set @s md.dc 0
execute if score #mode md.tmp matches 1..2 run return run function mode:sys/die_wait
execute if score #mode md.tmp matches 7 run return run function mode:sys/die_wait
execute if score #mode md.tmp matches 10..11 run return run function mode:sys/die_wait
execute if score #mode md.tmp matches 4 run function mode:sys/grave_make
execute if score #mode md.tmp matches 9 run function mode:sys/grave_make
execute if score #mode md.tmp matches 8 run function mode:sys/grave_make
execute if score #mode md.tmp matches 6 run function mode:sys/grave_make
# casual 결투전: the first death is not the end (the grave keeps the items)
execute if score #cas md.tmp matches 1 unless score @s md.cl matches 1.. run return run function mode:sys/cas_revive
tag @s add md.out
gamemode spectator @s
title @s times 5 60 10
title @s title {"text":"탈락","color":"red","bold":true}
title @s subtitle {"text":"관전 중 · 다음 게임을 기다려 주세요","color":"gray"}
execute store result storage mode:tmp al.n int 1 if entity @a[tag=md.in,tag=!md.out]
function mode:sys/say_out with storage mode:tmp al
""")
    p.fn("mode:sys/say_out", '$tellraw @a [{"selector":"@s","color":"white"},{"text":" 탈락 · 남은 사람 $(n)명","color":"red"}]')
    # deathmatch (2026-12-14): 5 s without taking damage -> Regeneration II until hit again
    # 2026-12-14: outside a mode game the TINP rule applies again (skills only on battle royale maps)
    p.fn("mode:sys/skill_free", """
scoreboard players set #skfix t.sys 0
scoreboard players set #skon t.sys 0
execute if data storage tinp:map cur{kind:"b"} run scoreboard players set #skon t.sys 1
scoreboard players set #brcl t.sys 0
scoreboard players set #brr t.sys 0
scoreboard players set #brmix t.sys 0
scoreboard players set #se md.tmp 0
""")
    p.fn("mode:sys/regen", """
execute as @a[tag=md.in,scores={md.dt=1..}] run function mode:sys/regen_hit
scoreboard players add @a[tag=md.in,tag=!md.wait,tag=!md.out] md.reg 1
execute as @a[tag=md.in,tag=!md.wait,tag=!md.out,tag=!md.rg,scores={md.reg=100..}] run function mode:sys/regen_on
""")
    p.fn("mode:sys/regen_hit", """
scoreboard players set @s md.dt 0
scoreboard players set @s md.reg 0
execute if entity @s[tag=md.rg] run function mode:sys/regen_off
""")
    p.fn("mode:sys/regen_on", """
tag @s add md.rg
effect give @s minecraft:regeneration infinite 1 true
title @s actionbar {"text":"✚ 회복 중","color":"green"}
""")
    p.fn("mode:sys/regen_off", """
tag @s remove md.rg
effect clear @s minecraft:regeneration
""")
    p.fn("mode:sys/die_wait", """
scoreboard players set @s md.reg 0
tag @s remove md.rg
tag @s add md.wait
scoreboard players set @s md.rsp 60
gamemode spectator @s
title @s times 0 30 5
execute if score #vx md.tmp matches 31 run return run title @s title {"text":"잠시후 부활","color":"yellow","bold":true}
title @s title {"text":"3초 뒤 부활","color":"yellow","bold":true}
""")
    p.fn("mode:sys/wait_tick", """
scoreboard players remove @s md.rsp 1
execute if score @s md.rsp matches 1.. run return 0
tag @s remove md.wait
gamemode adventure @s
function tinp:arena/spawn
execute if score #mode md.tmp matches 2 run function mode:sys/side_me
execute if score #stp md.tmp matches 1 run function mode:sys/stp_kit
execute if score #snp md.tmp matches 1 run function mode:sys/snp_kit
execute if score #vx md.tmp matches 1.. run function mode:sys/call {f:"vx:hook/spawn"}
""")
    p.json("data/mode/dialog/teampick.json", {"type": "minecraft:multi_action", "title": {"text": "팀 고르기", "color": "gold", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": "인원이 홀수라 직접 팀을 골라요 · 관전을 고르면 게임을 지켜봐요 · 고르지 않으면 시작할 때 사람이 적은 팀으로 들어가요", "color": "gray"}}],
        "columns": 3, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b("🟥 레드 팀", 120, "red", w=100), b("🟦 블루 팀", 121, "blue", w=100), b("👁 관전", 122, "gray", w=100)]})
    p.json("data/mode/dialog/solo.json", {"type": "minecraft:multi_action", "title": {"text": "⚠ 플레이어 부족", "color": "gold", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": "결투전은 여러 명이 함께 하는 모드인데, 지금 로비에 혼자 있어요.", "color": "white"}},
                 {"type": "minecraft:plain_message", "width": 300, "contents": {"text": "혼자라면 🪂 결투 모드의 🔑 탈출 모드를 추천해요: 상자에서 🗺 지도를 찾아 탈출 지점을 열고, 점점 몰려오는 봇을 피해 자기장이 닫히기 전에 탈출하세요. 그래도 시작하면 봇과 함께 결투전을 해요.", "color": "gray"}}],
        "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [b("🔑 탈출 모드로", 123, "green", w=150), b("▶ 그래도 결투전", 124, "gray", w=150)]})
    p.fn("mode:sys/pick_open", """
tag @a add md.pick
dialog show @a mode:teampick
tellraw @a {"text":"👥 인원이 홀수예요 · 레드 / 블루 팀을 고르거나 관전하세요 (고르지 않으면 사람이 적은 팀으로)","color":"gold"}
""")
    p.fn("mode:sys/pick", """
execute unless score #st md.tmp matches 1 run return run tellraw @s {"text":"팀은 게임이 시작되기 전에만 고를 수 있어요","color":"red"}
tag @s remove md.pick
execute if score #a md.tmp matches 120 run return run function mode:sys/pick_t {t:"md_red",n:"레드",c:"red"}
execute if score #a md.tmp matches 121 run return run function mode:sys/pick_t {t:"md_blue",n:"블루",c:"blue"}
team leave @s
tag @s remove md.in
tag @s add md.spec
tellraw @s {"text":"👁 관전으로 들어가요","color":"gray"}
""")
    p.fn("mode:sys/pick_t", """
tag @s remove md.spec
tag @s add md.in
$team join $(t) @s
$tellraw @s [{"text":"👥 ","color":"gray"},{"text":"$(n) 팀","color":"$(c)","bold":true},{"text":"을 골랐어요","color":"gray"}]
""")
    # at the start: everyone in a team mode without a team joins the smaller one, spectators watch
    p.fn("mode:sys/spec_go", """
tag @s remove md.lobby
gamemode spectator @s
function tinp:map/tp {l:"ffa"}
""")
    p.fn("mode:sys/late", """
tag @s add md.in
scoreboard players set @s md.k 0
scoreboard players set @s md.dc 0
execute if score #mode md.tmp matches 1..2 run return run function mode:sys/late_dm
execute if score #mode md.tmp matches 7 run return run function mode:sys/late_skp
execute if score #mode md.tmp matches 10 run return run function mode:sys/late_dm
execute if score #mode md.tmp matches 11 run return run function mode:sys/late_skp
tag @s add md.out
gamemode spectator @s
tellraw @s {"text":"게임이 진행 중이라 관전해요","color":"gray"}
""")
    p.fn("mode:sys/late_dm", """
execute if score #mode md.tmp matches 2 run function mode:sys/assign
function tinp:arena/spawn
scoreboard players set @s md.sw -1
execute if score #stp md.tmp matches 1 run function mode:sys/stp_kit
execute if score #snp md.tmp matches 1 run function mode:sys/snp_kit
execute if score #vx md.tmp matches 1.. run function mode:sys/call {f:"vx:hook/spawn"}
""")
    p.fn("mode:sys/late_skp", """
function tinp:arena/spawn
function mode:sys/skp_kit
execute if score #vx md.tmp matches 1.. run function mode:sys/call {f:"vx:hook/spawn"}
""")
    p.fn("mode:sys/chk_aug", """
execute as @a[tag=md.in] if score @s md.k >= #gaug md.tmp run return run function mode:sys/win_me
execute if score #tl md.tmp matches ..0 run function mode:sys/ffa_time
""")
    p.fn("mode:sys/chk_mix", """
execute as @a[tag=md.in] if score @s md.k >= #gmix md.tmp run return run function mode:sys/win_me
execute if score #tl md.tmp matches ..0 run function mode:sys/ffa_time
""")
    p.fn("mode:sys/chk_skp", """
execute if score #vx md.tmp matches 1.. run return run function mode:sys/chk_goal {g:"#vxg"}
execute if score #mode md.tmp matches 11 run return run function mode:sys/chk_mix
execute as @a[tag=md.in] if score @s md.k >= #gsk md.tmp run return run function mode:sys/win_me
execute if score #tl md.tmp matches ..0 run function mode:sys/ffa_time
""")
    p.fn("mode:sys/chk_ffa", """
execute if score #mode md.tmp matches 10 run return run function mode:sys/chk_aug
execute if score #stp md.tmp matches 1 run return run function mode:sys/chk_stp
execute if score #snp md.tmp matches 1 run return run function mode:sys/chk_snp
execute if score #vxw md.tmp matches 1 run return 0
execute if score #vx md.tmp matches 1.. run return run function mode:sys/chk_goal {g:"#vxg"}
execute as @a[tag=md.in] if score @s md.k >= #gffa md.tmp run return run function mode:sys/win_me
execute if score #tl md.tmp matches ..0 run function mode:sys/ffa_time
""")
    p.fn("mode:sys/chk_goal", """
$execute as @a[tag=md.in] if score @s md.k >= $(g) md.tmp run return run function mode:sys/win_me
execute if score #tl md.tmp matches ..0 run function mode:sys/ffa_time
""")
    p.fn("mode:sys/ffa_time", """
scoreboard players set #max md.tmp 0
scoreboard players operation #max md.tmp > @a[tag=md.in] md.k
execute as @a[tag=md.in,sort=random] if score @s md.k = #max md.tmp run return run function mode:sys/win_me
""")
    p.fn("mode:sys/win_me", """
data modify storage mode:tmp w set value {t:"",c:"gold"}
tag @a remove md.winner
tag @s add md.winner
function mode:sys/end
""")
    p.fn("mode:sys/chk_tdm", """
scoreboard players set 레드 md.tk 0
scoreboard players set 블루 md.tk 0
scoreboard players operation 레드 md.tk += @a[team=md_red] md.k
scoreboard players operation 블루 md.tk += @a[team=md_blue] md.k
execute if score 레드 md.tk >= #gtdm md.tmp run return run function mode:sys/win_red
execute if score 블루 md.tk >= #gtdm md.tmp run return run function mode:sys/win_blue
execute if score #tl md.tmp matches ..0 if score 레드 md.tk > 블루 md.tk run return run function mode:sys/win_red
execute if score #tl md.tmp matches ..0 if score 블루 md.tk > 레드 md.tk run return run function mode:sys/win_blue
execute if score #tl md.tmp matches ..0 run function mode:sys/draw
""")
    p.fn("mode:sys/chk_team", """
execute if score #tmw md.tmp matches 1 run return 0
execute store result score #r md.tmp if entity @a[team=md_red,tag=md.in,tag=!md.out]
execute store result score #b md.tmp if entity @a[team=md_blue,tag=md.in,tag=!md.out]
execute if score #r md.tmp matches 0 if score #b md.tmp matches 0 run return run function mode:sys/tm_round {w:0}
execute if score #r md.tmp matches 0 run return run function mode:sys/tm_round {w:2}
execute if score #b md.tmp matches 0 run return run function mode:sys/tm_round {w:1}
""")
    # team match: first to #gtm round wins (승리 조건; 1 = a single round as before)
    p.fn("mode:sys/tm_round", """
$scoreboard players set #w md.tmp $(w)
execute if score #gtm md.tmp matches ..1 if score #w md.tmp matches 0 run return run function mode:sys/draw
execute if score #gtm md.tmp matches ..1 if score #w md.tmp matches 1 run return run function mode:sys/win_red
execute if score #gtm md.tmp matches ..1 if score #w md.tmp matches 2 run return run function mode:sys/win_blue
execute if score #w md.tmp matches 1 run scoreboard players add #tmr md.tmp 1
execute if score #w md.tmp matches 2 run scoreboard players add #tmb md.tmp 1
execute if score #tmr md.tmp >= #gtm md.tmp run return run function mode:sys/win_red
execute if score #tmb md.tmp >= #gtm md.tmp run return run function mode:sys/win_blue
scoreboard players set #tmw md.tmp 1
title @a times 5 50 10
execute if score #w md.tmp matches 0 run title @a title {"text":"무승부 라운드","color":"gray","bold":true}
execute if score #w md.tmp matches 1 run title @a title {"text":"레드 라운드 승리","color":"red","bold":true}
execute if score #w md.tmp matches 2 run title @a title {"text":"블루 라운드 승리","color":"blue","bold":true}
title @a subtitle [{"text":"레드 ","color":"red"},{"score":{"name":"#tmr","objective":"md.tmp"},"color":"white","bold":true},{"text":" : ","color":"gray"},{"score":{"name":"#tmb","objective":"md.tmp"},"color":"white","bold":true},{"text":" 블루","color":"blue"},{"text":" · 먼저 ","color":"gray"},{"score":{"name":"#gtm","objective":"md.tmp"},"color":"yellow"},{"text":"승","color":"gray"}]
schedule function mode:sys/tm_next 4s replace
""")
    p.fn("mode:sys/tm_next", """
execute unless score #st md.tmp matches 2 run return 0
execute unless score #mode md.tmp matches 3 run return 0
execute as @a[tag=md.in,tag=md.out] run function mode:sys/bomb_revive
function tinp:arena/new_game
function mode:sys/sides
scoreboard players set #tmw md.tmp 0
title @a times 5 30 10
title @a title {"text":"다음 라운드","color":"green","bold":true}
""")
    # bots (bot pack, 2026-12-14) take part in battle royale: the last player wins only when no bot is left
    p.fn("mode:sys/chk_br", """
execute if score #grc md.tmp matches 1.. run return 0
execute if score #esc md.tmp matches 1 run return run function mode:sys/esc_chk
execute store result score #n md.tmp if entity @a[tag=md.in,tag=!md.out]
execute store result score #nb md.tmp if entity @e[type=minecraft:husk,tag=bot.b]
execute if score #n md.tmp matches 0 if score #nb md.tmp matches 1.. run return run function mode:sys/bot_win
execute if score #n md.tmp matches 0 run return run function mode:sys/draw
execute if score #nb md.tmp matches 1.. run return 0
execute if score #n md.tmp matches 1 as @a[tag=md.in,tag=!md.out,limit=1] run function mode:sys/win_me
""")
    p.fn("mode:sys/bot_win", """
data modify storage mode:tmp w set value {t:"🤖 봇 승리",c:"red"}
function mode:sys/end
""")
    p.fn("mode:sys/draw", """
data modify storage mode:tmp w set value {t:"무승부",c:"gray"}
function mode:sys/end
""")
    p.fn("mode:sys/end", """
function mode:sys/bomb_clear
function mode:sys/stp_bars_off
scoreboard players set #st md.tmp 3
function tinp:ev/off
function mode:sys/esc_halt
function mode:sys/skill_free
execute as @a[tag=md.rg] run function mode:sys/regen_off
function mode:sys/call {f:"bomb:stop"}
function tinp:ship/stop
scoreboard players set #zt t.sys -1
bossbar remove tinp:zone
function tinp:arena/border_off
execute if data storage mode:tmp w{t:""} run title @a title [{"selector":"@a[tag=md.winner]","color":"gold","bold":true}]
execute if data storage mode:tmp w{t:""} run title @a subtitle {"text":"우승!","color":"yellow"}
execute unless data storage mode:tmp w{t:""} run function mode:sys/end_title with storage mode:tmp w
title @a times 5 80 20
execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
schedule function mode:sys/end_menu 4s replace
""")
    p.fn("mode:sys/end_title", """
$title @a title {"text":"$(t)","color":"$(c)","bold":true}
title @a subtitle {"text":"게임 끝","color":"gray"}
""")
    p.fn("mode:sys/end_menu", "execute if score #st md.tmp matches 3 run dialog show @a mode:end")
    # ---- stop: back to free play
    # 탈출 모드 key: right-click (md.ku) in the exit
    KEY = ('minecraft:carrot_on_a_stick[minecraft:item_model="minecraft:trial_key",minecraft:custom_data={mkey:1b},'
           'minecraft:item_name={text:"🔑 탈출 열쇠",color:"gold",bold:true},'
           'minecraft:lore=[{text:"탈출 지점에서 우클릭하면 15초 만에 탈출",color:"gray",italic:false}]]')
    MAP = ('minecraft:carrot_on_a_stick[minecraft:item_model="minecraft:map",minecraft:custom_data={mmap:1b},'
           'minecraft:item_name={text:"🗺 탈출 지도",color:"aqua",bold:true},'
           'minecraft:lore=[{text:"우클릭하면 자기장 안에 탈출 지점이 최대 3곳 나타나요",color:"gray",italic:false}]]')
    ROPE = ('minecraft:carrot_on_a_stick[minecraft:item_model="minecraft:lead",minecraft:custom_data={mrope:1b},'
            'minecraft:item_name={text:"➰ 탈출 로프",color:"light_purple",bold:true},'
            'minecraft:lore=[{text:"우클릭하면 어디서든 5초 뒤 탈출 · 죽으면 취소",color:"gray",italic:false}]]')
    p.fn("mode:sys/bomb_clear", """
kill @e[type=minecraft:marker,tag=bomb.site]
kill @e[type=minecraft:text_display,tag=bomb.lbl]
kill @e[type=minecraft:armor_stand,tag=bomb.wp]
kill @e[type=minecraft:block_display,tag=bomb.sfx]
""")
    # ---- once a second
    p.fn("mode:sys/sec", """
scoreboard players set #s20 md.tmp 0
# 돌파전 site waypoints only while it runs (2026-12-15 user report: A / B stayed on the locator bar in other modes -
# stands left in chunks that were unloaded when the game ended come back with the chunk)
execute unless score #st md.tmp matches 1..2 run kill @e[type=minecraft:armor_stand,tag=bomb.wp]
execute unless score #mode md.tmp matches 5 run kill @e[type=minecraft:armor_stand,tag=bomb.wp]
# 2026-12-24 (user report "폭파전이 아닌데 설치 구역이 떠"): the sites themselves too (the ring was drawn for any
# bomb.site marker; they were only cleared when the next 돌파전 started and came back with unloaded chunks)
execute unless score #st md.tmp matches 1..2 run function mode:sys/bomb_clear
execute unless score #mode md.tmp matches 5 run function mode:sys/bomb_clear
execute unless score #esc md.tmp matches 1 run kill @e[tag=md.ee]
execute as @e[type=minecraft:item] if items entity @s contents *[minecraft:custom_data~{lk:1b}] run kill @s
execute unless score #brr t.sys matches 1 run clear @a *[minecraft:custom_data~{lk:1b}]
execute if score #esc md.tmp matches 1 if score #st md.tmp matches 2 run function mode:sys/esc_sec
""")
    # ---- 탈출 모드 (2026-12-17 user request: its own mode in 🕹 아케이드 존, md.act 177 -> esc_mode; before it was a
    # 결투전 started alone). A random 결투전 map, zone 10 min = the time left to escape. 🗺 maps (12..16 chests) open the
    # exits: right-click -> exits at random spawn spots inside the zone until there are 3 (one the zone swallows goes
    # away, another map opens a new one). In an exit: 30 s (a 🔑 key from 8..10 chests or a bot: 15 s); a ➰ escape rope
    # (1..2 chests, bots 1 %) escapes anywhere after 5 s. An escaped player watches (md.escd + md.out); when nobody is
    # left playing the game ends - 탈출 성공 if anybody escaped; the zone closing ends it too. Bots (bot pack m_esc /
    # esc_arm) come more and better armed with time (#eel md.tmp = seconds since the start).
    p.fn("mode:sys/esc_mode", """
execute if score #st md.tmp matches 1..2 run return run tellraw @s {"text":"이미 게임이 진행 중이에요","color":"red"}
scoreboard players set #dup md.tmp 3
scoreboard players set #tsz md.tmp 0
scoreboard players set #tbr md.tmp 0
scoreboard players set #brm md.tmp 600
scoreboard players set #mapf t.sys 0
scoreboard players set #erq md.tmp 1
function mode:start {mode:13,kind:3}
""")
    p.fn("mode:sys/esc_go", """
tag @a remove md.escd
tag @a remove md.erp
scoreboard players set #eel md.tmp 0
scoreboard players set #exn md.tmp 0
scoreboard players set #ekt md.tmp 0
data modify storage mode:tmp ek set value []
data modify storage mode:tmp ekf set value []
data modify storage mode:tmp exq set value []
execute store result score #ekn md.tmp run random value 8..10
scoreboard players set #ekk md.tmp 1
function mode:sys/esc_keys
execute store result score #ekn md.tmp run random value 12..16
scoreboard players set #ekk md.tmp 2
function mode:sys/esc_keys
execute store result score #ekn md.tmp run random value 1..2
scoreboard players set #ekk md.tmp 3
function mode:sys/esc_keys
tellraw @a {"text":"🔑 탈출 모드 · 상자에서 🗺 지도를 찾아 우클릭하면 자기장 안에 탈출 지점이 최대 3곳 나타나요 · 탈출 지점에서 30초 버티면 탈출 (🔑 열쇠를 우클릭하면 15초) · ➰ 탈출 로프는 어디서든 5초 · 자기장이 다 닫히면 탈출 실패","color":"gold"}
tellraw @a {"text":"🤖 봇은 처음엔 적고 근접 무기만 들다가, 시간이 지날수록 많아지고(최대 50마리) 더 강한 총을 들어요","color":"gray"}
""")
    p.fn("mode:sys/esc_near", """
execute unless data storage mode:tmp el[0] run return 0
execute store result score #dx md.tmp run data get storage mode:tmp el[0].x
execute store result score #dz md.tmp run data get storage mode:tmp el[0].z
scoreboard players operation #dx md.tmp -= #cx md.tmp
scoreboard players operation #dz md.tmp -= #cz md.tmp
scoreboard players operation #dx md.tmp *= #dx md.tmp
scoreboard players operation #dz md.tmp *= #dz md.tmp
scoreboard players operation #dx md.tmp += #dz md.tmp
execute if score #dx md.tmp < #bd md.tmp run data modify storage mode:tmp eb set from storage mode:tmp el[0]
execute if score #dx md.tmp < #bd md.tmp run scoreboard players operation #bd md.tmp = #dx md.tmp
data remove storage mode:tmp el[0]
function mode:sys/esc_near
""")
    p.fn("mode:sys/esc_fl", "$forceload add $(x) $(z)")
    p.fn("mode:sys/esc_unfl", "$forceload remove $(x) $(z)")
    # #ekn items of kind #ekk (1 key · 2 map · 3 rope) into random chests of the map (placed 12 s in, when loaded)
    p.fn("mode:sys/esc_keys", """
execute if score #ekn md.tmp matches ..0 run return 0
scoreboard players remove #ekn md.tmp 1
execute store result score #n md.tmp run data get storage tinp:map cur.crates
execute if score #n md.tmp matches ..0 run return 0
execute store result score #i md.tmp run random value 0..99999
scoreboard players operation #i md.tmp %= #n md.tmp
execute store result storage mode:tmp ki.i int 1 run scoreboard players get #i md.tmp
function mode:sys/esc_key1 with storage mode:tmp ki
function mode:sys/esc_keys
""")
    p.fn("mode:sys/esc_key1", """
data modify storage mode:tmp kp set value {x:0,y:0,z:0,t:1}
$execute store result storage mode:tmp kp.x int 1 run data get storage tinp:map cur.crates[$(i)].x
$execute store result storage mode:tmp kp.y int 1 run data get storage tinp:map cur.crates[$(i)].y
$execute store result storage mode:tmp kp.z int 1 run data get storage tinp:map cur.crates[$(i)].z
execute store result storage mode:tmp kp.t int 1 run scoreboard players get #ekk md.tmp
data modify storage mode:tmp ek append from storage mode:tmp kp
data modify storage mode:tmp ekf append from storage mode:tmp kp
function mode:sys/esc_fl with storage mode:tmp kp
""")
    # every second: the chest items (after 12 s: the chests are placed by then), exits waiting for their chunk, exits
    # the zone swallowed, the time
    p.fn("mode:sys/esc_sec", """
scoreboard players add #ekt md.tmp 1
scoreboard players add #eel md.tmp 1
execute if score #ekt md.tmp matches 12.. if data storage mode:tmp ek[0] run function mode:sys/esc_kpend
execute if data storage mode:tmp exq[0] run function mode:sys/esc_xpend
execute if entity @e[type=minecraft:marker,tag=md.ezm] run function mode:sys/esc_zcheck
execute as @e[type=minecraft:text_display,tag=md.kl] at @s unless items block ~ ~-1.25 ~ container.* *[minecraft:custom_data~{mkey:1b}] run kill @s
execute as @e[type=minecraft:text_display,tag=md.ml] at @s unless items block ~ ~-1.9 ~ container.* *[minecraft:custom_data~{mmap:1b}] run kill @s
execute as @e[type=minecraft:text_display,tag=md.rl] at @s unless items block ~ ~-2.55 ~ container.* *[minecraft:custom_data~{mrope:1b}] run kill @s
execute at @e[type=minecraft:marker,tag=md.ezm] run particle minecraft:end_rod ~ ~1 ~ 2.5 0.6 2.5 0.01 25 force @a
execute at @e[type=minecraft:marker,tag=md.ezm] run particle minecraft:happy_villager ~ ~0.2 ~ 3 0 3 0 20 force @a
execute if score #zon t.sys matches 1 if score #zt t.sys matches 60 run tellraw @a {"text":"⏱ 탈출까지 1분 남았어요 · 자기장이 다 닫히면 탈출 실패","color":"red","bold":true}
execute if score #zon t.sys matches 1 if score #zt t.sys matches ..0 run function mode:sys/esc_timeout
""")
    p.fn("mode:sys/esc_kpend", """
data modify storage mode:tmp ekw set from storage mode:tmp ek
data modify storage mode:tmp ek set value []
function mode:sys/esc_kloop
""")
    p.fn("mode:sys/esc_kloop", """
execute unless data storage mode:tmp ekw[0] run return 0
scoreboard players set #ok md.tmp 0
execute store result score #ok md.tmp run function mode:sys/esc_kput with storage mode:tmp ekw[0]
execute unless score #ok md.tmp matches 1 run data modify storage mode:tmp ek append from storage mode:tmp ekw[0]
data remove storage mode:tmp ekw[0]
function mode:sys/esc_kloop
""")
    p.fn("mode:sys/esc_kput", """
$execute unless loaded $(x) $(y) $(z) run return 0
$execute unless block $(x) $(y) $(z) minecraft:chest run return 0
$return run function mode:sys/esc_put$(t) {x:$(x),y:$(y),z:$(z)}
""")
    for t, (item, slot, tag, sym, col, h) in {1: (KEY, 13, "md.kl", "🔑", "gold", 1.25), 2: (MAP, 12, "md.ml", "🗺", "aqua", 1.9),
                                               3: (ROPE, 14, "md.rl", "➰", "light_purple", 2.55)}.items():
        p.fn(f"mode:sys/esc_put{t}", f"""
$item replace block $(x) $(y) $(z) container.{slot} with {item}
$execute positioned $(x) $(y) $(z) align xyz positioned ~0.5 ~ ~0.5 run kill @e[type=minecraft:text_display,tag=t.crlab,distance=..1.5]
$execute positioned $(x) $(y) $(z) align xyz positioned ~0.5 ~ ~0.5 run summon minecraft:text_display ~ ~{h} ~ {{Tags:["md.ee","{tag}"],billboard:"center",background:0,shadow:1b,view_range:1f,brightness:{{sky:15,block:15}},text:{{text:"{sym}",color:"{col}",bold:true}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[2.2f,2.2f,2.2f]}}}}
return 1
""")
    # the zone now: ez {x,z,w} = the border square (for a selector), #zx0..#zx1 / #zz0..#zz1 = 6 blocks inside it
    p.fn("mode:sys/esc_zone", """
data modify storage mode:tmp ez set value {x:0,z:0,w:0}
execute store result score #zw md.tmp run worldborder get
execute store result score #cx md.tmp run data get storage tinp:map cur.cx
execute store result score #cz md.tmp run data get storage tinp:map cur.cz
scoreboard players set #c2 md.tmp 2
scoreboard players operation #zh md.tmp = #zw md.tmp
scoreboard players operation #zh md.tmp /= #c2 md.tmp
scoreboard players operation #zx0 md.tmp = #cx md.tmp
scoreboard players operation #zx0 md.tmp -= #zh md.tmp
scoreboard players operation #zz0 md.tmp = #cz md.tmp
scoreboard players operation #zz0 md.tmp -= #zh md.tmp
execute store result storage mode:tmp ez.x int 1 run scoreboard players get #zx0 md.tmp
execute store result storage mode:tmp ez.z int 1 run scoreboard players get #zz0 md.tmp
execute store result storage mode:tmp ez.w int 1 run scoreboard players get #zw md.tmp
scoreboard players operation #zx1 md.tmp = #cx md.tmp
scoreboard players operation #zx1 md.tmp += #zh md.tmp
scoreboard players operation #zz1 md.tmp = #cz md.tmp
scoreboard players operation #zz1 md.tmp += #zh md.tmp
scoreboard players add #zx0 md.tmp 6
scoreboard players add #zz0 md.tmp 6
scoreboard players remove #zx1 md.tmp 6
scoreboard players remove #zz1 md.tmp 6
""")
    p.fn("mode:sys/esc_zcheck", """
function mode:sys/esc_zone
tag @e[type=minecraft:marker,tag=md.ezm] remove md.ezin
function mode:sys/esc_zin with storage mode:tmp ez
execute as @e[type=minecraft:marker,tag=md.ezm,tag=!md.ezin] run function mode:sys/esc_xrm
""")
    p.fn("mode:sys/esc_zin", "$tag @e[type=minecraft:marker,tag=md.ezm,x=$(x),y=-200,z=$(z),dx=$(w),dy=600,dz=$(w)] add md.ezin")
    p.fn("mode:sys/esc_xrm", """
scoreboard players operation #x md.tmp = @s md.eid
execute as @e[tag=md.ee] if score @s md.eid = #x md.tmp run kill @s
tellraw @a {"text":"🌀 탈출 지점 하나가 자기장에 삼켜졌어요 · 🗺 지도를 또 쓰면 새 탈출 지점이 나와요","color":"red"}
""")
    # 🗺 map right-click: exits until there are 3, each at a random spawn spot inside the zone, 30+ blocks from the others
    # (40 tries, then the spot nearest the zone centre)
    p.fn("mode:sys/esc_map", """
execute if entity @s[tag=md.out] run return 0
execute store result score #n md.tmp if entity @e[type=minecraft:marker,tag=md.ezm]
execute store result score #q md.tmp run data get storage mode:tmp exq
scoreboard players operation #n md.tmp += #q md.tmp
execute if score #n md.tmp matches 3.. run return run title @s actionbar {"text":"🗺 탈출 지점이 이미 3곳 있어요 · 자기장에 삼켜지면 다시 쓸 수 있어요","color":"yellow"}
item replace entity @s weapon.mainhand with minecraft:air
function mode:sys/esc_zone
data modify storage mode:tmp exa set value []
execute as @e[type=minecraft:marker,tag=md.ezm] run function mode:sys/esc_xa
scoreboard players set #add md.tmp 3
scoreboard players operation #add md.tmp -= #n md.tmp
scoreboard players set #got md.tmp 0
function mode:sys/esc_xadd
title @s times 5 50 10
title @s title {"text":"🗺","color":"aqua"}
title @s subtitle [{"text":"탈출 지점 ","color":"aqua"},{"score":{"name":"#got","objective":"md.tmp"},"color":"white","bold":true},{"text":"곳이 열렸어요 · 로케이터 바의 초록 점","color":"aqua"}]
tellraw @a [{"selector":"@s","color":"aqua"},{"text":" 님이 🗺 지도를 펼쳤어요 · 탈출 지점이 나타났어요 (로케이터 바의 초록 점, 최대 3곳)","color":"green"}]
execute as @a at @s run playsound minecraft:block.beacon.activate master @s ~ ~ ~ 0.6 1.6
playsound minecraft:item.book.page_turn master @s ~ ~ ~ 1 0.8
""")
    p.fn("mode:sys/esc_xa", """
data modify storage mode:tmp xa set value {x:0,z:0}
execute store result storage mode:tmp xa.x int 1 run data get entity @s Pos[0]
execute store result storage mode:tmp xa.z int 1 run data get entity @s Pos[2]
data modify storage mode:tmp exa append from storage mode:tmp xa
""")
    p.fn("mode:sys/esc_xadd", """
execute if score #add md.tmp matches ..0 run return 0
scoreboard players remove #add md.tmp 1
scoreboard players set #try md.tmp 0
function mode:sys/esc_xtry
function mode:sys/esc_xadd
""")
    p.fn("mode:sys/esc_xtry", """
scoreboard players add #try md.tmp 1
execute if score #try md.tmp matches 41.. run return run function mode:sys/esc_xfall
execute store result score #n md.tmp run data get storage tinp:map cur.ffa
execute if score #n md.tmp matches ..0 run return 0
execute store result score #i md.tmp run random value 0..99999
scoreboard players operation #i md.tmp %= #n md.tmp
execute store result storage mode:tmp ki.i int 1 run scoreboard players get #i md.tmp
function mode:sys/esc_xget with storage mode:tmp ki
execute store result score #ok md.tmp run function mode:sys/esc_xok
execute unless score #ok md.tmp matches 1 run return run function mode:sys/esc_xtry
function mode:sys/esc_xput
""")
    p.fn("mode:sys/esc_xget", """
data modify storage mode:tmp xc set value {x:0,y:0,z:0,i:0}
$execute store result storage mode:tmp xc.x int 1 run data get storage tinp:map cur.ffa[$(i)].x
$execute store result storage mode:tmp xc.y int 1 run data get storage tinp:map cur.ffa[$(i)].y
$execute store result storage mode:tmp xc.z int 1 run data get storage tinp:map cur.ffa[$(i)].z
execute store result score #px md.tmp run data get storage mode:tmp xc.x
execute store result score #pz md.tmp run data get storage mode:tmp xc.z
""")
    p.fn("mode:sys/esc_xok", """
execute if score #px md.tmp < #zx0 md.tmp run return 0
execute if score #px md.tmp > #zx1 md.tmp run return 0
execute if score #pz md.tmp < #zz0 md.tmp run return 0
execute if score #pz md.tmp > #zz1 md.tmp run return 0
data modify storage mode:tmp exw set from storage mode:tmp exa
return run function mode:sys/esc_xfar
""")
    p.fn("mode:sys/esc_xfar", """
execute unless data storage mode:tmp exw[0] run return 1
execute store result score #dx md.tmp run data get storage mode:tmp exw[0].x
execute store result score #dz md.tmp run data get storage mode:tmp exw[0].z
scoreboard players operation #dx md.tmp -= #px md.tmp
scoreboard players operation #dz md.tmp -= #pz md.tmp
scoreboard players operation #dx md.tmp *= #dx md.tmp
scoreboard players operation #dz md.tmp *= #dz md.tmp
scoreboard players operation #dx md.tmp += #dz md.tmp
execute if score #dx md.tmp matches ..899 run return 0
data remove storage mode:tmp exw[0]
return run function mode:sys/esc_xfar
""")
    p.fn("mode:sys/esc_xfall", """
scoreboard players set #add md.tmp 0
data modify storage mode:tmp el set from storage tinp:map cur.ffa
scoreboard players set #bd md.tmp 2147483647
data modify storage mode:tmp eb set value {x:0,y:0,z:0}
data modify storage mode:tmp eb.x set from storage tinp:map cur.cx
data modify storage mode:tmp eb.z set from storage tinp:map cur.cz
function mode:sys/esc_near
data modify storage mode:tmp xc set value {x:0,y:0,z:0,i:0}
execute store result storage mode:tmp xc.x int 1 run data get storage mode:tmp eb.x
execute store result storage mode:tmp xc.y int 1 run data get storage mode:tmp eb.y
execute store result storage mode:tmp xc.z int 1 run data get storage mode:tmp eb.z
execute store result score #px md.tmp run data get storage mode:tmp xc.x
execute store result score #pz md.tmp run data get storage mode:tmp xc.z
data modify storage mode:tmp exw set from storage mode:tmp exa
execute store result score #ok md.tmp run function mode:sys/esc_xfar
execute if score #ok md.tmp matches 1 run function mode:sys/esc_xput
""")
    p.fn("mode:sys/esc_xput", """
scoreboard players add #exn md.tmp 1
scoreboard players add #got md.tmp 1
execute store result storage mode:tmp xc.i int 1 run scoreboard players get #exn md.tmp
data modify storage mode:tmp exq append from storage mode:tmp xc
data modify storage mode:tmp exa append from storage mode:tmp xc
data modify storage mode:tmp ekf append from storage mode:tmp xc
function mode:sys/esc_fl with storage mode:tmp xc
""")
    p.fn("mode:sys/esc_xpend", """
data modify storage mode:tmp exw set from storage mode:tmp exq
data modify storage mode:tmp exq set value []
function mode:sys/esc_xloop
""")
    p.fn("mode:sys/esc_xloop", """
execute unless data storage mode:tmp exw[0] run return 0
scoreboard players set #ok md.tmp 0
execute store result score #ok md.tmp run function mode:sys/esc_exit with storage mode:tmp exw[0]
execute unless score #ok md.tmp matches 1 run data modify storage mode:tmp exq append from storage mode:tmp exw[0]
data remove storage mode:tmp exw[0]
function mode:sys/esc_xloop
""")
    p.fn("mode:sys/esc_exit", """
$execute unless loaded $(x) $(y) $(z) run return 0
$summon minecraft:marker $(x) $(y) $(z) {Tags:["md.ee","md.ezm","md.enew"]}
$execute positioned $(x) $(y) $(z) align xz positioned ~0.5 ~ ~0.5 run summon minecraft:text_display ~ ~3 ~ {Tags:["md.ee","md.enew"],billboard:"center",see_through:1b,text:{text:"🚪 탈출 지점",color:"green",bold:true},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[2.5f,2.5f,2.5f]}}
$execute positioned $(x) $(y) $(z) align xz positioned ~0.5 ~ ~0.5 run summon minecraft:text_display ~ ~2.2 ~ {Tags:["md.ee","md.enew"],billboard:"center",see_through:1b,text:{text:"30초 버티기 · 🔑 열쇠 15초",color:"yellow"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.4f,1.4f,1.4f]}}
$execute if score #wpv t.sys matches 1 positioned $(x) $(y) $(z) run summon minecraft:armor_stand ~ ~1 ~ {Tags:["md.ee","md.ewp","md.enew"],Invisible:1b,Marker:1b,NoGravity:1b,Invulnerable:1b,Silent:1b}
$scoreboard players set @e[tag=md.enew] md.eid $(i)
execute as @e[type=minecraft:armor_stand,tag=md.ewp,tag=md.enew] run attribute @s minecraft:waypoint_transmit_range base set 100000
execute as @e[type=minecraft:armor_stand,tag=md.ewp,tag=md.enew] run waypoint modify @s color green
tag @e[tag=md.enew] remove md.enew
$tellraw @a {"text":"🚪 탈출 지점이 열렸어요 · x $(x) · z $(z)","color":"green"}
return 1
""")
    # right-click (md.ku): 🗺 map · ➰ rope anywhere, 🔑 key only in an exit
    p.fn("mode:sys/esc_use", """
scoreboard players reset @s md.ku
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{mmap:1b}] run return run function mode:sys/esc_map
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{mrope:1b}] run return run function mode:sys/esc_rope
execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{mkey:1b}] run return 0
execute unless entity @e[type=minecraft:marker,tag=md.ezm] run return run title @s actionbar {"text":"🗺 먼저 지도를 우클릭해서 탈출 지점을 여세요","color":"yellow"}
execute unless entity @e[type=minecraft:marker,tag=md.ezm,distance=..5] run return run title @s actionbar {"text":"🚪 탈출 지점(로케이터 바의 초록 점)에서 열쇠를 우클릭하세요","color":"yellow"}
execute if entity @s[tag=md.erp] run return run title @s actionbar {"text":"➰ 이미 로프로 탈출하는 중이에요","color":"light_purple"}
execute unless entity @s[tag=md.esc] run function mode:sys/esc_start
execute if score @s md.ect matches ..300 run return run title @s actionbar {"text":"🔑 이미 열쇠로 탈출하는 중이에요","color":"gold"}
scoreboard players set @s md.ect 300
title @s title {"text":"🔑","color":"gold"}
title @s subtitle {"text":"열쇠 사용 · 15초 버티면 탈출!","color":"gold"}
playsound minecraft:block.vault.open_shutter master @s ~ ~ ~ 1 1
""")
    p.fn("mode:sys/esc_rope", """
execute if entity @s[tag=md.out] run return 0
execute if entity @s[tag=md.erp] run return run title @s actionbar {"text":"➰ 이미 로프로 탈출하는 중이에요","color":"light_purple"}
item replace entity @s weapon.mainhand with minecraft:air
tag @s add md.esc
tag @s add md.erp
scoreboard players set @s md.ect 100
title @s times 5 40 10
title @s title {"text":"➰ 탈출 로프","color":"light_purple","bold":true}
title @s subtitle {"text":"5초 뒤 탈출 · 죽으면 취소","color":"gray"}
playsound minecraft:entity.leash_knot.place master @s ~ ~ ~ 1 0.8
tellraw @a [{"selector":"@s","color":"gold"},{"text":" 님이 ➰ 탈출 로프를 걸었어요!","color":"light_purple"}]
""")
    p.fn("mode:sys/esc_start", """
tag @s add md.esc
scoreboard players set @s md.ect 600
title @s times 5 40 10
title @s title {"text":"🚪 탈출 중","color":"green","bold":true}
title @s subtitle {"text":"30초 버티면 탈출 · 🔑 열쇠를 우클릭하면 15초 · 구역을 벗어나면 취소","color":"gray"}
playsound minecraft:block.beacon.activate master @s ~ ~ ~ 1 1.2
tellraw @a [{"selector":"@s","color":"gold"},{"text":" 님이 탈출을 시작했어요!","color":"yellow"}]
""")
    p.fn("mode:sys/esc_hold", """
execute if entity @s[gamemode=spectator] run return run function mode:sys/esc_cancel
execute if entity @s[tag=md.out] run return run function mode:sys/esc_cancel
execute unless entity @s[tag=md.erp] unless entity @e[type=minecraft:marker,tag=md.ezm,distance=..6] run return run function mode:sys/esc_cancel
scoreboard players remove @s md.ect 1
execute if score @s md.ect matches ..0 run return run function mode:sys/esc_win
scoreboard players operation #es md.tmp = @s md.ect
scoreboard players add #es md.tmp 19
scoreboard players set #c20 md.tmp 20
scoreboard players operation #es md.tmp /= #c20 md.tmp
execute if entity @s[tag=md.erp] run title @s actionbar [{"text":"➰ 로프 탈출까지 ","color":"light_purple"},{"score":{"name":"#es","objective":"md.tmp"},"color":"white","bold":true},{"text":"초","color":"gray"}]
execute unless entity @s[tag=md.erp] run title @s actionbar [{"text":"🚪 탈출까지 ","color":"green"},{"score":{"name":"#es","objective":"md.tmp"},"color":"white","bold":true},{"text":"초 · 구역을 벗어나면 취소","color":"gray"}]
execute if score @s md.ect matches ..200 run particle minecraft:end_rod ~ ~1 ~ 0.4 0.8 0.4 0.02 3 normal @a
""")
    p.fn("mode:sys/esc_cancel", """
tag @s remove md.esc
scoreboard players set @s md.ect 0
execute if entity @s[tag=md.erp] run title @s actionbar {"text":"✖ 로프 탈출 취소","color":"red"}
execute unless entity @s[tag=md.erp] run title @s actionbar {"text":"✖ 탈출 취소 · 탈출 지점을 벗어났어요","color":"red"}
tag @s remove md.erp
playsound minecraft:block.beacon.deactivate master @s ~ ~ ~ 1 1
""")
    p.fn("mode:sys/esc_win", """
tag @s remove md.esc
tag @s remove md.erp
tag @s add md.escd
tag @s add md.out
title @s times 5 60 20
title @s title {"text":"🚪 탈출 성공!","color":"gold","bold":true}
title @s subtitle {"text":"남은 플레이어를 지켜봐요","color":"gray"}
tellraw @a [{"selector":"@s","color":"gold"},{"text":" 님이 탈출했어요!","color":"green","bold":true}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
function mode:sys/esc_chk
""")
    # a bot in 탈출 모드 dropped a key (bot pack, 5%) or a rope (1%)
    for fn, item, msg in (("esc_keydrop", KEY, "🔑 봇이 탈출 열쇠를 떨어뜨렸어요!"), ("esc_ropedrop", ROPE, "➰ 봇이 탈출 로프를 떨어뜨렸어요!")):
        p.fn(f"mode:sys/{fn}", f"""
summon minecraft:item ~ ~0.6 ~ {{Item:{{id:"minecraft:stone",count:1}},Tags:["md.kdrop"],PickupDelay:10,Motion:[0.0d,0.25d,0.0d]}}
item replace entity @e[type=minecraft:item,tag=md.kdrop,limit=1] contents with {item}
tag @e[type=minecraft:item,tag=md.kdrop] remove md.kdrop
particle minecraft:totem_of_undying ~ ~1 ~ 0.3 0.5 0.3 0.2 30 normal @a
tellraw @a {{"text":"{msg}","color":"gold"}}
""")
    p.fn("mode:sys/esc_chk", """
execute store result score #n md.tmp if entity @a[tag=md.in,tag=!md.out]
execute if score #n md.tmp matches 1.. run return 0
function mode:sys/esc_result
""")
    p.fn("mode:sys/esc_result", """
tag @a remove md.winner
tag @a[tag=md.escd] add md.winner
data modify storage mode:tmp w set value {t:"탈출 실패",c:"red"}
execute if entity @a[tag=md.escd] run data modify storage mode:tmp w set value {t:"🚪 탈출 성공!",c:"gold"}
function mode:sys/end
""")
    p.fn("mode:sys/esc_timeout", """
tellraw @a {"text":"⏱ 탈출 시간이 끝났어요 · 자기장이 모두 닫혔어요","color":"red","bold":true}
function mode:sys/esc_result
""")
    p.fn("mode:sys/esc_halt", """
tag @a remove md.esc
tag @a remove md.erp
kill @e[tag=md.ee]
data modify storage mode:tmp exq set value []
execute if data storage mode:tmp ex.x run function mode:sys/esc_unfl with storage mode:tmp ex
data remove storage mode:tmp ex
execute if data storage mode:tmp ekf[0] run function mode:sys/esc_unkeys
data modify storage mode:tmp ek set value []
""")
    p.fn("mode:sys/esc_unkeys", """
function mode:sys/esc_unfl with storage mode:tmp ekf[0]
data remove storage mode:tmp ekf[0]
execute if data storage mode:tmp ekf[0] run function mode:sys/esc_unkeys
""")
    p.fn("mode:sys/reset_all", """
function mode:sys/bomb_clear
function mode:sys/stp_bars_off
function mode:sys/esc_halt
tag @a remove t.keepsk
tag @a remove t.atk
scoreboard players set #skbk t.sys 0
scoreboard players set #kitnm t.sys 0
scoreboard players set #dmc md.tmp 0
execute if score #st inf.tmp matches 1..4 run function mode:sys/call {f:"inf:sys/halt"}
execute if score #st cq.tmp matches 1..3 run function mode:sys/call {f:"cq:sys/halt"}
execute if score #st df.tmp matches 1..4 run function mode:sys/call {f:"df:sys/halt"}
scoreboard players set #st md.tmp 0
scoreboard players set #bph md.tmp 0
execute as @a run function mode:sys/frz_off
function mode:sys/call {f:"bomb:stop"}
function tinp:ship/stop
scoreboard players set #zt t.sys -1
bossbar remove tinp:zone
function tinp:arena/border_off
scoreboard players set #skpvp t.sys 0
scoreboard players set #dblc t.sys 0
scoreboard players set #augon t.sys 0
scoreboard players set #augkill t.sys 0
scoreboard players set #sklock t.sys 0
function mode:sys/skill_free
scoreboard players set #kitmode t.sys 0
function tinp:skill/double {on:0}
team leave @a
tag @a remove md.out
tag @a remove md.wait
tag @a remove md.winner
tag @a remove md.spec
tag @a remove md.pick
tag @a remove md.cw
tag @a remove md.cr
kill @e[tag=md.grave]
data modify storage mode:data graves set value []
scoreboard objectives setdisplay sidebar
gamemode adventure @a[gamemode=spectator]
""")
    # game over -> everyone to the lobby (free mode, no game)
    p.fn("mode:sys/end_lobby", """
function mode:sys/bomb_clear
execute if score #st inf.tmp matches 1..4 run return run function mode:sys/call {f:"inf:stop"}
execute if score #st cq.tmp matches 1..3 run return run function mode:sys/call {f:"cq:stop"}
execute if score #st df.tmp matches 1..4 run return run function mode:sys/call {f:"df:stop"}
function mode:sys/reset_all
function tinp:arena/new_game
scoreboard players set #mode md.tmp 0
tag @a remove md.in
function mode:lobby
""")
    # an infection game (inf pack) ends with everyone in the lobby
    p.fn("mode:stop", """
execute if score #st inf.tmp matches 1..4 run return run function mode:sys/call {f:"inf:stop"}
execute if score #st cq.tmp matches 1..3 run return run function mode:sys/call {f:"cq:stop"}
execute if score #st df.tmp matches 1..4 run return run function mode:sys/call {f:"df:stop"}
function mode:sys/reset_all
function tinp:arena/new_game
scoreboard players set #mode md.tmp 0
tag @a remove md.in
tag @a remove md.lobby
tag @a remove md.inr
function tinp:arena/env with storage tinp:map cur
execute as @a run function tinp:arena/spawn
title @a title {"text":"자유 모드","color":"gray","bold":true}
""")
    # ---- battle royale tombstone: the dead player's items are kept in storage mode:data graves[{id}]
    p.fn("mode:sys/grave_make", f"""
data modify storage mode:tmp inv set from entity @s Inventory
data remove storage mode:tmp inv[{{components:{{"minecraft:custom_data":{{tw:200}}}}}}]
data remove storage mode:tmp inv[{{components:{{"minecraft:custom_data":{{sk:1b}}}}}}]
data remove storage mode:tmp inv[{{components:{{"minecraft:custom_data":{{lk:1b}}}}}}]
data remove storage mode:tmp inv[{{components:{{"minecraft:custom_data":{{tman:1b}}}}}}]
execute if items entity @s armor.feet *[minecraft:custom_data~{{bp1:1b}}] run data modify storage mode:tmp inv append from entity @s equipment.feet
execute if items entity @s armor.feet *[minecraft:custom_data~{{bp2:1b}}] run data modify storage mode:tmp inv append from entity @s equipment.feet
execute if items entity @s armor.feet *[minecraft:custom_data~{{bp3:1b}}] run data modify storage mode:tmp inv append from entity @s equipment.feet
clear @s
scoreboard players add #gid md.tmp 1
data modify storage mode:tmp gv set value {{}}
execute store result storage mode:tmp gv.id int 1 run scoreboard players get #gid md.tmp
execute store result storage mode:tmp gv.x int 1 run data get entity @s LastDeathLocation.pos[0]
execute store result storage mode:tmp gv.y int 1 run data get entity @s LastDeathLocation.pos[1]
execute store result storage mode:tmp gv.z int 1 run data get entity @s LastDeathLocation.pos[2]
data modify storage mode:tmp gr set value {{items:[]}}
data modify storage mode:tmp gr.id set from storage mode:tmp gv.id
data modify storage mode:tmp gr.items set from storage mode:tmp inv
data modify storage mode:data graves append from storage mode:tmp gr
function mode:sys/grave_at with storage mode:tmp gv
item replace block {lx} {ly - 1} {lz} container.0 with minecraft:paper
function mode:sys/grave_name
data modify entity @e[type=minecraft:text_display,tag=md.gname,tag=md.gnew,limit=1] text set from block {lx} {ly - 1} {lz} Items[0].components."minecraft:custom_name"
item replace block {lx} {ly - 1} {lz} container.0 with minecraft:air
scoreboard players operation @e[tag=md.gnew] md.gid = #gid md.tmp
scoreboard players operation @e[tag=md.gnew] md.gpid = @s t.pid
execute if score #mode md.tmp matches 6 run data modify entity @e[type=minecraft:text_display,tag=md.gtip,tag=md.gnew,limit=1] text set value {{"text":"우클릭: 아이템 꺼내기 · 같은 팀이면 부활","color":"gray"}}
tag @e[tag=md.gnew] remove md.gnew
""")
    p.json("data/mode/item_modifier/name.json", {"type": "minecraft:set_name", "entity": "this", "target": "custom_name", "name": {"selector": "@s"}})
    p.fn("mode:sys/grave_at", "$execute positioned $(x) $(y) $(z) align xyz positioned ~0.5 ~ ~0.5 run function mode:sys/grave_spawn")
    br = ',brightness:{sky:15,block:12},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:'
    p.fn("mode:sys/grave_spawn", "\n".join([
        'summon minecraft:interaction ~ ~ ~ {width:1.1f,height:1.4f,response:1b,Tags:["md.grave","md.gi","md.gnew"]}',
        'summon minecraft:block_display ~-0.45 ~ ~-0.35 {Tags:["md.grave","md.gnew"],block_state:{id:"minecraft:mossy_cobblestone"}' + br + '[0.9f,0.15f,0.7f]}}',
        'summon minecraft:block_display ~-0.3 ~0.15 ~-0.1 {Tags:["md.grave","md.gnew"],block_state:{id:"minecraft:polished_andesite"}' + br + '[0.6f,0.95f,0.2f]}}',
        'summon minecraft:block_display ~-0.05 ~0.6 ~-0.12 {Tags:["md.grave","md.gnew"],block_state:{id:"minecraft:white_concrete"}' + br + '[0.1f,0.35f,0.02f]}}',
        'summon minecraft:block_display ~-0.16 ~0.78 ~-0.12 {Tags:["md.grave","md.gnew"],block_state:{id:"minecraft:white_concrete"}' + br + '[0.32f,0.08f,0.02f]}}',
        'summon minecraft:text_display ~ ~1.95 ~ {billboard:"center",alignment:"center",shadow:1b,background:1610612736,text:{"text":"✝","color":"white","bold":true},Tags:["md.grave","md.gnew","md.gname"],brightness:{sky:15,block:15}}',
        'summon minecraft:text_display ~ ~1.6 ~ {billboard:"center",alignment:"center",shadow:1b,background:1610612736,text:{"text":"우클릭: 아이템 꺼내기","color":"gray"},Tags:["md.grave","md.gnew","md.gtip"],brightness:{sky:15,block:15},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.6f,0.6f]}}',
    ]))
    # right-click (only players still in the game): all items pop out, the tombstone goes away
    p.fn("mode:sys/grave_open", """
data remove entity @s interaction
scoreboard players set #ok md.tmp 0
execute on target if entity @s[gamemode=!spectator] run scoreboard players set #ok md.tmp 1
execute if score #ok md.tmp matches 0 run return 0
scoreboard players operation #g md.tmp = @s md.gid
scoreboard players operation #gp md.tmp = @s md.gpid
tag @a remove md.gop
tag @a remove md.gown
execute on target run tag @s add md.gop
execute as @a[tag=md.out,gamemode=spectator] if score @s t.pid = #gp md.tmp run tag @s add md.gown
scoreboard players set #rev md.tmp 0
execute if score #mode md.tmp matches 6 if score #st md.tmp matches 2 run function mode:sys/grave_team
execute store result storage mode:tmp go.id int 1 run scoreboard players get #g md.tmp
function mode:sys/grave_get with storage mode:tmp go
execute if score #rev md.tmp matches 1 as @a[tag=md.gown,limit=1] run function mode:sys/revive
function mode:sys/grave_drop
execute if score #rev md.tmp matches 1 as @e[type=minecraft:item,tag=md.gdrop] run data modify entity @s Owner set from entity @a[tag=md.gown,limit=1] UUID
execute if score #rev md.tmp matches 1 as @e[type=minecraft:item,tag=md.gdrop] run data modify entity @s PickupDelay set value 0s
tag @e[tag=md.gdrop] remove md.gdrop
tag @a remove md.gop
tag @a remove md.gown
playsound minecraft:block.chest.open player @a ~ ~ ~ 1 0.8
particle minecraft:soul ~ ~0.8 ~ 0.3 0.4 0.3 0.02 12 normal @a
execute as @e[tag=md.grave] if score @s md.gid = #g md.tmp run kill @s
""")
    # team battle royale: the opener and the dead owner are on the same team -> revive
    p.fn("mode:sys/grave_team", "\n".join(
        f"execute if entity @a[tag=md.gop,team={t}] if entity @a[tag=md.gown,team={t}] run scoreboard players set #rev md.tmp 1"
        for t, ko, c in TEAMS))
    p.fn("mode:sys/revive", """
tag @s remove md.out
scoreboard players set @s md.dc 0
tp @s ~ ~0.2 ~
gamemode adventure @s
effect give @s minecraft:resistance 3 4 true
effect give @s minecraft:instant_health 1 1 true
function tinp:arena/give_menu
execute if score @s t.sk matches 1.. run function tinp:skill/item
title @s times 5 40 10
title @s title {"text":"부활!","color":"green","bold":true}
title @s subtitle [{"selector":"@a[tag=md.gop]","color":"white"},{"text":"님이 살렸어요 · 아이템을 주우세요","color":"gray"}]
tellraw @a [{"selector":"@a[tag=md.gop]","color":"white"},{"text":" → ","color":"gray"},{"selector":"@s","color":"white"},{"text":" 부활","color":"green"}]
playsound minecraft:item.totem.use player @a ~ ~ ~ 0.8 1.2
""")
    p.fn("mode:sys/grave_get", """
data modify storage mode:tmp gi set value []
$data modify storage mode:tmp gi set from storage mode:data graves[{id:$(id)}].items
$data remove storage mode:data graves[{id:$(id)}]
""")
    p.fn("mode:sys/grave_drop", """
execute unless data storage mode:tmp gi[0] run return 0
data remove storage mode:tmp gi[0].Slot
summon minecraft:item ~ ~0.8 ~ {Tags:["md.gnew","md.gdrop"],PickupDelay:10,Item:{id:"minecraft:stone",count:1}}
data modify entity @e[type=minecraft:item,tag=md.gnew,limit=1] Item set from storage mode:tmp gi[0]
tag @e[tag=md.gnew] remove md.gnew
data remove storage mode:tmp gi[0]
function mode:sys/grave_drop
""")
    p.fn("mode:goal", """
$scoreboard players set #gffa md.tmp $(ffa)
$scoreboard players set #gtdm md.tmp $(tdm)
""")
    _help(p, "mode", "모드 선택", [
        ("/function mode:menu", "모드 고르기 (ESC 화면 · 빠른 메뉴의 '모드 선택' 버튼과 같음, 누구나 /trigger 로 고를 수 있음)"),
        ("개인 데스매치", "죽으면 3초 뒤 무작위 위치에서 부활 · 먼저 25킬 (10분이 지나면 킬이 가장 많은 사람)"),
        ("팀 데스매치", "레드 · 블루 자동 배정 · 3초 뒤 자기 진영에서 부활 · 팀 합계 50킬"),
        ("섬멸전", "팀 매치 · 죽으면 관전 · 한 팀만 남으면 끝"),
        ("결투전", "배틀로얄 · 로비 → 비행선 → Shift로 뛰어내려 겉날개 활강 · 상자 파밍 · 죽으면 관전 · 마지막 1명 (솔로 · 듀오 · 스쿼드, TINP 시스템)"),
        ("하드코어 결투전", "시작 스킬 · 증강 · 스킬 카드 · 생명의 심장 · 무기 강화 · 자기장 방호복이 없는 완전한 클래식 배틀로얄"),
        ("변형 결투전", "무작위 능력 모드(시작 특수 능력) · 스킬 더블 · 증강 · 믹스 모드(증강 + 스킬)"),
        ("듀오 · 스쿼드", "2인 · 3~4인 팀 (사람 수에 맞춰 팀 2~8개) · 같은 팀은 서로 공격 불가 · 마지막 한 팀"),
        ("묘비", "결투전에서 죽으면 그 자리에 묘비 · 우클릭하면 죽은 사람의 아이템이 쏟아짐 · 듀오 · 스쿼드에서 같은 팀이 열면 그 사람이 묘비 자리에서 부활"),
        ("돌파전", "폭파전 · TINP_Bomb 데이터팩 필요 · 레드 공격 · 블루 수비 · 구역 A·B 자동 배치"),
        ("증강 모드 데스매치", "개인 데스매치 + 처치할 때마다 증강 카드 1장 · 증강은 게임이 끝날 때까지 유지"),
        ("슈퍼믹스 모드", "스킬 일반 데스매치(스킬 2칸 · 처치하거나 기다리면 스킬 +1) + 처치할 때마다 증강 카드"),
        ('/function mode:goal {ffa:25,tdm:50}', "목표 킬 수 바꾸기 (개인 · 팀 데스매치)"),
        ("/function mode:rules", "승리 조건 메뉴 (모드 선택 메뉴의 ⚙ 승리 조건과 같음, 누구나 고를 수 있음 · 게임 중에는 못 바꿈)"),
        ('/function mode:goal_skp {kills:15}', "스킬 일반 데스매치 목표 킬"),
        ('/function mode:rounds {wins:3}', "섬멸전: 먼저 3라운드 이기면 우승 (1 = 한 판)"),
        ('/function mode:time {min:10}', "개인·팀 데스매치 · 스킬 일반 데스매치 시간 제한 (분, 0 = 없음) · 끝나면 최다 킬 우승"),
        ("/function mode:stop", "모드 끝내고 자유 모드로"),
    ])


# ====================================================================== settings panels (ESC menu)
def rtp_panel(p):
    _panel(p, "rtp", "랜덤 텔레포트", [
        ("🎲 모두 TINP 맵 무작위 위치", '/function rtp:tp {name:"tinp",who:"@a"}', "aqua"),
        ("🎲 나만 TINP 맵 무작위 위치", '/function rtp:me {name:"tinp"}', "aqua"),
        ("🔁 부활하면 자동 (TINP 맵)", '/function rtp:auto {name:"tinp"}', "green"),
        ("✖ 자동 끄기", "/function rtp:auto_off", "red"),
        ("📍 여기를 맵 arena 로 (60칸)", '/function rtp:here {name:"arena",r:60}', "yellow"),
        ("🎲 모두 arena 무작위", '/function rtp:tp {name:"arena",who:"@a"}', "yellow"),
        ("맵 목록", "/function rtp:list", "white"),
        ("? 명령어 도움말", "/function rtp:help", "gray")])


def zone_panel(p):
    _panel(p, "zone", "구역 텔레포트 · 낙하", [
        ("✈ 비행선 (TINP 맵 위)", '/function zone:bus_tinp {who:"@a"}', "aqua"),
        ("🪂 하늘에서 낙하 (TINP 맵)", '/function zone:drop_tinp {who:"@a"}', "aqua"),
        ("📍 여기를 공격 스폰에 추가", '/function zone:add {name:"atk"}', "red"),
        ("📍 여기를 수비 스폰에 추가", '/function zone:add {name:"def"}', "blue"),
        ("👥 모두 공격 스폰으로", '/function zone:tp {name:"atk",who:"@a"}', "red"),
        ("👥 모두 수비 스폰으로", '/function zone:tp {name:"def",who:"@a"}', "blue"),
        ("지점 보기 (공격)", '/function zone:show {name:"atk"}', "white"),
        ("지점 보기 (수비)", '/function zone:show {name:"def"}', "white"),
        ("✖ 비행 멈춤", "/function zone:bus_stop", "gray"),
        ("? 명령어 도움말", "/function zone:help", "gray")])


def bomb_panel(p):
    _panel(p, "bomb", "폭탄전", [
        ("팀 만들기 (공격·수비)", "/function bomb:make_teams", "white"),
        ("공격팀 들어가기", "/function bomb:join_atk", "red"),
        ("수비팀 들어가기", "/function bomb:join_def", "aqua"),
        ("📍 여기를 구역 A", '/function bomb:site {name:"A",r:5}', "gold"),
        ("📍 여기를 구역 B", '/function bomb:site {name:"B",r:5}', "gold"),
        ("▶ 라운드 시작", "/function bomb:start", "green"),
        ("■ 라운드 중지", "/function bomb:stop", "red"),
        ("사이드바: 승리 수", "/function bomb:show_score", "white"),
        ("구역 모두 지우기", "/function bomb:sites_clear", "gray"),
        ("? 명령어 도움말", "/function bomb:help", "gray")])


def mode_panel(p):
    # the mode pack's own dialog is the ESC entry (written in mode())
    return None


PANELS = {"rtp": rtp_panel, "zone": zone_panel, "bomb": bomb_panel, "mode": mode_panel}


def _m(text, color="green"):
    return "tellraw @s " + J({"text": text, "color": color})


FEEDBACK = {
    "rtp:set": '$tellraw @s {"text":"맵 $(name) 저장: 가운데 $(x) $(z) · 반지름 $(r) · 높이 $(top) 아래","color":"green"}',
    "rtp:here": '$tellraw @s {"text":"맵 $(name) 저장: 여기를 가운데로 반지름 $(r)","color":"green"}',
    "rtp:remove": '$tellraw @s {"text":"맵 $(name) 지움","color":"yellow"}',
    "rtp:gap": '$tellraw @s {"text":"서로 최소 $(blocks)칸 떨어뜨려요","color":"green"}',
    "rtp:auto": '$tellraw @s {"text":"부활하면 자동으로 $(name) 맵 무작위 위치","color":"green"}',
    "rtp:auto_off": _m("자동 텔레포트 끔", "yellow"),
    "zone:add": '$tellraw @s [{"text":"구역 $(name)에 지점 추가 · 지금 ","color":"green"},{"score":{"name":"#n","objective":"zn.tmp"},"color":"white"},{"text":"개","color":"green"}]',
    "zone:undo": '$tellraw @s {"text":"구역 $(name)의 마지막 지점을 지웠어요","color":"yellow"}',
    "zone:clear": '$tellraw @s {"text":"구역 $(name)을 지웠어요","color":"yellow"}',
    "zone:bus_stop": _m("비행선을 멈췄어요", "yellow"),
    "bomb:make_teams": _m("팀 atk(공격) · def(수비)를 만들었어요 · bomb:join_atk / bomb:join_def"),
    "bomb:teams": '$tellraw @s {"text":"공격 = 팀 $(atk) · 수비 = 팀 $(def)","color":"green"}',
    "bomb:time": '$tellraw @s {"text":"라운드 $(round)초 · 폭발 $(fuse)초 · 설치 $(plant)초 · 해체 $(defuse)초","color":"green"}',
    "bomb:power": '$tellraw @s {"text":"폭발: $(kill)칸 안 즉사 · $(hurt)칸 안 피해","color":"green"}',
    "bomb:on_win": _m("승리 명령을 저장했어요"),
    "bomb:elim": '$tellraw @s {"text":"전멸 승리: $(on)","color":"green"}',
    "bomb:site": '$tellraw @s {"text":"설치 구역 $(name) (반지름 $(r)칸)","color":"green"}',
    "bomb:site_remove": '$tellraw @s {"text":"설치 구역 $(name) 지움","color":"yellow"}',
    "bomb:sites_clear": _m("설치 구역을 모두 지웠어요", "yellow"),
    "bomb:reset_score": _m("승리 수를 0으로", "yellow"),
    "bomb:stop": _m("라운드 중지", "yellow"),
    "mode:goal": '$tellraw @s {"text":"목표: 개인 $(ffa)킬 · 팀 $(tdm)킬","color":"green"}',
    "mode:goal_skp": '$tellraw @s {"text":"스킬 일반 데스매치 목표: $(kills)킬","color":"green"}',
    "mode:rounds": '$tellraw @s {"text":"섬멸전: 먼저 $(wins)승","color":"green"}',
    "mode:time": '$tellraw @s {"text":"시간 제한: $(min)분 (0 = 없음)","color":"green"}',
}


# ====================================================================== tmap: map select (no teleport) + random spot per map
METAS = []      # filled by extra.build from build.py (There Is No Player map list)
PACKS["tmap"] = ("TINP_MapSelect_datapack.zip", "TINP 맵 선택 · 맵별 랜덤 이동", "/function tmap:help")
KIND_KO = {"m": "중형", "q": "소형", "l": "대형", "b": "초대형 배틀로얄"}
KIND_RAND = {"m": 1, "q": 2, "b": 3}


def tmap(p):
    _base(p, "tmap", *PACKS["tmap"][1:])
    p.json("data/tmap/tags/block/hollow.json", {"values": ["minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:light"]})
    p.fn("tmap:sys/load", """
scoreboard objectives add tmap.tmp dummy
scoreboard objectives add tmap.act trigger
scoreboard players set #2 tmap.tmp 2
""")
    p.fn("tmap:sys/tick", """
scoreboard players enable @a tmap.act
execute as @a[scores={tmap.act=1..}] run function tmap:sys/act
""")
    notinp = 'tellraw @s {"text":"There Is No Player 데이터팩이 필요해요","color":"red"}'
    # ---- select: build the map, nobody is teleported
    p.fn("tmap:pick", f"""
execute unless data storage tinp:map cur run return run {notinp}
$scoreboard players set #k tmap.tmp $(k)
execute unless score #k tmap.tmp matches 1..{len(METAS)} run return run tellraw @s {{"text":"맵 번호는 1..{len(METAS)} · /function tmap:list","color":"red"}}
{"".join(f'execute if score #k tmap.tmp matches {i + 1} run return run tellraw @s {{"text":"전략용 중형 맵은 돌파전 · 스킬 돌파전 · 섬멸전에서만 써요","color":"red"}}' + chr(10) for i, m in enumerate(METAS) if m.get("tac"))}scoreboard players operation #map t.sys = #k tmap.tmp
function tmap:sys/go
""")
    p.fn("tmap:random", f"""
execute unless data storage tinp:map cur run return run {notinp}
$data modify storage tmap:tmp q set value {{kind:"$(kind)"}}
scoreboard players set #maprand t.sys 0
execute if data storage tmap:tmp q{{kind:"m"}} run scoreboard players set #maprand t.sys 1
execute if data storage tmap:tmp q{{kind:"q"}} run scoreboard players set #maprand t.sys 2
execute if data storage tmap:tmp q{{kind:"b"}} run scoreboard players set #maprand t.sys 3
execute if data storage tmap:tmp q{{kind:"l"}} run scoreboard players set #maprand t.sys 4
execute if score #maprand t.sys matches 0 run return run tellraw @s {{"text":"kind 는 q(소형) · m(중형) · l(대형) · b(초대형 배틀로얄)","color":"red"}}
function tinp:map/random
scoreboard players set #maprand t.sys 0
function tmap:sys/go
""")
    p.fn("tmap:sys/go", """
scoreboard players set #notp t.sys 1
function tinp:arena/go
function tmap:sys/say
""")
    say = []
    for i, m in enumerate(METAS):
        k = i + 1
        say.append(f'execute if score #map t.sys matches {k} run tellraw @a [{{"text":"🗺 맵 선택: ","color":"aqua"}},'
                   f'{{"text":"{k}. {m["ko"]}","color":"yellow","bold":true}},{{"text":" ({KIND_KO[m.get("kind", "m")]}) · 짓는 중, 텔레포트 없음","color":"gray"}}]')
    p.fn("tmap:sys/say", "\n".join(say))
    p.fn("tmap:list", "\n".join(
        "tellraw @s " + J([{"text": f"{KIND_KO[kd]}: ", "color": "aqua", "bold": True},
                           {"text": " · ".join(f"{i + 1} {m['ko']}" for i, m in enumerate(METAS) if m.get("kind", "m") == kd and not m.get("tac")), "color": "white"}])
        for kd in ("m", "q", "b")))
    p.fn("tmap:current", """
execute unless data storage tinp:map cur run return run tellraw @s {"text":"맵이 없어요","color":"red"}
tellraw @s [{"text":"지금 맵 번호: ","color":"aqua"},{"nbt":"cur.k","storage":"tinp:map","color":"yellow"},{"text":"  가운데 ","color":"gray"},{"nbt":"cur.cx","storage":"tinp:map","color":"white"},{"text":" ","color":"gray"},{"nbt":"cur.cz","storage":"tinp:map","color":"white"},{"text":"  크기 ","color":"gray"},{"nbt":"cur.size","storage":"tinp:map","color":"white"}]
""")
    # ---- random spot on the current map (each map uses its own spawn points / own area)
    p.fn("tmap:tp", f"""
execute unless data storage tinp:map cur run return run {notinp}
function tinp:map/pool {{l:"ffa"}}
$execute as $(who) run function tinp:map/tp_pool
""")
    p.fn("tmap:me", f"""
execute unless data storage tinp:map cur run return run {notinp}
function tinp:map/tp {{l:"ffa"}}
""")
    p.fn("tmap:team", f"""
execute unless data storage tinp:map cur run return run {notinp}
$data modify storage tmap:tmp t set value {{l:"$(side)"}}
execute unless data storage tmap:tmp t{{l:"t"}} unless data storage tmap:tmp t{{l:"ct"}} run return run tellraw @s {{"text":"side 는 t(공격) 또는 ct(수비)","color":"red"}}
$execute store result score #n tmap.tmp run data get storage tinp:map cur.n$(side)
execute if score #n tmap.tmp matches ..-1 run data modify storage tmap:tmp t.l set value "ffa"
execute unless data storage tinp:map cur.nt run data modify storage tmap:tmp t.l set value "ffa"
function tinp:map/pool with storage tmap:tmp t
$execute as $(who) run function tinp:map/tp_pool
""")
    # spread = every player on a different spawn point of the map (points are reused only when all are taken)
    p.fn("tmap:spread", f"""
execute unless data storage tinp:map cur run return run {notinp}
function tinp:map/pool {{l:"ffa"}}
$execute as $(who) run function tinp:map/tp_pool
""")
    # ---- dialogs (trigger tmap.act: 1..99 pick map k, 101..103 random kind, 110.. random spot)
    def b(label, val, color="white", w=150):
        return {"label": {"text": label, "color": color}, "width": w,
                "action": {"type": "minecraft:run_command", "command": f"/trigger tmap.act set {val}"}}

    def dlg(title, body, acts, cols=3):
        return {"type": "minecraft:multi_action", "title": {"text": title, "color": "aqua", "bold": True},
                "external_title": {"text": title},
                "body": [{"type": "minecraft:plain_message", "width": 320, "contents": {"text": body, "color": "gray"}}],
                "columns": cols, "pause": False, "after_action": "close", "can_close_with_escape": True, "actions": acts,
                "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}}
    main = [b("🗺 중형 맵 고르기", 201, "yellow"), b("🗺 소형 맵 고르기", 202, "yellow"), b("🗺 배틀로얄 맵 고르기", 203, "yellow"),
            b("🎲 중형 무작위", 101, "gold"), b("🎲 소형 무작위", 102, "gold"), b("🎲 배틀로얄 무작위", 103, "gold"),
            b("📍 나만 이 맵 무작위 위치", 110, "aqua"), b("📍 모두 이 맵 무작위 위치", 111, "aqua"), b("📍 모두 흩어 놓기", 112, "aqua")]
    p.json("data/tmap/dialog/panel.json", dlg("맵 선택 · 랜덤 이동", "맵 선택은 맵만 새로 짓고 아무도 텔레포트하지 않아요", main))
    for kd, v in (("m", 201), ("q", 202), ("b", 203)):
        acts = [b(f"{i + 1}. {m['ko']}", i + 1, "white") for i, m in enumerate(METAS) if m.get("kind", "m") == kd and not m.get("tac")]
        acts.append(b(f"🎲 무작위", 100 + KIND_RAND[kd], "gold"))
        p.json(f"data/tmap/dialog/k{kd}.json", dlg(f"{KIND_KO[kd]} 맵", "고르면 그 맵을 짓기만 해요 (텔레포트 없음)", acts))
    p.json("data/minecraft/tags/dialog/pause_screen_additions.json", {"values": ["tmap:panel"]})
    p.fn("tmap:menu", "dialog show @s tmap:panel")
    p.fn("tmap:sys/act", f"""
scoreboard players operation #a tmap.tmp = @s tmap.act
scoreboard players set @s tmap.act 0
execute if score #a tmap.tmp matches 201 run return run dialog show @s tmap:km
execute if score #a tmap.tmp matches 202 run return run dialog show @s tmap:kq
execute if score #a tmap.tmp matches 203 run return run dialog show @s tmap:kb
execute if score #a tmap.tmp matches 101 run return run function tmap:random {{kind:"m"}}
execute if score #a tmap.tmp matches 102 run return run function tmap:random {{kind:"q"}}
execute if score #a tmap.tmp matches 103 run return run function tmap:random {{kind:"b"}}
execute if score #a tmap.tmp matches 110 run return run function tmap:me
execute if score #a tmap.tmp matches 111 run return run function tmap:tp {{who:"@a[gamemode=!spectator]"}}
execute if score #a tmap.tmp matches 112 run return run function tmap:spread {{who:"@a[gamemode=!spectator]"}}
execute if score #a tmap.tmp matches 1..{len(METAS)} store result storage tmap:tmp pk.k int 1 run scoreboard players get #a tmap.tmp
execute if score #a tmap.tmp matches 1..{len(METAS)} run function tmap:pick with storage tmap:tmp pk
""")
    _help(p, "tmap", "맵 선택 · 맵별 랜덤 이동", [
        ("/function tmap:menu", "버튼으로 고르기 (ESC 화면 · 빠른 메뉴에도 있음, 누구나 쓸 수 있음)"),
        ("/function tmap:pick {k:3}", "3번 맵을 지음 · 텔레포트 없음 (번호: tmap:list)"),
        ('/function tmap:random {kind:"q"}', "종류 안에서 무작위 맵 (m 중형 · q 소형 · b 배틀로얄) · 텔레포트 없음"),
        ('/function tmap:tp {who:"@a"}', "지금 맵의 스폰 지점 중 무작위로 (맵마다 지점이 다름, 모두 맵 안 바닥) · tmap:me 는 나만"),
        ('/function tmap:team {who:"@a[team=red]",side:"t"}', "공격(t) · 수비(ct) 스폰 지점 중 무작위 (없는 맵은 일반 스폰)"),
        ('/function tmap:spread {who:"@a"}', "모두 서로 다른 스폰 지점으로 흩어 놓기"),
        ("/function tmap:current", "지금 맵 번호 · 가운데 · 크기"),
    ])


PANELS["tmap"] = lambda p: None
FEEDBACK["tmap:spread"] = _m("지금 맵에 흩어 놓았어요")
FEEDBACK["tmap:tp"] = _m("지금 맵의 무작위 스폰 지점으로 보냈어요")
FEEDBACK["tmap:team"] = '$tellraw @s {"text":"$(side) 스폰 지점으로 보냈어요","color":"green"}'
