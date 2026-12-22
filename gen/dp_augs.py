"""Augments (user request 2026-12-14): the 165 augments of IRONSIGHT's augment PvP, remade for TINP.

An augment card (held id 199) is right-clicked -> 3 augments of one tier (silver / gold / diamond / emerald) that the
player does not have yet -> pick one in a dialog (t.buy 801..803, 804 = refresh with a coupon). The card is used up
when the pick is made (closing the dialog keeps the offer: right-click again to reopen it). Augments last until the
next game (tinp:arena/new_game -> aug/reset).

Effects are values in SPEC below; the item descriptions are generated from the same values, so text and code agree.
- stats: summed per player into t.ax<key> (aug/a<i> adds, aug/r<i> removes) and applied by aug/apply
  (attribute modifiers tinp:ag_*, infinite effects) and by hooks:
  dmg/apply -> aug/hit (shooter t.axdmt damage %, on-hit effects; victim reflect),
  gun pull / burst / reload -> aug/wstat (cur.mag / rl / cd / pc after up/apply),
  player/kill -> aug/onkill, player/tick -> aug/tick (situational damage, low-health saves, pact, hawkeye...).
- "sp": items / skill cards / timed effects given when the augment is picked and at every spawn (aug/spawn, called
  at the end of arena/spawn).
- "meta": jackpot / chest / extra pick / dice of fate.
Mode flags (set by the mode pack): #augon t.sys 1 -> battle royale chests give augment cards instead of skill cards;
#augkill t.sys 1 -> one augment card per player kill.
IRONSIGHT's bomb-mode and money augments (48 49 50 106 107 149) became kill rewards / reload, headshot upgrades
became damage, "round" items became "when picked and at every spawn", skill augments give a TINP skill card.
"""
from pack import comp, T
import dp_core
import dp_skills
from weapons import WEAPONS, TOOLS, BY_ID

CARD_ID = 199
TIERS = [(1, 50, "실버", "Silver", "gray"), (51, 107, "골드", "Gold", "gold"),
         (108, 149, "다이아몬드", "Diamond", "aqua"), (150, 165, "에메랄드", "Emerald", "green"),
         # 2026-12-15: passives 166..265 (gen/passives.py), never offered by cards (offers roll tiers 1..4 only)
         (166, 295, "패시브", "Passive", "light_purple")]
PRIMARY = ("smg", "rifle", "dmr", "sniper", "shotgun", "lmg")
SK = {s[0]: s for s in dp_skills.SKILLS}
TOOL = {t[0]: t for t in TOOLS}
TOOL_KO = {246: "파편 수류탄", 247: "연막탄", 248: "섬광탄", 249: "화염병", 250: "투척 칼", 251: "투척 도끼"}
TOOL_EN = {246: "frag grenade", 247: "smoke", 248: "flashbang", 249: "molotov", 250: "throwing knife", 251: "throwing axe"}
WG_KO = {"primary": "주무기", "pistol": "권총", "melee": "근접 무기", "sniper": "저격총", "rifle": "돌격소총",
         "special": "특수 무기", "heavy": "중화기(경기관총·발사기)", "season": "특수 무기·발사기"}
WG_EN = {"primary": "primary", "pistol": "pistol", "melee": "melee weapon", "sniper": "sniper rifle", "rifle": "rifle",
         "special": "special weapon", "heavy": "heavy weapon (LMG / launcher)", "season": "special weapon / launcher"}
WG = {"primary": PRIMARY, "pistol": ("pistol",), "melee": ("melee",), "sniper": ("sniper",), "rifle": ("rifle",),
      "special": ("special",), "heavy": ("lmg", "launcher"), "season": ("special", "launcher")}
EFF_KO = {"invisibility": "투명", "speed": "신속", "resistance": "저항"}
EFF_EN = {"invisibility": "invisibility", "speed": "speed", "resistance": "resistance"}
ROMAN = ["I", "II", "III", "IV", "V"]


def tool(i, n=1):
    return ("tool", i, n)


def sk(n):
    return ("sk", n)


def w(g):
    return ("w", g)


def tmp(e, sec, amp=0):
    return ("tmp", e, sec, amp)


MEDKIT = ("sup", 194)
# id: (ko name, en name, spec)
SPEC = {
    1: ("체력 단련", "Conditioning", {"hp": 4}),
    2: ("경량화", "Lightweight", {"spd": 10}),
    3: ("도약 신발", "Leap Boots", {"jmp": 25}),
    4: ("응급 처치", "First Aid", {"reg": 1}),
    5: ("확장 탄창", "Extended Mags", {"mag": 30}),
    6: ("빠른 손", "Quick Hands", {"rl": 15}),
    7: ("폭발물 보급", "Explosives Supply", {"sp": [tool(246, 2)]}),
    8: ("전술 장비", "Tactical Kit", {"sp": [tool(247), tool(248)]}),
    9: ("아드레날린 주사", "Adrenaline Shot", {"sp": [sk(12)]}),
    10: ("대시 부츠", "Dash Boots", {"sp": [sk(13)]}),
    11: ("정찰 레이더", "Recon Radar", {"sp": [sk(6)]}),
    12: ("휴대용 바리케이드", "Portable Barricade", {"sp": [sk(7)]}),
    13: ("순간 이동기", "Blinker", {"sp": [sk(15)]}),
    14: ("구급상자", "First-aid Box", {"sp": [MEDKIT]}),
    15: ("물약 꾸러미", "Potion Pack", {"sp": [tmp("speed", 30), tmp("resistance", 30)]}),
    16: ("깃털 신발", "Feather Boots", {"feather": 1}),
    17: ("저중력 장치", "Low-G Device", {"grav": -30}),
    18: ("잠입 훈련", "Stealth Training", {"sneak": 80}),
    19: ("단단한 자세", "Firm Stance", {"kb": 1}),
    20: ("섬광 고글", "Flash Goggles", {"goggles": 1, "nv": 1}),
    21: ("응급 붕대", "Bandage", {"bandage": 1}),
    22: ("날카로운 탄", "Sharp Rounds", {"dmg": 8}),
    23: ("보호막 충전", "Shield Charge", {"abs": 2}),
    24: ("새로 고침 쿠폰", "Refresh Coupon", {"coupon": 1}),
    25: ("추적탄", "Tracer Rounds", {"trc": 1}),
    26: ("무거운 탄띠", "Heavy Belt", {"mag": 60, "spd": -8}),
    27: ("경량 장비", "Light Gear", {"spd": 20, "hp": -2}),
    28: ("생명력", "Vitality", {"hp": 6, "spd": -5}),
    29: ("안정 사격", "Steady Aim", {"dmg": 12}),
    30: ("한탕주의", "Jackpot", {"meta": "jackpot"}),
    31: ("손놀림", "Handiness", {"rl": 8, "spd": 5}),
    32: ("정밀 조준", "Precision", {"dmg": 6, "pc": 1}),
    33: ("연막 보급", "Smoke Supply", {"sp": [tool(247, 2)]}),
    34: ("섬광 보급", "Flash Supply", {"sp": [tool(248, 2)]}),
    35: ("용수철", "Springs", {"jmp": 40}),
    36: ("심폐 강화", "Cardio", {"spe": 1, "hp": -2}),
    37: ("의무병 가방", "Medic Bag", {"sp": [MEDKIT], "hp": 2}),
    38: ("전술 방패", "Tactical Shield", {"sp": [sk(21)]}),
    39: ("관통탄", "Piercing Rounds", {"pc": 1}),
    40: ("텅스텐 탄심", "Tungsten Core", {"dmg": 10}),
    41: ("전격탄", "Stun Rounds", {"stn": 8}),
    42: ("정찰 드론", "Recon Drone", {"sp": [sk(59)]}),
    43: ("예비 권총", "Backup Pistol", {"sp": [w("pistol")]}),
    44: ("무작위 칼", "Random Blade", {"sp": [w("melee")]}),
    45: ("그래플 훅", "Grappling Hook", {"sp": [sk(36)]}),
    46: ("응급 키트", "Med Kit", {"sp": [sk(38)]}),
    47: ("덫 와이어", "Tripwire", {"sp": [sk(43)]}),
    48: ("속전속결", "Blitz Step", {"ks": 3}),
    49: ("숙련 장전", "Practiced Reload", {"rl": 12}),
    50: ("탄약 회수", "Ammo Scavenger", {"ka": 1}),
    51: ("철갑탄", "AP Rounds", {"dmg": 15}),
    52: ("강철 체질", "Iron Body", {"hp": 8}),
    53: ("방탄 강화", "Armor Up", {"arm": 1}),
    54: ("무기 개조", "Weapon Mod", {"dmg": 20}),
    55: ("소형화", "Shrink", {"scl": -20}),
    56: ("그림자 걸음", "Shadow Step", {"sp": [tmp("invisibility", 6)]}),
    57: ("질주", "Sprint", {"spd": 20}),
    58: ("화염병 달인", "Molotov Master", {"sp": [tool(249, 2)], "fire": 1}),
    59: ("에너지 방패 팩", "Energy Shield Pack", {"sp": [sk(5)]}),
    60: ("지뢰 매설", "Minelayer", {"sp": [sk(8)]}),
    61: ("냉기 파동", "Frost Wave", {"sp": [sk(11)]}),
    62: ("의료 비컨", "Medic Beacon", {"sp": [sk(10)]}),
    63: ("거치식 경기관총", "Mounted LMG", {"sp": [sk(2)]}),
    64: ("차원 닻", "Dimension Anchor", {"sp": [sk(16)]}),
    65: ("흡혈탄", "Vampire Rounds", {"vmp": 1}),
    66: ("감전탄", "Static Rounds", {"shk": 1}),
    67: ("가시 갑옷", "Thorns", {"refl": 30}),
    68: ("분노", "Rage", {"rage": 1}),
    69: ("적응형 장갑", "Adaptive Armor", {"adapt": 1}),
    70: ("기습", "Ambush", {"sp": [tmp("speed", 5, 2), tmp("resistance", 5, 1)]}),
    71: ("행운의 클로버", "Lucky Clover", {"clover": 1}),
    72: ("도박사", "Gambler", {"gamble": 1}),
    73: ("그림자 은신", "Shadow Hide", {"ghost": 1}),
    74: ("저격수의 집중", "Sniper Focus", {"focus": 1}),
    75: ("발광 사냥꾼", "Glowing Hunter", {"dmg": 30, "glow": 1}),
    76: ("중장갑", "Heavy Plating", {"hp": 12, "arm": 1, "spd": -15, "jmp": -30}),
    77: ("단거리 선수", "Sprinter", {"spd": 30, "dmg": -10}),
    78: ("고폭탄", "High Explosive", {"dmg": 20, "spd": -5}),
    79: ("방벽", "Bulwark", {"arm": 1, "hp": 4}),
    80: ("속사 훈련", "Rapid Fire", {"rl": 30}),
    81: ("드럼 탄창", "Drum Mag", {"mag": 75}),
    82: ("야간 작전", "Night Ops", {"nv": 1, "spd": 15}),
    83: ("폭파 전문", "Demolitions", {"sp": [tool(246, 2), tool(249)]}),
    84: ("경호원", "Bodyguard", {"arm": 1, "abs": 2}),
    85: ("재생 장치", "Regenerator", {"reg": 1, "abs": 2}),
    86: ("돌진", "Charge", {"sp": [sk(18)]}),
    87: ("무력화 장치", "Disruptor", {"sp": [sk(19)]}),
    88: ("추적 늑대", "Hunting Wolves", {"sp": [sk(20)]}),
    89: ("사냥꾼 본능", "Hunter Instinct", {"dmg": 15, "nv": 1, "spd": 5}),
    90: ("운명의 주사위", "Dice of Fate", {"meta": "dice"}),
    91: ("스킬 숙련", "Skill Practice", {"skup": 1}),
    92: ("폭파탄", "Blast Rounds", {"bom": 15}),
    93: ("질풍탄", "Gust Rounds", {"gst": 25}),
    94: ("분산탄", "Split Rounds", {"spl": 1}),
    95: ("무한 탄띠", "Endless Belt", {"sav": 15}),
    96: ("칼날 무리", "Blade Swarm", {"sp": [sk(22)]}),
    97: ("무기 상자", "Weapon Crate", {"sp": [w("primary")]}),
    98: ("투척 무기 꾸러미", "Throwing Pack", {"sp": [tool(250, 2), tool(251)]}),
    99: ("저격수 보급", "Sniper Supply", {"sp": [w("sniper")]}),
    100: ("특수 보급", "Special Issue", {"sp": [w("special")]}),
    101: ("시즌 무기 상자", "Season Crate", {"sp": [w("season")]}),
    102: ("폭발 배럴", "Explosive Barrel", {"sp": [sk(29)]}),
    103: ("탄환 폭풍", "Bullet Storm", {"sp": [sk(37)]}),
    104: ("위장", "Camouflage", {"sp": [sk(42)]}),
    105: ("교란 펄스", "Jam Pulse", {"sp": [sk(44)]}),
    106: ("전리품 사냥", "Loot Hunter", {"kh": 1}),
    107: ("현상금 사냥꾼", "Bounty Hunter", {"kab": 1}),
    108: ("거인화", "Giant", {"scl": 25, "hp": 16}),
    109: ("광전사", "Berserker", {"dmg": 35}),
    110: ("불굴", "Indomitable", {"res": 1}),
    111: ("무기고", "Arsenal", {"sp": [w("sniper"), w("rifle")]}),
    112: ("유령", "Phantom", {"spd": 30, "sp": [tmp("invisibility", 10)]}),
    113: ("유리 대포", "Glass Cannon", {"dmg": 60, "hp": -6}),
    114: ("불사조", "Phoenix", {"reg": 2, "hp": 4}),
    115: ("무적 프로토콜", "Invuln Protocol", {"sp": [sk(4)]}),
    116: ("센트리 터렛", "Sentry Turret", {"sp": [sk(1)]}),
    117: ("유탄 발사기", "Grenade Launcher", {"sp": [sk(3)]}),
    118: ("공습 요청", "Airstrike", {"sp": [sk(9)]}),
    119: ("자리 바꾸기", "Swap", {"sp": [sk(65)]}),
    120: ("시간 역행", "Rewind", {"sp": [sk(17)]}),
    121: ("구사일생", "Close Call", {"totem": 1}),
    122: ("거울 방패", "Mirror Shield", {"refl": 60}),
    123: ("매의 눈", "Hawkeye", {"hawk": 1}),
    124: ("보물 상자", "Treasure Chest", {"meta": "chest"}),
    125: ("폭발물 전문가", "Explosives Expert", {"sp": [tool(246, 3), tool(248, 2), tool(249, 2)]}),
    126: ("광기", "Frenzy", {"frenzy": 1}),
    127: ("흡혈귀", "Vampire", {"vmp": 3, "hp": -6}),
    128: ("과부하", "Overclock", {"mag": 100, "rl": 40, "glow": 1}),
    129: ("그림자 계약", "Shadow Pact", {"inv": 1, "hp": -8, "dmg": -15}),
    130: ("저거너트", "Juggernaut", {"res": 2, "spd": -25, "jmp": -100}),
    131: ("악마의 계약", "Devil Pact", {"dmg": 80, "pact": 1}),
    132: ("철벽", "Iron Wall", {"arm": 2, "abs": 4, "spd": -10}),
    133: ("타이탄", "Titan", {"hp": 20, "spd": -10}),
    134: ("암살자", "Assassin", {"dmg": 45, "spd": 15, "hp": -8}),
    135: ("요새화", "Fortify", {"arm": 2, "res": 1}),
    136: ("총력전", "All In", {"dmg": 25, "mag": 50, "rl": 25}),
    137: ("질풍", "Gale", {"spd": 40, "jmp": 30}),
    138: ("야전 의무관", "Field Medic", {"sp": [sk(10), MEDKIT]}),
    139: ("전격전", "Blitzkrieg", {"sp": [sk(12), sk(13)]}),
    140: ("보루", "Bastion", {"sp": [sk(7)], "abs": 4}),
    141: ("추가 보급", "Extra Supply", {"meta": "extra"}),
    142: ("스킬 달인", "Skill Master", {"skup": 2}),
    143: ("연사 개조", "Rapid Mod", {"rl": 15, "mag": 20}),
    144: ("용병단", "Mercenaries", {"sp": [sk(23)]}),
    145: ("지진 강타", "Ground Slam", {"sp": [sk(24)]}),
    146: ("중화기 보급", "Heavy Supply", {"sp": [w("heavy")]}),
    147: ("무기 도박", "Weapon Gamble", {"sp": [w("primary"), w("primary")]}),
    148: ("유도 미사일", "Guided Missile", {"sp": [sk(27)]}),
    149: ("폭파 장인", "Demolition Pro", {"kf": 1, "sp": [tool(246, 2)]}),
    150: ("전쟁의 신", "God of War", {"dmg": 60, "hp": 10}),
    151: ("거상", "Colossus", {"hp": 28, "arm": 2, "spd": -15}),
    152: ("폭풍", "Tempest", {"spd": 50, "jmp": 40, "dmg": 15}),
    153: ("불멸", "Immortal", {"reg": 3, "hp": 8}),
    154: ("군주", "Warlord", {"dmg": 40, "mag": 100, "rl": 40, "pc": 1}),
    155: ("이지스", "Aegis", {"res": 2, "abs": 4}),
    156: ("무한 병기고", "Infinite Armory", {"sp": [sk(1), sk(9), tool(246, 3)]}),
    157: ("유령 왕", "Ghost King", {"inv": 1, "spd": 25, "dmg": 10}),
    158: ("광전사의 피", "Berserker Blood", {"dmg": 100, "hp": -10}),
    159: ("수호천사", "Guardian Angel", {"sp": [sk(4), sk(5)], "hp": 6}),
    160: ("포식자", "Apex", {"dmg": 40, "spe": 2, "nv": 1}),
    161: ("신기루", "Mirage", {"sp": [sk(15), sk(16), sk(65)]}),
    162: ("불멸의 불사조", "Eternal Phoenix", {"reg": 2, "hp": 12, "abs": 2}),
    163: ("탄두 장인", "Warhead Master", {"pc": 1, "dmg": 10, "stn": 10, "bom": 15, "gst": 25, "spl": 1, "sav": 15, "rl": 10}),
    164: ("무기 수집가", "Collector", {"sp": [w("primary"), w("pistol"), w("melee")]}),
    165: ("포화", "Barrage", {"sp": [sk(26)]}),
}
from passives import PASSIVES  # noqa: E402  (2026-12-15: 무작위 능력 모드 start passives, augments 166..265)
SPEC.update(PASSIVES)
assert sorted(SPEC) == list(range(1, 296))
STATS = ["hp", "spd", "jmp", "grav", "scl", "dmg", "mag", "rl", "pc", "res", "reg", "spe", "nv", "inv", "glow", "fire",
         "kb", "feather", "sneak", "refl", "vmp", "trc", "shk", "stn", "bom", "gst", "spl", "sav", "rage", "frenzy",
         "focus", "gamble", "bandage", "totem", "adapt", "pact", "ghost", "hawk", "goggles", "arm", "abs", "kh", "ks",
         "ka", "kf", "kab", "coupon", "clover", "skup",
         # passives (2026-12-15): endless magazine, damage / max health growing with kills (+ their kill counters)
         "inf", "kdmg", "khp", "kdc", "khc"]
for _i, (_k, _e, _s) in SPEC.items():
    for _key in _s:
        assert _key in STATS or _key in ("sp", "meta"), (_i, _key)
    for _t in (_k, _e):
        assert not any(c in _t for c in "'\"\\"), _i


def tier_of(i):
    for n, (lo, hi, *_r) in enumerate(TIERS):
        if lo <= i <= hi:
            return n


def pct(v):
    return f"+{v}%" if v > 0 else f"-{-v}%"


def describe(spec):
    """(ko, en) description from the effect values."""
    ko, en = [], []

    def a(k, e):
        ko.append(k)
        en.append(e)
    s = spec
    if "hp" in s:
        v = s["hp"]
        a(f"최대 체력 {'+' if v > 0 else '-'}{abs(v)} (하트 {abs(v) / 2:g}칸)", f"max health {'+' if v > 0 else '-'}{abs(v)}")
    if "dmg" in s:
        a(f"모든 피해 {pct(s['dmg'])}", f"all damage {pct(s['dmg'])}")
    if "spd" in s:
        a(f"이동 속도 {pct(s['spd'])}", f"move speed {pct(s['spd'])}")
    if "jmp" in s:
        a("점프 불가" if s["jmp"] <= -100 else f"점프 높이 {pct(s['jmp'])}", "no jumping" if s["jmp"] <= -100 else f"jump height {pct(s['jmp'])}")
    if "grav" in s:
        a(f"중력 {pct(s['grav'])} (더 높이, 더 멀리 점프)", f"gravity {pct(s['grav'])}")
    if "scl" in s:
        a(f"몸 크기 {pct(s['scl'])}" + (" (맞히기 어려움)" if s["scl"] < 0 else ""), f"body size {pct(s['scl'])}")
    if "mag" in s:
        a(f"모든 총 탄창 {pct(s['mag'])}", f"magazines {pct(s['mag'])}")
    if "rl" in s:
        if s["rl"] > 0:
            a(f"재장전·연사 {s['rl']}% 빠름", f"reload and fire rate {s['rl']}% faster")
        else:                                    # 2026-12-18 (user approved C3): was "-15% 빠름"
            a(f"재장전·연사 {-s['rl']}% 느림", f"reload and fire rate {-s['rl']}% slower")
    if "pc" in s:
        a(f"총알이 적을 {s['pc']}명 더 뚫음", f"bullets pierce {s['pc']} more")
    if "res" in s:
        a(f"받는 피해 -{20 * s['res']}% (저항 {ROMAN[s['res'] - 1]})", f"damage taken -{20 * s['res']}%")
    if "reg" in s:
        a(f"계속 재생 {ROMAN[s['reg'] - 1]}", f"regeneration {ROMAN[s['reg'] - 1]} all game")
    if "spe" in s:
        a(f"계속 신속 {ROMAN[s['spe'] - 1]}", f"speed {ROMAN[s['spe'] - 1]} all game")
    if "nv" in s:
        a("야간 투시", "night vision")
    if "inv" in s:
        a("계속 투명 (들고 있는 무기는 보임)", "always invisible (held items show)")
    if "fire" in s:
        a("화염 저항", "fire resistance")
    if "kb" in s:
        a("넉백·폭발 넉백을 받지 않음", "no knockback, no explosion knockback")
    if "feather" in s:
        a("낙하 피해 없음 · 한 칸 높이를 걸어서 오름", "no fall damage · step up one block")
    if "sneak" in s:
        a(f"웅크린 채 이동 속도 {pct(s['sneak'])}", f"sneaking speed {pct(s['sneak'])}")
    if "refl" in s:
        a(f"받은 피해의 {s['refl']}%를 상대에게 돌려줌", f"returns {s['refl']}% of damage taken")
    if "vmp" in s:
        a(f"적을 맞히면 체력 2칸 회복 ({'1' if s['vmp'] >= 3 else '3'}초에 한 번)", f"hits heal 2 hearts (once per {'1' if s['vmp'] >= 3 else '3'} s)")
    if "trc" in s:
        a("맞힌 적이 3초 동안 발광 (벽 너머로 보임)", "hit enemies glow for 3 s")
    if "shk" in s:
        a("맞힌 적이 1초 동안 크게 느려짐 (3초에 한 번)", "hits slow the enemy a lot for 1 s (once per 3 s)")
    if "stn" in s:
        a(f"맞힌 적이 잠시 기절할 확률 {s['stn']}%", f"{s['stn']}% chance to stun")
    if "bom" in s:
        a(f"맞힌 자리에서 작은 폭발이 날 확률 {s['bom']}% (주변 피해 3)", f"{s['bom']}% chance of a small blast (3 damage around)")
    if "gst" in s:
        a(f"맞힌 적을 밀쳐낼 확률 {s['gst']}%", f"{s['gst']}% chance to push the enemy back")
    if "spl" in s:
        a("맞힌 적 근처(4칸)의 적 2명도 피해의 40%를 받음", "2 enemies near the target take 40% too")
    if "sav" in s:
        a(f"탄을 쓰지 않을 확률 {s['sav']}%", f"{s['sav']}% chance to save the round")
    if "rage" in s:
        a("체력이 5칸 이하일 때 피해 +35%", "damage +35% at 5 hearts or less")
    if "frenzy" in s:
        a("체력이 낮을수록 강해짐: 5칸 이하 피해 +50% · 2칸 이하 +100%", "damage +50% at 5 hearts or less, +100% at 2")
    if "focus" in s:
        a("웅크린 동안 피해 +40% · 대신 서 있으면 -10%", "damage +40% while sneaking, -10% standing")
    if "gamble" in s:
        a("부활할 때마다 동전 던지기: 피해 +50% 또는 -20%", "coin flip at every spawn: damage +50% or -20%")
    if "bandage" in s:
        a("목숨마다 1번, 체력이 3칸 이하가 되면 바로 2칸 회복 + 재생 5초", "once per life at 3 hearts: heal 2 hearts + 5 s regeneration")
    if "totem" in s:
        a("목숨마다 1번, 체력이 2칸 이하가 되면 3초 무적 + 체력 4칸 회복", "once per life at 2 hearts: 3 s invulnerable + heal 4 hearts")
    if "adapt" in s:
        a("피해를 받으면 3초 동안 저항 I", "resistance I for 3 s when hurt")
    if "pact" in s:
        a("대신 1초마다 체력 1 감소 (2칸 아래로는 안 내려감)", "but lose 1 health per second (not below 2 hearts)")
    if "ghost" in s:
        a("웅크린 동안 투명", "invisible while sneaking")
    if "hawk" in s:
        a("48칸 안의 적이 계속 발광 (벽 너머로 보임)", "enemies within 48 blocks glow")
    if "goggles" in s:
        a("실명·어둠 효과에 걸리지 않음", "immune to blindness and darkness")
    if "arm" in s:
        a(f"방탄복 +{s['arm']}등급 (고를 때와 부활할 때 착용)", f"body armor +{s['arm']} tier")
    if "abs" in s:
        a(f"부활할 때마다 흡수 체력 {s['abs']}칸", f"{s['abs']} absorption hearts at every spawn")
    if "kh" in s:
        a("처치하면 체력 2칸 회복", "kills heal 2 hearts")
    if "ks" in s:
        a(f"처치하면 {s['ks']}초 동안 신속 II", f"kills give speed II for {s['ks']} s")
    if "ka" in s:
        a("처치하면 들고 있는 총의 탄창이 가득 참", "kills refill the held gun's magazine")
    if "kf" in s:
        a("처치할 때마다 파편 수류탄 1개", "a frag grenade for every kill")
    if "kab" in s:
        a("처치하면 흡수 체력 2칸 (10초)", "kills give 2 absorption hearts (10 s)")
    if "coupon" in s:
        a("앞으로 증강을 고를 때마다 모두 새로 고침을 1번 쓸 수 있음", "one refresh-all whenever you pick an augment")
    if "clover" in s:
        a("앞으로 실버 증강이 나오지 않음", "no more silver augments")
    if "inf" in s:
        a("탄창이 0.5초마다 가득 참 (무한 탄창)", "magazines refill twice a second (endless magazine)")
    if "kdmg" in s:
        a(f"처치할 때마다 모든 피해 +{s['kdmg']}% (10번까지, 이번 게임 동안)", f"every kill: all damage +{s['kdmg']}% (up to 10 kills)")
    if "khp" in s:
        a(f"처치할 때마다 최대 체력 +{s['khp']} (10번까지, 이번 게임 동안)", f"every kill: max health +{s['khp']} (up to 10 kills)")
    if "skup" in s:
        a(f"부활할 때마다 스킬 횟수 +{s['skup']} (최대치까지)", f"+{s['skup']} skill charges at every spawn")
    if "glow" in s:
        a("대신 항상 발광 (벽 너머로 보임)", "but you always glow")
    if "meta" in s:
        m = s["meta"]
        a({"jackpot": "50% 확률로 무작위 골드 증강 1개 · 실패하면 최대 체력 +4",
           "chest": "고르는 즉시 무작위 실버 증강 2개를 함께 얻음",
           "extra": "다이아몬드 증강 3개 중 1개를 바로 하나 더 고름",
           "dice": "가진 증강을 모두 같은 등급의 다른 증강으로 바꿈 (이 카드는 사라짐)"}[m],
          {"jackpot": "50%: a random gold augment · else max health +4", "chest": "also get 2 random silver augments",
           "extra": "pick one more diamond augment right away",
           "dice": "turns every augment you have into another of the same tier"}[m])
    if "sp" in s:
        ks, es = [], []
        for x in s["sp"]:
            if x[0] == "tool":
                ks.append(f"{TOOL_KO[x[1]]} {x[2]}개")
                es.append(f"{x[2]} {TOOL_EN[x[1]]}")
            elif x[0] == "sk":
                ks.append(f"스킬 카드 {SK[x[1]][2]}")
                es.append(f"skill card {SK[x[1]][3]}")
            elif x[0] == "w":
                ks.append(f"무작위 {WG_KO[x[1]]} 1자루 ({AUG_SPEC_PCT}% 특수 무기)")
                es.append(f"a random {WG_EN[x[1]]} ({AUG_SPEC_PCT}% a special weapon)")
            elif x[0] == "sup":
                ks.append("구급 상자 2개")
                es.append("2 medkits")
            elif x[0] == "tmp":
                ks.append(f"{x[2]}초 {EFF_KO[x[1]]} {ROMAN[x[3]]}")
                es.append(f"{EFF_EN[x[1]]} {ROMAN[x[3]]} for {x[2]} s")
        a("고를 때와 부활할 때마다: " + " · ".join(ks), "when picked and at every spawn: " + ", ".join(es))
    return " · ".join(ko), " · ".join(en)


# objectives (created by dp_core's load, which reads dp_core.OBJECTIVES)
dp_core.OBJECTIVES += [(f"t.ag{i}", "dummy") for i in SPEC]
dp_core.OBJECTIVES += [(f"t.ax{k}", "dummy") for k in STATS]
dp_core.OBJECTIVES += [(o, "dummy") for o in ("t.axdmt", "t.axgbv", "t.axpend", "t.axc1", "t.axc2", "t.axc3",
                                              "t.axtr", "t.axrr", "t.axfree", "t.axvcd", "t.axscd", "t.axbu",
                                              "t.axtu", "t.axcn")]
dp_core.OBJECTIVES += [("t.axdt", "minecraft.custom:minecraft.damage_taken")]


def card_item(p):
    from dp_items import sup_item
    name = T(p, "ag.card", "✨ 증강 카드", "✨ Augment card", italic=False, color="light_purple", bold=True)
    lore = [T(p, "ag.card_l1", "우클릭: 증강 3개 중 1개를 고름", "Right-click: pick 1 of 3 augments", italic=False, color="gray"),
            T(p, "ag.card_l2", "고를 때 카드 1장을 씀 · 창을 닫으면 다시 우클릭해서 열기", "One card is used when you pick · reopen with right-click",
              italic=False, color="dark_gray"),
            T(p, "ag.card_l3", "웅크리고 우클릭: 내 증강 보기", "Sneak + right-click: my augments", italic=False, color="dark_gray")]
    return sup_item(p, CARD_ID, "amethyst_shard", name, lore, 16, ",agc:1b", ",minecraft:enchantment_glint_override=true")


AUG_SPEC_PCT = 10            # 2026-12-24: % of augment weapons that are special weapons


def build(p):
    from dp_items import card_item as skill_card
    from dp_core import item_components
    card = card_item(p)
    p.fn("aug/card_give", f"give @s {card}")
    # give back the cards counted before a kit (t.axcn); clear 0 counts them first
    p.fn("aug/card_back", f"""
execute store result score #n t.tmp run clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{CARD_ID}}}] 0
scoreboard players operation @s t.axcn -= #n t.tmp
execute if score @s t.axcn matches 1.. store result storage tinp:tmp acb.n int 1 run scoreboard players get @s t.axcn
execute if score @s t.axcn matches 1.. run function tinp:aug/card_back_m with storage tinp:tmp acb
scoreboard players set @s t.axcn 0
""")
    p.fn("aug/card_back_m", f"$give @s {card} $(n)")
    # names / descriptions (lang keys tinp.ag.<i>, tinp.agd.<i>) and the storage the dialog reads
    rows = ['{a:"",d:""}']
    for i, (ko, en, s) in SPEC.items():
        dko, den = describe(s)
        assert not any(c in dko for c in "'\"\\"), i
        p.t(f"ag.{i}", ko, en)
        p.t(f"agd.{i}", dko, den)
        rows.append(f'{{a:"{ko}",d:"{dko}"}}')
    p.fn("aug/load", "scoreboard players set #40 t.c 40\ndata modify storage tinp:aug n set value [" + ",".join(rows) + "]")
    for n, (lo, hi, ko, en, col) in enumerate(TIERS):
        p.t(f"ag.t{n + 1}", ko, en)

    # ---------------------------------------------------------------- grant / remove one augment
    for i, (ko, en, s) in SPEC.items():
        add, rem = [], []
        for k, v in s.items():
            if k in ("sp", "meta"):
                continue
            # add / remove take 0.. only: a negative value swaps them
            op_a, op_r = ("add", "remove") if v >= 0 else ("remove", "add")
            add.append(f"scoreboard players {op_a} @s t.ax{k} {abs(v)}")
            rem.append(f"scoreboard players {op_r} @s t.ax{k} {abs(v)}")
        name = {"translate": f"tinp.ag.{i}", "fallback": ko, "color": TIERS[tier_of(i)][4], "bold": True}
        meta = s.get("meta")
        tail = []
        if meta == "jackpot":
            tail.append("function tinp:aug/jackpot")
        elif meta == "chest":
            tail += ["function tinp:aug/grant_rand {lo:1,hi:50}", "function tinp:aug/grant_rand {lo:1,hi:50}"]
        elif meta == "dice":
            tail.append("function tinp:aug/dice")
        elif meta == "extra":
            tail.append("scoreboard players set #agx t.tmp 1")
        p.fn(f"aug/a{i}", "\n".join(
            ["tag @s add t.ag", f"scoreboard players add @s t.ag{i} 1"] + add +
            ["function tinp:aug/apply"] +
            ([f"function tinp:aug/sp{i}"] if "sp" in s else []) +
            (["function tinp:aug/armor"] if "arm" in s else []) +
            (["function tinp:aug/abs"] if "abs" in s else []) +
            [f'tellraw @s [{comp(T(p, "ag.got", "✨ 증강: ", "✨ Augment: ", color="light_purple"))},{comp(name)},{{"text":" · ","color":"dark_gray"}},{{"translate":"tinp.agd.{i}","fallback":"{describe(s)[0]}","color":"gray"}}]'] +
            tail))
        p.fn(f"aug/r{i}", "\n".join([f"scoreboard players set @s t.ag{i} 0"] + rem))
        if "sp" in s:
            lines = []
            for x in s["sp"]:
                if x[0] == "tool":
                    lines += [f"function tinp:give/t{x[1]}"] * x[2]
                elif x[0] == "sk":
                    # 2026-12-16 (user report): a skill from an augment works in modes without skills (증강 모드 데스매치 ·
                    # 증강 모드 결투전, #skon 0): t.skaug lets this player use skills, cleared by aug/reset (new game)
                    lines.append("tag @s add t.skaug")
                    lines.append(f"give @s {skill_card(p, SK[x[1]])}")
                elif x[0] == "w":
                    lines.append(f"function tinp:aug/w_{x[1]}")
                elif x[0] == "sup":
                    lines.append(f"function tinp:give/s{x[1]}")
                elif x[0] == "tmp":
                    lines.append(f"effect give @s minecraft:{x[1]} {x[2]} {x[3]} true")
            p.fn(f"aug/sp{i}", "\n".join(lines))
    # random weapons given in addition (not replacing the hotbar slot)
    used = {x[1] for _k, _e, s in SPEC.values() for x in s.get("sp", []) if x[0] == "w"}
    gw = set()
    for g in sorted(used):
        ids = [wp.id for wp in WEAPONS if wp.cls in WG[g]]
        gw.update(ids)
        # 2026-12-24 (user request "증강 무기로도 나올 수 있게 해줘 (특수 무기 12종)"): AUG_SPEC_PCT % of the
        # weapons an augment hands out are one of the special weapons (weapons.SPEC_RANGE)
        p.fn(f"aug/w_{g}", "\n".join([f"execute store result score #r t.tmp run random value 1..100",
                                      f"execute if score #r t.tmp matches ..{AUG_SPEC_PCT} run return run function tinp:aug/w_spec",
                                      f"execute store result score #r t.tmp run random value 0..{len(ids) - 1}"] +
                                     [f"execute if score #r t.tmp matches {j} run function tinp:aug/gw{wid}" for j, wid in enumerate(ids)]))
    from weapons import SPEC_IDS
    p.fn("aug/w_spec", "\n".join([f"execute store result score #r t.tmp run random value 0..{len(SPEC_IDS) - 1}"] +
                                  [f"execute if score #r t.tmp matches {j} run function tinp:aug/gw{wid}" for j, wid in enumerate(SPEC_IDS)] +
                                  ["title @s actionbar {\"text\":\"★ 특수 무기!\",\"color\":\"gold\",\"bold\":true}"]))
    gw.update(SPEC_IDS)
    for wid in sorted(gw):
        wp = BY_ID[wid]
        ammo = f"\nscoreboard players set @s t.a{wid} {wp.mag}\nscoreboard players set @s t.r{wid} {wp.res}" if wp.mag else ""
        p.fn(f"aug/gw{wid}", f"give @s minecraft:carrot_on_a_stick[{item_components(p, wp)}]{ammo}")

    # ---------------------------------------------------------------- apply (attributes + lasting effects)
    p.fn("aug/apply", """
function tinp:aug/attr
function tinp:aug/eff
""")
    # attribute, augment stat, operation, scale, storage key
    attrs = [("max_health", "hp", "add_value", 1, "hp"), ("movement_speed", "spd", "add_multiplied_base", 0.01, "spd"),
             ("jump_strength", "jmp", "add_multiplied_base", 0.01, "jmp"), ("gravity", "grav", "add_multiplied_base", 0.01, "grav"),
             ("scale", "scl", "add_multiplied_base", 0.01, "scl"), ("sneaking_speed", "sneak", "add_multiplied_base", 0.01, "sneak"),
             ("knockback_resistance", "kb", "add_value", 1, "kb"), ("explosion_knockback_resistance", "kb", "add_value", 1, "kb"),
             ("step_height", "feather", "add_value", 0.5, "ft_s"), ("fall_damage_multiplier", "feather", "add_multiplied_base", -1, "ft_f")]
    clamps = {"hp": (-12, 60), "spd": (-60, 100), "jmp": (-100, 100), "grav": (-60, 60), "scl": (-40, 50),
              "sneak": (0, 200), "kb": (0, 1), "feather": (0, 1)}
    lines = []
    for k, (lo, hi) in clamps.items():
        lines += [f"scoreboard players operation #v t.tmp = @s t.ax{k}",
                  f"execute if score #v t.tmp matches ..{lo - 1} run scoreboard players set #v t.tmp {lo}",
                  f"execute if score #v t.tmp matches {hi + 1}.. run scoreboard players set #v t.tmp {hi}"]
        for a, kk, op, sc, skey in attrs:
            if kk == k and f"aa.{skey} " not in "".join(lines):
                lines.append(f"execute store result storage tinp:tmp aa.{skey} double {sc} run scoreboard players get #v t.tmp")
    lines.append("function tinp:aug/attr_m with storage tinp:tmp aa")
    p.fn("aug/attr", "\n".join(lines))
    p.fn("aug/attr_m", "\n".join(
        [f"attribute @s minecraft:{a} modifier remove tinp:ag_{a}" for a, k, op, sc, sk_ in attrs] +
        [f"$attribute @s minecraft:{a} modifier add tinp:ag_{a} $({sk_}) {op}" for a, k, op, sc, sk_ in attrs]))
    p.fn("aug/attr_off", "\n".join(f"attribute @s minecraft:{a} modifier remove tinp:ag_{a}" for a, k, op, sc, sk_ in attrs))
    p.fn("aug/eff", """
execute if score @s t.axreg matches 1 run effect give @s minecraft:regeneration infinite 0 true
execute if score @s t.axreg matches 2 run effect give @s minecraft:regeneration infinite 1 true
execute if score @s t.axreg matches 3.. run effect give @s minecraft:regeneration infinite 2 true
execute if score @s t.axspe matches 1 run effect give @s minecraft:speed infinite 0 true
execute if score @s t.axspe matches 2.. run effect give @s minecraft:speed infinite 1 true
execute if score @s t.axres matches 1 run effect give @s minecraft:resistance infinite 0 true
execute if score @s t.axres matches 2 run effect give @s minecraft:resistance infinite 1 true
execute if score @s t.axres matches 3 run effect give @s minecraft:resistance infinite 2 true
execute if score @s t.axres matches 4.. run effect give @s minecraft:resistance infinite 3 true
execute if score @s t.axnv matches 1.. run effect give @s minecraft:night_vision infinite 0 true
execute if score @s t.axinv matches 1.. run effect give @s minecraft:invisibility infinite 0 true
execute if score @s t.axglow matches 1.. run effect give @s minecraft:glowing infinite 0 true
execute if score @s t.axfire matches 1.. run effect give @s minecraft:fire_resistance infinite 0 true
""")
    p.fn("aug/abs", """
execute if score @s t.axabs matches 2..3 run effect give @s minecraft:absorption infinite 0 true
execute if score @s t.axabs matches 4..5 run effect give @s minecraft:absorption infinite 1 true
execute if score @s t.axabs matches 6..7 run effect give @s minecraft:absorption infinite 2 true
execute if score @s t.axabs matches 8.. run effect give @s minecraft:absorption infinite 3 true
""")
    # body armor: +1 -> standard vest, +2 -> high-efficiency vest + helmet, +3 or more -> heavy armor + helmet
    p.fn("aug/armor", """
execute if score @s t.axarm matches 1 run function tinp:aug/armor_m {v:2}
execute if score @s t.axarm matches 2 run function tinp:aug/armor_m {v:4}
execute if score @s t.axarm matches 3.. run function tinp:aug/armor_m {v:3}
execute if score @s t.axarm matches 2.. run function tinp:sup/auto_helm
""")
    from dp_items import VESTS
    p.fn("aug/armor_m", "\n".join(
        ["$scoreboard players set @s t.kevt $(v)"] +
        [f"execute if score @s t.kevt matches {v[0] - 186} run scoreboard players set @s t.kev {v[5]}" for v in VESTS] +
        ["function tinp:sup/vest_wear"]))

    # ---------------------------------------------------------------- spawn / death / reset
    sp_lines = [f"execute if score @s t.ag{i} matches 1.. run function tinp:aug/sp{i}" for i, (_k, _e, s) in SPEC.items() if "sp" in s]
    p.fn("aug/spawn", "\n".join([
        "scoreboard players set @s t.axbu 0",
        "scoreboard players set @s t.axtu 0",
        "scoreboard players set @s t.axgbv 0",
        "execute if score @s t.axgamble matches 1.. run function tinp:aug/gamble",
        "function tinp:aug/apply",
        "function tinp:aug/abs",
        "execute if score @s t.axarm matches 1.. run function tinp:aug/armor",
        "execute if score @s t.axskup matches 1.. run function tinp:aug/skup"] + sp_lines))
    p.fn("aug/gamble", f"""
execute store result score #r t.tmp run random value 0..1
execute if score #r t.tmp matches 0 run scoreboard players set @s t.axgbv 50
execute if score #r t.tmp matches 1 run scoreboard players set @s t.axgbv -20
execute if score #r t.tmp matches 0 run title @s actionbar {comp(T(p, "ag.gb_w", "🎲 도박사: 이번 목숨 피해 +50%", "🎲 Gambler: +50% damage this life", color="gold"))}
execute if score #r t.tmp matches 1 run title @s actionbar {comp(T(p, "ag.gb_l", "🎲 도박사: 이번 목숨 피해 -20%", "🎲 Gambler: -20% damage this life", color="red"))}
""")
    p.fn("aug/skup", """
scoreboard players operation @s t.skc += @s t.axskup
execute if score @s t.skc > @s t.skx run scoreboard players operation @s t.skc = @s t.skx
scoreboard players operation @s t.s2c += @s t.axskup
execute if score @s t.s2c > @s t.s2x run scoreboard players operation @s t.s2c = @s t.s2x
execute if score @s t.sk matches 1.. run function tinp:skill/items_all
""")
    p.fn("aug/reset", "\n".join(
        ["tag @s remove t.skaug",
         "execute unless entity @s[tag=t.ag] unless score @s t.axpend matches 1.. run return 0",
         "tag @s remove t.ag",
         "function tinp:aug/attr_off",
         "execute if score @s t.axglow matches 1.. run effect clear @s minecraft:glowing",
         "execute if score @s t.axinv matches 1.. run effect clear @s minecraft:invisibility"] +
        [f"scoreboard players set @s t.ag{i} 0" for i in SPEC] +
        [f"scoreboard players set @s t.ax{k} 0" for k in STATS] +
        ["scoreboard players set @s t.axdmt 0", "scoreboard players set @s t.axgbv 0", "scoreboard players set @s t.axpend 0",
         "scoreboard players set @s t.axfree 0"]))

    # ---------------------------------------------------------------- every tick (players with augments)
    p.fn("aug/inf", """
execute if score #t20 t.sys matches 0 run return run function tinp:range/ammo
execute if score #t20 t.sys matches 10 run function tinp:range/ammo
""")
    p.fn("aug/kgrow", f"""
scoreboard players add @s t.axdmg 0
scoreboard players add @s t.axhp 0
scoreboard players add @s t.axkdc 0
scoreboard players add @s t.axkhc 0
execute if score @s t.axkdmg matches 1.. if score @s t.axkdc matches ..9 run scoreboard players operation @s t.axdmg += @s t.axkdmg
execute if score @s t.axkdmg matches 1.. if score @s t.axkdc matches ..9 run scoreboard players add @s t.axkdc 1
execute if score @s t.axkhp matches 1.. if score @s t.axkhc matches ..9 run scoreboard players operation @s t.axhp += @s t.axkhp
execute if score @s t.axkhp matches 1.. if score @s t.axkhc matches ..9 run scoreboard players add @s t.axkhc 1
execute if score @s t.axkhp matches 1.. run function tinp:aug/apply
title @s actionbar {comp(T(p, "ag.grow", "📈 처치 보너스가 쌓였어요", "📈 Kill bonus stacked", color="light_purple"))}
""")
    p.fn("aug/tick", f"""
execute if score @s t.axinf matches 1.. run function tinp:aug/inf
scoreboard players operation @s t.axdmt = @s t.axdmg
scoreboard players operation @s t.axdmt += @s t.axgbv
execute if score @s t.axrage matches 1.. if score @s t.hp matches ..10 run scoreboard players add @s t.axdmt 35
execute if score @s t.axfrenzy matches 1.. if score @s t.hp matches ..10 run scoreboard players add @s t.axdmt 50
execute if score @s t.axfrenzy matches 1.. if score @s t.hp matches ..4 run scoreboard players add @s t.axdmt 50
execute if score @s t.axfocus matches 1.. if entity @s[tag=t.crouch] run scoreboard players add @s t.axdmt 40
execute if score @s t.axfocus matches 1.. unless entity @s[tag=t.crouch] run scoreboard players remove @s t.axdmt 10
execute if score @s t.axvcd matches 1.. run scoreboard players remove @s t.axvcd 1
execute if score @s t.axscd matches 1.. run scoreboard players remove @s t.axscd 1
execute if score @s t.axdt matches 1.. if score @s t.axadapt matches 1.. run effect give @s minecraft:resistance 3 0 true
scoreboard players set @s t.axdt 0
execute if score @s t.axghost matches 1.. if entity @s[tag=t.crouch] run effect give @s minecraft:invisibility 1 0 true
execute if score @s t.axgoggles matches 1.. run effect clear @s minecraft:blindness
execute if score @s t.axgoggles matches 1.. run effect clear @s minecraft:darkness
execute if score @s t.axbandage matches 1.. if score @s t.axbu matches 0 if score @s t.hp matches 1..6 run function tinp:aug/bandage
execute if score @s t.axtotem matches 1.. if score @s t.axtu matches 0 if score @s t.hp matches 1..4 run function tinp:aug/totem
execute if score #t20 t.sys matches 0 run function tinp:aug/second
""")
    p.fn("aug/second", """
function tinp:aug/eff
execute if score @s t.axpact matches 1.. if score @s t.hp matches 5.. run damage @s 1 minecraft:magic
execute if score @s t.axhawk matches 1.. run function tinp:aug/hawk
""")
    p.fn("aug/hawk", """
scoreboard players set #ot t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #ot t.tmp = @s t.team
execute as @a[distance=0.1..48,gamemode=!spectator] unless score @s t.team = #ot t.tmp run effect give @s minecraft:glowing 2 0 true
execute if score #ot t.tmp matches 0 run effect give @a[distance=0.1..48,gamemode=!spectator] minecraft:glowing 2 0 true
""")
    p.fn("aug/bandage", f"""
scoreboard players set @s t.axbu 1
effect give @s minecraft:instant_health 1 0 true
effect give @s minecraft:regeneration 5 1 true
title @s actionbar {comp(T(p, "ag.band", "🩹 응급 붕대!", "🩹 Bandage!", color="green", bold=True))}
""")
    p.fn("aug/totem", f"""
scoreboard players set @s t.axtu 1
scoreboard players set @s t.prot 60
effect give @s minecraft:instant_health 1 1 true
particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.3 30 normal @a
playsound minecraft:item.totem.use player @a ~ ~ ~ 0.6 1.2
title @s actionbar {comp(T(p, "ag.totem", "✦ 구사일생! 3초 무적", "✦ Close call! 3 s invulnerable", color="gold", bold=True))}
""")

    # ---------------------------------------------------------------- damage hook (dmg/apply, @s = target)
    p.fn("aug/hit", """
execute if entity @s[tag=t.shooter] run return 0
execute if entity @e[tag=t.shooter,tag=t.ag,limit=1] run function tinp:aug/hit_s
execute if entity @s[tag=t.ag] run function tinp:aug/hit_v
""")
    p.fn("aug/hit_s", """
scoreboard players operation #ad t.tmp = @e[tag=t.shooter,limit=1] t.axdmt
execute unless score #ad t.tmp matches 0 run function tinp:aug/scale
execute if score @e[tag=t.shooter,limit=1] t.axtrc matches 1.. run effect give @s minecraft:glowing 3 0 true
execute if score @e[tag=t.shooter,limit=1] t.axshk matches 1.. unless score @e[tag=t.shooter,limit=1] t.axscd matches 1.. run function tinp:aug/shock
execute store result score #r t.tmp run random value 1..100
execute if score #r t.tmp <= @e[tag=t.shooter,limit=1] t.axstn run scoreboard players set @s t.stun 10
execute store result score #r t.tmp run random value 1..100
execute if score #r t.tmp <= @e[tag=t.shooter,limit=1] t.axbom at @s run function tinp:aug/boom
execute store result score #r t.tmp run random value 1..100
execute if score #r t.tmp <= @e[tag=t.shooter,limit=1] t.axgst run function tinp:aug/gust
execute if score @e[tag=t.shooter,limit=1] t.axspl matches 1.. at @s run function tinp:aug/split
execute if score #skd t.tmp matches 0 store result score #r t.tmp run random value 1..100
execute if score #skd t.tmp matches 0 if score #r t.tmp <= @e[tag=t.shooter,limit=1] t.axsav as @e[tag=t.shooter,limit=1] run function tinp:aug/save with storage tinp:tmp cur
execute if score @e[tag=t.shooter,limit=1] t.axvmp matches 1.. as @e[tag=t.shooter,limit=1] unless score @s t.axvcd matches 1.. run function tinp:aug/vamp
""")
    # #d (0.1 HP) * (100 + #ad) / 100, at least 1
    p.fn("aug/scale", """
scoreboard players add #ad t.tmp 100
execute if score #ad t.tmp matches ..10 run scoreboard players set #ad t.tmp 10
scoreboard players operation #d t.tmp *= #ad t.tmp
scoreboard players operation #d t.tmp /= #100 t.c
execute if score #d t.tmp matches ..0 run scoreboard players set #d t.tmp 1
""")
    p.fn("aug/shock", """
effect give @s minecraft:slowness 1 4 true
scoreboard players set @e[tag=t.shooter,limit=1] t.axscd 60
particle minecraft:electric_spark ~ ~1 ~ 0.3 0.5 0.3 0.2 10 normal @a
""")
    p.fn("aug/boom", """
particle minecraft:explosion ~ ~1 ~ 0 0 0 0 1 normal @a
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.5 1.6
execute as @e[tag=t.tgt,distance=..2.5,tag=!t.shooter] run damage @s 3 tinp:skill by @e[tag=t.shooter,limit=1]
""")
    p.fn("aug/gust", """
execute at @s facing entity @e[tag=t.shooter,limit=1] feet rotated ~ 0 if block ^ ^0.2 ^-1.5 #minecraft:replaceable if block ^ ^1.2 ^-1.5 #minecraft:replaceable run tp @s ^ ^ ^-1.5
particle minecraft:gust ~ ~1 ~ 0 0 0 0 1 normal @a
""")
    p.fn("aug/split", """
scoreboard players operation #sd t.tmp = #d t.tmp
scoreboard players operation #sd t.tmp *= #40 t.c
scoreboard players operation #sd t.tmp /= #100 t.c
execute if score #sd t.tmp matches ..0 run return 0
execute store result storage tinp:tmp as.a float 0.1 run scoreboard players get #sd t.tmp
tag @s add t.asv
execute as @e[tag=t.tgt,tag=!t.asv,tag=!t.shooter,distance=..4,sort=nearest,limit=2] run function tinp:aug/split_m with storage tinp:tmp as
tag @s remove t.asv
""")
    p.fn("aug/split_m", """
$damage @s $(a) tinp:skill by @e[tag=t.shooter,limit=1]
particle minecraft:crit ~ ~1 ~ 0.2 0.3 0.2 0.1 6 normal @a
""")
    p.fn("aug/save", "$scoreboard players add @s t.a$(id) 1")
    p.fn("aug/vamp", """
effect give @s minecraft:instant_health 1 0 true
scoreboard players set @s t.axvcd 60
execute if score @s t.axvmp matches 3.. run scoreboard players set @s t.axvcd 20
""")
    # target with augments: return part of the damage to the shooter
    p.fn("aug/hit_v", """
execute unless score @s t.axrefl matches 1.. run return 0
execute unless entity @e[tag=t.shooter,limit=1] run return 0
scoreboard players operation #rd t.tmp = #d t.tmp
scoreboard players operation #rd t.tmp *= @s t.axrefl
scoreboard players operation #rd t.tmp /= #100 t.c
execute if score #rd t.tmp matches ..0 run return 0
execute store result storage tinp:tmp ar.a float 0.1 run scoreboard players get #rd t.tmp
function tinp:aug/refl_m with storage tinp:tmp ar
""")
    p.fn("aug/refl_m", "$damage @e[tag=t.shooter,limit=1] $(a) tinp:skill by @s")

    # ---------------------------------------------------------------- weapon stats (after up/apply, cur = stats)
    p.fn("aug/wstat", """
execute if score @s t.axmag matches 1.. run function tinp:aug/w_mag
execute if score @s t.axrl matches 1.. run function tinp:aug/w_rl
execute if score @s t.axpc matches 1.. run function tinp:aug/w_pc
""")
    p.fn("aug/w_mag", """
scoreboard players operation #v t.tmp = @s t.axmag
execute if score #v t.tmp matches 201.. run scoreboard players set #v t.tmp 200
scoreboard players add #v t.tmp 100
data modify storage tinp:tmp aw set value {f:"mag",lv:1}
execute store result storage tinp:tmp aw.m int 1 run scoreboard players get #v t.tmp
function tinp:up/scale with storage tinp:tmp aw
""")
    p.fn("aug/w_rl", """
scoreboard players set #v t.tmp 100
scoreboard players operation #v t.tmp -= @s t.axrl
execute if score #v t.tmp matches ..39 run scoreboard players set #v t.tmp 40
data modify storage tinp:tmp aw set value {f:"rl",lv:1}
execute store result storage tinp:tmp aw.m int 1 run scoreboard players get #v t.tmp
function tinp:up/scale with storage tinp:tmp aw
data modify storage tinp:tmp aw.f set value "cd"
function tinp:up/scale with storage tinp:tmp aw
""")
    p.fn("aug/w_pc", """
execute store result score #v t.tmp run data get storage tinp:tmp cur.pc
execute if score #v t.tmp matches ..0 run scoreboard players set #v t.tmp 1
scoreboard players operation #v t.tmp += @s t.axpc
execute store result storage tinp:tmp cur.pc int 1 run scoreboard players get #v t.tmp
""")

    # ---------------------------------------------------------------- kills (player/kill, @s = killer)
    p.fn("aug/onkill", f"""
execute if score #augkill t.sys matches 1 run function tinp:aug/card_kill
# 2026-12-24 night: 회수 perk (attach.py) refunds part of a magazine on a kill
execute if score @s t.q5 matches 15 run function tinp:att/pk_scav
execute unless entity @s[tag=t.ag] run return 0
execute if score @s t.axkh matches 1.. run effect give @s minecraft:instant_health 1 0 true
execute if score @s t.axks matches 1.. run effect give @s minecraft:speed 3 1 true
execute if score @s t.axkab matches 1.. run effect give @s minecraft:absorption 10 0 true
execute if score @s t.axkf matches 1.. run function tinp:give/t246
execute if score @s t.axkdmg matches 1.. run function tinp:aug/kgrow
execute unless score @s t.axkdmg matches 1.. if score @s t.axkhp matches 1.. run function tinp:aug/kgrow
execute if score @s t.axka matches 1.. if score @s t.held matches 1..119 run function tinp:aug/ka
execute if score @s t.axka matches 1.. if score @s t.held matches 252..349 run function tinp:aug/ka
execute if score @s t.axka matches 1.. if score @s t.held matches 410..421 run function tinp:aug/ka
""")
    p.fn("aug/card_kill", f"""
function tinp:aug/card_give
title @s actionbar {comp(T(p, "ag.kill_card", "✨ 처치! 증강 카드 +1 (우클릭해서 고르기)", "✨ Kill! +1 augment card (right-click it)", color="light_purple"))}
""")
    p.fn("aug/ka", """
execute store result storage tinp:tmp ak.id int 1 run scoreboard players get @s t.held
function tinp:aug/ka_m with storage tinp:tmp ak
""")
    p.fn("aug/ka_m", "$execute store result score @s t.a$(id) run data get storage tinp:db w[$(id)].mag")

    # ---------------------------------------------------------------- the card: offer 3, pick 1
    # tier: silver 50% / gold 33% / diamond 14% / emerald 3% (lucky clover: no silver)
    p.fn("aug/card_use", f"""
execute if entity @s[tag=t.crouch] run return run function tinp:aug/mine
execute if score @s t.axpend matches 1.. run return run function tinp:aug/show
scoreboard players set @s t.axfree 0
scoreboard players set @s t.axrr 0
function tinp:aug/offer
""")
    p.fn("aug/offer", """
execute store result score #r t.tmp run random value 1..100
scoreboard players set @s t.axtr 1
execute if score #r t.tmp matches 51..83 run scoreboard players set @s t.axtr 2
execute if score #r t.tmp matches 84..97 run scoreboard players set @s t.axtr 3
execute if score #r t.tmp matches 98.. run scoreboard players set @s t.axtr 4
execute if score @s t.axclover matches 1.. if score @s t.axtr matches 1 run scoreboard players set @s t.axtr 2
function tinp:aug/roll3
""")
    p.fn("aug/roll3", "\n".join(
        [f"execute if score @s t.axtr matches {n + 1} run data modify storage tinp:tmp ar set value {{lo:{lo},hi:{hi}}}" for n, (lo, hi, *_r) in enumerate(TIERS)] +
        ["scoreboard players set @s t.axc1 0", "scoreboard players set @s t.axc2 0", "scoreboard players set @s t.axc3 0",
         "scoreboard players set #try t.tmp 0", "function tinp:aug/roll1 with storage tinp:tmp ar",
         "scoreboard players operation @s t.axc1 = #c t.tmp",
         "scoreboard players set #try t.tmp 0", "function tinp:aug/roll1 with storage tinp:tmp ar",
         "scoreboard players operation @s t.axc2 = #c t.tmp",
         "scoreboard players set #try t.tmp 0", "function tinp:aug/roll1 with storage tinp:tmp ar",
         "scoreboard players operation @s t.axc3 = #c t.tmp",
         "scoreboard players set @s t.axpend 1",
         "playsound minecraft:block.enchantment_table.use player @s ~ ~ ~ 0.8 1.2",
         "function tinp:aug/show"]))
    # one candidate: not owned, not already offered (40 tries, then anything)
    p.fn("aug/roll1", """
$execute store result score #c t.tmp run random value $(lo)..$(hi)
scoreboard players add #try t.tmp 1
execute if score #try t.tmp matches 40.. run return 0
execute if score #c t.tmp = @s t.axc1 run return run function tinp:aug/roll1 with storage tinp:tmp ar
execute if score #c t.tmp = @s t.axc2 run return run function tinp:aug/roll1 with storage tinp:tmp ar
execute store result storage tinp:tmp ac.c int 1 run scoreboard players get #c t.tmp
execute store result score #own t.tmp run function tinp:aug/own with storage tinp:tmp ac
execute if score #own t.tmp matches 1 run function tinp:aug/roll1 with storage tinp:tmp ar
""")
    p.fn("aug/own", """
$execute if score @s t.ag$(c) matches 1.. run return 1
return 0
""")
    tn = "".join(f'execute if score @s t.axtr matches {n + 1} run data modify storage tinp:tmp ao merge value {{tr:{n + 1},tn:"{ko}",tc:"{col}"}}\n'
                 for n, (lo, hi, ko, en, col) in enumerate(TIERS))
    p.fn("aug/show", tn + """execute store result storage tinp:tmp ao.c1 int 1 run scoreboard players get @s t.axc1
execute store result storage tinp:tmp ao.c2 int 1 run scoreboard players get @s t.axc2
execute store result storage tinp:tmp ao.c3 int 1 run scoreboard players get @s t.axc3
function tinp:aug/show_n with storage tinp:tmp ao
execute if score @s t.axcoupon matches 1.. if score @s t.axrr matches 0 run return run function tinp:aug/show_rr with storage tinp:tmp ao
function tinp:aug/show_m with storage tinp:tmp ao
""")
    p.fn("aug/show_n", """
$data modify storage tinp:tmp ao.a1 set from storage tinp:aug n[$(c1)].a
$data modify storage tinp:tmp ao.d1 set from storage tinp:aug n[$(c1)].d
$data modify storage tinp:tmp ao.a2 set from storage tinp:aug n[$(c2)].a
$data modify storage tinp:tmp ao.d2 set from storage tinp:aug n[$(c2)].d
$data modify storage tinp:tmp ao.a3 set from storage tinp:aug n[$(c3)].a
$data modify storage tinp:tmp ao.d3 set from storage tinp:aug n[$(c3)].d
""")
    p.t("ag.pick", "✨ 증강 선택 · %s", "✨ Choose an augment · %s")
    p.t("ag.pick_b", "3개 중 1개를 고르세요 (카드 1장 사용) · 증강은 이번 게임이 끝날 때까지 유지 · 마우스를 올리면 설명", "Pick 1 of 3 (uses one card) · augments last until the game ends · hover for details")
    p.t("ag.rr", "↻ 모두 새로 고침 (쿠폰)", "↻ Refresh all (coupon)")
    p.t("ag.close", "닫기 (다시 우클릭해서 열기)", "Close (right-click again to reopen)")

    def opt(k):
        return (f'{{label:{{translate:"tinp.ag.$(c{k})",fallback:"$(a{k})",color:"$(tc)"}},tooltip:{{translate:"tinp.agd.$(c{k})",fallback:"$(d{k})"}},'
                f'width:300,action:{{type:"minecraft:run_command",command:"/trigger t.buy set 80{k}"}}}}')
    head = ('$dialog show @s {type:"minecraft:multi_action",title:{translate:"tinp.ag.pick",fallback:"✨ 증강 선택 · %s",with:[{translate:"tinp.ag.t$(tr)",fallback:"$(tn)"}],color:"$(tc)",bold:true},'
            'body:[{type:"minecraft:plain_message",width:300,contents:{translate:"tinp.ag.pick_b",fallback:"3개 중 1개를 고르세요",color:"gray"}}],'
            'columns:1,pause:false,after_action:"close",can_close_with_escape:true,actions:[' + ",".join(opt(k) for k in (1, 2, 3)))
    tail = '],exit_action:{label:{translate:"tinp.ag.close",fallback:"닫기",color:"gray"},width:200}}'
    rr = ',{label:{translate:"tinp.ag.rr",fallback:"모두 새로 고침",color:"yellow"},width:300,action:{type:"minecraft:run_command",command:"/trigger t.buy set 804"}}'
    p.fn("aug/show_m", head + tail)
    p.fn("aug/show_rr", head + rr + tail)
    # t.buy 801..803 pick, 804 refresh (buy/act)
    p.fn("aug/act", f"""
execute unless score @s t.axpend matches 1.. run return run tellraw @s {comp(T(p, "ag.none", "지금 고를 증강이 없어요 · 증강 카드를 우클릭하세요", "Nothing to pick · right-click an augment card", color="gray"))}
execute if score #b t.tmp matches 804 run return run function tinp:aug/reroll
execute if score @s t.axfree matches 0 store result score #n t.tmp run clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{CARD_ID}}}] 0
execute if score @s t.axfree matches 0 if score #n t.tmp matches 0 run return run tellraw @s {comp(T(p, "ag.nocard", "증강 카드가 없어요", "You have no augment card", color="red"))}
execute if score @s t.axfree matches 0 run clear @s minecraft:carrot_on_a_stick[minecraft:custom_data~{{tw:{CARD_ID}}}] 1
execute if score #b t.tmp matches 801 run scoreboard players operation #c t.tmp = @s t.axc1
execute if score #b t.tmp matches 802 run scoreboard players operation #c t.tmp = @s t.axc2
execute if score #b t.tmp matches 803 run scoreboard players operation #c t.tmp = @s t.axc3
scoreboard players set @s t.axpend 0
scoreboard players set @s t.axfree 0
scoreboard players set #agx t.tmp 0
execute store result storage tinp:tmp ac.c int 1 run scoreboard players get #c t.tmp
function tinp:aug/grant with storage tinp:tmp ac
playsound minecraft:entity.player.levelup player @s ~ ~ ~ 0.7 1.4
execute if score #agx t.tmp matches 1 run function tinp:aug/extra
""")
    p.fn("aug/grant", "$function tinp:aug/a$(c)")
    p.fn("aug/reroll", f"""
execute unless score @s t.axcoupon matches 1.. run return 0
execute if score @s t.axrr matches 1.. run return 0
scoreboard players set @s t.axrr 1
scoreboard players set @s t.axc1 0
scoreboard players set @s t.axc2 0
scoreboard players set @s t.axc3 0
function tinp:aug/roll3
""")
    # extra supply: a free diamond offer right away
    p.fn("aug/extra", """
scoreboard players set @s t.axfree 1
scoreboard players set @s t.axrr 0
scoreboard players set @s t.axtr 3
function tinp:aug/roll3
""")
    # a random augment of a tier range (treasure chest, jackpot, dice)
    p.fn("aug/grant_rand", """
$data modify storage tinp:tmp ar set value {lo:$(lo),hi:$(hi)}
scoreboard players set @s t.axc1 0
scoreboard players set @s t.axc2 0
scoreboard players set #try t.tmp 0
function tinp:aug/roll1 with storage tinp:tmp ar
execute store result storage tinp:tmp ac.c int 1 run scoreboard players get #c t.tmp
function tinp:aug/grant with storage tinp:tmp ac
""")
    p.fn("aug/jackpot", """
execute store result score #r t.tmp run random value 0..1
execute if score #r t.tmp matches 0 run return run function tinp:aug/grant_rand {lo:51,hi:107}
scoreboard players add @s t.axhp 4
function tinp:aug/apply
""")
    # dice of fate: every augment held (old ones marked 3 first) becomes a random one of the same tier
    dice = ["scoreboard players set @s t.ag90 0"]
    dice += [f"execute if score @s t.ag{i} matches 1.. run scoreboard players set @s t.ag{i} 3" for i in SPEC if i != 90]
    for i in SPEC:
        if i == 90:
            continue
        lo, hi = TIERS[tier_of(i)][:2]
        dice.append(f"execute if score @s t.ag{i} matches 3 run function tinp:aug/dice1 {{i:{i},lo:{lo},hi:{hi}}}")
    p.fn("aug/dice", "\n".join(dice))
    p.fn("aug/dice1", """
$scoreboard players set @s t.ag$(i) 1
$function tinp:aug/r$(i)
$function tinp:aug/grant_rand {lo:$(lo),hi:$(hi)}
""")
    # my augments (sneak + right-click the card)
    mine = [f'tellraw @s {comp(T(p, "ag.mine", "── 내 증강 ──", "── My augments ──", color="light_purple", bold=True))}']
    for i, (ko, en, s) in SPEC.items():
        mine.append(f'execute if score @s t.ag{i} matches 1.. run tellraw @s [{{"translate":"tinp.ag.{i}","fallback":"{ko}","color":"{TIERS[tier_of(i)][4]}"}},{{"text":" · ","color":"dark_gray"}},{{"translate":"tinp.agd.{i}","fallback":"{describe(s)[0]}","color":"gray"}}]')
    p.fn("aug/mine", "\n".join(mine))

