"""Infection pack (TINP_Infection_datapack, needs There Is No Player). Added 2026-12-14 (user request).

Citizens vs zombies on a random medium map.
- inf:start: stops a mode-pack game (if any), builds a random medium map (tinp:arena/go with #maprand 1).
- Prep (#psec, default 20 s): everybody is a citizen with a random primary / pistol / melee weapon and one random
  gadget (a TINP skill: heal drone 74, smoke 46, poison dart 71, poison gas 60, grappling hook 36).
- Then 1 host per #hper players (default 8, at least 1). The host is invulnerable for the whole game (Resistance V),
  has a random melee weapon, a ranged weapon with 3 rounds in total and 3 random one-use skills (one after another:
  when the skill in slot 8 is used, the next one comes 3 s later).
- A citizen who dies becomes a zombie (respawns at once). A zombie who dies waits #rsec seconds (default 5) as a
  spectator, then respawns. Zombies: random melee weapon, 40 HP, Speed I, Jump Boost I.
- Zombies win when no citizen is left; citizens win when the time (#gmin minutes, default 5) runs out.
Teams: vanilla teams inf_h / inf_z (friendly fire off) and TINP t.team 1 / 2, so bullets, explosions and skills skip
teammates. TINP #kitmode 4 = gear comes from this pack (the TINP menu cannot hand out weapons or supplies).
States #st inf.tmp: 0 off, 1 building the map, 2 prep, 3 running, 4 ended.
"""
import weapons
import dp_skills
from extra import _base, _help, _panel, mode_desc, desc_prep

PACKS = {"inf": ("TINP_Infection_datapack.zip", "TINP VS 플레이어 (좀비 vs 시민)", "/function inf:help")}

MELEE = [w.id for w in weapons.WEAPONS if w.cls == "melee"]
PRIMARY = [w.id for w in weapons.WEAPONS if w.cls in ("smg", "rifle", "dmr", "sniper", "shotgun", "lmg")]
PISTOL = [w.id for w in weapons.WEAPONS if w.cls == "pistol"]
HOSTGUN = [w for w in weapons.WEAPONS if w.cls in ("sniper", "dmr", "shotgun")]
GADGETS = [74, 46, 71, 60, 36]
HOST_SKILLS = [9, 11, 13, 15, 18, 19, 20, 24, 27, 39, 40, 44, 47, 48, 49, 50, 51, 52, 53, 56, 57, 61, 62, 64, 65, 68,
               69, 75, 76]
_have = {s[0] for s in dp_skills.SKILLS}
assert all(n in _have for n in GADGETS + HOST_SKILLS)


def _rand(p, name, ids, fn):
    """function inf:<name>: a random entry of ids, each handled by the command fn(id)."""
    lines = [f"execute store result score #r inf.tmp run random value 0..{len(ids) - 1}"]
    lines += [f"execute if score #r inf.tmp matches {i} run {fn(x)}" for i, x in enumerate(ids)]
    p.fn(f"inf:{name}", "\n".join(lines))


def inf(p):
    _base(p, "inf", *PACKS["inf"][1:])
    p.fn("inf:sys/load", """
scoreboard objectives add inf.tmp dummy
scoreboard objectives add bot.tmp dummy
scoreboard objectives add inf.dc deathCount
scoreboard objectives add inf.rt dummy
scoreboard objectives add inf.hs dummy
scoreboard objectives add inf.hw dummy
scoreboard objectives add inf.n dummy {"text":"감염","color":"dark_green","bold":true}
scoreboard players set #20 inf.tmp 20
scoreboard players set #60 inf.tmp 60
team add inf_h {"text":"시민","color":"aqua"}
team modify inf_h color aqua
team modify inf_h friendlyFire false
team add inf_z {"text":"감염체","color":"dark_green"}
team modify inf_z color dark_green
team modify inf_z friendlyFire false
execute unless score #init inf.tmp matches 1 run function inf:sys/first
""")
    p.fn("inf:sys/first", """
scoreboard players set #init inf.tmp 1
scoreboard players set #st inf.tmp 0
scoreboard players set #gmin inf.tmp 5
scoreboard players set #rsec inf.tmp 5
scoreboard players set #psec inf.tmp 20
scoreboard players set #hper inf.tmp 8
""")
    p.fn("inf:sys/call", "$function $(f)")
    p.fn("inf:sys/ping", "return 1")
    p.fn("inf:sys/tick", """
execute if score #st inf.tmp matches 1 run function inf:sys/t_build
execute if score #st inf.tmp matches 2..3 run function inf:sys/t_run
""")

    # ------------------------------------------------------------ start / map
    p.fn("inf:start", """
execute unless data storage tinp:map cur run return run tellraw @s {"text":"There Is No Player 데이터팩이 필요해요","color":"red"}
execute store result score #np inf.tmp if entity @a[gamemode=!spectator]
# alone: allowed when the bot pack's solo bot match is on (bots join as citizens) or bots are forced
execute if score #np inf.tmp matches 1 if score #auto bot.tmp matches 1 run scoreboard players set #np inf.tmp 2
execute if score #np inf.tmp matches 1 if score #force bot.tmp matches 1 run scoreboard players set #np inf.tmp 2
execute if score #np inf.tmp matches ..1 run return run tellraw @s {"text":"VS 플레이어는 2명 이상이 있어야 시작할 수 있어요 (혼자라면 TINP 메뉴의 🤖 봇에서 혼자일 때 봇을 켜 주세요)","color":"red"}
function inf:sys/call {f:"mode:sys/reset_all"}
function inf:sys/call {f:"bomb:stop"}
execute as @a run function inf:sys/reset_me
function inf:sys/flags_on
function inf:sys/call {f:"mode:lobby"}
scoreboard players set #st inf.tmp 1
scoreboard players set #maprand t.sys 1
function tinp:arena/go
scoreboard players set #maprand t.sys 0
title @a times 5 60 10
title @a title {"text":"🧟 VS 플레이어","color":"dark_green","bold":true}
title @a subtitle {"text":"중형 맵을 짓는 중 · 잠시 기다려 주세요","color":"gray"}
""")
    # TINP: skills on (gadgets / host skills), none from the menu, gear from this pack
    p.fn("inf:sys/flags_on", """
scoreboard players set #skfix t.sys 1
scoreboard players set #skon t.sys 1
scoreboard players set #dblc t.sys 1
scoreboard players set #sklock t.sys 0
scoreboard players set #kitmode t.sys 4
scoreboard players set #skpvp t.sys 0
function tinp:skill/double {on:0}
""")
    p.fn("inf:sys/t_build", """
execute if score #pend t.sys matches 1 run return 0
execute unless score #mapready t.sys matches 1 run return 0
function inf:sys/prep
""")
    # ------------------------------------------------------------ prep: everyone a citizen
    # mode description in chat (2026-12-15 user request)
    mode_desc(p, "inf:sys/desc_m", "VS 플레이어", "TINP v3 OB", ("승리 조건", "시간 내 생존 또는 전원 감염"),
              ["감염체로부터 생존하거나, 모든 생존자를 감염시키세요."])
    p.fn("inf:sys/desc", desc_prep("inf:tmp") + "\nfunction inf:sys/desc_m with storage inf:tmp ds")
    p.fn("inf:sys/prep", """
function inf:sys/desc
scoreboard players set #st inf.tmp 2
scoreboard players operation #tl inf.tmp = #psec inf.tmp
scoreboard players operation #tl inf.tmp *= #20 inf.tmp
scoreboard players reset * inf.n
execute as @a[gamemode=!spectator] run function inf:sys/join_h
bossbar remove inf:bar
bossbar add inf:bar {"text":"VS 플레이어 준비"}
bossbar set inf:bar color yellow
bossbar set inf:bar players @a
execute store result bossbar inf:bar max run scoreboard players get #tl inf.tmp
title @a times 5 60 10
title @a title {"text":"🙂 모두 시민","color":"aqua","bold":true}
title @a subtitle [{"text":"곧 숙주가 정해져요 · 흩어져서 무기를 챙기세요 · ","color":"gray"},{"score":{"name":"#psec","objective":"inf.tmp"},"color":"yellow"},{"text":"초","color":"gray"}]
""")
    p.fn("inf:sys/join_h", """
function inf:sys/reset_me
tag @s add inf.in
tag @s add inf.h
team join inf_h @s
scoreboard players set @s t.team 1
scoreboard players set @s inf.dc 0
tag @s remove md.lobby
tag @s remove md.inr
function tinp:arena/spawn
function inf:sys/kit_h
""")
    # ------------------------------------------------------------ running
    p.fn("inf:sys/t_run", """
execute as @a[scores={inf.dc=1..}] run function inf:sys/died
execute as @a[tag=inf.conv] run function inf:sys/conv_chk
execute as @a[tag=inf.rek] run function inf:sys/rek_chk
execute as @a[tag=inf.zw] run function inf:sys/zw_tick
execute as @a[tag=!inf.in] run function inf:sys/late
execute as @a[tag=inf.in,tag=md.lobby] run function inf:sys/back
execute as @a[tag=inf.host] run function inf:sys/host_tick
scoreboard players remove #tl inf.tmp 1
execute store result bossbar inf:bar value run scoreboard players get #tl inf.tmp
execute if score #st inf.tmp matches 2 if score #tl inf.tmp matches ..0 run return run function inf:sys/hosts
execute if score #t20 t.sys matches 0 run function inf:sys/second
""")
    p.fn("inf:sys/second", """
execute store result score #nh inf.tmp if entity @e[tag=inf.h]
execute store result score #nz inf.tmp if entity @e[tag=inf.z]
execute store result storage inf:tmp b.h int 1 run scoreboard players get #nh inf.tmp
execute store result storage inf:tmp b.z int 1 run scoreboard players get #nz inf.tmp
execute store result storage inf:tmp b.s int 1 run scoreboard players operation #sec inf.tmp = #tl inf.tmp
execute store result storage inf:tmp b.s int 1 run scoreboard players operation #sec inf.tmp /= #20 inf.tmp
execute if score #st inf.tmp matches 3 run function inf:sys/bar with storage inf:tmp b
execute if score #st inf.tmp matches 2 run function inf:sys/bar_prep with storage inf:tmp b
execute unless score #st inf.tmp matches 3 run return 0
execute if score #nh inf.tmp matches 0 run return run function inf:sys/win_z
execute if score #nz inf.tmp matches 0 run return run function inf:sys/win_h
execute if score #tl inf.tmp matches ..0 run function inf:sys/win_h
""")
    p.fn("inf:sys/bar", '$bossbar set inf:bar name [{"text":"🙂 시민 $(h)","color":"aqua"},{"text":"   ","color":"gray"},{"text":"🧟 감염체 $(z)","color":"green"},{"text":"   남은 시간 $(s)초","color":"gray"}]')
    p.fn("inf:sys/bar_prep", '$bossbar set inf:bar name [{"text":"VS 플레이어 준비 · 숙주가 정해지기까지 $(s)초","color":"yellow"}]')
    # ------------------------------------------------------------ hosts
    p.fn("inf:sys/hosts", """
scoreboard players set #st inf.tmp 3
execute store result score #nh inf.tmp if entity @e[tag=inf.h]
scoreboard players operation #nhost inf.tmp = #nh inf.tmp
scoreboard players operation #nhost inf.tmp /= #hper inf.tmp
execute if score #nhost inf.tmp matches ..0 run scoreboard players set #nhost inf.tmp 1
execute if score #nhost inf.tmp >= #nh inf.tmp run scoreboard players remove #nhost inf.tmp 1
execute if score #nhost inf.tmp matches ..0 run scoreboard players set #nhost inf.tmp 1
function inf:sys/host_pick
scoreboard players operation #tl inf.tmp = #gmin inf.tmp
scoreboard players operation #tl inf.tmp *= #20 inf.tmp
scoreboard players operation #tl inf.tmp *= #60 inf.tmp
execute store result bossbar inf:bar max run scoreboard players get #tl inf.tmp
bossbar set inf:bar color green
title @a times 5 60 10
title @a[tag=inf.h] title {"text":"숙주가 나타났다!","color":"red","bold":true}
title @a[tag=inf.h] subtitle [{"text":"감염되지 말고 ","color":"gray"},{"score":{"name":"#gmin","objective":"inf.tmp"},"color":"yellow"},{"text":"분 동안 살아남으세요","color":"gray"}]
tellraw @a [{"text":"☣ 숙주: ","color":"dark_green","bold":true},{"selector":"@e[tag=inf.host]","color":"red"}]
execute as @a at @s run playsound minecraft:entity.zombie_villager.converted master @s ~ ~ ~ 1 0.7
""")
    p.fn("inf:sys/host_pick", """
execute if score #nhost inf.tmp matches ..0 run return 0
scoreboard players remove #nhost inf.tmp 1
execute as @e[tag=inf.h,sort=random,limit=1] run function inf:sys/make_host
function inf:sys/host_pick
""")
    p.fn("inf:sys/make_host", """
execute unless entity @s[type=minecraft:player] run return run function inf:sys/call {f:"bot:inf/host"}
tag @s remove inf.h
tag @s add inf.z
tag @s add inf.host
team join inf_z @s
scoreboard players set @s t.team 2
function inf:sys/kit_host
title @s title {"text":"☣ 당신이 숙주","color":"dark_red","bold":true}
title @s subtitle {"text":"이번 게임 동안 무적 · 시민을 쓰러뜨려 감염시키세요","color":"gray"}
""")
    # ------------------------------------------------------------ deaths
    p.fn("inf:sys/died", """
scoreboard players set @s inf.dc 0
execute if entity @s[tag=inf.h] if score #st inf.tmp matches 3 run return run function inf:sys/infected
execute if entity @s[tag=inf.h] run return run tag @s add inf.rek
execute if entity @s[tag=inf.z] run function inf:sys/z_dead
""")
    p.fn("inf:sys/infected", """
tag @s remove inf.h
tag @s add inf.z
tag @s add inf.conv
team join inf_z @s
scoreboard players set @s t.team 2
scoreboard players add @s inf.n 0
tellraw @a [{"text":"☣ ","color":"dark_green"},{"selector":"@s","color":"white"},{"text":" 감염!","color":"green"}]
""")
    # respawned (TINP moved him to a random spot): zombie gear
    p.fn("inf:sys/conv_chk", """
execute store result score #hp inf.tmp run data get entity @s Health
execute if score #hp inf.tmp matches ..0 run return 0
tag @s remove inf.conv
function inf:sys/kit_z
title @s times 5 40 10
title @s title {"text":"🧟 감염됨","color":"dark_green","bold":true}
title @s subtitle {"text":"시민을 쓰러뜨려 감염시키세요","color":"gray"}
""")
    p.fn("inf:sys/rek_chk", """
execute store result score #hp inf.tmp run data get entity @s Health
execute if score #hp inf.tmp matches ..0 run return 0
tag @s remove inf.rek
function inf:sys/kit_h
""")
    p.fn("inf:sys/z_dead", """
gamemode spectator @s
tag @s add inf.zw
scoreboard players operation @s inf.rt = #rsec inf.tmp
scoreboard players operation @s inf.rt *= #20 inf.tmp
""")
    p.fn("inf:sys/zw_tick", """
scoreboard players remove @s inf.rt 1
scoreboard players operation #s inf.tmp = @s inf.rt
scoreboard players add #s inf.tmp 19
scoreboard players operation #s inf.tmp /= #20 inf.tmp
title @s actionbar [{"text":"🧟 부활까지 ","color":"green"},{"score":{"name":"#s","objective":"inf.tmp"},"color":"white","bold":true},{"text":"초","color":"green"}]
execute if score @s inf.rt matches 1.. run return 0
execute store result score #hp inf.tmp run data get entity @s Health
execute if score #hp inf.tmp matches ..0 run return 0
tag @s remove inf.zw
function tinp:arena/spawn
function inf:sys/kit_z
""")
    # joined in the middle: a zombie (prep: a citizen); back from the lobby: own role again
    p.fn("inf:sys/late", """
execute if score #st inf.tmp matches 2 run return run function inf:sys/join_h
tag @s add inf.in
tag @s add inf.z
team join inf_z @s
scoreboard players set @s t.team 2
tag @s remove md.lobby
tag @s remove md.inr
function tinp:arena/spawn
function inf:sys/kit_z
""")
    p.fn("inf:sys/back", """
tag @s remove md.lobby
tag @s remove md.inr
function tinp:arena/spawn
execute if entity @s[tag=inf.host] run return run function inf:sys/kit_host_re
execute if entity @s[tag=inf.z] run return run function inf:sys/kit_z
function inf:sys/kit_h
""")
    # ------------------------------------------------------------ kits
    _rand(p, "sys/g_melee", MELEE, lambda i: f"function tinp:give/w{i}")
    _rand(p, "sys/g_primary", PRIMARY, lambda i: f"function tinp:give/w{i}")
    _rand(p, "sys/g_pistol", PISTOL, lambda i: f"function tinp:give/w{i}")
    _rand(p, "sys/g_gadget", GADGETS, lambda n: f"function tinp:skill/equip_{n}")
    for w in HOSTGUN:
        a = min(3, w.mag)
        p.fn(f"inf:sys/hg/{w.id}", f"""
function tinp:give/w{w.id}
scoreboard players set @s t.a{w.id} {a}
scoreboard players set @s t.r{w.id} {3 - a}
""")
    _rand(p, "sys/g_hostgun", [w.id for w in HOSTGUN], lambda i: f"function inf:sys/hg/{i}")
    _rand(p, "sys/g_hostskill", HOST_SKILLS, lambda n: f"function tinp:skill/equip_{n}")
    p.fn("inf:sys/strip", """
clear @s
effect clear @s
function tinp:sup/reset
function tinp:skill/reset_state
function tinp:skill/remove
attribute @s minecraft:max_health modifier remove inf:zombie
attribute @s minecraft:max_health modifier remove inf:host
""")
    p.fn("inf:sys/kit_h", """
function inf:sys/strip
function inf:sys/g_melee
function inf:sys/g_primary
function inf:sys/g_pistol
function tinp:arena/give_menu
function inf:sys/g_gadget
effect give @s minecraft:saturation infinite 0 true
effect give @s minecraft:instant_health 1 10 true
""")
    p.fn("inf:sys/kit_z", """
function inf:sys/strip
function inf:sys/g_melee
function tinp:arena/give_menu
item replace entity @s armor.head with minecraft:zombie_head[minecraft:custom_data={tarm:1b},minecraft:enchantment_glint_override=false]
item replace entity @s armor.chest with minecraft:leather_chestplate[minecraft:dyed_color=3381555,minecraft:attribute_modifiers=[],minecraft:custom_data={tarm:1b}]
attribute @s minecraft:max_health modifier add inf:zombie 20 add_value
effect give @s minecraft:speed infinite 0 true
effect give @s minecraft:jump_boost infinite 0 true
effect give @s minecraft:saturation infinite 0 true
effect give @s minecraft:instant_health 1 10 true
""")
    p.fn("inf:sys/kit_host", """
function inf:sys/strip
function inf:sys/g_melee
function inf:sys/g_hostgun
function tinp:arena/give_menu
function inf:sys/host_effects
scoreboard players set @s inf.hs 2
scoreboard players set @s inf.hw 0
function inf:sys/host_skill
""")
    # back from the lobby: same look, no new gun or skills
    p.fn("inf:sys/kit_host_re", """
function inf:sys/g_melee
function tinp:arena/give_menu
function inf:sys/host_effects
function tinp:skill/item
""")
    p.fn("inf:sys/host_effects", """
item replace entity @s armor.head with minecraft:wither_skeleton_skull[minecraft:custom_data={tarm:1b}]
item replace entity @s armor.chest with minecraft:leather_chestplate[minecraft:dyed_color=6684672,minecraft:attribute_modifiers=[],minecraft:custom_data={tarm:1b}]
attribute @s minecraft:max_health modifier add inf:host 20 add_value
effect give @s minecraft:resistance infinite 4 true
effect give @s minecraft:speed infinite 0 true
effect give @s minecraft:saturation infinite 0 true
effect give @s minecraft:glowing infinite 0 true
effect give @s minecraft:instant_health 1 10 true
""")
    # one-use skill: one charge, never recharges (by time or kills)
    p.fn("inf:sys/host_skill", """
function inf:sys/g_hostskill
scoreboard players set @s t.skx 1
scoreboard players set @s t.skc 1
scoreboard players set @s t.skd 2000000000
scoreboard players set @s t.skq 2000000000
function tinp:skill/item
tellraw @s [{"text":"☣ 숙주 스킬 · 남은 다음 스킬 ","color":"dark_red"},{"score":{"name":"@s","objective":"inf.hs"},"color":"white"},{"text":"개","color":"dark_red"}]
""")
    # used (no charge left): the next one 3 s later
    p.fn("inf:sys/host_tick", """
scoreboard players set @s t.prot 5
execute unless score @s t.skc matches ..0 run return 0
execute unless score @s inf.hs matches 1.. run return 0
scoreboard players add @s inf.hw 1
execute if score @s inf.hw matches ..59 run return 0
scoreboard players set @s inf.hw 0
scoreboard players remove @s inf.hs 1
function inf:sys/host_skill
""")
    # ------------------------------------------------------------ end
    p.fn("inf:sys/win_z", """
scoreboard players set #st inf.tmp 4
function tinp:ev/off
title @a times 5 80 20
title @a title {"text":"🧟 감염체 승리","color":"dark_green","bold":true}
title @a subtitle {"text":"시민이 모두 감염됐어요","color":"gray"}
function inf:sys/ended
""")
    p.fn("inf:sys/win_h", """
scoreboard players set #st inf.tmp 4
function tinp:ev/off
title @a times 5 80 20
title @a title {"text":"🙂 시민 승리","color":"aqua","bold":true}
title @a subtitle [{"text":"살아남은 시민: ","color":"gray"},{"selector":"@e[tag=inf.h]","color":"white"}]
function inf:sys/ended
""")
    p.fn("inf:sys/ended", """
bossbar remove inf:bar
execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
schedule function inf:sys/finish 8s replace
""")
    p.fn("inf:sys/finish", """
execute unless score #st inf.tmp matches 4 run return 0
function inf:stop
""")
    # ending: everyone to the lobby (mode pack). The mode pack's "게임 끝내기" / "메인 로비로" call this too while an
    # infection game runs (2026-12-14: before, they left the game running and t_run pulled the player back).
    p.fn("inf:stop", """
function inf:sys/halt
function tinp:arena/new_game
function inf:sys/call {f:"mode:lobby"}
# a player dead at this moment would be sent back to the map by TINP's respawn (t.rsp): respawn in the lobby instead
tag @a[tag=md.lobby] remove t.rsp
""")
    # state only (no lobby): the mode pack calls this before starting one of its games
    p.fn("inf:sys/halt", """
scoreboard players set #st inf.tmp 0
bossbar remove inf:bar
execute as @a run function inf:sys/reset_me
scoreboard players set #kitmode t.sys 0
scoreboard players set #dblc t.sys 0
scoreboard players set #skfix t.sys 0
scoreboard players set #skon t.sys 0
execute if data storage tinp:map cur{kind:"b"} run scoreboard players set #skon t.sys 1
""")
    p.fn("inf:sys/reset_me", """
execute if entity @s[tag=inf.in,gamemode=spectator] run gamemode adventure @s
tag @s remove inf.in
tag @s remove inf.h
tag @s remove inf.z
tag @s remove inf.host
tag @s remove inf.conv
tag @s remove inf.rek
tag @s remove inf.zw
team leave @s
scoreboard players set @s t.team 0
attribute @s minecraft:max_health modifier remove inf:zombie
attribute @s minecraft:max_health modifier remove inf:host
effect clear @s minecraft:resistance
effect clear @s minecraft:glowing
effect clear @s minecraft:speed
effect clear @s minecraft:jump_boost
""")
    # ------------------------------------------------------------ settings
    for fn, var, arg, lo, hi in (("time", "#gmin", "min", 1, 60), ("respawn", "#rsec", "sec", 0, 120),
                                 ("prep", "#psec", "sec", 5, 300), ("hosts", "#hper", "per", 2, 64)):
        p.fn(f"inf:{fn}", f"""
scoreboard players set #in inf.tmp -1
$scoreboard players set #in inf.tmp $({arg})
execute unless score #in inf.tmp matches {lo}..{hi} run return run tellraw @s {{"text":"숫자는 {lo}부터 {hi}까지 써 주세요","color":"red"}}
scoreboard players operation {var} inf.tmp = #in inf.tmp
""")
    p.fn("inf:status", """
tellraw @s {"text":"── VS 플레이어 설정 ──","color":"dark_green"}
tellraw @s [{"text":"게임 시간 ","color":"gray"},{"score":{"name":"#gmin","objective":"inf.tmp"},"color":"white"},{"text":"분 · 감염체 부활 ","color":"gray"},{"score":{"name":"#rsec","objective":"inf.tmp"},"color":"white"},{"text":"초 · 준비 ","color":"gray"},{"score":{"name":"#psec","objective":"inf.tmp"},"color":"white"},{"text":"초 · 숙주 1명 / ","color":"gray"},{"score":{"name":"#hper","objective":"inf.tmp"},"color":"white"},{"text":"명","color":"gray"}]
""")
    _help(p, "inf", "VS 플레이어 (좀비 vs 시민)", [
        ("/function inf:start", "중형 맵을 무작위로 지어 시작 (2명 이상) · 모드 선택 팩의 게임은 멈춤"),
        ("/function inf:stop", "바로 끝내기"),
        ("규칙", "모두 시민으로 시작 → 준비 시간 뒤 숙주 등장 · 시민이 죽으면 감염체로 부활 · 감염체는 죽으면 잠시 뒤 부활"),
        ("승리", "시간이 끝날 때 시민이 남아 있으면 시민 승리 · 시민이 모두 감염되면 감염체 승리"),
        ("숙주", "게임 동안 무적 · 근접 무기 + 3발짜리 원거리 무기 + 무작위 스킬 3개(각 1회, 하나 쓰면 3초 뒤 다음 것)"),
        ("시민", "주무기 · 권총 · 근접 무기 + 치유 드론 · 연막 · 독침 · 독가스 · 그래플 훅 중 하나(스킬, 8번 칸)"),
        ("감염체", "근접 무기 · 체력 20칸 · 신속 · 점프 강화"),
        ('/function inf:time {min:5}', "게임 시간(분)"),
        ('/function inf:respawn {sec:5}', "감염체 부활 대기(초)"),
        ('/function inf:prep {sec:20}', "숙주가 나오기 전 준비 시간(초)"),
        ('/function inf:hosts {per:8}', "숙주 수: 몇 명마다 1명 (최소 1명)"),
        ("/function inf:status", "지금 설정 보기"),
    ])


def inf_panel(p):
    rows = [("▶ VS 플레이어 시작", "/function inf:start", "green"),
            ("■ 끝내기", "/function inf:stop", "red")]
    rows += [(f"⏱ 게임 {m}분", f"/function inf:time {{min:{m}}}", "yellow") for m in (3, 5, 7, 10, 15)]
    rows += [(f"🧟 부활 {s}초", f"/function inf:respawn {{sec:{s}}}", "green") for s in (3, 5, 10, 15)]
    rows += [(f"⏳ 준비 {s}초", f"/function inf:prep {{sec:{s}}}", "aqua") for s in (10, 20, 30)]
    rows += [(f"☣ 숙주 {n}명당 1명", f"/function inf:hosts {{per:{n}}}", "dark_red") for n in (4, 6, 8, 12)]
    rows += [("📋 지금 설정", "/function inf:status", "white"), ("? 도움말", "/function inf:help", "gray")]
    _panel(p, "inf", "VS 플레이어 (좀비 vs 시민)", rows)


PANELS = {"inf": inf_panel}


def _m(text, color="green"):
    return 'tellraw @s {"text":"' + text + '","color":"' + color + '"}'


FEEDBACK = {
    "inf:time": '$tellraw @s {"text":"VS 플레이어 게임 시간: $(min)분","color":"green"}',
    "inf:respawn": '$tellraw @s {"text":"감염체 부활 대기: $(sec)초","color":"green"}',
    "inf:prep": '$tellraw @s {"text":"준비 시간: $(sec)초","color":"green"}',
    "inf:hosts": '$tellraw @s {"text":"숙주: $(per)명마다 1명","color":"green"}',
    "inf:stop": 'tellraw @a {"text":"VS 플레이어 끝","color":"yellow"}',
}
