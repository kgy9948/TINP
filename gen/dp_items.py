"""Supplies, battle-royale chests / airship / zone timer, kill messages (added 2026-12-13).

Item ids (custom_data tw, read by player/held like weapons):
  160..186  ammo box: 9 weapon classes x (2, 3, 4 magazines) - right-click adds reserve to every weapon of that
            class the player carries. One dye colour per class.
  187..191  vests: light / standard / heavy / high-efficiency / hi-vis. Right-click wears it (score t.kev = points,
            t.kevt = type); the vest worn before comes back into the hand with its points left. Points are stored
            in the item as bits a0..a8 (no NBT reads, same idea as the weapon id bits).
  192       helmet (t.helm, same swap rule), 193 heart (+2 hearts max health, up to +10), 194 medkit,
  195       skill card (bits s0..s7 = skill number, 8 bits since 2026-12-15; right-click equips that skill).
"""
from pack import comp, T
from dp_core import cdata, item_components
from weapons import ALL_WEAPONS as WEAPONS, TOOLS, CLASS_KO, CLASS_EN, CLASS_ORDER, BLADES
import airship
import dp_skills
import maps

AMMO_CLS = [c for c in CLASS_ORDER if c != "melee"]
DYE = {"pistol": "white_dye", "smg": "light_blue_dye", "rifle": "lime_dye", "dmr": "yellow_dye",
       "sniper": "orange_dye", "shotgun": "red_dye", "lmg": "cyan_dye", "special": "magenta_dye",
       "launcher": "brown_dye"}
CCOL = {"pistol": "white", "smg": "aqua", "rifle": "green", "dmr": "yellow", "sniper": "gold", "shotgun": "red",
        "lmg": "dark_aqua", "special": "light_purple", "launcher": "dark_red"}
AMMO = [(160 + ci * 3 + ti, c, n) for ci, c in enumerate(AMMO_CLS) for ti, n in enumerate((2, 3, 4))]
# id, key, ko, en, model, full points, absorb %, wear divisor, speed, dye colour
VESTS = [
    (187, "light", "경형 방탄복", "Light Vest", "chainmail_chestplate", 100, 30, 1, 0.05, None),
    (188, "std", "방탄복", "Body Armor", "iron_chestplate", 150, 45, 1, 0, None),
    (189, "heavy", "중기갑 방탄복", "Heavy Armor", "netherite_chestplate", 300, 55, 1, -0.12, None),
    (190, "eff", "고효율 방탄복", "High-efficiency Vest", "diamond_chestplate", 150, 60, 2, 0, None),
    (191, "glow", "야광 조끼", "Hi-vis Vest", "leather_chestplate", 80, 25, 1, 0, 13959962),
]
VEST_DESC = {"light": ("가볍다 · 이동 속도 +5%", "Light · +5% speed"),
             "std": ("기본 방탄복", "Standard protection"),
             "heavy": ("아주 튼튼하지만 느려짐 (-12%)", "Very tough but slow (-12%)"),
             "eff": ("많이 막고 천천히 닳음", "Absorbs more and wears slowly"),
             "glow": ("약하지만 어두운 곳이 밝게 보임 (야간 투시)", "Weak, but you see in the dark (night vision)")}
HELMET, HEART, MEDKIT, CARD = 192, 193, 194, 195
ZSUIT = 196          # zone suits 196..198: leggings worn by right-click, 15 / 30 / 45 s of zone protection (t.zsh)
ZSUITS = [(196, 15, "chainmail_leggings", "white"), (197, 30, "iron_leggings", "aqua"), (198, 45, "diamond_leggings", "dark_aqua")]
HELM_FULL, HELM_PCT = 100, 50
# 2026-12-15 (user request): helmets in 5 levels and hearts of life in 3 sizes; bigger / higher = rarer in chests.
# New held ids 201..206 (t.buy 201..210 are weapon class pages, so the supply menu buys them with t.buy 451..456).
#        level, held id, ko, en, model, head %, durability
HELMS = [(1, 203, "경량 헬멧", "Light Helmet", "leather_helmet", 30, 60),
         (2, 204, "전술 헬멧", "Tactical Helmet", "chainmail_helmet", 40, 80),
         (3, HELMET, "방탄 헬멧", "Combat Helmet", "iron_helmet", 50, 100),
         (4, 205, "강화 헬멧", "Reinforced Helmet", "diamond_helmet", 60, 130),
         (5, 206, "중장갑 헬멧", "Heavy Helmet", "netherite_helmet", 70, 160)]
HELM_W = {1: 35, 2: 28, 3: 20, 4: 11, 5: 6}          # chest roll weights (%)
#         held id, max health (HP), ko, en, chest weight (%)
HEARTS = [(201, 2, "작은 생명의 심장", "Small Heart of Life", 60),
          (HEART, 4, "생명의 심장", "Heart of Life", 30),
          (202, 8, "큰 생명의 심장", "Great Heart of Life", 10)]
TUT_CARD = 133      # 2026-12-24: the skill card the tutorial gives (133 충격 도약)
HEART_CAP = 20       # extra max health from hearts (HP), 10 hearts
BUY2 = {451: 201, 452: 202, 453: 203, 454: 204, 455: 205, 456: 206}    # supply menu t.buy -> held id
SUP_IDS = ([a[0] for a in AMMO] + [v[0] for v in VESTS] + [HELMET, HEART, MEDKIT] + [z[0] for z in ZSUITS] +
           [201, 202, 203, 204, 205, 206])

# weapon upgrades: id 210 + class index * 4 + stat; the tier (I..V) is in custom_data u1..u5 (5 levels since 2026-12-15).
# Using tier N sets that upgrade to level N (if it is lower). Effects per level are in UP_STATS.
UP_BASE = 210
#        key,   ko,          en,               model,                    max, % per level
UP_STATS = [("mag", "탄창 증가", "Magazine Size Up", "minecraft:iron_ingot", 5, 15),
            ("dmg", "피해량 증가", "Damage Up", "minecraft:blaze_powder", 5, 6),
            ("rl", "장전 속도 증가", "Reload Speed Up", "minecraft:clock", 5, 8),
            ("cd", "연사 속도 증가", "Fire Rate Up", "minecraft:sugar", 5, 8)]
UP_TIERS = (1, 2, 3, 4, 5)
UP_W = {1: 45, 2: 28, 3: 15, 4: 8, 5: 4}             # chest roll weights (%)
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}


def up_id(ci, s):
    return UP_BASE + ci * 4 + s


def _bits(v, n, pre):
    return "".join(f",{pre}{k}:{'1b' if v >> k & 1 else '0b'}" for k in range(n))


def _mbits(n, pre):
    return "".join(f",{pre}{k}:$({pre}{k})b" for k in range(n))


def sup_item(p, sid, model, name, lore, stack=16, cd_extra="", comp_extra=""):
    cd = cdata(sid)[:-1] + cd_extra + "}"
    return (f'minecraft:carrot_on_a_stick[!minecraft:max_damage,minecraft:max_stack_size={stack},'
            f'minecraft:item_model="{model if ":" in model else "minecraft:" + model}",minecraft:custom_name={comp(name)},'
            f'minecraft:custom_data={cd},minecraft:lore={comp(lore)}{comp_extra}]')


def ammo_item(p, sid, c, n):
    name = T(p, f"sup.ammo.{c}.{n}", f"{CLASS_KO[c]} 탄약 ×{n}", f"{CLASS_EN[c]} ammo ×{n}", italic=False, color=CCOL[c])
    lore = [T(p, f"sup.ammo_l.{c}", f"우클릭: 가진 {CLASS_KO[c]}에 예비탄 추가", f"Right-click: reserve ammo for your {CLASS_EN[c]}",
              italic=False, color="gray"),
            {"translate": p.t("sup.ammo_n", "탄창 %s개 분량", "%s magazines' worth"), "fallback": "탄창 %s개 분량",
             "with": [str(n)], "italic": False, "color": "dark_gray"}]
    glint = ",minecraft:enchantment_glint_override=true" if n == 4 else ""
    return sup_item(p, sid, DYE[c], name, lore, 16, "", glint)


def vest_item(p, v, ap=None):
    sid, key, ko, en, model, full, pct, wd, spd, dye = v
    name = T(p, f"sup.vest.{key}", ko, en, italic=False, color="aqua")
    d_ko, d_en = VEST_DESC[key]
    lore = [T(p, f"sup.vest_d.{key}", d_ko, d_en, italic=False, color="gray"),
            {"translate": p.t("sup.vest_s", "몸 피해 %s%% 흡수 · 최대 내구도 %s", "Absorbs %s%% body damage · %s points"),
             "fallback": f"몸 피해 {pct}% 흡수 · 최대 내구도 {full}", "with": [str(pct), str(full)], "italic": False, "color": "dark_aqua"},
            {"translate": p.t("sup.dur", "내구도 %s", "Points %s"), "fallback": "내구도 %s",
             "with": [str(ap) if ap is not None else "$(ap)"], "italic": False, "color": "yellow"},
            T(p, "sup.wear", "우클릭: 입기 (입던 방탄복은 손으로 돌아옴)", "Right-click: wear (the old one comes back to your hand)",
              italic=False, color="dark_gray")]
    bits = _bits(ap, 9, "a") if ap is not None else _mbits(9, "a")
    extra = f",minecraft:dyed_color={dye}" if dye else ""
    return sup_item(p, sid, model, name, lore, 1, ",vp:1b" + bits, extra)


def helm_name(p, h):
    lvl, hid, ko, en = h[:4]
    return {"translate": p.t(f"sup.helmn.{lvl}", f"{ko} Lv.{lvl}", f"{en} Lv.{lvl}"), "fallback": f"{ko} Lv.{lvl}",
            "italic": False, "color": ["gray", "white", "aqua", "light_purple", "gold"][lvl - 1]}


def helm_item(p, ap=None, h=None):
    h = h or HELMS[2]
    lvl, hid, ko, en, model, hpct, hfull = h
    name = helm_name(p, h)
    lore = [{"translate": p.t("sup.helm_s", "머리 피해 %s%% 흡수", "Absorbs %s%% head damage"), "fallback": f"머리 피해 {hpct}% 흡수",
             "with": [str(hpct)], "italic": False, "color": "dark_aqua"},
            {"translate": p.t("sup.helm_f", "최대 내구도 %s", "Max durability %s"), "fallback": f"최대 내구도 {hfull}",
             "with": [str(hfull)], "italic": False, "color": "dark_aqua"},
            {"translate": "tinp.sup.dur", "fallback": "내구도 %s", "with": [str(ap) if ap is not None else "$(ap)"],
             "italic": False, "color": "yellow"},
            T(p, "sup.wear_h", "우클릭: 쓰기 (쓰던 헬멧은 손으로 돌아옴)", "Right-click: wear (the old one comes back to your hand)",
              italic=False, color="dark_gray")]
    bits = _bits(ap, 9, "a") if ap is not None else _mbits(9, "a")
    return sup_item(p, hid, model, name, lore, 1, ",vp:1b" + bits, ",minecraft:enchantment_glint_override=true" if lvl >= 4 else "")


def zsuit_item(p, z):
    zid, sec, model, color = z
    name = {"translate": p.t("sup.zsuit", "자기장 방호복 (%s초)", "Zone Suit (%s s)"), "fallback": f"자기장 방호복 ({sec}초)",
            "with": [str(sec)], "italic": False, "color": color}
    lore = [{"translate": p.t("sup.zsuit_l", "우클릭: 레깅스로 입기 · 자기장 피해를 %s초 동안 막음", "Right-click: wear as leggings · blocks zone damage for %s s"),
             "fallback": f"우클릭: 레깅스로 입기 · 자기장 피해를 {sec}초 동안 막음", "with": [str(sec)], "italic": False, "color": "gray"},
            T(p, "sup.zsuit_l2", "자기장 밖에 있을 때만 닳음 · 다 닳으면 벗겨짐 · 죽으면 사라짐",
              "Wears only outside the zone · comes off when used up · lost on death", italic=False, color="dark_gray")]
    return sup_item(p, zid, model, name, lore, 1)


def heart_item(p, h=None):
    hid, hp, ko, en, w = h or HEARTS[1]
    key = "sup.heart" if hid == HEART else f"sup.heart{hid}"
    lore = [{"translate": p.t("sup.heart_l2", "우클릭: 최대 체력 +%s칸 (모두 합쳐 최대 +10칸) · 죽으면 사라짐", "Right-click: +%s max hearts (up to +10 in all) · lost on death"),
             "fallback": f"우클릭: 최대 체력 +{hp // 2}칸 (모두 합쳐 최대 +10칸) · 죽으면 사라짐", "with": [str(hp // 2)], "italic": False, "color": "gray"}]
    return sup_item(p, hid, "heart_of_the_sea", T(p, key, ko, en, italic=False, color="red"), lore, 4,
                    "", ",minecraft:enchantment_glint_override=true" if hp >= 8 else "")


def medkit_item(p):
    return sup_item(p, MEDKIT, "glistering_melon_slice", T(p, "sup.med", "구급 상자", "Medkit", italic=False, color="green"),
                    [T(p, "sup.med_l", "우클릭: 체력 8 회복 + 5초 재생", "Right-click: heal 8 + 5 s regeneration", italic=False, color="gray")], 4)


def card_item(p, s):
    n, key, ko, en, model = s[:5]
    name = {"translate": p.t("sup.card", "스킬 카드: %s", "Skill card: %s"), "fallback": f"스킬 카드: {ko}",
            "with": [{"translate": f"tinp.sk.{key}", "fallback": ko}], "italic": False, "color": "light_purple"}
    lore = [{"translate": f"tinp.skd.{key}", "fallback": s[8], "italic": False, "color": "gray"},
            T(p, "sup.card_l", "우클릭: 지금 스킬을 이 스킬로 바꿈 (스킬 칸이 1개면 9번 칸)", "Right-click: switch your skill to this one (slot 9 with one skill slot)",
              italic=False, color="dark_purple"),
            T(p, "sup.card_l2", "스킬 칸이 2개인 모드: 우클릭은 8번 칸, Shift + 우클릭은 9번 칸에 등록 · 같은 스킬이면 최대 횟수 +1",
              "Two skill slots: right-click puts it in slot 8, Shift + right-click in slot 9 · the same skill: +1 max charge", italic=False, color="dark_purple")]
    return sup_item(p, CARD, model, name, lore, 1, ",kc:1b" + _bits(n, 8, "s"), ",minecraft:enchantment_glint_override=true")


def tool_item(p, t):
    tid, key, ko, en, price, mx = t
    name = T(p, f"tool.{key}", ko, en, italic=False, color="yellow")
    return (f'minecraft:carrot_on_a_stick[!minecraft:max_damage,minecraft:item_model="tinp:t/{key}",'
            f'minecraft:custom_name={comp(name)},minecraft:custom_data={cdata(tid)},minecraft:max_stack_size=4]')


def up_item(p, ci, s, tier):
    c = AMMO_CLS[ci]
    key, ko, en, model, mx, pct = UP_STATS[s]
    tier = min(tier, mx)
    name = {"translate": p.t(f"up.{key}", f"%s {ko} %s", f"%s {en} %s"), "fallback": f"{CLASS_KO[c]} {ko} {ROMAN[tier]}",
            "with": [{"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c]}, ROMAN[tier]],
            "italic": False, "color": CCOL[c], "bold": True}
    eff = {"mag": f"탄창 +{pct * tier}%", "dmg": f"피해 +{pct * tier}%", "rl": f"재장전 시간 -{pct * tier}%",
           "cd": f"사격 간격 -{pct * tier}%"}[key]
    eff_en = {"mag": f"Magazine +{pct * tier}%", "dmg": f"Damage +{pct * tier}%", "rl": f"Reload time -{pct * tier}%",
              "cd": f"Time between shots -{pct * tier}%"}[key]
    lore = [{"translate": p.t(f"up.l.{key}.{tier}", eff, eff_en), "fallback": eff, "italic": False, "color": "gray"},
            {"translate": p.t("up.l_cls", "%s 전부에 적용 · 단계 %s / %s", "Applies to every %s · level %s / %s"),
             "fallback": f"{CLASS_KO[c]} 전부에 적용 · 단계 {tier} / {mx}",
             "with": [{"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c]}, str(tier), str(mx)], "italic": False, "color": "dark_gray"},
            T(p, "up.l_use", "우클릭: 적용 · 죽으면 사라짐", "Right-click: apply · lost on death", italic=False, color="dark_gray")]
    return sup_item(p, up_id(ci, s), model.split(":")[1], name, lore, 1, f",u{tier}:1b", ",minecraft:enchantment_glint_override=true")


# realism 결투전 backpacks (2026-12-15 user request): boots worn in the feet slot open inventory rows
# (1 = bottom row, 2 = two rows, 3 = all three); right-click swaps them (vanilla). id, level, item, colour, name, rows
BACKPACKS = [(207, 1, "leather_boots", "🎒 작은 배낭", "1단계 · 인벤토리 9칸(1줄)"),
             (208, 2, "iron_boots", "🎒 중형 배낭", "2단계 · 인벤토리 18칸(2줄)"),
             (209, 3, "diamond_boots", "🎒 대형 배낭", "3단계 · 인벤토리 27칸(3줄)")]
BP_W = {207: 55, 208: 33, 209: 12}


def bp_item(iid, lv, it, name, rows):
    dye = ",minecraft:dyed_color=9132587" if it == "leather_boots" else ""
    return (f'minecraft:{it}[minecraft:custom_data={{bp{lv}:1b}},minecraft:item_name={{text:"{name}",color:"gold",bold:true}},'
            f'minecraft:lore=[{{text:"{rows}",color:"yellow",italic:false}},'
            f'{{text:"신발 칸에 신으면 인벤토리가 열려요 · 우클릭으로 바꿔 신기",color:"gray",italic:false}},'
            f'{{text:"단계를 낮추면 닫히는 칸의 아이템은 바닥에 떨어져요",color:"gray",italic:false}}],'
            f'minecraft:attribute_modifiers=[],minecraft:unbreakable={{}}{dye},'
            f'minecraft:tooltip_display={{hidden_components:["minecraft:unbreakable","minecraft:dyed_color","minecraft:attribute_modifiers"]}}]')


def items_by_id(p):
    """id -> (item string, count) for every loot / shop / menu item."""
    out = {}
    for w in WEAPONS:
        out[w.id] = (f"minecraft:carrot_on_a_stick[{item_components(p, w)}]", 1)
    for t in TOOLS:
        out[t[0]] = (tool_item(p, t), 1)
    for sid, c, n in AMMO:
        out[sid] = (ammo_item(p, sid, c, n), 1)
    for v in VESTS:
        out[v[0]] = (vest_item(p, v, v[5]), 1)
    for h in HELMS:
        out[h[1]] = (helm_item(p, h[6], h), 1)
    for h in HEARTS:
        out[h[0]] = (heart_item(p, h), 1)
    out[MEDKIT] = (medkit_item(p), 2)
    for z in ZSUITS:
        out[z[0]] = (zsuit_item(p, z), 1)
    for iid, lv, it, name, rows in BACKPACKS:
        out[iid] = (bp_item(iid, lv, it, name, rows), 1)
    for i, s in enumerate(dp_skills.SKILLS):
        out[1000 + i] = (card_item(p, s), 1)
    import dp_augs
    out[dp_augs.CARD_ID] = (dp_augs.card_item(p), 1)
    for ci in range(len(AMMO_CLS)):
        for s in range(4):
            for tier in UP_TIERS:
                out[up_id(ci, s) * 10 + tier] = (up_item(p, ci, s, tier), 1)
    return out


def build(p):
    ITEMS = items_by_id(p)
    _use(p, ITEMS)
    _armor(p)
    _menu(p)
    _br(p, ITEMS)
    _kill_msgs(p)
    _upgrades(p, ITEMS)
    _blades(p, ITEMS)


# ------------------------------------------------------------------ use
def _use(p, ITEMS):
    for sid in SUP_IDS:
        it, n = ITEMS[sid]
        p.fn(f"give/s{sid}", f"give @s {it} {n}")
    # 2026-12-24 tutorial (gen/tutorial.py): one skill card of skill TUT_CARD
    _ci = [i for i, s in enumerate(dp_skills.SKILLS) if s[0] == TUT_CARD]
    assert len(_ci) == 1
    p.fn("give/tcard", f"give @s {ITEMS[1000 + _ci[0]][0]} 1")
    p.fn("sup/use", """
execute if entity @s[tag=t.ride] run return run title @s actionbar {"text":"비행선에서는 쓸 수 없어요 · Shift로 뛰어내리기","color":"aqua"}
execute if score @s t.held matches 160..186 run return run function tinp:sup/ammo
execute if score @s t.held matches 187..191 run return run function tinp:sup/vest
execute if score @s t.held matches 192 run return run function tinp:sup/helm_use
execute if score @s t.held matches 203..206 run return run function tinp:sup/helm_use
execute if score @s t.held matches 193 run return run function tinp:sup/heart
execute if score @s t.held matches 201..202 run return run function tinp:sup/heart
execute if score @s t.held matches 194 run return run function tinp:sup/medkit
execute if score @s t.held matches 195 run return run function tinp:sup/card
execute if score @s t.held matches 196..198 run return run function tinp:sup/zsuit
""")
    p.fn("sup/ammo", "\n".join(f"execute if score @s t.held matches {sid} run return run function tinp:sup/a{sid}" for sid, c, n in AMMO))
    nowep = p.t("sup.noweap", "%s 무기를 갖고 있지 않아요", "You carry no %s")
    okmsg = p.t("sup.ammo_ok", "%s 예비탄 + 탄창 %s개", "%s reserve + %s magazines")
    for sid, c, n in AMMO:
        lines = ["scoreboard players set #got t.tmp 0"]
        for w in WEAPONS:
            if w.cls == c and w.mag:
                q = f"execute if items entity @s container.* *[minecraft:custom_data~{{tw:{w.id}}}] run"
                lines += [f"{q} scoreboard players add @s t.r{w.id} {w.mag * n}", f"{q} scoreboard players set #got t.tmp 1"]
        cls = {"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c]}
        lines += [f'execute if score #got t.tmp matches 0 run return run title @s actionbar {comp({"translate": nowep, "fallback": "%s 무기를 갖고 있지 않아요", "with": [cls], "color": "red"})}',
                  f"clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{sid}}}] 1",
                  "playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 0.8 1.6",
                  f'title @s actionbar {comp({"translate": okmsg, "fallback": "%s 예비탄 + 탄창 %s개", "with": [cls, str(n)], "color": CCOL[c]})}']
        p.fn(f"sup/a{sid}", "\n".join(lines))
    # heart / medkit / skill card
    # t.mhp = extra max health from hearts in HP (2026-12-15: was a count of +4 HP hearts)
    p.fn("sup/heart", "\n".join(
        [f'execute if score @s t.mhp matches {HEART_CAP}.. run return run title @s actionbar {comp(T(p, "sup.heart_max", "최대 체력이 이미 가장 높아요", "Max health is already at the top", color="red"))}'] +
        [f"execute if score @s t.held matches {hid} run return run function tinp:sup/heart{hid}" for hid, hp, ko, en, w in HEARTS]))
    heart_ok = p.t("sup.heart_ok2", "최대 체력 +%s칸", "+%s max hearts")
    for hid, hp, ko, en, w in HEARTS:
        p.fn(f"sup/heart{hid}", f"""
scoreboard players add @s t.mhp {hp}
execute if score @s t.mhp matches {HEART_CAP + 1}.. run scoreboard players set @s t.mhp {HEART_CAP}
clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{hid}}}] 1
function tinp:sup/hp_set
effect give @s minecraft:instant_health 1 0 true
playsound minecraft:block.beacon.power_select player @s ~ ~ ~ 0.8 {1.8 - hp / 10:.1f}
title @s actionbar {comp({"translate": heart_ok, "fallback": f"최대 체력 +{hp // 2}칸", "with": [str(hp // 2)], "color": "red", "bold": True})}
""")
    p.fn("sup/hp_set", """
attribute @s minecraft:max_health modifier remove tinp:heart
execute store result storage tinp:tmp hp.v int 1 run scoreboard players get @s t.mhp
execute if score @s t.mhp matches 1.. run function tinp:sup/hp_m with storage tinp:tmp hp
""")
    p.fn("sup/hp_m", "$attribute @s minecraft:max_health modifier add tinp:heart $(v) add_value")
    p.fn("sup/medkit", f"""
tag @s add t.tmk
clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{MEDKIT}}}] 1
effect give @s minecraft:instant_health 1 1 true
effect give @s minecraft:regeneration 5 1 true
playsound minecraft:entity.generic.drink player @s ~ ~ ~ 0.8 1.2
title @s actionbar {comp(T(p, "sup.med_ok", "회복!", "Healed!", color="green", bold=True))}
""")
    # worn: leggings with no armor value (tarm, tzl); the suit sets the protection time (a longer time left is kept)
    zs_lines = []
    for zid, sec, model, color in ZSUITS:
        zs_lines.append(f"execute if score @s t.held matches {zid} run return run function tinp:sup/zs{zid}")
        p.fn(f"sup/zs{zid}", f"""
execute if score @s t.zsh matches {sec}.. run return run title @s actionbar {comp(T(p, "sup.zsuit_more", "지금 남은 자기장 보호 시간이 더 길어요", "You already have more zone protection left", color="red"))}
item replace entity @s weapon.mainhand with minecraft:air
scoreboard players set @s t.zsh {sec}
execute store result storage tinp:tmp vk.s int 1 run scoreboard players get @s t.zsh
function tinp:sup/zs_put{zid} with storage tinp:tmp vk
playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 1 0.8
title @s actionbar [{comp(T(p, "sup.zsuit_ok", "자기장 방호복 착용 · 보호 ", "Zone suit on · protection ", color="dark_aqua", bold=True))},{{"score":{{"name":"@s","objective":"t.zsh"}},"color":"white","bold":true}},{comp(T(p, "sk.sec", "초", "s", color="dark_aqua"))}]
""")
    p.fn("sup/zsuit", "\n".join(zs_lines))
    # 2026-12-15 (user request): the worn suit was a plain "Iron Leggings / Unbreakable" -> name and effect
    # (the lore is written when it is put on; replacing worn armor every second would replay the equip sound,
    # so the time left is shown on the action bar while outside the zone, as before)
    zs_left = p.t("sup.zsuit_left", "보호 시간 %s초 · 남은 시간은 자기장 밖에서 화면 아래에 보여요", "Protection %s s · the time left shows on screen while outside the zone")
    zl = []
    for zid, sec, model, color in ZSUITS:
        name = {"translate": "tinp.sup.zsuit", "fallback": f"자기장 방호복 ({sec}초)", "with": [str(sec)], "italic": False, "color": color}
        lore = [T(p, "sup.zsuit_w1", "자기장 피해를 모두 막아 줘요 (방어구 방어력은 없음)", "Blocks all zone damage (no armor value)", italic=False, color="green"),
                {"translate": zs_left, "fallback": "보호 시간 %s초 · 남은 시간은 자기장 밖에서 화면 아래에 보여요", "with": ["$(s)"], "italic": False, "color": "white"},
                T(p, "sup.zsuit_l2", "자기장 밖에 있을 때만 닳음 · 다 닳으면 벗겨짐 · 죽으면 사라짐",
                  "Wears only outside the zone · comes off when used up · lost on death", italic=False, color="dark_gray")]
        p.fn(f"sup/zs_put{zid}", f'$item replace entity @s armor.legs with minecraft:{model}['
             f'minecraft:attribute_modifiers=[],minecraft:unbreakable={{}},minecraft:enchantment_glint_override=true,'
             f'minecraft:custom_data={{tarm:1b,tzl:1b}},minecraft:custom_name={comp(name)},minecraft:lore={comp(lore)},'
             f'minecraft:tooltip_display={{hidden_components:["minecraft:unbreakable","minecraft:attribute_modifiers"]}}]')
        zl.append(f"execute if items entity @s armor.legs minecraft:{model}[minecraft:custom_data~{{tzl:1b}}] run return run function tinp:sup/zs_put{zid} with storage tinp:tmp vk")
    # the suit being worn keeps its look; only the time left in the lore changes
    p.fn("sup/zs_look", "\n".join(["execute store result storage tinp:tmp vk.s int 1 run scoreboard players get @s t.zsh"] + zl))
    p.fn("sup/card", "\n".join(
        ["execute unless score #skon t.sys matches 1 unless entity @s[tag=t.skfree] unless entity @s[tag=t.skaug] run return run tellraw @s " + comp(T(p, "sup.card_off", "이 모드에서는 스킬을 쓸 수 없어요 (배틀로얄 맵 · 배틀로얄 · 스킬 PvP · 스킬 더블 모드에서만)", "Skills are off here (battle royale maps / modes and Skill PvP only)", color="red"))] +
        ["scoreboard players set #n t.tmp 0"] +
        [f"execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{s{k}:1b}}] run scoreboard players add #n t.tmp {1 << k}" for k in range(8)] +
        ["item replace entity @s weapon.mainhand with minecraft:air",
         "execute store result storage tinp:tmp kc.n int 1 run scoreboard players get #n t.tmp",
         "function tinp:sup/card_m with storage tinp:tmp kc",
         "playsound minecraft:block.enchantment_table.use player @s ~ ~ ~ 1 1.2"]))
    # double skills on: a card fills an empty slot 2 first
    # double-up: a card fills an empty slot first (8 then 7); with both full it replaces slot 8, or slot 7 when
    # used while sneaking. A card of a skill already equipped refreshes that slot.
    p.fn("sup/card_m", """
execute if score #n t.tmp = @s t.sk run return run function tinp:sup/card_more
execute if score @s t.dbl matches 1 if score #n t.tmp = @s t.sk2 run return run function tinp:sup/card_more2
$execute unless score @s t.dbl matches 1 run return run function tinp:skill/equip_$(n)
# two slots (2026-12-15 user request): right-click -> slot 8, sneak + right-click -> slot 9
$execute if entity @s[tag=t.crouch] run return run function tinp:sup/card_2 {n:$(n)}
$function tinp:sup/card_1 {n:$(n)}
""")
    # the same skill again: hold one more charge (up to 6) and refill
    more = T(p, "sup.card_more", "같은 스킬 카드 · 최대 횟수 +1 → ", "Same skill card · max charges +1 → ", color="light_purple", bold=True)
    p.fn("sup/card_more", f"""
execute if score @s t.skx matches ..5 run scoreboard players add @s t.skx 1
scoreboard players operation @s t.skc = @s t.skx
function tinp:skill/item
tellraw @s [{comp(more)},{{"score":{{"name":"@s","objective":"t.skx"}},"color":"yellow","bold":true}}]
""")
    p.fn("sup/card_more2", """
function tinp:skill/swap
function tinp:sup/card_more
function tinp:skill/swap
""")
    p.fn("sup/card_1", f"""
$function tinp:skill/equip_$(n)
tellraw @s {comp(T(p, "sup.card1", "스킬 카드 → 8번 칸 스킬", "Skill card → slot 8 skill", color="light_purple"))}
""")
    p.fn("sup/card_2", f"""
$function tinp:skill/equip2_$(n)
tellraw @s {comp(T(p, "sup.card2", "스킬 카드 → 9번 칸 스킬", "Skill card → slot 9 skill", color="light_purple"))}
""")
    p.fn("sup/hud", f'title @s actionbar [{comp(T(p, "sup.hud", "우클릭: 사용", "Right-click: use", color="yellow"))},{{"text":"    🛡 ","color":"aqua"}},{{"score":{{"name":"@s","objective":"t.kev"}},"color":"white"}},{{"text":"   ⛑ ","color":"aqua"}},{{"score":{{"name":"@s","objective":"t.helm"}},"color":"white"}}]')


# ------------------------------------------------------------------ vests and helmet
def _armor(p):
    def decode():
        return ["scoreboard players set #ap t.tmp 0"] + [
            f"execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{a{k}:1b}}] run scoreboard players add #ap t.tmp {1 << k}"
            for k in range(9)]

    def to_bits(score):
        out = [f"scoreboard players operation #v t.tmp = {score}",
               "execute store result storage tinp:tmp va.ap int 1 run scoreboard players get #v t.tmp"]
        for k in range(9):
            out += ["scoreboard players operation #b t.tmp = #v t.tmp", "scoreboard players operation #b t.tmp %= #2 t.c",
                    f"execute store result storage tinp:tmp va.a{k} int 1 run scoreboard players get #b t.tmp",
                    "scoreboard players operation #v t.tmp /= #2 t.c"]
        return out

    p.fn("sup/vest", "\n".join(
        ["scoreboard players operation #kt t.tmp = @s t.held", "scoreboard players remove #kt t.tmp 186"] + decode() +
        [f"execute if score #ap t.tmp matches ..0 if score #kt t.tmp matches {v[0] - 186} run scoreboard players set #ap t.tmp {v[5]}" for v in VESTS] +
        ["item replace entity @s weapon.mainhand with minecraft:air",
         "execute if score @s t.kevt matches 1.. if score @s t.kev matches 1.. run function tinp:sup/vest_back",
         "scoreboard players operation @s t.kev = #ap t.tmp",
         "scoreboard players operation @s t.kevt = #kt t.tmp",
         "function tinp:sup/vest_wear"]))
    p.fn("sup/vest_back", "\n".join(to_bits("@s t.kev") +
        [f"execute if score @s t.kevt matches {v[0] - 186} run function tinp:sup/vi{v[0]} with storage tinp:tmp va" for v in VESTS]))
    for v in VESTS:
        p.fn(f"sup/vi{v[0]}", f"$item replace entity @s weapon.mainhand with {vest_item(p, v)}")
    # 2026-12-15 (user request): the worn vest / helmet says how much it protects and how much durability is left
    # (lore rebuilt after every hit: sup/kev, sup/helm)
    looks = []
    prot = p.t("sup.prot", "몸통 피해의 %s%%를 막아 줘요", "Blocks %s%% of body damage")
    dur = p.t("sup.dur2", "남은 내구도 %s / %s", "Durability %s / %s")
    for v in VESTS:
        sid, key, ko, en, model, full, pct, wd, spd, dye = v
        name = T(p, f"sup.vest.{key}", ko, en, italic=False, color="aqua")
        extra = f",minecraft:dyed_color={dye}" if dye else ""
        lore = [{"translate": prot, "fallback": f"몸통 피해의 {pct}%를 막아 줘요", "with": [str(pct)], "color": "green", "italic": False},
                {"translate": dur, "fallback": "남은 내구도 %s / %s", "with": ["$(k)", str(full)], "color": "white", "italic": False},
                {"translate": f"tinp.sup.vest_d.{key}", "fallback": VEST_DESC[key][0], "color": "gray", "italic": False}]
        looks.append(f'$execute if score @s t.kevt matches {sid - 186} run item replace entity @s armor.chest with minecraft:{model}['
                     f'minecraft:attribute_modifiers=[],minecraft:custom_data={{tarm:1b}},minecraft:custom_name={comp(name)},'
                     f'minecraft:lore={comp(lore)},'
                     f'minecraft:tooltip_display={{hidden_components:["minecraft:attribute_modifiers","minecraft:dyed_color"]}}{extra}]')
    p.fn("sup/vest_look", """
execute if items entity @s armor.chest minecraft:elytra[minecraft:custom_data~{tdrop:1b}] run return 0
execute store result storage tinp:tmp vk.k int 1 run scoreboard players get @s t.kev
function tinp:sup/vest_look_m with storage tinp:tmp vk
""")
    p.fn("sup/vest_look_m", "\n".join(looks))
    wear_msg = p.t("sup.wore", "%s 착용 · 내구도 %s", "Wearing %s · %s points")
    p.fn("sup/vest_wear", "\n".join(
        ["attribute @s minecraft:movement_speed modifier remove tinp:vest",
         "effect clear @s minecraft:night_vision"] +
        [f"execute if score @s t.kevt matches {v[0] - 186} run attribute @s minecraft:movement_speed modifier add tinp:vest {v[8]} add_multiplied_total"
         for v in VESTS if v[8]] +
        ["execute if score @s t.kevt matches 5 run effect give @s minecraft:night_vision 15 0 true",
         "function tinp:sup/vest_look",
         "playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 0.8 1"] +
        [f'execute if score @s t.kevt matches {v[0] - 186} run title @s actionbar {comp({"translate": wear_msg, "fallback": "%s 착용 · 내구도 %s", "with": [{"translate": f"tinp.sup.vest.{v[1]}", "fallback": v[2]}, {"score": {"name": "@s", "objective": "t.kev"}}], "color": "aqua"})}'
         for v in VESTS]))
    # damage: #d (0.1 HP) of a body hit -> part goes into the vest
    p.fn("sup/kev", "\n".join(
        ["execute unless score @s t.kevt matches 1.. run return 0",
         "execute unless score @s t.kev matches 1.. run return 0",
         "scoreboard players set #pct t.tmp 45"] +
        [f"execute if score @s t.kevt matches {v[0] - 186} run scoreboard players set #pct t.tmp {v[6]}" for v in VESTS] +
        ["scoreboard players operation #ab t.tmp = #d t.tmp",
         "scoreboard players operation #ab t.tmp *= #pct t.tmp",
         "scoreboard players operation #ab t.tmp /= #100 t.c",
         "execute if score #ab t.tmp > @s t.kev run scoreboard players operation #ab t.tmp = @s t.kev",
         "scoreboard players operation #d t.tmp -= #ab t.tmp",
         "execute if score @s t.kevt matches 4 run scoreboard players operation #ab t.tmp /= #2 t.c",
         "execute if score #ab t.tmp matches ..0 run scoreboard players set #ab t.tmp 1",
         "scoreboard players operation @s t.kev -= #ab t.tmp",
         "execute if score @s t.kev matches ..0 run function tinp:sup/vest_break",
         "execute if score @s t.kev matches 1.. run function tinp:sup/vest_look"]))
    p.fn("sup/vest_break", f"""
scoreboard players set @s t.kev 0
scoreboard players set @s t.kevt 0
attribute @s minecraft:movement_speed modifier remove tinp:vest
effect clear @s minecraft:night_vision
execute if items entity @s armor.chest *[minecraft:custom_data~{{tarm:1b}}] run item replace entity @s armor.chest with minecraft:air
playsound minecraft:item.shield.break player @a ~ ~ ~ 1 0.8
title @s actionbar {comp(T(p, "sup.vest_broke", "방탄복이 부서졌어요", "Your vest broke", color="red", bold=True))}
""")
    # helmet
    helm_name3 = helm_name(p, HELMS[2])
    hprot = p.t("sup.hprot2", "Lv.%s · 머리 피해의 %s%%를 막아 줘요 (헤드샷)", "Lv.%s · blocks %s%% of head damage (headshots)")
    looks = []
    for h in HELMS:
        lvl, hid, ko, en, model, hpct, hfull = h
        lore = [{"translate": hprot, "fallback": f"Lv.{lvl} · 머리 피해의 {hpct}%를 막아 줘요 (헤드샷)", "with": [str(lvl), str(hpct)], "color": "green", "italic": False},
                {"translate": dur, "fallback": "남은 내구도 %s / %s", "with": ["$(k)", str(hfull)], "color": "white", "italic": False}]
        looks.append(f'$execute if score @s t.helmt matches {lvl} run item replace entity @s armor.head with minecraft:{model}[minecraft:attribute_modifiers=[],minecraft:custom_data={{tarm:1b}},minecraft:custom_name={comp(helm_name(p, h))},minecraft:lore={comp(lore)},minecraft:tooltip_display={{hidden_components:["minecraft:attribute_modifiers","minecraft:dyed_color"]}}]')
        p.fn(f"sup/hi{lvl}", f"$item replace entity @s weapon.mainhand with {helm_item(p, None, h)}")
        p.fn(f"sup/helm_use{lvl}", "\n".join(decode() + [
            f"execute if score #ap t.tmp matches ..0 run scoreboard players set #ap t.tmp {hfull}",
            "item replace entity @s weapon.mainhand with minecraft:air",
            "execute if score @s t.helm matches 1.. run function tinp:sup/helm_back",
            "scoreboard players operation @s t.helm = #ap t.tmp",
            f"scoreboard players set @s t.helmt {lvl}",
            "function tinp:sup/helm_look",
            "playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 0.8 1.2",
            f'title @s actionbar {comp({"translate": wear_msg, "fallback": "%s 착용 · 내구도 %s", "with": [helm_name(p, h), {"score": {"name": "@s", "objective": "t.helm"}}], "color": "aqua"})}']))
    p.fn("sup/helm_look", """
execute unless score @s t.helmt matches 1..5 run scoreboard players set @s t.helmt 3
execute store result storage tinp:tmp vk.k int 1 run scoreboard players get @s t.helm
function tinp:sup/helm_look_m with storage tinp:tmp vk
""")
    p.fn("sup/helm_look_m", "\n".join(looks))
    p.fn("sup/helm_use", "\n".join(f"execute if score @s t.held matches {h[1]} run return run function tinp:sup/helm_use{h[0]}" for h in HELMS))
    p.fn("sup/helm_back", "\n".join(["execute unless score @s t.helmt matches 1..5 run scoreboard players set @s t.helmt 3"] + to_bits("@s t.helm") +
                                     [f"execute if score @s t.helmt matches {h[0]} run function tinp:sup/hi{h[0]} with storage tinp:tmp va" for h in HELMS]))
    p.fn("sup/helm", "\n".join(["execute unless score @s t.helm matches 1.. run return 0",
                                "scoreboard players operation #ab t.tmp = #d t.tmp",
                                f"scoreboard players set #pct t.tmp {HELM_PCT}"] +
                               [f"execute if score @s t.helmt matches {h[0]} run scoreboard players set #pct t.tmp {h[5]}" for h in HELMS]) + """
scoreboard players operation #ab t.tmp *= #pct t.tmp
scoreboard players operation #ab t.tmp /= #100 t.c
execute if score #ab t.tmp > @s t.helm run scoreboard players operation #ab t.tmp = @s t.helm
scoreboard players operation #d t.tmp -= #ab t.tmp
execute if score #ab t.tmp matches ..0 run scoreboard players set #ab t.tmp 1
scoreboard players operation @s t.helm -= #ab t.tmp
execute if score @s t.helm matches ..0 run function tinp:sup/helm_break
execute if score @s t.helm matches 1.. run function tinp:sup/helm_look
""")
    p.fn("sup/helm_break", f"""
scoreboard players set @s t.helm 0
scoreboard players set @s t.helmt 0
execute if items entity @s armor.head *[minecraft:custom_data~{{tarm:1b}}] run item replace entity @s armor.head with minecraft:air
playsound minecraft:item.shield.break player @a ~ ~ ~ 1 1.2
title @s actionbar {comp(T(p, "sup.helm_broke", "헬멧이 부서졌어요", "Your helmet broke", color="red", bold=True))}
""")
    # death / join: armor and extra hearts are lost
    p.fn("sup/reset", """
scoreboard players set @s t.kev 0
scoreboard players set @s t.kevt 0
scoreboard players set @s t.helm 0
scoreboard players set @s t.helmt 0
scoreboard players set @s t.mhp 0
scoreboard players set @s t.zsh 0
attribute @s minecraft:movement_speed modifier remove tinp:vest
attribute @s minecraft:max_health modifier remove tinp:heart
# skill 142 (tactical nuke) slow / skill 140 (hypnosis) gun lock end with the life
attribute @s minecraft:movement_speed modifier remove tinp:nuke
attribute @s minecraft:jump_strength modifier remove tinp:nuke
scoreboard players set @s t.jam 0
effect clear @s minecraft:night_vision
execute if items entity @s armor.chest *[minecraft:custom_data~{tarm:1b}] run item replace entity @s armor.chest with minecraft:air
execute if items entity @s armor.head *[minecraft:custom_data~{tarm:1b}] run item replace entity @s armor.head with minecraft:air
execute if items entity @s armor.legs *[minecraft:custom_data~{tarm:1b}] run item replace entity @s armor.legs with minecraft:air
function tinp:ship/clear
function tinp:up/reset
""")
    p.fn("sup/died", "function tinp:sup/reset")
    # put a vest straight on: {v} = type 1..5 (VESTS order); sup/auto_helm adds the helmet (call it after this)
    from dp_skills import SKILLS as _SK
    p.fn("sup/card_drop", "\n".join(
        ['summon minecraft:item ~ ~0.6 ~ {Tags:["t.cd","t.cdn"],PickupDelay:10,Glowing:1b,Item:{id:"minecraft:stone",count:1}}',
         f"execute store result score #ri t.tmp run random value 1..{len(_SK)}"] +
        [f"execute if score #ri t.tmp matches {i + 1} run item replace entity @e[type=minecraft:item,tag=t.cdn,limit=1] contents with {card_item(p, sk)}"
         for i, sk in enumerate(_SK)] +
        ["particle minecraft:end_rod ~ ~1 ~ 0.2 0.5 0.2 0.05 20 force @a",
         "tag @e[type=minecraft:item,tag=t.cdn] remove t.cdn"]))
    p.fn("sup/auto_armor", "\n".join(
        ["function tinp:sup/reset", "$scoreboard players set @s t.kevt $(v)"] +
        [f"execute if score @s t.kevt matches {v[0] - 186} run scoreboard players set @s t.kev {v[5]}" for v in VESTS] +
        ["function tinp:sup/vest_wear"]))
    p.fn("sup/auto_helm", f"""
scoreboard players set @s t.helm {HELM_FULL}
scoreboard players set @s t.helmt 3
function tinp:sup/helm_look
""")


# ------------------------------------------------------------------ supply menu (free, like weapons)
def _menu(p):
    from dp_modes import btn, dialog
    acts = []
    for sid, c, n in AMMO:
        acts.append(btn({"translate": f"tinp.sup.ammo.{c}.{n}", "fallback": f"{CLASS_KO[c]} 탄약 ×{n}", "color": CCOL[c]},
                        f"/trigger t.buy set {sid}", width=150))
    for v in VESTS:
        acts.append(btn({"translate": f"tinp.sup.vest.{v[1]}", "fallback": v[2], "color": "aqua"}, f"/trigger t.buy set {v[0]}",
                        {"translate": f"tinp.sup.vest_d.{v[1]}", "fallback": VEST_DESC[v[1]][0]}, width=150))
    inv = {v: k for k, v in BUY2.items()}
    acts += [btn(helm_name(p, h), f"/trigger t.buy set {inv.get(h[1], h[1])}",
                 {"text": f"머리 피해 {h[5]}% 흡수 · 내구도 {h[6]}"}, width=150) for h in HELMS]
    acts += [btn({"translate": "tinp.sup.heart" if h[0] == HEART else f"tinp.sup.heart{h[0]}", "fallback": h[2], "color": "red"},
                 f"/trigger t.buy set {inv.get(h[0], h[0])}", {"text": f"최대 체력 +{h[1] // 2}칸"}, width=150) for h in HEARTS]
    acts += [
             btn({"translate": "tinp.sup.med", "fallback": "구급 상자", "color": "green"}, f"/trigger t.buy set {MEDKIT}", width=150),
             *[btn({"translate": "tinp.sup.zsuit", "fallback": f"자기장 방호복 ({z[1]}초)", "with": [str(z[1])], "color": z[3]}, f"/trigger t.buy set {z[0]}", width=150) for z in ZSUITS],
             btn(T(p, "ui.back", "메뉴로", "Back"), "/trigger t.menu set 1", width=150)]
    p.fn("sup/menu", f"dialog show @s {dialog(p, T(p, 'ui.sup', '보급품', 'Supplies', bold=True), [T(p, 'ui.sup_body', '모두 무료 · 탄약은 그 종류 무기를 가지고 있어야 쓸 수 있어요', 'All free · ammo needs a weapon of that class')], acts, columns=3)}")
    p.fn("sup/buy", """
execute store result storage tinp:tmp sb.id int 1 run scoreboard players get #b t.tmp
function tinp:sup/buy_m with storage tinp:tmp sb
playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 0.8 1.4
""")
    p.fn("sup/buy_m", "$function tinp:give/s$(id)")
    p.fn("sup/buy2", "\n".join([f"execute if score #b t.tmp matches {b} run function tinp:give/s{i}" for b, i in BUY2.items()] +
                               ["playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 0.8 1.4"]))


# ------------------------------------------------------------------ battle royale: chests, airship, zone
def _br(p, ITEMS):
    p.json("data/tinp/tags/block/hollow.json", {"values": ["minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:light"]})
    airship.build(p, "tinp", "t.ship", "t", "tinp:hollow", "t.gl")
    p.fn("ship/pre_jump", "execute if items entity @s armor.chest *[minecraft:custom_data~{tarm:1b}] run item replace entity @s armor.chest with minecraft:air")
    p.fn("ship/landed", "execute if score @s t.kevt matches 1.. run function tinp:sup/vest_look")
    # an airship while the zone already runs (casual 결투전 revival, 2026-12-15) does not restart the zone
    p.fn("ship/done", "execute unless score #zon t.sys matches 1 run function tinp:br/zone_go")
    # chests at every crate spot, filled with 3..5 random items
    p.fn("br/chest_next", """
execute unless data storage tinp:tmp cr[0] run return 0
execute store result storage tinp:tmp lt.x int 1 run data get storage tinp:tmp cr[0].x
execute store result storage tinp:tmp lt.y int 1 run data get storage tinp:tmp cr[0].y
execute store result storage tinp:tmp lt.z int 1 run data get storage tinp:tmp cr[0].z
function tinp:br/chest with storage tinp:tmp lt
data remove storage tinp:tmp cr[0]
function tinp:br/chest_next
""")
    p.fn("br/chest", """
$execute unless loaded $(x) $(y) $(z) run return run data modify storage tinp:tmp crr append from storage tinp:tmp cr[0]
execute if score #cn t.tmp matches 120.. run return run data modify storage tinp:tmp crr append from storage tinp:tmp cr[0]
scoreboard players add #cn t.tmp 1
$setblock $(x) $(y) $(z) minecraft:air
$setblock $(x) $(y) $(z) minecraft:chest[facing=north]
$execute positioned $(x).5 $(y) $(z).5 run function tinp:br/label
$data modify storage tinp:tmp lt merge value {x:$(x),y:$(y),z:$(z)}
execute store result score #rolls t.tmp run random value 3..5
function tinp:br/rolls
""")
    # floating mark over a full crate: removed when the crate is emptied or a new round places new crates
    # (#crr t.sys = round number in t.own; old marks in chunks that were unloaded go once they load again)
    p.fn("br/label", """
kill @e[type=minecraft:text_display,tag=t.crlab,distance=..1.5]
summon minecraft:text_display ~ ~1.25 ~ {Tags:["t.crlab","t.crlnew"],billboard:"center",background:0,shadow:1b,view_range:0.6f,brightness:{sky:15,block:15},text:{text:"✦",color:"gold",bold:true},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.6f,1.6f,1.6f]}}
scoreboard players operation @e[type=minecraft:text_display,tag=t.crlnew] t.own = #crr t.sys
tag @e[type=minecraft:text_display,tag=t.crlnew] remove t.crlnew
""")
    p.fn("br/label_tick", """
execute unless score @s t.own = #crr t.sys run return run kill @s
execute unless block ~ ~-1.25 ~ minecraft:chest run return run kill @s
execute unless data block ~ ~-1.25 ~ Items[0] run kill @s
""")
    p.fn("br/rolls", """
execute if score #rolls t.tmp matches ..0 run return 0
scoreboard players remove #rolls t.tmp 1
function tinp:br/roll
function tinp:br/rolls
""")
    nsk = len(dp_skills.SKILLS)
    p.fn("br/roll", f"""
execute store result storage tinp:tmp lt.s int 1 run random value 0..26
# 2026-12-24 (user request, gen/attach.py): new drop table out of 200 by category, mapped onto the old category
# codes so the mode rules below stay as they were: weapon 42 · ammo 34 · throwable 16 · vest 16 · helmet 10 · heart 12 ·
# medkit 16 · zone suit 6 · upgrade 18 (6 of them augment-able) · skill card 10 · attachment 20 (999 -> att/loot)
execute store result score #rr t.tmp run random value 1..200
execute if score #rr t.tmp matches 1..42 run scoreboard players set #r t.tmp 1
execute if score #rr t.tmp matches 43..76 run scoreboard players set #r t.tmp 25
execute if score #rr t.tmp matches 77..92 run scoreboard players set #r t.tmp 45
execute if score #rr t.tmp matches 93..108 run scoreboard players set #r t.tmp 55
execute if score #rr t.tmp matches 109..118 run scoreboard players set #r t.tmp 62
execute if score #rr t.tmp matches 119..130 run scoreboard players set #r t.tmp 66
execute if score #rr t.tmp matches 131..146 run scoreboard players set #r t.tmp 76
execute if score #rr t.tmp matches 147..152 run scoreboard players set #r t.tmp 83
execute if score #rr t.tmp matches 153..164 run scoreboard players set #r t.tmp 86
execute if score #rr t.tmp matches 165..170 run scoreboard players set #r t.tmp 96
execute if score #rr t.tmp matches 171..180 run scoreboard players set #r t.tmp 102
execute if score #rr t.tmp matches 181..200 run scoreboard players set #r t.tmp 999
# realism (#brr, 2026-12-15 user correction): armor, helmets, hearts of life and zone suits stay; weapon upgrades and
# skill / augment cards become ammo
execute if score #brr t.sys matches 1 if score #r t.tmp matches 86..106 run scoreboard players set #r t.tmp 30
# realism (2026-12-15 user request): backpacks instead of part of that (86..95 of 106)
execute if score #brr t.sys matches 1 store result score #rb t.tmp run random value 1..106
execute if score #brr t.sys matches 1 if score #rb t.tmp matches 86..95 run scoreboard players set #r t.tmp 200
execute if score #r t.tmp matches 200 run function tinp:br/rand_bp
execute if score #r t.tmp matches 1..24 run function tinp:br/rand_w
execute if score #r t.tmp matches 25..44 store result storage tinp:tmp lt.id int 1 run random value 160..186
execute if score #r t.tmp matches 45..54 store result storage tinp:tmp lt.id int 1 run random value 246..251
execute if score #r t.tmp matches 55..61 store result storage tinp:tmp lt.id int 1 run random value 187..191
execute if score #r t.tmp matches 62..65 run function tinp:br/rand_helm
execute if score #r t.tmp matches 66..75 run function tinp:br/rand_heart
execute if score #r t.tmp matches 76..82 run data modify storage tinp:tmp lt.id set value {MEDKIT}
execute if score #r t.tmp matches 83..85 store result storage tinp:tmp lt.id int 1 run random value 196..198
execute if score #r t.tmp matches 86..101 run function tinp:br/roll_up
execute if score #r t.tmp matches 102..106 store result storage tinp:tmp lt.id int 1 run random value 1000..{1000 + nsk - 1}
# augment battle royale (#augon): augment cards instead of skill cards and some upgrades
execute if score #augon t.sys matches 1 if score #r t.tmp matches 96..106 run data modify storage tinp:tmp lt.id set value 199
# asura battle royale (#brmix, 2026-12-15): augment cards and skill cards both
execute if score #brmix t.sys matches 1 if score #r t.tmp matches 102..106 store result storage tinp:tmp lt.id int 1 run random value 1000..{1000 + nsk - 1}
# classic battle royale (#brcl, mode pack, 2026-12-15): no skills, no augments -> weapon upgrades instead of skill cards
execute if score #brcl t.sys matches 1 if score #r t.tmp matches 96..106 run function tinp:br/roll_up
execute if score #r t.tmp matches 999 run function tinp:att/loot
# bot drops (bot pack, #drp 1, 2026-12-15 user request: what drops must fit the mode)
execute if score #drp t.sys matches 1 run function tinp:br/drop_fix
execute if score #drp t.sys matches 1 if score #dnone t.tmp matches 1 run return 0
function tinp:br/put with storage tinp:tmp lt
""")
    from weapons import gun_random
    p.fn("br/rand_w", gun_random("storage tinp:tmp lt.id int 1"))
    p.fn("br/drop_fix", """
scoreboard players set #dnone t.tmp 0
execute store result score #di t.tmp run data get storage tinp:tmp lt.id
execute if score #di t.tmp matches 1000.. unless score #skon t.sys matches 1 run scoreboard players set #dnone t.tmp 1
execute if score #di t.tmp matches 199 unless score #augon t.sys matches 1 run scoreboard players set #dnone t.tmp 1
execute if score #di t.tmp matches 196..198 unless score #zon t.sys matches 1 run scoreboard players set #dnone t.tmp 1
""")
    def _weighted(fn, pairs):
        lines, lo = ["execute store result score #wr t.tmp run random value 1..100"], 1
        for i, w in pairs:
            lines.append(f"execute if score #wr t.tmp matches {lo}..{lo + w - 1} run data modify storage tinp:tmp lt.id set value {i}")
            lo += w
        assert lo == 101, fn
        p.fn(fn, "\n".join(lines))
    _weighted("br/rand_helm", [(h[1], HELM_W[h[0]]) for h in HELMS])
    _weighted("br/rand_heart", [(h[0], h[4]) for h in HEARTS])
    _weighted("br/rand_bp", list(BP_W.items()))
    p.fn("br/put", "$function tinp:br/l$(id) {x:$(x),y:$(y),z:$(z),s:$(s)}")
    for iid, (it, n) in ITEMS.items():
        p.fn(f"br/l{iid}", f"$item replace block $(x) $(y) $(z) container.$(s) with {it} {n}")
    # zone menu: duration, with or without the airship
    from dp_modes import btn, dialog
    acts = [btn(T(p, f"ui.zship{m}", f"✈ 비행선 + 자기장 {m}분", f"✈ Airship + {m} min zone", color="aqua"), f"/trigger t.menu set {50 + i + 1}", width=150)
            for i, m in enumerate((5, 10, 15, 20, 25))]
    acts += [btn(T(p, f"ui.zonly{m}", f"자기장만 {m}분", f"Zone only, {m} min", color="red"), f"/trigger t.menu set {55 + i + 1}", width=150)
             for i, m in enumerate((5, 10, 15, 20, 25))]
    p.fn("br/zone_menu", f"dialog show @s {dialog(p, T(p, 'ui.zone_t', '자기장 시작', 'Start the zone', bold=True), [T(p, 'ui.zone_b', '고른 시간 동안 자기장이 계속 줄어 마지막에 24칸이 됩니다 · 비행선: Shift로 뛰어내리고 스페이스로 겉날개 활강', 'The zone keeps shrinking to 24 blocks over the chosen time · airship: Shift to jump, Space to glide')], acts, columns=2)}")
    p.fn("br/pick", """
scoreboard players operation #zm t.sys = #m t.tmp
execute if score #m t.tmp matches 51..55 run scoreboard players remove #zm t.sys 50
execute if score #m t.tmp matches 56..60 run scoreboard players remove #zm t.sys 55
scoreboard players set #zs t.sys 300
scoreboard players operation #zm t.sys *= #zs t.sys
execute store result storage tinp:tmp bz.m int 1 run scoreboard players get #zm t.sys
data modify storage tinp:tmp bz.ship set value 1
execute if score #m t.tmp matches 56..60 run data modify storage tinp:tmp bz.ship set value 0
function tinp:br/begin with storage tinp:tmp bz
""")
    # public: tinp:br/begin {m:<seconds>, ship:1|0}  (the mode pack calls this too)
    p.fn("br/begin", f"""
$scoreboard players set #zsec t.sys $(m)
$scoreboard players set #bship t.tmp $(ship)
function tinp:ship/stop
scoreboard players set #zt t.sys -1
scoreboard players set #zon t.sys 0
bossbar remove tinp:zone
function tinp:arena/env with storage tinp:map cur
execute if score #bship t.tmp matches 0 run return run function tinp:br/zone_go
tag @a remove t.ride
tag @a[gamemode=!spectator] add t.ride
execute store result score #r t.tmp run data get storage tinp:map cur.size
scoreboard players operation #r t.tmp /= #2 t.c
data modify storage tinp:tmp sc set value {{h:{maps.AY + 70}}}
data modify storage tinp:tmp sc.x set from storage tinp:map cur.cx
data modify storage tinp:tmp sc.z set from storage tinp:map cur.cz
execute store result storage tinp:tmp sc.r int 1 run scoreboard players get #r t.tmp
function tinp:ship/start with storage tinp:tmp sc
""")
    p.fn("br/zone_go", f"""
worldborder damage amount 0
scoreboard players set #zon t.sys 1
scoreboard players set #zel t.sys 0
worldborder damage buffer 0
worldborder warning distance 8
execute store result storage tinp:tmp zg.s int 1 run scoreboard players get #zsec t.sys
function tinp:br/zone_set with storage tinp:tmp zg
scoreboard players operation #zt t.sys = #zsec t.sys
bossbar remove tinp:zone
bossbar add tinp:zone {comp(T(p, "ui.zone_bar", "자기장", "Zone"))}
bossbar set tinp:zone color red
bossbar set tinp:zone players @a
execute store result bossbar tinp:zone max run scoreboard players get #zsec t.sys
execute store result bossbar tinp:zone value run scoreboard players get #zsec t.sys
playsound minecraft:entity.wither.spawn master @a ~ ~ ~ 0.6 1.2
""")
    p.fn("br/zone_set", f"""
$worldborder set 24 $(s)s
$tellraw @a {{"translate":"{p.t("msg.zone2", "자기장이 줄어들기 시작합니다 (%s초 뒤 최소 구역 24칸)", "The zone is closing (24 blocks in %s s)")}","fallback":"자기장이 줄어들기 시작합니다 (%s초 뒤 최소 구역 24칸)","with":["$(s)"],"color":"red","bold":true}}
""")
    p.fn("br/zone_tick", """
scoreboard players remove #zt t.sys 1
execute store result bossbar tinp:zone value run scoreboard players get #zt t.sys
scoreboard players operation #zs t.tmp = #zt t.sys
scoreboard players operation #zs t.tmp %= #60 t.c
scoreboard players operation #zmm t.tmp = #zt t.sys
scoreboard players operation #zmm t.tmp /= #60 t.c
execute store result storage tinp:tmp zb.m int 1 run scoreboard players get #zmm t.tmp
execute store result storage tinp:tmp zb.s int 1 run scoreboard players get #zs t.tmp
data modify storage tinp:tmp zb.z set value ""
execute if score #zs t.tmp matches ..9 run data modify storage tinp:tmp zb.z set value "0"
execute store result storage tinp:tmp zb.w int 1 run worldborder get
execute store result storage tinp:tmp zb.d int 1 run scoreboard players get #zd t.sys
function tinp:br/zone_bar with storage tinp:tmp zb
execute if score #zt t.sys matches ..0 run function tinp:br/zone_final
""")
    p.fn("br/zone_bar", f'$bossbar set tinp:zone name [{{"translate":"{p.t("ui.zone_left", "자기장", "Zone")}","fallback":"자기장","color":"red","bold":true}},{{"text":"  $(m):$(z)$(s)  ","color":"white"}},{{"text":"$(w)칸  ","color":"gray"}},{{"text":"☠ $(d)/s","color":"dark_red"}}]')
    # 2026-12-14: zone damage is ours (the border's own damage is 0): every second, players outside the border take
    # #zd HP (1 at the start, +1 every 30 s, at most 15); zone protection (t.zsh, zone suit / zone ward) blocks it
    p.fn("br/zone_hurt", """
scoreboard players add #zel t.sys 1
scoreboard players operation #zd t.sys = #zel t.sys
scoreboard players operation #zd t.sys /= #30 t.c
scoreboard players add #zd t.sys 1
execute if score #zd t.sys matches 16.. run scoreboard players set #zd t.sys 15
execute store result score #zw t.tmp run worldborder get
scoreboard players operation #zh t.tmp = #zw t.tmp
scoreboard players operation #zh t.tmp /= #2 t.c
execute store result score #zx t.tmp run data get storage tinp:map cur.cx
execute store result score #zz t.tmp run data get storage tinp:map cur.cz
scoreboard players operation #zx t.tmp -= #zh t.tmp
scoreboard players operation #zz t.tmp -= #zh t.tmp
execute store result storage tinp:tmp zh.x int 1 run scoreboard players get #zx t.tmp
execute store result storage tinp:tmp zh.z int 1 run scoreboard players get #zz t.tmp
execute store result storage tinp:tmp zh.w int 1 run scoreboard players get #zw t.tmp
execute store result storage tinp:tmp zh.d int 1 run scoreboard players get #zd t.sys
tag @a remove t.zin
function tinp:br/zone_in with storage tinp:tmp zh
execute as @a[tag=!t.zin,tag=!t.ride,tag=!md.lobby,gamemode=!spectator,gamemode=!creative] at @s run function tinp:br/zone_out with storage tinp:tmp zh
""")
    p.fn("br/zone_in", "$tag @a[x=$(x),y=-200,z=$(z),dx=$(w),dy=600,dz=$(w)] add t.zin")
    p.fn("br/zone_out", f"""
execute if score @s t.zsh matches 1.. run return run function tinp:br/zone_safe
$damage @s $(d) tinp:zone
title @s actionbar {comp(T(p, "ui.zone_out", "☠ 자기장 밖! 안으로 들어가세요", "☠ Outside the zone! Get inside", color="dark_red", bold=True))}
""")
    p.fn("br/zone_safe", f"""
scoreboard players remove @s t.zsh 1
execute if score @s t.zsh matches ..0 if items entity @s armor.legs *[minecraft:custom_data~{{tzl:1b}}] run function tinp:sup/zsuit_off
particle minecraft:end_rod ~ ~1 ~ 0.4 0.8 0.4 0.02 6 normal @a
title @s actionbar [{comp(T(p, "ui.zone_safe", "자기장 보호 중 ", "Zone protection ", color="dark_aqua", bold=True))},{{"score":{{"name":"@s","objective":"t.zsh"}},"color":"white","bold":true}},{comp(T(p, "sk.sec", "초", "s", color="dark_aqua"))}]
""")
    p.fn("sup/zsuit_off", f"""
item replace entity @s armor.legs with minecraft:air
playsound minecraft:entity.item.break player @s ~ ~ ~ 1 1
tellraw @s {comp(T(p, "sup.zsuit_end", "자기장 방호복이 다 닳았어요", "Your zone suit is used up", color="dark_aqua"))}
""")
    p.fn("br/zone_final", f"""
scoreboard players set #zt t.sys -1
bossbar set tinp:zone name {comp(T(p, "ui.zone_final", "최종 구역", "Final zone", color="red", bold=True))}
""")


def _kill_msgs(p):
    p.json("data/tinp/damage_type/skill.json", {"exhaustion": 0.0, "message_id": "tinp_skill", "scaling": "never"})
    p.json("data/tinp/damage_type/zone.json", {"exhaustion": 0.0, "message_id": "tinp_zone", "scaling": "never"})
    p.lang["death.attack.tinp_zone"] = ("%1$s 자기장에 휩쓸림", "%1$s was caught by the zone")
    p.lang["death.attack.tinp_zone.player"] = ("%1$s 자기장에 휩쓸림", "%1$s was caught by the zone")
    L = p.lang
    L["death.attack.tinp_gun.item"] = ("%2$s  ▶ %3$s ▶  %1$s", "%2$s  ▶ %3$s ▶  %1$s")
    L["death.attack.tinp_burn.item"] = ("%2$s  🔥 %3$s  %1$s", "%2$s  🔥 %3$s  %1$s")
    L["death.attack.tinp_skill"] = ("%1$s 사망 (스킬)", "%1$s died (skill)")
    L["death.attack.tinp_skill.player"] = ("%2$s  ✦ 스킬 ▶  %1$s", "%2$s  ✦ skill ▶  %1$s")
    L["death.attack.tinp_skill.item"] = ("%2$s  ✦ 스킬 ▶  %1$s", "%2$s  ✦ skill ▶  %1$s")


# ------------------------------------------------------------------ weapon upgrades (battle royale chests)
def _upgrades(p, ITEMS):
    n = len(AMMO_CLS)
    for ci in range(n):
        for s in range(4):
            for tier in UP_TIERS:
                it, c = ITEMS[up_id(ci, s) * 10 + tier]
                p.fn(f"give/u{up_id(ci, s)}_{tier}", f"give @s {it} {c}")
    # chest roll: class x stat, tier I 45% / II 28% / III 15% / IV 8% / V 4% (2026-12-15)
    _lo, _tl = 1, []
    for _t in UP_TIERS:
        _tl.append(f"execute if score #ut t.tmp matches {_lo}..{_lo + UP_W[_t] - 1} run scoreboard players set #tier t.tmp {_t}")
        _lo += UP_W[_t]
    assert _lo == 101
    p.fn("br/roll_up", f"""
execute store result score #u t.tmp run random value {UP_BASE}..{UP_BASE + n * 4 - 1}
execute store result score #ut t.tmp run random value 1..100
scoreboard players set #tier t.tmp 1
""" + "\n".join(_tl) + """
scoreboard players operation #u t.tmp *= #10 t.c
scoreboard players operation #u t.tmp += #tier t.tmp
execute store result storage tinp:tmp lt.id int 1 run scoreboard players get #u t.tmp
""")
    p.fn("up/use", "\n".join(
        [f"execute if score @s t.held matches {up_id(ci, s)} run return run function tinp:up/u{up_id(ci, s)}" for ci in range(n) for s in range(4)]))
    applied = p.t("up.ok", "%s 적용 · 단계 %s / %s", "%s applied · level %s / %s")
    for ci, c in enumerate(AMMO_CLS):
        for s, (key, ko, en, model, mx, pct) in enumerate(UP_STATS):
            uid, obj = up_id(ci, s), f"t.u{ci}{s}"
            nm = {"translate": f"tinp.up.{key}", "fallback": f"{CLASS_KO[c]} {ko}", "with": [{"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c]}, ""]}
            p.fn(f"up/u{uid}", f"""
scoreboard players set #tier t.tmp 1
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u2:1b}}] run scoreboard players set #tier t.tmp 2
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u3:1b}}] run scoreboard players set #tier t.tmp 3
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u4:1b}}] run scoreboard players set #tier t.tmp 4
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u5:1b}}] run scoreboard players set #tier t.tmp 5
execute if score #tier t.tmp matches {mx + 1}.. run scoreboard players set #tier t.tmp {mx}
execute if score @s {obj} >= #tier t.tmp run return run title @s actionbar {comp({"translate": p.t("up.have", "이미 같은 단계 이상이 적용돼 있어요 (지금 %s / %s)", "Already at this level or higher (%s / %s)"), "fallback": "이미 같은 단계 이상이 적용돼 있어요", "with": [{"score": {"name": "@s", "objective": obj}}, str(mx)], "color": "red"})}
scoreboard players operation @s {obj} = #tier t.tmp
item replace entity @s weapon.mainhand with minecraft:air
tag @s add t.up
playsound minecraft:block.smithing_table.use player @s ~ ~ ~ 0.8 1.2
title @s actionbar {comp({"translate": applied, "fallback": "%s 적용 · 단계 %s / %s", "with": [nm, {"score": {"name": "@s", "objective": obj}}, str(mx)], "color": CCOL[c], "bold": True})}
""")
    # holding an upgrade: the current level of that class / stat, or that it is already at the top (2026-12-15)
    p.fn("up/hud", "\n".join(
        [f"execute if score @s t.held matches {up_id(ci, s)} run return run function tinp:up/h{up_id(ci, s)}" for ci in range(n) for s in range(4)]))
    h_max = p.t("up.h_max", "%s · 최대 강화 (%s / %s) · 더 올릴 수 없어요", "%s · maxed (%s / %s) · can't go higher")
    h_have = p.t("up.h_have", "%s · 지금 %s / %s단계 · 이 아이템(%s단계)으로는 더 오르지 않아요", "%s · now %s / %s · this item (level %s) adds nothing")
    h_up = p.t("up.h_up", "%s · 지금 %s / %s단계 · 우클릭하면 %s단계", "%s · now %s / %s · right-click for level %s")
    for ci, c in enumerate(AMMO_CLS):
        for s, (key, ko, en, model, mx, pct) in enumerate(UP_STATS):
            uid, obj = up_id(ci, s), f"t.u{ci}{s}"
            nm = {"translate": f"tinp.up.{key}", "fallback": f"{CLASS_KO[c]} {ko}", "with": [{"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c]}, ""]}
            cur = {"score": {"name": "@s", "objective": obj}, "bold": True}
            tier = {"score": {"name": "#tier", "objective": "t.tmp"}, "bold": True}
            p.fn(f"up/h{uid}", f"""
scoreboard players set #tier t.tmp 1
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u2:1b}}] run scoreboard players set #tier t.tmp 2
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u3:1b}}] run scoreboard players set #tier t.tmp 3
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u4:1b}}] run scoreboard players set #tier t.tmp 4
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{u5:1b}}] run scoreboard players set #tier t.tmp 5
execute if score #tier t.tmp matches {mx + 1}.. run scoreboard players set #tier t.tmp {mx}
execute unless score @s {obj} matches 0.. run scoreboard players set @s {obj} 0
execute if score @s {obj} matches {mx}.. run return run title @s actionbar {comp({"translate": h_max, "fallback": f"{CLASS_KO[c]} {ko} · 최대 강화", "with": [nm, cur, str(mx)], "color": "gold"})}
execute if score @s {obj} >= #tier t.tmp run return run title @s actionbar {comp({"translate": h_have, "fallback": f"{CLASS_KO[c]} {ko}", "with": [nm, cur, str(mx), tier], "color": "gray"})}
title @s actionbar {comp({"translate": h_up, "fallback": f"{CLASS_KO[c]} {ko}", "with": [nm, cur, str(mx), tier], "color": CCOL[c]})}
""")
    p.fn("up/reset", "\n".join([f"scoreboard players set @s t.u{ci}{s} 0" for ci in range(n) for s in range(4)] + ["tag @s remove t.up"]))
    # stats in tinp:tmp cur (just loaded from tinp:db w[id]) changed by the holder's upgrades for that class
    p.fn("up/apply", "\n".join(
        ["execute unless entity @s[tag=t.up] run return 0",
         "execute store result score #ci t.tmp run data get storage tinp:tmp cur.ci"] +
        [f"execute if score #ci t.tmp matches {ci} run return run function tinp:up/a{ci}" for ci in range(n)]))
    for ci in range(n):
        lines = []
        for s, (key, ko, en, model, mx, pct) in enumerate(UP_STATS):
            obj = f"t.u{ci}{s}"
            fields = {"mag": ["mag"], "dmg": ["dmg", "head"], "rl": ["rl"], "cd": ["cd"]}[key]
            sign = 1 if key in ("mag", "dmg") else -1
            for lv in range(1, mx + 1):
                f = 100 + sign * pct * lv
                for fld in fields:
                    # 2026-12-24 (user decision): a gun with a perk (attach.py, t.q5) takes no magazine upgrade
                    cond = " unless score @s t.q5 matches 1.." if key == "mag" else ""
                    lines.append(f"execute if score @s {obj} matches {lv}{cond} run function tinp:up/scale {{f:\"{fld}\",m:{f},lv:{lv}}}")
        p.fn(f"up/a{ci}", "\n".join(lines))
    # cur.<f> = max(cur.<f> * m / 100, original + lv) for increases, at least 1 for decreases
    p.fn("up/scale", """
$execute store result score #v t.tmp run data get storage tinp:tmp cur.$(f)
execute if score #v t.tmp matches ..0 run return 0
scoreboard players operation #o t.tmp = #v t.tmp
$scoreboard players set #k t.tmp $(m)
scoreboard players operation #v t.tmp *= #k t.tmp
scoreboard players operation #v t.tmp /= #100 t.c
$scoreboard players add #o t.tmp $(lv)
execute if score #k t.tmp matches 101.. if score #v t.tmp < #o t.tmp run scoreboard players operation #v t.tmp = #o t.tmp
execute if score #v t.tmp matches ..0 run scoreboard players set #v t.tmp 1
$execute store result storage tinp:tmp cur.$(f) int 1 run scoreboard players get #v t.tmp
""")


# ------------------------------------------------------------------ throwing knife (105) / axe (106)
def _blades(p, ITEMS):
    summ = []
    for tid, (dmg, spd) in BLADES.items():
        key = [t[1] for t in TOOLS if t[0] == tid][0]
        summ.append(f"execute if score #tid t.tmp matches {tid} run scoreboard players set #pspd t.tmp {spd}")
        summ.append(f'execute if score #tid t.tmp matches {tid} anchored eyes positioned ^ ^ ^0.6 run summon minecraft:item_display ~ ~ ~ '
                    f'{{Tags:["t.bnew"],teleport_duration:1,item:{{id:"minecraft:carrot_on_a_stick",count:1,components:{{"minecraft:item_model":"tinp:t/{key}"}}}},'
                    f'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.2f,1.2f,1.2f]}}}}')
    p.fn("tool/blade_throw", "\n".join(summ + [
        "execute rotated as @s as @e[type=minecraft:item_display,tag=t.bnew] run function tinp:proj/init",
        "tag @e[tag=t.bnew] remove t.bnew"]))
    p.fn("tool/blade_hit", "\n".join([
        "scoreboard players set #pdone t.tmp 1",
        "scoreboard players operation #shp t.tmp = @s t.own",
        "execute as @a if score @s t.pid = #shp t.tmp run tag @s add t.shooter",
        "scoreboard players set #skd t.tmp 0"] +
        [f"execute if score @s t.ptype matches {tid - 100} run scoreboard players set #bd t.tmp {dmg}" for tid, (dmg, spd) in BLADES.items()] + [
        "execute positioned ~ ~-0.9 ~ as @e[tag=t.tgt,distance=..1.0] unless score @s t.pid = #shp t.tmp run tag @s add t.bh",
        "execute as @e[tag=t.bh,sort=nearest,limit=1] at @s run function tinp:tool/blade_dmg",
        "tag @e[tag=t.bh] remove t.bh",
        "tag @a remove t.shooter",
        "playsound minecraft:item.trident.hit player @a ~ ~ ~ 1 1.1",
        "function tinp:tool/blade_drop",
        "kill @s"]))
    p.fn("tool/blade_dmg", """
scoreboard players operation #d t.tmp = #bd t.tmp
execute if score @s t.kev matches 1.. run function tinp:dmg/kev
particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.3 0.2 0.1 4 normal @a
execute as @a[tag=t.shooter] run function tinp:fx/hitmark
function tinp:dmg/apply
""")
    p.fn("tool/blade_land", """
playsound minecraft:item.trident.hit_ground player @a ~ ~ ~ 1 1.2
function tinp:tool/blade_drop
""")
    # the blade stays where it lands: walk over it to pick it up again
    lines = []
    for tid in BLADES:
        it, n = ITEMS[tid]
        lines.append(f'execute if score @s t.ptype matches {tid - 100} run summon minecraft:item ~ ~0.2 ~ {{Tags:["t.bdrop"],PickupDelay:10,Item:{{id:"minecraft:stone",count:1}}}}')
        lines.append(f"execute if score @s t.ptype matches {tid - 100} as @e[type=minecraft:item,tag=t.bdrop] run item replace entity @s contents with {it}")
        lines.append("tag @e[type=minecraft:item,tag=t.bdrop] remove t.bdrop")
    p.fn("tool/blade_drop", "\n".join(lines))
