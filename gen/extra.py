"""Stand-alone utility datapacks (Java 26.3), configured with /function commands or the ESC-menu panel.

  timer : timers (run a command when time runs out) and stopwatches, shown on boss bars
  kd    : kill / death counts, kill goal, death goal (elimination), last players / last teams standing
  shop  : buy / sell any item for a score currency or an item currency, dialog UI, shop NPCs

User commands are stored as strings and run with  $execute run $(cmd)  (no leading slash).
Strings the user passes are wrapped in single quotes when stored, so they must not contain a single quote (').
"""
import json
import os
import zipfile

from pack import Pack, DP_FORMAT

PACKS = {
    "timer": ("TINP_Timer_datapack.zip", "TINP 타이머 · 스톱워치", "/function timer:help"),
    "kd": ("TINP_KillDeath_datapack.zip", "TINP 킬 · 데스 · 생존", "/function kd:help"),
    "shop": ("TINP_Shop_datapack.zip", "TINP 상점", "/function shop:help"),
}


def _base(p, ns, title, helpcmd):
    p.json("pack.mcmeta", {"pack": {"description": [{"text": title + " ", "color": "aqua", "bold": True},
                                                    {"text": helpcmd + " · Java 26.3", "color": "gray"}],
                                    "min_format": DP_FORMAT, "max_format": DP_FORMAT}})
    p.json(f"data/minecraft/tags/function/load.json", {"values": [f"{ns}:sys/load"]})
    p.json(f"data/minecraft/tags/function/tick.json", {"values": [f"{ns}:sys/tick"]})


def _help(p, ns, title, lines):
    out = [f'tellraw @s {{"text":"── {title} ──","color":"aqua","bold":true}}']
    for cmd, desc in lines:
        out.append("tellraw @s [" + json.dumps({"text": cmd, "color": "yellow", "click_event": {"action": "suggest_command", "command": cmd}},
                                               ensure_ascii=False) + "," + json.dumps({"text": "  " + desc, "color": "gray"}, ensure_ascii=False) + "]")
    p.fn(f"{ns}:help", "\n".join(out))


# ====================================================================== timer
def timer(p):
    _base(p, "timer", *PACKS["timer"][1:])
    p.fn("timer:sys/load", """
scoreboard objectives add tm.t dummy
scoreboard objectives add tm.max dummy
scoreboard objectives add tm.p dummy
scoreboard objectives add tm.tmp dummy
scoreboard players set #2 tm.tmp 2
scoreboard players set #5 tm.tmp 5
scoreboard players set #20 tm.tmp 20
scoreboard players set #60 tm.tmp 60
execute unless data storage timer:data list run data modify storage timer:data list set value []
""")
    # walk the list from the end so removing the current entry never shifts the ones still to come
    p.fn("timer:sys/tick", """
scoreboard players add #clk tm.tmp 1
scoreboard players operation #c5 tm.tmp = #clk tm.tmp
scoreboard players operation #c5 tm.tmp %= #5 tm.tmp
execute store result score #n tm.tmp run data get storage timer:data list
execute if score #n tm.tmp matches ..0 run return 0
scoreboard players remove #n tm.tmp 1
execute store result storage timer:tmp it.i int 1 run scoreboard players get #n tm.tmp
function timer:sys/each with storage timer:tmp it
""")
    p.fn("timer:sys/each", """
$execute if data storage timer:data list[$(i)] run function timer:sys/take {i:$(i)}
$scoreboard players set #i tm.tmp $(i)
execute if score #i tm.tmp matches 1.. run function timer:sys/next
""")
    p.fn("timer:sys/next", """
scoreboard players remove #i tm.tmp 1
execute store result storage timer:tmp it.i int 1 run scoreboard players get #i tm.tmp
function timer:sys/each with storage timer:tmp it
""")
    p.fn("timer:sys/take", """
$data modify storage timer:tmp cur set from storage timer:data list[$(i)]
$data modify storage timer:tmp cur.i set value $(i)
function timer:sys/one with storage timer:tmp cur
""")
    p.fn("timer:sys/one", """
$execute if score #$(name) tm.p matches 1 run return 0
execute if data storage timer:tmp cur{sw:1} run return run function timer:sys/sw_step with storage timer:tmp cur
function timer:sys/t_step with storage timer:tmp cur
""")
    p.fn("timer:sys/t_step", """
$scoreboard players remove #$(name) tm.t 1
$execute if score #$(name) tm.t matches ..0 run return run function timer:sys/fire with storage timer:tmp cur
execute if score #c5 tm.tmp matches 0 run function timer:sys/show with storage timer:tmp cur
""")
    p.fn("timer:sys/sw_step", """
$scoreboard players add #$(name) tm.t 1
execute if score #c5 tm.tmp matches 0 run function timer:sys/show with storage timer:tmp cur
""")
    p.fn("timer:sys/fire", """
$bossbar remove timer:$(name)
$scoreboard players reset #$(name) tm.t
$scoreboard players reset #$(name) tm.max
$scoreboard players reset #$(name) tm.p
$data remove storage timer:data list[$(i)]
execute unless data storage timer:tmp cur{cmd:""} run function timer:sys/run with storage timer:tmp cur
""")
    # kept on its own: a broken user command then only fails this one line
    p.fn("timer:sys/run", "$execute run $(cmd)")
    # time text: timer = whole seconds rounded up (m:ss), stopwatch = m:ss.t
    p.fn("timer:sys/show", """
$scoreboard players set #sw tm.tmp $(sw)
$scoreboard players operation #s tm.tmp = #$(name) tm.t
execute if score #sw tm.tmp matches 0 run scoreboard players add #s tm.tmp 19
scoreboard players operation #d tm.tmp = #s tm.tmp
scoreboard players operation #d tm.tmp %= #20 tm.tmp
scoreboard players operation #d tm.tmp /= #2 tm.tmp
scoreboard players operation #s tm.tmp /= #20 tm.tmp
scoreboard players operation #m tm.tmp = #s tm.tmp
scoreboard players operation #m tm.tmp /= #60 tm.tmp
scoreboard players operation #s tm.tmp %= #60 tm.tmp
execute store result storage timer:tmp d.m int 1 run scoreboard players get #m tm.tmp
execute store result storage timer:tmp d.s int 1 run scoreboard players get #s tm.tmp
execute store result storage timer:tmp d.t int 1 run scoreboard players get #d tm.tmp
data modify storage timer:tmp d.z set value ""
execute if score #s tm.tmp matches ..9 run data modify storage timer:tmp d.z set value "0"
$data modify storage timer:tmp d.name set value "$(name)"
$data modify storage timer:tmp d.label set value '$(label)'
$data modify storage timer:tmp d.sw set value $(sw)
execute if score #sw tm.tmp matches 0 run function timer:sys/bar_t with storage timer:tmp d
execute if score #sw tm.tmp matches 1 run function timer:sys/bar_w with storage timer:tmp d
""")
    p.fn("timer:sys/bar_t", """
$bossbar set timer:$(name) name [{"text":"$(label)  ","color":"white"},{"text":"$(m):$(z)$(s)","color":"yellow","bold":true}]
$execute store result bossbar timer:$(name) value run scoreboard players get #$(name) tm.t
$bossbar set timer:$(name) players @a
""")
    p.fn("timer:sys/bar_w", """
$bossbar set timer:$(name) name [{"text":"$(label)  ","color":"white"},{"text":"$(m):$(z)$(s).$(t)","color":"aqua","bold":true}]
$bossbar set timer:$(name) players @a
""")
    p.fn("timer:sys/remove", """
$data remove storage timer:data list[{name:"$(name)"}]
$bossbar remove timer:$(name)
$scoreboard players reset #$(name) tm.t
$scoreboard players reset #$(name) tm.max
$scoreboard players reset #$(name) tm.p
""")
    # ---- public
    p.fn("timer:start", """
$function timer:sys/remove {name:"$(name)"}
$data modify storage timer:data list append value {name:"$(name)",label:"$(name)",cmd:'$(cmd)',sw:0}
$scoreboard players set #$(name) tm.max $(sec)
$scoreboard players operation #$(name) tm.max *= #20 tm.tmp
$scoreboard players operation #$(name) tm.t = #$(name) tm.max
$scoreboard players set #$(name) tm.p 0
$bossbar add timer:$(name) {"text":"$(name)"}
$execute store result bossbar timer:$(name) max run scoreboard players get #$(name) tm.max
$bossbar set timer:$(name) color yellow
$function timer:sys/show {name:"$(name)",label:"$(name)",sw:0}
""")
    p.fn("timer:stopwatch", """
$function timer:sys/remove {name:"$(name)"}
$data modify storage timer:data list append value {name:"$(name)",label:"$(name)",cmd:"",sw:1}
$scoreboard players set #$(name) tm.t 0
$scoreboard players set #$(name) tm.p 0
$bossbar add timer:$(name) {"text":"$(name)"}
$bossbar set timer:$(name) color blue
$bossbar set timer:$(name) max 1
$bossbar set timer:$(name) value 1
$function timer:sys/show {name:"$(name)",label:"$(name)",sw:1}
""")
    p.fn("timer:stop", "$function timer:sys/remove {name:\"$(name)\"}")
    p.fn("timer:pause", """
$scoreboard players set #$(name) tm.p 1
$bossbar set timer:$(name) color white
""")
    p.fn("timer:resume", """
$scoreboard players set #$(name) tm.p 0
$execute if data storage timer:data list[{name:"$(name)",sw:0}] run bossbar set timer:$(name) color yellow
$execute if data storage timer:data list[{name:"$(name)",sw:1}] run bossbar set timer:$(name) color blue
""")
    p.fn("timer:add", """
$scoreboard players set #a tm.tmp $(sec)
scoreboard players operation #a tm.tmp *= #20 tm.tmp
$scoreboard players operation #$(name) tm.t += #a tm.tmp
$scoreboard players operation #$(name) tm.max > #$(name) tm.t
$execute store result bossbar timer:$(name) max run scoreboard players get #$(name) tm.max
""")
    p.fn("timer:label", "$data modify storage timer:data list[{name:\"$(name)\"}].label set value '$(text)'")
    p.fn("timer:hide", "$bossbar set timer:$(name) visible false")
    p.fn("timer:show", "$bossbar set timer:$(name) visible true")
    p.fn("timer:say", """
data remove storage timer:tmp q
$data modify storage timer:tmp q set from storage timer:data list[{name:"$(name)"}]
execute unless data storage timer:tmp q run return run tellraw @s {"text":"그런 이름의 타이머가 없어요","color":"red"}
function timer:sys/show with storage timer:tmp q
execute if data storage timer:tmp d{sw:0} run function timer:sys/say_t with storage timer:tmp d
execute if data storage timer:tmp d{sw:1} run function timer:sys/say_w with storage timer:tmp d
""")
    p.fn("timer:sys/say_t", '$tellraw @a [{"text":"⏳ $(label)  ","color":"yellow"},{"text":"$(m):$(z)$(s)","color":"white","bold":true}]')
    p.fn("timer:sys/say_w", '$tellraw @a [{"text":"⏱ $(label)  ","color":"aqua"},{"text":"$(m):$(z)$(s).$(t)","color":"white","bold":true}]')
    p.fn("timer:lap", "$function timer:say {name:\"$(name)\"}")
    p.fn("timer:stop_watch", """
$function timer:pause {name:"$(name)"}
$function timer:say {name:"$(name)"}
""")
    _help(p, "timer", "타이머 · 스톱워치", [
        ('/function timer:start {name:"round",sec:60,cmd:"say 시간 끝"}', "타이머 시작 · 끝나면 cmd 실행 (cmd는 / 없이, 비우려면 \"\")"),
        ('/function timer:stopwatch {name:"run"}', "스톱워치 시작 (0부터)"),
        ('/function timer:pause {name:"round"}', "일시정지 · resume 으로 다시"),
        ('/function timer:resume {name:"round"}', "다시 진행"),
        ('/function timer:add {name:"round",sec:30}', "시간 더하기 (빼려면 음수)"),
        ('/function timer:say {name:"run"}', "지금 시간을 채팅에 알림"),
        ('/function timer:stop_watch {name:"run"}', "스톱워치 멈추고 기록 알림"),
        ('/function timer:stop {name:"round"}', "타이머·스톱워치 지우기 (명령 실행 안 함)"),
        ('/function timer:label {name:"round",text:"1라운드"}', "보스바에 보일 이름"),
        ('/function timer:hide {name:"round"}', "보스바 숨기기 · show 로 다시 보이기"),
        ("이름 규칙", "영어 소문자·숫자·_ 만 · 남은 틱은 점수판 tm.t 의 #이름 (예: #round)"),
    ])


# ====================================================================== kill / death
def kd(p):
    _base(p, "kd", *PACKS["kd"][1:])
    p.fn("kd:sys/load", """
scoreboard objectives add kd.kills playerKillCount
scoreboard objectives add kd.deaths deathCount
scoreboard objectives add kd.tmp dummy
scoreboard objectives add kd.sk playerKillCount
scoreboard objectives add kd.sd deathCount
scoreboard objectives add kd.tk dummy
scoreboard players set #20 kd.tmp 20
scoreboard objectives modify kd.kills displayname {"text":"킬","color":"red","bold":true}
scoreboard objectives modify kd.deaths displayname {"text":"데스","color":"gray","bold":true}
execute unless score #init kd.tmp matches 1 run function kd:sys/first
""")
    p.fn("kd:sys/first", """
scoreboard players set #init kd.tmp 1
scoreboard players set #run kd.tmp 0
scoreboard players set #kon kd.tmp 0
scoreboard players set #don kd.tmp 0
scoreboard players set #pon kd.tmp 0
scoreboard players set #ton kd.tmp 0
scoreboard players set #son kd.tmp 0
scoreboard players set #gon kd.tmp 0
scoreboard players set #mon kd.tmp 0
""")
    p.fn("kd:sys/tick", """
execute if score #don kd.tmp matches 1 as @a[tag=!kd.dg] if score @s kd.deaths >= #dgoal kd.tmp at @s run function kd:sys/dgoal_hit
execute if score #kon kd.tmp matches 1 as @a if score @s kd.kills >= #kgoal kd.tmp at @s run function kd:sys/kgoal_hit
execute if score #run kd.tmp matches 1 run function kd:sys/alive
execute as @a[scores={kd.sd=1..}] run function kd:sys/streak_reset
execute if score #son kd.tmp matches 1 as @a if score @s kd.sk >= #sgoal kd.tmp at @s run function kd:sys/sgoal_hit
execute if score #gon kd.tmp matches 1 run function kd:sys/tgoal_check
execute if score #mon kd.tmp matches 1 run function kd:sys/time_tick
""")
    # kill streak (2026-12-14): kd.sk counts kills, kd.sd deaths; a death resets the streak
    p.fn("kd:sys/streak_reset", """
scoreboard players set @s kd.sk 0
scoreboard players set @s kd.sd 0
""")
    p.fn("kd:sys/sgoal_hit", """
execute unless score #son kd.tmp matches 1 run return 0
scoreboard players set #son kd.tmp 0
tag @s add kd.win
execute unless data storage kd:cfg sgoal{cmd:""} run function kd:sys/run with storage kd:cfg sgoal
""")
    # team kill total (2026-12-14): kills of every team in the list, first team at the goal wins (its players get kd.win)
    p.fn("kd:sys/tgoal_check", """
data modify storage kd:tmp gl set from storage kd:cfg tgoal.list
function kd:sys/tgoal_each
""")
    p.fn("kd:sys/tgoal_each", """
execute unless score #gon kd.tmp matches 1 run return 0
execute unless data storage kd:tmp gl[0] run return 0
data modify storage kd:tmp g.n set from storage kd:tmp gl[0]
data remove storage kd:tmp gl[0]
function kd:sys/tgoal_one with storage kd:tmp g
function kd:sys/tgoal_each
""")
    p.fn("kd:sys/tgoal_one", """
scoreboard players set #ts kd.tmp 0
$execute as @a[team=$(n)] run scoreboard players operation #ts kd.tmp += @s kd.kills
$scoreboard players operation $(n) kd.tk = #ts kd.tmp
execute if score #ts kd.tmp < #ggoal kd.tmp run return 0
scoreboard players set #gon kd.tmp 0
$tag @a[team=$(n)] add kd.win
$data modify storage kd:tmp tw set value {team:"$(n)"}
execute unless data storage kd:cfg tgoal{cmd:""} run function kd:sys/run with storage kd:cfg tgoal
""")
    # time limit (2026-12-14): when time is up the players with the most kills win (ties: all of them)
    p.fn("kd:sys/time_tick", """
scoreboard players remove #mleft kd.tmp 1
execute store result bossbar kd:time value run scoreboard players get #mleft kd.tmp
execute if score #mleft kd.tmp matches 1.. run return 0
scoreboard players set #mon kd.tmp 0
bossbar remove kd:time
scoreboard players set #mx kd.tmp 0
execute as @a[tag=kd.in] run scoreboard players operation #mx kd.tmp > @s kd.kills
execute as @a[tag=kd.in] if score @s kd.kills = #mx kd.tmp run tag @s add kd.win
execute unless data storage kd:cfg tlim{cmd:""} run function kd:sys/run with storage kd:cfg tlim
""")
    p.fn("kd:sys/time_start", """
scoreboard players operation #mleft kd.tmp = #mlim kd.tmp
bossbar remove kd:time
bossbar add kd:time {"text":"남은 시간","color":"yellow"}
bossbar set kd:time color yellow
bossbar set kd:time players @a
execute store result bossbar kd:time max run scoreboard players get #mlim kd.tmp
execute store result bossbar kd:time value run scoreboard players get #mlim kd.tmp
scoreboard players set #mon kd.tmp 1
""")
    p.fn("kd:sys/run", "$execute run $(cmd)")
    p.fn("kd:sys/dgoal_hit", """
tag @s add kd.dg
tag @s add kd.out
execute unless data storage kd:cfg dgoal{cmd:""} run function kd:sys/run with storage kd:cfg dgoal
""")
    p.fn("kd:sys/kgoal_hit", """
execute unless score #kon kd.tmp matches 1 run return 0
scoreboard players set #kon kd.tmp 0
tag @s add kd.win
execute unless data storage kd:cfg kgoal{cmd:""} run function kd:sys/run with storage kd:cfg kgoal
""")
    p.fn("kd:sys/alive", """
tag @a remove kd.alive
tag @a[tag=kd.in,tag=!kd.out] add kd.alive
execute store result score #alive kd.tmp if entity @a[tag=kd.alive]
execute if score #pon kd.tmp matches 1 if score #alive kd.tmp <= #pmax kd.tmp run function kd:sys/players_end
execute if score #ton kd.tmp matches 1 run function kd:sys/teams_check
""")
    p.fn("kd:sys/players_end", """
scoreboard players set #pon kd.tmp 0
execute unless data storage kd:cfg players{cmd:""} run function kd:sys/run with storage kd:cfg players
""")
    p.fn("kd:sys/teams_check", """
scoreboard players set #tl kd.tmp 0
data modify storage kd:tmp tl set from storage kd:cfg teams.list
function kd:sys/team_each
execute if score #tl kd.tmp <= #tmax kd.tmp run function kd:sys/teams_end
""")
    p.fn("kd:sys/team_each", """
execute unless data storage kd:tmp tl[0] run return 0
data modify storage kd:tmp t.n set from storage kd:tmp tl[0]
data remove storage kd:tmp tl[0]
function kd:sys/team_one with storage kd:tmp t
function kd:sys/team_each
""")
    p.fn("kd:sys/team_one", "$execute if entity @a[team=$(n),tag=kd.alive] run scoreboard players add #tl kd.tmp 1")
    p.fn("kd:sys/teams_end", """
scoreboard players set #ton kd.tmp 0
execute unless data storage kd:cfg teams{cmd:""} run function kd:sys/run with storage kd:cfg teams
""")
    # ---- public
    p.fn("kd:sys/call", "$function $(f)")
    # a new game starts clean: There Is No Player (if installed) empties inventories and gives the starting kit
    p.fn("kd:start", """
function kd:sys/call {f:"tinp:arena/new_game"}
scoreboard players reset * kd.kills
scoreboard players reset * kd.deaths
tag @a remove kd.in
tag @a remove kd.out
tag @a remove kd.dg
tag @a remove kd.win
tag @a remove kd.alive
tag @a[gamemode=!spectator] add kd.in
scoreboard players set @a kd.kills 0
scoreboard players set @a kd.deaths 0
scoreboard players set #run kd.tmp 1
execute if data storage kd:cfg kgoal run scoreboard players set #kon kd.tmp 1
execute if data storage kd:cfg dgoal run scoreboard players set #don kd.tmp 1
execute if data storage kd:cfg players run scoreboard players set #pon kd.tmp 1
execute if data storage kd:cfg teams run scoreboard players set #ton kd.tmp 1
scoreboard players reset * kd.sk
scoreboard players reset * kd.sd
scoreboard players reset * kd.tk
scoreboard players set @a kd.sk 0
scoreboard players set @a kd.sd 0
execute if data storage kd:cfg sgoal run scoreboard players set #son kd.tmp 1
execute if data storage kd:cfg tgoal run scoreboard players set #gon kd.tmp 1
execute if data storage kd:cfg tlim run function kd:sys/time_start
tellraw @a {"text":"게임 시작 · 킬/데스 초기화","color":"green"}
function kd:status
""")
    p.fn("kd:stop", """
scoreboard players set #run kd.tmp 0
scoreboard players set #kon kd.tmp 0
scoreboard players set #don kd.tmp 0
scoreboard players set #pon kd.tmp 0
scoreboard players set #ton kd.tmp 0
scoreboard players set #son kd.tmp 0
scoreboard players set #gon kd.tmp 0
scoreboard players set #mon kd.tmp 0
bossbar remove kd:time
""")
    p.fn("kd:reset", """
scoreboard players reset * kd.kills
scoreboard players reset * kd.deaths
scoreboard players set @a kd.kills 0
scoreboard players set @a kd.deaths 0
""")
    p.fn("kd:kill_goal", """
scoreboard players set #in kd.tmp -1
$scoreboard players set #in kd.tmp $(kills)
execute unless score #in kd.tmp matches 1..99999 run return run tellraw @s {"text":"숫자는 1부터 99999까지 써 주세요","color":"red"}
scoreboard players operation #kgoal kd.tmp = #in kd.tmp
$data modify storage kd:cfg kgoal set value {cmd:'$(cmd)'}
scoreboard players set #kon kd.tmp 1
""")
    p.fn("kd:death_goal", """
scoreboard players set #in kd.tmp -1
$scoreboard players set #in kd.tmp $(deaths)
execute unless score #in kd.tmp matches 1..99999 run return run tellraw @s {"text":"숫자는 1부터 99999까지 써 주세요","color":"red"}
scoreboard players operation #dgoal kd.tmp = #in kd.tmp
$data modify storage kd:cfg dgoal set value {cmd:'$(cmd)'}
scoreboard players set #don kd.tmp 1
""")
    p.fn("kd:players_left", """
scoreboard players set #in kd.tmp -1
$scoreboard players set #in kd.tmp $(players)
execute unless score #in kd.tmp matches 1..99999 run return run tellraw @s {"text":"숫자는 1부터 99999까지 써 주세요","color":"red"}
scoreboard players operation #pmax kd.tmp = #in kd.tmp
$data modify storage kd:cfg players set value {cmd:'$(cmd)'}
scoreboard players set #pon kd.tmp 1
""")
    p.fn("kd:teams_left", """
scoreboard players set #in kd.tmp -1
$scoreboard players set #in kd.tmp $(teams)
execute unless score #in kd.tmp matches 1..99999 run return run tellraw @s {"text":"숫자는 1부터 99999까지 써 주세요","color":"red"}
scoreboard players operation #tmax kd.tmp = #in kd.tmp
$data modify storage kd:cfg teams set value {list:$(list),cmd:'$(cmd)'}
scoreboard players set #ton kd.tmp 1
""")
    p.fn("kd:streak_goal", """
scoreboard players set #in kd.tmp -1
$scoreboard players set #in kd.tmp $(kills)
execute unless score #in kd.tmp matches 1..99999 run return run tellraw @s {"text":"숫자는 1부터 99999까지 써 주세요","color":"red"}
scoreboard players operation #sgoal kd.tmp = #in kd.tmp
$data modify storage kd:cfg sgoal set value {cmd:'$(cmd)'}
scoreboard players set #son kd.tmp 1
""")
    p.fn("kd:team_kill_goal", """
scoreboard players set #in kd.tmp -1
$scoreboard players set #in kd.tmp $(kills)
execute unless score #in kd.tmp matches 1..99999 run return run tellraw @s {"text":"숫자는 1부터 99999까지 써 주세요","color":"red"}
scoreboard players operation #ggoal kd.tmp = #in kd.tmp
$data modify storage kd:cfg tgoal set value {list:$(list),cmd:'$(cmd)'}
scoreboard players set #gon kd.tmp 1
""")
    # seconds -> ticks; takes effect at kd:start (or now with kd:time_now)
    p.fn("kd:time_limit", """
scoreboard players set #in kd.tmp -1
$scoreboard players set #in kd.tmp $(sec)
execute unless score #in kd.tmp matches 1..86400 run return run tellraw @s {"text":"숫자는 1부터 86400까지 써 주세요","color":"red"}
scoreboard players operation #mlim kd.tmp = #in kd.tmp
$data modify storage kd:cfg tlim set value {cmd:'$(cmd)'}
scoreboard players operation #mlim kd.tmp *= #20 kd.tmp
""")
    p.fn("kd:time_now", "function kd:sys/time_start")
    # 2-team shortcut for the panel's input dialog
    p.fn("kd:team_kill_goal2", """
$function kd:team_kill_goal {kills:$(kills),list:["$(a)","$(b)"],cmd:"function kd:sys/team_msg"}
""")
    p.fn("kd:status", """
tellraw @s {"text":"── 킬 · 데스 조건 ──","color":"aqua"}
execute if score #kon kd.tmp matches 1 run tellraw @s [{"text":"🏆 먼저 ","color":"gold"},{"score":{"name":"#kgoal","objective":"kd.tmp"},"color":"white"},{"text":"킬","color":"gold"}]
execute if score #don kd.tmp matches 1 run tellraw @s [{"text":"☠ ","color":"gray"},{"score":{"name":"#dgoal","objective":"kd.tmp"},"color":"white"},{"text":"번 죽으면 탈락","color":"gray"}]
execute if score #pon kd.tmp matches 1 run tellraw @s [{"text":"👤 ","color":"yellow"},{"score":{"name":"#pmax","objective":"kd.tmp"},"color":"white"},{"text":"명 이하 남으면 끝","color":"yellow"}]
execute if score #ton kd.tmp matches 1 run tellraw @s [{"text":"👥 ","color":"yellow"},{"score":{"name":"#tmax","objective":"kd.tmp"},"color":"white"},{"text":"팀 이하 남으면 끝","color":"yellow"}]
execute if score #son kd.tmp matches 1 run tellraw @s [{"text":"🔥 죽지 않고 연속 ","color":"red"},{"score":{"name":"#sgoal","objective":"kd.tmp"},"color":"white"},{"text":"킬","color":"red"}]
execute if score #gon kd.tmp matches 1 run tellraw @s [{"text":"⚔ 팀 합계 ","color":"gold"},{"score":{"name":"#ggoal","objective":"kd.tmp"},"color":"white"},{"text":"킬","color":"gold"}]
execute if score #mon kd.tmp matches 1 run tellraw @s [{"text":"⏱ 시간 제한 · 남은 틱 ","color":"yellow"},{"score":{"name":"#mleft","objective":"kd.tmp"},"color":"white"}]
execute unless score #mon kd.tmp matches 1 if data storage kd:cfg tlim run tellraw @s [{"text":"⏱ 시간 제한 (kd:start 때 시작) · 틱 ","color":"yellow"},{"score":{"name":"#mlim","objective":"kd.tmp"},"color":"white"}]
""")
    p.fn("kd:clear", """
data remove storage kd:cfg kgoal
data remove storage kd:cfg dgoal
data remove storage kd:cfg players
data remove storage kd:cfg teams
data remove storage kd:cfg sgoal
data remove storage kd:cfg tgoal
data remove storage kd:cfg tlim
function kd:stop
""")
    p.fn("kd:join", """
tag @s add kd.in
tag @s remove kd.out
tag @s remove kd.dg
""")
    p.fn("kd:out", "tag @s add kd.out")
    p.fn("kd:revive", """
tag @s remove kd.out
tag @s remove kd.dg
scoreboard players set @s kd.deaths 0
""")
    p.fn("kd:show_kills", "scoreboard objectives setdisplay sidebar kd.kills")
    p.fn("kd:show_deaths", "scoreboard objectives setdisplay sidebar kd.deaths")
    p.fn("kd:show_streak", "scoreboard objectives setdisplay sidebar kd.sk")
    p.fn("kd:show_teams", "scoreboard objectives setdisplay sidebar kd.tk")
    p.fn("kd:hide", "scoreboard objectives setdisplay sidebar")
    p.fn("kd:tab_kills", "scoreboard objectives setdisplay list kd.kills")
    _help(p, "kd", "킬 · 데스 · 생존", [
        ("/function kd:start", "참가자 정하기(관전자 제외 모두) · 킬/데스 0으로 · 조건 다시 켜기"),
        ('/function kd:kill_goal {kills:10,cmd:"say @s 우승!"}', "처음 10킬 한 사람이 @s 로 cmd 실행 (한 번)"),
        ('/function kd:death_goal {deaths:3,cmd:"gamemode spectator @s"}', "3번 죽은 사람마다 탈락 + @s 로 cmd 실행"),
        ('/function kd:players_left {players:1,cmd:"say 게임 끝"}', "살아남은 사람이 1명 이하가 되면 cmd 실행 (생존자 태그 kd.alive)"),
        ('/function kd:teams_left {teams:1,list:["red","blue"],cmd:"say 게임 끝"}', "살아남은 팀이 1팀 이하가 되면 cmd 실행"),
        ('/function kd:streak_goal {kills:5,cmd:"say @s 우승!"}', "죽지 않고 연속 5킬을 처음 한 사람이 @s 로 cmd 실행 (연속 킬 점수판 kd.sk)"),
        ('/function kd:team_kill_goal {kills:50,list:["red","blue"],cmd:"say 끝"}', "팀원 킬 합계가 50인 팀이 처음 나오면 그 팀원에게 kd.win 태그 + cmd 실행 (팀 킬 점수판 kd.tk)"),
        ('/function kd:time_limit {sec:600,cmd:"say 끝"}', "kd:start 부터 600초 뒤 킬이 가장 많은 사람(동점이면 모두)에게 kd.win + cmd 실행 · 보스바 표시 · kd:time_now 로 바로 시작"),
        ("/function kd:status", "지금 켜진 조건 보기"),
        ("숫자 범위", "킬·목숨·인원·연속 킬·팀 킬은 1–99999, 시간은 1–86400초 · 범위를 벗어나면 설정이 바뀌지 않아요"),
        ("/function kd:show_kills", "사이드바에 킬 · show_deaths 데스 · hide 숨기기 · tab_kills 탭 목록"),
        ("/function kd:reset", "킬/데스만 0으로"),
        ("/function kd:stop", "모든 조건 끄기 (설정은 남음) · kd:clear 는 설정까지 지움"),
        ("/execute as <플레이어> run function kd:out", "직접 탈락 · kd:revive 되살리기 · kd:join 중간 참가"),
        ("점수판", "kd.kills (플레이어 처치) · kd.deaths (사망) · 우승자 태그 kd.win"),
    ])


# ====================================================================== shop
def shop(p):
    _base(p, "shop", *PACKS["shop"][1:])
    p.fn("shop:sys/load", """
scoreboard objectives add shop.money dummy
scoreboard objectives add shop.open trigger
scoreboard objectives add shop.act trigger
scoreboard objectives add shop.tmp dummy
execute unless data storage shop:data items run data modify storage shop:data items set value []
execute unless data storage shop:data titles run data modify storage shop:data titles set value []
execute unless data storage shop:cfg cur run function shop:currency_score {name:"코인"}
""")
    p.fn("shop:sys/tick", """
scoreboard players add @a shop.money 0
scoreboard players enable @a shop.open
scoreboard players enable @a shop.act
execute as @a[scores={shop.open=1..}] at @s run function shop:sys/open_trig
execute as @a[scores={shop.act=1..}] at @s run function shop:sys/act
execute as @e[type=minecraft:interaction,tag=shop.npc] if data entity @s interaction run function shop:sys/npc_click
""")
    p.fn("shop:sys/open_trig", """
scoreboard players set @s shop.open 0
function shop:open {shop:"main"}
""")
    p.fn("shop:sys/npc_click", """
data modify storage shop:tmp o.shop set value "main"
execute at @s run data modify storage shop:tmp o.shop set from entity @e[type=minecraft:marker,tag=shop.npcm,distance=..1,sort=nearest,limit=1] data.shop
execute on target run function shop:open with storage shop:tmp o
data remove entity @s interaction
""")
    # ---- UI: one row per item = [name ×count · buy price] [sell price]
    p.fn("shop:open", """
$data modify storage shop:tmp ui set value {shop:"$(shop)",title:"$(shop)",m:0,cn:"",acts:[]}
$execute if data storage shop:data titles[{shop:"$(shop)"}] run data modify storage shop:tmp ui.title set from storage shop:data titles[{shop:"$(shop)"}].text
data modify storage shop:tmp ui.cn set from storage shop:cfg cur.name
execute store result score #n shop.tmp run data get storage shop:data items
scoreboard players set #i shop.tmp 0
function shop:sys/collect
execute unless data storage shop:tmp ui.acts[0] run return run tellraw @s {"text":"이 상점에는 물건이 없어요","color":"red"}
execute if data storage shop:cfg cur{item:""} store result storage shop:tmp ui.m int 1 run scoreboard players get @s shop.money
execute unless data storage shop:cfg cur{item:""} run function shop:sys/count_cur with storage shop:cfg cur
function shop:sys/show with storage shop:tmp ui
""")
    p.fn("shop:sys/count_cur", "$execute store result storage shop:tmp ui.m int 1 run clear @s $(item) 0")
    p.fn("shop:sys/collect", """
execute if score #i shop.tmp >= #n shop.tmp run return 0
execute store result storage shop:tmp c.i int 1 run scoreboard players get #i shop.tmp
function shop:sys/collect_one with storage shop:tmp c
scoreboard players add #i shop.tmp 1
function shop:sys/collect
""")
    p.fn("shop:sys/collect_one", """
$data modify storage shop:tmp e set from storage shop:data items[$(i)]
scoreboard players operation #b shop.tmp = #i shop.tmp
scoreboard players add #b shop.tmp 1
execute store result storage shop:tmp e.n int 1 run scoreboard players get #b shop.tmp
scoreboard players add #b shop.tmp 10000
execute store result storage shop:tmp e.sn int 1 run scoreboard players get #b shop.tmp
data modify storage shop:tmp e.cn set from storage shop:cfg cur.name
function shop:sys/match with storage shop:tmp ui
""")
    p.fn("shop:sys/match", '$execute if data storage shop:tmp e{shop:"$(shop)"} run function shop:sys/add with storage shop:tmp e')
    p.fn("shop:sys/add", """
$scoreboard players set #pb shop.tmp $(buy)
$scoreboard players set #ps shop.tmp $(sell)
$execute if score #pb shop.tmp matches 0.. run data modify storage shop:tmp ui.acts append value {label:[{text:'$(name) ×$(count)',color:"white"},{text:"   구매 $(buy) ",color:"green"},{text:'$(cn)',color:"green"}],width:220,action:{type:"minecraft:run_command",command:"/trigger shop.act set $(n)"}}
$execute unless score #pb shop.tmp matches 0.. run data modify storage shop:tmp ui.acts append value {label:[{text:'$(name) ×$(count)',color:"dark_gray"},{text:"   구매 불가",color:"dark_gray"}],width:220,action:{type:"minecraft:run_command",command:"/trigger shop.act set 0"}}
$execute if score #ps shop.tmp matches 0.. run data modify storage shop:tmp ui.acts append value {label:[{text:"판매 $(sell) ",color:"gold"},{text:'$(cn)',color:"gold"}],width:120,action:{type:"minecraft:run_command",command:"/trigger shop.act set $(sn)"}}
execute unless score #ps shop.tmp matches 0.. run data modify storage shop:tmp ui.acts append value {label:{text:"판매 불가",color:"dark_gray"},width:120,action:{type:"minecraft:run_command",command:"/trigger shop.act set 0"}}
""")
    p.fn("shop:sys/show", """
$dialog show @s {type:"minecraft:multi_action",title:{text:'$(title)',color:"gold",bold:true},body:[{type:"minecraft:plain_message",width:300,contents:[{text:"보유: ",color:"gray"},{text:"$(m) ",color:"yellow",bold:true},{text:'$(cn)',color:"yellow"}]}],columns:2,pause:false,after_action:"close",can_close_with_escape:true,actions:$(acts),exit_action:{label:{text:"닫기",color:"gray"},width:200}}
""")
    # ---- buy / sell (trigger shop.act: 1..9999 buy item n-1, 10001..19999 sell)
    p.fn("shop:sys/act", """
scoreboard players operation #a shop.tmp = @s shop.act
scoreboard players set @s shop.act 0
execute if score #a shop.tmp matches 10001..19999 run return run function shop:sys/sell_i
execute if score #a shop.tmp matches 1..9999 run function shop:sys/buy_i
""")
    p.fn("shop:sys/get", """
scoreboard players remove #a shop.tmp 1
data remove storage shop:tmp e
execute store result storage shop:tmp k.i int 1 run scoreboard players get #a shop.tmp
function shop:sys/get_m with storage shop:tmp k
data modify storage shop:tmp e.ci set from storage shop:cfg cur.item
data modify storage shop:tmp e.cn set from storage shop:cfg cur.name
""")
    p.fn("shop:sys/get_m", "$data modify storage shop:tmp e set from storage shop:data items[$(i)]")
    p.fn("shop:sys/buy_i", """
function shop:sys/get
execute unless data storage shop:tmp e.item run return 0
function shop:sys/buy with storage shop:tmp e
function shop:open with storage shop:tmp e
""")
    p.fn("shop:sys/sell_i", """
scoreboard players remove #a shop.tmp 10000
function shop:sys/get
execute unless data storage shop:tmp e.item run return 0
function shop:sys/sell with storage shop:tmp e
function shop:open with storage shop:tmp e
""")
    p.fn("shop:sys/buy", """
$scoreboard players set #p shop.tmp $(buy)
execute unless score #p shop.tmp matches 0.. run return run tellraw @s {"text":"살 수 없는 물건이에요","color":"red"}
execute if data storage shop:tmp e{ci:""} run return run function shop:sys/buy_score
function shop:sys/buy_item with storage shop:tmp e
""")
    p.fn("shop:sys/buy_score", """
execute unless score @s shop.money >= #p shop.tmp run return run function shop:sys/poor
scoreboard players operation @s shop.money -= #p shop.tmp
function shop:sys/deliver
function shop:sys/bought with storage shop:tmp e
""")
    p.fn("shop:sys/buy_item", """
$execute store result score #h shop.tmp run clear @s $(ci) 0
execute if score #h shop.tmp < #p shop.tmp run return run function shop:sys/poor
$clear @s $(ci) $(buy)
function shop:sys/deliver
function shop:sys/bought with storage shop:tmp e
""")
    p.fn("shop:sys/bought", """
$tellraw @s [{"text":"구매: ","color":"green"},{"text":'$(name) ×$(count)',"color":"white"}]
playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 0.8 1.2
""")
    p.fn("shop:sys/poor", """
tellraw @s {"text":"돈이 모자라요","color":"red"}
playsound minecraft:block.note_block.bass player @s ~ ~ ~ 0.8 0.6
""")
    p.fn("shop:sys/sell", """
$scoreboard players set #p shop.tmp $(sell)
execute unless score #p shop.tmp matches 0.. run return run tellraw @s {"text":"팔 수 없는 물건이에요","color":"red"}
$execute store result score #h shop.tmp run clear @s $(item) 0
$scoreboard players set #c shop.tmp $(count)
execute if score #h shop.tmp < #c shop.tmp run return run tellraw @s {"text":"팔 물건이 모자라요","color":"red"}
$clear @s $(item) $(count)
execute if data storage shop:tmp e{ci:""} run scoreboard players operation @s shop.money += #p shop.tmp
execute unless data storage shop:tmp e{ci:""} if score #p shop.tmp matches 1.. run function shop:sys/pay_item with storage shop:tmp e
$tellraw @s [{"text":"판매: ","color":"gold"},{"text":'$(name) ×$(count)',"color":"white"}]
playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 0.8 0.9
""")
    p.fn("shop:sys/pay_item", "$give @s $(ci) $(sell)")
    p.fn("shop:sys/deliver", """
execute if data storage shop:tmp e.fn run return run function shop:sys/deliver_fn with storage shop:tmp e
function shop:sys/deliver_give with storage shop:tmp e
""")
    p.fn("shop:sys/deliver_give", "$give @s $(item) $(count)")
    p.fn("shop:sys/deliver_fn", "$function $(fn)")
    _tinp_goods(p)
    # ---- admin
    p.fn("shop:add", """
$data remove storage shop:data items[{shop:"$(shop)",name:'$(name)'}]
$data modify storage shop:data items append value {shop:"$(shop)",name:'$(name)',item:'$(item)',count:$(count),buy:$(buy),sell:$(sell)}
$tellraw @s [{"text":"상점 $(shop)에 추가: ","color":"green"},{"text":'$(name)',"color":"white"}]
""")
    p.fn("shop:remove", "$data remove storage shop:data items[{shop:\"$(shop)\",name:'$(name)'}]")
    p.fn("shop:clear", "$data remove storage shop:data items[{shop:\"$(shop)\"}]")
    p.fn("shop:title", """
$data remove storage shop:data titles[{shop:"$(shop)"}]
$data modify storage shop:data titles append value {shop:"$(shop)",text:'$(text)'}
""")
    p.fn("shop:currency_score", """
$data modify storage shop:cfg cur set value {item:"",name:'$(name)'}
$scoreboard objectives modify shop.money displayname {"text":"$(name)","color":"gold","bold":true}
""")
    p.fn("shop:currency_item", "$data modify storage shop:cfg cur set value {item:'$(item)',name:'$(name)'}")
    p.fn("shop:npc", """
$summon minecraft:villager ~ ~ ~ {NoAI:1b,Invulnerable:1b,PersistenceRequired:1b,Silent:1b,Tags:["shop.npcv"],CustomName:{text:'$(name)',color:"gold"},CustomNameVisible:1b}
summon minecraft:interaction ~ ~ ~ {width:1.0f,height:2.1f,response:1b,Tags:["shop.npc"]}
$summon minecraft:marker ~ ~ ~ {Tags:["shop.npcm"],data:{shop:"$(shop)"}}
""")
    p.fn("shop:npc_remove", """
kill @e[type=minecraft:villager,tag=shop.npcv,distance=..2,sort=nearest,limit=1]
kill @e[type=minecraft:interaction,tag=shop.npc,distance=..2,sort=nearest,limit=1]
kill @e[type=minecraft:marker,tag=shop.npcm,distance=..2,sort=nearest,limit=1]
""")
    p.fn("shop:show_money", "scoreboard objectives setdisplay sidebar shop.money")
    p.fn("shop:hide_money", "scoreboard objectives setdisplay sidebar")
    _help(p, "shop", "상점", [
        ('/function shop:add {shop:"main",name:"다이아 검",item:"minecraft:diamond_sword",count:1,buy:100,sell:40}', "물건 추가 · buy/sell 을 -1로 하면 그쪽은 막힘"),
        ('/function shop:open {shop:"main"}', "상점 열기 (플레이어로 실행) · 누구나 /trigger shop.open 으로 main 상점"),
        ('/function shop:npc {shop:"main",name:"상인"}', "지금 위치에 상인 · 우클릭하면 상점 · shop:npc_remove 로 지우기"),
        ('/function shop:title {shop:"main",text:"무기 상점"}', "상점 창 제목"),
        ('/function shop:remove {shop:"main",name:"다이아 검"}', "물건 빼기 · shop:clear {shop:\"main\"} 는 전부"),
        ('/function shop:currency_score {name:"코인"}', "화폐 = 점수판 shop.money (기본)"),
        ('/function shop:currency_item {item:"minecraft:emerald",name:"에메랄드"}', "화폐 = 아이템"),
        ("/scoreboard players add <플레이어> shop.money 100", "돈 주기 · shop:show_money 사이드바"),
        ('/function shop:add_tinp {shop:"main",id:12,buy:300,sell:100}', "There Is No Player 무기·투척물·보급품을 번호로 추가 (이름·탄약 자동)"),
        ("/function shop:tinp_ids", "There Is No Player 물건 번호 목록 · shop:sys/tinp_preset 은 무기 상점 예시"),
    ])


# ====================================================================== feedback + settings panels
# TINP turns send_command_feedback off, so every public command says what it did itself.
def _tinp_goods(p):
    """shop:add_tinp {shop,id,buy,sell}: goods from There Is No Player by item number (needs the TINP pack to deliver)."""
    from weapons import WEAPONS, TOOLS, CLASS_KO
    import dp_items
    goods = [(w.id, w.ko, f"tinp:give/w{w.id}") for w in WEAPONS]
    goods += [(t[0], t[2], f"tinp:give/t{t[0]}") for t in TOOLS]
    goods += [(sid, f"{CLASS_KO[c]} 탄약 ×{n}", f"tinp:give/s{sid}") for sid, c, n in dp_items.AMMO]
    goods += [(v[0], v[2], f"tinp:give/s{v[0]}") for v in dp_items.VESTS]
    goods += [(dp_items.HELMET, "방탄 헬멧", f"tinp:give/s{dp_items.HELMET}"), (dp_items.HEART, "생명의 심장", f"tinp:give/s{dp_items.HEART}"),
              (dp_items.MEDKIT, "구급 상자", f"tinp:give/s{dp_items.MEDKIT}")] + [(z[0], f"자기장 방호복 {z[1]}초", f"tinp:give/s{z[0]}") for z in dp_items.ZSUITS]
    # 2026-12-15: helmet levels and heart sizes (held ids 201..206)
    goods += [(h[1], f"{h[2]} Lv{h[0]}", f"tinp:give/s{h[1]}") for h in dp_items.HELMS if h[1] != dp_items.HELMET]
    goods += [(h[0], h[2], f"tinp:give/s{h[0]}") for h in dp_items.HEARTS if h[0] != dp_items.HEART]
    for gid, name, fn in goods:
        p.fn(f"shop:sys/tw/{gid}", f"data modify storage shop:tmp w set value {{name:'{name}',fn:'{fn}',item:'minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{gid}}}]',count:1}}")
    p.fn("shop:add_tinp", """
data remove storage shop:tmp w
$scoreboard players set #id shop.tmp $(id)
execute unless score #id shop.tmp matches 1..119 unless score #id shop.tmp matches 252..349 unless score #id shop.tmp matches 246..251 unless score #id shop.tmp matches 160..198 unless score #id shop.tmp matches 201..206 run return run tellraw @s {"text":"그런 번호가 없어요 · /function shop:tinp_ids","color":"red"}
$function shop:sys/tw/$(id)
$data modify storage shop:tmp w.shop set value "$(shop)"
$data modify storage shop:tmp w.buy set value $(buy)
$data modify storage shop:tmp w.sell set value $(sell)
function shop:sys/add_w with storage shop:tmp w
""")
    p.fn("shop:sys/add_w", """
$data remove storage shop:data items[{shop:"$(shop)",name:'$(name)'}]
data modify storage shop:data items append from storage shop:tmp w
""")
    rows = []
    for lo, hi, lab in ((1, 119, "무기"), (252, 349, "무기"), (246, 251, "투척물"), (160, 198, "보급품"), (201, 206, "보급품")):
        part = [f"{gid} {name}" for gid, name, fn in goods if lo <= gid <= hi]
        rows.append("tellraw @s " + json.dumps([{"text": lab + ": ", "color": "aqua", "bold": True}, {"text": " · ".join(part), "color": "white"}], ensure_ascii=False))
    p.fn("shop:tinp_ids", "\n".join(rows))
    preset = [(1, 0, 0), (5, 200, 60), (12, 300, 100), (17, 400, 120), (24, 500, 150), (31, 450, 140), (40, 700, 200),
              (46, 500, 150), (101, 150, 40), (103, 100, 30), (188, 250, 80), (192, 150, 50), (194, 80, -1)]
    p.fn("shop:sys/tinp_preset", "\n".join(
        f'function shop:add_tinp {{shop:"main",id:{gid},buy:{b},sell:{s}}}' for gid, b, s in preset if any(g[0] == gid for g in goods)) +
        '\nfunction shop:title {shop:"main",text:"무기 상점"}')


def _msg(text, color="green"):
    return "tellraw @s " + json.dumps({"text": text, "color": color}, ensure_ascii=False)


FEEDBACK = {
    "timer:stop": '$tellraw @s {"text":"타이머 $(name) 지움","color":"yellow"}',
    "timer:pause": '$tellraw @s {"text":"타이머 $(name) 일시정지","color":"yellow"}',
    "timer:resume": '$tellraw @s {"text":"타이머 $(name) 다시 진행","color":"green"}',
    "timer:add": '$tellraw @s {"text":"타이머 $(name) 에 $(sec)초 더함","color":"green"}',
    "timer:label": '$tellraw @s {"text":"타이머 $(name) 이름: $(text)","color":"green"}',
    "timer:hide": '$tellraw @s {"text":"타이머 $(name) 보스바 숨김","color":"yellow"}',
    "timer:show": '$tellraw @s {"text":"타이머 $(name) 보스바 보임","color":"green"}',
    "timer:start": '$tellraw @s {"text":"타이머 $(name) 시작: $(sec)초","color":"green"}',
    "timer:stopwatch": '$tellraw @s {"text":"스톱워치 $(name) 시작","color":"green"}',
    "kd:stop": _msg("킬·데스: 모든 조건을 껐어요", "yellow"),
    "kd:reset": _msg("킬·데스를 0으로 돌렸어요"),
    "kd:kill_goal": '$tellraw @s {"text":"목표 킬: $(kills)킬을 처음 채운 사람이 명령을 실행해요","color":"green"}',
    "kd:death_goal": '$tellraw @s {"text":"탈락 조건: $(deaths)번 죽으면 탈락","color":"green"}',
    "kd:players_left": '$tellraw @s {"text":"생존 조건: $(players)명 이하가 남으면 명령 실행 (kd:start 로 참가자를 정하세요)","color":"green"}',
    "kd:teams_left": '$tellraw @s {"text":"팀 생존 조건: $(teams)팀 이하가 남으면 명령 실행","color":"green"}',
    "kd:clear": _msg("킬·데스: 설정을 모두 지웠어요", "yellow"),
    "kd:streak_goal": '$tellraw @s {"text":"연속 킬 조건: 죽지 않고 $(kills)킬을 처음 채운 사람이 명령을 실행해요","color":"green"}',
    "kd:team_kill_goal": '$tellraw @s {"text":"팀 킬 조건: 팀 합계 $(kills)킬을 처음 채운 팀이 우승 (사이드바: kd:show_teams)","color":"green"}',
    "kd:time_limit": '$tellraw @s {"text":"시간 제한: $(sec)초 · kd:start 때부터 셈, 끝나면 최다 킬 우승","color":"green"}',
    "kd:show_streak": _msg("사이드바: 연속 킬"),
    "kd:show_teams": _msg("사이드바: 팀 킬"),
    "kd:join": 'tellraw @a [{"selector":"@s","color":"white"},{"text":" 참가","color":"green"}]',
    "kd:out": 'tellraw @a [{"selector":"@s","color":"white"},{"text":" 탈락","color":"red"}]',
    "kd:revive": 'tellraw @a [{"selector":"@s","color":"white"},{"text":" 부활","color":"green"}]',
    "kd:show_kills": _msg("사이드바: 킬"),
    "kd:show_deaths": _msg("사이드바: 데스"),
    "kd:hide": _msg("사이드바 숨김", "yellow"),
    "kd:tab_kills": _msg("탭 목록: 킬"),
    "shop:remove": '$tellraw @s {"text":"상점 $(shop)에서 뺌: $(name)","color":"yellow"}',
    "shop:clear": '$tellraw @s {"text":"상점 $(shop)을 비웠어요","color":"yellow"}',
    "shop:title": '$tellraw @s {"text":"상점 $(shop) 제목: $(text)","color":"green"}',
    "shop:currency_score": '$tellraw @s {"text":"화폐: 점수판 shop.money ($(name))","color":"green"}',
    "shop:currency_item": '$tellraw @s {"text":"화폐: $(item) ($(name))","color":"green"}',
    "shop:npc": '$tellraw @s {"text":"상인을 세웠어요 (상점 $(shop)) · 우클릭하면 열려요","color":"green"}',
    "shop:npc_remove": _msg("가장 가까운 상인을 지웠어요", "yellow"),
    "shop:show_money": _msg("사이드바: 돈"),
    "shop:add_tinp": '$tellraw @s {"text":"상점 $(shop)에 TINP 물건 $(id)번 추가","color":"green"}',
    "timer:border": '$tellraw @s {"text":"자기장: $(sec)초 동안 $(size)칸까지 줄어들어요","color":"green"}',
    "timer:border_here": '$tellraw @s {"text":"자기장 중심 = 여기 · $(sec)초 동안 $(size)칸까지","color":"green"}',
    "shop:hide_money": _msg("사이드바 숨김", "yellow"),
}


def _feedback(p, ns):
    for name, line in FEEDBACK.items():
        if not name.startswith(ns + ":"):
            continue
        rel = f"data/{ns}/function/{name.split(':', 1)[1]}.mcfunction"
        p.files[rel] = p.files[rel] + line + "\n"


# ---------------------------------------------------------------- mode description in chat (2026-12-15 user request)
# When a game starts (map known) the pack prints: mode, imported version, map, map size, win condition, text.
# 2026-12-15 (user decision): small 64 · medium 128 · large 256 (new) · huge 512 (battle royale)
MAP_SIZES = {"q": "소형 [64x64]", "m": "중형 [128x128]", "l": "대형 [256x256]", "b": "초대형 [512x512]"}


def mode_desc(p, fn, title, ver, win, texts):
    """Macro function fn (with storage ds: key, sz) that tellraws the description to everyone.
    win = (label, text) or (label, (score_holder, objective))."""
    def lab(k, v):
        return [{"text": f"{k} : ", "color": "gray"}, v]
    lines = [[{"text": "━━━━━━━━━━━━━━━━━━━━", "color": "gold"}],
             lab("모드", {"text": title, "color": "gold", "bold": True})]
    if ver:
        lines.append(lab("가져온 버전", {"text": ver, "color": "aqua"}))
    lines.append(lab("맵", {"translate": "tinp.map.$(key)", "fallback": "$(ko)", "color": "white"}))
    lines.append(lab("맵 크기", {"text": "$(sz)", "color": "white"}))
    k, v = win
    val = ({"score": {"name": v[0], "objective": v[1]}, "color": "yellow", "bold": True} if isinstance(v, tuple)
           else {"text": v, "color": "yellow"})
    lines.append(lab(k, val))
    lines += [[{"text": t, "color": "white"}] for t in texts]
    lines.append([{"text": "━━━━━━━━━━━━━━━━━━━━", "color": "gold"}])
    out = []
    for l in lines:
        s = "tellraw @a " + json.dumps(l, ensure_ascii=False)
        out.append(("$" + s) if "$(" in s else s)
    p.fn(fn, "\n".join(out))


def desc_prep(storage):
    """Commands that put the current map's key and size text into <storage> ds."""
    return "\n".join([f"data modify storage {storage} ds.key set from storage tinp:map cur.key",
                      f'data modify storage {storage} ds.ko set value ""',
                      f"data modify storage {storage} ds.ko set from storage tinp:map cur.ko",
                      f'data modify storage {storage} ds.sz set value "{MAP_SIZES["m"]}"'] +
                     [f'execute if data storage tinp:map cur{{kind:"{k}"}} run data modify storage {storage} ds.sz set value "{v}"'
                      for k, v in MAP_SIZES.items() if k != "m"])


def _panel(p, ns, title, rows):
    """ESC menu / quick actions button -> a settings dialog. rows: (label, command, color)."""
    acts = [{"label": {"text": lab, "color": col}, "width": 150,
             "action": {"type": "minecraft:run_command", "command": cmd}} for lab, cmd, col in rows]
    p.json(f"data/{ns}/dialog/panel.json", {
        "type": "minecraft:multi_action", "title": {"text": title, "color": "aqua", "bold": True},
        "external_title": {"text": title},
        "body": [{"type": "minecraft:plain_message", "width": 310,
                  "contents": {"text": "버튼으로 바로 쓰기 · 세부 설정은 도움말의 명령으로", "color": "gray"}}],
        "columns": 2, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": acts, "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}})
    # 2026-12-15: ESC only; the G key is TINP's password-locked admin list (#tinp:admin)
    p.json("data/minecraft/tags/dialog/pause_screen_additions.json", {"values": [f"{ns}:panel"]})


def timer_panel(p):
    p.fn("timer:sys/end_msg", """
title @a times 5 50 15
title @a title {"text":"시간 종료","color":"red","bold":true}
playsound minecraft:block.note_block.bell master @a ~ ~ ~ 1 0.7
""")
    rows = [(f"⏳ {m}분 타이머", f'/function timer:start {{name:"game",sec:{m * 60},cmd:"function timer:sys/end_msg"}}', "yellow")
            for m in (1, 3, 5, 10)]
    rows += [(f"🔴 자기장 {m}분", f'/function timer:border {{size:24,sec:{m * 60}}}', "red") for m in (5, 10, 15, 20, 25)]
    rows += [("🔴 자기장 멈춤 · 풀기", "/function timer:border_stop", "gray")]
    rows += [("⏸ 일시정지", '/function timer:pause {name:"game"}', "white"),
             ("▶ 다시 진행", '/function timer:resume {name:"game"}', "white"),
             ("+30초", '/function timer:add {name:"game",sec:30}', "green"),
             ("✖ 타이머 지우기", '/function timer:stop {name:"game"}', "red"),
             ("⏱ 스톱워치 시작", '/function timer:stopwatch {name:"watch"}', "aqua"),
             ("⏱ 멈추고 기록", '/function timer:stop_watch {name:"watch"}', "aqua"),
             ("✖ 스톱워치 지우기", '/function timer:stop {name:"watch"}', "red"),
             ("? 명령어 도움말", "/function timer:help", "gray")]
    _panel(p, "timer", "타이머 · 스톱워치", rows)
    p.fn("timer:border", """
worldborder damage amount 1
worldborder damage buffer 0
worldborder warning distance 8
$worldborder set $(size) $(sec)s
$function timer:start {name:"zone",sec:$(sec),cmd:"function timer:sys/zone_end"}
data modify storage timer:data list[{name:"zone"}].label set value '자기장'
bossbar set timer:zone color red
tellraw @a {"text":"자기장이 줄어들기 시작합니다","color":"red","bold":true}
playsound minecraft:entity.wither.spawn master @a ~ ~ ~ 0.6 1.2
""")
    p.fn("timer:border_here", """
execute store result storage timer:tmp bc.x int 1 run data get entity @s Pos[0]
execute store result storage timer:tmp bc.z int 1 run data get entity @s Pos[2]
function timer:sys/border_center with storage timer:tmp bc
$function timer:border {size:$(size),sec:$(sec)}
""")
    p.fn("timer:sys/border_center", "$worldborder center $(x) $(z)")
    p.fn("timer:border_stop", """
function timer:sys/remove {name:"zone"}
worldborder set 59999968
tellraw @s {"text":"자기장을 풀었어요","color":"yellow"}
""")
    p.fn("timer:sys/zone_end", """
title @a times 5 50 15
title @a title {"text":"최종 구역","color":"red","bold":true}
playsound minecraft:block.note_block.bell master @a ~ ~ ~ 1 0.7
""")


def kd_panel(p):
    p.fn("kd:sys/win_msg", """
title @a times 5 60 20
title @a title [{"selector":"@s","color":"gold","bold":true}]
title @a subtitle {"text":"목표 킬 달성 · 우승!","color":"yellow"}
playsound minecraft:ui.toast.challenge_complete master @a ~ ~ ~ 1 1
""")
    p.fn("kd:sys/out_msg", """
gamemode spectator @s
tellraw @a [{"selector":"@s","color":"white"},{"text":" 탈락","color":"red"}]
""")
    p.fn("kd:sys/last_msg", """
title @a times 5 60 20
title @a title {"text":"게임 끝","color":"gold","bold":true}
title @a subtitle [{"text":"생존: ","color":"gray"},{"selector":"@a[tag=kd.alive]","color":"yellow"}]
playsound minecraft:ui.toast.challenge_complete master @a ~ ~ ~ 1 1
""")
    p.fn("kd:sys/streak_msg", """
title @a times 5 60 20
title @a title [{"selector":"@s","color":"gold","bold":true}]
title @a subtitle {"text":"연속 킬 달성 · 우승!","color":"yellow"}
playsound minecraft:ui.toast.challenge_complete master @a ~ ~ ~ 1 1
""")
    p.fn("kd:sys/team_msg", """
title @a times 5 60 20
title @a title [{"selector":"@a[tag=kd.win]","color":"gold","bold":true}]
title @a subtitle {"text":"팀 목표 킬 달성 · 우승!","color":"yellow"}
playsound minecraft:ui.toast.challenge_complete master @a ~ ~ ~ 1 1
""")
    p.fn("kd:sys/time_msg", """
title @a times 5 60 20
title @a title {"text":"시간 종료","color":"gold","bold":true}
title @a subtitle [{"text":"최다 킬: ","color":"gray"},{"selector":"@a[tag=kd.win]","color":"yellow"}]
playsound minecraft:ui.toast.challenge_complete master @a ~ ~ ~ 1 1
""")
    # 2026-12-14: one sub-menu per condition, preset buttons + a number field (any value up to the limit)
    subs = [
        ("kills", "🏆 먼저 N킬 우승", "가장 먼저 목표 킬을 채운 사람이 우승",
         [(f"{k}킬", f'/function kd:kill_goal {{kills:{k},cmd:"function kd:sys/win_msg"}}') for k in (5, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200)],
         '/function kd:kill_goal {kills:$(n),cmd:"function kd:sys/win_msg"}', "킬 수 (1–99999)"),
        ("deaths", "☠ 목숨 (N번 죽으면 탈락)", "정한 횟수만큼 죽으면 관전으로 탈락",
         [(f"{d}번", f'/function kd:death_goal {{deaths:{d},cmd:"function kd:sys/out_msg"}}') for d in (1, 2, 3, 5, 7, 10, 15, 20, 30, 50)],
         '/function kd:death_goal {deaths:$(n),cmd:"function kd:sys/out_msg"}', "죽는 횟수 (1–99999)"),
        ("alive", "👤 마지막 N명 생존 → 끝", "살아남은 사람이 이 수 이하가 되면 게임 끝 (목숨 조건과 같이 쓰세요)",
         [(f"{n}명", f'/function kd:players_left {{players:{n},cmd:"function kd:sys/last_msg"}}') for n in (1, 2, 3, 4, 5, 8, 10)],
         '/function kd:players_left {players:$(n),cmd:"function kd:sys/last_msg"}', "남는 인원 (1–99999)"),
        ("streak", "🔥 연속 킬 우승", "죽지 않고 연달아 목표 킬을 채운 사람이 우승",
         [(f"{k}연속", f'/function kd:streak_goal {{kills:{k},cmd:"function kd:sys/streak_msg"}}') for k in (3, 5, 7, 10, 15, 20, 25, 30)],
         '/function kd:streak_goal {kills:$(n),cmd:"function kd:sys/streak_msg"}', "연속 킬 (1–99999)"),
        ("time", "⏱ 시간 제한 (최다 킬 우승)", "시간이 끝나면 킬이 가장 많은 사람이 우승 · 게임 시작 때부터 셈",
         [(f"{m}분", f'/function kd:time_limit {{sec:{m * 60},cmd:"function kd:sys/time_msg"}}') for m in (1, 3, 5, 10, 15, 20, 30, 45, 60, 90, 120)],
         '/function kd:time_limit {sec:$(n),cmd:"function kd:sys/time_msg"}', "초 (1–86400)"),
    ]
    rows = [("▶ 게임 시작 (킬·데스 0)", "/function kd:start", "green"),
            ("📋 지금 조건 보기", "/function kd:status", "aqua")]
    for key, title, body, presets, tpl, lab in subs:
        acts = [{"label": {"text": l, "color": "white"}, "width": 90,
                 "action": {"type": "minecraft:run_command", "command": c}} for l, c in presets]
        acts.append({"label": {"text": "✔ 직접 입력한 수로", "color": "green"}, "width": 190,
                     "action": {"type": "minecraft:dynamic/run_command", "template": tpl}})
        p.json(f"data/kd/dialog/{key}.json", {
            "type": "minecraft:multi_action", "title": {"text": title, "color": "aqua", "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": body, "color": "gray"}}],
            "inputs": [{"type": "minecraft:text", "key": "n", "label": {"text": lab}, "width": 200, "max_length": 6}],
            "columns": 4, "pause": False, "after_action": "close", "can_close_with_escape": True,
            "actions": acts, "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}})
        p.fn(f"kd:ui/{key}", f"dialog show @s kd:{key}")
        rows.append((title + " ▸", f"/function kd:ui/{key}", "gold"))
    p.json("data/kd/dialog/teamkills.json", {
        "type": "minecraft:multi_action", "title": {"text": "⚔ 팀 합계 킬 우승", "color": "aqua", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": {"text": "두 팀의 이름과 목표 킬을 쓰세요 (팀이 더 많으면 kd:team_kill_goal 명령)", "color": "gray"}}],
        "inputs": [{"type": "minecraft:text", "key": "a", "label": {"text": "팀 1 이름"}, "width": 200, "max_length": 32, "initial": "red"},
                   {"type": "minecraft:text", "key": "b", "label": {"text": "팀 2 이름"}, "width": 200, "max_length": 32, "initial": "blue"},
                   {"type": "minecraft:text", "key": "n", "label": {"text": "팀 합계 킬 (1–99999)"}, "width": 200, "max_length": 6, "initial": "50"}],
        "columns": 1, "pause": False, "after_action": "close", "can_close_with_escape": True,
        "actions": [{"label": {"text": "✔ 정하기", "color": "green"}, "width": 200,
                     "action": {"type": "minecraft:dynamic/run_command", "template": "/function kd:team_kill_goal2 {kills:$(n),a:\"$(a)\",b:\"$(b)\"}"}}],
        "exit_action": {"label": {"text": "닫기", "color": "gray"}, "width": 200}})
    p.fn("kd:ui/teamkills", "dialog show @s kd:teamkills")
    rows += [("⚔ 팀 합계 킬 우승 ▸", "/function kd:ui/teamkills", "gold"),
             ("✖ 조건 모두 끄기", "/function kd:clear", "red"),
             ("사이드바: 킬", "/function kd:show_kills", "white"),
             ("사이드바: 데스", "/function kd:show_deaths", "white"),
             ("사이드바: 연속 킬", "/function kd:show_streak", "white"),
             ("사이드바: 팀 킬", "/function kd:show_teams", "white"),
             ("사이드바 숨기기", "/function kd:hide", "white"),
             ("? 명령어 도움말", "/function kd:help", "gray")]
    _panel(p, "kd", "킬 · 데스 · 생존", rows)


def shop_panel(p):
    p.fn("shop:sys/sample", """
function shop:add {shop:"main",name:"빵",item:"minecraft:bread",count:8,buy:10,sell:4}
function shop:add {shop:"main",name:"철 검",item:"minecraft:iron_sword",count:1,buy:50,sell:20}
function shop:add {shop:"main",name:"다이아몬드",item:"minecraft:diamond",count:1,buy:100,sell:60}
function shop:add {shop:"main",name:"황금 사과",item:"minecraft:golden_apple",count:1,buy:80,sell:-1}
function shop:add {shop:"main",name:"화살",item:"minecraft:arrow",count:16,buy:15,sell:-1}
""")
    rows = [("🛒 상점 열기", "/trigger shop.open", "gold"),
            ("💰 나에게 100 코인", "/scoreboard players add @s shop.money 100", "yellow"),
            ("예시 물건 5개 넣기", "/function shop:sys/sample", "green"),
            ("상인 세우기 (여기)", '/function shop:npc {shop:"main",name:"상인"}', "green"),
            ("🔫 TINP 무기 상점 예시", "/function shop:sys/tinp_preset", "aqua"),
            ("🔫 TINP 물건 번호", "/function shop:tinp_ids", "aqua"),
            ("가까운 상인 지우기", "/function shop:npc_remove", "red"),
            ("사이드바: 돈", "/function shop:show_money", "white"),
            ("사이드바 숨기기", "/function shop:hide_money", "white"),
            ("? 명령어 도움말", "/function shop:help", "gray")]
    _panel(p, "shop", "상점", rows)


PANELS = {"timer": timer_panel, "kd": kd_panel, "shop": shop_panel}
import extra2
import extra3  # noqa: E402  (rtp, zone, bomb, mode)
PACKS.update(extra2.PACKS)
PANELS.update(extra2.PANELS)
FEEDBACK.update(extra2.FEEDBACK)
BUILDERS = {"rtp": extra2.rtp, "zone": extra2.zone, "bomb": extra2.bomb, "mode": extra2.mode, "tmap": extra2.tmap}
PACKS.update(extra3.PACKS)
PANELS.update(extra3.PANELS)
BUILDERS["bot"] = extra3.bot
import extra4  # noqa: E402  (infection, 2026-12-14)
PACKS.update(extra4.PACKS)
PANELS.update(extra4.PANELS)
FEEDBACK.update(extra4.FEEDBACK)
BUILDERS["inf"] = extra4.inf
import extra5  # noqa: E402  (conquest, 2026-12-15)
PACKS.update(extra5.PACKS)
PANELS.update(extra5.PANELS)
FEEDBACK.update(extra5.FEEDBACK)
BUILDERS["cq"] = extra5.cq
import extra6  # noqa: E402  (defense VS 언데드, 2026-12-15)
PACKS.update(extra6.PACKS)
PANELS.update(extra6.PANELS)
FEEDBACK.update(extra6.FEEDBACK)
BUILDERS["df"] = extra6.df
import extra7  # noqa: E402  (variant modes vx, 2026-12-16 - a separate zip, also next to the final editions)
PACKS.update(extra7.PACKS)
PANELS.update(extra7.PANELS)
FEEDBACK.update(extra7.FEEDBACK)
BUILDERS["vx"] = extra7.vx


# ====================================================================== build
def build(out_dir, metas=()):
    extra2.METAS[:] = list(metas)
    made = []
    for ns, fn in [("timer", timer), ("kd", kd), ("shop", shop)] + list(BUILDERS.items()):
        zname = PACKS[ns][0]
        pk = Pack(os.path.join(out_dir, "extra", ns))
        fn(pk)
        PANELS[ns](pk)
        _feedback(pk, ns)
        pk.write()
        zp = os.path.join(out_dir, zname)
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(pk.files):
                z.write(os.path.join(pk.root, rel), rel)
        made.append((zname, len(pk.files)))
    return made
