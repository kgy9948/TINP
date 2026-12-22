"""Bot pack (TINP_Bot_datapack, needs There Is No Player). Added 2026-12-14, reworked 2026-12-14 (user request:
solo bot match on / off, player-like bots, bots in battle royale and infection).

A bot is a husk (own pathfinding, no sun burn). With "player look" on (default) the husk is invisible and a mannequin
(minecraft:mannequin, a player body) follows it every tick holding the gun model; the mannequin is tagged t.notgt so
TINP never treats it as a target, bullets hit the husk. Gun bots shoot with TINP's own raycast (tinp:shot/start, the
bot is tagged t.shooter). Level 1..3 picks the guns (LEVEL_CLASSES) and sets spread; health is the same.

HP pool: husks have 1024 max health and real HP = Health - bot.dth (20 for gun bots, 40 for zombie bots); when Health
falls to bot.dth the pack handles the "death" itself (kill credit with `execute on attacker`, then remove, respawn or
turn into a zombie). Vanilla husk melee does nothing (attack_damage 0).

Context (bot:sys/manage, every second):
- 0 free play / deathmatch / skill PvP: while exactly one player is on the map (solo bot match on) or bot:add was
  used, keep #n bots, refilled.
- 1 battle royale elimination (mode pack game running on a battle royale map): #nb bots are spawned once at the
  start, no refill; the zone hurts bots outside; each bot forceloads its chunk (marker bot.fl) so the mode pack can
  count it; mode:sys/chk_br / chk_tbr count bots (players all dead + bots alive = bots win).
- 2 infection (inf pack, preparation or running): #n bots join as citizens (t.team 1, guns); a citizen bot that dies
  while the game runs becomes a zombie bot (t.team 2, visible husk, melee); a dead zombie bot waits #rsec inf.tmp
  seconds under the map, then comes back; the inf pack may pick a bot as host (bot:inf/host: never dies).
Bots target the nearest enemy within 40 blocks: players not in the lobby / range, and in contexts 1..2 other bots;
same t.team (>= 1) is never a target.
Settings via bot:menu (TINP menu "🤖 봇", ESC panel) with the trigger bot.act, or the commands in bot:help.
"""
import weapons
from extra import _base, _help, _panel

PACKS = {"bot": ("TINP_Bot_datapack.zip", "TINP 봇", "/function bot:help")}
# level: damage (0.1 HP), fire cooldown (ticks), spread (0.1 degrees)
LEVELS = {1: (20, 26, 50), 2: (30, 16, 30), 3: (40, 10, 18), 0: (20, 26, 50)}
# 2026-12-15 (user request): each level has its own weapons; health is the same at every level.
# A bot keeps the gun it spawned with (bot.m = index in BW). Per shot: the gun's damage (shotguns: pellets x 0.5,
# 1.5..15 HP), and the fire delay follows from the level's damage per second (LEVELS d / cd), so a sniper hits hard
# but slowly and an SMG often, at the same level strength. Spread stays the level's.
LEVEL_CLASSES = {1: ("pistol", "smg"), 2: ("smg", "rifle", "shotgun"), 3: ("rifle", "dmr", "lmg", "sniper"),
                 # 0 (2026-12-15 user request): melee weapons only (tag bot.ml -> bot:sys/melee, never shoots); last so the
                 # gun rows keep their numbers
                 0: ("melee",)}


def _bot_guns():
    rows, rng = [], {}
    for lv, classes in LEVEL_CLASSES.items():
        d0, cd0, _sp = LEVELS[lv]
        dps = d0 / cd0                           # 0.1 HP per tick
        start = len(rows)
        for c in classes:
            ws = [w for w in weapons.WEAPONS if w.cls == c and w.mode in "ABSK"]
            # 2026-12-18 (user approved C7): + up to 2 of the newer guns (311..) of the class
            for w in ws[::2][:5] + [x for x in ws if x.id >= 311][:2]:
                d = w.dmg * w.pel // 2 if w.pel > 1 else w.dmg
                d = max(15, min({0: 60, 1: 60, 2: 100, 3: 150}[lv], d))   # easy bots never hit for more than 6 HP
                cd = max(w.cd, 4, min(60, round(d / dps)))
                rows.append((w.key, d, cd))
        rng[lv] = (start, len(rows) - 1)
    return rows, rng


BW, BW_RANGE = _bot_guns()
MODELS = [k for k, d, cd in BW]
BW_INIT = "\n".join([f"execute store result score @s bot.m run random value {BW_RANGE[2][0]}..{BW_RANGE[2][1]}"] +
                     [f"execute if score #lv bot.tmp matches {lv} store result score @s bot.m run random value {a}..{b}"
                      for lv, (a, b) in BW_RANGE.items() if lv != 2] + ["function bot:sys/wstat"])
POOL = 1024          # husk max health
REAL = {"gun": 20, "zombie": 40}
TARGET = "gamemode=!spectator,tag=!md.lobby,tag=!md.inr,tag=!md.tut,tag=!t.dead"


def bot(p):
    _base(p, "bot", *PACKS["bot"][1:])
    p.fn("bot:sys/load", """
scoreboard objectives add bot.tmp dummy
scoreboard objectives add bot.cd dummy
scoreboard objectives add bot.mt dummy
scoreboard objectives add bot.id dummy
scoreboard objectives add bot.m dummy
scoreboard objectives add bot.wd dummy
scoreboard objectives add bot.wc dummy
scoreboard objectives add bot.dth dummy
scoreboard objectives add bot.rt dummy
scoreboard objectives add bot.act trigger
scoreboard objectives add t.team dummy
# read from the mode / infection packs (#st); adding an existing objective changes nothing
scoreboard objectives add md.tmp dummy
scoreboard objectives add inf.tmp dummy
scoreboard objectives add df.tmp dummy
scoreboard objectives add cq.tmp dummy
scoreboard objectives add bot.k dummy {"text":"봇 처치","color":"red","bold":true}
scoreboard players set #20 bot.tmp 20
scoreboard players set #2 bot.tmp 2
scoreboard players set #-1 bot.tmp -1
team add bot_vis
team modify bot_vis collisionRule never
team modify bot_vis nametagVisibility always
execute unless score #init bot.tmp matches 1 run function bot:sys/first
execute unless score #look bot.tmp matches 0.. run scoreboard players set #look bot.tmp 1
execute unless score #nb bot.tmp matches 1.. run scoreboard players set #nb bot.tmp 12
scoreboard players set #pctx bot.tmp -1
# drops (bot:sys/drop): a barrel in this chunk; t.tmp / t.sys are TINP's (read here)
forceload add -340 -340
scoreboard objectives add t.tmp dummy
scoreboard objectives add t.sys dummy
""")
    p.fn("bot:sys/first", """
scoreboard players set #init bot.tmp 1
scoreboard players set #n bot.tmp 4
scoreboard players set #nb bot.tmp 12
scoreboard players set #lv bot.tmp 2
scoreboard players set #auto bot.tmp 1
scoreboard players set #force bot.tmp 0
scoreboard players set #look bot.tmp 1
""")
    p.fn("bot:sys/call", "$function $(f)")
    p.fn("bot:sys/ping", "return 1")
    p.fn("bot:sys/tick", """
scoreboard players add #clk bot.tmp 1
scoreboard players operation #c20 bot.tmp = #clk bot.tmp
scoreboard players operation #c20 bot.tmp %= #20 bot.tmp
execute if score #c20 bot.tmp matches 0 run function bot:sys/manage
execute as @a[scores={bot.act=1..}] run function bot:sys/act
execute as @e[type=minecraft:husk,tag=bot.b] at @s run function bot:sys/each
execute as @e[type=minecraft:mannequin,tag=bot.vis,tag=!bot.vok] run kill @s
tag @e[type=minecraft:mannequin,tag=bot.vok] remove bot.vok
""")

    # ------------------------------------------------------------ context + counts (every second)
    p.fn("bot:sys/manage", """
scoreboard players enable @a bot.act
scoreboard players set #ctx bot.tmp 0
scoreboard players set #mst bot.tmp 0
execute store result score #mst bot.tmp run scoreboard players get #st md.tmp
scoreboard players set #ist bot.tmp 0
execute store result score #ist bot.tmp run scoreboard players get #st inf.tmp
execute if score #mst bot.tmp matches 2 if data storage tinp:map cur{kind:"b"} run scoreboard players set #ctx bot.tmp 1
execute if score #ist bot.tmp matches 2..3 run scoreboard players set #ctx bot.tmp 2
# defense (df pack, 2026-12-15): no bots (ctx 3 runs nothing)
execute if score #st df.tmp matches 1..4 run scoreboard players set #ctx bot.tmp 3
execute unless score #ctx bot.tmp = #pctx bot.tmp run function bot:sys/ctx
scoreboard players set #bvb bot.tmp 0
execute if score #ctx bot.tmp matches 1..2 run scoreboard players set #bvb bot.tmp 1
# 탈출 모드 (2026-12-15): the bots all come for the players, they do not fight each other
execute if score #esc md.tmp matches 1 run scoreboard players set #bvb bot.tmp 0
execute if score #ctx bot.tmp matches 0 run function bot:sys/m_free
execute if score #ctx bot.tmp matches 1 run function bot:sys/m_br
execute if score #ctx bot.tmp matches 2 if score #ist bot.tmp matches 2 run function bot:sys/m_prep
execute if score #ctx bot.tmp matches 2.. as @e[type=minecraft:husk,tag=bot.zw] run function bot:sys/zw_sec
execute if score #zon t.sys matches 1 run function bot:sys/zone
""")
    # context changed: remove every bot, then the start of a battle royale / infection decides once
    p.fn("bot:sys/ctx", """
scoreboard players operation #pctx bot.tmp = #ctx bot.tmp
function bot:clear
scoreboard players set #on bot.tmp 0
execute store result score #pl bot.tmp if entity @a[gamemode=!spectator]
execute if score #ctx bot.tmp matches 1 store result score #pl bot.tmp if entity @a[tag=md.in]
execute if score #auto bot.tmp matches 1 if score #pl bot.tmp matches 1 run scoreboard players set #on bot.tmp 1
execute if score #force bot.tmp matches 1 run scoreboard players set #on bot.tmp 1
# 탈출 모드 (mode pack #esc, 2026-12-15 user request, later 50): 50 bots kept every second by bot:sys/m_esc (even with
# the bots switched off), none here
scoreboard players operation #nbx bot.tmp = #nb bot.tmp
execute if score #ctx bot.tmp matches 1 if score #esc md.tmp matches 1 run scoreboard players set #ebn bot.tmp 50
execute if score #ctx bot.tmp matches 1 if score #esc md.tmp matches 1 run scoreboard players set #on bot.tmp 0
execute unless score #on bot.tmp matches 1 run return 0
scoreboard players set #role bot.tmp 0
execute if score #ctx bot.tmp matches 1 run scoreboard players operation #todo bot.tmp = #nbx bot.tmp
execute if score #ctx bot.tmp matches 1 run function bot:sys/spawn_n
execute if score #ctx bot.tmp matches 1 run tellraw @a [{"text":"🤖 봇 ","color":"red"},{"score":{"name":"#nbx","objective":"bot.tmp"},"color":"white"},{"text":"마리가 배틀로얄에 참가했어요 · 끝까지 살아남으세요","color":"gray"}]
scoreboard players set #role bot.tmp 1
execute if score #ctx bot.tmp matches 2 run scoreboard players operation #todo bot.tmp = #n bot.tmp
execute if score #ctx bot.tmp matches 2 run function bot:sys/spawn_n
execute if score #ctx bot.tmp matches 2 run tellraw @a [{"text":"🤖 봇 ","color":"red"},{"score":{"name":"#n","objective":"bot.tmp"},"color":"white"},{"text":"마리가 시민으로 감염에 참가했어요","color":"gray"}]
""")
    p.fn("bot:sys/spawn_n", """
execute if score #todo bot.tmp matches ..0 run return 0
scoreboard players remove #todo bot.tmp 1
function bot:sys/spawn
function bot:sys/spawn_n
""")
    # free play: solo (or forced) -> keep #n, refilled
    p.fn("bot:sys/m_free", """
scoreboard players set #want bot.tmp 0
execute store result score #pl bot.tmp if entity @a[gamemode=!spectator]
execute if score #auto bot.tmp matches 1 if score #pl bot.tmp matches 1 run scoreboard players operation #want bot.tmp = #n bot.tmp
execute if score #force bot.tmp matches 1 run scoreboard players operation #want bot.tmp = #n bot.tmp
execute unless score #mapready t.sys matches 1 run scoreboard players set #want bot.tmp 0
execute if score #pend t.sys matches 1 run scoreboard players set #want bot.tmp 0
execute unless entity @a[gamemode=!spectator,tag=!md.lobby,tag=!md.inr,tag=!md.tut] run scoreboard players set #want bot.tmp 0
# a mode-pack game waiting (1) or on its end screen (3) - not while it runs (2): deathmatch modes use these bots
# (2026-12-15: "1.." stopped them in every running mode, user report "혼자일 때 봇이 안 나와")
execute if score #mst bot.tmp matches 1 run scoreboard players set #want bot.tmp 0
execute if score #mst bot.tmp matches 3.. run scoreboard players set #want bot.tmp 0
execute store result score #have bot.tmp if entity @e[type=minecraft:husk,tag=bot.b]
execute if score #have bot.tmp > #want bot.tmp as @e[type=minecraft:husk,tag=bot.b,limit=1,sort=random] run function bot:sys/remove
scoreboard players set #role bot.tmp 0
execute if score #have bot.tmp < #want bot.tmp run function bot:sys/spawn
""")
    # battle royale: keep every bot loaded (its own forceloaded chunk), so they can be counted and hurt by the zone
    p.fn("bot:sys/m_br", """
execute if score #esc md.tmp matches 1 run return run function bot:sys/m_esc
execute as @e[type=minecraft:husk,tag=bot.b] at @s unless entity @e[type=minecraft:marker,tag=bot.fl,distance=..24] run function bot:sys/fl_add
""")
    # 탈출 모드: keep #ebn bots (50) all over the map. Every bot keeps its chunk forceloaded (marker bot.fl within 12
    # blocks); markers with no bot near are dropped (then every marker's chunk is forced again: two can share one).
    # A bot that still comes back with a chunk over the number: the farthest go.
    p.fn("bot:sys/m_esc", """
execute as @e[type=minecraft:marker,tag=bot.fl] at @s unless entity @e[type=minecraft:husk,tag=bot.b,distance=..24] run function bot:sys/fl_rm
execute as @e[type=minecraft:marker,tag=bot.fl] at @s run forceload add ~ ~
execute as @e[type=minecraft:husk,tag=bot.b] at @s unless entity @e[type=minecraft:marker,tag=bot.fl,distance=..12] run function bot:sys/fl_add
execute store result score #have bot.tmp if entity @e[type=minecraft:husk,tag=bot.b]
execute if score #have bot.tmp > #ebn bot.tmp at @r[tag=md.in,gamemode=!spectator] as @e[type=minecraft:husk,tag=bot.b,sort=furthest,limit=1] at @s run function bot:sys/remove
# 2026-12-17 (user request): few at first, slowly more, 50 at most: 6 + 1 every 10 s since the start (#eel md.tmp,
# mode pack), at most 3 new ones a second
scoreboard players operation #ebn bot.tmp = #eel md.tmp
scoreboard players set #k bot.tmp 10
scoreboard players operation #ebn bot.tmp /= #k bot.tmp
scoreboard players add #ebn bot.tmp 6
execute if score #ebn bot.tmp matches 51.. run scoreboard players set #ebn bot.tmp 50
execute if score #ebn bot.tmp matches ..5 run scoreboard players set #ebn bot.tmp 6
scoreboard players set #role bot.tmp 0
scoreboard players set #k bot.tmp 3
function bot:sys/esc_fill
""")
    # 2026-12-17 (user request): 탈출 모드 bots start with melee weapons only, then slowly better guns: tier by the time
    # since the start (0 melee · 90 s level 1 pistols / SMGs · 210 s level 2 · 360 s level 3), 30 % one tier lower
    p.fn("bot:sys/esc_arm", "\n".join(
        ["scoreboard players set #etr bot.tmp 0",
         "execute if score #eel md.tmp matches 90.. run scoreboard players set #etr bot.tmp 1",
         "execute if score #eel md.tmp matches 210.. run scoreboard players set #etr bot.tmp 2",
         "execute if score #eel md.tmp matches 360.. run scoreboard players set #etr bot.tmp 3",
         "execute store result score #er bot.tmp run random value 1..100",
         "execute if score #etr bot.tmp matches 1.. if score #er bot.tmp matches ..30 run scoreboard players remove #etr bot.tmp 1",
         "execute if score #etr bot.tmp matches 0 run return run function bot:sys/w_mel",
         "tag @s remove bot.ml"] +
        [f"execute if score #etr bot.tmp matches {lv} store result score @s bot.m run random value {a}..{b}"
         for lv, (a, b) in sorted(BW_RANGE.items()) if lv in (1, 2, 3)] +
        ["function bot:sys/wstat"]))
    p.fn("bot:sys/fl_rm", """
forceload remove ~ ~
kill @s
""")
    p.fn("bot:sys/esc_fill", """
execute if score #k bot.tmp matches ..0 run return 0
scoreboard players remove #k bot.tmp 1
execute store result score #have bot.tmp if entity @e[type=minecraft:husk,tag=bot.b]
execute if score #have bot.tmp >= #ebn bot.tmp run return 0
execute unless entity @a[tag=md.in,gamemode=!spectator] run return 0
function bot:sys/spawn
function bot:sys/esc_fill
""")
    # a new 탈출 모드 bot: any spawn spot of the map at least 40 blocks from every player (8 tries), its chunk forceloaded
    # at once; wide sight (follow range 128, targets within 80: bot:sys/target)
    p.fn("bot:sys/esc_place", """
scoreboard players set #try bot.tmp 0
function bot:sys/esc_try
execute unless entity @s[tag=bot.eok] run tag @s add bot.gone
execute if entity @s[tag=bot.gone] at @s run return run function bot:sys/remove
execute at @s run function bot:sys/fl_add
attribute @s minecraft:follow_range base set 128
""")
    p.fn("bot:sys/esc_try", """
scoreboard players add #try bot.tmp 1
function tinp:map/tp {l:"ffa"}
execute at @s unless entity @a[tag=md.in,gamemode=!spectator,distance=..40] run return run tag @s add bot.eok
execute if score #try bot.tmp matches ..7 run function bot:sys/esc_try
""")
    # 탈출 모드 (user request, later): bots come for the nearest player from anywhere on the map (fighting what they meet:
    # players and other bots); within 14 blocks the husk's own AI chases
    p.fn("bot:sys/esc_walk", """
# in the air (walked off a roof, 2026-12-15 user report: a bot floated): no step, so it falls - a tp every tick kept
# taking its falling speed away
execute if block ~ ~-0.1 ~ #tinp:hollow run return 0
execute unless entity @a[tag=md.in,gamemode=!spectator] run return 0
execute if entity @a[tag=md.in,gamemode=!spectator,distance=..14] run return 0
execute facing entity @a[tag=md.in,gamemode=!spectator,sort=nearest,limit=1] feet rotated ~ 0 if block ^ ^ ^0.6 #tinp:ray_pass if block ^ ^1 ^0.6 #tinp:ray_pass run return run tp @s ^ ^ ^0.16 ~ ~
execute unless block ~ ~-0.2 ~ #tinp:ray_pass facing entity @a[tag=md.in,gamemode=!spectator,sort=nearest,limit=1] feet rotated ~ 0 if block ^ ^1 ^0.6 #tinp:ray_pass if block ^ ^2 ^0.6 #tinp:ray_pass run return run tp @s ^ ^1.05 ^0.3 ~ ~
execute facing entity @a[tag=md.in,gamemode=!spectator,sort=nearest,limit=1] feet rotated ~ 0 rotated ~70 0 if block ^ ^ ^0.6 #tinp:ray_pass if block ^ ^1 ^0.6 #tinp:ray_pass run tp @s ^ ^ ^0.16 ~ ~
""")
    p.fn("bot:sys/fl_add", """
forceload add ~ ~
summon minecraft:marker ~ ~ ~ {Tags:["bot.fl"]}
""")
    p.fn("bot:sys/fl_clear", """
execute as @e[type=minecraft:marker,tag=bot.fl] at @s run forceload remove ~ ~
kill @e[type=minecraft:marker,tag=bot.fl]
""")
    # infection preparation: citizen bots are refilled up to #n
    p.fn("bot:sys/m_prep", """
execute unless score #on bot.tmp matches 1 run return 0
execute store result score #have bot.tmp if entity @e[type=minecraft:husk,tag=bot.b]
scoreboard players set #role bot.tmp 1
execute if score #have bot.tmp < #n bot.tmp run function bot:sys/spawn
""")

    # ------------------------------------------------------------ spawn (#role 0 normal, 1 citizen, 2 zombie)
    lv_lines = []
    for lv, (d, cd, sp) in LEVELS.items():
        lv_lines.append(f"execute if score #lv bot.tmp matches {lv} run data modify storage bot:tmp s set value {{d:{d},cd:{cd},sp:{sp}}}")
    gun_husk = "\n".join(
        f'execute if score #m bot.tmp matches {i} run item replace entity @s weapon.mainhand with minecraft:carrot_on_a_stick[minecraft:item_model="tinp:w/{k}"]'
        for i, k in enumerate(MODELS))
    gun_vis = "\n".join(
        f'execute if score #m bot.tmp matches {i} run item replace entity @e[type=minecraft:mannequin,tag=bot.vnew,limit=1] weapon.mainhand with minecraft:carrot_on_a_stick[minecraft:item_model="tinp:w/{k}"]'
        for i, k in enumerate(MODELS))
    _cls = {w.key: w.cls for w in weapons.WEAPONS}
    gun_rows = [i for i, (k, d, cd) in enumerate(BW) if _cls[k] != "melee"]
    snp_rows = [i for i, (k, d, cd) in enumerate(BW) if _cls[k] == "sniper"]
    mel_rows = [i for i, (k, d, cd) in enumerate(BW) if _cls[k] == "melee"]
    assert snp_rows and mel_rows
    def _pick(fn, rows, melee):
        p.fn(fn, "\n".join([f"execute store result score #wr bot.tmp run random value 0..{len(rows) - 1}"] +
                           [f"execute if score #wr bot.tmp matches {j} run scoreboard players set @s bot.m {r}" for j, r in enumerate(rows)] +
                           [("tag @s add bot.ml" if melee else "tag @s remove bot.ml"), "function bot:sys/wstat"]))
    _pick("bot:sys/w_any", gun_rows, False)
    _pick("bot:sys/w_snp", snp_rows, False)
    _pick("bot:sys/w_mel", mel_rows, True)
    p.fn("bot:sys/wstat", "\n".join(
        f"execute if score @s bot.m matches {i} run scoreboard players set @s bot.wd {d}\n"
        f"execute if score @s bot.m matches {i} run scoreboard players set @s bot.wc {cd}" for i, (k, d, cd) in enumerate(BW)))
    p.fn("bot:sys/spawn", """
execute unless entity @a[gamemode=!spectator] run return 0
scoreboard players add #nid bot.tmp 1
# no wrap (2026-12-15 user report: a bot jumped to another and vanished): the id pairs a bot with its mannequin, and
# with ids 1..99 a new bot could share one with a bot still alive (the mannequin followed both, one death removed it)
execute if score #nid bot.tmp matches 2000000000.. run scoreboard players set #nid bot.tmp 1
execute store result storage bot:tmp sp.id int 1 run scoreboard players get #nid bot.tmp
# name: 4 random digits (2026-12-15 user request)
execute store result storage bot:tmp sp.nm int 1 run random value 1000..9999
execute at @r[gamemode=!spectator] run function bot:sys/spawn_m with storage bot:tmp sp
""")
    p.fn("bot:sys/spawn_m", f"""
$summon minecraft:husk ~ ~ ~ {{Tags:["bot.b","bot.new"],PersistenceRequired:1b,CanPickUpLoot:0b,CanBreakDoors:0b,DeathLootTable:"minecraft:empty",CustomName:{{text:"$(nm)",color:"white"}},CustomNameVisible:1b,drop_chances:{{mainhand:0f,head:0f}},attributes:[{{id:"minecraft:max_health",base:{POOL}d}},{{id:"minecraft:attack_damage",base:0d}},{{id:"minecraft:movement_speed",base:0.27d}},{{id:"minecraft:follow_range",base:48d}},{{id:"minecraft:spawn_reinforcements",base:0d}}],Health:{POOL}f}}
execute as @e[type=minecraft:husk,tag=bot.new,limit=1] at @s run function bot:sys/init
""")
    p.fn("bot:sys/init", f"""
tag @s remove bot.new
scoreboard players operation @s bot.id = #nid bot.tmp
scoreboard players set @s t.team 0
scoreboard players set @s bot.dth {POOL - REAL["gun"]}
scoreboard players set @s bot.cd 40
scoreboard players set @s bot.mt 0
{BW_INIT}
execute if score #lv bot.tmp matches 0 run tag @s add bot.ml
# fixed weapons by mode, whatever the level (2026-12-15 user request): step-up = any gun, 롱샷 = sniper rifles,
# KO conquest = melee only
execute if score #stp md.tmp matches 1 if score #st md.tmp matches 1..2 run function bot:sys/w_any
execute if score #snp md.tmp matches 1 if score #st md.tmp matches 1..2 run function bot:sys/w_snp
execute if score #ko cq.tmp matches 1 if score #st cq.tmp matches 1..3 run function bot:sys/w_mel
execute if score #ctx bot.tmp matches 1 if score #esc md.tmp matches 1 run function bot:sys/esc_arm
function tinp:map/tp {{l:"ffa"}}
# battle royale (2026-12-15 user report: a solo game ended at once): the spot on the 512-block map is often in an
# unloaded chunk, where the bot drops out of every selector and the game counted 0 bots - keep its chunk loaded now
execute if score #ctx bot.tmp matches 1 unless score #esc md.tmp matches 1 at @s run function bot:sys/fl_add
execute if score #ctx bot.tmp matches 1 if score #esc md.tmp matches 1 run function bot:sys/esc_place
execute if entity @s[tag=bot.gone] run return 0
execute if score #role bot.tmp matches 1 run function bot:inf/citizen
execute if score #role bot.tmp matches 2 run return run function bot:inf/zombie
function bot:sys/gun
""")
    # a gun bot: the gun in hand, or (player look) invisible husk + mannequin with the gun
    p.fn("bot:sys/gun", f"""
scoreboard players operation #m bot.tmp = @s bot.m
execute if score #look bot.tmp matches 1 run return run function bot:sys/vis_new
item replace entity @s armor.head with minecraft:iron_helmet
{gun_husk}
""")
    p.fn("bot:sys/vis_new", f"""
effect give @s minecraft:invisibility infinite 0 true
data modify entity @s CustomNameVisible set value 0b
item replace entity @s weapon.mainhand with minecraft:air
item replace entity @s armor.head with minecraft:air
summon minecraft:mannequin ~ ~ ~ {{Tags:["bot.vis","bot.vnew","t.notgt","bot.vok"],Invulnerable:1b,NoGravity:1b,immovable:1b,hide_description:1b,CustomNameVisible:1b,Silent:1b}}
data modify entity @e[type=minecraft:mannequin,tag=bot.vnew,limit=1] CustomName set from entity @s CustomName
scoreboard players operation @e[type=minecraft:mannequin,tag=bot.vnew] bot.id = @s bot.id
attribute @e[type=minecraft:mannequin,tag=bot.vnew,limit=1] minecraft:waypoint_transmit_range base set 0
team join bot_vis @e[type=minecraft:mannequin,tag=bot.vnew]
{gun_vis}
tag @e[type=minecraft:mannequin,tag=bot.vnew] remove bot.vnew
""")
    p.fn("bot:sys/vis_kill", """
scoreboard players operation #id bot.tmp = @s bot.id
execute as @e[type=minecraft:mannequin,tag=bot.vis] if score @s bot.id = #id bot.tmp run kill @s
""")
    p.fn("bot:sys/remove", """
function bot:sys/vis_kill
execute at @s run tp @s ~ -400 ~
kill @s
""")

    # ------------------------------------------------------------ per bot, per tick
    p.fn("bot:sys/each", """
execute if entity @s[tag=bot.zw] run return 0
execute store result score #h bot.tmp run data get entity @s Health
execute if score #h bot.tmp <= @s bot.dth run return run function bot:sys/die
execute if entity @s[tag=inf.host] run scoreboard players set @s t.prot 5
execute if score #esc md.tmp matches 1 if score #mst bot.tmp matches 2 run function bot:sys/esc_walk
execute if entity @s[tag=bot.zm] run return run function bot:sys/melee
# level 0 (melee) bots: the look mannequin follows, then melee like a zombie bot
execute if entity @s[tag=bot.ml] rotated as @s run function bot:sys/vis_follow
execute if entity @s[tag=bot.ml] run return run function bot:sys/melee
execute rotated as @s run function bot:sys/vis_follow
function bot:sys/ai
""")
    # the mannequin of this bot follows it (tagged bot.vok: mannequins without a bot are removed)
    p.fn("bot:sys/vis_follow", """
scoreboard players operation #id bot.tmp = @s bot.id
execute as @e[type=minecraft:mannequin,tag=bot.vis] if score @s bot.id = #id bot.tmp run function bot:sys/vis_tp
""")
    p.fn("bot:sys/vis_tp", """
tp @s ~ ~ ~ ~ ~
tag @s add bot.vok
""")
    # nearest enemy within 40 blocks -> tag bot.tg
    p.fn("bot:sys/target", f"""
tag @e[tag=bot.tg] remove bot.tg
tag @a[{TARGET},distance=..40] add bot.cand
execute if score #esc md.tmp matches 1 run tag @a[{TARGET},distance=40..80] add bot.cand
execute if score #bvb bot.tmp matches 1 run tag @e[type=minecraft:husk,tag=bot.b,tag=!bot.zw,distance=0.1..40] add bot.cand
scoreboard players operation #mt bot.tmp = @s t.team
execute if score #mt bot.tmp matches 1.. as @e[tag=bot.cand] if score @s t.team = #mt bot.tmp run tag @s remove bot.cand
tag @e[tag=bot.cand,sort=nearest,limit=1] add bot.tg
tag @e[tag=bot.cand] remove bot.cand
""")
    p.fn("bot:sys/ai", """
execute if score @s bot.cd matches 1.. run return run scoreboard players remove @s bot.cd 1
function bot:sys/target
execute unless entity @e[tag=bot.tg] run return run scoreboard players set @s bot.cd 10
scoreboard players set @s bot.cd 4
execute store result score #y bot.tmp run data get entity @e[tag=bot.tg,limit=1] Pos[1] 1000
scoreboard players add #y bot.tmp 1100
execute store result storage bot:tmp a.x double 0.001 run data get entity @e[tag=bot.tg,limit=1] Pos[0] 1000
execute store result storage bot:tmp a.z double 0.001 run data get entity @e[tag=bot.tg,limit=1] Pos[2] 1000
execute store result storage bot:tmp a.y double 0.001 run scoreboard players get #y bot.tmp
scoreboard players set #ls bot.tmp 90
scoreboard players set #los bot.tmp 0
execute store result score #los bot.tmp run function bot:sys/los_m with storage bot:tmp a
execute unless score #los bot.tmp matches 1 run return 0
""" + "\n".join(lv_lines) + """
execute if score @s bot.wd matches 1.. store result storage bot:tmp s.d int 1 run scoreboard players get @s bot.wd
execute if score @s bot.wc matches 1.. store result storage bot:tmp s.cd int 1 run scoreboard players get @s bot.wc
execute store result score @s bot.cd run data get storage bot:tmp s.cd
execute store result storage bot:tmp a.rx float 0.1 run function bot:sys/spread
execute store result storage bot:tmp a.ry float 0.1 run function bot:sys/spread
execute store result score #dmg t.tmp run data get storage bot:tmp s.d
scoreboard players operation #head t.tmp = #dmg t.tmp
scoreboard players operation #head t.tmp += #dmg t.tmp
scoreboard players operation #head t.tmp /= #2 bot.tmp
scoreboard players operation #head t.tmp += #dmg t.tmp
function bot:sys/fire_m with storage bot:tmp a
""")
    p.fn("bot:sys/spread", """
execute store result score #sp bot.tmp run data get storage bot:tmp s.sp
scoreboard players operation #sn bot.tmp = #sp bot.tmp
scoreboard players operation #sn bot.tmp *= #-1 bot.tmp
execute store result storage bot:tmp r.lo int 1 run scoreboard players get #sn bot.tmp
execute store result storage bot:tmp r.hi int 1 run scoreboard players get #sp bot.tmp
return run function bot:sys/rand_m with storage bot:tmp r
""")
    p.fn("bot:sys/rand_m", "$return run random value $(lo)..$(hi)")
    p.fn("bot:sys/los_m", "$execute anchored eyes positioned ^ ^ ^0.5 facing $(x) $(y) $(z) run return run function bot:sys/los")
    p.fn("bot:sys/los", """
execute if entity @e[tag=bot.tg,distance=..1.6] run return 1
execute unless block ~ ~ ~ #tinp:ray_pass run return 0
scoreboard players remove #ls bot.tmp 1
execute if score #ls bot.tmp matches ..0 run return 0
execute positioned ^ ^ ^0.5 run return run function bot:sys/los
""")
    p.fn("bot:sys/fire_m", """
tag @s add t.shooter
scoreboard players set #skd t.tmp 0
scoreboard players set #range t.tmp 180
scoreboard players set #pc t.tmp 1
scoreboard players set #fx t.tmp 0
scoreboard players set #tr t.tmp 0
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players set #anyhit t.tmp 0
scoreboard players set #headhit t.tmp 0
$execute anchored eyes positioned ^ ^ ^0.6 facing $(x) $(y) $(z) rotated ~$(rx) ~$(ry) run function tinp:shot/start
tag @s remove t.shooter
particle minecraft:small_flame ^ ^1.4 ^0.6 0 0 0 0.01 2 normal @a
playsound minecraft:entity.firework_rocket.blast hostile @a ~ ~ ~ 1 1.5
""")
    # zombie bots (infection): melee within 2.2 blocks every 15 ticks; walk toward bot targets (players: husk AI)
    p.fn("bot:sys/melee", """
execute if score @s bot.mt matches 1.. run return run scoreboard players remove @s bot.mt 1
function bot:sys/target
execute unless entity @e[tag=bot.tg] run return run scoreboard players set @s bot.mt 10
execute if entity @e[tag=bot.tg,distance=..2.2] run return run function bot:sys/hit
scoreboard players set @s bot.mt 1
execute if entity @e[type=minecraft:husk,tag=bot.tg] facing entity @e[tag=bot.tg,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.5 if block ~ ~ ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass run tp @s ^ ^ ^-0.2 ~ ~
""")
    p.fn("bot:sys/hit", """
scoreboard players set @s bot.mt 15
execute if entity @s[tag=inf.host] run damage @e[tag=bot.tg,limit=1] 10 minecraft:mob_attack by @s
execute unless entity @s[tag=inf.host] run damage @e[tag=bot.tg,limit=1] 6 minecraft:mob_attack by @s
playsound minecraft:entity.zombie.attack_iron_door hostile @a ~ ~ ~ 0.6 1.4
particle minecraft:sweep_attack ^ ^1 ^1 0 0 0 0 1 normal @a
""")

    # ------------------------------------------------------------ death (HP pool reached)
    p.fn("bot:sys/die", """
execute if score #ctx bot.tmp matches 2 store result score #ist bot.tmp run scoreboard players get #st inf.tmp
execute on attacker if entity @s[type=minecraft:player] run function bot:sys/killed
particle minecraft:poof ~ ~1 ~ 0.3 0.6 0.3 0.05 15 normal @a
playsound minecraft:entity.player.death hostile @a ~ ~ ~ 0.8 1.2
execute if score #ctx bot.tmp matches 2 if score #ist bot.tmp matches 2 if entity @s[tag=inf.h] run return run function bot:inf/back
execute if score #ctx bot.tmp matches 2 if score #ist bot.tmp matches 3 if entity @s[tag=inf.h] run return run function bot:inf/turn
execute if score #ctx bot.tmp matches 2 if entity @s[tag=inf.z] run return run function bot:inf/wait
execute if score #ctx bot.tmp matches 1 unless score #esc md.tmp matches 1 run function bot:sys/br_left
# drops (2026-12-15 user request): 70% one item, the battle royale chest roll with this mode's rules (tinp br/roll + #drp);
# only in a 결투전 with bots (ctx 1, 탈출 모드 too) - user correction: not in the other modes
execute if score #ctx bot.tmp matches 1 store result score #dr bot.tmp run random value 1..100
execute if score #ctx bot.tmp matches 1 if score #dr bot.tmp matches ..70 run function bot:sys/drop
# 탈출 모드 (2026-12-15 user request): 5% an escape key too (mode pack mode:sys/esc_keydrop, here)
execute if score #ctx bot.tmp matches 1 if score #esc md.tmp matches 1 store result score #dr bot.tmp run random value 1..100
execute if score #ctx bot.tmp matches 1 if score #esc md.tmp matches 1 if score #dr bot.tmp matches ..5 run function bot:sys/call {f:"mode:sys/esc_keydrop"}
# 2026-12-17: 1% an escape rope
execute if score #ctx bot.tmp matches 1 if score #esc md.tmp matches 1 if score #dr bot.tmp matches 6 run function bot:sys/call {f:"mode:sys/esc_ropedrop"}
function bot:sys/remove
""")
    # battle royale: how many bots are left (this one is about to be removed)
    p.fn("bot:sys/br_left", """
execute store result score #left bot.tmp if entity @e[type=minecraft:husk,tag=bot.b]
scoreboard players remove #left bot.tmp 1
execute if score #left bot.tmp matches 1.. run tellraw @a [{"text":"🤖 남은 봇 ","color":"red"},{"score":{"name":"#left","objective":"bot.tmp"},"color":"white","bold":true}]
execute if score #left bot.tmp matches 0 run tellraw @a {"text":"🤖 봇을 모두 처치했어요!","color":"gold","bold":true}
""")
    # the roll goes into a barrel in a forceloaded chunk (-340 100 -340, under the lobby), then into an item here
    p.fn("bot:sys/drop", """
execute unless block -340 100 -340 minecraft:barrel run setblock -340 100 -340 minecraft:barrel
execute unless block -340 100 -340 minecraft:barrel run return 0
data modify storage tinp:tmp lt set value {x:-340,y:100,z:-340,s:0,id:0}
scoreboard players set #dnone t.tmp 0
scoreboard players set #drp t.sys 1
function bot:sys/call {f:"tinp:br/roll"}
scoreboard players set #drp t.sys 0
execute if score #dnone t.tmp matches 1 run return 0
summon minecraft:item ~ ~0.6 ~ {Item:{id:"minecraft:stone",count:1},Tags:["bot.drop"],PickupDelay:10,Motion:[0.0d,0.2d,0.0d]}
function bot:sys/drop_m with storage tinp:tmp lt
kill @e[type=minecraft:item,tag=bot.drop,nbt={Item:{id:"minecraft:stone"}}]
tag @e[type=minecraft:item,tag=bot.drop] remove bot.drop
""")
    p.fn("bot:sys/drop_m", """
$item replace entity @e[type=minecraft:item,tag=bot.drop,limit=1] contents from block $(x) $(y) $(z) container.$(s)
$item replace block $(x) $(y) $(z) container.$(s) with minecraft:air
""")
    # a player killed a bot
    p.fn("bot:sys/killed", """
scoreboard players add @s bot.k 1
function tinp:fx/killmark
function tinp:skill/onkill
# augments (2026-12-14): a bot kill gives the augment kill card / kill effects like a player kill (tinp aug/onkill)
function bot:sys/call {f:"tinp:aug/onkill"}
function bot:sys/call {f:"mode:sys/bot_kill"}
""")
    # zone (battle royale): bots outside the shrinking border take the same zone damage as players
    p.fn("bot:sys/zone", """
execute store result score #zw bot.tmp run worldborder get
scoreboard players operation #zh bot.tmp = #zw bot.tmp
scoreboard players operation #zh bot.tmp /= #2 bot.tmp
execute store result score #zx bot.tmp run data get storage tinp:map cur.cx
execute store result score #zz bot.tmp run data get storage tinp:map cur.cz
scoreboard players operation #zx bot.tmp -= #zh bot.tmp
scoreboard players operation #zz bot.tmp -= #zh bot.tmp
execute store result storage bot:tmp z.x int 1 run scoreboard players get #zx bot.tmp
execute store result storage bot:tmp z.z int 1 run scoreboard players get #zz bot.tmp
execute store result storage bot:tmp z.w int 1 run scoreboard players get #zw bot.tmp
execute store result storage bot:tmp z.d int 1 run scoreboard players get #zd t.sys
function bot:sys/zone_m with storage bot:tmp z
""")
    p.fn("bot:sys/zone_m", """
$tag @e[type=minecraft:husk,tag=bot.b,x=$(x),y=-200,z=$(z),dx=$(w),dy=600,dz=$(w)] add bot.zin
$execute as @e[type=minecraft:husk,tag=bot.b,tag=!bot.zin,tag=!bot.zw] run damage @s $(d) tinp:zone
tag @e[type=minecraft:husk,tag=bot.zin] remove bot.zin
""")

    # ------------------------------------------------------------ infection
    p.fn("bot:inf/citizen", """
tag @s add inf.in
tag @s add inf.h
scoreboard players set @s t.team 1
""")
    # a zombie bot: a visible husk (no mannequin), no gun, 40 HP, faster, melee
    p.fn("bot:inf/zombie", f"""
function bot:sys/vis_kill
effect clear @s minecraft:invisibility
data modify entity @s CustomNameVisible set value 1b
item replace entity @s weapon.mainhand with minecraft:air
item replace entity @s armor.head with minecraft:air
tag @s add inf.in
tag @s remove inf.h
tag @s add inf.z
tag @s add bot.zm
scoreboard players set @s t.team 2
scoreboard players set @s bot.dth {POOL - REAL["zombie"]}
attribute @s minecraft:movement_speed base set 0.33
data modify entity @s Health set value {POOL}f
""")
    p.fn("bot:inf/turn", """
function bot:inf/zombie
function tinp:map/tp {l:"ffa"}
tellraw @a [{"text":"☣ ","color":"dark_green"},{"selector":"@s","color":"white"},{"text":" 감염!","color":"green"}]
""")
    # killed during the preparation: back as a citizen at another spot
    p.fn("bot:inf/back", f"""
data modify entity @s Health set value {POOL}f
function tinp:map/tp {{l:"ffa"}}
""")
    # dead zombie bot: waits under the map (no AI, not a target) for #rsec inf.tmp seconds
    p.fn("bot:inf/wait", f"""
tag @s add bot.zw
tag @s add t.notgt
tag @s remove t.tgt
data modify entity @s NoAI set value 1b
data modify entity @s NoGravity set value 1b
effect give @s minecraft:invisibility infinite 0 true
data modify entity @s CustomNameVisible set value 0b
data modify entity @s Health set value {POOL}f
scoreboard players set @s bot.rt 5
execute store result score @s bot.rt run scoreboard players get #rsec inf.tmp
execute store result storage bot:tmp w.x double 1 run data get storage tinp:map cur.cx
execute store result storage bot:tmp w.z double 1 run data get storage tinp:map cur.cz
function bot:inf/wait_m with storage bot:tmp w
""")
    p.fn("bot:inf/wait_m", "$tp @s $(x) 20 $(z)")
    p.fn("bot:sys/zw_sec", """
scoreboard players remove @s bot.rt 1
execute if score @s bot.rt matches 1.. run return 0
tag @s remove bot.zw
tag @s remove t.notgt
data modify entity @s NoAI set value 0b
data modify entity @s NoGravity set value 0b
effect clear @s minecraft:invisibility
data modify entity @s CustomNameVisible set value 1b
function tinp:map/tp {l:"ffa"}
""")
    # the infection pack picked this bot as a host: never dies, glows, hits harder
    p.fn("bot:inf/host", """
function bot:inf/zombie
tag @s add inf.host
scoreboard players set @s bot.dth -1
effect give @s minecraft:resistance infinite 4 true
effect give @s minecraft:glowing infinite 0 true
attribute @s minecraft:movement_speed base set 0.36
item replace entity @s armor.head with minecraft:wither_skeleton_skull
""")

    # ------------------------------------------------------------ settings (trigger bot.act)
    p.fn("bot:sys/act", """
scoreboard players operation #a bot.tmp = @s bot.act
scoreboard players set @s bot.act 0
scoreboard players enable @s bot.act
execute if score #a bot.tmp matches 99 run return 0
execute if score #a bot.tmp matches 1 run function bot:auto {on:1}
execute if score #a bot.tmp matches 2 run function bot:auto {on:0}
execute if score #a bot.tmp matches 12 run function bot:count {n:2}
execute if score #a bot.tmp matches 14 run function bot:count {n:4}
execute if score #a bot.tmp matches 16 run function bot:count {n:6}
execute if score #a bot.tmp matches 18 run function bot:count {n:8}
execute if score #a bot.tmp matches 20 run function bot:level {lv:0}
execute if score #a bot.tmp matches 21 run function bot:level {lv:1}
execute if score #a bot.tmp matches 22 run function bot:level {lv:2}
execute if score #a bot.tmp matches 23 run function bot:level {lv:3}
execute if score #a bot.tmp matches 31 run function bot:look {on:1}
execute if score #a bot.tmp matches 32 run function bot:look {on:0}
execute if score #a bot.tmp matches 46 run function bot:br_count {n:6}
execute if score #a bot.tmp matches 52 run function bot:br_count {n:12}
execute if score #a bot.tmp matches 58 run function bot:br_count {n:18}
execute if score #a bot.tmp matches 90 run function bot:off
execute if score #a bot.tmp matches 91 run function bot:clear
function bot:menu
""")
    p.fn("bot:menu", """
scoreboard players enable @s bot.act
data modify storage bot:tmp mu set value {on:"꺼짐",oc:"gray",look:"사람 모습",n:0,nb:0,lv:0}
execute if score #auto bot.tmp matches 1 run data modify storage bot:tmp mu.on set value "켜짐"
execute if score #auto bot.tmp matches 1 run data modify storage bot:tmp mu.oc set value "green"
execute unless score #look bot.tmp matches 1 run data modify storage bot:tmp mu.look set value "좀비 모습"
execute store result storage bot:tmp mu.n int 1 run scoreboard players get #n bot.tmp
execute store result storage bot:tmp mu.nb int 1 run scoreboard players get #nb bot.tmp
execute store result storage bot:tmp mu.lv int 1 run scoreboard players get #lv bot.tmp
function bot:sys/menu_m with storage bot:tmp mu
""")
    acts = [("▶ 혼자일 때 봇: 켜기", 1, "green"), ("■ 혼자일 때 봇: 끄기", 2, "red"),
            ("봇 2마리", 12, "yellow"), ("봇 4마리", 14, "yellow"), ("봇 6마리", 16, "yellow"), ("봇 8마리", 18, "yellow"),
            ("난이도 0 · 근접", 20, "gray"), ("난이도 1 · 쉬움", 21, "white"), ("난이도 2 · 보통", 22, "white"), ("난이도 3 · 어려움", 23, "red"),
            ("모습: 사람(마네킹)", 31, "aqua"), ("모습: 좀비(허스크)", 32, "dark_green"),
            ("배틀로얄 봇 6", 46, "gold"), ("배틀로얄 봇 12", 52, "gold"), ("배틀로얄 봇 18", 58, "gold"),
            ("지금 있는 봇 없애기", 91, "gray"), ("봇 모두 끄기 (강제 유지도)", 90, "dark_red")]
    btns = ",".join('{label:{text:"%s",color:"%s"},width:150,action:{type:"minecraft:run_command",command:"/trigger bot.act set %d"}}' % (lab, col, v)
                    for lab, v, col in acts)
    p.fn("bot:sys/menu_m", '$dialog show @s {type:"minecraft:multi_action",title:{text:"🤖 봇",color:"red",bold:true},'
         'body:[{type:"minecraft:plain_message",width:320,contents:[{text:"혼자일 때 봇 매치: ",color:"gray"},{text:"$(on)",color:"$(oc)",bold:true}]},'
         '{type:"minecraft:plain_message",width:320,contents:{text:"봇 $(n)마리 · 배틀로얄 $(nb)마리 · 난이도 $(lv) · $(look)",color:"gray"}},'
         '{type:"minecraft:plain_message",width:320,contents:{text:"혼자 있을 때 맵(데스매치 · 스킬 PvP · 자유 모드)에 봇이 나와 싸워요. 배틀로얄은 시작할 때 한 번 참가(탈락하면 끝), 감염은 시민으로 참가하고 감염되면 좀비가 돼요.",color:"dark_gray"}}],'
         'columns:2,pause:false,after_action:"close",can_close_with_escape:true,actions:[' + btns + '],'
         'exit_action:{label:{text:"닫기",color:"gray"},width:200,action:{type:"minecraft:run_command",command:"/trigger bot.act set 99"}}}')

    # ------------------------------------------------------------ public
    p.fn("bot:add", """
$scoreboard players set #n bot.tmp $(n)
scoreboard players set #force bot.tmp 1
""")
    p.fn("bot:auto", "$scoreboard players set #auto bot.tmp $(on)")
    # TINP menu 🤖 (2026-12-15): bots on = the solo bot match
    p.fn("bot:on", "function bot:auto {on:1}")
    p.fn("bot:toggle", """
execute if score #auto bot.tmp matches 1 run return run function bot:auto {on:0}
function bot:auto {on:1}
""")
    p.fn("bot:count", "$scoreboard players set #n bot.tmp $(n)")
    p.fn("bot:br_count", "$scoreboard players set #nb bot.tmp $(n)")
    # the bots on the map come back with the new level's guns (free play refills them)
    p.fn("bot:level", """
$scoreboard players set #lv bot.tmp $(lv)
execute if score #lv bot.tmp matches ..-1 run scoreboard players set #lv bot.tmp 0
execute if score #lv bot.tmp matches 4.. run scoreboard players set #lv bot.tmp 3
execute if score #ctx bot.tmp matches 0 run function bot:clear
""")
    # changing the look: the bots on the map come back with the new look (free play refills them)
    p.fn("bot:look", """
$scoreboard players set #look bot.tmp $(on)
execute if score #ctx bot.tmp matches 0 run function bot:clear
""")
    p.fn("bot:off", """
scoreboard players set #force bot.tmp 0
scoreboard players set #auto bot.tmp 0
function bot:clear
""")
    p.fn("bot:clear", """
execute as @e[type=minecraft:husk,tag=bot.b] at @s run function bot:sys/remove
kill @e[type=minecraft:mannequin,tag=bot.vis]
function bot:sys/fl_clear
""")
    p.fn("bot:show_score", "scoreboard objectives setdisplay sidebar bot.k")
    p.fn("bot:reset_score", "scoreboard players reset * bot.k")
    _help(p, "bot", "TINP 봇", [
        ("/function bot:menu", "봇 설정 창 (TINP 메뉴의 🤖 봇, ESC 화면의 TINP 봇과 같음)"),
        ("/function bot:auto {on:1}", "혼자일 때 봇 매치 켜기 (기본) · {on:0} 끄기 · bot:toggle 바꾸기"),
        ("/function bot:add {n:5}", "사람 수와 상관없이 봇 n마리 유지 (배틀로얄 · 감염에도 참가)"),
        ("/function bot:count {n:4}", "데스매치 · 감염 봇 수"),
        ("/function bot:br_count {n:12}", "배틀로얄에 참가하는 봇 수"),
        ("/function bot:level {lv:2}", "난이도 0 근접(근접 무기로 달려와 때림) · 1 쉬움(권총·기관단총) · 2 보통(기관단총·소총·산탄총) · 3 어려움(소총·지정사수·기관총·저격) · 체력은 같음"),
        ("/function bot:look {on:1}", "1 사람 모습(마네킹) · 0 좀비 모습(허스크)"),
        ("/function bot:off", "봇 모두 없애고 자동·강제 유지 끄기 · bot:clear 지금 있는 봇만 없애기"),
        ("/function bot:show_score", "사이드바에 봇 처치 수 · bot:reset_score 초기화"),
    ])


def bot_panel(p):
    _panel(p, "bot", "TINP 봇", [
        ("🤖 봇 설정 창", "/trigger bot.act set 98", "red"),
        ("혼자일 때 봇: 켜기", "/trigger bot.act set 1", "green"),
        ("혼자일 때 봇: 끄기", "/trigger bot.act set 2", "gray"),
        ("봇 4마리", "/trigger bot.act set 14", "yellow"),
        ("봇 8마리", "/trigger bot.act set 18", "yellow"),
        ("난이도 1 · 쉬움", "/trigger bot.act set 21", "white"),
        ("난이도 2 · 보통", "/trigger bot.act set 22", "white"),
        ("난이도 3 · 어려움", "/trigger bot.act set 23", "red"),
        ("■ 봇 끄기", "/trigger bot.act set 90", "red"),
        ("? 명령어 도움말", "/function bot:help", "gray")])


PANELS = {"bot": bot_panel}
