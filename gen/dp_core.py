"""Core runtime: load/tick, input, weapons, raycast, damage, reload, HUD, projectiles, throwables."""
import hashlib
from pack import NS, comp, T, TITLE, SUBTITLE, VERSION
import models
import reload_anim
import attach
import melee_anim
from weapons import ALL_WEAPONS as WEAPONS, TOOLS, CLASS_KO, CLASS_EN, BY_ID, CLASS_ORDER, BLADES, GUN_HI

AMMO_IDS = [w.id for w in WEAPONS]

OBJECTIVES = [
    ("t.sys", "dummy"), ("t.tmp", "dummy"), ("t.c", "dummy"),
    ("t.use", "minecraft.used:minecraft.carrot_on_a_stick"),
    ("t.drop", "minecraft.dropped:minecraft.carrot_on_a_stick"),
    ("t.sneak", "minecraft.custom:minecraft.sneak_time"),
    ("t.hurt", "minecraft.custom:minecraft.damage_taken"),
    ("t.leave", "minecraft.custom:minecraft.leave_game"),
    ("t.died", "deathCount"), ("t.pk", "playerKillCount"),
    ("t.hp", "health"),
    ("t.menu", "trigger"), ("t.buy", "trigger"), ("t.pwclaude", "trigger"), ("t.pwt", "dummy"),
    ("t.pid", "dummy"), ("t.held", "dummy"), ("t.hprev", "dummy"), ("t.cd", "dummy"), ("t.hold", "dummy"),
    ("t.rl", "dummy"), ("t.rlmax", "dummy"), ("t.rlid", "dummy"), ("t.spin", "dummy"), ("t.bst", "dummy"),
    ("t.bcd", "dummy"), ("t.bid", "dummy"), ("t.scope", "dummy"), ("t.prot", "dummy"), ("t.stun", "dummy"),
    ("t.burn", "dummy"), ("t.fxh", "dummy"), ("t.fxk", "dummy"), ("t.fxd", "dummy"), ("t.fxf", "dummy"),
    ("t.team", "dummy"), ("t.money", "dummy"), ("t.kev", "dummy"), ("t.helm", "dummy"), ("t.helmt", "dummy"),
    ("t.kills", "dummy"), ("t.deaths", "dummy"), ("t.rk", "dummy"), ("t.resp", "dummy"),
    ("t.plant", "dummy"), ("t.defuse", "dummy"), ("t.life", "dummy"), ("t.own", "dummy"),
    ("t.pdmg", "dummy"), ("t.prad", "dummy"), ("t.pspd", "dummy"), ("t.pgrav", "dummy"), ("t.ptype", "dummy"),
    ("t.bw", "dummy"), ("t.bcool", "dummy"), ("t.blos", "dummy"), ("t.bmag", "dummy"),
    ("t.zone", "dummy"), ("t.ztick", "dummy"), ("t.cap", "dummy"), ("t.carry", "dummy"),
    ("t.kevt", "dummy"), ("t.mhp", "dummy"), ("t.zsh", "dummy"), ("t.pb", "dummy"), ("t.swa", "dummy"), ("t.mkt", "dummy"), ("t.wlh", "dummy"), ("t.dbl", "dummy"), ("t.slid", "dummy"), ("t.slh", "dummy"), ("t.rhp", "dummy"), ("t.pry", "dummy"), ("t.prc", "dummy"), ("t.wlg", "dummy"), ("t.brv", "dummy"), ("t.brhs", "dummy"), ("t.jpt", "dummy"), ("t.gcd", "dummy"), ("t.swt", "dummy"), ("t.swc", "dummy"), ("t.w2a", "dummy"), ("t.w2t", "dummy"), ("t.w2c", "dummy"), ("t.rdm", "dummy"), ("t.rht", "dummy"), ("t.rhh", "dummy"),
    ("t.raf", "dummy"), ("t.rat", "dummy"), ("t.ran", "dummy"), ("t.rai", "dummy"), ("t.rap", "dummy"),
    ("t.raq", "dummy"), ("t.rao", "dummy"), ("t.swi", "dummy"), ("t.swit", "dummy"), ("t.swis", "dummy"), ("t.swf", "dummy"), ("t.lcy", "dummy"), ("t.lct", "dummy"), ("t.lch", "dummy"), ("t.lcid", "dummy"), ("t.lck", "dummy"), ("t.lco", "dummy"), ("t.rbc", "dummy"), ("t.ins", "dummy"), ("t.inst", "dummy"), ("t.insid", "dummy"),   # reload animation frame / total ticks (2026-12-17, reload_anim)
    ("t.rhud", "dummy"), ("t.rlw", "dummy"), ("t.rlf", "dummy"), ("t.rtw", "dummy"), ("t.rtf", "dummy"), ("t.rbw", "dummy"), ("t.rbig", "dummy"), ("t.rpl", "dummy"), ("t.gl", "dummy"), ("t.ship", "dummy"),
]
# skills (dp_skills)
OBJECTIVES += [(o, "dummy") for o in (
    "t.dlgw", "t.dlgk",
    "t.iat",
    # 2026-12-15 skills 123 (lucky card) / 124 (point drop) / 133
    "t.lcs", "t.lcc", "t.lct", "t.pdo", "t.pdp", "t.pda",
    # 2026-12-16 skills 139 (checkmate piece) · 138 (bots' health pool, read by the half shot)
    "t.chp", "bot.dth",
    # 2026-12-17 skill 152 (remote charge: 0 flying, 1 stuck)
    "t.c4s", "t.bmc",
    "t.kit", "t.kitt", "t.sk2", "t.s2b", "t.s2c", "t.s2x", "t.s2d", "t.s2q", "t.s2r", "t.s2k", "t.s2m", "t.sk", "t.skb", "t.skc", "t.skx", "t.skd", "t.skq", "t.skr", "t.skk", "t.skg", "t.skm", "t.sdis", "t.jam", "t.sbar",
    "t.scl", "t.sgold", "t.srap", "t.qkt", "t.chg", "t.grt", "t.rwt", "t.ssec", "t.mga")]
for i in AMMO_IDS:
    OBJECTIVES.append((f"t.a{i}", "dummy"))
    OBJECTIVES.append((f"t.r{i}", "dummy"))
for t in TOOLS:
    OBJECTIVES.append((f"t.g{t[0]}", "dummy"))

OBJECTIVES += [(f"t.u{c}{s}", "dummy") for c in range(9) for s in range(4)]
OBJECTIVES += [(o, "dummy") for o in attach.OBJECTIVES]      # 2026-12-24: gun attachments (gen/attach.py)

CONSTS = [-1, 2, 3, 4, 5, 6, 7, 10, 12, 20, 25, 30, 35, 40, 60, 70, 75, 100, 1000]

TRAIL = {"": 0, "laser": 1, "rail": 2, "plasma": 3}


def cdata(i):
    """custom_data with the id and its bits (held-item detection without NBT reads)."""
    bits = "".join(f",b{k}:1b" for k in range(9) if i >> k & 1)   # b8: ids 256.. (2026-12-15)
    return f"{{tw:{i}{bits},tg:1b}}"


def snbt_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _pitch(w):
    base = {"pistol": 1.55, "smg": 1.75, "rifle": 1.35, "dmr": 1.15, "sniper": 0.85, "shotgun": 1.2, "lmg": 1.25,
            "special": 1.5, "launcher": 1.0, "melee": 1.0}[w.cls]
    off = (int(hashlib.md5(w.key.encode()).hexdigest(), 16) % 9 - 4) * 0.05
    return round(max(0.5, min(2.0, base + off)), 2)


def _optic(w):
    # 2026-12-16 (user request): a gun drawn with an optic (red dot, holo, ACOG, scope ...) aims with Shift even when
    # its table scope is 0; level from models.optic_scope (3 = red-dot 1.35x, 1 = 1.8x, 2 = 3.5x). Melee never.
    if w.cls == "melee":
        return 0
    return models.optic_scope(lambda: models.weapon_model(w))


def weapon_db(p):
    # list index = weapon id; ids without a weapon (120..251) get a placeholder (2026-12-15: ids 252..349)
    rows = ["{id:0}"]
    by = {w.id: w for w in WEAPONS}
    for i in range(1, max(by) + 1):
        if i not in by:
            rows.append(f"{{id:{i}}}")
            continue
        w = by[i]
        d = dict(id=w.id, key=snbt_str(w.key), auto=w.auto, mag=w.mag, res=w.res, rl=w.rl, cd=w.cd,
                 dmg=w.dmg, head=w.head, steps=w.steps, sp=max(1, w.sp), spa=max(1, w.spa), pel=w.pel,
                 pc=w.pc, fx=w.fx_code, scope=w.scope or _optic(w), kick=w.kick, bn=w.bn, spin=w.spin,
                 spd=w.spd, grav=w.grav, rad=w.rad, slot=w.slot, price=w.price, rew=w.reward,
                 tr=TRAIL[w.trail], melee=1 if w.mode == "K" else 0, proj=1 if w.mode == "P" else 0,
                 flame=1 if w.mode == "F" else 0, ci=CLASS_ORDER.index(w.cls), pit=f"{_pitch(w)}f")
        if attach.eligible(w):                   # attachment slots (gen/attach.py): f<slot> = allowed flag per option,
            al = attach.allowed(w)                # l<slot> = the allowed options, n<slot> = how many
            for si, s in enumerate(attach.SLOTS):
                d[f"f{si}"] = "[" + ",".join("1b" if attach.ok(al, s, o) else "0b" for o in range(len(attach.OPTS[s]))) + "]"
                d[f"l{si}"] = "[" + ",".join(str(o) for o in al[s]) + "]"
                d[f"n{si}"] = len(al[s])
                if not al[s]:                     # why the slot is locked (dialogs: tinp.att.lock.<r>)
                    d[f"r{si}"] = snbt_str(attach.lock_reason(w, s))
            d["ck"] = snbt_str(w.cls)
        if melee_anim.has_motion(w):
            d["it"] = melee_anim.ticks(w)        # F inspect motion length (gun/inspect)
        if reload_anim.shell_by_shell(w):
            d["rs"] = "1b"                       # loaded one round at a time (gun/rl_shell)
        if reload_anim.dual(w):
            d["rs"] = "2b"                       # magazine when empty, else one round at a time (frames K+1..2K)
        if reload_anim.kind(w)[0] in ("mag", "pistol"):
            d["bc"] = "2b" if w.key in reload_anim.SLAP else "1b"   # bolt closing click near the reload end (gun/rl_click)
        if reload_anim.cycles(w):
            d["lc"] = f"{reload_anim.cycles(w)}b"  # lever 1 / pump 2 / bolt 3 / break-action kick 4 / revolver hammer 5, after each shot (gun/lc_start)
            d["lco"] = reload_anim.cyc_base(w) + 1   # its first frame
        rows.append("{" + ",".join(f"{k}:{v}" for k, v in d.items()) + "}")
    p.fn("db/weapons", "data modify storage tinp:db w set value [" + ",".join(rows) + "]")


def item_components(p, w):
    name = T(p, f"w.{w.key}", w.ko, w.en, italic=False, color=_cls_color(w.cls))
    cls = T(p, f"cls.{w.cls}", CLASS_KO[w.cls], CLASS_EN[w.cls], italic=False, color="gray")
    lore = [cls]
    if w.mag:
        lore.append({"translate": p.t("lore.stat", "피해 %s · 머리 %s · 탄창 %s", "Dmg %s · Head %s · Mag %s"),
                     "fallback": "피해 %s · 머리 %s · 탄창 %s",
                     "with": [_hp(w.dmg) + (f"×{w.pel}" if w.pel > 1 else ""), _hp(w.head), str(w.mag)],
                     "italic": False, "color": "dark_gray"})
    else:
        lore.append({"translate": p.t("lore.melee", "피해 %s · 머리 %s · 근접", "Dmg %s · Head %s · Melee"),
                     "fallback": "피해 %s · 머리 %s · 근접", "with": [_hp(w.dmg), _hp(w.head)],
                     "italic": False, "color": "dark_gray"})
    # description from gen/weapon_text.txt (one translation key per line; a missing line in one language is blank)
    n = max(len(w.desc), len(w.desc_en))
    for i in range(n):
        ko = w.desc[i] if i < len(w.desc) else ""
        en = w.desc_en[i] if i < len(w.desc_en) else ""
        lore.append(T(p, f"wd.{w.key}.{i}", ko, en, italic=False, color="gray"))
    return (f'minecraft:item_model="{NS}:w/{w.key}",minecraft:custom_name={comp(name)},'
            f'minecraft:custom_data={cdata(w.id)},minecraft:lore={comp(lore)},minecraft:unbreakable={{}},'
            f'minecraft:max_damage={reload_anim.MAXD},minecraft:tooltip_display={{hidden_components:["minecraft:attribute_modifiers","minecraft:unbreakable"]}}')


def _hp(v):
    s = f"{v / 10:.1f}"
    return s[:-2] if s.endswith(".0") else s


def _cls_color(c):
    return {"pistol": "white", "smg": "aqua", "rifle": "green", "dmr": "yellow", "sniper": "gold",
            "shotgun": "red", "lmg": "dark_aqua", "special": "light_purple", "launcher": "dark_red",
            "melee": "gray"}[c]


def build(p):
    weapon_db(p)
    # ------------------------------------------------------------ load
    objs = "\n".join(f"scoreboard objectives add {n} {c}" for n, c in OBJECTIVES)
    consts = "\n".join(f"scoreboard players set #{v} t.c {v}" for v in CONSTS)
    p.fn("sys/world_setup", """
scoreboard players set #wset t.sys 1
difficulty normal
defaultgamemode adventure
gamemode adventure @a[gamemode=survival]
""")
    p.fn("sys/load", f"""
{objs}
{consts}
scoreboard players set #built t.sys 0
function tinp:aug/load
execute unless score #skon t.sys matches 0.. run scoreboard players set #skon t.sys 1
gamerule send_command_feedback false
gamerule show_death_messages true
gamerule show_advancement_messages false
gamerule immediate_respawn true
gamerule keep_inventory true
gamerule natural_health_regeneration false
gamerule mob_griefing false
gamerule mob_drops false
gamerule spawn_mobs false
gamerule spawn_monsters false
gamerule spawn_patrols false
gamerule spawn_phantoms false
gamerule spawn_wandering_traders false
gamerule spawn_wardens false
gamerule advance_time false
gamerule advance_weather false
gamerule fire_spread_radius_around_player 0
gamerule random_tick_speed 0
# 2026-12-16 (user request: a new world is Normal difficulty, Adventure mode): once per world (#wset)
execute unless score #wset t.sys matches 1 run function tinp:sys/world_setup
# locator bar (2026-12-15): off in the normal editions; the locator-bar edition (out/wp) changes the next line to 1
scoreboard players set #wpv t.sys 0
execute if score #wpv t.sys matches 1 run gamerule locator_bar true
execute unless score #wpv t.sys matches 1 run gamerule locator_bar false
time set 6000
weather clear
function tinp:db/weapons
function tinp:att/load
function tinp:map/db
scoreboard players set #pend t.sys 0
execute unless score #init t.sys matches 1 run function tinp:sys/first_load
""")
    p.fn("sys/first_load", f"""
scoreboard players set #init t.sys 1
scoreboard players set #pid t.sys 0
function tinp:arena/first_load
""")
    # ------------------------------------------------------------ tick
    p.fn("sys/tick", """
scoreboard players add #tick t.sys 1
scoreboard players operation #t20 t.sys = #tick t.sys
scoreboard players operation #t20 t.sys %= #20 t.c
execute as @a at @s run function tinp:player/tick
execute as @e[type=minecraft:item] if items entity @s contents *[minecraft:custom_data~{tph:1b}] run kill @s
# 2026-12-15 (user report: right-click sometimes does nothing): with the crosshair on an interaction in reach (own
# shield 1.1 blocks ahead, turret, …) the click goes to it and the "used" stat never counts. A new click on a combat
# interaction (t.tgt, not the rollable barrels t.brl) by someone holding a TINP item counts as a right-click (next tick).
execute as @e[type=minecraft:interaction,tag=t.tgt,tag=!t.brl] if data entity @s interaction run function tinp:sys/ia_fwd
execute if score #pend t.sys matches 1 if score #mapready t.sys matches 1 run function tinp:arena/ready
execute as @e[tag=t.proj] at @s run function tinp:proj/tick
tag @a remove t.insmoke
execute as @e[type=minecraft:marker,tag=t.zonem] at @s run function tinp:zone/tick
execute as @e[type=minecraft:interaction,tag=t.crateh] if data entity @s interaction run function tinp:br/crate_click
execute if score #t20 t.sys matches 0 as @e[type=minecraft:text_display,tag=t.crlab] at @s run function tinp:br/label_tick
execute as @e[tag=t.ske] at @s run function tinp:skill/ent
execute if score #nk t.sys matches 1 if score #t20 t.sys matches 0 unless entity @e[type=minecraft:marker,tag=t.s142] run function tinp:skill/s142/clear
# locator bar: mannequins (bots, range targets) never show on it (only game sites transmit)
execute if score #t20 t.sys matches 0 as @e[type=minecraft:mannequin] run attribute @s minecraft:waypoint_transmit_range base set 0
# labels over placed skills: time left / health, every 5 ticks (2026-12-15)
scoreboard players operation #t5 t.sys = #tick t.sys
scoreboard players operation #t5 t.sys %= #5 t.c
execute if score #t5 t.sys matches 0 run function tinp:skill/lbl_all
execute if score #gimp t.sys matches 1 if score #t20 t.sys matches 0 run function tinp:gim/pending
# map events (gimmicks.EVENTS, 2026-12-15): once a second
execute if score #ev t.sys matches 1.. if score #t20 t.sys matches 0 run function tinp:ev/sec
# terrain gimmicks of the map (gimmicks.TERRAIN, 2026-12-16): pits, bushes, boost pads, markers
function tinp:gim/tick2
execute if entity @e[type=minecraft:marker,tag=t.jp,limit=1] run function tinp:gim/tick
tag @e[type=#tinp:shootable,tag=!t.tgt,tag=!t.ske,tag=!t.notgt] add t.tgt
execute if score #ship t.ship matches 1.. run function tinp:ship/tick
execute if score #t20 t.sys matches 0 run function tinp:ship/sweep
execute as @a[tag=t.glide] at @s run function tinp:ship/glide
execute if score #t20 t.sys matches 0 if score #zt t.sys matches 0.. run function tinp:br/zone_tick
execute if score #t20 t.sys matches 0 if score #zon t.sys matches 1 run function tinp:br/zone_hurt
execute as @e[type=minecraft:text_display,tag=t.rpop] at @s run function tinp:range/pop_tick
kill @e[type=minecraft:experience_orb]
kill @e[type=minecraft:arrow]
""")
    p.json(f"data/minecraft/tags/function/load.json", {"values": [f"{NS}:sys/load"]})
    p.json(f"data/minecraft/tags/function/tick.json", {"values": [f"{NS}:sys/tick"]})

    # ------------------------------------------------------------ player
    p.fn("player/tick", """
execute if entity @s[tag=t.dbg,tag=!t.dbg2] run tellraw @s {"text":"[추적0] 플레이어 틱 실행 중","color":"aqua"}
tag @s[tag=t.dbg] add t.dbg2
execute if entity @s[tag=t.dbg] if score @s t.use matches 1.. run tellraw @s [{"text":"[추적0] 우클릭 점수 ","color":"aqua"},{"score":{"name":"@s","objective":"t.use"}}]
execute unless score @s t.pid matches 1.. run function tinp:player/first
execute if score @s t.leave matches 1.. run function tinp:player/rejoin
scoreboard players enable @s t.menu
execute if score @s t.menu matches 1.. run function tinp:menu/act
execute if score @s t.pwt matches 1.. run function tinp:menu/pw_tick
execute if items entity @s player.cursor *[minecraft:custom_data~{tw:200}] run function tinp:menu/cursor
execute unless items entity @s inventory.8 *[minecraft:custom_data~{tw:200}] if items entity @s container.* *[minecraft:custom_data~{tw:200}] run function tinp:arena/give_menu
scoreboard players enable @s t.buy
execute if score @s t.buy matches 1.. run function tinp:buy/act
execute if score @s t.dlgw matches 1.. run function tinp:buy/dlg_tick
tag @s remove t.crouch
execute if score @s t.sneak matches 1.. run tag @s add t.crouch
scoreboard players set @s t.sneak 0
# skill items carry tg:1b too: skill/swf first (it puts the item back, so swap_back does not see it)
execute if items entity @s weapon.offhand *[minecraft:custom_data~{sk:1b}] run function tinp:skill/swf
execute if items entity @s weapon.offhand *[minecraft:custom_data~{tg:1b}] run function tinp:gun/swap_back
execute if score @s t.swi matches 1.. run function tinp:skill/swi_tick
execute unless score @s t.swi matches 1.. if items entity @s weapon.mainhand *[minecraft:custom_data~{sk:1b},minecraft:custom_model_data] run item modify entity @s weapon.mainhand tinp:sw/f0
scoreboard players set @s t.held 0
execute if items entity @s weapon.mainhand minecraft:carrot_on_a_stick run function tinp:player/held
function tinp:gun/twin
execute if score @s t.died matches 1.. run function tinp:player/died
execute if entity @s[tag=t.rsp] run function tinp:player/rsp_chk
execute if score @s t.kitt matches 1.. run scoreboard players remove @s t.kitt 1
execute if entity @s[tag=t.kitok] unless score @s t.kitt matches 1.. run tag @s remove t.kitok
execute if score @s t.pk matches 1.. run function tinp:player/kill
execute if entity @s[tag=t.ride] unless score #ship t.ship matches 1.. run tag @s remove t.ride
execute if entity @s[tag=t.dbg] if score @s t.use matches 1.. run tellraw @s [{"text":"[추적1] 우클릭 감지 · 손 ","color":"yellow"},{"score":{"name":"@s","objective":"t.held"}},{"text":" · use "},{"score":{"name":"@s","objective":"t.use"}},{"text":" · 태그 "},{"nbt":"Tags","entity":"@s"}]
execute if entity @s[tag=t.armed] run function tinp:gun/tick
execute if score @s t.prot matches 1.. run scoreboard players remove @s t.prot 1
execute if score @s t.stun matches 1.. run function tinp:fx/stun_tick
execute if score @s t.burn matches 1.. run function tinp:fx/burn_tick
function tinp:skill/tick
execute if entity @s[tag=t.ag] run function tinp:aug/tick
execute if score @s t.kevt matches 5 if score #t20 t.sys matches 0 run effect give @s minecraft:night_vision 15 0 true
# no level number on the HUD (2026-12-14 user request, with gamerule locator_bar false + blank bar sprites)
execute if score #t20 t.sys matches 0 run xp set @s 0 levels
# players never show on the locator bar (locator-bar edition: only game sites transmit)
execute if score #t20 t.sys matches 0 run attribute @s minecraft:waypoint_transmit_range base set 0
execute if score #t20 t.sys matches 0 run xp set @s 0 points
function tinp:fx/tick
scoreboard players set @s t.use 0
scoreboard players set @s t.drop 0
scoreboard players set @s t.hurt 0
""")
    p.fn("sys/ia_fwd", """
execute store result score #it t.tmp run data get entity @s interaction.timestamp
execute if score #it t.tmp = @s t.iat run return 0
scoreboard players operation @s t.iat = #it t.tmp
execute on target if items entity @s weapon.mainhand *[minecraft:custom_data~{tg:1b}] run scoreboard players add @s t.use 1
""")
    p.fn("player/held", "\n".join(
        f"execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{b{k}:1b}}] run scoreboard players add @s t.held {1 << k}"
        for k in range(9)))
    p.fn("player/first", """
scoreboard players add #pid t.sys 1
scoreboard players operation @s t.pid = #pid t.sys
tellraw @s ["",{"text":"There Is No Player","color":"aqua","bold":true},{"text":"  Re:START","color":"gray"}]
tellraw @s [{"translate":"tinp.msg.welcome","fallback":"메뉴: 인벤토리(E) 오른쪽 위의 메뉴 아이템 클릭 · 또는 ESC/빠른 메뉴의 There Is No Player 버튼","color":"gray"}]
tellraw @s [{"translate":"tinp.msg.rp","fallback":"리소스팩 There Is No Player_resourcepack을 켜야 총과 화면 효과가 보입니다","color":"dark_gray"}]
function tinp:arena/join
""")
    p.t("msg.welcome", "메뉴: 인벤토리(E) 오른쪽 위의 메뉴 아이템 클릭 · 또는 ESC/빠른 메뉴의 There Is No Player 버튼",
        "Menu: right-click the menu item in slot 9 · or the There Is No Player button in ESC / quick actions")
    p.t("msg.rp", "리소스팩 There Is No Player_resourcepack을 켜야 총과 화면 효과가 보입니다",
        "Turn on the There Is No Player_resourcepack to see guns and screen effects")
    p.fn("player/rejoin", """
scoreboard players reset @s t.leave
function tinp:arena/spawn
""")
    p.fn("player/kill", """
scoreboard players set @s t.pk 0
function tinp:fx/killmark
function tinp:skill/onkill
function tinp:aug/onkill
""")
    p.fn("player/rsp_chk", """
execute store result score #hp t.tmp run data get entity @s Health 100
execute if score #hp t.tmp matches ..0 run return 0
tag @s remove t.rsp
execute if entity @s[gamemode=spectator] run return 0
function tinp:arena/respawn
""")
    p.fn("player/died", """
scoreboard players set @s t.died 0
scoreboard players set @s t.qp -1
attribute @s minecraft:movement_speed modifier remove tinp:att_mv
attribute @s minecraft:movement_speed modifier remove tinp:att_aim
scoreboard players add @s t.deaths 1
posteffect clear @s
tag @s remove t.scoped
scoreboard players set @s t.rl 0
scoreboard players set @s t.ins 0
scoreboard players set @s t.lcy 0
function tinp:gun/rl_clear
scoreboard players set @s t.burn 0
scoreboard players set @s t.stun 0
function tinp:skill/reset_state
function tinp:sup/died
effect give @s minecraft:saturation infinite 0 true
# immediate respawn puts the player at his spawnpoint only after the client answers (a tick or more later), so a tp
# done now would be lost and he would appear at the world spawn (the medium map). Respawn there, at the death spot,
# and move him with arena/respawn once he is alive again (player/rsp_chk). Mode packs may have made him a spectator.
execute at @s run spawnpoint @s ~ ~ ~
tag @s add t.rsp
""")

    # ------------------------------------------------------------ give
    for w in WEAPONS:
        slot = {0: "hotbar.0", 1: "hotbar.1", 2: "hotbar.2"}[w.slot]
        ammo = ""
        if w.mag:
            ammo = f"scoreboard players set @s t.a{w.id} {w.mag}\nscoreboard players set @s t.r{w.id} {w.res}"
        arm = f'function tinp:arm/apply {{loc:"{slot}",id:{w.id}}}' if attach.eligible(w) else ""   # 2026-12-24: armory
        p.fn(f"give/w{w.id}", f"""
item replace entity @s {slot} with minecraft:carrot_on_a_stick[{item_components(p, w)}]
{arm}
{ammo}
""")
    p.fn("give/w", "$function tinp:give/w$(id)")
    tool_slot = {246: "hotbar.3", 247: "hotbar.4", 248: "hotbar.5", 249: "hotbar.6", 250: None, 251: None}
    for tid, key, ko, en, price, mx in TOOLS:
        name = T(p, f"tool.{key}", ko, en, italic=False, color="yellow")
        p.fn(f"give/t{tid}", f"""
execute store result score @s t.g{tid} run clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{tid}}}] 0
scoreboard players add @s t.g{tid} 1
execute if score @s t.g{tid} matches {mx + 1}.. run scoreboard players set @s t.g{tid} {mx}
function tinp:give/tset{tid}
""")
        p.fn(f"give/tset{tid}", f"""
clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{tid}}}]
execute store result storage tinp:tmp tc.n int 1 run scoreboard players get @s t.g{tid}
execute if score @s t.g{tid} matches 1.. run function tinp:give/tset{tid}_m with storage tinp:tmp tc
""")
        item = f'minecraft:carrot_on_a_stick[!minecraft:max_damage,minecraft:item_model="tinp:t/{key}",minecraft:custom_name={comp(name)},minecraft:custom_data={cdata(tid)},minecraft:max_stack_size=4] $(n)'
        # the tool's own hotbar slot holds something else (a weapon, the second skill): give it instead of overwriting
        p.fn(f"give/tset{tid}_m", f"""
{f"$execute if items entity @s {tool_slot[tid]} * run return run give @s " + item + chr(10) if tool_slot[tid] else ""}${f"item replace entity @s {tool_slot[tid]} with" if tool_slot[tid] else "give @s"} minecraft:carrot_on_a_stick[!minecraft:max_damage,minecraft:item_model="tinp:t/{key}",minecraft:custom_name={comp(name)},minecraft:custom_data={cdata(tid)},minecraft:max_stack_size=4] $(n)
""")
    # ammo refill for every weapon
    p.fn("give/refill_all", "\n".join(
        f"scoreboard players set @s t.a{w.id} {w.mag}\nscoreboard players set @s t.r{w.id} {w.res}"
        for w in WEAPONS if w.mag))

    _gun(p)
    attach.build(p)                              # 2026-12-24: gun attachments
    _shot(p)
    _fx(p)
    _hud(p)
    _range(p)
    _proj(p)
    _tools(p)
    _misc_data(p)


def _gun(p):
    p.fn("gun/tick", """
execute if score @s t.drop matches 1.. run function tinp:gun/drop
execute unless score @s t.held = @s t.hprev run function tinp:gun/switch
# 2026-12-24: attachments of the held gun (custom_data bits q0..q12 -> t.qc; changed -> att/changed)
scoreboard players set @s t.qc 0
execute if score @s t.held matches 1..119 run function tinp:att/held
execute if score @s t.held matches 252..349 run function tinp:att/held
execute if score @s t.held matches 410..421 run function tinp:att/held
execute unless score @s t.qc = @s t.qp run function tinp:att/changed
execute if entity @s[tag=t.freload] run function tinp:gun/reload_req
tag @s remove t.freload
execute if score @s t.cd matches 1.. run scoreboard players remove @s t.cd 1
execute if score @s t.rl matches 1.. run function tinp:gun/reload_tick
execute if score @s t.ins matches 1.. run function tinp:gun/ins_tick
execute if score @s t.lcy matches 1.. run function tinp:gun/lc_tick
execute if score @s t.raf matches 1.. unless score @s t.rl matches 1.. unless score @s t.ins matches 1.. unless score @s t.lcy matches 1.. run function tinp:gun/rl_clear
execute unless score @s t.rl matches 1.. unless score @s t.ins matches 1.. unless score @s t.lcy matches 1.. if items entity @s weapon.mainhand *[minecraft:custom_data~{tg:1b},minecraft:damage~{damage:{min:1}}] run item modify entity @s weapon.mainhand tinp:rl/f0
scoreboard players set #fresh t.tmp 0
execute if score @s t.use matches 1.. run scoreboard players set #fresh t.tmp 1
execute if score @s t.use matches 1.. run scoreboard players set @s t.hold 5
execute if entity @s[tag=t.dbg] if score #fresh t.tmp matches 1 run tellraw @s [{"text":"[추적2] gun/tick · 쿨 ","color":"gold"},{"score":{"name":"@s","objective":"t.cd"}},{"text":" · 장전 "},{"score":{"name":"@s","objective":"t.rl"}},{"text":" · 점사 "},{"score":{"name":"@s","objective":"t.bst"}},{"text":" · 기절 "},{"score":{"name":"@s","objective":"t.stun"}}]
execute if score @s t.bst matches 1.. run function tinp:gun/burst_next
execute unless score @s t.hold matches 1.. if score @s t.spin matches 1.. run scoreboard players remove @s t.spin 1
execute if score @s t.held matches 1..119 if score @s t.hold matches 1.. run function tinp:gun/pull
execute if score @s t.held matches 252..349 if score @s t.hold matches 1.. run function tinp:gun/pull
execute if score @s t.held matches 410..421 if score @s t.hold matches 1.. run function tinp:gun/pull
execute if score @s t.held matches 246..251 if score #fresh t.tmp matches 1 run function tinp:tool/throw
execute if score @s t.held matches 210..245 if score #fresh t.tmp matches 1 run function tinp:up/use
execute if score @s t.held matches 200 if score #fresh t.tmp matches 1 run function tinp:menu/open
execute if score @s t.held matches 120..159 if score #fresh t.tmp matches 1 run function tinp:skill/use
execute if score @s t.held matches 160..198 if score #fresh t.tmp matches 1 run function tinp:sup/use
execute if score @s t.held matches 201..206 if score #fresh t.tmp matches 1 run function tinp:sup/use
execute if score @s t.held matches 199 if score #fresh t.tmp matches 1 run function tinp:aug/card_use
execute if score @s t.held matches @ATTLO@..@ATTHI@ if score #fresh t.tmp matches 1 run function tinp:att/item_use
execute if score @s t.hold matches 1.. run scoreboard players remove @s t.hold 1
execute unless score @s t.hold matches 1.. run scoreboard players set @s t.spu 0
execute if score @s t.scope matches 1.. run function tinp:gun/scope
execute if entity @s[tag=t.scoped] unless score @s t.scope matches 1.. run function tinp:gun/unscope
function tinp:hud/show
""".replace("@ATTLO@", str(attach.ITEM_LO)).replace("@ATTHI@", str(attach.ITEM_HI)))
    # Q: weapons (1..119, 252..349) stay on the ground for anyone to pick up; the menu item and throwables come back
    p.fn("gun/drop", """
execute as @e[type=minecraft:item,tag=!t.wd,distance=..4,sort=nearest,limit=1,nbt={Item:{id:"minecraft:carrot_on_a_stick"}}] run tag @s add t.ret
execute unless entity @e[tag=t.ret] run return 0
execute store result score #rid t.tmp run data get entity @e[tag=t.ret,limit=1] Item.components."minecraft:custom_data".tw
# 2026-12-24: the tutorial waits for this (t.tqd)
execute if score #rid t.tmp matches 1..119 run tag @s add t.tqd
execute if score #rid t.tmp matches 252..349 run tag @s add t.tqd
execute if score #rid t.tmp matches 410..421 run tag @s add t.tqd
execute if score #rid t.tmp matches 1..119 run tag @e[tag=t.ret] add t.wd
execute if score #rid t.tmp matches 252..349 run tag @e[tag=t.ret] add t.wd
execute if score #rid t.tmp matches 410..421 run tag @e[tag=t.ret] add t.wd
execute if score #rid t.tmp matches 1..119 run return run tag @e[tag=t.ret] remove t.ret
execute if score #rid t.tmp matches 252..349 run return run tag @e[tag=t.ret] remove t.ret
execute if score #rid t.tmp matches 410..421 run return run tag @e[tag=t.ret] remove t.ret
execute if score #rid t.tmp matches 200 run return run function tinp:menu/dropped
scoreboard players set #rslot t.tmp 0
execute unless items entity @s weapon.mainhand * run scoreboard players set #rslot t.tmp 1
execute if score #rslot t.tmp matches 1 run item replace entity @s weapon.mainhand from entity @e[tag=t.ret,limit=1] contents
execute if score #rslot t.tmp matches 0 run function tinp:gun/return_any
kill @e[tag=t.ret]
""")
    # menu item (inventory.8): clicking it in the inventory picks it up on the cursor -> put it back and open the menu;
    # dropped with Q -> back to its slot
    p.fn("menu/cursor", """
item replace entity @s player.cursor with minecraft:air
function tinp:arena/give_menu
function tinp:menu/open
""")
    p.fn("menu/dropped", """
kill @e[tag=t.ret]
function tinp:arena/give_menu
""")
    # F (swap hands) puts the weapon in the off hand: move it back and reload
    p.fn("gun/swap_back", """
item replace entity @s weapon.mainhand from entity @s weapon.offhand
item replace entity @s weapon.offhand with minecraft:air
tag @s add t.freload
""")
    # 2026-12-17 (user report: "쌍권총이 한 손에만 있고 모델이 겹침", request: both hands, F reloads): Twinfang (7)
    # is one pistol in the main hand; while it is held the off hand gets a second one, a look-alike (tph:1b, not a
    # weapon: no tg) that mirrors it (same item model; the game mirrors the left hand) and plays the same reload
    # frames (gun/rl_set_off). F swaps the hands: the real pistol lands in the off hand, gun/swap_back puts it back
    # and reloads as always, and the look-alike comes back the next tick. Anywhere else it is removed.
    tw = BY_ID[7]
    twin_name = T(p, "w.twin_off", "트윈팽 (왼손)", "Twinfang (left hand)", italic=False, color="gray")
    twin_item = (f'minecraft:carrot_on_a_stick[minecraft:item_model="{NS}:w/{tw.key}",minecraft:custom_name={comp(twin_name)},'
                 f'minecraft:custom_data={{tph:1b}},minecraft:unbreakable={{}},minecraft:max_damage={reload_anim.MAXD},'
                 f'minecraft:tooltip_display={{hidden_components:["minecraft:attribute_modifiers","minecraft:unbreakable"]}}]')
    p.fn("gun/twin", f"""
execute if items entity @s hotbar.* *[minecraft:custom_data~{{tph:1b}}] run clear @s *[minecraft:custom_data~{{tph:1b}}]
execute if items entity @s inventory.* *[minecraft:custom_data~{{tph:1b}}] run clear @s *[minecraft:custom_data~{{tph:1b}}]
execute if items entity @s player.cursor *[minecraft:custom_data~{{tph:1b}}] run item replace entity @s player.cursor with minecraft:air
execute unless score @s t.held matches {tw.id} if items entity @s weapon.offhand *[minecraft:custom_data~{{tph:1b}}] run item replace entity @s weapon.offhand with minecraft:air
execute if score @s t.held matches {tw.id} unless items entity @s weapon.offhand * run item replace entity @s weapon.offhand with {twin_item}
""")
    p.fn("gun/return_any", """
item replace entity @s weapon.offhand from entity @e[tag=t.ret,limit=1] contents
""")
    p.fn("gun/switch", """
scoreboard players operation @s t.hprev = @s t.held
scoreboard players set @s t.qp -1
scoreboard players set @s t.bst 0
scoreboard players set @s t.spin 0
execute if score @s t.rl matches 1.. run function tinp:gun/reload_cancel
execute if entity @s[tag=t.scoped] run function tinp:gun/unscope
scoreboard players set @s t.scope 0
execute if score @s t.held matches 1..119 run function tinp:gun/switch_w
execute if score @s t.held matches 252..349 run function tinp:gun/switch_w
execute if score @s t.held matches 410..421 run function tinp:gun/switch_w
""")
    p.fn("gun/switch_w", """
item modify entity @s weapon.mainhand tinp:rl/f0
execute store result storage tinp:tmp h.id int 1 run scoreboard players get @s t.held
function tinp:gun/switch_m with storage tinp:tmp h
scoreboard players set @s t.cd 4
""")
    p.fn("gun/switch_m", """
$execute store result score @s t.scope run data get storage tinp:db w[$(id)].scope
$execute unless score @s t.a$(id) matches -2147483648.. run function tinp:gun/ammo_new with storage tinp:db w[$(id)]
""")
    p.fn("gun/ammo_new", """
$scoreboard players set @s t.a$(id) $(mag)
$scoreboard players set @s t.r$(id) $(res)
""")
    # state dump for bug reports: /function tinp:debug/me
    p.fn("debug/trace", """
execute if entity @s[tag=t.dbg] run return run function tinp:debug/trace_off
tag @s add t.dbg
tag @s remove t.dbg2
tellraw @s {"text":"추적 켬: 우클릭할 때마다 채팅에 단계가 나와요 · 다시 실행하면 끔","color":"yellow"}
""")
    p.fn("debug/trace_off", """
tag @s remove t.dbg
tag @s remove t.dbg2
tellraw @s {"text":"추적 끔","color":"gray"}
""")
    p.fn("debug/me", "\n".join([
        'tellraw @s {"text":"── TINP 상태 ──","color":"gold"}',
        'tellraw @s [{"text":"태그: ","color":"gray"},{"nbt":"Tags","entity":"@s","color":"white"}]',
        'tellraw @s [{"text":"손 id ","color":"gray"},{"score":{"name":"@s","objective":"t.held"},"color":"white"},{"text":" · 쿨 ","color":"gray"},{"score":{"name":"@s","objective":"t.cd"},"color":"white"},{"text":" · 장전 ","color":"gray"},{"score":{"name":"@s","objective":"t.rl"},"color":"white"},{"text":" · 점사 ","color":"gray"},{"score":{"name":"@s","objective":"t.bst"},"color":"white"},{"text":" · 기절 ","color":"gray"},{"score":{"name":"@s","objective":"t.stun"},"color":"white"},{"text":" · 교란 ","color":"gray"},{"score":{"name":"@s","objective":"t.jam"},"color":"white"}]',
        'tellraw @s [{"text":"스킬 ","color":"gray"},{"score":{"name":"@s","objective":"t.sk"},"color":"white"},{"text":" · 횟수 ","color":"gray"},{"score":{"name":"@s","objective":"t.skc"},"color":"white"},{"text":" · 무력화 ","color":"gray"},{"score":{"name":"@s","objective":"t.sdis"},"color":"white"},{"text":" · 비행선 ","color":"gray"},{"score":{"name":"#ship","objective":"t.ship"},"color":"white"}]',
        'tellraw @s [{"text":"게임 모드 ","color":"gray"},{"nbt":"playerGameType","entity":"@s","color":"white"},{"text":" · 탑승 ","color":"gray"},{"nbt":"RootVehicle.Entity.id","entity":"@s","color":"white"}]',
    ]))
    p.fn("gun/pull", """
execute if score @s t.ins matches 1.. run function tinp:gun/ins_stop
execute if score @s t.rl matches 1.. run return 0
execute if score @s t.cd matches 1.. run return 0
execute if score @s t.bst matches 1.. run return 0
execute if score @s t.stun matches 1.. run return run title @s actionbar {"text":"기절: 사격 불가","color":"red"}
execute if score @s t.jam matches 1.. run return run title @s actionbar {"translate":"tinp.sk.jammed","fallback":"교란됨: 사격 불가","color":"red"}
execute if entity @s[tag=t.dead] run return 0
execute if entity @s[tag=t.ride] run return run title @s actionbar {"text":"비행선에서는 쏠 수 없어요 · Shift로 뛰어내리기","color":"aqua"}
execute store result storage tinp:tmp h.id int 1 run scoreboard players get @s t.held
execute if entity @s[tag=t.dbg] run tellraw @s {"text":"[추적3] 발사 함수 호출","color":"green"}
function tinp:gun/pull_m with storage tinp:tmp h
execute if entity @s[tag=t.dbg] run tellraw @s [{"text":"[추적4] 발사 끝 · 탄창 ","color":"green"},{"score":{"name":"@s","objective":"t.cd"}}]
""")
    p.fn("gun/pull_m", """
$data modify storage tinp:tmp cur set from storage tinp:db w[$(id)]
function tinp:up/apply
function tinp:att/apply
execute if entity @s[tag=t.ag] run function tinp:aug/wstat
function tinp:gun/fire with storage tinp:tmp cur
""")
    p.fn("gun/fire", """
$scoreboard players set #auto t.tmp $(auto)
execute if score #auto t.tmp matches 0 if score #fresh t.tmp matches 0 run return 0
$scoreboard players set #spin t.tmp $(spin)
execute if score #spin t.tmp matches 1.. run scoreboard players add @s t.spin 1
execute if score #spin t.tmp matches 1.. if score @s t.spin < #spin t.tmp run return run playsound minecraft:block.beacon.ambient player @a ~ ~ ~ 0.4 2
$scoreboard players set #mag t.tmp $(mag)
$execute if score #mag t.tmp matches 1.. if score @s t.a$(id) matches ..0 run return run function tinp:gun/empty
# 2026-12-24 무한 perk (attach.py, t.q5 6): half the shots use no round
scoreboard players set #isv t.tmp 0
execute if score @s t.q5 matches 6 store result score #isv t.tmp run random value 0..1
$execute if score #mag t.tmp matches 1.. unless entity @s[tag=t.infmag] unless score #isv t.tmp matches 1 run scoreboard players remove @s t.a$(id) 1
$scoreboard players set @s t.cd $(cd)
execute if score @s t.q5 matches 14 run function tinp:att/pk_spin
execute if entity @s[tag=t.rapid] run scoreboard players operation @s t.cd /= #2 t.c
$scoreboard players set #bn t.tmp $(bn)
execute if score #bn t.tmp matches 2.. run scoreboard players operation @s t.bst = #bn t.tmp
execute if score #bn t.tmp matches 2.. run scoreboard players remove @s t.bst 1
execute if score #bn t.tmp matches 2.. run scoreboard players set @s t.bcd 2
$execute if score #bn t.tmp matches 2.. run scoreboard players set @s t.bid $(id)
execute if data storage tinp:tmp cur.lc unless entity @s[tag=t.bot] unless score @s t.lcy matches 1.. run function tinp:gun/lc_start
function tinp:gun/shoot with storage tinp:tmp cur
""")
    # 2026-12-17 (user request: lever-action guns pull the lever with a sound): after each shot the lever is cycled
    # over the shot's cooldown (t.cd), frames K+1..K+CYC (reload_anim.cycle_frames). t.lcy ticks left of t.lct,
    # t.lch the tick of the closing sound, t.lcid the weapon. Reload, switching weapons or death stop it.
    p.fn("gun/lc_start", f"""
scoreboard players operation @s t.lct = @s t.cd
execute if score @s t.lct matches ..3 run scoreboard players set @s t.lct 4
scoreboard players operation @s t.lcy = @s t.lct
scoreboard players operation @s t.lch = @s t.lct
scoreboard players operation @s t.lch /= #2 t.c
scoreboard players operation @s t.lcid = @s t.held
execute store result score @s t.lck run data get storage tinp:tmp cur.lc
execute if score @s t.lck matches 1 run playsound minecraft:block.iron_trapdoor.open player @a ~ ~ ~ 0.55 1.7
execute if score @s t.lck matches 2 run playsound minecraft:block.piston.contract player @a ~ ~ ~ 0.5 1.6
execute if score @s t.lck matches 3 run playsound minecraft:block.iron_door.open player @a ~ ~ ~ 0.45 1.8
scoreboard players set @s t.raf 0
item modify entity @s weapon.mainhand tinp:rl/start
execute store result score @s t.lco run data get storage tinp:tmp cur.lco
execute unless score @s t.lco matches 1.. run return run scoreboard players set @s t.lcy 0
scoreboard players operation #raf t.tmp = @s t.lco
function tinp:gun/rl_set
""")
    p.fn("gun/lc_tick", f"""
execute unless score @s t.held = @s t.lcid run return run function tinp:gun/lc_stop
execute if score @s t.rl matches 1.. run return run scoreboard players set @s t.lcy 0
scoreboard players remove @s t.lcy 1
execute if score @s t.lcy matches ..0 run return run function tinp:gun/lc_stop
execute if score @s t.lcy = @s t.lch if score @s t.lck matches 1 run playsound minecraft:block.iron_trapdoor.close player @a ~ ~ ~ 0.55 1.9
execute if score @s t.lcy = @s t.lch if score @s t.lck matches 2 run playsound minecraft:block.piston.extend player @a ~ ~ ~ 0.5 1.8
execute if score @s t.lcy = @s t.lch if score @s t.lck matches 3 run playsound minecraft:block.iron_door.close player @a ~ ~ ~ 0.45 1.9
execute if score @s t.lcy = @s t.lch if score @s t.lck matches 4 run playsound minecraft:block.lever.click player @a ~ ~ ~ 0.5 1.7
execute if score @s t.lcy = @s t.lch if score @s t.lck matches 5 run playsound minecraft:block.lever.click player @a ~ ~ ~ 0.45 2.0
scoreboard players operation #raf t.tmp = @s t.lct
scoreboard players operation #raf t.tmp -= @s t.lcy
scoreboard players set #rak t.tmp {reload_anim.CYC}
scoreboard players operation #raf t.tmp *= #rak t.tmp
scoreboard players operation #raf t.tmp /= @s t.lct
execute if score #raf t.tmp >= #rak t.tmp run scoreboard players remove #raf t.tmp 1
scoreboard players operation #raf t.tmp += @s t.lco
function tinp:gun/rl_set
""")
    p.fn("gun/lc_stop", """
scoreboard players set @s t.lcy 0
execute unless score @s t.rl matches 1.. run function tinp:gun/rl_clear
""")
    p.fn("gun/burst_next", """
execute unless score @s t.held = @s t.bid run return run scoreboard players set @s t.bst 0
scoreboard players remove @s t.bcd 1
execute if score @s t.bcd matches 1.. run return 0
execute store result storage tinp:tmp h.id int 1 run scoreboard players get @s t.bid
function tinp:gun/burst_m with storage tinp:tmp h
""")
    p.fn("gun/burst_m", """
$data modify storage tinp:tmp cur set from storage tinp:db w[$(id)]
function tinp:up/apply
function tinp:att/apply
execute if entity @s[tag=t.ag] run function tinp:aug/wstat
$execute if score @s t.a$(id) matches ..0 run return run scoreboard players set @s t.bst 0
scoreboard players set #isv t.tmp 0
execute if score @s t.q5 matches 6 store result score #isv t.tmp run random value 0..1
$execute unless entity @s[tag=t.infmag] unless score #isv t.tmp matches 1 run scoreboard players remove @s t.a$(id) 1
scoreboard players remove @s t.bst 1
scoreboard players set @s t.bcd 2
function tinp:gun/shoot with storage tinp:tmp cur
""")
    # shoot: shared by players and bots (bots set #botsp first)
    p.fn("gun/shoot", """
tag @s add t.shooter
scoreboard players set #skd t.tmp 0
$scoreboard players set #wid t.tmp $(id)
$scoreboard players set #dmg t.tmp $(dmg)
$scoreboard players set #head t.tmp $(head)
$scoreboard players set #range t.tmp $(steps)
$scoreboard players set #pc t.tmp $(pc)
$scoreboard players set #fx t.tmp $(fx)
$scoreboard players set #tr t.tmp $(tr)
$scoreboard players set #pl t.tmp $(pel)
$scoreboard players set #sp t.tmp $(sp)
$execute if entity @s[tag=t.crouch] run scoreboard players set #sp t.tmp $(spa)
# team (t.team, set only by packs such as infection; 0 = everyone is an enemy): no hits on teammates
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
# 2026-12-24 gun perks (attach.py): the shooter's perk for the hit code (players only; bots / skills 0)
scoreboard players set #pk t.tmp 0
execute if score @s t.q5 matches 1.. unless entity @s[tag=t.bot] run scoreboard players operation #pk t.tmp = @s t.q5
# 2026-12-24 night: tracer rounds (magazine option 7) and the shot-wide perks (precision 17, momentum 16)
scoreboard players set #trc t.tmp 0
execute if score @s t.q4 matches 7 unless entity @s[tag=t.bot] run scoreboard players set #trc t.tmp 1
execute if score #pk t.tmp matches 17 run function tinp:att/pk_prec
execute if score #pk t.tmp matches 16 if score @s t.mom matches 1.. run function tinp:att/pk_mom
scoreboard players set #kill t.tmp 0
scoreboard players set #anyhit t.tmp 0
scoreboard players set #headhit t.tmp 0
$scoreboard players set #proj t.tmp $(proj)
$scoreboard players set #melee t.tmp $(melee)
execute if score #proj t.tmp matches 1 run return run function tinp:proj/fire with storage tinp:tmp cur
scoreboard players operation #shp t.tmp = @s t.pid
execute as @e[type=minecraft:interaction,tag=t.shld] if score @s t.own = #shp t.tmp run tag @s add t.myshld
function tinp:shot/pellets
tag @e[tag=t.myshld] remove t.myshld
$execute unless entity @s[tag=t.bot] run function tinp:gun/kick {k:$(kick)}
execute if score #fx t.tmp matches 1 run playsound minecraft:block.piston.contract player @a ~ ~ ~ 0.5 2
execute unless score #fx t.tmp matches 1 unless score @s t.q1 matches 1 run function tinp:gun/sound with storage tinp:tmp cur
execute unless score #fx t.tmp matches 1 if score @s t.q1 matches 1 run function tinp:att/sound_s with storage tinp:tmp cur
execute unless score #fx t.tmp matches 1 if score #melee t.tmp matches 0 unless score @s t.q1 matches 2 run function tinp:fx/muzzle
execute if score #anyhit t.tmp matches 1 run function tinp:fx/hitmark
execute if score #pk t.tmp matches 16 run function tinp:att/pk_mom_after
scoreboard players set #wid t.tmp 0
tag @s remove t.shooter
""")
    p.fn("gun/sound", """
execute if score #pl t.tmp matches 2.. run return run playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.5 1.7
execute if score #range t.tmp matches ..24 run return run playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 0.8 1.1
$execute if score #dmg t.tmp matches 150.. run return run playsound minecraft:entity.firework_rocket.blast player @a ~ ~ ~ 1.4 $(pit)
$playsound minecraft:entity.firework_rocket.blast player @a ~ ~ ~ 0.8 $(pit)
$playsound minecraft:block.note_block.snare player @a ~ ~ ~ 0.3 $(pit)
""")
    p.fn("gun/kick", """
$scoreboard players set #k t.tmp $(k)
execute store result score #kj t.tmp run random value 80..120
scoreboard players operation #k t.tmp *= #kj t.tmp
scoreboard players operation #k t.tmp /= #100 t.c
execute if entity @s[tag=t.crouch] run scoreboard players operation #k t.tmp /= #2 t.c
execute store result score #ky t.tmp run random value -40..40
execute if score @s t.qc matches 1.. run function tinp:att/kick
execute store result storage tinp:tmp k.p float -0.01 run scoreboard players get #k t.tmp
execute store result storage tinp:tmp k.y float 0.01 run scoreboard players get #ky t.tmp
function tinp:gun/kick_m with storage tinp:tmp k
""")
    p.fn("gun/kick_m", "$rotate @s ~$(y) ~$(p)")
    p.fn("gun/empty", """
execute if score #fresh t.tmp matches 1 run playsound minecraft:block.dispenser.fail player @s ~ ~ ~ 0.6 1.6
function tinp:gun/reload_req
""")
    # reload
    p.fn("gun/reload_req", """
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..349 unless score @s t.held matches 410..421 run return 0
execute if score @s t.rl matches 1.. run return 0
execute store result storage tinp:tmp h.id int 1 run scoreboard players get @s t.held
function tinp:gun/reload_req_m with storage tinp:tmp h
""")
    p.fn("gun/reload_req_m", """
$data modify storage tinp:tmp cur set from storage tinp:db w[$(id)]
function tinp:up/apply
function tinp:att/apply
execute if entity @s[tag=t.ag] run function tinp:aug/wstat
function tinp:gun/reload_req2 with storage tinp:tmp cur
""")
    p.fn("gun/reload_req2", """
$scoreboard players set #mag t.tmp $(mag)
execute if score #mag t.tmp matches 0 if data storage tinp:tmp cur{melee:1} if data storage tinp:tmp cur.it run return run function tinp:gun/inspect
execute if score #mag t.tmp matches 0 run return 0
$execute if score @s t.a$(id) >= #mag t.tmp run return 0
$execute if score @s t.r$(id) matches ..0 unless entity @s[tag=t.infres] run return run playsound minecraft:block.dispenser.fail player @s ~ ~ ~ 0.6 1.2
$scoreboard players set @s t.rl $(rl)
$scoreboard players set @s t.rlmax $(rl)
execute if entity @s[tag=t.rapid] run scoreboard players add @s t.rl 1
execute if entity @s[tag=t.rapid] run scoreboard players operation @s t.rl /= #2 t.c
scoreboard players set @s t.ran 0
scoreboard players set @s t.rao 0
scoreboard players set @s t.rbc 0
execute if data storage tinp:tmp cur{bc:1b} run scoreboard players set @s t.rbc 1
execute if data storage tinp:tmp cur{bc:2b} run scoreboard players set @s t.rbc 2
scoreboard players operation #rn t.tmp = #mag t.tmp
$scoreboard players operation #rn t.tmp -= @s t.a$(id)
$execute unless entity @s[tag=t.infres] run scoreboard players operation #rn t.tmp < @s t.r$(id)
execute if data storage tinp:tmp cur{rs:1b} if score #rn t.tmp matches 1.. run function tinp:gun/rl_shell
$execute if data storage tinp:tmp cur{rs:2b} if score @s t.a$(id) matches 1.. if score #rn t.tmp matches 1.. run function tinp:gun/rl_shell2
$scoreboard players set @s t.rlid $(id)
scoreboard players set @s t.bst 0
playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 0.8 1.3
scoreboard players operation @s t.rat = @s t.rl
scoreboard players set @s t.raf 0
item modify entity @s weapon.mainhand tinp:rl/start
function tinp:gun/rl_anim
""")
    # 2026-12-17 (user request): one-round-at-a-time weapons (reload_anim.PHASE) reload only the missing rounds:
    # time = opening + rounds x per round + closing, where opening = closing = 15% of the full reload time and the
    # rest is split over the magazine, so a full reload takes as long as before and one round much less.
    # t.ran rounds, t.rai opening, t.rap one round, t.raq closing (ticks); rl_anim plays the round loop t.ran times.
    p.fn("gun/rl_shell", """
scoreboard players operation @s t.ran = #rn t.tmp
scoreboard players operation @s t.rai = @s t.rl
scoreboard players operation @s t.rai *= #3 t.c
scoreboard players set #rq t.tmp 20
scoreboard players operation @s t.rai /= #rq t.tmp
execute if score @s t.rai matches ..0 run scoreboard players set @s t.rai 1
scoreboard players operation @s t.raq = @s t.rai
scoreboard players operation @s t.rap = @s t.rl
scoreboard players operation @s t.rap -= @s t.rai
scoreboard players operation @s t.rap -= @s t.raq
execute if score #mag t.tmp matches 1.. run scoreboard players operation @s t.rap /= #mag t.tmp
execute if score @s t.rap matches ..1 run scoreboard players set @s t.rap 2
scoreboard players operation @s t.rl = @s t.rap
scoreboard players operation @s t.rl *= @s t.ran
scoreboard players operation @s t.rl += @s t.rai
scoreboard players operation @s t.rl += @s t.raq
""")
    # magazine + one at a time (reload_anim.dual) with rounds still in: the one-at-a-time frames are K+1..2K
    p.fn("gun/rl_shell2", f"""
scoreboard players set @s t.rao {reload_anim.K}
function tinp:gun/rl_shell
""")
    p.fn("gun/reload_tick", """
execute unless score @s t.held = @s t.rlid run return run function tinp:gun/reload_cancel
scoreboard players remove @s t.rl 1
execute if score @s t.rl matches 6 run playsound minecraft:block.iron_trapdoor.close player @a ~ ~ ~ 0.7 1.6
execute if score @s t.rl matches 1.. run function tinp:gun/rl_anim
execute if score @s t.rl matches 0 run function tinp:gun/reload_done
""")
    p.fn("gun/reload_cancel", """
scoreboard players set @s t.rl 0
scoreboard players set @s t.raf 0
scoreboard players set @s t.ran 0
scoreboard players set @s t.rao 0
""")
    # 2026-12-17 (reload animation, gen/reload_anim.py): the held weapon's minecraft:damage is the reload frame
    # 1..K (the item model picks the frame in the hand; damage is the one component that does not replay the swap
    # animation), 0 = normal model. Frame = elapsed * K / total + 1, written only when it changes.
    p.fn("gun/rl_anim", f"""
execute if score @s t.ran matches 1.. run return run function tinp:gun/rl_anim_s
scoreboard players operation #raf t.tmp = @s t.rat
scoreboard players operation #raf t.tmp -= @s t.rl
scoreboard players set #rak t.tmp {reload_anim.K}
scoreboard players operation #raf t.tmp *= #rak t.tmp
execute if score @s t.rat matches 1.. run scoreboard players operation #raf t.tmp /= @s t.rat
scoreboard players add #raf t.tmp 1
execute if score #raf t.tmp > #rak t.tmp run scoreboard players operation #raf t.tmp = #rak t.tmp
execute if score #raf t.tmp matches ..0 run scoreboard players set #raf t.tmp 1
execute if score #raf t.tmp = @s t.raf run return 0
execute if score @s t.rbc matches 1.. if score #raf t.tmp matches {int(reload_anim.BOLT_CLOSE_T * reload_anim.K + 0.5) + 1}.. unless score @s t.raf matches {int(reload_anim.BOLT_CLOSE_T * reload_anim.K + 0.5) + 1}.. run function tinp:gun/rl_click
scoreboard players operation @s t.raf = #raf t.tmp
execute if items entity @s weapon.offhand *[minecraft:custom_data~{{tph:1b}}] run function tinp:gun/rl_set_off
""" + "\n".join(f"execute if score #raf t.tmp matches {i} run return run item modify entity @s weapon.mainhand tinp:rl/f{i}"
                for i in range(1, reload_anim.K + 1)))
    # one round at a time: #re = elapsed ticks; opening frames 1..FI, then the round loop (FI+1..FI+FL) once per
    # round (a click each time a round starts), then the closing frames up to K
    FI, FL, K_ = reload_anim.FI, reload_anim.FL, reload_anim.K
    p.fn("gun/rl_anim_s", f"""
scoreboard players operation #re t.tmp = @s t.rat
scoreboard players operation #re t.tmp -= @s t.rl
execute if score #re t.tmp < @s t.rai run return run function tinp:gun/rl_anim_o
scoreboard players operation #re t.tmp -= @s t.rai
scoreboard players operation #rw t.tmp = @s t.rap
scoreboard players operation #rw t.tmp *= @s t.ran
execute if score #re t.tmp >= #rw t.tmp run return run function tinp:gun/rl_anim_c
scoreboard players operation #re t.tmp %= @s t.rap
execute if score #re t.tmp matches 0 run playsound minecraft:item.crossbow.loading_end player @a ~ ~ ~ 0.5 1.7
scoreboard players set #rak t.tmp {FL}
scoreboard players operation #raf t.tmp = #re t.tmp
scoreboard players operation #raf t.tmp *= #rak t.tmp
scoreboard players operation #raf t.tmp /= @s t.rap
execute if score #raf t.tmp >= #rak t.tmp run scoreboard players remove #raf t.tmp 1
scoreboard players add #raf t.tmp {FI + 1}
scoreboard players operation #raf t.tmp += @s t.rao
function tinp:gun/rl_set
""")
    p.fn("gun/rl_anim_o", f"""
scoreboard players set #rak t.tmp {FI}
scoreboard players operation #raf t.tmp = #re t.tmp
scoreboard players operation #raf t.tmp *= #rak t.tmp
scoreboard players operation #raf t.tmp /= @s t.rai
execute if score #raf t.tmp >= #rak t.tmp run scoreboard players remove #raf t.tmp 1
scoreboard players add #raf t.tmp 1
scoreboard players operation #raf t.tmp += @s t.rao
function tinp:gun/rl_set
""")
    p.fn("gun/rl_anim_c", f"""
scoreboard players operation #re t.tmp -= #rw t.tmp
scoreboard players set #rak t.tmp {K_ - FI - FL}
scoreboard players operation #raf t.tmp = #re t.tmp
scoreboard players operation #raf t.tmp *= #rak t.tmp
scoreboard players operation #raf t.tmp /= @s t.raq
execute if score #raf t.tmp >= #rak t.tmp run scoreboard players set #raf t.tmp {K_ - FI - FL - 1}
scoreboard players add #raf t.tmp {FI + FL + 1}
scoreboard players operation #raf t.tmp += @s t.rao
function tinp:gun/rl_set
""")
    # 2026-12-17 (user request): F with a melee weapon plays its own inspect motion (melee_anim): the same frames
    # as a reload (damage 1..K), t.ins ticks left of t.inst, t.insid = the weapon; switching, attacking (gun/pull)
    # or dying stops it; F again while it plays does nothing
    p.fn("gun/inspect", f"""
execute if score @s t.ins matches 1.. run return 0
execute store result score @s t.inst run data get storage tinp:tmp cur.it
execute if score @s t.inst matches ..0 run return 0
scoreboard players operation @s t.ins = @s t.inst
scoreboard players operation @s t.insid = @s t.held
scoreboard players set @s t.raf 0
item modify entity @s weapon.mainhand tinp:rl/start
playsound minecraft:item.armor.equip_chain player @a ~ ~ ~ 0.5 1.4
scoreboard players set #raf t.tmp 1
function tinp:gun/rl_set
""")
    p.fn("gun/ins_tick", f"""
execute unless score @s t.held = @s t.insid run return run function tinp:gun/ins_stop
scoreboard players remove @s t.ins 1
execute if score @s t.ins matches ..0 run return run function tinp:gun/ins_stop
scoreboard players operation #raf t.tmp = @s t.inst
scoreboard players operation #raf t.tmp -= @s t.ins
scoreboard players set #rak t.tmp {K_}
scoreboard players operation #raf t.tmp *= #rak t.tmp
scoreboard players operation #raf t.tmp /= @s t.inst
execute if score #raf t.tmp >= #rak t.tmp run scoreboard players remove #raf t.tmp 1
scoreboard players add #raf t.tmp 1
function tinp:gun/rl_set
""")
    p.fn("gun/ins_stop", """
scoreboard players set @s t.ins 0
function tinp:gun/rl_clear
""")
    # write frame #raf if it changed
    # the bolt / slide closing at the end of a magazine reload (reload_anim.BOLT_CLOSE_T): a click, a slap for SLAP
    p.fn("gun/rl_click", """
execute if score @s t.rbc matches 1 run playsound minecraft:block.iron_trapdoor.close player @a ~ ~ ~ 0.6 1.6
execute if score @s t.rbc matches 2 run playsound minecraft:block.iron_door.close player @a ~ ~ ~ 0.7 1.35
execute if score @s t.rbc matches 2 run playsound minecraft:entity.player.attack.knockback player @a ~ ~ ~ 0.4 1.6
""")
    p.fn("gun/rl_set", """
execute if score #raf t.tmp = @s t.raf run return 0
scoreboard players operation @s t.raf = #raf t.tmp
execute if items entity @s weapon.offhand *[minecraft:custom_data~{tph:1b}] run function tinp:gun/rl_set_off
""" + "\n".join(f"execute if score #raf t.tmp matches {i} run return run item modify entity @s weapon.mainhand tinp:rl/f{i}"
                for i in range(1, reload_anim.NMAX + 1)))
    # back to the normal model (reload finished or stopped): only a TINP item in the main hand is touched
    p.fn("gun/rl_set_off", "\n".join(f"execute if score #raf t.tmp matches {i} run return run item modify entity @s weapon.offhand tinp:rl/f{i}"
                                       for i in range(1, reload_anim.NMAX + 1)))
    p.fn("gun/rl_clear", """
scoreboard players set @s t.raf 0
execute if items entity @s weapon.offhand *[minecraft:custom_data~{tph:1b}] run item modify entity @s weapon.offhand tinp:rl/f0
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{tg:1b}] run item modify entity @s weapon.mainhand tinp:rl/f0
""")
    for i in range(reload_anim.NMAX + 1):
        p.json(f"data/tinp/item_modifier/rl/f{i}.json", {"type": "minecraft:set_components", "components": {"minecraft:damage": i}})
    # first reload of a weapon made before this version: add unbreakable (hides the durability bar); the same
    # tooltip_display as item_components, so for new weapons this changes nothing
    p.json("data/tinp/item_modifier/rl/start.json", {"type": "minecraft:set_components", "components": {
        "minecraft:unbreakable": {},
        "minecraft:max_damage": reload_anim.MAXD,
        "minecraft:tooltip_display": {"hidden_components": ["minecraft:attribute_modifiers", "minecraft:unbreakable"]}}})
    p.fn("gun/reload_done", """
function tinp:gun/rl_clear
tag @s add t.trl
scoreboard players set @s t.mom 0
execute store result storage tinp:tmp h.id int 1 run scoreboard players get @s t.rlid
function tinp:gun/reload_done_m with storage tinp:tmp h
""")
    p.fn("gun/reload_done_m", """
$data modify storage tinp:tmp cur set from storage tinp:db w[$(id)]
function tinp:up/apply
function tinp:att/apply
execute if entity @s[tag=t.ag] run function tinp:aug/wstat
function tinp:gun/refill with storage tinp:tmp cur
""")
    p.fn("gun/refill", """
$scoreboard players set #take t.tmp $(mag)
$scoreboard players operation #take t.tmp -= @s t.a$(id)
$execute unless entity @s[tag=t.infres] run scoreboard players operation #take t.tmp < @s t.r$(id)
$scoreboard players operation @s t.a$(id) += #take t.tmp
$execute unless entity @s[tag=t.infres] run scoreboard players operation @s t.r$(id) -= #take t.tmp
""")
    # scope (crouch while holding a scoped weapon)
    p.fn("gun/scope", """
execute if entity @s[tag=t.crouch,tag=!t.scoped] run function tinp:gun/scope_on
execute if entity @s[tag=!t.crouch,tag=t.scoped] run function tinp:gun/unscope
execute if entity @s[tag=t.scoped] run effect give @s minecraft:slowness 1 0 true
""")
    p.fn("gun/scope_on", """
tag @s add t.scoped
execute if score @s t.scope matches 1 run posteffect add @s tinp:scope
execute if score @s t.scope matches 2 run posteffect add @s tinp:scope2
execute if score @s t.scope matches 3 run posteffect add @s tinp:scope3
""" + "".join(f"execute if score @s t.scope matches {lv} run posteffect add @s tinp:scope{lv}\n" for lv in range(4, 13)) + """execute if score @s t.qm matches ..-1 run function tinp:att/aim_on
playsound minecraft:item.spyglass.use player @s ~ ~ ~ 0.6 1.2
""")
    p.fn("gun/unscope", """
tag @s remove t.scoped
posteffect remove @s tinp:scope
posteffect remove @s tinp:scope2
posteffect remove @s tinp:scope3
""" + "".join(f"posteffect remove @s tinp:scope{lv}\n" for lv in range(4, 13)) + """attribute @s minecraft:movement_speed modifier remove tinp:att_aim
effect clear @s minecraft:slowness
""")


def _shot(p):
    p.fn("shot/pellets", """
scoreboard players remove #pl t.tmp 1
execute store result storage tinp:tmp spr.s int 1 run scoreboard players get #sp t.tmp
function tinp:shot/spread with storage tinp:tmp spr
execute if score #pl t.tmp matches 1.. run function tinp:shot/pellets
""")
    p.fn("shot/spread", """
$execute store result storage tinp:ray y float 0.01 run random value -$(s)..$(s)
$execute store result storage tinp:ray p float 0.01 run random value -$(s)..$(s)
function tinp:shot/cast with storage tinp:ray
""")
    p.fn("shot/cast", """
$execute anchored eyes positioned ^ ^ ^ rotated ~$(y) ~$(p) run function tinp:shot/start
""")
    p.fn("shot/start", """
scoreboard players operation #steps t.tmp = #range t.tmp
scoreboard players operation #pierce t.tmp = #pc t.tmp
execute if score #pierce t.tmp matches ..0 run scoreboard players set #pierce t.tmp 1
scoreboard players set #tc t.tmp 0
# wall piercing (2026-12-17, skill weapon 151): #wp = ray steps (4 per block) allowed inside solid blocks; only the
# skill weapon sets it and puts it back to 0 after its shot, every other shot starts with 0
scoreboard players set #wpb t.tmp 0
execute if score #wp t.tmp matches 1.. run scoreboard players operation #wpb t.tmp = #wp t.tmp
function tinp:shot/step
tag @e[tag=t.hit] remove t.hit
""")
    p.fn("shot/step", """
scoreboard players remove #steps t.tmp 1
execute positioned ~-0.999 ~-0.999 ~-0.999 as @e[tag=t.tgt,tag=!t.shooter,tag=!t.myshld,tag=!t.hit,dx=0,dy=0,dz=0] positioned ~0.998 ~0.998 ~0.998 if entity @s[dx=0,dy=0,dz=0] run function tinp:shot/hit
execute if score #pierce t.tmp matches ..0 run return 0
execute unless block ~ ~ ~ #tinp:ray_pass unless score #wpb t.tmp matches 1.. run return run function tinp:shot/impact
execute unless block ~ ~ ~ #tinp:ray_pass run function tinp:shot/wall
scoreboard players add #tc t.tmp 1
execute if score #tc t.tmp matches 6.. run function tinp:shot/trail
execute if score #steps t.tmp matches 1.. positioned ^ ^ ^0.25 run function tinp:shot/step
""")
    p.fn("shot/trail", """
scoreboard players set #tc t.tmp 0
execute if score #fx t.tmp matches 1 run return 0
execute if score #range t.tmp matches ..24 run return 0
execute if score #trc t.tmp matches 1 run return run particle minecraft:dust{color:[1.0,0.25,0.15],scale:1.0} ~ ~ ~ 0 0 0 0 2 force @a
execute if score #tr t.tmp matches 1 run return run particle minecraft:dust{color:[0.3,0.9,1.0],scale:0.6} ~ ~ ~ 0 0 0 0 1 force @a
execute if score #tr t.tmp matches 2 run return run particle minecraft:end_rod ~ ~ ~ 0 0 0 0 1 force @a
execute if score #tr t.tmp matches 3 run return run particle minecraft:dust{color:[0.8,0.3,1.0],scale:0.8} ~ ~ ~ 0 0 0 0 1 force @a
execute if score #fx t.tmp matches 2 run return run particle minecraft:small_flame ~ ~ ~ 0 0 0 0 1 force @a
execute if score #fx t.tmp matches 3 run return run particle minecraft:snowflake ~ ~ ~ 0 0 0 0 1 force @a
particle minecraft:dust{color:[1.0,0.85,0.45],scale:0.35} ~ ~ ~ 0 0 0 0 1 force @a
""")
    p.fn("shot/wall", """
scoreboard players remove #wpb t.tmp 1
particle minecraft:electric_spark ~ ~ ~ 0.05 0.05 0.05 0.05 1 normal @a
""")
    p.fn("shot/impact", """
# destructible walls (gimmicks.py, 2026-12-15): guns 3 hits, melee 2
execute if block ~ ~ ~ #tinp:breakable run function tinp:wl/shot
execute if score #range t.tmp matches ..24 run return 0
particle minecraft:smoke ~ ~ ~ 0.02 0.02 0.02 0.01 2 normal @a
particle minecraft:crit ~ ~ ~ 0 0 0 0.12 2 normal @a
""")
    p.fn("shot/hit", """
tag @s add t.hit
execute if score #steam t.tmp matches 1.. if score @s t.team = #steam t.tmp run return 0
scoreboard players set #isHead t.tmp 0
execute unless entity @s[type=minecraft:player,tag=t.crouch] positioned ~ ~-1.65 ~ if entity @s[distance=..0.33] run scoreboard players set #isHead t.tmp 1
execute if entity @s[type=minecraft:player,tag=t.crouch] positioned ~ ~-1.35 ~ if entity @s[distance=..0.3] run scoreboard players set #isHead t.tmp 1
scoreboard players operation #d t.tmp = #dmg t.tmp
execute if score #isHead t.tmp matches 1 run scoreboard players operation #d t.tmp = #head t.tmp
execute if score #isHead t.tmp matches 0 if score @s t.kev matches 1.. unless score #pk t.tmp matches 7 run function tinp:dmg/kev
execute if score #isHead t.tmp matches 1 if score @s t.helm matches 1.. unless score #pk t.tmp matches 7 run function tinp:dmg/helm
execute if score #pk t.tmp matches 12 if entity @s[type=minecraft:player] run function tinp:att/pk_exec
execute if score #isHead t.tmp matches 1 run scoreboard players set #headhit t.tmp 1
execute if score #isHead t.tmp matches 1 run particle minecraft:enchanted_hit ~ ~ ~ 0.1 0.1 0.1 0.3 6 normal @a
execute if score #isHead t.tmp matches 0 run particle minecraft:damage_indicator ~ ~ ~ 0.1 0.1 0.1 0.1 2 normal @a
scoreboard players set #anyhit t.tmp 1
scoreboard players remove #pierce t.tmp 1
execute if score #fx t.tmp matches 2 run scoreboard players set @s t.burn 60
execute if score #fx t.tmp matches 3 run effect give @s minecraft:slowness 2 2 true
execute if score #fx t.tmp matches 5 run scoreboard players set @s t.stun 20
execute if score #pk t.tmp matches 1 run scoreboard players set @s t.burn 60
# 2026-12-24 night: tracer glow + the on-hit perks
execute if score #trc t.tmp matches 1 run effect give @s minecraft:glowing 3 0 true
execute if score #pk t.tmp matches 9 run function tinp:att/pk_frost
execute if score #pk t.tmp matches 10 if entity @s[type=minecraft:player] run effect give @s minecraft:poison 3 1 true
execute if score #pk t.tmp matches 10 unless entity @s[type=minecraft:player] run effect give @s minecraft:wither 3 0 true
execute if score #pk t.tmp matches 13 run function tinp:att/pk_shock
scoreboard players operation #dlh t.tmp = #d t.tmp
function tinp:dmg/apply
execute if score #pk t.tmp matches 11 as @e[tag=t.shooter,type=minecraft:player,limit=1] run function tinp:att/pk_leech
execute if score #pk t.tmp matches 8 at @s run function tinp:att/pk_blast
execute if score #pk t.tmp matches 18 run function tinp:att/pk_knock
# 2026-12-24 night special weapon: 중력 견인총 (421) pulls the target toward the shooter
execute if score #wid t.tmp matches 421 run function tinp:att/sp_pull
execute if score #fx t.tmp matches 4 at @s run function tinp:shot/arc
execute if score #pk t.tmp matches 4 unless score #fx t.tmp matches 4 at @s run function tinp:shot/arc
execute if score #pk t.tmp matches 2 at @s run function tinp:att/gale
""")
    p.fn("dmg/kev", "function tinp:sup/kev")
    p.fn("dmg/helm", "function tinp:sup/helm")
    p.fn("dmg/apply", """
execute if entity @s[tag=t.rtg] run return run function tinp:range/hit
execute if entity @s[tag=t.brl] run return run function tinp:skill/s29/hit
execute if entity @s[tag=t.sturh] run return run function tinp:skill/s1/hit
execute if entity @s[tag=t.shld] run return run function tinp:skill/s45/hit
execute if score @s t.prot matches 1.. run return 0
# parry (skill 35, 2026-12-15): blocked while it lasts, a close attacker takes damage back
scoreboard players set #pry t.tmp 0
execute if score @s t.pry matches 1.. run function tinp:skill/s35/chk
execute if score #pry t.tmp matches 1 run return 0
# 2026-12-24 night special weapon: 무쇠 프라이팬 (415) held = 25% less damage
execute if score @s t.held matches 415 run function tinp:att/sp_pan
# hunter's mark (skill 95): +30% while marked
execute if score @s t.mkt matches 1.. run function tinp:skill/s95/amp
# augments (dp_augs): damage %, on-hit effects, reflect
function tinp:aug/hit
# 주사위는 굴려졌다 (skill 138, 2026-12-16): a half shot leaves 1..4 HP
execute if score #dice t.tmp matches 1 run function tinp:skill/s138/half
execute if score #dice t.tmp matches 1 if score #d t.tmp matches ..0 run return 0
execute store result storage tinp:tmp d.a float 0.1 run scoreboard players get #d t.tmp
execute if score #skd t.tmp matches 1 run return run function tinp:dmg/apply_s with storage tinp:tmp d
function tinp:dmg/apply_m with storage tinp:tmp d
""")
    p.fn("dmg/apply_m", "$damage @s $(a) tinp:bullet by @e[tag=t.shooter,limit=1]")
    # skills set #skd 1 (skill/own); guns, throwables and projectiles set it back to 0 -> own kill message
    p.fn("dmg/apply_s", "$damage @s $(a) tinp:skill by @e[tag=t.shooter,limit=1]")
    # chain lightning: 60% to 3 nearby targets
    p.fn("shot/arc", """
scoreboard players operation #d t.tmp = #dmg t.tmp
scoreboard players operation #d t.tmp *= #60 t.c
scoreboard players operation #d t.tmp /= #100 t.c
particle minecraft:electric_spark ~ ~1 ~ 0.4 0.6 0.4 0.3 12 normal @a
execute as @e[tag=t.tgt,tag=!t.hit,tag=!t.shooter,distance=0.1..5,sort=nearest,limit=3] at @s run function tinp:shot/arc_hit
""")
    p.fn("shot/arc_hit", """
execute if score #steam t.tmp matches 1.. if score @s t.team = #steam t.tmp run return 0
tag @s add t.hit
particle minecraft:electric_spark ~ ~1 ~ 0.3 0.6 0.3 0.25 14 normal @a
function tinp:dmg/apply
""")


def _fx(p):
    p.fn("fx/tick", """
execute if score @s t.hurt matches 1.. run function tinp:fx/hurt
execute if score @s t.fxh matches 1.. run scoreboard players remove @s t.fxh 1
execute if score @s t.fxh matches 0 run posteffect remove @s tinp:hit
execute if score @s t.fxh matches 0 run posteffect remove @s tinp:head
execute if score @s t.fxh matches 0 run scoreboard players reset @s t.fxh
execute if score @s t.fxd matches 1.. run scoreboard players remove @s t.fxd 1
execute if score @s t.fxd matches 0 run posteffect remove @s tinp:hurt
execute if score @s t.fxd matches 0 run scoreboard players reset @s t.fxd
execute if score @s t.fxk matches 1.. run scoreboard players remove @s t.fxk 1
execute if score @s t.fxk matches 0 run posteffect remove @s tinp:kill
execute if score @s t.fxk matches 0 run scoreboard players reset @s t.fxk
execute if score @s t.fxf matches 1.. run scoreboard players remove @s t.fxf 1
execute if score @s t.fxf matches 0 run posteffect remove @s tinp:flash
execute if score @s t.fxf matches 0 run scoreboard players reset @s t.fxf
execute if entity @s[tag=!t.lowhp] if score @s t.hp matches 1..6 run function tinp:fx/lowhp_on
execute if entity @s[tag=t.lowhp] unless score @s t.hp matches 1..6 run function tinp:fx/lowhp_off
""")
    p.fn("fx/hurt", """
posteffect add @s tinp:hurt
scoreboard players set @s t.fxd 5
""")
    p.fn("fx/lowhp_on", "tag @s add t.lowhp\nposteffect add @s tinp:lowhp")
    p.fn("fx/lowhp_off", "tag @s remove t.lowhp\nposteffect remove @s tinp:lowhp")
    p.fn("fx/hitmark", """
execute if entity @s[tag=t.bot] run return 0
execute if score #headhit t.tmp matches 1 run return run function tinp:fx/headmark
posteffect add @s tinp:hit
scoreboard players set @s t.fxh 3
playsound minecraft:entity.arrow.hit_player player @s ~ ~ ~ 0.35 1.8
""")
    p.fn("fx/headmark", """
posteffect add @s tinp:head
scoreboard players set @s t.fxh 4
playsound minecraft:entity.arrow.hit_player player @s ~ ~ ~ 0.6 1.2
playsound minecraft:block.note_block.bell player @s ~ ~ ~ 0.4 2
""")
    p.fn("fx/killmark", """
posteffect add @s tinp:kill
scoreboard players set @s t.fxk 8
playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 0.7 0.8
""")
    p.fn("fx/muzzle", """
execute if entity @s[tag=t.bot] anchored eyes run return run particle minecraft:small_flame ^ ^-0.1 ^0.8 0 0 0 0.01 2 normal @a
execute anchored eyes run particle minecraft:small_flame ^-0.25 ^-0.25 ^0.7 0 0 0 0.005 1 normal @a
execute if items entity @s weapon.offhand *[minecraft:custom_data~{tph:1b}] anchored eyes run particle minecraft:small_flame ^0.25 ^-0.25 ^0.7 0 0 0 0.005 1 normal @a
""")
    p.fn("fx/stun_tick", """
scoreboard players remove @s t.stun 1
effect give @s minecraft:slowness 1 3 true
particle minecraft:electric_spark ~ ~1.8 ~ 0.2 0.1 0.2 0.05 2 normal @a
""")
    p.fn("fx/burn_tick", """
scoreboard players remove @s t.burn 1
particle minecraft:flame ~ ~0.9 ~ 0.2 0.4 0.2 0.01 2 normal @a
scoreboard players operation #bt t.tmp = @s t.burn
scoreboard players operation #bt t.tmp %= #10 t.c
execute if score #bt t.tmp matches 0 run damage @s 1 tinp:burn
""")
    p.fn("fx/flash", """
posteffect add @s tinp:flash
scoreboard players set @s t.fxf 50
effect give @s minecraft:blindness 2 0 true
""")


def _range(p):
    """Shooting range targets (2026-12-14): an entity tagged t.rtg (+ t.tgt) never takes damage; dmg/apply sends the
    hit here instead -> floating damage number + the shooter's record (hits, headshots, total, best single hit).
    The range itself (hall, mannequins, moving target) is built by the mode pack (mode:range)."""
    p.fn("range/hit", """
scoreboard players operation #rw t.tmp = #d t.tmp
scoreboard players operation #rw t.tmp /= #10 t.c
scoreboard players operation #rf t.tmp = #d t.tmp
scoreboard players operation #rf t.tmp %= #10 t.c
execute store result storage tinp:tmp rh.w int 1 run scoreboard players get #rw t.tmp
execute store result storage tinp:tmp rh.f int 1 run scoreboard players get #rf t.tmp
data modify storage tinp:tmp rh.c set value "white"
data modify storage tinp:tmp rh.h set value ""
execute if score #isHead t.tmp matches 1 run data modify storage tinp:tmp rh.c set value "gold"
execute if score #isHead t.tmp matches 1 run data modify storage tinp:tmp rh.h set value " ✪"
execute if score #skd t.tmp matches 1 run data modify storage tinp:tmp rh.c set value "light_purple"
execute if score #skd t.tmp matches 1 run data modify storage tinp:tmp rh.h set value " ✦"
execute store result storage tinp:tmp rh.x float 0.01 run random value -40..40
execute at @s run function tinp:range/pop with storage tinp:tmp rh
execute as @e[type=minecraft:player,tag=t.shooter] at @s run function tinp:range/stat
# killable mannequins of the mode pack range (md.rkl, 2026-12-15): health t.rhp, name shows it, gone at 0
execute if entity @s[tag=md.rkl] run function tinp:range/khit
""")
    p.fn("range/khit", """
scoreboard players operation @s t.rhp -= #d t.tmp
execute if score @s t.rhp matches ..0 run return run function tinp:range/kdie
scoreboard players operation #kw t.tmp = @s t.rhp
scoreboard players operation #kw t.tmp /= #10 t.c
scoreboard players operation #kf t.tmp = @s t.rhp
scoreboard players operation #kf t.tmp %= #10 t.c
execute store result storage tinp:tmp rk.w int 1 run scoreboard players get #kw t.tmp
execute store result storage tinp:tmp rk.f int 1 run scoreboard players get #kf t.tmp
function tinp:range/kname with storage tinp:tmp rk
""")
    p.fn("range/kname", '$data modify entity @s CustomName set value {text:"❤ $(w).$(f)",color:"red",bold:true}')
    p.fn("range/kdie", """
execute at @s run particle minecraft:poof ~ ~1 ~ 0.3 0.6 0.3 0.05 20 normal @a
execute at @s run playsound minecraft:entity.player.death player @a ~ ~ ~ 1 1
execute as @e[type=minecraft:player,tag=t.shooter] run title @s actionbar {"translate":"tinp.msg.rk_kill","fallback":"☠ 쓰러뜨림! 3초 뒤 다시 나와요","color":"gold","bold":true}
execute at @s run tp @s ~ ~-300 ~
kill @s
""")
    p.t("msg.rk_kill", "☠ 쓰러뜨림! 3초 뒤 다시 나와요", "☠ Down! Back in 3 s")
    p.fn("range/pop", """
$summon minecraft:text_display ~$(x) ~2.15 ~ {Tags:["t.rpop"],billboard:"center",see_through:1b,teleport_duration:2,background:0,shadow:1b,brightness:{sky:15,block:15},text:{text:"$(w).$(f)$(h)",color:"$(c)",bold:true},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.3f,1.3f,1.3f]}}
""")
    p.fn("range/pop_tick", """
scoreboard players add @s t.rpl 1
tp @s ~ ~0.04 ~
execute if score @s t.rpl matches 25.. run kill @s
""")
    p.fn("range/stat", """
scoreboard players add @s t.rht 1
scoreboard players operation @s t.rdm += #d t.tmp
execute if score #isHead t.tmp matches 1 unless score #skd t.tmp matches 1 run scoreboard players add @s t.rhh 1
scoreboard players operation @s t.rlw = #rw t.tmp
scoreboard players operation @s t.rlf = #rf t.tmp
execute if score #d t.tmp > @s t.rbig run scoreboard players operation @s t.rbig = #d t.tmp
scoreboard players operation @s t.rtw = @s t.rdm
scoreboard players operation @s t.rtw /= #10 t.c
scoreboard players operation @s t.rtf = @s t.rdm
scoreboard players operation @s t.rtf %= #10 t.c
scoreboard players operation @s t.rbw = @s t.rbig
scoreboard players operation @s t.rbw /= #10 t.c
scoreboard players set @s t.rhud 50
execute if score #isHead t.tmp matches 1 run playsound minecraft:block.note_block.bell player @s ~ ~ ~ 0.7 2
execute unless score #isHead t.tmp matches 1 run playsound minecraft:block.note_block.hat player @s ~ ~ ~ 0.7 1.4
""")
    p.fn("range/hud", f"""
scoreboard players remove @s t.rhud 1
title @s actionbar [{{"text":"🎯 ","color":"gold"}},{{"score":{{"name":"@s","objective":"t.rlw"}},"color":"yellow","bold":true}},{{"text":".","color":"yellow","bold":true}},{{"score":{{"name":"@s","objective":"t.rlf"}},"color":"yellow","bold":true}},{comp(T(p, "rg.hits", "   명중 ", "   Hits ", color="gray"))},{{"score":{{"name":"@s","objective":"t.rht"}},"color":"white"}},{comp(T(p, "rg.heads", " · 헤드샷 ", " · Headshots ", color="gray"))},{{"score":{{"name":"@s","objective":"t.rhh"}},"color":"gold"}},{comp(T(p, "rg.total", " · 누적 ", " · Total ", color="gray"))},{{"score":{{"name":"@s","objective":"t.rtw"}},"color":"white"}},{{"text":".","color":"white"}},{{"score":{{"name":"@s","objective":"t.rtf"}},"color":"white"}},{comp(T(p, "rg.best", " · 최고 ", " · Best ", color="gray"))},{{"score":{{"name":"@s","objective":"t.rbw"}},"color":"red"}}]
""")
    p.fn("range/reset", f"""
scoreboard players set @s t.rdm 0
scoreboard players set @s t.rht 0
scoreboard players set @s t.rhh 0
scoreboard players set @s t.rbig 0
scoreboard players set @s t.rtw 0
scoreboard players set @s t.rtf 0
scoreboard players set @s t.rbw 0
scoreboard players set @s t.rlw 0
scoreboard players set @s t.rlf 0
title @s actionbar {comp(T(p, "rg.reset", "사격장 기록을 지웠어요", "Range record cleared", color="yellow"))}
""")
    # unlimited reserve for the weapon in hand
    p.fn("range/ammo", """
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..349 unless score @s t.held matches 410..421 run return 0
execute store result storage tinp:tmp ra.i int 1 run scoreboard players get @s t.held
function tinp:range/ammo_m with storage tinp:tmp ra
""")
    p.fn("range/ammo_m", "$scoreboard players set @s t.r$(i) 999")


def _hud(p):
    # actionbar for armed players (every tick is fine for a handful of players)
    p.fn("hud/show", """
execute if score @s t.rhud matches 1.. unless score @s t.rl matches 1.. run return run function tinp:range/hud
execute if score @s t.held matches 1..119 run return run function tinp:hud/weapon
execute if score @s t.held matches 252..349 run return run function tinp:hud/weapon
execute if score @s t.held matches 410..421 run return run function tinp:hud/weapon
execute if score @s t.held matches 246..251 run return run function tinp:hud/tool
execute if score @s t.held matches 210..245 run return run function tinp:up/hud
execute if score @s t.held matches 120..159 unless entity @s[tag=t.mg] run return run function tinp:skill/hud
execute if score @s t.held matches 160..198 run return run function tinp:sup/hud
execute if score @s t.held matches 201..206 run return run function tinp:sup/hud
""")
    p.fn("hud/weapon", """
execute store result storage tinp:tmp hh.id int 1 run scoreboard players get @s t.held
function tinp:hud/weapon_m with storage tinp:tmp hh
""")
    p.fn("hud/weapon_m", """
$data modify storage tinp:tmp hw set from storage tinp:db w[$(id)]
execute if score @s t.rl matches 1.. run function tinp:hud/rl_sec
execute if score @s t.rl matches 1.. run return run function tinp:hud/reload with storage tinp:tmp hw
execute store result score #m t.tmp run data get storage tinp:tmp hw.mag
execute if score #m t.tmp matches 0 run return run function tinp:hud/melee with storage tinp:tmp hw
function tinp:hud/ammo with storage tinp:tmp hw
""")
    p.fn("hud/ammo", f"""
$title @s actionbar [{{"translate":"tinp.w.$(key)","color":"white"}},{{"text":"   "}},{{"score":{{"name":"@s","objective":"t.a$(id)"}},"color":"yellow","bold":true}},{{"text":" / ","color":"dark_gray"}},{{"score":{{"name":"@s","objective":"t.r$(id)"}},"color":"gray"}}]
""")
    p.fn("hud/melee", f"""
$title @s actionbar [{{"translate":"tinp.w.$(key)","color":"white"}}]
""")
    p.fn("hud/reload", """
$title @s actionbar [{"translate":"tinp.w.$(key)","color":"gray"},{"text":"   "},{"translate":"tinp.hud.reload","fallback":"재장전 중","color":"gold"},{"text":" "},{"score":{"name":"#rs","objective":"t.tmp"},"color":"gold","bold":true},{"text":".","color":"gold","bold":true},{"score":{"name":"#rd","objective":"t.tmp"},"color":"gold","bold":true},{"translate":"tinp.sk.sec","fallback":"초","color":"gold"}]
""")
    # 2026-12-15 (user request): reload time left in seconds (t.rl is ticks left): #rs whole seconds, #rd tenths
    p.fn("hud/rl_sec", """
scoreboard players operation #rs t.tmp = @s t.rl
scoreboard players operation #rs t.tmp /= #20 t.c
scoreboard players operation #rd t.tmp = @s t.rl
scoreboard players operation #rd t.tmp %= #20 t.c
scoreboard players operation #rd t.tmp /= #2 t.c
""")
    p.t("hud.reload", "재장전 중", "Reloading")
    p.t("sk.jammed", "교란됨: 사격 불가", "Jammed: can't shoot")
    p.fn("hud/tool", f"""
title @s actionbar [{{"translate":"tinp.hud.throw","fallback":"우클릭: 던지기","color":"yellow"}}]
""")
    p.t("hud.throw", "우클릭: 던지기", "Right-click: throw")


def _proj(p):
    # projectile weapons (rockets, grenades from launchers)
    p.fn("proj/fire", """
$scoreboard players set #pdmg t.tmp $(dmg)
$scoreboard players set #prad t.tmp $(rad)
$scoreboard players set #pspd t.tmp $(spd)
$scoreboard players set #pgrav t.tmp $(grav)
scoreboard players set #ptype t.tmp 0
scoreboard players operation #own t.tmp = @s t.pid
$execute store result storage tinp:ray y float 0.01 run random value -$(sp)..$(sp)
$execute store result storage tinp:ray p float 0.01 run random value -$(sp)..$(sp)
function tinp:proj/launch with storage tinp:ray
playsound minecraft:entity.firework_rocket.launch player @a ~ ~ ~ 1 0.6
execute unless entity @s[tag=t.bot] run function tinp:gun/kick {k:300}
""")
    p.fn("proj/launch", """
$execute anchored eyes positioned ^ ^ ^0.6 rotated ~$(y) ~$(p) summon minecraft:marker run function tinp:proj/init
""")
    p.fn("proj/init", """
tag @s add t.proj
rotate @s ~ ~
scoreboard players operation @s t.pdmg = #pdmg t.tmp
scoreboard players operation @s t.prad = #prad t.tmp
scoreboard players operation @s t.pspd = #pspd t.tmp
scoreboard players operation @s t.pgrav = #pgrav t.tmp
scoreboard players operation @s t.ptype = #ptype t.tmp
scoreboard players operation @s t.own = #own t.tmp
scoreboard players operation @s t.team = #steam t.tmp
scoreboard players set @s t.life 100
execute if score #ptype t.tmp matches 1.. run scoreboard players set @s t.life 50
""")
    p.fn("proj/tick", """
scoreboard players set #skd t.tmp 0
scoreboard players remove @s t.life 1
execute if score @s t.life matches ..0 if score @s t.ptype matches 0 run return run function tinp:proj/boom
execute if score @s t.life matches ..0 run return run function tinp:tool/land
scoreboard players operation #ps t.tmp = @s t.pspd
scoreboard players set #pdone t.tmp 0
function tinp:proj/move
execute if score #pdone t.tmp matches 1 run return 0
execute if score @s t.pgrav matches 1 run function tinp:proj/grav
execute if score @s t.ptype matches 0 run particle minecraft:smoke ~ ~ ~ 0.03 0.03 0.03 0.01 2 force @a
execute if score @s t.ptype matches 0 run particle minecraft:flame ~ ~ ~ 0 0 0 0.01 1 force @a
execute if score @s t.ptype matches 1.. run particle minecraft:crit ~ ~ ~ 0 0 0 0 1 force @a
""")
    p.fn("proj/move", """
scoreboard players remove #ps t.tmp 3
tp @s ^ ^ ^0.3
execute at @s unless block ~ ~ ~ #tinp:ray_pass run return run function tinp:proj/hit_block
execute at @s positioned ~ ~-0.9 ~ if entity @e[tag=t.tgt,distance=..1.0] run function tinp:proj/hit_ent
execute if score #pdone t.tmp matches 1 run return 0
execute if score #ps t.tmp matches 1.. at @s run function tinp:proj/move
""")
    p.fn("proj/hit_ent", """
scoreboard players operation #pown t.tmp = @s t.own
scoreboard players set #okhit t.tmp 0
execute positioned ~ ~-0.9 ~ as @e[tag=t.tgt,distance=..1.0] unless score @s t.pid = #pown t.tmp run scoreboard players set #okhit t.tmp 1
execute if score #okhit t.tmp matches 1 if score @s t.ptype matches 0 run function tinp:proj/boom
execute if score #okhit t.tmp matches 1 if score @s t.ptype matches 5..6 run function tinp:tool/blade_hit
""")
    p.fn("proj/hit_block", """
execute if score @s t.ptype matches 0 run return run function tinp:proj/boom
tp @s ^ ^ ^-0.3
function tinp:tool/land
""")
    p.fn("proj/grav", """
execute store result score #pp t.tmp run data get entity @s Rotation[1] 10
scoreboard players add #pp t.tmp 25
execute if score #pp t.tmp matches 850.. run scoreboard players set #pp t.tmp 850
execute store result entity @s Rotation[1] float 0.1 run scoreboard players get #pp t.tmp
""")
    p.fn("proj/boom", """
scoreboard players set #pdone t.tmp 1
particle minecraft:explosion_emitter ~ ~ ~ 0 0 0 0 1 force @a
particle minecraft:large_smoke ~ ~ ~ 1 1 1 0.05 30 force @a
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 2 1
scoreboard players operation #own t.tmp = @s t.own
scoreboard players operation #steam t.tmp = @s t.team
scoreboard players operation #pdmg t.tmp = @s t.pdmg
scoreboard players operation #prad t.tmp = @s t.prad
execute as @e[tag=t.tgt] if score @s t.pid = #own t.tmp run tag @s add t.shooter
execute store result storage tinp:tmp bo.r float 0.1 run scoreboard players get #prad t.tmp
scoreboard players operation #prh t.tmp = #prad t.tmp
scoreboard players operation #prh t.tmp /= #2 t.c
execute store result storage tinp:tmp bo.h float 0.1 run scoreboard players get #prh t.tmp
# destructible walls within the radius + 1.5 (a panel's half width) break at once
scoreboard players operation #prw t.tmp = #prad t.tmp
scoreboard players add #prw t.tmp 15
execute store result storage tinp:tmp bo.w float 0.1 run scoreboard players get #prw t.tmp
function tinp:proj/boom_m with storage tinp:tmp bo
tag @e[tag=t.shooter] remove t.shooter
kill @s
""")
    p.fn("proj/boom_m", """
$execute as @e[tag=t.tgt,distance=..$(h)] run function tinp:proj/blast {f:100}
$execute as @e[tag=t.tgt,distance=$(h)..$(r)] run function tinp:proj/blast {f:50}
$execute as @e[type=minecraft:marker,tag=t.wl,distance=..$(w)] at @s run function tinp:wl/break
""")
    p.fn("proj/blast", """
execute if score #steam t.tmp matches 1.. if score @s t.team = #steam t.tmp unless score @s t.pid = #own t.tmp run return 0
scoreboard players operation #d t.tmp = #pdmg t.tmp
$scoreboard players set #f t.tmp $(f)
scoreboard players operation #d t.tmp *= #f t.tmp
scoreboard players operation #d t.tmp /= #100 t.c
execute if score @s t.pid = #own t.tmp run scoreboard players operation #d t.tmp /= #2 t.c
execute if score @s t.kev matches 1.. run function tinp:dmg/kev
function tinp:dmg/apply
""")


def _tools(p):
    # throwables: frag(246) smoke(247) flash(248) molotov(249), blades 250 / 251; ptype = id - 245
    p.fn("tool/throw", """
execute if entity @s[tag=t.dead] run return 0
execute if score @s t.cd matches 1.. run return 0
scoreboard players operation #tid t.tmp = @s t.held
scoreboard players operation #ptype t.tmp = #tid t.tmp
scoreboard players remove #ptype t.tmp 245
scoreboard players set #pdmg t.tmp 0
scoreboard players set #prad t.tmp 0
scoreboard players set #pspd t.tmp 9
scoreboard players set #pgrav t.tmp 1
scoreboard players operation #own t.tmp = @s t.pid
scoreboard players set #steam t.tmp 0
execute if score #tid t.tmp matches ..249 anchored eyes positioned ^ ^ ^0.6 summon minecraft:marker run function tinp:proj/init
execute if score #tid t.tmp matches 250.. run function tinp:tool/blade_throw
scoreboard players set @s t.cd 10
tag @s add t.tth
playsound minecraft:entity.snowball.throw player @a ~ ~ ~ 1 0.8
""" + "\n".join(f"execute if score #tid t.tmp matches {t[0]} run function tinp:tool/use_{t[0]}" for t in TOOLS))
    for tid, key, *_ in TOOLS:
        p.fn(f"tool/use_{tid}", f"""
clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{tid}}}] 1
execute store result score @s t.g{tid} run clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{tid}}}] 0
""")
    # landing: proj ptype 1..4
    p.fn("tool/land", """
scoreboard players set #pdone t.tmp 1
scoreboard players operation #own t.tmp = @s t.own
scoreboard players operation #steam t.tmp = @s t.team
execute if score @s t.ptype matches 1 run function tinp:tool/frag
execute if score @s t.ptype matches 2 run function tinp:tool/smoke
execute if score @s t.ptype matches 3 run function tinp:tool/flashbang
execute if score @s t.ptype matches 4 run function tinp:tool/molotov
execute if score @s t.ptype matches 5..6 run function tinp:tool/blade_land
kill @s
""")
    p.fn("tool/frag", """
scoreboard players set @s t.pdmg 120
scoreboard players set @s t.prad 45
function tinp:proj/boom
""")
    p.fn("tool/smoke", """
summon minecraft:marker ~ ~0.3 ~ {Tags:["t.zonem","t.znew"]}
scoreboard players set @e[tag=t.znew] t.zone 2
scoreboard players set @e[tag=t.znew] t.life 300
tag @e[tag=t.znew] remove t.znew
playsound minecraft:block.fire.extinguish player @a ~ ~ ~ 1.5 0.6
""")
    p.fn("tool/molotov", """
summon minecraft:marker ~ ~0.3 ~ {Tags:["t.zonem","t.znew"]}
scoreboard players set @e[tag=t.znew] t.zone 4
scoreboard players set @e[tag=t.znew] t.life 140
scoreboard players operation @e[tag=t.znew] t.own = #own t.tmp
scoreboard players operation @e[tag=t.znew] t.team = #steam t.tmp
tag @e[tag=t.znew] remove t.znew
playsound minecraft:item.firecharge.use player @a ~ ~ ~ 1.5 0.8
""")
    p.fn("tool/flashbang", """
particle minecraft:end_rod ~ ~ ~ 0.3 0.3 0.3 0.4 40 force @a
playsound minecraft:entity.firework_rocket.twinkle player @a ~ ~ ~ 2 1.4
execute as @a[distance=..10] run function tinp:fx/flash
""")
    p.fn("zone/tick", """
scoreboard players remove @s t.life 1
execute if score @s t.life matches ..0 run return run kill @s
execute if score @s t.zone matches 2 run function tinp:zone/smoke
execute if score @s t.zone matches 4 run function tinp:zone/fire
""")
    p.fn("zone/smoke", """
particle minecraft:campfire_cosy_smoke ~ ~1 ~ 2 1.2 2 0.005 14 force @a
tag @a[distance=..4.5] add t.insmoke
""")
    p.fn("zone/fire", """
particle minecraft:flame ~ ~0.2 ~ 1.5 0.1 1.5 0.01 10 force @a
scoreboard players operation #zt t.tmp = @s t.life
scoreboard players operation #zt t.tmp %= #10 t.c
execute unless score #zt t.tmp matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
scoreboard players operation #steam t.tmp = @s t.team
execute as @e[tag=t.tgt] if score @s t.pid = #own t.tmp run tag @s add t.shooter
scoreboard players set #pdmg t.tmp 20
execute as @e[tag=t.tgt,distance=..3] run function tinp:proj/blast {f:100}
tag @e[tag=t.shooter] remove t.shooter
""")


def _misc_data(p):
    p.json("data/tinp/damage_type/bullet.json",
           {"exhaustion": 0.0, "message_id": "tinp_gun", "scaling": "never"})
    p.json("data/tinp/damage_type/burn.json",
           {"exhaustion": 0.0, "message_id": "tinp_burn", "scaling": "never", "effects": "burning"})
    for tag in ("bypasses_cooldown", "no_knockback", "bypasses_armor"):
        p.json(f"data/minecraft/tags/damage_type/{tag}.json", {"values": ["tinp:bullet", "tinp:burn", "tinp:skill", "tinp:zone"]})
    p.lang["death.attack.tinp_gun"] = ("%1$s 사망", "%1$s died")
    p.lang["death.attack.tinp_gun.player"] = ("%2$s  ▶  %1$s", "%2$s  ▶  %1$s")
    p.lang["death.attack.tinp_burn"] = ("%1$s 화상", "%1$s burned")
    p.lang["death.attack.tinp_burn.player"] = ("%2$s  🔥  %1$s", "%2$s  🔥  %1$s")
    p.json("data/tinp/tags/block/ray_pass.json", {"values": [
        "minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:light", "minecraft:water",
        "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:dead_bush",
        "minecraft:iron_bars", "minecraft:iron_chain", "minecraft:ladder", "minecraft:vine", "minecraft:rail",
        "minecraft:torch", "minecraft:wall_torch", "minecraft:lantern", "minecraft:cobweb",
        "minecraft:waxed_oxidized_copper_grate", "minecraft:scaffolding", "minecraft:tripwire", "minecraft:snow",
        "#minecraft:wool_carpets", "#minecraft:buttons", "#minecraft:flowers", "#minecraft:pressure_plates",
        "#minecraft:signs", "#minecraft:banners", "#minecraft:saplings"]})
    mobs = ["zombie", "husk", "drowned", "zombie_villager", "skeleton", "stray", "bogged", "wither_skeleton", "creeper",
            "spider", "cave_spider", "enderman", "witch", "slime", "magma_cube", "blaze", "ghast", "phantom", "pillager",
            "vindicator", "evoker", "illusioner", "ravager", "vex", "piglin", "piglin_brute", "zombified_piglin", "hoglin",
            "zoglin", "guardian", "elder_guardian", "shulker", "silverfish", "endermite", "breeze", "warden", "wither",
            "creaking", "parched", "camel_husk", "iron_golem", "snow_golem", "villager", "wandering_trader", "cow", "pig",
            "sheep", "chicken", "horse", "donkey", "mule", "goat", "llama", "rabbit", "fox", "panda", "polar_bear",
            "mooshroom", "turtle", "armor_stand", "mannequin"]
    # 2026-12-13: monsters / animals / armor stands are shot targets too (sys/tick tags them t.tgt)
    p.json("data/tinp/tags/entity_type/shootable.json",
           {"values": [{"id": f"minecraft:{m}", "required": False} for m in mobs]})
    p.json("data/tinp/tags/block/breakable.json", {"values": ["minecraft:bamboo_mosaic", "minecraft:bamboo_planks", "minecraft:stripped_bamboo_block"]})
    p.json("data/tinp/predicate/sneaking.json", {"type": "minecraft:entity_properties", "entity": "this",
                                                 "predicate": {"flags": {"is_sneaking": True}}})
