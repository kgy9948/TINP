"""Defense pack VS 언데드 (TINP_Defense_datapack, needs There Is No Player). Added 2026-12-15 (user request: a co-op mode
like IRONSIGHT's PvE mode).

Everyone together against undead waves on a random medium (kind 1) or small (kind 2) map, at night.
- df:start {kind}: stops other games, builds the map (tinp:arena/go, #maprand), then round 1.
- A round: an intermission (#gap seconds, the shop opens) and a wave. Monsters come from the map's spawn points
  12..48 blocks from a living player, one every 10 ticks while fewer than #cap are alive. Round r: 6 + 3r + 2r x
  (players - 1) monsters (at most 150), HP 16 + 4r, attack 3 + r/2, resistance I from round 4, II from 8, III from 12;
  a boss zombie every 5 rounds. Types grow with the round (zombie, husk, skeleton, zombie villager, drowned, stray,
  bogged, wither skeleton, zoglin); skeletons get swords (TINP removes every arrow).
- Money (df.money, sidebar): 500 at the start, 50 + 5r per kill (totalKillCount df.kc), 100 x r for a cleared round.
  Shop (df:shop, TINP menu "🛒 VS 언데드 상점", trigger df.buy): weapons, skills, ammo, heal, supplies, throwables.
- Death: spectator + a grave where you died. A living player holds right-click on the grave for 2.5 s and pays
  200 + 50r to bring you back there with half health. Clearing a round brings every dead player back.
- Everyone dead: lost. Clearing round #maxr (default 20): won. Then everyone goes to the lobby (mode pack).
States #st df.tmp: 0 off, 1 building the map, 2 intermission, 3 wave, 4 ended.
"""
import json

from extra import _base, _help, _panel, mode_desc, desc_prep
from weapons import WEAPONS, TOOLS, CLASS_ORDER, CLASS_KO

PACKS = {"df": ("TINP_Defense_datapack.zip", "TINP VS 언데드", "/function df:help")}
# monster types by round: random 1..min(len, 4 + round)
MOBS = [("zombie", ""), ("husk", ""), ("skeleton", "sword"), ("zombie_villager", ""), ("drowned", "hand"),
        ("stray", "sword"), ("bogged", "sword"), ("wither_skeleton", "sword"), ("zoglin", "")]
CAP = 30


def wprice(w):
    return max(100, int(round(w.price / 4 / 50)) * 50)


# shop goods besides weapons and skills: code (df.buy), label, price, command
GOODS = [(30, "🔋 탄약 가득", 200, "function tinp:give/refill_all"),
         (31, "❤ 체력 회복", 150, "effect give @s minecraft:instant_health 1 1 true"),
         (32, "✚ 구급 상자", 300, "function tinp:give/s194"),
         (33, "🛡 방탄복", 500, "function tinp:give/s188"),
         (34, "⛑ 헬멧", 300, "function tinp:give/s192"),
         (35, "❤ 생명의 심장", 800, "function tinp:give/s193")]
GOODS += [(40 + i, f"💣 {ko}", max(50, int(round(price / 4 / 50)) * 50), f"function tinp:give/t{tid}")
          for i, (tid, key, ko, en, price, mx) in enumerate(TOOLS)]
SKILL_PRICE, RAND_SKILL_PRICE = 1200, 800


def _btn(label, code, color="white", tip=None, w=150):
    d = {"label": {"text": label, "color": color}, "width": w,
         "action": {"type": "minecraft:run_command", "command": f"/trigger df.buy set {code}"}}
    if tip:
        d["tooltip"] = {"text": tip}
    return d


def _dialog(title, body, acts, cols=2, back=3):
    return {"type": "minecraft:multi_action", "title": {"text": title, "color": "gold", "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 320, "contents": body}],
            "columns": cols, "pause": False, "after_action": "close", "can_close_with_escape": True, "actions": acts,
            "exit_action": {"label": {"text": "← 상점", "color": "gray"}, "width": 200,
                            "action": {"type": "minecraft:run_command", "command": f"/trigger df.buy set {back}"}}}


def df(p):
    import dp_skills
    _base(p, "df", *PACKS["df"][1:])
    p.fn("df:sys/load", """
scoreboard objectives add df.tmp dummy
scoreboard objectives add df.money dummy {"text":"💰 자금","color":"gold","bold":true}
scoreboard objectives add df.kc totalKillCount
scoreboard objectives add df.dc deathCount
scoreboard objectives add df.buy trigger
scoreboard objectives add df.gp dummy
scoreboard objectives add df.gid dummy
scoreboard objectives add df.far dummy
scoreboard objectives add md.tmp dummy
scoreboard objectives add inf.tmp dummy
scoreboard objectives add cq.tmp dummy
scoreboard objectives add t.pid dummy
scoreboard objectives add t.team dummy
scoreboard objectives add t.prot dummy
scoreboard players set #2 df.tmp 2
scoreboard players set #3 df.tmp 3
scoreboard players set #4 df.tmp 4
scoreboard players set #5 df.tmp 5
scoreboard players set #8 df.tmp 8
scoreboard players set #10 df.tmp 10
scoreboard players set #20 df.tmp 20
scoreboard players set #50 df.tmp 50
scoreboard players set #100 df.tmp 100
team add df_team {"text":"VS 언데드","color":"gold"}
team modify df_team color gold
team modify df_team friendlyFire false
execute unless score #init df.tmp matches 1 run function df:sys/first
# 2026-12-16: normal games have 50 waves (#maxn = the setting, #maxr = this game's count)
execute unless score #maxn df.tmp matches 1.. run scoreboard players set #maxn df.tmp 50
""")
    p.fn("df:sys/first", """
scoreboard players set #init df.tmp 1
scoreboard players set #st df.tmp 0
scoreboard players set #maxn df.tmp 50
scoreboard players set #gap df.tmp 15
scoreboard players set #start df.tmp 500
""")
    p.fn("df:sys/call", "$function $(f)")
    p.fn("df:sys/ping", "return 1")
    p.fn("df:sys/tick", """
scoreboard players add #clk df.tmp 1
scoreboard players operation #c20 df.tmp = #clk df.tmp
scoreboard players operation #c20 df.tmp %= #20 df.tmp
scoreboard players operation #c10 df.tmp = #clk df.tmp
scoreboard players operation #c10 df.tmp %= #10 df.tmp
execute if score #st df.tmp matches 1 run function df:sys/t_build
execute if score #st df.tmp matches 2..3 run function df:sys/t_run
# left-over monsters / graves (chunks that were not loaded when the game stopped)
execute if score #st df.tmp matches 0 if score #c20 df.tmp matches 0 run kill @e[tag=df.e]
""")

    # ------------------------------------------------------------ start / map
    # 2026-12-16 (user request): VS 언데드 (50 waves) / 언데드 하드코어 (100 waves, monsters x1.5 HP and attack,
    # resistance one step earlier) - #xt df.tmp 0 / 1
    p.fn("df:start", "scoreboard players set #xt df.tmp 0\n$function df:sys/begin {kind:$(kind)}")
    p.fn("df:start_ex", "scoreboard players set #xt df.tmp 1\n$function df:sys/begin {kind:$(kind)}")
    p.fn("df:sys/begin", """
execute unless data storage tinp:map cur run return run tellraw @s {"text":"There Is No Player 데이터팩이 필요해요","color":"red"}
scoreboard players set #in df.tmp 0
$scoreboard players set #in df.tmp $(kind)
execute unless score #in df.tmp matches 1..2 run return run tellraw @s {"text":"kind는 1(중형 맵) 또는 2(소형 맵)이에요","color":"red"}
scoreboard players operation #kind df.tmp = #in df.tmp
function df:sys/call {f:"mode:sys/reset_all"}
function df:sys/call {f:"bomb:stop"}
execute if score #st inf.tmp matches 1..4 run function df:sys/call {f:"inf:sys/halt"}
execute if score #st cq.tmp matches 1..3 run function df:sys/call {f:"cq:sys/halt"}
function df:sys/halt
function df:sys/flags_on
function df:sys/call {f:"mode:lobby"}
scoreboard players set #st df.tmp 1
scoreboard players operation #maxr df.tmp = #maxn df.tmp
execute if score #xt df.tmp matches 1 run scoreboard players set #maxr df.tmp 100
scoreboard players operation #maprand t.sys = #kind df.tmp
function tinp:arena/go
scoreboard players set #maprand t.sys 0
title @a times 5 60 10
execute unless score #xt df.tmp matches 1 run title @a title {"text":"🛡 VS 언데드","color":"gold","bold":true}
execute if score #xt df.tmp matches 1 run title @a title {"text":"☠ 언데드 하드코어","color":"dark_red","bold":true}
title @a subtitle {"text":"맵을 짓는 중 · 잠시 기다려 주세요","color":"gray"}
""")
    # TINP: the pack gives the gear (#kitmode 4), skills only from the shop (no free skill, no cards)
    p.fn("df:sys/flags_on", """
scoreboard players set #skfix t.sys 1
scoreboard players set #skon t.sys 1
scoreboard players set #dblc t.sys 1
scoreboard players set #sklock t.sys 0
scoreboard players set #kitmode t.sys 4
scoreboard players set #skpvp t.sys 0
scoreboard players set #augon t.sys 0
scoreboard players set #augkill t.sys 0
scoreboard players set #brcl t.sys 0
function tinp:skill/double {on:0}
""")
    p.fn("df:sys/t_build", """
execute if score #pend t.sys matches 1 run return 0
execute unless score #mapready t.sys matches 1 run return 0
function df:sys/go
""")
    # mode description in chat (2026-12-15 user request)
    mode_desc(p, "df:sys/desc_m", "VS 언데드", None, ("승리 조건", "끝까지 생존"), ["몬스터로부터 생존하세요. 끝까지 달려가세요."])
    p.fn("df:sys/desc", desc_prep("df:tmp") + "\nfunction df:sys/desc_m with storage df:tmp ds")
    p.fn("df:sys/go", """
function df:sys/desc
execute if score #xt df.tmp matches 1 run tellraw @a {"text":"☠ 익스트림 · 100 웨이브 · 몬스터 체력 · 공격력 ×1.5 · 저항이 더 빨리 붙어요","color":"dark_red","bold":true}
scoreboard players set #st df.tmp 2
function df:sys/flags_on
kill @e[tag=df.e]
scoreboard players set #round df.tmp 0
# monsters need a difficulty above peaceful (put back when the game stops)
execute store result score #d df.tmp run difficulty
scoreboard players set #dpeace df.tmp 0
execute if score #d df.tmp matches 0 run scoreboard players set #dpeace df.tmp 1
execute if score #d df.tmp matches 0 run difficulty normal
time set 18000
weather clear
function tinp:arena/new_game
execute as @a run function df:sys/join
bossbar remove df:bar
bossbar add df:bar {"text":"VS 언데드"}
bossbar set df:bar color red
bossbar set df:bar players @a
scoreboard objectives setdisplay sidebar df.money
tellraw @a {"text":"🛡 VS 언데드 · 밤에 몰려오는 언데드를 함께 막아내세요 · 처치하면 💰 · 상점은 메뉴 → 🎮 게임 내 메뉴 → 🛒 VS 언데드 상점 · 쓰러진 팀원의 묘비를 우클릭으로 꾹 누르면 부활","color":"gold"}
function df:sys/next_round
""")
    p.fn("df:sys/join", """
tag @s add df.in
tag @s remove df.dead
team join df_team @s
scoreboard players set @s t.team 1
scoreboard players operation @s df.money = #start df.tmp
scoreboard players set @s df.kc 0
scoreboard players set @s df.dc 0
scoreboard players enable @s df.buy
function df:sys/spawn
function df:sys/kit
""")
    p.fn("df:sys/spawn", """
tag @s remove md.lobby
tag @s remove md.inr
tag @s remove df.dead
tag @s remove t.rsp
gamemode adventure @s
function tinp:arena/spawn
scoreboard players set @s t.prot 40
""")
    p.fn("df:sys/kit", """
clear @s
function tinp:give/w73
function tinp:give/w1
function tinp:arena/give_menu
function tinp:give/refill_all
""")
    p.fn("df:sys/late", """
function df:sys/join
tellraw @a [{"selector":"@s"},{"text":" 님이 VS 언데드에 들어왔어요","color":"gray"}]
""")

    # ------------------------------------------------------------ rounds
    p.fn("df:sys/next_round", f"""
scoreboard players add #round df.tmp 1
execute if score #round df.tmp > #maxr df.tmp run return run function df:sys/win
# monsters: 6 + 3r + 2r(players - 1), at most 150
execute store result score #np df.tmp if entity @a[tag=df.in]
scoreboard players operation #left df.tmp = #round df.tmp
scoreboard players operation #left df.tmp *= #3 df.tmp
scoreboard players add #left df.tmp 6
scoreboard players operation #x df.tmp = #np df.tmp
scoreboard players remove #x df.tmp 1
scoreboard players operation #x df.tmp *= #round df.tmp
scoreboard players operation #x df.tmp *= #2 df.tmp
scoreboard players operation #left df.tmp += #x df.tmp
execute if score #left df.tmp matches 151.. run scoreboard players set #left df.tmp 150
scoreboard players operation #total df.tmp = #left df.tmp
# stats: HP 16 + 4r, attack 3 + r/2, resistance from round 4 / 8 / 12
scoreboard players operation #hp df.tmp = #round df.tmp
scoreboard players operation #hp df.tmp *= #4 df.tmp
scoreboard players add #hp df.tmp 16
scoreboard players operation #ad df.tmp = #round df.tmp
scoreboard players operation #ad df.tmp /= #2 df.tmp
scoreboard players add #ad df.tmp 3
execute if score #xt df.tmp matches 1 run scoreboard players operation #hp df.tmp *= #3 df.tmp
execute if score #xt df.tmp matches 1 run scoreboard players operation #hp df.tmp /= #2 df.tmp
execute if score #xt df.tmp matches 1 run scoreboard players operation #ad df.tmp *= #3 df.tmp
execute if score #xt df.tmp matches 1 run scoreboard players operation #ad df.tmp /= #2 df.tmp
scoreboard players operation #res df.tmp = #round df.tmp
scoreboard players operation #res df.tmp /= #4 df.tmp
scoreboard players remove #res df.tmp 1
execute if score #xt df.tmp matches 1 run scoreboard players add #res df.tmp 1
execute if score #res df.tmp matches 3.. run scoreboard players set #res df.tmp 2
execute store result storage df:tmp st.hp int 1 run scoreboard players get #hp df.tmp
execute store result storage df:tmp st.ad int 1 run scoreboard players get #ad df.tmp
execute store result storage df:tmp st.res int 1 run scoreboard players get #res df.tmp
execute if score #res df.tmp matches ..-1 run data modify storage df:tmp st.res set value 0
scoreboard players operation #bhp df.tmp = #hp df.tmp
scoreboard players operation #bhp df.tmp *= #8 df.tmp
execute store result storage df:tmp st.bhp int 1 run scoreboard players get #bhp df.tmp
scoreboard players operation #bad df.tmp = #ad df.tmp
scoreboard players operation #bad df.tmp *= #2 df.tmp
execute store result storage df:tmp st.bad int 1 run scoreboard players get #bad df.tmp
# money per kill 50 + 5r, revive cost 200 + 50r, types 1..min({len(MOBS)}, 4 + r)
scoreboard players operation #rw df.tmp = #round df.tmp
scoreboard players operation #rw df.tmp *= #5 df.tmp
scoreboard players add #rw df.tmp 50
scoreboard players operation #rc df.tmp = #round df.tmp
scoreboard players operation #rc df.tmp *= #50 df.tmp
scoreboard players add #rc df.tmp 200
scoreboard players operation #mx df.tmp = #round df.tmp
scoreboard players add #mx df.tmp 4
execute if score #mx df.tmp matches {len(MOBS) + 1}.. run scoreboard players set #mx df.tmp {len(MOBS)}
execute store result storage df:tmp mr.hi int 1 run scoreboard players get #mx df.tmp
scoreboard players operation #boss df.tmp = #round df.tmp
scoreboard players operation #boss df.tmp %= #5 df.tmp
# intermission
scoreboard players operation #gt df.tmp = #gap df.tmp
scoreboard players operation #gt df.tmp *= #20 df.tmp
scoreboard players set #st df.tmp 2
execute as @a[tag=df.dead] run function df:sys/revive_round
kill @e[tag=df.ge]
title @a times 5 50 10
title @a title [{{"text":"🌙 라운드 ","color":"gold","bold":true}},{{"score":{{"name":"#round","objective":"df.tmp"}},"color":"yellow","bold":true}}]
title @a subtitle [{{"score":{{"name":"#gap","objective":"df.tmp"}},"color":"white"}},{{"text":"초 뒤 몬스터가 몰려와요 · 상점이 열렸어요","color":"gray"}}]
execute if score #boss df.tmp matches 0 run tellraw @a {{"text":"☠ 이번 라운드에는 보스가 나와요","color":"dark_red","bold":true}}
execute as @a[tag=df.in] run function df:shop
""")
    p.fn("df:sys/t_run", """
execute as @a[tag=df.in,scores={df.dc=1..}] run function df:sys/died
execute as @a[tag=df.in,scores={df.kc=1..}] run function df:sys/earn
execute as @a[scores={df.buy=1..}] run function df:sys/buy
execute as @a[tag=!df.in] run function df:sys/late
execute as @a[tag=df.in,tag=md.lobby,tag=!df.dead] run function df:sys/spawn
execute as @e[type=minecraft:interaction,tag=df.g] at @s run function df:sys/g_tick
execute if score #st df.tmp matches 2 run function df:sys/t_gap
execute if score #st df.tmp matches 3 run function df:sys/t_wave
execute if score #c20 df.tmp matches 0 run function df:sys/second
""")
    p.fn("df:sys/t_gap", """
scoreboard players remove #gt df.tmp 1
execute if score #gt df.tmp matches ..0 run function df:sys/wave_go
""")
    p.fn("df:sys/wave_go", """
scoreboard players set #st df.tmp 3
title @a times 5 40 10
title @a title [{"text":"⚔ 라운드 ","color":"red","bold":true},{"score":{"name":"#round","objective":"df.tmp"},"color":"yellow","bold":true}]
title @a subtitle [{"text":"몬스터 ","color":"gray"},{"score":{"name":"#total","objective":"df.tmp"},"color":"white"},{"text":"마리가 몰려와요","color":"gray"}]
execute as @a at @s run playsound minecraft:event.raid.horn master @s ~ ~ ~ 0.8 1
execute if score #boss df.tmp matches 0 at @r[tag=df.in,tag=!df.dead] run function df:sys/boss
""")
    p.fn("df:sys/t_wave", f"""
execute store result score #alive df.tmp if entity @e[tag=df.m]
execute if score #c10 df.tmp matches 0 if score #left df.tmp matches 1.. if score #alive df.tmp matches ..{CAP - 1} at @r[tag=df.in,tag=!df.dead] run function df:sys/spawn_one
execute if score #np df.tmp matches 3.. if score #c10 df.tmp matches 5 if score #left df.tmp matches 1.. if score #alive df.tmp matches ..{CAP - 1} at @r[tag=df.in,tag=!df.dead] run function df:sys/spawn_one
execute if score #left df.tmp matches ..0 if score #alive df.tmp matches 0 run function df:sys/cleared
""")
    p.fn("df:sys/cleared", """
scoreboard players operation #bonus df.tmp = #round df.tmp
scoreboard players operation #bonus df.tmp *= #100 df.tmp
scoreboard players operation @a[tag=df.in] df.money += #bonus df.tmp
tellraw @a [{"text":"✔ 라운드 ","color":"green","bold":true},{"score":{"name":"#round","objective":"df.tmp"},"color":"yellow"},{"text":" 클리어 · 보너스 💰 ","color":"green"},{"score":{"name":"#bonus","objective":"df.tmp"},"color":"gold"}]
execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.7 1.2
function df:sys/next_round
""")

    # ------------------------------------------------------------ monsters
    # a spot from the map's spawn points with a living player 12..48 blocks away (8 tries)
    p.fn("df:sys/spawn_one", """
summon minecraft:marker ~ ~ ~ {Tags:["df.sp","df.e"]}
execute as @e[type=minecraft:marker,tag=df.sp,limit=1] run function df:sys/spot
execute as @e[type=minecraft:marker,tag=df.sp,limit=1] at @s run function df:sys/mob
kill @e[type=minecraft:marker,tag=df.sp]
scoreboard players remove #left df.tmp 1
""")
    p.fn("df:sys/spot", """
scoreboard players set #try df.tmp 0
function df:sys/spot_try
""")
    p.fn("df:sys/spot_try", """
scoreboard players add #try df.tmp 1
function tinp:map/tp {l:"ffa"}
execute if score #try df.tmp matches 8.. run return 0
execute at @s if entity @a[tag=df.in,tag=!df.dead,distance=..12] run return run function df:sys/spot_try
execute at @s unless entity @a[tag=df.in,tag=!df.dead,distance=..48] run return run function df:sys/spot_try
""")
    mob_lines = ["execute store result score #t df.tmp run function df:sys/rand with storage df:tmp mr"]
    for i, (m, eq) in enumerate(MOBS):
        mob_lines.append(f'execute if score #t df.tmp matches {i + 1} run summon minecraft:{m} ~ ~ ~ {{Tags:["df.m","df.e","df.new"],PersistenceRequired:1b,CanPickUpLoot:0b,DeathLootTable:"minecraft:empty",IsBaby:0b}}')
        if eq == "sword":
            mob_lines.append(f"execute if score #t df.tmp matches {i + 1} run item replace entity @e[tag=df.new] weapon.mainhand with minecraft:stone_sword")
        if eq == "hand":
            mob_lines.append(f"execute if score #t df.tmp matches {i + 1} run item replace entity @e[tag=df.new] weapon.mainhand with minecraft:air")
    mob_lines += ["execute as @e[tag=df.new] run function df:sys/stat with storage df:tmp st",
                  "particle minecraft:soul ~ ~1 ~ 0.3 0.6 0.3 0.02 10 normal @a"]
    p.fn("df:sys/mob", "\n".join(mob_lines))
    p.fn("df:sys/rand", "$return run random value 1..$(hi)")
    p.fn("df:sys/stat", """
$attribute @s minecraft:max_health base set $(hp)
$data modify entity @s Health set value $(hp)f
$attribute @s minecraft:attack_damage base set $(ad)
attribute @s minecraft:follow_range base set 64
$execute if score #res df.tmp matches 0.. run effect give @s minecraft:resistance infinite $(res) true
tag @s remove df.new
""")
    p.fn("df:sys/boss", """
function df:sys/spot_boss
""")
    p.fn("df:sys/spot_boss", """
summon minecraft:marker ~ ~ ~ {Tags:["df.sp","df.e"]}
execute as @e[type=minecraft:marker,tag=df.sp,limit=1] run function df:sys/spot
execute as @e[type=minecraft:marker,tag=df.sp,limit=1] at @s run summon minecraft:zombie ~ ~ ~ {Tags:["df.m","df.e","df.boss","df.new"],PersistenceRequired:1b,CanPickUpLoot:0b,DeathLootTable:"minecraft:empty",IsBaby:0b,CustomName:{text:"☠ 보스 좀비",color:"dark_red",bold:true},CustomNameVisible:1b}
kill @e[type=minecraft:marker,tag=df.sp]
execute as @e[tag=df.new,tag=df.boss] run function df:sys/boss_stat with storage df:tmp st
tellraw @a {"text":"☠ 보스 좀비가 나타났어요!","color":"dark_red","bold":true}
execute as @a at @s run playsound minecraft:entity.wither.spawn hostile @s ~ ~ ~ 0.6 1.2
""")
    p.fn("df:sys/boss_stat", """
$attribute @s minecraft:max_health base set $(bhp)
$data modify entity @s Health set value $(bhp)f
$attribute @s minecraft:attack_damage base set $(bad)
attribute @s minecraft:follow_range base set 64
attribute @s minecraft:scale base set 1.8
attribute @s minecraft:knockback_resistance base set 1
effect give @s minecraft:glowing infinite 0 true
$execute if score #res df.tmp matches 0.. run effect give @s minecraft:resistance infinite $(res) true
tag @s remove df.new
""")
    # every second, per monster: fell out of the map -> gone; far from everyone for 15 s -> moved near the players
    p.fn("df:sys/m_sec", """
execute if entity @s[y=-64,dy=110] run return run kill @s
execute if entity @a[tag=df.in,tag=!df.dead,distance=..40] run return run scoreboard players set @s df.far 0
scoreboard players add @s df.far 1
execute if score @s df.far matches 15.. run function df:sys/m_move
""")
    p.fn("df:sys/m_move", """
scoreboard players set @s df.far 0
function df:sys/spot
""")

    # ------------------------------------------------------------ every second
    p.fn("df:sys/second", """
execute unless entity @a[tag=df.in,tag=!df.dead] run return run function df:sys/lose
scoreboard players enable @a[tag=df.in] df.buy
execute as @e[tag=df.m] at @s run function df:sys/m_sec
execute store result storage df:tmp bb.r int 1 run scoreboard players get #round df.tmp
execute store result storage df:tmp bb.mr int 1 run scoreboard players get #maxr df.tmp
execute if score #st df.tmp matches 2 run function df:sys/bar_gap
execute if score #st df.tmp matches 3 run function df:sys/bar_wave
""")
    p.fn("df:sys/bar_gap", """
scoreboard players operation #s df.tmp = #gt df.tmp
scoreboard players operation #s df.tmp /= #20 df.tmp
execute store result storage df:tmp bb.s int 1 run scoreboard players get #s df.tmp
bossbar set df:bar color blue
execute store result bossbar df:bar max run scoreboard players get #gap df.tmp
execute store result bossbar df:bar value run scoreboard players get #s df.tmp
function df:sys/bar_gap_m with storage df:tmp bb
""")
    p.fn("df:sys/bar_gap_m", '$bossbar set df:bar name [{"text":"🌙 라운드 $(r)/$(mr)","color":"gold","bold":true},{"text":" · 다음 공격까지 $(s)초 · 🛒 상점: 메뉴 → 게임 내 메뉴","color":"gray"}]')
    p.fn("df:sys/bar_wave", """
execute store result score #alive df.tmp if entity @e[tag=df.m]
scoreboard players operation #rem df.tmp = #left df.tmp
scoreboard players operation #rem df.tmp += #alive df.tmp
execute store result storage df:tmp bb.m int 1 run scoreboard players get #rem df.tmp
bossbar set df:bar color red
execute store result bossbar df:bar max run scoreboard players get #total df.tmp
execute store result bossbar df:bar value run scoreboard players get #rem df.tmp
function df:sys/bar_wave_m with storage df:tmp bb
""")
    p.fn("df:sys/bar_wave_m", '$bossbar set df:bar name [{"text":"⚔ 라운드 $(r)/$(mr)","color":"red","bold":true},{"text":" · 남은 몬스터 $(m)","color":"white"}]')

    # ------------------------------------------------------------ money
    p.fn("df:sys/earn", """
scoreboard players operation #e df.tmp = @s df.kc
scoreboard players operation #e df.tmp *= #rw df.tmp
scoreboard players operation @s df.money += #e df.tmp
scoreboard players set @s df.kc 0
""")

    # ------------------------------------------------------------ death / graves / revive
    p.fn("df:sys/died", """
scoreboard players set @s df.dc 0
tag @s add df.dead
gamemode spectator @s
data modify storage df:tmp g set value {}
execute store result storage df:tmp g.x int 1 run data get entity @s LastDeathLocation.pos[0]
execute store result storage df:tmp g.y int 1 run data get entity @s LastDeathLocation.pos[1]
execute store result storage df:tmp g.z int 1 run data get entity @s LastDeathLocation.pos[2]
execute store result storage df:tmp g.id int 1 run scoreboard players get @s t.pid
execute store result storage df:tmp g.c int 1 run scoreboard players get #rc df.tmp
function df:sys/grave with storage df:tmp g
tellraw @a [{"text":"☠ ","color":"red"},{"selector":"@s"},{"text":" 님이 쓰러졌어요 · 묘비를 우클릭으로 꾹 누르면 부활 (💰 ","color":"gray"},{"score":{"name":"#rc","objective":"df.tmp"},"color":"gold"},{"text":")","color":"gray"}]
""")
    p.fn("df:sys/grave", """
$summon minecraft:interaction $(x).5 $(y) $(z).5 {Tags:["df.g","df.ge","df.e","df.gn"],width:1.0f,height:1.4f,response:1b}
$summon minecraft:block_display $(x).5 $(y) $(z).5 {Tags:["df.ge","df.e","df.gn"],block_state:{id:"minecraft:mossy_cobblestone_wall"},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.5f,0f,-0.5f],scale:[1f,1f,1f]}}
$summon minecraft:text_display $(x).5 $(y) $(z).5 {Tags:["df.ge","df.e","df.gn","df.gl"],billboard:"center",background:0,shadow:1b,brightness:{sky:15,block:15},text:[{text:"☠ 부활",color:"red",bold:true},{text:"\\n우클릭을 꾹 · 💰 $(c)",color:"gold"}],transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,1.6f,0f],scale:[1f,1f,1f]}}
$scoreboard players set @e[tag=df.gn] df.gid $(id)
scoreboard players set @e[tag=df.gn] df.gp 0
tag @e[tag=df.gn] remove df.gn
""")
    # holding right-click repeats the interaction every 4 ticks: a fresh timestamp = still held
    p.fn("df:sys/g_tick", """
execute unless data entity @s interaction run return 0
execute store result score #ts df.tmp run data get entity @s interaction.timestamp
execute store result score #now df.tmp run time query gametime
scoreboard players operation #ts df.tmp -= #now df.tmp
execute unless score #ts df.tmp matches -6.. run return run function df:sys/g_idle
scoreboard players add @s df.gp 1
particle minecraft:happy_villager ~ ~1 ~ 0.4 0.5 0.4 0 2 normal @a
execute if score @s df.gp matches 1 run playsound minecraft:block.beacon.activate player @a ~ ~ ~ 0.7 1.6
scoreboard players operation #pc df.tmp = @s df.gp
scoreboard players operation #pc df.tmp *= #2 df.tmp
execute store result storage df:tmp gl.p int 1 run scoreboard players get #pc df.tmp
execute as @e[type=minecraft:text_display,tag=df.gl,distance=..0.5,limit=1] run function df:sys/g_lab with storage df:tmp gl
execute if score @s df.gp matches 50.. run function df:sys/g_done
""")
    p.fn("df:sys/g_lab", '$data modify entity @s text set value [{text:"✚ 부활 중 $(p)%",color:"green",bold:true}]')
    p.fn("df:sys/g_idle", """
execute unless score @s df.gp matches 1.. run return 0
scoreboard players set @s df.gp 0
execute store result storage df:tmp gl.c int 1 run scoreboard players get #rc df.tmp
execute as @e[type=minecraft:text_display,tag=df.gl,distance=..0.5,limit=1] run function df:sys/g_lab0 with storage df:tmp gl
""")
    p.fn("df:sys/g_lab0", '$data modify entity @s text set value [{text:"☠ 부활",color:"red",bold:true},{text:"\\n우클릭을 꾹 · 💰 $(c)",color:"gold"}]')
    p.fn("df:sys/g_done", """
scoreboard players set @s df.gp 0
scoreboard players operation #gid df.tmp = @s df.gid
scoreboard players set #paid df.tmp 0
execute on target if score @s df.money >= #rc df.tmp run function df:sys/g_pay
execute if score #paid df.tmp matches 0 on target run return run tellraw @s [{"text":"💰 자금이 부족해요 · 부활 비용 ","color":"red"},{"score":{"name":"#rc","objective":"df.tmp"},"color":"gold"}]
execute at @s as @a[tag=df.dead] if score @s t.pid = #gid df.tmp run function df:sys/revive
execute as @e[tag=df.ge] if score @s df.gid = #gid df.tmp run kill @s
""")
    p.fn("df:sys/g_pay", """
scoreboard players operation @s df.money -= #rc df.tmp
scoreboard players set #paid df.tmp 1
""")
    # back at the grave with half of the maximum health
    p.fn("df:sys/revive", """
tag @s remove df.dead
tag @s remove t.rsp
gamemode adventure @s
tp @s ~ ~ ~
effect clear @s
effect give @s minecraft:saturation infinite 0 true
execute store result storage df:tmp hh.h float 0.5 run attribute @s minecraft:max_health get
function df:sys/half with storage df:tmp hh
scoreboard players set @s t.prot 40
function tinp:give/refill_all
tellraw @a [{"text":"✚ ","color":"green"},{"selector":"@s"},{"text":" 님이 부활했어요 (체력 50%)","color":"green"}]
playsound minecraft:item.totem.use player @a ~ ~ ~ 0.6 1.4
""")
    p.fn("df:sys/half", "$damage @s $(h) tinp:zone")
    p.fn("df:sys/revive_round", """
function df:sys/spawn
tellraw @s {"text":"✚ 라운드를 넘겨 부활했어요","color":"green"}
""")

    # ------------------------------------------------------------ end
    p.fn("df:sys/lose", """
scoreboard players set #st df.tmp 4
function tinp:ev/off
kill @e[tag=df.m]
title @a times 5 80 20
title @a title {"text":"💀 VS 언데드 실패","color":"dark_red","bold":true}
title @a subtitle [{"text":"라운드 ","color":"gray"},{"score":{"name":"#round","objective":"df.tmp"},"color":"yellow"},{"text":"에서 모두 쓰러졌어요","color":"gray"}]
function df:sys/ended
""")
    p.fn("df:sys/win", """
scoreboard players set #st df.tmp 4
function tinp:ev/off
scoreboard players operation #round df.tmp = #maxr df.tmp
kill @e[tag=df.m]
title @a times 5 80 20
title @a title {"text":"🏆 VS 언데드 성공","color":"gold","bold":true}
title @a subtitle [{"score":{"name":"#maxr","objective":"df.tmp"},"color":"yellow"},{"text":"라운드를 모두 막아냈어요","color":"gray"}]
function df:sys/ended
""")
    p.fn("df:sys/ended", """
bossbar remove df:bar
execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
schedule function df:sys/finish 8s replace
""")
    p.fn("df:sys/finish", """
execute unless score #st df.tmp matches 4 run return 0
function df:stop
""")
    # ending: everyone to the lobby (mode pack). The mode pack's "게임 끝내기" / "메인 로비로" call this while it runs.
    p.fn("df:stop", """
function df:sys/halt
function tinp:arena/new_game
function df:sys/call {f:"mode:lobby"}
tag @a[tag=md.lobby] remove t.rsp
""")
    # state only (no lobby): other games call this before they start
    p.fn("df:sys/halt", """
scoreboard players set #st df.tmp 0
bossbar remove df:bar
kill @e[tag=df.e]
execute as @a run function df:sys/reset_me
scoreboard objectives setdisplay sidebar
scoreboard players set #kitmode t.sys 0
scoreboard players set #skfix t.sys 0
scoreboard players set #dblc t.sys 0
scoreboard players set #skon t.sys 0
execute if data storage tinp:map cur{kind:"b"} run scoreboard players set #skon t.sys 1
execute if score #dpeace df.tmp matches 1 run difficulty peaceful
scoreboard players set #dpeace df.tmp 0
execute if data storage tinp:map cur run function tinp:arena/env with storage tinp:map cur
""")
    p.fn("df:sys/reset_me", """
execute if entity @s[tag=df.dead] run gamemode adventure @s
tag @s remove df.in
tag @s remove df.dead
execute if entity @s[team=df_team] run team leave @s
scoreboard players set @s t.team 0
""")

    # ------------------------------------------------------------ shop
    pool = [s for s in dp_skills.SKILLS if s[0] not in (30, 98)]
    p.fn("df:shop", """
execute unless score #st df.tmp matches 2..3 run return run tellraw @s {"text":"상점은 VS 언데드 중에만 열려요","color":"red"}
execute unless entity @s[tag=df.in] run return run tellraw @s {"text":"상점은 VS 언데드에 참가한 사람만 쓸 수 있어요","color":"red"}
scoreboard players enable @s df.buy
execute store result storage df:tmp sh.m int 1 run scoreboard players get @s df.money
function df:sys/shop_m with storage df:tmp sh
""")
    main = [_btn("🔫 무기", 1, "gold", "종류별 무기 · 같은 칸의 무기는 바뀜"),
            _btn("✦ 스킬", 2, "light_purple", f"스킬 하나 (8번 칸) · 💰 {SKILL_PRICE}"),
            _btn(f"🎲 무작위 스킬 · 💰 {RAND_SKILL_PRICE}", 1999, "light_purple", "무작위 스킬 하나 (8번 칸의 스킬이 바뀜)")]
    main += [_btn(f"{lab} · 💰 {price}", code, "white") for code, lab, price, cmd in GOODS]
    shop = {"type": "minecraft:multi_action", "title": {"text": "🛒 VS 언데드 상점", "color": "gold", "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 320,
                      "contents": [{"text": "💰 자금 ", "color": "gray"}, {"text": "$(m)", "color": "gold", "bold": True},
                                   {"text": " · 처치하면 자금이 모여요", "color": "gray"}]}],
            "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True, "actions": main,
            "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}}
    p.fn("df:sys/shop_m", "$dialog show @s " + json.dumps(shop, ensure_ascii=False, separators=(",", ":")))
    # weapons: classes -> weapons
    cls = [c for c in CLASS_ORDER if any(w.cls == c for w in WEAPONS)]
    p.json("data/df/dialog/w.json", _dialog("🔫 무기", {"text": "종류를 고르세요", "color": "gray"},
                                            [_btn(CLASS_KO[c], 10 + i, "gold") for i, c in enumerate(cls)]))
    for i, c in enumerate(cls):
        acts = [{"label": [{"translate": f"tinp.w.{w.key}", "fallback": w.ko}, {"text": f" · 💰 {wprice(w)}", "color": "gold"}],
                 "width": 150, "action": {"type": "minecraft:run_command", "command": f"/trigger df.buy set {1000 + w.id}"}}
                for w in WEAPONS if w.cls == c]
        p.json(f"data/df/dialog/c{i}.json", _dialog(f"🔫 {CLASS_KO[c]}", {"text": "같은 칸의 무기는 바뀌어요 (근접 1번 · 주무기 2번 · 보조무기 3번)", "color": "gray"}, acts, back=1))
    p.json("data/df/dialog/sk.json", _dialog("✦ 스킬", {"text": f"8번 칸의 스킬이 바뀌어요 · 하나에 💰 {SKILL_PRICE}", "color": "gray"},
                                             [_btn(s[2], 2000 + s[0], "light_purple", s[8]) for s in pool], cols=3))
    p.fn("df:sys/buy", "\n".join([
        "scoreboard players operation #b df.tmp = @s df.buy",
        "scoreboard players set @s df.buy 0",
        "scoreboard players enable @s df.buy",
        "execute unless score #st df.tmp matches 2..3 run return 0",
        "execute unless entity @s[tag=df.in] run return 0",
        "execute if score #b df.tmp matches 1 run return run dialog show @s df:w",
        "execute if score #b df.tmp matches 2 run return run dialog show @s df:sk",
        "execute if score #b df.tmp matches 3 run return run function df:shop"] +
        [f"execute if score #b df.tmp matches {10 + i} run return run dialog show @s df:c{i}" for i in range(len(cls))] +
        [f"execute if score #b df.tmp matches {code} run return run function df:sys/g{code}" for code, lab, price, cmd in GOODS] +
        ["execute if score #b df.tmp matches 1999 run return run function df:sys/b_rsk",
         "execute if score #b df.tmp matches 2000..2099 run return run function df:sys/b_sk",
         "execute if score #b df.tmp matches 1001..1255 run return run function df:sys/b_w"]))
    p.fn("df:sys/pay", """
scoreboard players set #ok df.tmp 0
execute if score @s df.money < #p df.tmp run return run tellraw @s [{"text":"💰 자금이 부족해요 · 필요 ","color":"red"},{"score":{"name":"#p","objective":"df.tmp"},"color":"gold"},{"text":" · 가진 자금 ","color":"red"},{"score":{"name":"@s","objective":"df.money"},"color":"gold"}]
scoreboard players operation @s df.money -= #p df.tmp
scoreboard players set #ok df.tmp 1
playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 1 1.2
""")
    for code, lab, price, cmd in GOODS:
        p.fn(f"df:sys/g{code}", f"""
scoreboard players set #p df.tmp {price}
function df:sys/pay
execute if score #ok df.tmp matches 1 run {cmd}
function df:shop
""")
    p.fn("df:sys/b_rsk", f"""
scoreboard players set #p df.tmp {RAND_SKILL_PRICE}
function df:sys/pay
execute if score #ok df.tmp matches 1 run function tinp:skill/rand_any
""")
    p.fn("df:sys/b_sk", f"""
scoreboard players set #p df.tmp {SKILL_PRICE}
function df:sys/pay
execute unless score #ok df.tmp matches 1 run return 0
scoreboard players remove #b df.tmp 2000
execute store result storage df:tmp bs.n int 1 run scoreboard players get #b df.tmp
function df:sys/b_sk_m with storage df:tmp bs
""")
    p.fn("df:sys/b_sk_m", "$function tinp:skill/equip_$(n)")
    p.fn("df:sys/b_w", "\n".join(
        ["scoreboard players set #p df.tmp 0"] +
        [f"execute if score #b df.tmp matches {1000 + w.id} run scoreboard players set #p df.tmp {wprice(w)}" for w in WEAPONS] +
        ["execute if score #p df.tmp matches 0 run return 0",
         "function df:sys/pay",
         "execute unless score #ok df.tmp matches 1 run return 0",
         "scoreboard players remove #b df.tmp 1000",
         "execute store result storage df:tmp bw.id int 1 run scoreboard players get #b df.tmp",
         "function df:sys/b_w_m with storage df:tmp bw",
         "function df:shop"]))
    p.fn("df:sys/b_w_m", "$function tinp:give/w$(id)")

    # ------------------------------------------------------------ settings
    for fn, var, arg, lo, hi in (("rounds", "#maxn", "n", 1, 200), ("gap", "#gap", "sec", 5, 120), ("money", "#start", "n", 0, 99999)):
        p.fn(f"df:{fn}", f"""
scoreboard players set #in df.tmp -1
$scoreboard players set #in df.tmp $({arg})
execute unless score #in df.tmp matches {lo}..{hi} run return run tellraw @s {{"text":"숫자는 {lo}부터 {hi}까지 써 주세요","color":"red"}}
scoreboard players operation {var} df.tmp = #in df.tmp
""")
    p.fn("df:status", """
tellraw @s {"text":"── VS 언데드 설정 ──","color":"gold"}
tellraw @s [{"text":"라운드 ","color":"gray"},{"score":{"name":"#maxn","objective":"df.tmp"},"color":"white"},{"text":" · 쉬는 시간 ","color":"gray"},{"score":{"name":"#gap","objective":"df.tmp"},"color":"white"},{"text":"초 · 시작 자금 ","color":"gray"},{"score":{"name":"#start","objective":"df.tmp"},"color":"white"}]
""")
    _help(p, "df", "VS 언데드", [
        ("/function df:start {kind:1}", "중형 맵을 무작위로 지어 시작 (kind:2 = 소형 맵) · 다른 게임은 멈춤"),
        ("/function df:stop", "바로 끝내기 (모두 로비로)"),
        ("규칙", "밤에 몰려오는 언데드를 함께 막아냄 · 라운드마다 몬스터가 많아지고 체력 · 공격력 · 저항이 올라감 · 5라운드마다 보스"),
        ("자금", "처치마다 50 + 5×라운드 · 라운드를 넘기면 100×라운드 · 상점: 메뉴 → 🎮 게임 내 메뉴 → 🛒 VS 언데드 상점"),
        ("부활", "쓰러지면 묘비가 생김 · 살아 있는 팀원이 묘비를 우클릭으로 꾹(2.5초) 누르고 자금(200 + 50×라운드)을 내면 체력 50%로 부활 · 라운드를 넘기면 모두 부활"),
        ("/function df:rounds {n:20}", "버텨야 하는 라운드 수"),
        ("/function df:gap {sec:15}", "라운드 사이 쉬는 시간(초)"),
        ("/function df:money {n:500}", "시작 자금"),
        ("/function df:status", "지금 설정 보기"),
    ])


def df_panel(p):
    rows = [("▶ VS 언데드 · 중형 맵", "/function df:start {kind:1}", "green"),
            ("▶ VS 언데드 · 소형 맵", "/function df:start {kind:2}", "green"),
            ("🛒 상점", "/function df:shop", "gold"),
            ("■ 끝내기", "/function df:stop", "red")]
    rows += [(f"🌙 {n}라운드", f"/function df:rounds {{n:{n}}}", "yellow") for n in (10, 20, 30)]
    rows += [(f"⏱ 쉬는 시간 {s}초", f"/function df:gap {{sec:{s}}}", "aqua") for s in (10, 15, 30)]
    rows += [("📋 지금 설정", "/function df:status", "white"), ("? 도움말", "/function df:help", "gray")]
    _panel(p, "df", "VS 언데드", rows)


PANELS = {"df": df_panel}
FEEDBACK = {}
