"""Skill weapon F animation (2026-12-17, user request: "스킬 무기 … 장전이 안되니 F키를 누르면 애니메이션이 나오게").

Skill items stack (their count is the charges: !max_damage), so the damage frames of the guns cannot be used.
Frames are custom_model_data floats[0] 1..K instead, and the item definition turns the hand swap animation off
(hand_animation_on_swap false: otherwise every frame change would lower and raise the item). Frame 0 = the component
removed = the normal model. The motions are hand display transforms (melee_anim helpers), one template per kind of
weapon with its own numbers per weapon.
"""
import math

import melee_anim as M
import skill_weapons as SW

K = 36                # 2026-12-24: 16 -> 36 (smoother)
ease, seg, bump, jitter = M.ease, M.seg, M.bump, M.jitter


def _h(key, k):
    """small per-weapon variation 0..1 (stable)"""
    return (sum(ord(c) * (i + 3) for i, c in enumerate(key)) * (k + 7) % 97) / 96.0


# templates: (key) -> motion t -> (rotations, translation)
def side(key):
    """look at both sides of the gun"""
    a = 40 + 20 * _h(key, 1)

    def m(t):
        r = bump(t, 0.0, 0.15, 0.85, 1.0)
        b1 = bump(t, 0.12, 0.28, 0.42, 0.52)
        b2 = bump(t, 0.5, 0.62, 0.74, 0.86)
        return [("y", -a * b1 + 0.8 * a * b2), ("z", 25 * b1 - 20 * b2), ("x", 8 * r)], (-2.0 * r, 0.8 * r, 2.0 * r)
    return m


def flip(key):
    """pistol spun forward once around the trigger finger"""
    n = 1 + (1 if _h(key, 2) > 0.6 else 0)

    def m(t):
        up = bump(t, 0.0, 0.12, 0.8, 0.95)
        return [("x", -360 * n * seg(t, 0.12, 0.8))], (-1.0 * up, 1.5 * up, 0.0)
    return m


def heft(key):
    """heavy gun: heaved up, shaken, set down"""
    a = 10 + 10 * _h(key, 3)

    def m(t):
        up = bump(t, 0.0, 0.2, 0.75, 0.95)
        j = jitter(t, 0.3, 0.7, 6, 3.0)
        drop = -0.8 * bump(t, 0.75, 0.82, 0.82, 0.92)
        return [("z", j), ("x", a * up)], (0.3 * j, 1.8 * up + drop, 1.0 * up)
    return m


def tipup(key):
    """launcher: muzzle up to look into it, back down"""
    a = 30 + 10 * _h(key, 4)

    def m(t):
        r = bump(t, 0.0, 0.22, 0.7, 0.92)
        tw = 18 * bump(t, 0.35, 0.45, 0.55, 0.65) * (1 if _h(key, 5) > 0.5 else -1)
        return [("z", tw), ("x", a * r)], (-1.0 * r, 0.4 * r, 1.0 * r)
    return m


def charge(key):
    """energy gun: pulled back, it builds up (growing shake), then pushed forward"""
    n = 6 + int(6 * _h(key, 6))

    def m(t):
        back = bump(t, 0.0, 0.2, 0.62, 0.7)
        j = jitter(t, 0.2, 0.64, n, 1.0 + 4.0 * seg(t, 0.2, 0.6))
        push = bump(t, 0.66, 0.72, 0.76, 0.95)
        return [("z", j), ("x", 6 * back)], (0.2 * j, 0.6 * back, 3.0 * back - 2.5 * push)
    return m


def roll(key):
    """rolled once around its own length to show every side"""
    d = 1 if _h(key, 7) > 0.5 else -1

    def m(t):
        r = bump(t, 0.0, 0.15, 0.85, 1.0)
        return [("z", d * 360 * seg(t, 0.15, 0.85)), ("x", 12 * r)], (-1.5 * r, 1.0 * r, 1.5 * r)
    return m


def shoulder(key):
    """onto the shoulder, a tap, back"""
    def m(t):
        r = bump(t, 0.0, 0.22, 0.78, 1.0)
        tap = -0.7 * bump(t, 0.45, 0.5, 0.5, 0.58)
        return [("z", -8 * r), ("x", 24 * r)], (0.8 * r, 0.6 * r + tap, 1.2 * r)
    return m


def crank(key):
    """crossbow / harpoon: turned on its side and cocked twice"""
    def m(t):
        r = bump(t, 0.0, 0.15, 0.85, 1.0)
        c = 1.6 * (bump(t, 0.25, 0.35, 0.38, 0.48) + bump(t, 0.52, 0.62, 0.65, 0.75))
        return [("z", 80 * r)], (-1.0 * r, 0.8 * r, 1.0 * r + c)
    return m


T = {"side": side, "flip": flip, "heft": heft, "tipup": tipup, "charge": charge, "roll": roll,
     "shoulder": shoulder, "crank": crank}
# model key -> (template, ticks)
PLAN = {
    "mlmg": ("heft", 40), "gl": ("tipup", 36), "barrage": ("tipup", 40), "missile": ("shoulder", 40),
    "flaregun": ("flip", 28), "atrocket": ("shoulder", 44), "pierce": ("side", 36), "pointblank": ("flip", 30),
    "dart": ("roll", 32), "railgun": ("charge", 40), "minigun": ("heft", 44), "flamer": ("charge", 36),
    "tesla": ("charge", 36), "cryo": ("side", 36), "handcannon": ("flip", 30), "xbow": ("crank", 36),
    "lrifle": ("side", 36), "plasma": ("charge", 40), "nailgun": ("roll", 32), "sonic": ("charge", 40),
    "harpoon": ("crank", 40), "dice": ("roll", 36), "verdict": ("flip", 32),
    "shockgun": ("shoulder", 36), "frostlance": ("side", 36), "arcsmg": ("roll", 30), "multigl": ("tipup", 36),
    "gilded": ("shoulder", 38), "voidbeam": ("charge", 40), "siege": ("tipup", 44), "embercaster": ("heft", 36),
    "phasebore": ("charge", 40), "frostscat": ("shoulder", 36), "gravcannon": ("tipup", 40),
    "ghostsmg": ("roll", 30), "arcsniper": ("charge", 40),
}
assert set(PLAN) == set(SW.BUILDERS), set(SW.BUILDERS) ^ set(PLAN)


def skill_keys():
    """skill number -> model key, for every skill whose item is a weapon model"""
    out = dict(SW.MODELLED)
    out.update({r[0]: r[1] for r in SW.NEW_ALL})
    return out


def frames(key, display):
    E = SW.model(key)
    motion = T[PLAN[key][0]](key)
    return [(E, M.frame_display(display, (i - 0.5) / K, motion)) for i in range(1, K + 1)]


def item_definition(key):
    base = {"type": "minecraft:model", "model": f"tinp:item/sk/{key}"}
    rd = {"type": "minecraft:range_dispatch", "property": "minecraft:custom_model_data", "index": 0,
          "entries": [{"threshold": i, "model": {"type": "minecraft:model", "model": f"tinp:item/skr/{key}/{i}"}}
                      for i in range(1, K + 1)],
          "fallback": base}
    return {"hand_animation_on_swap": False,
            "model": {"type": "minecraft:select", "property": "minecraft:display_context",
                      "cases": [{"when": M.HAND_CTX, "model": rd}], "fallback": base}}


# ------------------------------------------------------------------ datapack
def build_dp(p):
    """F with a skill item: the swap puts it in the off hand; skill/swf puts it back (the skill slot lock would
    otherwise rebuild it) and, for a skill weapon, plays its animation. t.swi ticks left of t.swit, t.swis the slot
    (1 = sq1, 2 = sq2), t.swf the frame shown. Firing, putting it away or the item leaving the hand stop it."""
    F = p.fn
    keys = skill_keys()
    F("skill/swf", "\n".join([
        "item replace entity @s weapon.mainhand from entity @s weapon.offhand",
        "item replace entity @s weapon.offhand with minecraft:air",
        "execute if score @s t.swi matches 1.. run return 0",
        "scoreboard players set #sn t.tmp 0",
        "scoreboard players set @s t.swis 0",
        "execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sq1:1b}] run scoreboard players set @s t.swis 1",
        "execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sq2:1b}] run scoreboard players set @s t.swis 2",
        "execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sn:1b}] run return 0",
        "execute if score @s t.swis matches 1 run scoreboard players operation #sn t.tmp = @s t.sk",
        "execute if score @s t.swis matches 2 run scoreboard players operation #sn t.tmp = @s t.sk2",
        "scoreboard players set @s t.swit 0"] +
        [f"execute if score #sn t.tmp matches {n} run scoreboard players set @s t.swit {PLAN[k][1]}" for n, k in sorted(keys.items())] +
        ["execute unless score @s t.swit matches 1.. run return 0",
         "scoreboard players operation @s t.swi = @s t.swit",
         "scoreboard players set @s t.swf 0",
         "playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 0.6 1.5",
         "scoreboard players set #swf t.tmp 1",
         "function tinp:skill/swi_set"]))
    F("skill/swi_tick", f"""
execute if score @s t.swis matches 1 unless items entity @s weapon.mainhand *[minecraft:custom_data~{{sq1:1b}}] run return run function tinp:skill/swi_stop
execute if score @s t.swis matches 2 unless items entity @s weapon.mainhand *[minecraft:custom_data~{{sq2:1b}}] run return run function tinp:skill/swi_stop
execute if score @s t.use matches 1.. run return run function tinp:skill/swi_stop
scoreboard players remove @s t.swi 1
execute if score @s t.swi matches ..0 run return run function tinp:skill/swi_stop
scoreboard players operation #swf t.tmp = @s t.swit
scoreboard players operation #swf t.tmp -= @s t.swi
scoreboard players set #swk t.tmp {K}
scoreboard players operation #swf t.tmp *= #swk t.tmp
scoreboard players operation #swf t.tmp /= @s t.swit
execute if score #swf t.tmp >= #swk t.tmp run scoreboard players remove #swf t.tmp 1
scoreboard players add #swf t.tmp 1
function tinp:skill/swi_set
""")
    F("skill/swi_set", "\n".join(
        ["execute if score #swf t.tmp = @s t.swf run return 0",
         "scoreboard players operation @s t.swf = #swf t.tmp"] +
        [f"execute if score #swf t.tmp matches {i} run return run item modify entity @s weapon.mainhand tinp:sw/f{i}" for i in range(1, K + 1)]))
    F("skill/swi_stop", """
scoreboard players set @s t.swi 0
scoreboard players set @s t.swf 0
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sk:1b},minecraft:custom_model_data] run item modify entity @s weapon.mainhand tinp:sw/f0
""")
    for i in range(1, K + 1):
        p.json(f"data/tinp/item_modifier/sw/f{i}.json",
               {"type": "minecraft:set_components", "components": {"minecraft:custom_model_data": {"floats": [float(i)]}}})
    p.json("data/tinp/item_modifier/sw/f0.json",
           {"type": "minecraft:set_components", "components": {"!minecraft:custom_model_data": {}}})
