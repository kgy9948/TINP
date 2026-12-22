"""Gun attachments (2026-12-24, attachment copy G:/TINP_PARTS; the original project is G:/TINP).

User design (approved 2026-12-20): five slots per gun - stock, muzzle, optic, (fore) grip, magazine. "None" is the gun
as it is drawn today; an attachment replaces only that part of the model.

Models
- Every eligible gun is split (models.TAG: e["_a"] = slot) into a body and one part per slot. The default parts and
  every attachment are separate model files; the item definition is a composite of the body and one select per slot
  on custom_model_data strings[slot index] ("0" = default, "1".. = attachment).
- Reload / per-shot frames (minecraft:damage 1..n, reload_anim) keep working: the body frames are the old frames
  without the slot parts, and each slot option has its own frame files with the same pose (the part follows the
  section it sits on: magazine, pump, barrel, slide ...) and the same display transform. Consecutive frames where a
  part does not change share one entry. The 26.3 `transformation` field is not used (not testable without a client).
- custom_model_data only changes when an attachment is put on, never during a reload (it would play the swap dip).

Datapack (att/*): see build(). Item custom_data: pa:1b, p0..p4 (option per slot) and bits for held-item detection
(q0..q12, read with `if items` like the weapon id bits).
"""
import copy
import hashlib
import json

import models
import reload_anim as R
from models import X, BY, G
from weapons import ALL_WEAPONS, BY_ID

SLOTS = ["stock", "muzzle", "optic", "grip", "mag", "perk"]
# 2026-12-24 (user request "부착물을 더 많이"): new options go AFTER the old ones (old items, armory codes and the
# attachment item ids 350..365 keep their meaning)
OPTS = {"stock": ["0", "light", "medium", "tactical", "heavy", "cheek"],
        "muzzle": ["0", "supp", "flash", "comp", "ext", "brake", "choke"],
        "optic": ["0", "holo", "x125", "x15", "x2", "x3", "x4", "x6", "x8", "canted", "reflex"],
        "grip": ["0", "small", "medium", "large", "light", "angled", "stubby", "bipod", "laser", "tlight"],
        "mag": ["0", "heavy", "quick", "drum", "ext", "ap", "hp", "tracer"],
        # 2026-12-24 (user request: IRONSIGHT-style gun perks; any perk = slower reload, never together with a magazine
        # attachment nor the 무기 강화 magazine upgrade)
        "perk": ["0", "fire", "gale", "pierce", "chain", "multi", "inf",
                 # 2026-12-24 night (user request "총기 퍼크도 더 많이"): 13 more, after the first six
                 "armor", "blast", "frost", "venom", "leech", "exec", "shock", "spin", "scav", "mom", "prec", "knock", "steady"]}
OLD_COUNT = {"stock": 3, "muzzle": 5, "optic": 5, "grip": 5, "mag": 3, "perk": 1}
# 2026-12-24 night: the option counts when item ids 366..391 were given out - anything after them gets ids from 392
OLD_COUNT2 = {"stock": 6, "muzzle": 7, "optic": 11, "grip": 10, "mag": 7, "perk": 7}
PERK_RL = 25                 # every perk: reload time +25%
SLOT_KO = {"stock": ("개머리판", "Stock"), "muzzle": ("총구", "Muzzle"), "optic": ("조준경", "Optic"),
           "grip": ("손잡이", "Grip"), "mag": ("탄창", "Magazine"), "perk": ("퍼크", "Perk")}
OPT_KO = {
    ("stock", "light"): ("경형 개머리판", "Light stock"), ("stock", "medium"): ("중형 개머리판", "Medium stock"),
    ("stock", "tactical"): ("전술 개머리판", "Tactical stock"), ("stock", "heavy"): ("중량 개머리판", "Heavy stock"),
    ("stock", "cheek"): ("저격 뺨받침 개머리판", "Sniper cheek-pad stock"),
    ("muzzle", "supp"): ("소음기", "Suppressor"), ("muzzle", "flash"): ("소염기", "Flash hider"),
    ("muzzle", "comp"): ("보정기", "Compensator"), ("muzzle", "ext"): ("연장 총열", "Extended barrel"),
    ("muzzle", "brake"): ("머즐 브레이크", "Muzzle brake"), ("muzzle", "choke"): ("산탄 초크", "Shotgun choke"),
    ("optic", "holo"): ("홀로그램 조준경", "Holographic sight"), ("optic", "x125"): ("1.25배 조준경", "1.25x scope"),
    ("optic", "x15"): ("1.5배 조준경", "1.5x scope"), ("optic", "x2"): ("2배 조준경", "2x scope"),
    ("optic", "x3"): ("3배 조준경", "3x scope"), ("optic", "x4"): ("4배 조준경", "4x scope"),
    ("optic", "x6"): ("6배 조준경", "6x scope"), ("optic", "x8"): ("8배 조준경", "8x scope"),
    ("optic", "canted"): ("측면 레드닷", "Canted red dot"), ("optic", "reflex"): ("리플렉스 조준경", "Reflex sight"),
    ("grip", "small"): ("소형 손잡이", "Small grip"), ("grip", "medium"): ("중형 손잡이", "Medium grip"),
    ("grip", "large"): ("대형 손잡이", "Large grip"), ("grip", "light"): ("경형 손잡이", "Light grip"),
    ("grip", "angled"): ("앵글 손잡이", "Angled grip"), ("grip", "stubby"): ("스터비 손잡이", "Stubby grip"),
    ("grip", "bipod"): ("양각대", "Bipod"), ("grip", "laser"): ("레이저 사이트", "Laser sight"),
    ("grip", "tlight"): ("전술 라이트", "Tactical light"),
    ("mag", "heavy"): ("헤비 매거진", "Heavy magazine"), ("mag", "quick"): ("퀵 리로드", "Quick reload"),
    ("mag", "drum"): ("드럼 탄창", "Drum magazine"), ("mag", "ext"): ("확장 탄창", "Extended magazine"),
    ("mag", "ap"): ("철갑탄", "Armor-piercing rounds"), ("mag", "hp"): ("할로우 포인트", "Hollow Point"),
    ("perk", "fire"): ("화염 퍼크", "Fire perk"), ("perk", "gale"): ("질풍 퍼크", "Gale perk"),
    ("perk", "pierce"): ("관통 퍼크", "Pierce perk"), ("perk", "chain"): ("연쇄 퍼크", "Chain perk"),
    ("perk", "multi"): ("다중 퍼크", "Multi perk"), ("perk", "inf"): ("무한 퍼크", "Infinite perk"),
    ("mag", "tracer"): ("예광탄", "Tracer rounds"),
    ("perk", "armor"): ("파갑 퍼크", "Armor-break perk"), ("perk", "blast"): ("폭파 퍼크", "Blast perk"),
    ("perk", "frost"): ("냉기 퍼크", "Frost perk"), ("perk", "venom"): ("독 퍼크", "Venom perk"),
    ("perk", "leech"): ("흡혈 퍼크", "Leech perk"), ("perk", "exec"): ("처형 퍼크", "Executioner perk"),
    ("perk", "shock"): ("기절 퍼크", "Stun perk"), ("perk", "spin"): ("가속 퍼크", "Spin-up perk"),
    ("perk", "scav"): ("회수 퍼크", "Scavenger perk"), ("perk", "mom"): ("연속 퍼크", "Momentum perk"),
    ("perk", "prec"): ("정밀 퍼크", "Precision perk"), ("perk", "knock"): ("넉백 퍼크", "Knockback perk"),
    ("perk", "steady"): ("안정 퍼크", "Steady perk"),
}
# effect text (lore / menu tooltip)
OPT_FX = {
    ("stock", "light"): ("반동 −10% · 이동 +5%", "Recoil −10% · move +5%"),
    ("stock", "medium"): ("반동 −25% · 이동 −5%", "Recoil −25% · move −5%"),
    ("stock", "tactical"): ("반동 −15%", "Recoil −15%"),
    ("stock", "heavy"): ("반동 −35% · 이동 −10%", "Recoil −35% · move −10%"),
    ("stock", "cheek"): ("조준 퍼짐 −20% · 위 반동 −10% · 이동 −3%", "Aimed spread −20% · vertical recoil −10% · move −3%"),
    ("muzzle", "supp"): ("총소리 작게 · 사거리 −10%", "Quieter shots · range −10%"),
    ("muzzle", "flash"): ("총구 불꽃 없음 · 반동 −5%", "No muzzle flash · recoil −5%"),
    ("muzzle", "comp"): ("좌우 반동 −30%", "Side recoil −30%"),
    ("muzzle", "ext"): ("사거리 +25% · 퍼짐 −15% · 조준 중 이동 −5%", "Range +25% · spread −15% · aimed move −5%"),
    ("muzzle", "brake"): ("위 반동 −20% · 좌우 반동 −10% · 허리 퍼짐 +10%", "Vertical recoil −20% · side −10% · hip spread +10%"),
    ("muzzle", "choke"): ("산탄 퍼짐 −30% · 사거리 +15% · 위 반동 +10%", "Pellet spread −30% · range +15% · vertical recoil +10%"),
    ("optic", "holo"): ("1.1배 · 점 조준선", "1.1x · dot reticle"),
    ("optic", "x125"): ("1.25배", "1.25x"), ("optic", "x15"): ("1.5배", "1.5x"), ("optic", "x2"): ("2배", "2x"),
    ("optic", "x3"): ("3배 · 조준 중 이동 −3%", "3x · aimed move −3%"),
    ("optic", "x4"): ("4배 · 조준 중 이동 −5% · 허리 퍼짐 +5%", "4x · aimed move −5% · hip spread +5%"),
    ("optic", "x6"): ("6배 · 조준 중 이동 −8% · 허리 퍼짐 +10%", "6x · aimed move −8% · hip spread +10%"),
    ("optic", "x8"): ("8배 · 조준 중 이동 −10% · 허리 퍼짐 +15%", "8x · aimed move −10% · hip spread +15%"),
    ("optic", "canted"): ("1.35배 레드닷 · 조준 퍼짐 −5%", "1.35x red dot · aimed spread −5%"),
    ("optic", "reflex"): ("1.15배 · 넓은 시야 · 허리 퍼짐 −5%", "1.15x · wide view · hip spread −5%"),
    ("grip", "small"): ("위 반동 −10%", "Vertical recoil −10%"),
    ("grip", "medium"): ("위 반동 −20% · 퍼짐 −10%", "Vertical recoil −20% · spread −10%"),
    ("grip", "large"): ("반동 −30% · 이동 −5%", "Recoil −30% · move −5%"),
    ("grip", "light"): ("허리 사격 퍼짐 −15% · 이동 +3%", "Hip-fire spread −15% · move +3%"),
    ("grip", "angled"): ("좌우 반동 −20% · 위 반동 +5% · 이동 +2%", "Side recoil −20% · vertical +5% · move +2%"),
    ("grip", "stubby"): ("위 반동 −8% · 이동 +2%", "Vertical recoil −8% · move +2%"),
    ("grip", "bipod"): ("조준 퍼짐 −35% · 위 반동 −15% · 이동 −10%", "Aimed spread −35% · vertical recoil −15% · move −10%"),
    ("grip", "laser"): ("허리 사격 퍼짐 −25% · 조준 퍼짐 +5%", "Hip-fire spread −25% · aimed spread +5%"),
    ("grip", "tlight"): ("허리 사격 퍼짐 −10% · 이동 +2%", "Hip-fire spread −10% · move +2%"),
    ("mag", "heavy"): ("탄창 +50% · 장전 시간 +25%", "Magazine +50% · reload time +25%"),
    ("mag", "quick"): ("장전 시간 −30%", "Reload time −30%"),
    ("mag", "drum"): ("탄창 +100% · 장전 시간 +50% · 이동 −5%", "Magazine +100% · reload time +50% · move −5%"),
    ("mag", "ext"): ("탄창 +25% · 장전 시간 +10%", "Magazine +25% · reload time +10%"),
    ("mag", "ap"): ("관통 +1 · 사거리 +10% · 탄창 −20%", "Pierce +1 · range +10% · magazine −20%"),
    ("mag", "hp"): ("피해 +12% · 사거리 −15%", "Damage +12% · range −15%"),
    ("perk", "fire"): ("맞은 적이 3초 동안 불탐 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Hits set the target on fire for 3 s · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "gale"): ("명중 때 35% 확률로 주변 적을 밀어냄 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "35% on hit: a gust pushes nearby enemies away · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "pierce"): ("관통 +2 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Pierce +2 · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "chain"): ("명중 때 5칸 안 적 3명에게 60% 전격 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "On hit, lightning jumps to 3 enemies within 5 blocks for 60% · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "multi"): ("한 발에 탄 +1 · 피해 −15% · 장전 +25% · 탄창 부착물·탄창 강화 불가", "One more bullet per shot · damage −15% · reload +25% · no magazine attachment or magazine upgrade"),
    ("mag", "tracer"): ("맞은 적이 3초 동안 빛남 · 밝은 탄 궤적(내 위치도 보임) · 탄창 −10%", "Hit enemies glow for 3 s · a bright bullet trail (shows where you are too) · magazine −10%"),
    ("perk", "armor"): ("방탄복·헬멧 감소 무시 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Ignores vest and helmet reduction · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "blast"): ("명중 지점 2.5칸 안 다른 적에게 25% 폭발 피해 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Hits explode: 25% to other enemies within 2.5 blocks · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "frost"): ("맞은 적 2초 구속 · 같은 적 4번째 명중마다 2초 빙결 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Hits slow for 2 s · every 4th hit on the same enemy freezes it for 2 s · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "venom"): ("맞은 적 3초 동안 독 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Hits poison the target for 3 s · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "leech"): ("준 피해의 15%만큼 회복 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Heals you for 15% of the damage dealt · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "exec"): ("체력 30% 아래인 적에게 피해 +40% · 장전 +25% · 탄창 부착물·탄창 강화 불가", "+40% damage to enemies under 30% health · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "shock"): ("명중 때 15% 확률로 0.5초 기절 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "15% on hit: stuns for 0.5 s · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "spin"): ("계속 쏘면 연사 간격 최대 −40% · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Holding fire speeds up: up to −40% delay between shots · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "scav"): ("처치하면 탄창의 30%를 예비탄으로 회수 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "A kill refunds 30% of a magazine to your reserve · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "mom"): ("명중할 때마다 피해 +4% (최대 +20%) · 빗나가거나 장전하면 초기화 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Each hit adds +4% damage (up to +20%) · a miss or a reload resets it · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "prec"): ("머리 피해 ×1.3 · 몸 피해 −10% · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Headshot damage ×1.3 · body damage −10% · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "knock"): ("맞은 적을 1칸 밀어냄 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "Hits push the target back 1 block · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "steady"): ("반동 없음 · 피해 −10% · 장전 +25% · 탄창 부착물·탄창 강화 불가", "No recoil · damage −10% · reload +25% · no magazine attachment or magazine upgrade"),
    ("perk", "inf"): ("50% 확률로 탄을 쓰지 않음 · 장전 +25% · 탄창 부착물·탄창 강화 불가", "50% chance a shot uses no round · reload +25% · no magazine attachment or magazine upgrade"),
}
# numeric effects in percent points: v = vertical recoil, h = horizontal recoil, mv = move speed while held,
# amv = move speed while aiming, sp = hip spread, spa = aimed spread, rng = range, rl = reload time,
# mag = magazine size (rounded away from 0, at least 1 round), dmg = damage and head damage, pc = pierce (count)
EFFECTS = {
    ("stock", "light"): dict(v=-10, h=-10, mv=5), ("stock", "medium"): dict(v=-25, h=-25, mv=-5),
    ("stock", "tactical"): dict(v=-15, h=-15), ("stock", "heavy"): dict(v=-35, h=-35, mv=-10),
    ("stock", "cheek"): dict(spa=-20, v=-10, mv=-3),
    ("muzzle", "supp"): dict(rng=-10), ("muzzle", "flash"): dict(v=-5, h=-5), ("muzzle", "comp"): dict(h=-30),
    ("muzzle", "ext"): dict(rng=25, sp=-15, spa=-15, amv=-5),
    ("muzzle", "brake"): dict(v=-20, h=-10, sp=10), ("muzzle", "choke"): dict(sp=-30, spa=-30, rng=15, v=10),
    ("optic", "x3"): dict(amv=-3), ("optic", "x4"): dict(amv=-5, sp=5), ("optic", "x6"): dict(amv=-8, sp=10),
    ("optic", "x8"): dict(amv=-10, sp=15), ("optic", "canted"): dict(spa=-5), ("optic", "reflex"): dict(sp=-5),
    ("grip", "small"): dict(v=-10), ("grip", "medium"): dict(v=-20, sp=-10, spa=-10),
    ("grip", "large"): dict(v=-30, h=-30, mv=-5), ("grip", "light"): dict(sp=-15, mv=3),
    ("grip", "angled"): dict(h=-20, v=5, mv=2), ("grip", "stubby"): dict(v=-8, mv=2),
    ("grip", "bipod"): dict(spa=-35, v=-15, mv=-10), ("grip", "laser"): dict(sp=-25, spa=5),
    ("grip", "tlight"): dict(sp=-10, mv=2),
    ("mag", "heavy"): dict(rl=25, mag=50), ("mag", "quick"): dict(rl=-30),
    ("mag", "drum"): dict(mag=100, rl=50, mv=-5), ("mag", "ext"): dict(mag=25, rl=10),
    ("mag", "ap"): dict(pc=1, rng=10, mag=-20), ("mag", "hp"): dict(dmg=12, rng=-15),
    # perks: the effect itself is in the hit / fire code (t.q5 -> #pk), the numbers here; every perk reloads slower
    ("perk", "fire"): dict(rl=PERK_RL), ("perk", "gale"): dict(rl=PERK_RL), ("perk", "pierce"): dict(rl=PERK_RL, pc=2),
    ("perk", "chain"): dict(rl=PERK_RL), ("perk", "multi"): dict(rl=PERK_RL, pel=1, dmg=-15), ("perk", "inf"): dict(rl=PERK_RL),
    ("mag", "tracer"): dict(mag=-10),
    ("perk", "armor"): dict(rl=PERK_RL),
    ("perk", "blast"): dict(rl=PERK_RL),
    ("perk", "frost"): dict(rl=PERK_RL),
    ("perk", "venom"): dict(rl=PERK_RL),
    ("perk", "leech"): dict(rl=PERK_RL),
    ("perk", "exec"): dict(rl=PERK_RL),
    ("perk", "shock"): dict(rl=PERK_RL),
    ("perk", "spin"): dict(rl=PERK_RL),
    ("perk", "scav"): dict(rl=PERK_RL),
    ("perk", "mom"): dict(rl=PERK_RL),
    ("perk", "prec"): dict(rl=PERK_RL),
    ("perk", "knock"): dict(rl=PERK_RL),
    ("perk", "steady"): dict(rl=PERK_RL, v=-100, h=-100, dmg=-10),
}
# optic option -> t.scope level (1..3 the drawn optics; 4 holo 1.1x, 5 1.25x, 6 1.5x, 7 2x, 8 3x, 9 4x, 10 6x,
# 11 8x, 12 reflex 1.15x; canted red dot = 3, the drawn red dot's 1.35x)
OPTIC_SCOPE = {1: 4, 2: 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 10, 8: 11, 9: 3, 10: 12}
# detection bits (custom_data q<k>): the old low bits stay where they were; the slots with more options got a high
# bit after them (q13 stock, q14 optic, q15 grip, q16 mag) - an old item simply has none of the new bits
BITS = {"stock": [0, 1, 13], "muzzle": [2, 3, 4], "optic": [5, 6, 7, 14], "grip": [8, 9, 10, 15], "mag": [11, 12, 16],
        "perk": [17, 18, 19, 20, 21]}             # 2026-12-24 night: 20 perk options -> 2 more bits
NBITS = 22
for _s, _b in BITS.items():
    assert len(OPTS[_s]) <= 1 << len(_b), _s
# attachment items (battle royale loot): hand ids 350.. (custom_data tw, bits b0..b8 like the other items); the
# first 16 keep their ids, the new options follow
ITEM_IDS = {}
_i = 350
for _s in SLOTS:
    for _o in range(1, OLD_COUNT[_s]):
        ITEM_IDS[(_s, _o)] = _i
        _i += 1
for _s in SLOTS:
    for _o in range(OLD_COUNT[_s], OLD_COUNT2[_s]):
        ITEM_IDS[(_s, _o)] = _i
        _i += 1
assert _i == 392                                     # items 350..391 keep their ids
for _s in SLOTS:
    for _o in range(OLD_COUNT2[_s], len(OPTS[_s])):
        ITEM_IDS[(_s, _o)] = _i
        _i += 1
ITEM_LO, ITEM_HI = 350, _i - 1
assert ITEM_HI < 512


# ------------------------------------------------------------------ which guns, which slots
def _spec(w):
    return models.SPEC.get(w.key, {})


def eligible(w):
    if w.nopool or w.cls not in ("pistol", "smg", "rifle", "dmr", "sniper", "shotgun", "lmg"):
        return False
    if w.id == 7:                                   # Twinfang: the left-hand copy has no attachments
        return False
    if w.cls == "pistol" and _spec(w).get("kind") == "flare":
        return False
    return R.frames_needed(w)


_ARMABLE = {}


def armable(w):
    """2026-12-25: guns drawn by the gun model code (an anchor) get the arms through write_weapon even without
    attachment slots (the special pool, weapon 310, the flare pistol, special-class guns built as long guns).
    Twinfang (7) keeps none: its second pistol is a separate left-hand item."""
    if eligible(w):
        return True
    if w.id in _ARMABLE:
        return _ARMABLE[w.id]
    ok = False
    if w.id != 7 and w.cls not in ("melee", "launcher") and R.frames_needed(w):
        _E, A = anchor(w)
        ok = A.get("kind") in ("long", "pistol")
    _ARMABLE[w.id] = ok
    return ok


def anchor(w):
    """raw tagged elements and the attachment anchor of the gun"""
    models.ANCHOR.clear()
    E = R.raw_model(w)                              # models.TAG on: e["_a"], models.ANCHOR filled
    return E, dict(models.ANCHOR)


def allowed(w):
    """{slot: sorted list of the options (1..) the gun can take; [] = slot locked}"""
    if not eligible(w):
        return {s: [] for s in SLOTS}
    E, A = anchor(w)
    c = w.cls
    o = lambda s, *names: [OPTS[s].index(n) for n in names]
    a = {}
    a["stock"] = [] if c == "pistol" else o("stock", "light", "medium", "tactical", "heavy") + \
        (o("stock", "cheek") if c in ("dmr", "sniper") else [])
    a["muzzle"] = o("muzzle", "supp", "flash", "comp", "ext", "brake") + (o("muzzle", "choke") if c == "shotgun" else [])
    if c in ("pistol", "shotgun"):
        a["optic"] = o("optic", "holo", "x125", "reflex")
    elif c == "smg":
        a["optic"] = o("optic", "holo", "x125", "x15", "x2", "reflex")
    elif c == "lmg":
        a["optic"] = o("optic", "holo", "x125", "x15", "x2", "x3", "x4", "reflex")
    elif c == "rifle":
        a["optic"] = o("optic", "holo", "x125", "x15", "x2", "x3", "x4", "canted", "reflex")
    else:                                            # dmr, sniper
        a["optic"] = o("optic", "holo", "x125", "x15", "x2", "x3", "x4", "x6", "x8", "canted", "reflex")
    if c == "pistol":
        a["grip"] = o("grip", "laser", "tlight")       # rail devices under the frame
    elif c == "sniper":
        a["grip"] = o("grip", "bipod", "laser")
    else:
        a["grip"] = o("grip", "small", "medium", "large", "light", "angled", "stubby", "laser", "tlight") + \
            (o("grip", "bipod") if c in ("rifle", "dmr", "lmg") else [])
    a["perk"] = o("perk", *OPTS["perk"][1:])
    a["mag"] = o("mag", "heavy", "quick", "ext") + (o("mag", "drum") if c in ("smg", "rifle", "lmg", "shotgun") else []) + \
        ([] if c == "shotgun" else o("mag", "ap", "hp", "tracer"))
    # integral suppressors (sound "silent" or a drawn suppressor) lock the muzzle; so do barrels that cannot take a
    # muzzle device (double barrel, rotary / rail barrels)
    if w.fx == "silent" or A.get("muz") == "supp" or "supp" in _spec(w).get("ex", ()):
        a["muzzle"] = []
    if A.get("bar") in ("twin", "rotary", "bigrotary", "rails"):
        a["muzzle"] = []
    if A.get("lay") in ("bull", "p90"):               # bullpups: the stock is the receiver
        a["stock"] = []
    return {s: sorted(v) for s, v in a.items()}


def ok(al, s, o):
    return o == 0 or o in al[s]


# ------------------------------------------------------------------ attachment geometry (model px, before fit)
def _b(L, sec, f, t, m, rot=None, glow=False):
    g = G()
    e = g.b(f, t, m, rot=rot, glow=glow)
    e["_s"] = sec
    L.append(e)
    return e


def _octo(L, sec, c, r, z0, z1, m, glow=False, ax="z"):
    g = G()
    g.octo(c, r, z0, z1, m, ax=ax, glow=glow)
    for e in g.E:
        e["_s"] = sec
    L.extend(g.E)


def _sec_of(D, default):
    """the section the default part sits on (most of its elements)"""
    if not D:
        return default
    c = {}
    for e in D:
        c[e.get("_s", "body")] = c.get(e.get("_s", "body"), 0) + 1
    return max(c, key=c.get)


def _bbox(D):
    P = [p for e in D for p in models._corners(e)]
    return [min(p[k] for p in P) for k in range(3)], [max(p[k] for p in P) for k in range(3)]


def _scope_tube(L, sec, OT, OZ, ln, r, body, turrets=0, bell=0.15):
    cy = OT + 0.55 + r
    _b(L, sec, [7.55, OT, OZ - ln / 2 + 0.4], [8.45, OT + 0.6, OZ - ln / 2 + 0.9], "blk")
    _b(L, sec, [7.55, OT, OZ + ln / 2 - 0.9], [8.45, OT + 0.6, OZ + ln / 2 - 0.4], "blk")
    _b(L, sec, [X - r, cy - r, OZ - ln / 2], [X + r, cy + r, OZ + ln / 2], body)
    _b(L, sec, [X - r - bell, cy - r - bell, OZ - ln / 2 - 0.8], [X + r + bell, cy + r + bell, OZ - ln / 2], body)
    _b(L, sec, [X - r + 0.1, cy - r + 0.1, OZ - ln / 2 - 0.85], [X + r - 0.1, cy + r - 0.1, OZ - ln / 2 - 0.8],
       "lblue", glow=True)
    _b(L, sec, [X - r - 0.05, cy - r - 0.05, OZ + ln / 2], [X + r + 0.05, cy + r + 0.05, OZ + ln / 2 + 0.6], "blk")
    if turrets >= 1:
        _b(L, sec, [X - 0.25, cy + r, OZ - 0.3], [X + 0.25, cy + r + 0.35, OZ + 0.3], "gun")
    if turrets >= 2:
        _b(L, sec, [X + r, cy - 0.25, OZ - 0.3], [X + r + 0.35, cy + 0.25, OZ + 0.3], "gun")


def option_elements(w, slot, o, E, A):
    """elements of option o (1..) of a slot; the default (0) is the part drawn by the model"""
    D = [e for e in E if e.get("_a") == slot]
    if slot == "perk":                               # perks have no model part
        return []
    if o == 0:
        return [copy.deepcopy(e) for e in D]
    name = OPTS[slot][o]
    L = []
    kind = A.get("kind")
    M = A.get("M", {})
    dark = "blk"
    if slot == "stock":
        SZ, hw = A["SZ"], A["hw"]
        sm = M.get("stock", "blk")
        if name == "light":
            _b(L, "body", [7.6, 8.5, SZ - 0.1], [8.4, 10.0, SZ + 0.6], dark)
            _b(L, "body", [7.62, 9.95, SZ], [8.38, 10.4, SZ + 5.0], sm)
            _b(L, "body", [7.62, 7.9, SZ + 1.0], [8.38, 8.35, SZ + 5.0], sm)
            _b(L, "body", [7.3, 7.6, SZ + 5.0], [8.7, 10.7, SZ + 5.5], dark)
        elif name == "medium":
            _b(L, "body", [7.3, 7.7, SZ - 0.1], [8.7, 10.6, SZ + 6.0], sm)
            _b(L, "body", [7.45, 10.6, SZ + 1.4], [8.55, 11.25, SZ + 4.6], dark)
            _b(L, "body", [7.2, 7.4, SZ + 6.0], [8.8, 10.9, SZ + 6.6], dark)
        elif name == "tactical":                     # buffer tube + adjustable stock body
            _b(L, "body", [7.5, 9.35, SZ - 0.1], [8.5, 10.35, SZ + 5.6], dark)
            _b(L, "body", [7.3, 7.7, SZ + 2.8], [8.7, 10.8, SZ + 5.6], "gun")
            _b(L, "body", [7.45, 10.8, SZ + 3.2], [8.55, 11.15, SZ + 5.3], "gun")
            _b(L, "body", [7.25, 7.5, SZ + 5.6], [8.75, 10.9, SZ + 6.0], dark)
            _b(L, "body", [7.85, 7.3, SZ + 3.4], [8.15, 7.7, SZ + 4.4], "gray")
        elif name == "heavy":                        # big solid stock, rubber pad
            _b(L, "body", [7.2, 7.2, SZ - 0.1], [8.8, 10.9, SZ + 6.6], sm)
            _b(L, "body", [7.1, 6.9, SZ + 6.6], [8.9, 11.1, SZ + 7.3], dark)
            _b(L, "body", [7.15, 8.2, SZ + 1.5], [8.85, 8.6, SZ + 5.5], dark)
        else:                                        # cheek: thumbhole precision stock with a tall cheek pad
            _b(L, "body", [7.3, 9.2, SZ - 0.1], [8.7, 10.8, SZ + 6.6], sm)
            _b(L, "body", [7.3, 6.8, SZ + 2.0], [8.7, 8.0, SZ + 6.6], sm)
            _b(L, "body", [7.3, 8.0, SZ + 5.4], [8.7, 9.2, SZ + 6.6], sm)
            _b(L, "body", [7.4, 10.8, SZ + 1.2], [8.6, 11.9, SZ + 5.2], "olive")
            _b(L, "body", [7.15, 6.6, SZ + 6.6], [8.85, 11.0, SZ + 7.2], dark)
        return L
    if slot == "muzzle":
        if kind == "long":
            F, y, sec = A["front"], BY, "barrel"
        else:
            F, y, sec = A["MFZ"], (9.7 if kind == "pistol" else 10.0), "body"
        s = 0.8 if kind != "long" else 1.0
        if name == "supp":
            ln = 4.0 * s
            _octo(L, sec, (X, y), 0.72 * s, F - ln, F, "blk")
            _b(L, sec, [X - 0.4 * s, y - 0.4 * s, F - ln - 0.06], [X + 0.4 * s, y + 0.4 * s, F - ln], "gray")
        elif name == "flash":
            _b(L, sec, [X - 0.45 * s, y - 0.45 * s, F - 1.5 * s], [X + 0.45 * s, y + 0.45 * s, F], "blk")
            _b(L, sec, [X - 0.05, y + 0.45 * s, F - 1.3 * s], [X + 0.05, y + 0.5 * s, F - 0.2], "gun")
            _b(L, sec, [X - 0.05, y - 0.5 * s, F - 1.3 * s], [X + 0.05, y - 0.45 * s, F - 0.2], "gun")
        elif name == "comp":
            _b(L, sec, [X - 0.6 * s, y - 0.55 * s, F - 1.3 * s], [X + 0.6 * s, y + 0.55 * s, F], "gun")
            for z in (F - 1.0 * s, F - 0.5 * s):
                _b(L, sec, [X - 0.3, y + 0.55 * s, z], [X + 0.3, y + 0.6 * s, z + 0.25], "blk")
        elif name == "ext":
            ln = 3.0 * s
            _b(L, sec, [X - 0.33 * s, y - 0.33 * s, F - ln], [X + 0.33 * s, y + 0.33 * s, F], M.get("metal", "dsteel"))
            _b(L, sec, [X - 0.45 * s, y - 0.45 * s, F - ln - 0.4], [X + 0.45 * s, y + 0.45 * s, F - ln], "blk")
        elif name == "brake":                        # big brake with side ports
            _b(L, sec, [X - 0.8 * s, y - 0.75 * s, F - 2.3 * s], [X + 0.8 * s, y + 0.75 * s, F], "dsteel")
            for z in (F - 2.0 * s, F - 1.35 * s, F - 0.7 * s):
                _b(L, sec, [X + 0.8 * s, y - 0.45 * s, z], [X + 0.85 * s, y + 0.45 * s, z + 0.4], "blk")
                _b(L, sec, [X - 0.85 * s, y - 0.45 * s, z], [X - 0.8 * s, y + 0.45 * s, z + 0.4], "blk")
        else:                                        # choke: short ringed tube
            _b(L, sec, [X - 0.6, y - 0.6, F - 1.1], [X + 0.6, y + 0.6, F], "steel")
            _b(L, sec, [X - 0.68, y - 0.68, F - 0.7], [X + 0.68, y + 0.68, F - 0.4], "gold")
        return L
    if slot == "optic":
        if kind == "long":
            OT, OZ, sec = A["OT"], A["OZ"], "body"
            if not A.get("rail"):                    # no rail: a mount block on the receiver
                _b(L, sec, [7.5, A["rh"], OZ - 1.3], [8.5, OT, OZ + 1.3], "blk")
        elif kind == "pistol":
            OT, OZ, sec = A["top"], A["BZ"] - 2.6, "slide"
        else:                                        # revolver: on the top strap
            OT, OZ, sec = 10.6, 7.0, "body"
        if name == "holo":
            _b(L, sec, [7.4, OT, OZ - 1.3], [8.6, OT + 0.45, OZ + 1.3], "blk")
            _b(L, sec, [7.4, OT + 0.45, OZ - 1.3], [7.6, OT + 1.6, OZ + 0.3], "blk")
            _b(L, sec, [8.4, OT + 0.45, OZ - 1.3], [8.6, OT + 1.6, OZ + 0.3], "blk")
            _b(L, sec, [7.4, OT + 1.45, OZ - 1.3], [8.6, OT + 1.65, OZ + 0.3], "blk")
            _b(L, sec, [7.85, OT + 0.9, OZ - 0.62], [8.15, OT + 1.2, OZ - 0.57], "red", glow=True)
        elif name == "reflex":                       # small open window with a green dot
            _b(L, sec, [7.5, OT, OZ - 0.9], [8.5, OT + 0.35, OZ + 0.9], "blk")
            _b(L, sec, [7.5, OT + 0.35, OZ - 0.9], [8.5, OT + 1.15, OZ - 0.7], "blk")
            _b(L, sec, [7.62, OT + 0.45, OZ - 0.72], [8.38, OT + 1.05, OZ - 0.7], "lime", glow=True)
        elif name == "canted":                       # small red dot at 45 degrees on the right side of the rail
            rot = ("z", -45, (X + 0.45, OT, OZ + 1.6))
            _b(L, sec, [X + 0.2, OT - 0.1, OZ + 0.9], [X + 0.9, OT + 0.35, OZ + 2.3], "blk", rot=rot)
            _b(L, sec, [X + 0.25, OT + 0.35, OZ + 1.0], [X + 0.85, OT + 1.1, OZ + 2.2], "blk", rot=rot)
            _b(L, sec, [X + 0.35, OT + 0.5, OZ + 0.95], [X + 0.75, OT + 0.95, OZ + 1.0], "red", rot=rot, glow=True)
        else:
            if kind != "long":
                _scope_tube(L, sec, OT, OZ, 3.0, 0.5, "gun")
            else:
                ln, r, body, tur, bell = {"x125": (3.4, 0.5, "gun", 0, 0.15), "x15": (4.4, 0.55, "blk", 1, 0.15),
                                          "x2": (5.6, 0.6, "dsteel", 2, 0.15), "x3": (6.0, 0.6, "blk", 2, 0.25),
                                          "x4": (6.6, 0.62, "gun", 2, 0.35), "x6": (7.4, 0.66, "dsteel", 2, 0.45),
                                          "x8": (8.2, 0.7, "blk", 2, 0.55)}[name]
                _scope_tube(L, sec, OT, OZ, ln, r, body, tur, bell)
        return L
    if slot == "grip":
        if kind != "long":                           # pistol rail devices under the frame
            Fz = A.get("MFZ", 3.0)
            y0 = 7.6 if kind == "pistol" else 8.55
            _b(L, "body", [7.5, y0, Fz + 0.8], [8.5, y0 + 0.6, Fz + 2.6], "blk")
            if name == "laser":
                _b(L, "body", [7.6, y0 + 0.1, Fz + 0.75], [7.95, y0 + 0.45, Fz + 0.8], "red", glow=True)
            else:
                _b(L, "body", [7.55, y0 + 0.05, Fz + 0.75], [8.45, y0 + 0.55, Fz + 0.8], "white", glow=True)
            return L
        HF, uy = A["HF"], A["uy"]
        sec = "pump" if A.get("hg") == "pump" else "barrel"
        if name == "small":
            _b(L, sec, [7.5, uy - 1.5, HF + 1.4], [8.5, uy, HF + 2.3], "blk")
            _b(L, sec, [7.45, uy - 1.7, HF + 1.35], [8.55, uy - 1.45, HF + 2.35], "gun")
        elif name == "medium":
            _b(L, sec, [7.45, uy - 0.3, HF + 1.0], [8.55, uy, HF + 2.7], "gun")
            _b(L, sec, [7.5, uy - 2.3, HF + 1.3], [8.5, uy - 0.3, HF + 2.4], "blk")
            _b(L, sec, [7.45, uy - 2.5, HF + 1.25], [8.55, uy - 2.25, HF + 2.45], "gun")
        elif name == "large":
            _b(L, sec, [7.45, uy - 0.3, HF + 0.9], [8.55, uy, HF + 2.8], "gun")
            _b(L, sec, [7.45, uy - 3.0, HF + 1.2], [8.55, uy - 0.3, HF + 2.5], "blk")
            _b(L, sec, [7.35, uy - 3.3, HF + 1.1], [8.65, uy - 2.95, HF + 2.6], "gun")
        elif name == "light":   # short angled grip
            _b(L, sec, [7.5, uy - 1.1, HF + 0.8], [8.5, uy, HF + 3.2], "gun", rot=("x", -22, (X, uy, HF + 3.2)))
        elif name == "angled":
            _b(L, sec, [7.45, uy - 0.3, HF + 0.6], [8.55, uy, HF + 3.4], "gun")
            _b(L, sec, [7.5, uy - 1.6, HF + 0.8], [8.5, uy - 0.2, HF + 3.0], "blk", rot=("x", -35, (X, uy - 0.2, HF + 3.0)))
        elif name == "stubby":
            _b(L, sec, [7.45, uy - 0.25, HF + 1.1], [8.55, uy, HF + 2.6], "gun")
            _b(L, sec, [7.5, uy - 1.0, HF + 1.3], [8.5, uy - 0.25, HF + 2.4], "blk")
        elif name == "bipod":                        # folded legs along the handguard
            _b(L, sec, [7.4, uy - 0.45, HF + 0.6], [8.6, uy, HF + 1.4], "dsteel")
            _b(L, sec, [7.15, uy - 0.75, HF - 2.6], [7.45, uy - 0.45, HF + 1.2], "blk")
            _b(L, sec, [8.55, uy - 0.75, HF - 2.6], [8.85, uy - 0.45, HF + 1.2], "blk")
        elif name == "laser":
            _b(L, sec, [7.5, uy - 0.8, HF + 0.5], [8.5, uy, HF + 2.4], "blk")
            _b(L, sec, [7.6, uy - 0.65, HF + 0.45], [7.95, uy - 0.3, HF + 0.5], "red", glow=True)
            _b(L, sec, [8.05, uy - 0.65, HF + 0.45], [8.4, uy - 0.3, HF + 0.5], "lime", glow=True)
        else:                                        # tactical light
            _b(L, sec, [7.4, uy - 0.95, HF + 0.4], [8.6, uy, HF + 2.3], "gray")
            _b(L, sec, [7.5, uy - 0.85, HF + 0.35], [8.5, uy - 0.1, HF + 0.4], "white", glow=True)
        return L
    # ---- magazine
    band = {"ap": "red", "hp": "gold", "quick": "orange", "heavy": "orange", "ext": "lime", "drum": "orange", "tracer": "magenta"}[name]
    if kind == "revolver":
        z0, z1 = {"heavy": (6.4, 7.4), "drum": (5.8, 7.8), "ext": (6.6, 7.2)}.get(name, (7.9, 8.25))
        _octo(L, "cyl", (X, 9.4), 1.12, z0, z1, band)
        return L
    if kind == "pistol":
        BZ, ext = A["BZ"], A.get("ext", 0)
        rot = ("x", A["rake"], (X, 8.2, BZ - 1.4))
        if name in ("heavy", "drum", "ext"):
            n = ext + {"heavy": 2.2, "drum": 4.0, "ext": 1.2}[name]
            _b(L, "mag", [7.45, 4.0 - n, BZ - 2.3], [8.55, 4.1, BZ - 0.6], M.get("mag", "blk"), rot=rot)
            _b(L, "mag", [7.38, 3.75 - n, BZ - 2.4], [8.62, 4.05 - n, BZ - 0.5], "gun", rot=rot)
            _b(L, "mag", [7.4, 4.0 - n * 0.5 - 0.15, BZ - 2.35], [8.6, 4.0 - n * 0.5 + 0.15, BZ - 0.55], band, rot=rot)
            _b(L, "pmag", [7.33, 4.0, BZ - 2.6], [8.67, 4.35, BZ - 0.2], "blk", rot=rot)
        else:
            for e in D:
                L.append(copy.deepcopy(e))
            yb = 4.0 - ext - (0.25 if ext else 0)
            _b(L, "pmag", [7.3, yb - 0.3, BZ - 2.65], [8.7, yb, BZ - 0.15], band, rot=rot)
            if name == "quick":
                _b(L, "pmag", [7.75, yb - 0.8, BZ - 1.8], [8.25, yb - 0.3, BZ - 1.0], band, rot=rot)
        return L
    mg = A["mg"]
    sec = _sec_of(D, "body" if mg == "none" else ("tube" if mg == "tube" else "mag"))
    if mg in ("stick", "pmag", "curve", "cell", "box", "belt", "drum") and D:
        MT = A["MT"]
        if name == "drum":                            # round drum under the magazine well
            L.extend(copy.deepcopy(e) for e in D if e["to"][1] >= MT - 1.2)
            cy, cz = MT - 2.6, A["MZ"] + A["md"] / 2
            _b(L, sec, [7.42, cy + 1.0, A["MZ"] + 0.15], [8.58, MT, A["MZ"] + A["md"] - 0.15], M.get("mag", "blk"))
            _octo(L, sec, (cy, cz), 2.2, 6.6, 9.4, M.get("mag", "blk"), ax="x")
            _b(L, sec, [9.4, cy - 0.55, cz - 0.55], [9.55, cy + 0.55, cz + 0.55], band)
            return L
        if name in ("heavy", "ext"):
            k = 1.45 if name == "heavy" else 1.22
            for e in D:
                e = copy.deepcopy(e)
                for key in ("from", "to"):
                    e[key][1] = round(MT - (MT - e[key][1]) * k, 3)
                if "rotation" in e:
                    e["rotation"]["origin"][1] = round(MT - (MT - e["rotation"]["origin"][1]) * k, 3)
                L.append(e)
            lo, hi = _bbox(L)
            _b(L, sec, [7.38, (lo[1] + MT) / 2 - 0.15, A["MZ"]], [8.62, (lo[1] + MT) / 2 + 0.15, A["MZ"] + A["md"]], band)
            return L
        L.extend(copy.deepcopy(e) for e in D)
        lo, hi = _bbox(D)
        zc = (lo[2] + hi[2]) / 2
        if name == "quick":
            _b(L, sec, [7.7, lo[1] - 0.55, zc - 0.5], [8.3, lo[1], zc + 0.5], band)
            _b(L, sec, [7.7, lo[1] - 0.85, zc - 0.3], [8.3, lo[1] - 0.55, zc + 0.3], band)
        else:                                         # ammunition: a coloured stripe round the magazine
            _b(L, sec, [7.36, lo[1] + 0.5, A["MZ"] - 0.05], [8.64, lo[1] + 0.8, A["MZ"] + A["md"] + 0.05], band)
        return L
    if mg == "tube" and D:
        lo, hi = _bbox(D)
        L.extend(copy.deepcopy(e) for e in D)
        if name in ("heavy", "ext", "drum"):
            ln = {"heavy": 2.2, "ext": 1.4, "drum": 3.2}[name]
            _b(L, sec, [7.6, lo[1] + 0.1, lo[2] - ln], [8.4, hi[1] - 0.1, lo[2]], M.get("metal", "dsteel"))
            _b(L, sec, [7.5, lo[1], lo[2] - ln - 0.3], [8.5, hi[1], lo[2] - ln], band)
        else:
            hw, RF = A["hw"], A["RF"]
            _b(L, "body", [X - hw - 0.3, 8.6, RF + 0.6], [X - hw, 9.9, RF + 3.4], "blk")
            for i in range(3):
                _b(L, "body", [X - hw - 0.5, 8.8, RF + 0.85 + i * 0.85], [X - hw - 0.3, 9.7, RF + 1.35 + i * 0.85], band)
        return L
    # top / pan / side / helix / none: a pouch on the left side of the receiver shows the attachment
    L.extend(copy.deepcopy(e) for e in D)
    hw, RB = A["hw"], A["RB"]
    big = name in ("heavy", "drum")
    _b(L, "body", [X - hw - (0.45 if big else 0.3), 8.3, RB - 3.6], [X - hw, 9.8, RB - (1.0 if big else 1.6)], "olive")
    _b(L, "body", [X - hw - (0.5 if big else 0.35), 9.5, RB - 3.5], [X - hw - (0.45 if big else 0.3), 9.75, RB - 1.7], band)
    return L


# ------------------------------------------------------------------ frames
def _in_box(G_, body=False):
    """push a group back inside the -16..32 model box (as reload_anim.frame_elements does)"""
    for ax in range(3):
        mn = min(min(e["from"][ax], e["to"][ax]) for e in G_)
        mx = max(max(e["from"][ax], e["to"][ax]) for e in G_)
        d = (-16 - mn) if mn < -16 else (32 - mx) if mx > 32 else 0
        assert not (d and body), "body outside the model box"
        if d:
            v = [0, 0, 0]
            v[ax] = d
            G_ = [R.move(e, v) for e in G_]
    return G_


def place(p, els, delta, body=False):
    """elements of one frame: hidden sections dropped, moved parts moved, shifted by delta; groups kept in the box"""
    groups = {}
    for e in els:
        s = e.get("_s", "body")
        if p and s in p["hide"]:
            continue
        if p and s in p["parts"]:
            tr, rot = p["parts"][s]
            e = R.move(e, tr, rot)
        else:
            s = "body"
        groups.setdefault(s, []).append(R.move(e, delta))
    if body and p:
        groups["+extra"] = [R.move(e, delta) for e in p["extra"]]
    res = []
    for s, G_ in groups.items():
        if not G_:
            continue
        G_ = _in_box(G_, body=body and s == "body")
        G_ = [{k_: v for k_, v in e.items() if k_ not in ("_s", "_a")} for e in G_]
        for e in G_:
            e = dict(e)
            e.pop("_s", None)
            e.pop("_a", None)
            res.append(e)
    return res


def poses(w, E):
    """[(pose, display offsets)] for frames 1..nframes, the same sequence as reload_anim.frames"""
    seq = []
    if R.dual(w):
        seq += [(("mag", {"dir": "down"}), t) for t in R.frame_times(w, "mag")]
        seq += [(("bolt", {}), t) for t in R.frame_times(w, "bolt")]
    else:
        kp = R.kind(w)
        seq += [(kp, t) for t in R.frame_times(w)]
    c = R.cycles(w)
    if c:
        pk = {1: "levercyc", 2: "pumpcyc", 3: "boltcyc", 4: "breakcyc", 5: "revcyc", 6: "slidecyc", 7: "blowcyc"}[c]
        seq += [((pk, {}), (i - 0.5) / R.CYC) for i in range(1, R.CYC + 1)]
    out = []
    for (k, prm), t in seq:
        p = R.POSE[k](w, t, prm, E)
        p["_k"], p["_t"] = k, t                 # for the arms (gen/arms.py)
        out.append(p)
    assert len(out) == R.nframes(w), w.key
    return out


def parts(w):
    """everything the resource pack needs for one gun:
    body (base), body frames, {(slot, o): (base elements, [frame elements])}"""
    E, A = anchor(w)
    delta = R.fit_delta(E)
    al = allowed(w)
    P = poses(w, E)
    body_src = [e for e in E if "_a" not in e]
    body = place(None, body_src, delta, body=True)
    body_frames = [(place(p, body_src, delta, body=True), p["disp"]) for p in P]
    opts = {}
    for s in SLOTS:
        for o in range(len(OPTS[s])):
            if o and o not in al[s]:
                continue
            src = option_elements(w, s, o, E, A)
            if not src:
                opts[(s, o)] = None
                continue
            base = place(None, src, delta)
            fr = [(place(p, src, delta), p["disp"]) for p in P]
            opts[(s, o)] = (base, fr)
    # first-person arms (gen/arms.py): per frame, one variant per fore-grip option when the grip slot is open
    import arms
    AP = arms.Pts(w, E, A)
    gopts = [0] + al["grip"]
    arm_base = {g: arms.frame_arms(AP, None, None, 0, g, delta) for g in gopts}
    arm_frames = [({g: arms.frame_arms(AP, pp, pp["_k"], pp["_t"], g, delta) for g in gopts}, pp["disp"]) for pp in P]
    return body, body_frames, opts, (arm_base, arm_frames)


def _model_json(E, display):
    return json.dumps({"textures": models.textures(E), "elements": E, "display": display},
                      ensure_ascii=False, separators=(",", ":"))


EMPTY = {"type": "minecraft:empty"}


def write_weapon(rp, w, display):
    """model files + item definition of one gun with attachment slots; returns the number of model files"""
    body, body_frames, opts, (arm_base, arm_frames) = parts(w)
    key = w.key
    n = 0
    rp.raw(f"assets/tinp/models/item/wb/{key}.json", _model_json(body, display))
    n += 1
    rd_entries = []
    for i, (E, disp) in enumerate(body_frames, 1):
        rp.raw(f"assets/tinp/models/item/wr/{key}/{i}.json", _model_json(E, R.frame_display(display, disp)))
        rd_entries.append({"threshold": i, "model": {"type": "minecraft:model", "model": f"tinp:item/wr/{key}/{i}"}})
        n += 1
    body_static = {"type": "minecraft:model", "model": f"tinp:item/wb/{key}"}
    body_anim = {"type": "minecraft:range_dispatch", "property": "minecraft:damage", "normalize": False,
                 "entries": rd_entries, "fallback": body_static}
    static_parts, anim_parts = [], []
    for si, s in enumerate(SLOTS):
        cases_s, cases_a = [], []
        fallback_s = fallback_a = EMPTY
        for o in range(len(OPTS[s])):
            if (s, o) not in opts:
                continue
            ent = opts[(s, o)]
            if ent is None:
                ms, ma = EMPTY, EMPTY
            else:
                base, fr = ent
                mid = f"tinp:item/wp/{key}/{s}{o}"
                rp.raw(f"assets/tinp/models/item/wp/{key}/{s}{o}.json", _model_json(base, display))
                n += 1
                ms = {"type": "minecraft:model", "model": mid}
                entries, last, files = [], None, {}
                for i, (E, disp) in enumerate(fr, 1):
                    # a part that did not move in this frame: the base model's elements with the frame's display
                    if E and E == base:
                        js = json.dumps({"parent": mid, "display": R.frame_display(display, disp)},
                                        ensure_ascii=False, separators=(",", ":"))
                    else:
                        js = _model_json(E, R.frame_display(display, disp)) if E else None
                    if js == last:
                        continue
                    last = js
                    if js is None:
                        entries.append({"threshold": i, "model": EMPTY})
                        continue
                    h = hashlib.md5(js.encode()).hexdigest()
                    if h not in files:
                        files[h] = f"{s}{o}_{i}"
                        rp.raw(f"assets/tinp/models/item/wq/{key}/{files[h]}.json", js)
                        n += 1
                    entries.append({"threshold": i, "model": {"type": "minecraft:model",
                                                              "model": f"tinp:item/wq/{key}/{files[h]}"}})
                ma = {"type": "minecraft:range_dispatch", "property": "minecraft:damage", "normalize": False,
                      "entries": entries, "fallback": ms}
            if o == 0:
                fallback_s, fallback_a = ms, ma
            else:
                cases_s.append({"when": str(o), "model": ms})
                cases_a.append({"when": str(o), "model": ma})
        if not cases_s:
            if fallback_s is not EMPTY:
                static_parts.append(fallback_s)
                anim_parts.append(fallback_a)
            continue
        sel = {"type": "minecraft:select", "property": "minecraft:custom_model_data", "index": si}
        static_parts.append(dict(sel, cases=cases_s, fallback=fallback_s))
        anim_parts.append(dict(sel, cases=cases_a, fallback=fallback_a))
    # ---- arms: first person only
    files = {}

    def arm_leaf(var, disp):
        js = _model_json(var, disp)
        h = hashlib.md5(js.encode()).hexdigest()
        if h not in files:
            files[h] = f"tinp:item/wa/{key}/{len(files)}"
            rp.raw(f"assets/tinp/models/item/wa/{key}/{len(files) - 1}.json", js)
        return {"type": "minecraft:model", "model": files[h]}

    def arm_node(vars_, disp):
        leaves = {g: arm_leaf(v, disp) for g, v in vars_.items()}
        if len({json.dumps(x) for x in leaves.values()}) == 1:
            return leaves[0]
        return {"type": "minecraft:select", "property": "minecraft:custom_model_data", "index": SLOTS.index("grip"),
                "cases": [{"when": str(g), "model": m} for g, m in leaves.items() if g], "fallback": leaves[0]}
    arm_entries, last = [], None
    for i, (vars_, disp) in enumerate(arm_frames, 1):
        node = arm_node(vars_, R.frame_display(display, disp))
        if json.dumps(node) == last:
            continue
        last = json.dumps(node)
        arm_entries.append({"threshold": i, "model": node})
    arms_layer = {"type": "minecraft:select", "property": "minecraft:display_context",
                  "cases": [{"when": ["firstperson_righthand", "firstperson_lefthand"],
                             "model": {"type": "minecraft:range_dispatch", "property": "minecraft:damage", "normalize": False,
                                       "entries": arm_entries, "fallback": arm_node(arm_base, display)}}],
                  "fallback": EMPTY}
    n += len(files)
    defn = {"model": {"type": "minecraft:select", "property": "minecraft:display_context",
                      "cases": [{"when": R.HAND_CTX, "model": {"type": "minecraft:composite",
                                                              "models": [body_anim] + anim_parts + [arms_layer]}}],
                      "fallback": {"type": "minecraft:composite", "models": [body_static] + static_parts}}}
    rp.json(f"assets/tinp/items/w/{key}.json", defn)
    return n


# attachment items (battle royale loot): each option drawn on a reference gun, centred
REF = {"long": "falcon"}
ITEM_DISPLAY = {
    "thirdperson_righthand": {"rotation": [0, 90, 0], "translation": [0, 2, 0], "scale": [0.9, 0.9, 0.9]},
    "thirdperson_lefthand": {"rotation": [0, 90, 0], "translation": [0, 2, 0], "scale": [0.9, 0.9, 0.9]},
    "firstperson_righthand": {"rotation": [0, 90, 0], "translation": [2, 3, 0], "scale": [0.9, 0.9, 0.9]},
    "firstperson_lefthand": {"rotation": [0, 90, 0], "translation": [2, 3, 0], "scale": [0.9, 0.9, 0.9]},
    "gui": {"rotation": [20, -60, 0], "translation": [0, 0, 0], "scale": [1.5, 1.5, 1.5]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.8, 0.8, 0.8]},
    "fixed": {"rotation": [0, -90, 0], "translation": [0, 0, 0], "scale": [1.4, 1.4, 1.4]},
}


PERK_COL = {"fire": "orange", "gale": "lblue", "pierce": "steel", "chain": "yellow", "multi": "lime", "inf": "purple",
            "armor": "gray", "blast": "red", "frost": "bice", "venom": "green", "leech": "redstone", "exec": "brown",
            "shock": "gold", "spin": "copper", "scav": "tan", "mom": "pink", "prec": "white", "knock": "cyan", "steady": "blue"}


def item_model(slot, o):
    if slot == "perk":                               # a chip with a glowing core
        g = G()
        g.b([5.0, 5.0, 7.0], [11.0, 11.0, 9.0], "blk")
        g.b([6.0, 6.0, 6.9], [10.0, 10.0, 9.1], PERK_COL[OPTS[slot][o]], glow=True)
        g.b([7.5, 11.0, 7.5], [8.5, 12.5, 8.5], "gold")
        return g.E
    w = next(x for x in ALL_WEAPONS if x.key == REF["long"])
    E, A = anchor(w)
    L = option_elements(w, slot, o, E, A)
    lo, hi = _bbox(L)
    c = [(lo[k] + hi[k]) / 2 for k in range(3)]
    span = max(hi[k] - lo[k] for k in range(3))
    k = min(1.0, 14.0 / span) if span > 0 else 1.0
    out = []
    for e in L:
        e = R.move(e, [8 - c[i] for i in range(3)])
        e.pop("_s", None)
        e.pop("_a", None)
        if k < 1.0:
            for key in ("from", "to"):
                e[key] = [round(8 + (e[key][i] - 8) * k, 3) for i in range(3)]
            if "rotation" in e:
                e["rotation"]["origin"] = [round(8 + (e["rotation"]["origin"][i] - 8) * k, 3) for i in range(3)]
        out.append(e)
    return out


def write_items(rp):
    for (s, o), iid in ITEM_IDS.items():
        E = item_model(s, o)
        rp.raw(f"assets/tinp/models/item/at/{s}{o}.json", _model_json(E, ITEM_DISPLAY))
        rp.json(f"assets/tinp/items/at/{s}{o}.json", {"model": {"type": "minecraft:model", "model": f"tinp:item/at/{s}{o}"}})


ELIGIBLE = [w for w in ALL_WEAPONS if eligible(w)]


# ================================================================== datapack (tinp:att/*)
# Held gun: player/tick has t.held (weapon id). gun/tick computes t.qc from the custom_data bits q0..q12 of the held
# gun (att/held); when it changes (or after a weapon switch) att/changed decodes it into t.q0..t.q4 (option per slot),
# the recoil factors t.qv / t.qh (percent), the move-speed modifier tinp:att_mv, the aim level t.scope and caps the
# loaded rounds t.a<id> at the new magazine size (the rest goes back to the reserve t.r<id>).
# Stats: att/apply right after up/apply (gun pull / burst / reload request / reload done) changes tinp:tmp cur:
# sp, spa, steps (range), rl, mag. Recoil: gun/kick scales by t.qv / t.qh. Sound: suppressor -> att/sound_s
# (a third of the volume, heard by players within a third of the distance), flash hider -> no fx/muzzle.
OBJECTIVES = ["t.qc", "t.qp", "t.q0", "t.q1", "t.q2", "t.q3", "t.q4", "t.q5", "t.qv", "t.qh", "t.qi", "t.qa", "t.qm", "t.qs",
              "t.mom", "t.spu", "t.lch", "t.fzh"]          # 2026-12-24 night perks: momentum, spin-up, leech, frost
SLOT_BASE = {}
for (_s, _o), _iid in ITEM_IDS.items():
    SLOT_BASE.setdefault(_s, _iid)

# fixed kit attachments (team match / bomb kits and 스킬 돌파전 classes): kit number -> [(slot, option name)]
KIT_ATT = {
    1: [("optic", "holo"), ("grip", "small")],            # assault: Falcon M4
    2: [("grip", "light"), ("mag", "quick")],             # rush: Vector-X
    3: [("stock", "medium")],                             # sniper: Longbow
    4: [("grip", "large")],                               # breacher: Breacher pump
    5: [("muzzle", "comp"), ("grip", "medium")],          # marksman: M14
    6: [("mag", "heavy"), ("grip", "large")],             # support: LMG
    11: [("optic", "holo"), ("grip", "small")],           # vanguard
    12: [("grip", "light")],                              # medic (Hound PDW: bullpup, no stock slot)
    13: [("optic", "x15")],                               # scout
    14: [("grip", "large")],                              # breacher
    15: [("optic", "x125"), ("muzzle", "comp")],          # demolisher
    16: [("optic", "holo"), ("grip", "light")],           # infiltrator (Tango: built-in suppressor)
    17: [("muzzle", "flash"), ("mag", "quick")],          # raider
    18: [("mag", "heavy"), ("grip", "medium")],           # fire support
    19: [("optic", "x125"), ("grip", "medium")],          # sentinel
    20: [("optic", "holo")],                              # engineer
    21: [("muzzle", "supp")],                             # trapper
    22: [("stock", "medium")],                            # watcher
    23: [("grip", "large"), ("optic", "x125")],           # warden
}


def _lore_line(p, si, o):
    s = SLOTS[si]
    from pack import T
    sl = T(p, f"att.s.{s}", *SLOT_KO[s], color="gray", italic=False)
    if o == 0:
        val = T(p, "att.none", "기본", "Default", color="dark_gray", italic=False)
    else:
        val = T(p, f"att.o.{s}{o}", *OPT_KO[(s, OPTS[s][o])], color="aqua", italic=False)
    return [{"text": "🔧 ", "color": "dark_aqua", "italic": False}, sl, {"text": ": ", "color": "dark_gray", "italic": False}, val]


def fit_classes(s, o):
    """the gun classes with at least one gun that can take (s, o); partial = some guns of those classes can't"""
    from weapons import ALL_WEAPONS, CLASS_ORDER
    cl, partial = [], False
    for c in CLASS_ORDER:
        ws = [w for w in ALL_WEAPONS if w.cls == c and eligible(w)]
        n = sum(1 for w in ws if ok(allowed(w), s, o))
        if n:
            cl.append(c)
            partial = partial or n < len(ws)
    return cl, partial


_FITS = {}


def fits_line(p, s, o):
    """lore / chat line: 달 수 있는 총: 권총 · 기관단총 … (일부 총 제외)"""
    from pack import T
    from weapons import CLASS_KO
    if (s, o) not in _FITS:
        _FITS[(s, o)] = fit_classes(s, o)
    cl, partial = _FITS[(s, o)]
    line = [T(p, "att.fits", "달 수 있는 총: ", "Fits: ", color="gray", italic=False)]
    for i, c in enumerate(cl):
        if i:
            line.append({"text": " · ", "color": "dark_gray", "italic": False})
        line.append({"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c], "color": "white", "italic": False})
    if partial:
        line.append(T(p, "att.fits_some", " (일부 총 제외)", " (not every gun)", color="dark_gray", italic=False))
    return line


def item_string(p, s, o):
    from pack import T, comp
    from dp_core import cdata
    iid = ITEM_IDS[(s, o)]
    name = T(p, f"att.o.{s}{o}", *OPT_KO[(s, OPTS[s][o])], color="aqua", italic=False)
    lore = [T(p, f"att.s.{s}", *SLOT_KO[s], color="gray", italic=False),
            T(p, f"att.fx.{s}{o}", *OPT_FX[(s, OPTS[s][o])], color="green", italic=False),
            fits_line(p, s, o),
            T(p, "att.use", "우클릭: 핫바의 총에 달기 (원래 부착물은 돌려받음)", "Right-click: put it on a gun in your hotbar (the old one comes back)",
              color="yellow", italic=False)]
    return (f'minecraft:carrot_on_a_stick[!minecraft:max_damage,minecraft:max_stack_size=8,'
            f'minecraft:item_model="tinp:at/{s}{o}",minecraft:custom_name={comp(name)},minecraft:lore={comp(lore)},'
            f'minecraft:custom_data={cdata(iid)}]')


def build(p):
    from pack import T, comp
    from dp_modes import btn, dbtn
    from weapons import GUN_HI
    GUN = [(1, 119), (252, GUN_HI)]
    gun_if = lambda sc="@s t.held": [f"if score {sc} matches {a}..{b}" for a, b in GUN]
    # ---------------------------------------------------------------- load
    p.fn("att/load", "\n".join([f"scoreboard players set #{1 << k} t.c {1 << k}" for k in range(1, NBITS)] +
                                ["function tinp:att/ui_tables"]))
    # ---------------------------------------------------------------- item modifiers
    init_lore = [_lore_line(p, si, 0) for si in range(len(SLOTS))]
    # 26.3: an item modifier file is one object (a top-level list fails the whole registry): minecraft:sequence
    p.json("data/tinp/item_modifier/att/init.json", {"type": "minecraft:sequence", "functions": [
        {"type": "minecraft:set_custom_data", "tag": "{pa:1b,pa2:1b,p0:0,p1:0,p2:0,p3:0,p4:0,p5:0}"},
        {"type": "minecraft:set_components", "components": {"minecraft:custom_model_data": {"strings": ["0"] * len(SLOTS)}}},
        {"type": "minecraft:set_lore", "mode": "insert", "offset": 2, "lore": init_lore}]})
    for si, s in enumerate(SLOTS):
        for o in range(len(OPTS[s])):
            bits = ",".join(f"q{pos}:{'1b' if o >> k & 1 else '0b'}" for k, pos in enumerate(BITS[s]))
            p.json(f"data/tinp/item_modifier/att/m{si}{o}.json", {"type": "minecraft:sequence", "functions": [
                {"type": "minecraft:set_custom_data", "tag": f"{{p{si}:{o},{bits}}}"},
                {"type": "minecraft:set_custom_model_data",
                 "strings": {"values": [str(o)], "mode": "replace_section", "offset": si, "size": 1}},
                {"type": "minecraft:set_lore", "mode": "replace_section", "offset": 2 + si, "size": 1,
                 "lore": [_lore_line(p, si, o)]}]})
    # an item that got attachments before the perk slot existed (5 lore lines, 5 strings): add the perk line + string
    p.json("data/tinp/item_modifier/att/init2.json", {"type": "minecraft:sequence", "functions": [
        {"type": "minecraft:set_custom_data", "tag": "{pa2:1b,p5:0}"},
        {"type": "minecraft:set_custom_model_data", "strings": {"values": ["0"], "mode": "append"}},
        {"type": "minecraft:set_lore", "mode": "insert", "offset": 2 + SLOTS.index("perk"), "lore": [_lore_line(p, SLOTS.index("perk"), 0)]}]})
    p.json("data/tinp/item_modifier/att/dec.json", {"type": "minecraft:set_count", "count": -1, "add": True})
    # ---------------------------------------------------------------- held gun
    p.fn("att/held", "\n".join(
        f"execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{q{k}:1b}}] run scoreboard players add @s t.qc {1 << k}"
        for k in range(NBITS)))
    dec = ["scoreboard players operation @s t.qp = @s t.qc"]
    for si, s in enumerate(SLOTS):
        dec += [f"scoreboard players set @s t.q{si} 0"]
        for k, pos in enumerate(BITS[s]):
            dec += ["scoreboard players operation #db t.tmp = @s t.qc"]
            if pos:
                dec += [f"scoreboard players operation #db t.tmp /= #{1 << pos} t.c"]
            dec += ["scoreboard players operation #db t.tmp %= #2 t.c"]
            if k:
                dec += [f"scoreboard players operation #db t.tmp *= #{1 << k} t.c"]
            dec += [f"scoreboard players operation @s t.q{si} += #db t.tmp"]
    dec += ["scoreboard players set @s t.qv 100", "scoreboard players set @s t.qh 100", "scoreboard players set #amv t.tmp 0",
            "scoreboard players set @s t.qm 0"]
    for (s, name), fx in EFFECTS.items():
        si, o = SLOTS.index(s), OPTS[s].index(name)
        for k, obj in (("v", "@s t.qv"), ("h", "@s t.qh"), ("mv", "#amv t.tmp"), ("amv", "@s t.qm")):
            if fx.get(k):
                op = "add" if fx[k] > 0 else "remove"
                dec.append(f"execute if score @s t.q{si} matches {o} run scoreboard players {op} {obj} {abs(fx[k])}")
    # never below 0 (the 안정 perk is -100 and adds to a stock / grip: no reversed kick)
    dec += ["execute if score @s t.qv matches ..-1 run scoreboard players set @s t.qv 0",
            "execute if score @s t.qh matches ..-1 run scoreboard players set @s t.qh 0"]
    dec += ["attribute @s minecraft:movement_speed modifier remove tinp:att_mv",
            "execute unless score #amv t.tmp matches 0 store result storage tinp:tmp am.a float 0.01 run scoreboard players get #amv t.tmp",
            "execute unless score #amv t.tmp matches 0 run function tinp:att/mv with storage tinp:tmp am",
            "execute unless score @s t.held matches 1..119 unless score @s t.held matches 252.." + str(GUN_HI) + " unless score @s t.held matches 410..421 run return 0",
            "execute if entity @s[tag=t.scoped] run function tinp:gun/unscope",
            "execute store result storage tinp:tmp h.id int 1 run scoreboard players get @s t.held",
            "function tinp:att/changed_m with storage tinp:tmp h"]
    p.fn("att/changed", "\n".join(dec))
    p.fn("att/mv", "$attribute @s minecraft:movement_speed modifier add tinp:att_mv $(a) add_multiplied_total")
    p.fn("att/changed_m", "\n".join(
        ["$execute store result score @s t.scope run data get storage tinp:db w[$(id)].scope"] +
        [f"execute if score @s t.q2 matches {o} run scoreboard players set @s t.scope {lv}" for o, lv in OPTIC_SCOPE.items()] +
        ["$data modify storage tinp:tmp cur set from storage tinp:db w[$(id)]",
         "function tinp:up/apply",
         "function tinp:att/apply",
         "execute if entity @s[tag=t.ag] run function tinp:aug/wstat",
         "function tinp:att/cap with storage tinp:tmp cur"]))
    p.fn("att/cap", """
$scoreboard players set #m t.tmp $(mag)
execute if score #m t.tmp matches ..0 run return 0
$execute unless score @s t.a$(id) > #m t.tmp run return 0
$scoreboard players operation #o t.tmp = @s t.a$(id)
scoreboard players operation #o t.tmp -= #m t.tmp
$scoreboard players operation @s t.r$(id) += #o t.tmp
$scoreboard players operation @s t.a$(id) = #m t.tmp
""")
    # ---------------------------------------------------------------- stats (tinp:tmp cur, after up/apply)
    ap = ["execute unless score @s t.qc matches 1.. run return 0"]
    for stat, fld in (("sp", "sp"), ("spa", "spa"), ("rng", "steps"), ("rl", "rl")):
        lines = []
        for (s, name), fx in EFFECTS.items():
            if fx.get(stat):
                si, o = SLOTS.index(s), OPTS[s].index(name)
                op = "add" if fx[stat] > 0 else "remove"
                lines.append(f"execute if score @s t.q{si} matches {o} run scoreboard players {op} #ap t.tmp {abs(fx[stat])}")
        ap += ["scoreboard players set #ap t.tmp 100"] + lines + \
              [f"execute unless score #ap t.tmp matches 100 run function tinp:att/scale {{f:\"{fld}\"}}"]
    # magazine size (percent, rounded away from 0, at least one round), damage (dmg and head), pierce
    for stat in ("mag", "dmg"):
        lines = []
        for (s, name), fx in EFFECTS.items():
            if fx.get(stat):
                si, o = SLOTS.index(s), OPTS[s].index(name)
                lines.append(f"execute if score @s t.q{si} matches {o} run scoreboard players set #ap t.tmp {fx[stat]}")
        ap += ["scoreboard players set #ap t.tmp 0"] + lines
        if stat == "mag":
            ap += ["execute unless score #ap t.tmp matches 0 run function tinp:att/magp"]
        else:
            ap += ["execute unless score #ap t.tmp matches 0 run scoreboard players add #ap t.tmp 100",
                   'execute unless score #ap t.tmp matches 0 run function tinp:att/scale {f:"dmg"}',
                   'execute unless score #ap t.tmp matches 0 run function tinp:att/scale {f:"head"}']
    for (s, name), fx in EFFECTS.items():
        for k in ("pc", "pel"):
            if fx.get(k):
                si, o = SLOTS.index(s), OPTS[s].index(name)
                ap.append(f"execute if score @s t.q{si} matches {o} run function tinp:att/addf {{f:\"{k}\",n:{fx[k]}}}")
    p.fn("att/apply", "\n".join(ap))
    p.fn("att/addf", """
$execute store result score #v t.tmp run data get storage tinp:tmp cur.$(f)
$scoreboard players add #v t.tmp $(n)
$execute store result storage tinp:tmp cur.$(f) int 1 run scoreboard players get #v t.tmp
""")
    p.fn("att/scale", """
$execute store result score #v t.tmp run data get storage tinp:tmp cur.$(f)
execute if score #v t.tmp matches ..0 run return 0
scoreboard players operation #v t.tmp *= #ap t.tmp
scoreboard players operation #v t.tmp /= #100 t.c
execute if score #v t.tmp matches ..0 run scoreboard players set #v t.tmp 1
$execute store result storage tinp:tmp cur.$(f) int 1 run scoreboard players get #v t.tmp
""")
    # magazine: + #ap percent rounded up (at least +1), or - #ap percent rounded down (at least 1 round left)
    p.fn("att/magp", """
execute store result score #v t.tmp run data get storage tinp:tmp cur.mag
execute if score #v t.tmp matches ..0 run return 0
scoreboard players operation #o t.tmp = #v t.tmp
scoreboard players operation #o t.tmp *= #ap t.tmp
execute if score #ap t.tmp matches 1.. run scoreboard players add #o t.tmp 99
scoreboard players operation #o t.tmp /= #100 t.c
execute if score #ap t.tmp matches 1.. if score #o t.tmp matches ..0 run scoreboard players set #o t.tmp 1
scoreboard players operation #v t.tmp += #o t.tmp
execute if score #v t.tmp matches ..0 run scoreboard players set #v t.tmp 1
execute store result storage tinp:tmp cur.mag int 1 run scoreboard players get #v t.tmp
""")
    # aiming slows a gun with a long barrel / high optic (t.qm percent, set in att/changed): gun/scope_on / unscope
    p.fn("att/aim_on", """
execute store result storage tinp:tmp am.a float 0.01 run scoreboard players get @s t.qm
function tinp:att/aim_m with storage tinp:tmp am
""")
    p.fn("att/aim_m", "$attribute @s minecraft:movement_speed modifier add tinp:att_aim $(a) add_multiplied_total")
    p.fn("att/kick", """
scoreboard players operation #k t.tmp *= @s t.qv
scoreboard players operation #k t.tmp /= #100 t.c
scoreboard players operation #ky t.tmp *= @s t.qh
scoreboard players operation #ky t.tmp /= #100 t.c
""")
    # suppressor: a third of the volume and of the hearing distance (16 blocks -> 6)
    p.fn("att/sound_s", """
execute if score #pl t.tmp matches 2.. run return run playsound minecraft:entity.generic.explode player @a[distance=..6] ~ ~ ~ 0.17 1.7
$execute if score #dmg t.tmp matches 150.. run return run playsound minecraft:entity.firework_rocket.blast player @a[distance=..8] ~ ~ ~ 0.47 $(pit)
$playsound minecraft:entity.firework_rocket.blast player @a[distance=..6] ~ ~ ~ 0.27 $(pit)
$playsound minecraft:block.note_block.snare player @a[distance=..6] ~ ~ ~ 0.1 $(pit)
""")
    # ---------------------------------------------------------------- putting attachments on
    # every way an attachment goes on a gun ends here. A perk and a magazine attachment never go together: a perk is
    # refused while the gun has a magazine attachment and the other way round (the dialogs check first and say why)
    pbits = " ".join(f"q{b}" for b in BITS["perk"])
    p.fn("att/put", "\n".join([
        "$execute unless items entity @s $(loc) *[minecraft:custom_data~{pa:1b}] run item modify entity @s $(loc) tinp:att/init",
        "$execute unless items entity @s $(loc) *[minecraft:custom_data~{pa2:1b}] run item modify entity @s $(loc) tinp:att/init2",
        "$scoreboard players set #psi t.tmp $(si)",
        "$scoreboard players set #po t.tmp $(o)"] +
        [f"$execute if score #psi t.tmp matches {SLOTS.index('mag')} if score #po t.tmp matches 1.. if items entity @s $(loc) *[minecraft:custom_data~{{q{b}:1b}}] run return 0"
         for b in BITS["perk"]] +
        [f"$execute if score #psi t.tmp matches {SLOTS.index('perk')} if score #po t.tmp matches 1.. if items entity @s $(loc) *[minecraft:custom_data~{{q{b}:1b}}] run return 0"
         for b in BITS["mag"]] +
        ["$item modify entity @s $(loc) tinp:att/m$(si)$(o)"]))
    names = {}
    for si, s in enumerate(SLOTS):
        for o in range(len(OPTS[s])):
            names[(si, o)] = T(p, "att.none", "기본", "Default") if o == 0 else T(p, f"att.o.{s}{o}", *OPT_KO[(s, OPTS[s][o])])
    slot_name = {si: T(p, f"att.s.{s}", *SLOT_KO[s]) for si, s in enumerate(SLOTS)}
    msg_put = p.t("att.msg.put", "🔧 %s: %s", "🔧 %s: %s")
    say = []
    for (si, o), nm in names.items():
        say.append(f'execute if score #si t.tmp matches {si} if score #o t.tmp matches {o} run tellraw @s ' +
                   comp({"translate": msg_put, "fallback": "🔧 %s: %s", "color": "green", "with": [dict(slot_name[si], color="gray"), dict(nm, color="aqua")]}))
    p.fn("att/say", "\n".join(say))
    # ---- inventory menu (t.buy 6000 + 20 x slot + option; 6099 = all back to default)
    msg_nogun = T(p, "att.msg.nogun", "부착물을 달 총을 손에 들어 주세요", "Hold the gun you want to change", color="red")
    msg_br = T(p, "att.msg.br", "결투전에서는 🔧 메뉴로 부착물을 바꿀 수 없어요 · 상자나 봇에게서 나온 부착물 아이템을 손에 들고 우클릭하면 핫바의 총에 달 수 있어요",
               "In battle royale the 🔧 menu can't change attachments · hold an attachment item from a crate or a bot and right-click to put it on a gun in your hotbar", color="red")
    msg_no = T(p, "att.msg.no", "이 총에는 달 수 없는 부착물이에요", "This gun can't take that attachment", color="red")
    msg_same = T(p, "att.msg.same", "이미 달려 있어요", "Already on", color="gray")
    p.fn("att/menu_set", f"""
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..{GUN_HI} run return run tellraw @s {comp(msg_nogun)}
execute if score #skfix t.sys matches 1 if data storage tinp:map cur{{kind:"b"}} run return run tellraw @s {comp(msg_br)}
execute if score #b t.tmp matches 6099 run return run function tinp:att/menu_clear
scoreboard players operation #si t.tmp = #b t.tmp
scoreboard players remove #si t.tmp 6000
scoreboard players operation #o t.tmp = #si t.tmp
scoreboard players operation #si t.tmp /= #20 t.c
scoreboard players operation #o t.tmp %= #20 t.c
execute store result storage tinp:tmp at.si int 1 run scoreboard players get #si t.tmp
execute store result storage tinp:tmp at.o int 1 run scoreboard players get #o t.tmp
execute store result storage tinp:tmp at.id int 1 run scoreboard players get @s t.held
data modify storage tinp:tmp at.loc set value "weapon.mainhand"
function tinp:att/menu_set_m with storage tinp:tmp at
""")
    p.fn("att/menu_set_m", f"""
$execute store result score #al t.tmp run data get storage tinp:db w[$(id)].f$(si)[$(o)]
execute unless score #al t.tmp matches 1 run return run tellraw @s {comp(msg_no)}
$execute store result score #old t.tmp run data get entity @s SelectedItem.components."minecraft:custom_data".p$(si)
execute if score #old t.tmp = #o t.tmp run return run function tinp:att/reopen1
execute store result score #cm t.tmp run data get entity @s SelectedItem.components."minecraft:custom_data".p{SLOTS.index("mag")}
execute store result score #cp t.tmp run data get entity @s SelectedItem.components."minecraft:custom_data".p{SLOTS.index("perk")}
execute if function tinp:att/conflict run return run function tinp:att/reopen1
function tinp:att/put with storage tinp:tmp at
function tinp:att/say
playsound minecraft:block.chain.place player @s ~ ~ ~ 0.8 1.4
function tinp:buy/dlg_later {{k:16}}
""")
    p.fn("att/reopen1", "scoreboard players operation @s t.qs = #si t.tmp\nfunction tinp:buy/dlg_later {k:17}")
    # perk <-> magazine attachment: #si / #o = the pick, #cm / #cp = the gun's magazine / perk now; 1 = refused (said why)
    p.fn("att/conflict", "\n".join([
        f"execute if score #si t.tmp matches {SLOTS.index('mag')} if score #o t.tmp matches 1.. if score #cp t.tmp matches 1.. run return run function tinp:att/conflict_m",
        f"execute if score #si t.tmp matches {SLOTS.index('perk')} if score #o t.tmp matches 1.. if score #cm t.tmp matches 1.. run return run function tinp:att/conflict_p",
        "return 0"]))
    p.fn("att/conflict_m", "tellraw @s " + comp(T(p, "att.msg.byperk", "퍼크를 단 총에는 탄창 부착물을 달 수 없어요 (퍼크를 먼저 빼 주세요)", "A gun with a perk can't take a magazine attachment (remove the perk first)", color="red")) + "\nreturn 1")
    p.fn("att/conflict_p", "tellraw @s " + comp(T(p, "att.msg.bymag", "탄창 부착물을 단 총에는 퍼크를 달 수 없어요 (탄창을 기본으로 바꿔 주세요)", "A gun with a magazine attachment can't take a perk (set the magazine back to default)", color="red")) + "\nreturn 1")
    clear_lines = ["data modify storage tinp:tmp at.loc set value \"weapon.mainhand\""]
    for si, s in enumerate(SLOTS):
        clear_lines.append(f"function tinp:att/put {{loc:\"weapon.mainhand\",si:{si},o:0}}")
    p.fn("att/menu_clear", "\n".join(
        ["execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{pa:1b}] run return run tellraw @s " + comp(msg_same)] +
        clear_lines + ["tellraw @s " + comp(T(p, "att.msg.clear", "🔧 모든 부착물을 뺐어요", "🔧 All attachments removed", color="green")),
                       "playsound minecraft:block.chain.break player @s ~ ~ ~ 0.8 1.2",
                       "function tinp:buy/dlg_later {k:16}"]))
    # the dialogs are built in build_ui (categorized, dynamic)
    build_ui(p)
    # ---- attachment items (battle royale): right-click -> the guns in the hotbar that can take it (t.buy 6200 + slot)
    info = []
    for (s, o), iid in ITEM_IDS.items():
        info.append(f"execute if score @s t.qi matches {iid} run scoreboard players set #si t.tmp {SLOTS.index(s)}")
        info.append(f"execute if score @s t.qi matches {iid} run scoreboard players set #o t.tmp {o}")
    p.fn("att/iinfo", "scoreboard players set #si t.tmp -1\n" + "\n".join(info) +
         "\nexecute store result storage tinp:tmp at.si int 1 run scoreboard players get #si t.tmp"
         "\nexecute store result storage tinp:tmp at.o int 1 run scoreboard players get #o t.tmp")
    msg_gone = T(p, "att.msg.gone", "부착물 아이템을 손에 든 채로 골라 주세요", "Keep the attachment item in your hand while choosing", color="red")
    MAGI, PERKI = SLOTS.index("mag"), SLOTS.index("perk")
    p.fn("att/item_use", "\n".join([
        "scoreboard players operation @s t.qi = @s t.held",
        "function tinp:att/iinfo",
        "execute if score #si t.tmp matches ..-1 run return run tellraw @s " + comp(msg_gone),
        "data modify storage tinp:tmp at.acts set value []",
        "scoreboard players set #nsame t.tmp 0",
        "scoreboard players set #nconf t.tmp 0",
        "scoreboard players set #ninv t.tmp 0"] +
        [f"function tinp:att/ichk {{k:{k}}}" for k in range(9)] +
        ["execute if data storage tinp:tmp at.acts[0] run return run function tinp:att/item_dlg with storage tinp:tmp at"] +
        [f"function tinp:att/ichk_inv {{k:{k}}}" for k in range(9, 36)] +
        ["function tinp:att/item_fail"]))
    # hotbar slot k: a gun that can take the item -> a button; same attachment already on -> #nsame; perk / magazine
    # conflict -> #nconf; other guns are skipped
    p.fn("att/ichk", f"""
$execute unless items entity @s hotbar.$(k) *[minecraft:custom_data~{{tg:1b}}] run return 0
$execute store result score #id t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".tw
execute unless score #id t.tmp matches 1..119 unless score #id t.tmp matches 252..{GUN_HI} run return 0
execute store result storage tinp:tmp at.id int 1 run scoreboard players get #id t.tmp
$data modify storage tinp:tmp at.k set value $(k)
$scoreboard players set #c t.tmp $(k)
scoreboard players add #c t.tmp 1
execute store result storage tinp:tmp at.n int 1 run scoreboard players get #c t.tmp
scoreboard players add #c t.tmp 6199
execute store result storage tinp:tmp at.c int 1 run scoreboard players get #c t.tmp
function tinp:att/ichk2 with storage tinp:tmp at
""")
    p.fn("att/ichk2", f"""
$execute store result score #al t.tmp run data get storage tinp:db w[$(id)].f$(si)[$(o)]
execute unless score #al t.tmp matches 1 run return 0
$execute store result score #old t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".p$(si)
execute if score #old t.tmp = #o t.tmp run return run scoreboard players add #nsame t.tmp 1
$execute store result score #cm t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".p{MAGI}
$execute store result score #cp t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".p{PERKI}
execute if function tinp:att/conflict_q run return run scoreboard players add #nconf t.tmp 1
$data modify storage tinp:tmp at.key set from storage tinp:db w[$(id)].key
function tinp:att/ichk3 with storage tinp:tmp at
""")
    p.fn("att/ichk3", """
$data modify storage tinp:tmp at.acts append value {label:[{text:"$(n). ",color:"gray"},{translate:"tinp.w.$(key)",color:"gold"}],width:200,action:{type:"minecraft:run_command",command:"/trigger t.buy set $(c)"}}
""")
    # the rest of the inventory (Slot 9..35): only counts guns that could take it (#ninv) for the message
    p.fn("att/ichk_inv", f"""
$execute store result score #id t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".tw
execute unless score #id t.tmp matches 1..119 unless score #id t.tmp matches 252..{GUN_HI} run return 0
execute store result storage tinp:tmp at.id int 1 run scoreboard players get #id t.tmp
function tinp:att/ichk_inv2 with storage tinp:tmp at
""")
    p.fn("att/ichk_inv2", """
$execute store result score #al t.tmp run data get storage tinp:db w[$(id)].f$(si)[$(o)]
execute if score #al t.tmp matches 1 run scoreboard players add #ninv t.tmp 1
""")
    p.fn("att/conflict_q", "\n".join([
        f"execute if score #si t.tmp matches {MAGI} if score #o t.tmp matches 1.. if score #cp t.tmp matches 1.. run return 1",
        f"execute if score #si t.tmp matches {PERKI} if score #o t.tmp matches 1.. if score #cm t.tmp matches 1.. run return 1",
        "return 0"]))
    # nothing to choose: say why (chat + action bar + a short "no" sound)
    m_byperk = T(p, "att.msg.hbyperk", "핫바의 총에 퍼크가 달려 있어 탄창 부착물을 달 수 없어요 (퍼크를 먼저 빼 주세요)",
                 "The gun in your hotbar has a perk, so it can't take a magazine attachment (remove the perk first)", color="red")
    m_bymag = T(p, "att.msg.hbymag", "핫바의 총에 탄창 부착물이 달려 있어 퍼크를 달 수 없어요 (탄창을 기본으로 바꿔 주세요)",
                "The gun in your hotbar has a magazine attachment, so it can't take a perk (set the magazine back to default)", color="red")
    m_same = T(p, "att.msg.hsame", "달 수 있는 핫바의 총에 이미 이 부착물이 달려 있어요", "The guns in your hotbar that can take this already have it", color="yellow")
    m_inv = T(p, "att.msg.inv", "달 수 있는 총이 인벤토리에 있어요 · 핫바로 옮겨 주세요", "A gun that can take this is in your inventory · move it to the hotbar", color="yellow")
    m_none = T(p, "att.msg.nofit", "이 부착물을 달 수 있는 총이 없어요", "You have no gun that can take this", color="red")
    a_conf = T(p, "att.ab.conf", "✖ 퍼크와 탄창 부착물은 함께 달 수 없어요", "✖ A perk and a magazine attachment don't go together", color="red")
    a_same = T(p, "att.ab.same", "✖ 이미 달려 있어요", "✖ Already on", color="yellow")
    a_inv = T(p, "att.ab.inv", "✖ 달 수 있는 총을 핫바로 옮겨 주세요", "✖ Move a gun that can take it to your hotbar", color="yellow")
    a_none = T(p, "att.ab.none", "✖ 달 수 있는 총이 없어요", "✖ No gun can take this", color="red")
    p.fn("att/item_fail", "\n".join([
        "playsound minecraft:block.note_block.bass player @s ~ ~ ~ 1 0.6",
        f"execute if score #nconf t.tmp matches 1.. if score #si t.tmp matches {MAGI} run tellraw @s " + comp(m_byperk),
        f"execute if score #nconf t.tmp matches 1.. if score #si t.tmp matches {PERKI} run tellraw @s " + comp(m_bymag),
        "execute if score #nsame t.tmp matches 1.. run tellraw @s " + comp(m_same),
        "execute if score #ninv t.tmp matches 1.. run tellraw @s " + comp(m_inv),
        "execute if score #nconf t.tmp matches 1.. run return run title @s actionbar " + comp(a_conf),
        "execute if score #nsame t.tmp matches 1.. run return run title @s actionbar " + comp(a_same),
        "execute if score #ninv t.tmp matches 1.. run return run title @s actionbar " + comp(a_inv),
        "tellraw @s " + comp(m_none),
        "function tinp:att/fits_say",
        "title @s actionbar " + comp(a_none)]))
    p.fn("att/fits_say", "\n".join(
        f"execute if score @s t.qi matches {iid} run return run tellraw @s " + comp(fits_line(p, s, o))
        for (s, o), iid in ITEM_IDS.items()))
    close = T(p, "ui.close", "닫기", "Close", color="gray")
    ititle = T(p, "att.ui.ititle", "🔧 어느 총에 달까요?", "🔧 Which gun?", bold=True, color="aqua")
    ibody = T(p, "att.ui.ibody", "핫바 번호 · 총 이름 · 원래 달려 있던 부착물은 아이템으로 돌려받아요",
              "Hotbar number · gun · the attachment it had comes back as an item", color="gray")
    p.fn("att/item_dlg", "$dialog show @s {type:\"minecraft:multi_action\",title:" + comp(ititle) +
         ",body:[{type:\"minecraft:plain_message\",width:320,contents:" + comp(ibody) + "}],columns:1,pause:false,"
         "after_action:\"close\",can_close_with_escape:true,actions:$(acts),exit_action:{label:" + comp(close) + ",width:200}}")
    p.fn("att/item_apply", f"""
execute unless score @s t.held = @s t.qi run return run tellraw @s {comp(msg_gone)}
execute unless score @s t.held matches {ITEM_LO}..{ITEM_HI} run return run tellraw @s {comp(msg_gone)}
function tinp:att/iinfo
execute if score #si t.tmp matches ..-1 run return run tellraw @s {comp(msg_gone)}
scoreboard players operation #k t.tmp = #b t.tmp
scoreboard players remove #k t.tmp 6200
execute store result storage tinp:tmp at.k int 1 run scoreboard players get #k t.tmp
function tinp:att/item_apply_m with storage tinp:tmp at
""")
    p.fn("att/item_apply_m", f"""
$execute unless items entity @s hotbar.$(k) *[minecraft:custom_data~{{tg:1b}}] run return run tellraw @s {comp(msg_no)}
$execute store result score #id t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".tw
execute unless score #id t.tmp matches 1..119 unless score #id t.tmp matches 252..{GUN_HI} run return run tellraw @s {comp(msg_no)}
execute store result storage tinp:tmp at.id int 1 run scoreboard players get #id t.tmp
$data modify storage tinp:tmp at.loc set value "hotbar.$(k)"
function tinp:att/item_apply2 with storage tinp:tmp at
""")
    back = ["execute if score #old t.tmp matches 0 run return 0"]
    for (s, o), iid in ITEM_IDS.items():
        back.append(f"execute if score #si t.tmp matches {SLOTS.index(s)} if score #old t.tmp matches {o} run function tinp:att/give {{i:{iid}}}")
    p.fn("att/give_old", "\n".join(back))
    p.fn("att/give", "$function tinp:att/g$(i)")
    for (s, o), iid in ITEM_IDS.items():
        p.fn(f"att/g{iid}", f"give @s {item_string(p, s, o)} 1")
        p.fn(f"br/l{iid}", f"$item replace block $(x) $(y) $(z) container.$(s) with {item_string(p, s, o)} 1")
    p.fn("att/item_apply2", f"""
$execute store result score #al t.tmp run data get storage tinp:db w[$(id)].f$(si)[$(o)]
execute unless score #al t.tmp matches 1 run return run tellraw @s {comp(msg_no)}
$execute store result score #old t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".p$(si)
execute if score #old t.tmp = #o t.tmp run return run tellraw @s {comp(msg_same)}
$execute store result score #cm t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".p{SLOTS.index("mag")}
$execute store result score #cp t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".p{SLOTS.index("perk")}
execute if function tinp:att/conflict run return 0
function tinp:att/put with storage tinp:tmp at
item modify entity @s weapon.mainhand tinp:att/dec
function tinp:att/give_old
function tinp:att/say
playsound minecraft:block.chain.place player @s ~ ~ ~ 0.8 1.4
""")
    # ---- battle royale loot: 7% of the crate rolls (br/roll) are one of the 16 attachment items
    loot_ids = [iid for (s_, o_), iid in ITEM_IDS.items() if (s_, OPTS[s_][o_]) not in BR_EXCLUDE and s_ != "perk"]
    perk_ids = [iid for (s_, o_), iid in ITEM_IDS.items() if (s_, OPTS[s_][o_]) not in BR_EXCLUDE and s_ == "perk"]
    p.fn("att/loot", "\n".join(
        ["execute store result score #ar t.tmp run random value 1..100",
         f"execute if score #ar t.tmp matches ..{BR_PERK_PCT} run return run function tinp:att/loot_perk",
         f"execute store result score #ar t.tmp run random value 0..{len(loot_ids) - 1}"] +
        [f"execute if score #ar t.tmp matches {i} run data modify storage tinp:tmp lt.id set value {iid}" for i, iid in enumerate(loot_ids)]))
    p.fn("att/loot_perk", "\n".join(
        [f"execute store result score #ar t.tmp run random value 0..{len(perk_ids) - 1}"] +
        [f"execute if score #ar t.tmp matches {i} run data modify storage tinp:tmp lt.id set value {iid}" for i, iid in enumerate(perk_ids)]))
    # 질풍 perk (t.q5 2, gun/shoot -> #pk): 35% on a hit, enemies within 3.5 blocks of the target are pushed 1.2 blocks
    # away from it (players of the shooter's team #steam and the shooter are left alone)
    p.fn("att/gale", """
execute store result score #gr t.tmp run random value 1..100
execute if score #gr t.tmp matches 36.. run return 0
tag @s add t.galec
particle minecraft:gust ~ ~1 ~ 0.6 0.4 0.6 0 3 normal @a
playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 0.7 1.2
execute as @e[tag=t.tgt,tag=!t.galec,tag=!t.shooter,distance=..3.5] run function tinp:att/gale_one
execute as @a[tag=!t.galec,tag=!t.shooter,distance=..3.5,gamemode=!spectator] run function tinp:att/gale_one
tag @s remove t.galec
""")
    p.fn("att/gale_one", """
execute if score #steam t.tmp matches 1.. if score @s t.team = #steam t.tmp run return 0
execute at @s facing entity @e[tag=t.galec,limit=1] feet rotated ~ 0 positioned ^ ^ ^-1.2 if block ~ ~ ~ #minecraft:air if block ~ ~1 ~ #minecraft:air run tp @s ~ ~0.2 ~
""")
    # ---- 2026-12-24 night perks (dp_core gun/shoot · shot/hit · gun/fire, #pk = the shooter's perk)
    # precision: head x1.3, body x0.9 (as the shooter, before the pellets)
    p.fn("att/pk_prec", """
scoreboard players set #k t.tmp 13
scoreboard players operation #head t.tmp *= #k t.tmp
scoreboard players set #k t.tmp 10
scoreboard players operation #head t.tmp /= #k t.tmp
scoreboard players set #k t.tmp 9
scoreboard players operation #dmg t.tmp *= #k t.tmp
scoreboard players set #k t.tmp 10
scoreboard players operation #dmg t.tmp /= #k t.tmp
""")
    # momentum: +4% per hitting shot in a row (t.mom 0..5), a miss / reload resets
    p.fn("att/pk_mom", """
scoreboard players operation #k t.tmp = @s t.mom
scoreboard players set #c t.tmp 4
scoreboard players operation #k t.tmp *= #c t.tmp
scoreboard players add #k t.tmp 100
scoreboard players operation #dmg t.tmp *= #k t.tmp
scoreboard players operation #head t.tmp *= #k t.tmp
scoreboard players set #c t.tmp 100
scoreboard players operation #dmg t.tmp /= #c t.tmp
scoreboard players operation #head t.tmp /= #c t.tmp
""")
    p.fn("att/pk_mom_after", """
execute if score #anyhit t.tmp matches 0 run return run scoreboard players set @s t.mom 0
execute if score @s t.mom matches ..4 run scoreboard players add @s t.mom 1
""")
    # executioner (as a player target): health under 30% of max -> damage x1.4
    p.fn("att/pk_exec", """
execute store result score #hp t.tmp run data get entity @s Health 10
execute store result score #mx t.tmp run attribute @s minecraft:max_health get 3
execute unless score #hp t.tmp < #mx t.tmp run return 0
scoreboard players set #k t.tmp 14
scoreboard players operation #d t.tmp *= #k t.tmp
scoreboard players set #k t.tmp 10
scoreboard players operation #d t.tmp /= #k t.tmp
particle minecraft:crit ~ ~1 ~ 0.3 0.4 0.3 0.2 10 normal @a
""")
    # frost (as the target): slow 2 s, every 4th hit freezes 2 s
    p.fn("att/pk_frost", """
effect give @s minecraft:slowness 2 1 true
scoreboard players add @s t.fzh 1
execute if score @s t.fzh matches ..3 run return 0
scoreboard players set @s t.fzh 0
effect give @s minecraft:slowness 2 6 true
particle minecraft:snowflake ~ ~1 ~ 0.4 0.6 0.4 0.05 20 normal @a
playsound minecraft:block.glass.break player @a ~ ~ ~ 0.8 1.6
""")
    # stun: 15% for 0.5 s (t.stun, the same as the stun weapons)
    p.fn("att/pk_shock", """
execute store result score #k t.tmp run random value 1..100
execute if score #k t.tmp matches 16.. run return 0
scoreboard players set @s t.stun 10
particle minecraft:electric_spark ~ ~1 ~ 0.3 0.5 0.3 0.2 10 normal @a
""")
    # leech (as the shooter): 15% of the damage dealt (#dlh, 0.1 HP) builds up; every 4 HP heals
    p.fn("att/pk_leech", """
scoreboard players set #k t.tmp 15
scoreboard players operation #dlh t.tmp *= #k t.tmp
scoreboard players set #k t.tmp 100
scoreboard players operation #dlh t.tmp /= #k t.tmp
scoreboard players operation @s t.lch += #dlh t.tmp
execute if score @s t.lch matches 40.. run effect give @s minecraft:instant_health 1 0 true
execute if score @s t.lch matches 40.. run scoreboard players remove @s t.lch 40
execute if score @s t.lch matches 40.. run scoreboard players set @s t.lch 39
""")
    # blast (at / as the target): 25% of the shot's damage to the other enemies within 2.5 blocks (team rule in arc_hit)
    p.fn("att/pk_blast", """
scoreboard players operation #d t.tmp = #dmg t.tmp
scoreboard players set #k t.tmp 25
scoreboard players operation #d t.tmp *= #k t.tmp
scoreboard players set #k t.tmp 100
scoreboard players operation #d t.tmp /= #k t.tmp
particle minecraft:explosion ~ ~1 ~ 0 0 0 0 1 normal @a
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.5 1.6
execute as @e[tag=t.tgt,tag=!t.hit,tag=!t.shooter,distance=0.1..2.5] at @s run function tinp:shot/arc_hit
""")
    # knockback (as the target): pushed 1 block away from the shooter if there is room
    p.fn("att/pk_knock", """
execute at @s facing entity @e[tag=t.shooter,limit=1] feet rotated ~ 0 positioned ^ ^ ^-1 if block ~ ~ ~ #minecraft:air if block ~ ~1 ~ #minecraft:air run tp @s ~ ~0.1 ~
""")
    # spin-up (as the shooter, after the fire delay is set): -8% per shot held, up to -40%
    p.fn("att/pk_spin", """
execute if score @s t.spu matches ..4 run scoreboard players add @s t.spu 1
scoreboard players operation #k t.tmp = @s t.spu
scoreboard players set #c t.tmp 8
scoreboard players operation #k t.tmp *= #c t.tmp
scoreboard players set #c t.tmp 100
scoreboard players operation #c t.tmp -= #k t.tmp
scoreboard players operation @s t.cd *= #c t.tmp
scoreboard players set #c t.tmp 100
scoreboard players operation @s t.cd /= #c t.tmp
execute if score @s t.cd matches ..0 run scoreboard players set @s t.cd 1
""")
    # scavenger (aug/onkill, as the killer holding the gun): 30% of a magazine to the reserve (at least 1)
    p.fn("att/pk_scav", f"""
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..{GUN_HI} run return 0
execute store result storage tinp:tmp sv.id int 1 run scoreboard players get @s t.held
function tinp:att/pk_scav_m with storage tinp:tmp sv
""")
    p.fn("att/pk_scav_m", """
$execute store result score #k t.tmp run data get storage tinp:db w[$(id)].mag 0.3
execute if score #k t.tmp matches ..0 run scoreboard players set #k t.tmp 1
$scoreboard players operation @s t.r$(id) += #k t.tmp
playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 0.7 1.6
""")
    # ---- 2026-12-24 night special weapons (weapons.SPEC_RANGE)
    p.fn("att/sp_pull", """
execute at @s facing entity @e[tag=t.shooter,limit=1] feet rotated ~ 0 positioned ^ ^ ^1.5 if block ~ ~ ~ #minecraft:air if block ~ ~1 ~ #minecraft:air run tp @s ~ ~0.1 ~
particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.5 0.3 0.05 20 normal @a
""")
    p.fn("att/sp_pan", """
scoreboard players set #k t.tmp 3
scoreboard players operation #d t.tmp *= #k t.tmp
scoreboard players set #k t.tmp 4
scoreboard players operation #d t.tmp /= #k t.tmp
playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.3 2
""")
    # ---- random gear modes: 0..2 random attachments on each gun in hotbar 0..3 (att/rand_all)
    rnd = []
    for k in range(4):
        rnd.append(f"function tinp:att/rand_slot {{k:{k}}}")
    p.fn("att/rand_all", "\n".join(rnd))
    p.fn("att/rand_slot", f"""
$execute unless items entity @s hotbar.$(k) *[minecraft:custom_data~{{tg:1b}}] run return 0
$execute if items entity @s hotbar.$(k) *[minecraft:custom_data~{{pa:1b}}] run return 0
$execute store result score #id t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".tw
execute unless score #id t.tmp matches 1..119 unless score #id t.tmp matches 252..{GUN_HI} run return 0
execute store result storage tinp:tmp at.id int 1 run scoreboard players get #id t.tmp
$data modify storage tinp:tmp at.loc set value "hotbar.$(k)"
execute store result score #rn t.tmp run random value 0..2
execute if score #rn t.tmp matches 1.. run function tinp:att/rand_one
execute if score #rn t.tmp matches 2.. run function tinp:att/rand_one
""")
    p.fn("att/rand_one", """
execute store result storage tinp:tmp at.si int 1 run random value 0..5
function tinp:att/rand_one_m with storage tinp:tmp at
""")
    # a random allowed option of slot at.si (db l<si> = the allowed options, n<si> = how many)
    p.fn("att/rand_one_m", """
$execute store result score #al t.tmp run data get storage tinp:db w[$(id)].n$(si)
execute if score #al t.tmp matches ..0 run return 0
scoreboard players remove #al t.tmp 1
execute store result storage tinp:tmp at.hi int 1 run scoreboard players get #al t.tmp
function tinp:att/rand_o with storage tinp:tmp at
function tinp:att/put with storage tinp:tmp at
""")
    p.fn("att/rand_o", """
$execute store result storage tinp:tmp at.ix int 1 run random value 0..$(hi)
function tinp:att/rand_pick with storage tinp:tmp at
""")
    p.fn("att/rand_pick", "$data modify storage tinp:tmp at.o set from storage tinp:db w[$(id)].l$(si)[$(ix)]")
    # ---- kits (team match / bomb, 스킬 돌파전): fixed attachments on the primary (hotbar.1)
    from dp_modes import KITS, SKB_KITS
    prim = {k[0]: k[4] for k in KITS}
    prim.update({k[0]: k[5] for k in SKB_KITS})
    for n, lst in KIT_ATT.items():
        w = BY_ID[prim[n]]
        al = allowed(w)
        lines = []
        for s, name in lst:
            o = OPTS[s].index(name)
            assert ok(al, s, o) and o, (n, w.key, s, name)
            lines.append(f"function tinp:att/put {{loc:\"hotbar.1\",si:{SLOTS.index(s)},o:{o}}}")
        # the player's armory setup for this gun (arm/apply in give/w) wins over the kit default
        p.fn(f"att/kit{n}", "execute if items entity @s hotbar.1 *[minecraft:custom_data~{pa:1b}] run return 0\n" + "\n".join(lines))
    build_armory(p)


# ================================================================== armory (무기고, 2026-12-24 user request)
# Each player's saved attachment setup per gun: storage tinp:arm p<t.pid>.w<id> = the packed code (same bits as
# custom_data q0..q12). Every give/w<id> of an eligible gun calls arm/apply (not in battle royale games, not while
# #armno t.sys is 1 = 저격수 대결). Kits and random-gear attachments only go on guns without one (no pa:1b).
# Dialogs: tinp:armory (classes) -> armory_c_<class> (guns) -> armory_w_<key> (slot options, t.buy 20000 + 100 id +
# 20 slot + option; +98 show, +99 clear); 6098 saves the held gun's attachments.
BR_EXCLUDE = [("optic", "x2"), ("grip", "large"), ("muzzle", "ext"),          # 2026-12-24 first set
              ("optic", "x4"), ("optic", "x6"), ("optic", "x8"), ("mag", "drum"), ("grip", "bipod"), ("mag", "ap"),
              ("perk", "inf"), ("perk", "multi"),
              ("perk", "leech"), ("perk", "exec"), ("perk", "blast")]          # 2026-12-24 night: the strong new perks
BR_PERK_PCT = 12             # share of the attachment drops that are perks (rarer than the rest)
ARM_BASE = 20000


def build_armory(p):
    from pack import T, comp
    from dp_modes import btn, dbtn
    from weapons import CLASS_KO, GUN_HI
    close = T(p, "ui.close", "닫기", "Close", color="gray")
    body = T(p, "arm.ui.body", "총마다 부착물을 정해 두면, 게임에서 그 총을 받을 때 그대로 달려 나와요 (결투전 · 저격수 대결 빼고)",
             "Set attachments per gun: whenever a game gives you that gun it comes with them (not in battle royale or the sniper duel)",
             color="gray")

    def dlg(t, acts, cols):
        return {"type": "minecraft:multi_action", "title": t,
                "body": [{"type": "minecraft:plain_message", "contents": body, "width": 320}],
                "columns": cols, "pause": False, "after_action": "close", "can_close_with_escape": True,
                "actions": acts, "exit_action": {"label": close, "width": 200}}
    title = T(p, "arm.ui.title", "🗄 무기고", "🗄 Armory", bold=True, color="gold")
    classes = [c for c in ("pistol", "smg", "rifle", "dmr", "sniper", "shotgun", "lmg") if any(w.cls == c for w in ELIGIBLE)]
    from weapons import CLASS_ORDER
    # 2026-12-24 (user request "카테고리화"): classes -> the gun list (dynamic, ★ = saved) -> the gun's screen (build_ui)
    main = [btn({"translate": f"tinp.cls.{c}", "fallback": CLASS_KO[c], "color": "gold"}, f"/trigger t.buy set {UI_CLS + CLASS_ORDER.index(c)}", width=150)
            for c in classes]
    main.append(btn(T(p, "arm.ui.save", "손에 든 총 설정을 저장", "Save the held gun's setup", color="aqua"), "/trigger t.buy set 6098",
                    T(p, "arm.ui.save_tip", "지금 손에 든 총의 부착물을 그 총의 무기고 설정으로", "Stores the attachments of the gun in your hand"),
                    width=150))
    p.json("data/tinp/dialog/armory.json", dlg(title, main, 2))
    # ---- code <-> slot options (#ac <-> #a0..#a4)
    dec = []
    for si, s in enumerate(SLOTS):
        dec += [f"scoreboard players set #a{si} t.tmp 0"]
        for k, pos in enumerate(BITS[s]):
            dec += ["scoreboard players operation #db t.tmp = #ac t.tmp"]
            if pos:
                dec += [f"scoreboard players operation #db t.tmp /= #{1 << pos} t.c"]
            dec += ["scoreboard players operation #db t.tmp %= #2 t.c"]
            if k:
                dec += [f"scoreboard players operation #db t.tmp *= #{1 << k} t.c"]
            dec += [f"scoreboard players operation #a{si} t.tmp += #db t.tmp"]
    p.fn("arm/decode", "\n".join(dec))
    enc = ["scoreboard players set #ac t.tmp 0"]
    for si, s in enumerate(SLOTS):
        for k, pos in enumerate(BITS[s]):
            enc += [f"scoreboard players operation #ae t.tmp = #a{si} t.tmp"]
            if k:
                enc += [f"scoreboard players operation #ae t.tmp /= #{1 << k} t.c"]
            enc += ["scoreboard players operation #ae t.tmp %= #2 t.c",
                    f"scoreboard players set #aw t.tmp {1 << pos}",
                    "scoreboard players operation #ae t.tmp *= #aw t.tmp",
                    "scoreboard players operation #ac t.tmp += #ae t.tmp"]
    p.fn("arm/encode", "\n".join(enc))
    # ---- give: the player's setup on the given gun
    p.fn("arm/apply", """
execute if score #armno t.sys matches 1 run return 0
execute if score #skfix t.sys matches 1 if data storage tinp:map cur{kind:"b"} run return 0
execute store result storage tinp:tmp ar.pid int 1 run scoreboard players get @s t.pid
$data modify storage tinp:tmp ar.id set value $(id)
$data modify storage tinp:tmp ar.loc set value "$(loc)"
function tinp:arm/apply_m with storage tinp:tmp ar
""")
    put = ["data modify storage tinp:tmp at.loc set from storage tinp:tmp ar.loc"]
    for si in range(len(SLOTS)):
        put += [f"data modify storage tinp:tmp at.si set value {si}",
                f"execute store result storage tinp:tmp at.o int 1 run scoreboard players get #a{si} t.tmp",
                "function tinp:att/put with storage tinp:tmp at"]
    p.fn("arm/apply_m", "\n".join([
        "$execute unless data storage tinp:arm p$(pid).w$(id) run return 0",
        "$execute store result score #ac t.tmp run data get storage tinp:arm p$(pid).w$(id)",
        "function tinp:arm/decode"] + put))
    # ---- dialog clicks
    msg_ok = T(p, "arm.msg.saved", "🗄 무기고에 저장했어요", "🗄 Saved to the armory", color="green")
    msg_clr = T(p, "arm.msg.cleared", "🗄 이 총의 무기고 설정을 지웠어요", "🗄 Armory setup of this gun cleared", color="yellow")
    msg_no = T(p, "att.msg.no", "이 총에는 달 수 없는 부착물이에요", "This gun can't take that attachment", color="red")
    msg_nogun = T(p, "arm.msg.nogun", "무기고에 저장할 총을 손에 들어 주세요", "Hold the gun you want to save", color="red")
    p.fn("arm/set", f"""
scoreboard players operation #x t.tmp = #b t.tmp
scoreboard players remove #x t.tmp {ARM_BASE}
scoreboard players operation #ai t.tmp = #x t.tmp
scoreboard players set #cw t.tmp 200
scoreboard players operation #ai t.tmp /= #cw t.tmp
scoreboard players operation #x t.tmp %= #cw t.tmp
scoreboard players operation #si t.tmp = #x t.tmp
scoreboard players operation #si t.tmp /= #20 t.c
scoreboard players operation #o t.tmp = #x t.tmp
scoreboard players operation #o t.tmp %= #20 t.c
execute store result storage tinp:tmp ar.pid int 1 run scoreboard players get @s t.pid
execute store result storage tinp:tmp ar.id int 1 run scoreboard players get #ai t.tmp
execute store result storage tinp:tmp ar.si int 1 run scoreboard players get #si t.tmp
execute store result storage tinp:tmp ar.o int 1 run scoreboard players get #o t.tmp
scoreboard players operation @s t.qa = #ai t.tmp
execute if score #x t.tmp matches 199 run return run function tinp:arm/clear with storage tinp:tmp ar
execute if score #x t.tmp matches 198 run return run function tinp:buy/dlg_later {{k:20}}
execute if score #x t.tmp matches 190..196 run scoreboard players operation @s t.qs = #x t.tmp
execute if score #x t.tmp matches 190..196 run scoreboard players remove @s t.qs 190
execute if score #x t.tmp matches 190..196 run return run function tinp:buy/dlg_later {{k:21}}
execute unless score #ai t.tmp matches 1..119 unless score #ai t.tmp matches 252..{GUN_HI} run return 0
function tinp:arm/set_m with storage tinp:tmp ar
""")
    p.fn("arm/set_m", f"""
$execute store result score #al t.tmp run data get storage tinp:db w[$(id)].f$(si)[$(o)]
execute unless score #al t.tmp matches 1 run return run tellraw @s {comp(msg_no)}
scoreboard players set #ac t.tmp 0
$execute store result score #ac t.tmp run data get storage tinp:arm p$(pid).w$(id)
function tinp:arm/decode
scoreboard players operation #cm t.tmp = #a""" + str(SLOTS.index("mag")) + """ t.tmp
scoreboard players operation #cp t.tmp = #a""" + str(SLOTS.index("perk")) + """ t.tmp
execute if function tinp:att/conflict run return run function tinp:arm/reopen
""" + "\n".join(f"execute if score #si t.tmp matches {si} run scoreboard players operation #a{si} t.tmp = #o t.tmp" for si in range(len(SLOTS))) + """
function tinp:arm/encode
$execute store result storage tinp:arm p$(pid).w$(id) int 1 run scoreboard players get #ac t.tmp
playsound minecraft:block.chain.place player @s ~ ~ ~ 0.8 1.4
function tinp:buy/dlg_later {k:20}
""")
    p.fn("arm/clear", f"""
$data remove storage tinp:arm p$(pid).w$(id)
tellraw @s {comp(msg_clr)}
function tinp:buy/dlg_later {{k:20}}
""")
    hdr = p.t("arm.msg.head", "🗄 무기고 · %s", "🗄 Armory · %s")
    show = ["scoreboard players set #ac t.tmp 0",
            "$execute store result score #ac t.tmp run data get storage tinp:arm p$(pid).w$(id)",
            "function tinp:arm/decode",
            "$data modify storage tinp:tmp ar.key set from storage tinp:db w[$(id)].key",
            "function tinp:arm/show_h with storage tinp:tmp ar"]
    for si, s in enumerate(SLOTS):
        for o in range(len(OPTS[s])):
            nm = T(p, "att.none", "기본", "Default", color="dark_gray") if o == 0 else T(p, f"att.o.{s}{o}", *OPT_KO[(s, OPTS[s][o])], color="aqua")
            show.append(f"execute if score #a{si} t.tmp matches {o} run tellraw @s " +
                        comp([{"text": "  "}, T(p, f"att.s.{s}", *SLOT_KO[s], color="gray"), {"text": ": ", "color": "dark_gray"}, nm]))
    p.fn("arm/show", "\n".join(show))
    p.fn("arm/show_h", "$tellraw @s {\"translate\":\"" + hdr + "\",\"fallback\":\"🗄 무기고 · %s\",\"color\":\"gold\",\"with\":[{\"translate\":\"tinp.w.$(key)\"}]}")
    p.fn("arm/reopen", "scoreboard players operation @s t.qs = #si t.tmp\nfunction tinp:buy/dlg_later {k:21}")
    get = "\n".join(f"execute store result score #a{si} t.tmp run data get entity @s SelectedItem.components.\"minecraft:custom_data\".p{si}" for si in range(len(SLOTS)))
    p.fn("arm/save_held", f"""
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..{GUN_HI} run return run tellraw @s {comp(msg_nogun)}
execute store result storage tinp:tmp ar.pid int 1 run scoreboard players get @s t.pid
execute store result storage tinp:tmp ar.id int 1 run scoreboard players get @s t.held
{get}
function tinp:arm/encode
function tinp:arm/save_m with storage tinp:tmp ar
tellraw @s {comp(msg_ok)}
function tinp:arm/show with storage tinp:tmp ar
""")
    p.fn("arm/save_m", "$execute store result storage tinp:arm p$(pid).w$(id) int 1 run scoreboard players get #ac t.tmp")
    # ---- 저격수 대결 (mode pack snp_kit, #armno 1): the sniper always has a scope (its own, else a random optic
    # attachment) and random options on its other slots
    p.fn("att/snp", f"""
$execute unless items entity @s hotbar.$(k) *[minecraft:custom_data~{{tg:1b}}] run return 0
$execute store result score #id t.tmp run data get entity @s Inventory[{{Slot:$(k)b}}].components."minecraft:custom_data".tw
execute unless score #id t.tmp matches 1..119 unless score #id t.tmp matches 252..{GUN_HI} run return 0
execute store result storage tinp:tmp at.id int 1 run scoreboard players get #id t.tmp
$data modify storage tinp:tmp at.loc set value "hotbar.$(k)"
function tinp:att/snp_m with storage tinp:tmp at
""")
    lines = ["$execute store result score #sc t.tmp run data get storage tinp:db w[$(id)].scope"]
    for si in range(len(SLOTS)):
        lines += [f"data modify storage tinp:tmp at.si set value {si}",
                  f"$execute store result score #al t.tmp run data get storage tinp:db w[$(id)].n{si}"]
        if si == 2:                                  # optic: always one when the gun has no drawn scope
            lines += ["execute if score #sc t.tmp matches 1.. run scoreboard players set #al t.tmp 0",
                      "execute if score #al t.tmp matches 1.. run scoreboard players remove #al t.tmp 1",
                      "execute store result storage tinp:tmp at.hi int 1 run scoreboard players get #al t.tmp",
                      "execute if score #sc t.tmp matches ..0 if data storage tinp:db w[$(id)].l2[0] run function tinp:att/rand_o with storage tinp:tmp at".replace("w[$(id)]", "w[$(id)]")]
            lines[-1] = "$" + lines[-1]
            lines += ["$execute if score #sc t.tmp matches ..0 if data storage tinp:db w[$(id)].l2[0] run function tinp:att/put with storage tinp:tmp at"]
        elif SLOTS[si] == "perk":                    # perk: rare (1 in 8), never with a magazine attachment (att/put)
            lines += ["execute store result score #pr t.tmp run random value 1..8",
                      "execute unless score #pr t.tmp matches 1 run scoreboard players set #al t.tmp 0",
                      "execute if score #al t.tmp matches 1.. run scoreboard players remove #al t.tmp 1",
                      "execute store result storage tinp:tmp at.hi int 1 run scoreboard players get #al t.tmp",
                      "execute if score #pr t.tmp matches 1 run function tinp:att/rand_o with storage tinp:tmp at",
                      "execute if score #pr t.tmp matches 1 run function tinp:att/put with storage tinp:tmp at"]
        else:                                        # other slots: none or one of the allowed options
            lines += ["execute store result storage tinp:tmp at.hi int 1 run scoreboard players get #al t.tmp",
                      "execute if score #al t.tmp matches 1.. run function tinp:att/rand_o0 with storage tinp:tmp at"]
    p.fn("att/snp_m", "\n".join(lines))
    p.fn("att/rand_o0", """
$execute store result score #ix t.tmp run random value 0..$(hi)
execute if score #ix t.tmp matches 0 run return 0
scoreboard players remove #ix t.tmp 1
execute store result storage tinp:tmp at.ix int 1 run scoreboard players get #ix t.tmp
function tinp:att/rand_pick with storage tinp:tmp at
function tinp:att/put with storage tinp:tmp at
""")


# ================================================================== categorized dialogs (2026-12-24 user request
# "UI가 직관적이게 카테고리화"): one main screen per gun (current choice of every slot, locked slots with the reason, the
# resulting magazine / reload / recoil / spread / range / zoom) and one screen per slot (✔ current, effect tooltips,
# perk ↔ magazine conflicts). Mode 1 = the gun in the hand (🔧 menu, applied at once), mode 2 = the armory (saved).
# Codes: mode 1 6000 + 20 slot + option (set), 6150 + slot (slot screen), 6160 (main); mode 2 ARM_BASE + 200 id +
# 20 slot + option (set), +190 + slot (slot screen), +198 (main), +199 (clear); 6170 + class (armory gun list).
# Screens open 3 ticks after the click (buy/dlg_later: 16 / 17 / 20 / 21 / 22), so the click is never swallowed.
UI_MAIN1, UI_SLOT1, UI_CLS = 6160, 6150, 6170
LOCK_KO = {"cls": ("이 종류의 총은 못 닮", "This class can't take it"),
           "supp": ("일체형 소음기", "Built-in suppressor"),
           "barrel": ("이 총열에는 못 닮", "This barrel can't take it"),
           "bull": ("불펍 — 몸체가 개머리판", "Bullpup — the receiver is the stock")}
ZOOM_KO = {0: ("없음", "none"), 1: ("1.8배", "1.8x"), 2: ("3.5배", "3.5x"), 3: ("1.35배 레드닷", "1.35x red dot"),
           4: ("1.1배 홀로", "1.1x holo"), 5: ("1.25배", "1.25x"), 6: ("1.5배", "1.5x"), 7: ("2배", "2x"), 8: ("3배", "3x"),
           9: ("4배", "4x"), 10: ("6배", "6x"), 11: ("8배", "8x"), 12: ("1.15배 리플렉스", "1.15x reflex")}


def lock_reason(w, s):
    """why a slot is locked on this gun (key of LOCK_KO)"""
    E, A = anchor(w)
    if s == "muzzle" and (w.fx == "silent" or A.get("muz") == "supp" or "supp" in _spec(w).get("ex", ())):
        return "supp"
    if s == "muzzle" and A.get("bar") in ("twin", "rotary", "bigrotary", "rails"):
        return "barrel"
    if s == "stock" and A.get("lay") in ("bull", "p90"):
        return "bull"
    return "cls"


def build_ui(p):
    from pack import T, comp
    from weapons import GUN_HI, CLASS_ORDER, CLASS_KO
    close = comp(T(p, "ui.close", "닫기", "Close", color="gray"))
    # ---- tables for the dialogs (tinp:db): slot names asn[si], option names an[si][o], effects afx[si][o]
    asn = [T(p, f"att.s.{s}", *SLOT_KO[s], color="gold") for s in SLOTS]
    an, afx = [], []
    for si, s in enumerate(SLOTS):
        an.append([T(p, "att.none", "기본", "Default", color="gray")] +
                  [T(p, f"att.o.{s}{o}", *OPT_KO[(s, OPTS[s][o])], color="aqua") for o in range(1, len(OPTS[s]))])
        afx.append([T(p, "att.ui.none_tip", "원래 모델 그대로 · 효과 없음", "The gun as drawn · no effect", color="gray")] +
                   [T(p, f"att.fx.{s}{o}", *OPT_FX[(s, OPTS[s][o])], color="green") for o in range(1, len(OPTS[s]))])
    zoom = [T(p, f"att.zoom.{lv}", *ZOOM_KO[lv], color="white") for lv in range(13)]
    for k, (ko, en) in LOCK_KO.items():
        T(p, f"att.lock.{k}", ko, en)
    p.fn("att/ui_tables", "\n".join([
        f"data modify storage tinp:db asn set value {comp(asn)}",
        f"data modify storage tinp:db an set value {comp(an)}",
        f"data modify storage tinp:db afx set value {comp(afx)}",
        f"data modify storage tinp:db zoom set value {comp(zoom)}"]))
    # ---- current options -> #a0..#a5 (mode 1: the held gun, mode 2: the stored code)
    p.fn("att/ui_cur1", "\n".join(
        f'execute store result score #a{si} t.tmp run data get entity @s SelectedItem.components."minecraft:custom_data".p{si}'
        for si in range(len(SLOTS))))
    p.fn("arm/ui_cur2", """
scoreboard players set #ac t.tmp 0
$execute store result score #ac t.tmp run data get storage tinp:arm p$(pid).w$(id)
function tinp:arm/decode
""")
    msg_nogun = T(p, "att.msg.nogun", "부착물을 달 총을 손에 들어 주세요", "Hold the gun you want to change", color="red")
    # ---- open requests (from a button: wait 3 ticks)
    msg_br2 = T(p, "att.msg.br", "결투전에서는 🔧 메뉴로 부착물을 바꿀 수 없어요 · 상자나 봇에게서 나온 부착물 아이템을 손에 들고 우클릭하면 핫바의 총에 달 수 있어요",
                "In battle royale the 🔧 menu can't change attachments · hold an attachment item from a crate or a bot and right-click to put it on a gun in your hotbar", color="red")
    msg_br_short = T(p, "att.msg.br_short", "결투전: 부착물 아이템을 들고 우클릭", "Battle royale: hold an attachment item and right-click", color="gold")
    # 2026-12-24 (user report "결투전에서 파츠 장착이 안 됨"): during a battle royale game the 🔧 screens no longer open
    # (the option click was refused with a chat line only) - the way that works there is said at once
    p.fn("att/ui_req", f"""
execute if score #skfix t.sys matches 1 if data storage tinp:map cur{{kind:"b"}} run title @s actionbar {comp(msg_br_short)}
execute if score #skfix t.sys matches 1 if data storage tinp:map cur{{kind:"b"}} run return run tellraw @s {comp(msg_br2)}
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..{GUN_HI} run return run tellraw @s {comp(msg_nogun)}
execute if score #b t.tmp matches {UI_MAIN1} run return run function tinp:buy/dlg_later {{k:16}}
scoreboard players operation @s t.qs = #b t.tmp
scoreboard players remove @s t.qs {UI_SLOT1}
function tinp:buy/dlg_later {{k:17}}
""")
    p.fn("arm/cls_req", f"""
scoreboard players operation @s t.qs = #b t.tmp
scoreboard players remove @s t.qs {UI_CLS}
function tinp:buy/dlg_later {{k:22}}
""")
    # ---- mode setup -> ui {mode,id,pid,key,ci,cb} then the builders
    p.fn("att/ui_main1", f"""
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..{GUN_HI} run return run tellraw @s {comp(msg_nogun)}
data modify storage tinp:tmp ui set value {{mode:1}}
execute store result storage tinp:tmp ui.id int 1 run scoreboard players get @s t.held
function tinp:att/ui_cur1
function tinp:att/ui_main with storage tinp:tmp ui
""")
    p.fn("att/ui_slot1", f"""
execute unless score @s t.held matches 1..119 unless score @s t.held matches 252..{GUN_HI} run return run tellraw @s {comp(msg_nogun)}
data modify storage tinp:tmp ui set value {{mode:1}}
execute store result storage tinp:tmp ui.id int 1 run scoreboard players get @s t.held
execute store result storage tinp:tmp ui.si int 1 run scoreboard players get @s t.qs
function tinp:att/ui_cur1
function tinp:att/ui_slot with storage tinp:tmp ui
""")
    for nm, fnx in (("main", "ui_main"), ("slot", "ui_slot")):
        p.fn(f"arm/ui_{nm}2", "\n".join([
            "data modify storage tinp:tmp ui set value {mode:2}",
            "execute store result storage tinp:tmp ui.id int 1 run scoreboard players get @s t.qa",
            "execute store result storage tinp:tmp ui.pid int 1 run scoreboard players get @s t.pid"] +
            (["execute store result storage tinp:tmp ui.si int 1 run scoreboard players get @s t.qs"] if nm == "slot" else []) +
            ["function tinp:arm/ui_cur2 with storage tinp:tmp ui",
             f"function tinp:att/{fnx} with storage tinp:tmp ui"]))
    # ---- main screen
    stats_key = p.t("att.ui.stats", "탄창 %s · 장전 %s.%s초 · 반동 위 %s%% 옆 %s%% · 퍼짐 %s / 조준 %s · 사거리 %s칸 · 배율 %s",
                    "Mag %s · reload %s.%ss · recoil up %s%% side %s%% · spread %s / aimed %s · range %s · zoom %s")
    conf_mag = T(p, "att.ui.byperk", "  (퍼크와 함께 쓸 수 없음)", "  (not with a perk)", color="red")
    conf_perk = T(p, "att.ui.bymag", "  (탄창 부착물과 함께 쓸 수 없음)", "  (not with a magazine attachment)", color="red")
    mi, pi_ = SLOTS.index("mag"), SLOTS.index("perk")
    main = ["$data modify storage tinp:tmp ui.key set from storage tinp:db w[$(id)].key",
            "$execute store result storage tinp:tmp ui.ci int 1 run data get storage tinp:db w[$(id)].ci",
            "$data modify storage tinp:tmp ui.ck set from storage tinp:db w[$(id)].ck",
            "data modify storage tinp:tmp ui.acts set value []",
            "data modify storage tinp:tmp ui.sum set value []",
            # code base of the slot screens
            "$scoreboard players set #cb t.tmp $(id)",
            "scoreboard players set #cw t.tmp 200",
            "scoreboard players operation #cb t.tmp *= #cw t.tmp",
            f"scoreboard players add #cb t.tmp {ARM_BASE + 190}",
            f"execute if score #ui_m t.tmp matches 0 run scoreboard players set #cb t.tmp {UI_SLOT1}",
            ]
    # (#ui_m is set from $(mode) first)
    main.insert(0, "$scoreboard players set #ui_m t.tmp $(mode)")
    main.insert(1, "scoreboard players remove #ui_m t.tmp 1")
    for si, s in enumerate(SLOTS):
        main += [f"data modify storage tinp:tmp ui.si set value {si}",
                 f"execute store result storage tinp:tmp ui.o int 1 run scoreboard players get #a{si} t.tmp",
                 "scoreboard players operation #c t.tmp = #cb t.tmp",
                 f"scoreboard players add #c t.tmp {si}",
                 "execute store result storage tinp:tmp ui.c int 1 run scoreboard players get #c t.tmp",
                 "function tinp:att/ui_btn with storage tinp:tmp ui"]
        if si == mi:
            main.append(f"execute if score #n t.tmp matches 1.. if score #a{pi_} t.tmp matches 1.. run data modify storage tinp:tmp ui.acts[-1].label[4] set value {comp(conf_mag)}")
        if si == pi_:
            main.append(f"execute if score #n t.tmp matches 1.. if score #a{mi} t.tmp matches 1.. run data modify storage tinp:tmp ui.acts[-1].label[4] set value {comp(conf_perk)}")
    main += ["function tinp:att/ui_stats with storage tinp:tmp ui",
             "execute if score #ui_m t.tmp matches 0 run function tinp:att/ui_tail1",
             "execute if score #ui_m t.tmp matches 1 run function tinp:arm/ui_tail2 with storage tinp:tmp ui",
             "function tinp:att/ui_show with storage tinp:tmp ui"]
    p.fn("att/ui_main", "\n".join(main))
    p.fn("att/ui_btn", """
$execute store result score #n t.tmp run data get storage tinp:db w[$(id)].n$(si)
execute if score #n t.tmp matches 0 run return run function tinp:att/ui_lock with storage tinp:tmp ui
$data modify storage tinp:tmp ui.acts append value {label:[{text:"▸ ",color:"gold"},{text:""},{text:" : ",color:"dark_gray"},{text:""},{text:"   ▶",color:"gray"}],width:300,action:{type:"minecraft:run_command",command:"/trigger t.buy set $(c)"}}
$data modify storage tinp:tmp ui.acts[-1].label[1] set from storage tinp:db asn[$(si)]
$data modify storage tinp:tmp ui.acts[-1].label[3] set from storage tinp:db an[$(si)][$(o)]
$data modify storage tinp:tmp ui.acts[-1].tooltip set from storage tinp:db afx[$(si)][$(o)]
data modify storage tinp:tmp ui.sum append value {text:"\\n"}
$data modify storage tinp:tmp ui.sum append from storage tinp:db asn[$(si)]
data modify storage tinp:tmp ui.sum append value {text:" : ",color:"dark_gray"}
$data modify storage tinp:tmp ui.sum append from storage tinp:db an[$(si)][$(o)]
""")
    p.fn("att/ui_lock", """
$data modify storage tinp:tmp ui.rk set from storage tinp:db w[$(id)].r$(si)
function tinp:att/ui_lock2 with storage tinp:tmp ui
""")
    p.fn("att/ui_lock2", """
$data modify storage tinp:tmp ui.acts append value {label:[{text:"✖ ",color:"dark_gray"},{text:""},{text:" : ",color:"dark_gray"},{translate:"tinp.att.lock.$(rk)",color:"dark_gray"}],width:300,action:{type:"minecraft:run_command",command:"/trigger t.buy set 0"}}
$data modify storage tinp:tmp ui.acts[-1].label[1] set from storage tinp:db asn[$(si)]
data modify storage tinp:tmp ui.acts[-1].label[1].color set value "dark_gray"
""")
    # resulting stats: the gun's stats with the shown options (t.q* swapped in for a moment, then put back)
    swap = []
    for si in range(len(SLOTS)):
        swap += [f"scoreboard players operation #sq{si} t.tmp = @s t.q{si}", f"scoreboard players operation @s t.q{si} = #a{si} t.tmp"]
    back = [f"scoreboard players operation @s t.q{si} = #sq{si} t.tmp" for si in range(len(SLOTS))]
    kick = ["scoreboard players set #pv t.tmp 100", "scoreboard players set #ph t.tmp 100"]
    for (s, name), fx in EFFECTS.items():
        si, o = SLOTS.index(s), OPTS[s].index(name)
        for k, obj in (("v", "#pv"), ("h", "#ph")):
            if fx.get(k):
                kick.append(f"execute if score #a{si} t.tmp matches {o} run scoreboard players {'add' if fx[k] > 0 else 'remove'} {obj} t.tmp {abs(fx[k])}")
    zoom_lines = ["$execute store result score #zl t.tmp run data get storage tinp:db w[$(id)].scope"] + \
        [f"execute if score #a{SLOTS.index('optic')} t.tmp matches {o} run scoreboard players set #zl t.tmp {lv}" for o, lv in OPTIC_SCOPE.items()]
    p.fn("att/ui_stats", "\n".join(
        ["scoreboard players operation #sqc t.tmp = @s t.qc", "scoreboard players set @s t.qc 1"] + swap +
        ["$data modify storage tinp:tmp cur set from storage tinp:db w[$(id)]",
         "function tinp:up/apply", "function tinp:att/apply"] + back +
        ["scoreboard players operation @s t.qc = #sqc t.tmp"] + kick + zoom_lines +
        ["data modify storage tinp:tmp ui.st set value {}",
         "execute store result storage tinp:tmp ui.st.mag int 1 run data get storage tinp:tmp cur.mag",
         "execute store result score #v t.tmp run data get storage tinp:tmp cur.rl",
         "scoreboard players operation #w t.tmp = #v t.tmp",
         "scoreboard players operation #v t.tmp /= #20 t.c",
         "scoreboard players operation #w t.tmp %= #20 t.c",
         "scoreboard players operation #w t.tmp /= #2 t.c",
         "execute store result storage tinp:tmp ui.st.rs int 1 run scoreboard players get #v t.tmp",
         "execute store result storage tinp:tmp ui.st.rd int 1 run scoreboard players get #w t.tmp",
         "execute store result storage tinp:tmp ui.st.pv int 1 run scoreboard players get #pv t.tmp",
         "execute store result storage tinp:tmp ui.st.ph int 1 run scoreboard players get #ph t.tmp",
         "execute store result storage tinp:tmp ui.st.sp int 1 run data get storage tinp:tmp cur.sp",
         "execute store result storage tinp:tmp ui.st.spa int 1 run data get storage tinp:tmp cur.spa",
         "execute store result score #v t.tmp run data get storage tinp:tmp cur.steps",
         "scoreboard players operation #v t.tmp /= #4 t.c",
         "execute store result storage tinp:tmp ui.st.rng int 1 run scoreboard players get #v t.tmp",
         "execute store result storage tinp:tmp ui.st.zl int 1 run scoreboard players get #zl t.tmp",
         "function tinp:att/ui_stats2 with storage tinp:tmp ui.st"]))
    p.fn("att/ui_stats2", "$data modify storage tinp:tmp ui.stats set value {translate:\"" + stats_key +
         "\",color:\"gray\",with:[{text:\"$(mag)\",color:\"white\"},{text:\"$(rs)\",color:\"white\"},{text:\"$(rd)\",color:\"white\"},"
         "{text:\"$(pv)\",color:\"white\"},{text:\"$(ph)\",color:\"white\"},{text:\"$(sp)\",color:\"white\"},{text:\"$(spa)\",color:\"white\"},"
         "{text:\"$(rng)\",color:\"white\"},{text:\"\"}]}\n"
         "$data modify storage tinp:tmp ui.stats.with[8] set from storage tinp:db zoom[$(zl)]")
    clear1 = T(p, "att.ui.clear", "모두 기본으로", "All default", color="red")
    save1 = T(p, "arm.ui.save", "손에 든 총 설정을 저장", "Save the held gun's setup", color="aqua")
    back1 = T(p, "ui.back", "메뉴로", "Back")
    p.fn("att/ui_tail1", "\n".join([
        "data modify storage tinp:tmp ui.acts append value {label:" + comp(clear1) + ",width:300,action:{type:\"minecraft:run_command\",command:\"/trigger t.buy set 6099\"}}",
        "data modify storage tinp:tmp ui.acts append value {label:" + comp(save1) + ",width:300,action:{type:\"minecraft:run_command\",command:\"/trigger t.buy set 6098\"}}",
        "data modify storage tinp:tmp ui.acts append value {label:[{text:\"← \"}," + comp(back1) + "],width:300,action:{type:\"minecraft:run_command\",command:\"/trigger t.menu set 1\"}}",
        "data modify storage tinp:tmp ui.title set value " + comp(T(p, "att.ui.title", "🔧 부착물", "🔧 Attachments", bold=True, color="aqua"))]))
    clear2 = T(p, "arm.ui.clear", "이 총 설정 지우기", "Clear this gun", color="red")
    back2 = T(p, "arm.ui.back_c", "총 목록으로", "Back to guns")
    p.fn("arm/ui_tail2", "\n".join([
        "$scoreboard players set #c t.tmp $(id)",
        "scoreboard players set #cw t.tmp 200",
        "scoreboard players operation #c t.tmp *= #cw t.tmp",
        f"scoreboard players add #c t.tmp {ARM_BASE + 199}",
        "execute store result storage tinp:tmp ui.c int 1 run scoreboard players get #c t.tmp",
        "$scoreboard players set #c t.tmp $(ci)",
        f"scoreboard players add #c t.tmp {UI_CLS}",
        "execute store result storage tinp:tmp ui.cb int 1 run scoreboard players get #c t.tmp",
        "function tinp:arm/ui_tail2b with storage tinp:tmp ui",
        "data modify storage tinp:tmp ui.title set value " + comp(T(p, "arm.ui.title", "🗄 무기고", "🗄 Armory", bold=True, color="gold"))]))
    p.fn("arm/ui_tail2b", "\n".join([
        "$data modify storage tinp:tmp ui.acts append value {label:" + comp(clear2) + ",width:300,action:{type:\"minecraft:run_command\",command:\"/trigger t.buy set $(c)\"}}",
        "$data modify storage tinp:tmp ui.acts append value {label:[{text:\"← \"}," + comp(back2) + "],width:300,action:{type:\"minecraft:run_command\",command:\"/trigger t.buy set $(cb)\"}}"]))
    p.fn("att/ui_show", "$dialog show @s {type:\"minecraft:multi_action\",title:$(title),body:["
         "{type:\"minecraft:plain_message\",width:320,contents:[{translate:\"tinp.w.$(key)\",color:\"gold\",bold:true},{text:\"  ·  \",color:\"dark_gray\"},{translate:\"tinp.cls.$(ck)\",color:\"gray\"}]},"
         "{type:\"minecraft:plain_message\",width:320,contents:{text:\"\",extra:$(sum)}},"
         "{type:\"minecraft:plain_message\",width:320,contents:$(stats)}],"
         "columns:1,pause:false,after_action:\"close\",can_close_with_escape:true,actions:$(acts),exit_action:{label:" + close + ",width:200}}")
    # ---- slot screen
    slot = ["$scoreboard players set #ui_m t.tmp $(mode)", "scoreboard players remove #ui_m t.tmp 1",
            "$data modify storage tinp:tmp ui.key set from storage tinp:db w[$(id)].key",
            "$execute store result storage tinp:tmp ui.ci int 1 run data get storage tinp:db w[$(id)].ci",
            "$data modify storage tinp:tmp ui.ck set from storage tinp:db w[$(id)].ck",
            "data modify storage tinp:tmp ui.acts set value []",
            "$scoreboard players set #usi t.tmp $(si)",
            # current option of this slot and the perk / magazine conflict
            "scoreboard players set #cur t.tmp 0", "scoreboard players set #cf t.tmp 0"]
    for si in range(len(SLOTS)):
        slot.append(f"execute if score #usi t.tmp matches {si} run scoreboard players operation #cur t.tmp = #a{si} t.tmp")
    slot += [f"execute if score #usi t.tmp matches {mi} if score #a{pi_} t.tmp matches 1.. run scoreboard players set #cf t.tmp 1",
             f"execute if score #usi t.tmp matches {pi_} if score #a{mi} t.tmp matches 1.. run scoreboard players set #cf t.tmp 2",
             "data modify storage tinp:tmp ui.cft set value {text:\"\"}",
             f"execute if score #cf t.tmp matches 1 run data modify storage tinp:tmp ui.cft set value {comp(conf_mag)}",
             f"execute if score #cf t.tmp matches 2 run data modify storage tinp:tmp ui.cft set value {comp(conf_perk)}",
             # option code base: mode 1 6000 + 20 slot, mode 2 ARM_BASE + 200 id + 20 slot
             "$scoreboard players set #sb t.tmp $(id)", "scoreboard players set #cw t.tmp 200",
             "scoreboard players operation #sb t.tmp *= #cw t.tmp", f"scoreboard players add #sb t.tmp {ARM_BASE}",
             "execute if score #ui_m t.tmp matches 0 run scoreboard players set #sb t.tmp 6000",
             "scoreboard players operation #cw t.tmp = #usi t.tmp", "scoreboard players operation #cw t.tmp *= #20 t.c",
             "scoreboard players operation #sb t.tmp += #cw t.tmp"]
    for o in range(max(len(v) for v in OPTS.values())):
        slot += [f"$execute store result score #f t.tmp run data get storage tinp:db w[$(id)].f$(si)[{o}]",
                 f"data modify storage tinp:tmp ui.oo set value {o}",
                 "scoreboard players operation #c t.tmp = #sb t.tmp", f"scoreboard players add #c t.tmp {o}",
                 "execute store result storage tinp:tmp ui.c int 1 run scoreboard players get #c t.tmp",
                 f"execute if score #f t.tmp matches 1 run function tinp:att/ui_opt with storage tinp:tmp ui"]
    slot += ["$scoreboard players set #c t.tmp $(id)", "scoreboard players set #cw t.tmp 200",
             "scoreboard players operation #c t.tmp *= #cw t.tmp", f"scoreboard players add #c t.tmp {ARM_BASE + 198}",
             f"execute if score #ui_m t.tmp matches 0 run scoreboard players set #c t.tmp {UI_MAIN1}",
             "execute store result storage tinp:tmp ui.c int 1 run scoreboard players get #c t.tmp",
             "function tinp:att/ui_sback with storage tinp:tmp ui",
             "function tinp:att/ui_sshow with storage tinp:tmp ui"]
    p.fn("att/ui_opt", """
$data modify storage tinp:tmp ui.acts append value {label:[{text:"   "},{text:""},{text:""}],width:300,action:{type:"minecraft:run_command",command:"/trigger t.buy set $(c)"}}
$data modify storage tinp:tmp ui.acts[-1].label[1] set from storage tinp:db an[$(si)][$(oo)]
$data modify storage tinp:tmp ui.acts[-1].tooltip set from storage tinp:db afx[$(si)][$(oo)]
$scoreboard players set #oo t.tmp $(oo)
execute if score #oo t.tmp = #cur t.tmp run data modify storage tinp:tmp ui.acts[-1].label[0] set value {text:"✔ ",color:"green",bold:true}
execute if score #oo t.tmp = #cur t.tmp run data modify storage tinp:tmp ui.acts[-1].label[1].color set value "green"
execute if score #cf t.tmp matches 1.. if score #oo t.tmp matches 1.. run data modify storage tinp:tmp ui.acts[-1].label[1].color set value "dark_gray"
execute if score #cf t.tmp matches 1.. if score #oo t.tmp matches 1.. run data modify storage tinp:tmp ui.acts[-1].label[2] set from storage tinp:tmp ui.cft
""")
    back_s = T(p, "att.ui.back_s", "돌아가기", "Back")
    p.fn("att/ui_sback", "$data modify storage tinp:tmp ui.acts append value {label:[{text:\"← \"}," + comp(back_s) +
         "],width:300,action:{type:\"minecraft:run_command\",command:\"/trigger t.buy set $(c)\"}}")
    hint = T(p, "att.ui.slot_hint", "고르면 바로 바뀌어요 · 버튼에 마우스를 올리면 효과", "Picking applies it at once · hover a button for its effect", color="gray")
    p.fn("att/ui_sshow", "$dialog show @s {type:\"minecraft:multi_action\",title:[{translate:\"tinp.w.$(key)\",color:\"gold\",bold:true},{text:\"  ·  \",color:\"dark_gray\"},{translate:\"tinp.att.s.$(sk)\",color:\"aqua\",bold:true}],"
         "body:[{type:\"minecraft:plain_message\",width:320,contents:" + comp(hint) + "}],"
         "columns:1,pause:false,after_action:\"close\",can_close_with_escape:true,actions:$(acts),exit_action:{label:" + close + ",width:200}}")
    # slot key for the title
    slot_keys = "\n".join(f"execute if score #usi t.tmp matches {si} run data modify storage tinp:tmp ui.sk set value \"{s}\"" for si, s in enumerate(SLOTS))
    p.fn("att/ui_slot", "\n".join(slot[:-2] + [slot_keys] + slot[-2:]))
    # ---- armory gun lists (★ = a saved setup)
    for c in CLASS_ORDER:
        guns = [w for w in ELIGIBLE if w.cls == c]
        if not guns:
            continue
        ci = CLASS_ORDER.index(c)
        lines = ["data modify storage tinp:tmp ui.acts set value []"]
        for w in guns:
            code = ARM_BASE + 200 * w.id + 198
            lines.append(f"$execute if data storage tinp:arm p$(pid).w{w.id} run data modify storage tinp:tmp ui.acts append value "
                         f"{{label:[{{text:\"★ \",color:\"yellow\"}},{{translate:\"tinp.w.{w.key}\",fallback:\"{w.ko}\",color:\"white\"}}],width:150,"
                         f"action:{{type:\"minecraft:run_command\",command:\"/trigger t.buy set {code}\"}}}}")
            lines.append(f"$execute unless data storage tinp:arm p$(pid).w{w.id} run data modify storage tinp:tmp ui.acts append value "
                         f"{{label:{{translate:\"tinp.w.{w.key}\",fallback:\"{w.ko}\",color:\"gray\"}},width:150,"
                         f"action:{{type:\"minecraft:run_command\",command:\"/trigger t.buy set {code}\"}}}}")
        lines.append("data modify storage tinp:tmp ui.acts append value {label:[{text:\"← \"}," + comp(T(p, "arm.ui.back", "무기고로", "Back to armory")) +
                     "],width:150,action:{type:\"minecraft:show_dialog\",dialog:\"tinp:armory\"}}")
        lines.append(f"function tinp:arm/cls_show {{c:\"{c}\"}}")
        p.fn(f"arm/cls_{ci}", "\n".join(lines))
    hint2 = T(p, "arm.ui.cls_hint", "★ = 무기고에 저장한 설정이 있는 총", "★ = a gun with a saved setup", color="gray")
    p.fn("arm/cls_show", "$function tinp:arm/cls_show2 {c:\"$(c)\"}")
    p.fn("arm/cls_show2", "$data modify storage tinp:tmp ui.c set value \"$(c)\"\nfunction tinp:arm/cls_show3 with storage tinp:tmp ui")
    p.fn("arm/cls_show3", "$dialog show @s {type:\"minecraft:multi_action\",title:[{text:\"🗄 \",color:\"gold\"},{translate:\"tinp.cls.$(c)\",color:\"gold\",bold:true}],"
         "body:[{type:\"minecraft:plain_message\",width:320,contents:" + comp(hint2) + "}],"
         "columns:2,pause:false,after_action:\"close\",can_close_with_escape:true,actions:$(acts),exit_action:{label:" + close + ",width:200}}")
    p.fn("arm/cls", "\n".join(
        ["execute store result storage tinp:tmp ui.pid int 1 run scoreboard players get @s t.pid"] +
        [f"execute if score @s t.qs matches {CLASS_ORDER.index(c)} run function tinp:arm/cls_{CLASS_ORDER.index(c)} with storage tinp:tmp ui"
         for c in CLASS_ORDER if any(w.cls == c for w in ELIGIBLE)]))
    # dlg_later dispatcher (buy/dlg_tick: t.dlgk 10..29)
    p.fn("att/dlg", "\n".join([
        "execute if score @s t.dlgk matches 16 run function tinp:att/ui_main1",
        "execute if score @s t.dlgk matches 17 run function tinp:att/ui_slot1",
        "execute if score @s t.dlgk matches 20 run function tinp:arm/ui_main2",
        "execute if score @s t.dlgk matches 21 run function tinp:arm/ui_slot2",
        "execute if score @s t.dlgk matches 22 run function tinp:arm/cls"]))
