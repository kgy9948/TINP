"""Skill weapons (2026-12-14 user request).

1. Models for the skills that are weapons: the skill item in slot 8 / 9 shows a 3D weapon (item model tinp:sk/<key>)
   instead of a vanilla item. Existing weapon skills (MODELLED) keep their behaviour; the new ones (NEW) are weapons
   you draw with one skill charge.
2. Drawn weapons: using the skill spends a charge and loads the weapon (t.swa rounds, t.swt ticks left). While it is
   drawn, holding right-click on the skill item fires it (own fire rate t.swc); it is put away when the rounds or the
   time run out (skill/sw/end). The state belongs to the skill slot: slot 2 keeps it in t.w2a / t.w2t / t.w2c, which
   skill/swap trades like the other slot scores. Kills count as skill kills (tinp:skill damage, kill message).
Models are built with models.py (G, long_gun, pistol): vanilla block textures, one spec per weapon so no two look alike.
"""
from types import SimpleNamespace as NS
import models
from models import G, X, long_gun, pistol, fit

# id, key, ko, en, charges, recharge s, kills, description ko, en,
# weapon: rounds, fire every n ticks, damage, head (0.1 HP), range (blocks), pierce, spread (0.01 deg), pellets,
#         fx (0 / 2 fire / 3 frost / 4 arc / 5 stun), tracer (0, 1 cyan, 2 white, 3 purple), seconds drawn, sound, pitch
NEW = [
    (79, "railgun", "레일건", "Railgun", 2, 45, 6,
     "꺼내면 20초 · 3발 · 160칸을 꿰뚫는 레일 탄 (적 5명 관통 · 피해 14, 머리 22)",
     "Draw for 20 s · 3 shots · rail slugs pierce 5 enemies over 160 blocks (14 damage, 22 head)",
     dict(mag=3, cd=25, d=140, h=220, rng=160, pc=5, sp=0, pel=1, fx=0, tr=1, t=20, snd="minecraft:item.trident.thunder", pit=1.6, scope=2)),
    (80, "minigun", "미니건", "Minigun", 1, 60, 8,
     "꺼내면 15초 · 150발 · 누르고 있으면 쉬지 않고 연사 (한 발 피해 1.6) · 꺼내 든 동안 느려짐",
     "Draw for 15 s · 150 rounds · hold to fire without pause (1.6 per round) · slower while drawn",
     dict(mag=150, cd=1, d=16, h=24, rng=60, pc=1, sp=350, pel=1, fx=0, tr=0, t=15, snd="minecraft:entity.generic.explode", pit=2.0)),
    (81, "flamer", "화염 방사기", "Flamethrower", 2, 45, 6,
     "꺼내면 15초 · 연료 100 · 9칸 앞까지 불길 (피해 0.8씩 + 3초 화상, 3명까지)",
     "Draw for 15 s · 100 fuel · flames reach 9 blocks (0.8 each + 3 s burn, up to 3 enemies)",
     dict(mag=100, cd=2, d=8, h=8, rng=9, pc=3, sp=500, pel=1, fx=2, tr=0, t=15, snd="minecraft:entity.blaze.shoot", pit=1.4)),
    (82, "tesla", "테슬라 건", "Tesla Gun", 2, 45, 6,
     "꺼내면 20초 · 24발 · 맞은 적 주변 5칸의 적 3명에게 전기가 튐 (피해 3.5)",
     "Draw for 20 s · 24 bolts · arcs to 3 enemies within 5 blocks of the target (3.5 damage)",
     dict(mag=24, cd=6, d=35, h=45, rng=30, pc=1, sp=50, pel=1, fx=4, tr=1, t=20, snd="minecraft:entity.lightning_bolt.impact", pit=1.8)),
    (83, "cryo", "냉동 블래스터", "Cryo Blaster", 2, 40, 6,
     "꺼내면 20초 · 30발 · 맞은 적은 2초 동안 크게 느려짐 (피해 3)",
     "Draw for 20 s · 30 shots · targets are slowed hard for 2 s (3 damage)",
     dict(mag=30, cd=5, d=30, h=40, rng=35, pc=1, sp=80, pel=1, fx=3, tr=2, t=20, snd="minecraft:block.glass.break", pit=1.6)),
    (84, "handcannon", "핸드 캐논", "Hand Cannon", 3, 35, 5,
     "꺼내면 20초 · 5발 · 한 발이 아주 강한 권총 (피해 9.5, 머리 15 · 2명 관통)",
     "Draw for 20 s · 5 shots · a very heavy pistol (9.5 damage, 15 head · pierces 2)",
     dict(mag=5, cd=14, d=95, h=150, rng=70, pc=2, sp=30, pel=1, fx=0, tr=0, t=20, snd="minecraft:entity.firework_rocket.blast", pit=0.6)),
    (85, "xbow", "폭발 석궁", "Blast Crossbow", 2, 40, 6,
     "꺼내면 20초 · 화살 5발 · 닿는 곳에서 폭발 (피해 11 · 반경 3칸)",
     "Draw for 20 s · 5 bolts · they explode where they hit (11 damage · radius 3)",
     dict(mag=5, cd=18, d=110, h=110, rng=0, pc=1, sp=0, pel=1, fx=0, tr=0, t=20, snd="minecraft:item.crossbow.shoot", pit=0.8,
          proj=dict(rad=30, spd=30, grav=1))),
    (86, "lrifle", "레이저 소총", "Laser Rifle", 2, 45, 6,
     "꺼내면 20초 · 45발 · 흔들림 없는 빠른 연사 (한 발 피해 2.6, 머리 3.8)",
     "Draw for 20 s · 45 shots · steady fast fire (2.6 per shot, 3.8 head)",
     dict(mag=45, cd=3, d=26, h=38, rng=100, pc=1, sp=15, pel=1, fx=0, tr=3, t=20, snd="minecraft:block.beacon.power_select", pit=2.0)),
    # 2026-12-15 (user request: more skills)
    (87, "plasma", "플라즈마 캐논", "Plasma Cannon", 2, 45, 6,
     "꺼내면 20초 · 4발 · 느리게 곧게 날아가는 플라즈마 구체가 크게 폭발 (피해 14 · 반경 4칸)",
     "Draw for 20 s · 4 shots · a slow, straight plasma orb with a big blast (14 damage · radius 4)",
     dict(mag=4, cd=22, d=140, h=140, rng=0, pc=1, sp=0, pel=1, fx=0, tr=0, t=20, snd="minecraft:block.respawn_anchor.deplete", pit=1.6,
          proj=dict(rad=40, spd=18, grav=0))),
    (88, "nailgun", "네일건", "Nail Gun", 2, 40, 6,
     "꺼내면 20초 · 못 60발 · 빠른 연사 · 못이 2명까지 꿰뚫음 (한 발 피해 1.8)",
     "Draw for 20 s · 60 nails · fast fire · nails pierce 2 enemies (1.8 per nail)",
     dict(mag=60, cd=2, d=18, h=25, rng=40, pc=2, sp=120, pel=1, fx=0, tr=0, t=20, snd="minecraft:block.anvil.place", pit=2.0)),
    (89, "sonic", "음파 캐논", "Sonic Cannon", 2, 40, 6,
     "꺼내면 20초 · 8발 · 18칸 앞까지 음파 · 적 5명 관통 · 맞은 적은 잠깐 기절 (피해 6)",
     "Draw for 20 s · 8 blasts · a sonic wave up to 18 blocks · pierces 5 · stuns briefly (6 damage)",
     dict(mag=8, cd=12, d=60, h=60, rng=18, pc=5, sp=0, pel=1, fx=5, tr=2, t=20, snd="minecraft:entity.warden.sonic_boom", pit=1.4)),
    (90, "harpoon", "작살총", "Harpoon Gun", 2, 40, 6,
     "꺼내면 20초 · 작살 4발 · 50칸 · 3명까지 꿰뚫는 강한 한 발 (피해 12, 머리 18)",
     "Draw for 20 s · 4 harpoons · 50 blocks · a heavy shot that pierces 3 (12 damage, 18 head)",
     dict(mag=4, cd=20, d=120, h=180, rng=50, pc=3, sp=0, pel=1, fx=0, tr=1, t=20, snd="minecraft:item.trident.throw", pit=0.8)),
]
# skill rows for dp_skills.SKILLS (model field = item model id)
ROWS = [(n, key, ko, en, f"tinp:sk/{key}", mx, cd, kills, dko, den) for n, key, ko, en, mx, cd, kills, dko, den, _ in NEW]
# 2026-12-16 (user request): 138 주사위는 굴려졌다 (5 rounds, never reloads; each shot 70 % kills, 30 % leaves the target
# on half a heart .. 2 hearts: skill/s138/half from dmg/apply while #dice t.tmp 1) and 141 묵직한 한방 (the one-shot
# pistol of the 묵직한 한방 mode, weapon 310, as a skill). In SKILLS after skills_v11 (dp_skills), so older numbers keep
# their item ids.
NEW_LATE = [
    (138, "dice", "주사위는 굴려졌다", "The Die Is Cast", 1, 120, 20,
     "꺼내면 120초 · 저격 소총 5발 · 장전 불가 · 한 발마다 70% 확률로 한방, 30% 확률로 체력 반 칸~2칸만 남김",
     "Draw for 120 s · a sniper rifle with 5 rounds · no reload · each shot: 70 % a one-shot kill, 30 % leaves the target on half a heart to 2 hearts",
     dict(mag=5, cd=30, d=9990, h=9990, rng=200, pc=1, sp=0, pel=1, fx=0, tr=1, t=120,
          snd="minecraft:entity.firework_rocket.large_blast", pit=0.6, dice=1, scope=2)),
    (141, "verdict", "묵직한 한방", "Heavy One Shot", 1, 90, 12,
     "꺼내면 30초 · 묵직한 한방 전용 권총 2발 · 5초에 한 발 · 맞으면 피해 999",
     "Draw for 30 s · the Heavy One Shot pistol, 2 rounds · one shot every 5 s · 999 damage",
     dict(mag=2, cd=100, d=9990, h=9990, rng=120, pc=1, sp=0, pel=1, fx=0, tr=0, t=30,
          snd="minecraft:entity.generic.explode", pit=1.6)),
]
ROWS_LATE = [(n, key, ko, en, f"tinp:sk/{key}", mx, cd, kills, dko, den) for n, key, ko, en, mx, cd, kills, dko, den, _ in NEW_LATE]
# 2026-12-17 (user request: more skill weapons, F plays an animation since they never reload). pel > 1 = that many
# rays per shot (each with its own spread). In SKILLS after ROWS_LATE (dp_skills), before the one-use skills_v8.
NEW_LATE2 = [
    (143, "shockgun", "쇼크 샷건", "Shock Shotgun", 2, 45, 6,
     "꺼내면 20초 · 6발 · 한 발에 산탄 7개 · 맞은 적은 잠깐 기절 (산탄 하나 피해 2.2)",
     "Draw for 20 s · 6 shots · 7 pellets per shot · stuns briefly (2.2 per pellet)",
     dict(mag=6, cd=16, d=22, h=30, rng=14, pc=1, sp=600, pel=7, fx=5, tr=2, t=20,
          snd="minecraft:entity.lightning_bolt.thunder", pit=1.8)),
    (144, "frostlance", "서리창 소총", "Frost Lance", 2, 45, 6,
     "꺼내면 20초 · 6발 · 80칸 · 적 3명 관통 · 맞은 적은 크게 느려짐 (피해 8, 머리 12)",
     "Draw for 20 s · 6 shots · 80 blocks · pierces 3 · targets are slowed hard (8 damage, 12 head)",
     dict(mag=6, cd=18, d=80, h=120, rng=80, pc=3, sp=0, pel=1, fx=3, tr=2, t=20,
          snd="minecraft:block.glass.break", pit=0.8, scope=1)),
    (145, "arcsmg", "아크 SMG", "Arc SMG", 2, 40, 6,
     "꺼내면 15초 · 60발 · 아주 빠른 연사 · 맞은 적 주변으로 전기가 튐 (한 발 피해 1.6)",
     "Draw for 15 s · 60 rounds · very fast fire · arcs to enemies near the target (1.6 per round)",
     dict(mag=60, cd=2, d=16, h=22, rng=35, pc=1, sp=140, pel=1, fx=4, tr=1, t=15,
          snd="minecraft:block.beacon.deactivate", pit=2.0)),
    (146, "multigl", "연발 유탄기", "Repeater Launcher", 2, 45, 6,
     "꺼내면 20초 · 유탄 6발 · 포물선으로 날아가 터짐 (피해 9 · 반경 2.6칸)",
     "Draw for 20 s · 6 grenades · lobbed, they explode on impact (9 damage · radius 2.6)",
     dict(mag=6, cd=12, d=90, h=90, rng=0, pc=1, sp=0, pel=1, fx=0, tr=0, t=20,
          snd="minecraft:entity.firework_rocket.launch", pit=0.8, proj=dict(rad=26, spd=22, grav=1))),
    (147, "gilded", "황금 소총", "Gilded Rifle", 2, 50, 7,
     "꺼내면 20초 · 10발 · 반동 없는 강한 한 발 (피해 8.5, 머리 14) · 레드닷 조준",
     "Draw for 20 s · 10 shots · heavy shots with no recoil (8.5 damage, 14 head) · red dot sight",
     dict(mag=10, cd=10, d=85, h=140, rng=90, pc=1, sp=20, pel=1, fx=0, tr=0, t=20,
          snd="minecraft:block.bell.use", pit=1.6, scope=3)),
    (148, "voidbeam", "공허 광선총", "Void Beam", 2, 50, 7,
     "꺼내면 15초 · 30발 · 120칸 · 적 8명까지 꿰뚫는 광선 (한 발 피해 3)",
     "Draw for 15 s · 30 shots · 120 blocks · beams pierce up to 8 enemies (3 per shot)",
     dict(mag=30, cd=4, d=30, h=40, rng=120, pc=8, sp=0, pel=1, fx=0, tr=3, t=15,
          snd="minecraft:block.end_portal_frame.fill", pit=1.4)),
    (149, "siege", "공성 박격포", "Siege Mortar", 1, 60, 8,
     "꺼내면 25초 · 포탄 3발 · 크게 휘어 날아가 아주 크게 폭발 (피해 16 · 반경 4.5칸)",
     "Draw for 25 s · 3 shells · a high arc and a very big blast (16 damage · radius 4.5)",
     dict(mag=3, cd=40, d=160, h=160, rng=0, pc=1, sp=0, pel=1, fx=0, tr=0, t=25,
          snd="minecraft:entity.generic.explode", pit=0.6, proj=dict(rad=45, spd=12, grav=1))),
    (150, "embercaster", "불씨 연사기", "Ember Caster", 2, 40, 6,
     "꺼내면 20초 · 40발 · 빠른 연사 · 맞은 적에게 불을 붙임 · 2명 관통 (한 발 피해 2)",
     "Draw for 20 s · 40 rounds · fast fire · sets targets on fire · pierces 2 (2 per round)",
     dict(mag=40, cd=3, d=20, h=26, rng=30, pc=2, sp=90, pel=1, fx=2, tr=0, t=20,
          snd="minecraft:entity.blaze.shoot", pit=1.8)),
    # 2026-12-17 (user request: "벽을 관통하는 탄 속성을 가진 스킬 무기"): wall = blocks a shot may pass through
    # (shot/step #wp), xray = enemies within 30 blocks glow while it is drawn and held
    (151, "phasebore", "위상 관통 소총", "Phase Bore", 2, 50, 7,
     "꺼내면 20초 · 8발 · 100칸 · 총알이 벽을 3칸까지 뚫고 지나감 · 적 3명 관통 · 손에 든 동안 30칸 안의 적이 발광 (피해 7, 머리 11)",
     "Draw for 20 s · 8 shots · 100 blocks · bullets pass through up to 3 blocks of wall · pierces 3 · enemies within 30 blocks glow while you hold it (7 damage, 11 head)",
     dict(mag=8, cd=16, d=70, h=110, rng=100, pc=3, sp=0, pel=1, fx=0, tr=3, t=20, wall=3, xray=1,
          snd="minecraft:block.respawn_anchor.charge", pit=1.6)),
    # 2026-12-18 (user request: "대규모로 좀 많이"): 166..169
    (166, "frostscat", "빙결 산탄총", "Frost Scattergun", 2, 45, 6,
     "꺼내면 20초 · 6발 · 한 발에 산탄 8개 · 맞은 적은 크게 느려짐 (산탄 하나 피해 2)",
     "Draw for 20 s · 6 shots · 8 pellets per shot · targets are slowed hard (2 per pellet)",
     dict(mag=6, cd=14, d=20, h=28, rng=14, pc=1, sp=650, pel=8, fx=3, tr=2, t=20,
          snd="minecraft:block.glass.break", pit=1.4)),
    (167, "gravcannon", "중력 대포", "Gravity Cannon", 1, 55, 7,
     "꺼내면 20초 · 4발 · 느리게 곧게 날아가 크게 폭발 (피해 12 · 반경 3.5칸)",
     "Draw for 20 s · 4 shots · a slow straight shell with a big blast (12 damage · radius 3.5)",
     dict(mag=4, cd=24, d=120, h=120, rng=0, pc=1, sp=0, pel=1, fx=0, tr=0, t=20,
          snd="minecraft:entity.warden.sonic_charge", pit=1.2, proj=dict(rad=35, spd=10, grav=0))),
    (168, "ghostsmg", "유령 SMG", "Ghost SMG", 2, 45, 6,
     "꺼내면 15초 · 40발 · 빠른 연사 · 총알이 벽을 2칸까지 뚫고 지나감 (한 발 피해 1.8)",
     "Draw for 15 s · 40 rounds · fast fire · bullets pass through up to 2 blocks of wall (1.8 per round)",
     dict(mag=40, cd=2, d=18, h=26, rng=40, pc=1, sp=120, pel=1, fx=0, tr=3, t=15, wall=2,
          snd="minecraft:entity.vex.charge", pit=1.6)),
    (169, "arcsniper", "번개 저격총", "Arc Sniper", 1, 50, 7,
     "꺼내면 20초 · 4발 · 150칸 · 맞은 적 주변으로 전기가 튐 · 2명 관통 (피해 14, 머리 22)",
     "Draw for 20 s · 4 shots · 150 blocks · arcs to enemies near the target · pierces 2 (14 damage, 22 head)",
     dict(mag=4, cd=24, d=140, h=220, rng=150, pc=2, sp=0, pel=1, fx=4, tr=1, t=20,
          snd="minecraft:entity.lightning_bolt.impact", pit=1.4, scope=2)),
]
ROWS_LATE2 = [(n, key, ko, en, f"tinp:sk/{key}", mx, cd, kills, dko, den) for n, key, ko, en, mx, cd, kills, dko, den, _ in NEW_LATE2]
NEW_ALL = NEW + NEW_LATE + NEW_LATE2
NEW_BY_N = {r[0]: r[9] for r in NEW_ALL}
# existing skills that are weapons: skill id -> model key (their item model becomes tinp:sk/<key>)
MODELLED = {2: "mlmg", 3: "gl", 26: "barrage", 27: "missile", 28: "flaregun", 63: "atrocket", 67: "pierce",
            70: "pointblank", 71: "dart"}


# ------------------------------------------------------------------ models
def _lg(key, S):
    return long_gun(NS(key=key, cls=S.get("cls", "rifle")), S)


def m_mlmg():
    return _lg("sk_mlmg", dict(cls="lmg", sch="od2", mag="belt", bl=9.0, hgl=5.0, und="bipod", opt="iron",
                               ex=("carry", "shells"), m=dict(acc="gold", metal="steel")))


def m_gl():
    g = G()
    g.octo((X, 9.6), 1.7, -4.5, 3.0, "olive")                                  # fat tube
    g.octo((X, 9.6), 1.85, -4.9, -4.1, "dsteel")
    g.octo((X, 9.6), 1.0, -4.95, -4.9, "blk")
    g.b([6.6, 8.2, 3.0], [9.4, 11.2, 7.0], "dsteel")                            # breech
    g.b([9.4, 9.3, 3.4], [9.6, 10.6, 5.2], "gold")                              # break lever
    g.b([7.5, 11.2, -2.0], [8.5, 11.5, 2.5], "blk")                             # ladder sight
    g.b([7.6, 11.5, 1.6], [8.4, 13.0, 2.0], "dsteel", rot=("x", -20, (X, 11.5, 1.8)))
    g.b([7.7, 12.6, 1.9], [8.3, 12.8, 2.0], "lime", glow=True)
    with g.R("x", -18, (X, 8.2, 7.8)):
        g.b([7.35, 4.8, 7.0], [8.65, 8.2, 8.6], "blk")
    g.b([7.8, 7.0, 5.4], [8.2, 7.3, 7.4], "dsteel")
    g.b([7.4, 7.4, 7.0], [8.6, 10.6, 14.5], "wood", rot=("x", 7, (X, 10.6, 7.0)))    # wood stock
    g.b([7.3, 7.1, 14.3], [8.7, 10.8, 14.9], "blk", rot=("x", 7, (X, 10.6, 7.0)))
    g.b([7.5, 6.0, -3.0], [8.5, 7.9, -1.8], "blk")                              # front grip
    return g.E


def m_barrage():
    g = G()
    g.b([5.2, 7.2, -5.0], [10.8, 12.4, 7.0], "red")                             # rocket pod
    g.b([5.1, 7.1, 6.8], [10.9, 12.5, 7.6], "dsteel")
    g.b([5.1, 7.1, -5.4], [10.9, 12.5, -5.0], "dsteel")
    for x in (6.6, 9.4):
        for y in (8.4, 11.2):
            g.octo((x, y), 1.0, -5.45, -5.4, "blk")
            g.b([x - 0.35, y - 0.35, -5.5], [x + 0.35, y + 0.35, -5.45], "orange", glow=True)
    g.b([5.0, 9.6, -3.0], [5.2, 10.0, 5.0], "yellow")                           # hazard stripes
    g.b([10.8, 9.6, -3.0], [11.0, 10.0, 5.0], "yellow")
    g.b([7.4, 12.4, 0.0], [8.6, 13.6, 4.5], "blk")                             # top handle
    g.b([7.5, 12.6, -0.1], [8.5, 13.4, 0.0], "red", glow=True)
    with g.R("x", -15, (X, 7.2, 4.0)):
        g.b([7.4, 3.8, 3.4], [8.6, 7.2, 4.8], "blk")
    g.b([7.5, 5.0, -2.5], [8.5, 7.2, -1.4], "blk")
    return g.E


def m_missile():
    g = G()
    g.octo((X, 9.7), 1.25, -8.0, 10.0, "lgray")                                 # launch tube
    g.octo((X, 9.7), 1.4, -8.6, -7.6, "dsteel")
    g.octo((X, 9.7), 1.4, 9.6, 10.6, "dsteel")
    g.octo((X, 9.7), 0.6, -8.7, -8.6, "lblue", glow=True)                       # seeker
    g.b([4.6, 8.4, -1.0], [6.4, 12.0, 3.5], "gun")                              # guidance unit with screen
    g.b([4.5, 8.8, 1.0], [4.6, 11.6, 3.2], "lime", glow=True)
    g.b([5.2, 12.0, 0.0], [5.4, 14.5, 0.2], "dsteel")                           # antenna
    g.b([5.1, 14.5, -0.1], [5.5, 14.8, 0.3], "red", glow=True)
    with g.R("x", -15, (X, 8.4, 3.6)):
        g.b([7.4, 5.0, 3.0], [8.6, 8.4, 4.4], "blk")
    g.b([7.5, 5.8, -3.5], [8.5, 8.4, -2.4], "blk")
    g.b([7.6, 11.0, 5.0], [8.4, 11.6, 8.0], "blk")
    return g.E


def m_flaregun():
    g = G()
    g.octo((X, 10.0), 1.25, 1.0, 7.6, "red")                                    # fat flare barrel
    g.octo((X, 10.0), 1.4, 0.6, 1.4, "yellow")
    g.b([7.6, 9.6, 0.55], [8.4, 10.4, 0.6], "orange", glow=True)
    g.b([7.3, 8.4, 7.2], [8.7, 11.0, 10.0], "gold")
    g.b([7.8, 11.0, 8.8], [8.2, 11.8, 9.6], "dsteel")
    with g.R("x", -14, (X, 8.4, 9.0)):
        g.b([7.3, 4.5, 8.2], [8.7, 8.4, 10.0], "red")
        g.b([7.25, 4.3, 8.1], [8.75, 4.6, 10.1], "blk")
    g.b([7.8, 7.1, 6.0], [8.2, 7.4, 8.2], "gold")
    return g.E


def m_atrocket():
    g = G()
    g.octo((X, 9.7), 1.05, -3.0, 13.0, "olive")                                 # outer tube
    g.octo((X, 9.7), 0.9, -9.0, -3.0, "moss")                                   # extended inner tube
    g.octo((X, 9.7), 1.15, -3.4, -2.6, "yellow")
    g.octo((X, 9.7), 1.15, 12.6, 13.4, "blk")
    g.b([7.3, 10.6, -1.0], [8.7, 12.2, -0.6], "blk")                            # pop-up sights
    g.b([7.6, 10.6, 6.0], [8.4, 12.0, 6.4], "blk")
    g.b([7.85, 11.6, -1.05], [8.15, 11.9, -1.0], "red", glow=True)
    g.b([7.6, 10.7, 1.0], [8.4, 11.1, 4.0], "yellow")                          # trigger housing
    g.b([7.4, 7.8, 2.0], [8.6, 8.7, 5.0], "blk")
    g.b([7.5, 6.6, 3.8], [8.5, 7.8, 4.8], "blk", rot=("x", -10, (X, 7.8, 4.3)))
    return g.E


def m_dice():
    # 2026-12-17: was the same white sniper as m_pierce -> red / white casino colours, skeleton stock, big brake
    return _lg("sk_dice", dict(cls="sniper", sch="red", rl=10.0, bl=9.0, hg="mlok", stock="skel", opt="long",
                               ex=("bolt",), muz="bigbrake", m=dict(body="white", hg="red", glow="gold", acc="gold")))


def m_verdict():
    return pistol(NS(key="verdict", cls="pistol"), models.SPEC["verdict"])


def m_pierce():
    return _lg("sk_pierce", dict(cls="sniper", sch="titan", bl=12.0, opt="long", ex=("bolt", "cheek", "glowline"),
                                 muz="comp", und="bipod", m=dict(glow="red")))


def m_pointblank():
    return _lg("sk_pointblank", dict(cls="shotgun", sch="wood", bl=1.2, hgl=3.0, rl=6.0, stock="pad", grip="wood",
                                     ex=("twin", "shells"), m=dict(metal="dsteel", acc="gold")))


def m_dart():
    return pistol(NS(key="sk_dart", cls="pistol"), dict(sch="green", sl=8.4, ext=2.6, ex=("cell", "glowline", "laser"),
                                                        m=dict(slide="lime", frame="blk", acc="green", glow="lime")))


def m_railgun():
    g = G()
    g.b([7.0, 8.2, -1.0], [9.0, 11.0, 9.5], "white")                            # body
    for x0 in (6.4, 9.2):                                                       # twin rails with coils
        g.b([x0, 9.0, -11.0], [x0 + 0.4, 10.6, -1.0], "dsteel")
        for z in (-9.5, -7.0, -4.5, -2.0):
            g.b([x0 - 0.15, 8.9, z], [x0 + 0.55, 10.7, z + 0.6], "lblue", glow=True)
    g.octo((X, 9.8), 0.35, -10.5, -1.0, "gray")
    g.b([7.2, 11.0, 0.5], [8.8, 12.4, 6.0], "blk")                              # scope
    g.b([7.4, 11.2, 0.45], [8.6, 12.2, 0.5], "cyan", glow=True)
    g.octo((X, 6.6), 1.2, 1.0, 6.0, "blue")                                     # power cell
    g.b([7.0, 6.9, 1.2], [9.0, 7.1, 5.8], "lblue", glow=True)
    with g.R("x", -16, (X, 8.2, 8.6)):
        g.b([7.35, 4.8, 7.8], [8.65, 8.2, 9.4], "blk")
    g.b([7.3, 7.6, 9.5], [8.7, 10.8, 15.5], "white", rot=("x", 5, (X, 10.8, 9.5)))
    g.b([7.2, 7.3, 15.3], [8.8, 11.0, 15.9], "blk", rot=("x", 5, (X, 10.8, 9.5)))
    return g.E


def m_minigun():
    g = G()
    for i in range(6):                                                          # six rotating barrels
        import math
        a = i * math.pi / 3
        g.octo((X + 1.05 * math.cos(a), 9.7 + 1.05 * math.sin(a)), 0.38, -12.0, 2.0, "dsteel")
    g.octo((X, 9.7), 1.9, -11.0, -10.2, "gun")
    g.octo((X, 9.7), 1.9, -3.0, -2.2, "gun")
    g.octo((X, 9.7), 2.1, 2.0, 8.0, "gray")                                     # motor housing
    g.b([9.9, 8.6, 3.0], [10.3, 10.8, 7.0], "orange", glow=True)
    g.b([4.2, 6.0, 2.0], [6.2, 10.0, 8.0], "olive")                             # ammo box
    g.b([5.0, 10.0, 3.0], [7.0, 10.6, 5.0], "copper")                          # belt feed
    g.b([7.4, 12.0, 2.0], [8.6, 13.2, 8.0], "blk")                             # carry handle
    g.b([7.4, 11.8, 2.0], [8.6, 12.0, 2.6], "blk")
    g.b([7.4, 11.8, 7.4], [8.6, 12.0, 8.0], "blk")
    with g.R("x", -10, (X, 7.6, 9.0)):
        g.b([7.35, 4.4, 8.2], [8.65, 7.6, 9.8], "blk")
    g.b([7.5, 5.6, -1.0], [8.5, 7.6, 0.2], "blk")
    return g.E


def m_flamer():
    g = G()
    g.b([7.0, 8.6, -2.0], [9.0, 11.0, 9.0], "yellow")                           # body (hazard yellow)
    g.b([6.95, 9.4, 0.0], [9.05, 9.8, 7.0], "blk")
    g.octo((X, 9.8), 0.5, -9.0, -2.0, "dsteel")
    g.octo((X, 9.8), 1.2, -11.0, -9.0, "copper")                               # flared nozzle
    g.octo((X, 9.8), 1.5, -11.6, -11.0, "copper")
    g.b([7.6, 9.4, -11.65], [8.4, 10.2, -11.6], "orange", glow=True)
    for x in (5.4, 10.6):                                                       # twin side tanks
        g.octo((x, 9.6), 1.0, 0.0, 8.0, "red")
        g.octo((x, 9.6), 0.6, -0.4, 0.0, "dsteel")
    g.b([5.4, 10.3, 2.0], [10.6, 10.6, 2.6], "dsteel")
    with g.R("x", -18, (X, 8.6, 8.0)):
        g.b([7.35, 5.0, 7.2], [8.65, 8.6, 8.8], "blk")
    g.b([7.5, 6.4, -6.0], [8.5, 8.6, -5.0], "blk")
    return g.E


def m_tesla():
    g = G()
    g.b([7.0, 8.4, 1.0], [9.0, 11.0, 9.5], "copper")                            # body
    g.octo((X, 9.7), 0.45, -8.0, 1.0, "dsteel")                                 # rod
    for z in (-6.5, -4.5, -2.5, -0.5):                                          # coils
        g.octo((X, 9.7), 1.2, z, z + 0.8, "oxcop")
    g.b([7.2, 8.9, -9.6], [8.8, 10.5, -8.0], "lblue", glow=True)               # emitter orb
    g.b([6.8, 8.7, -9.0], [9.2, 10.7, -8.6], "lblue", glow=True)
    g.b([7.5, 11.0, 2.0], [8.5, 12.8, 3.0], "gold")                            # capacitor
    g.b([7.6, 12.8, 2.1], [8.4, 13.4, 2.9], "lblue", glow=True)
    g.octo((X, 6.8), 1.0, 2.0, 6.0, "lapis")
    with g.R("x", -18, (X, 8.4, 8.6)):
        g.b([7.35, 4.8, 7.8], [8.65, 8.4, 9.4], "blk")
    g.b([7.3, 7.8, 9.5], [8.7, 10.6, 14.0], "oxcop", rot=("x", 6, (X, 10.6, 9.5)))
    return g.E


def m_cryo():
    g = G()
    g.b([7.0, 8.4, -1.0], [9.0, 11.2, 9.0], "white")                            # body
    g.octo((X, 9.8), 0.8, -7.0, -1.0, "lgray")
    g.octo((X, 9.8), 1.4, -9.0, -7.0, "white")                                  # wide muzzle
    g.octo((X, 9.8), 1.0, -9.05, -9.0, "bice", glow=True)
    for z in (-5.5, -3.5):
        g.octo((X, 9.8), 1.05, z, z + 0.4, "ice")
    g.octo((X, 12.4), 0.9, 0.0, 7.0, "bice")                                    # coolant canister on top
    g.b([7.6, 11.2, 1.0], [8.4, 11.6, 6.0], "gray")
    g.b([9.0, 9.6, 1.0], [9.05, 10.2, 8.0], "lblue", glow=True)
    with g.R("x", -18, (X, 8.4, 8.0)):
        g.b([7.35, 4.8, 7.2], [8.65, 8.4, 8.8], "lgray")
    g.b([7.3, 7.8, 9.0], [8.7, 10.8, 13.5], "white", rot=("x", 6, (X, 10.8, 9.0)))
    g.b([7.5, 6.4, -4.0], [8.5, 8.4, -3.0], "gray")
    return g.E


def m_handcannon():
    g = G()
    g.octo((X, 10.2), 0.95, -2.5, 6.0, "gold")                                  # huge barrel
    g.octo((X, 10.2), 1.1, -3.0, -2.2, "dsteel")
    g.octo((X, 10.2), 0.5, -3.05, -3.0, "blk")
    g.b([7.6, 11.1, -1.0], [8.4, 11.4, 5.5], "dsteel")                          # rib
    g.octo((X, 9.6), 1.6, 5.5, 8.5, "dsteel")                                   # cylinder
    for y in (8.4, 10.8):
        g.b([6.35, y - 0.3, 6.0], [6.4, y + 0.3, 8.0], "gold")
        g.b([9.6, y - 0.3, 6.0], [9.65, y + 0.3, 8.0], "gold")
    g.b([7.4, 8.2, 8.5], [8.6, 11.4, 10.2], "dsteel")
    g.b([7.8, 11.4, 9.6], [8.2, 12.2, 10.4], "gold")                            # hammer
    with g.R("x", -20, (X, 8.2, 9.6)):
        g.b([7.3, 4.2, 8.8], [8.7, 8.2, 10.6], "rwood")
        g.b([7.25, 4.0, 8.7], [8.75, 4.3, 10.7], "gold")
    g.b([7.8, 7.0, 7.4], [8.2, 7.3, 9.2], "dsteel")
    return g.E


def m_xbow():
    g = G()
    g.b([7.4, 8.6, -5.0], [8.6, 9.8, 8.0], "rwood")                             # stock
    g.b([7.6, 9.8, -5.0], [8.4, 10.1, 3.0], "dsteel")                           # rail
    for s in (-1, 1):                                                           # swept limbs
        x0 = 8.6 if s > 0 else 2.4
        g.b([x0, 9.1, -5.0], [x0 + 5.0, 9.6, -4.2], "dsteel", rot=("y", 18 * s, (8.0, 9.3, -4.6)))
    g.b([2.6, 9.25, -3.4], [13.4, 9.35, -3.3], "white")                         # string
    g.b([7.9, 10.1, -7.0], [8.1, 10.3, 2.5], "lwood")                           # bolt
    g.b([7.7, 9.95, -8.2], [8.3, 10.45, -7.0], "red")                           # explosive tip
    g.b([7.75, 10.0, -8.25], [8.25, 10.4, -8.2], "orange", glow=True)
    models._OPT.add("scope")
    g.b([7.5, 10.1, 3.5], [8.5, 11.2, 6.0], "blk")                              # scope
    with g.R("x", -18, (X, 8.6, 6.0)):
        g.b([7.35, 5.0, 5.2], [8.65, 8.6, 6.8], "rwood")
    g.b([7.3, 8.0, 8.0], [8.7, 10.0, 13.0], "rwood", rot=("x", 5, (X, 10.0, 8.0)))
    return g.E


def m_laser():
    return _lg("sk_lrifle", dict(cls="rifle", sch="white", lay="bull", blen=13.0, mag="cell", opt="holo", hg="full",
                                hgl=5.0, ex=("glowline", "hgglow", "battery"), m=dict(acc="magenta", glow="magenta", lens="purple")))


def m_plasma():
    g = G()
    g.b([6.6, 8.0, -2.0], [9.4, 11.6, 9.0], "purple")                           # heavy body
    g.b([6.55, 9.4, 0.0], [9.45, 9.8, 8.0], "blk")
    g.octo((X, 9.8), 1.5, -7.0, -2.0, "obsid")                                  # wide emitter barrel
    g.octo((X, 9.8), 1.9, -8.2, -7.0, "amethyst")
    g.b([7.0, 8.8, -8.3], [9.0, 10.8, -8.2], "magenta", glow=True)             # glowing core at the muzzle
    for z in (-6.0, -4.5, -3.0):                                                # cooling fins
        g.b([6.2, 7.9, z], [9.8, 11.7, z + 0.4], "dsteel")
    g.octo((X, 12.3), 0.8, 0.5, 6.5, "magenta", glow=True)                      # plasma tank on top
    g.b([7.6, 11.6, 1.0], [8.4, 11.9, 6.0], "dsteel")
    with g.R("x", -18, (X, 8.0, 8.0)):
        g.b([7.35, 4.6, 7.2], [8.65, 8.0, 8.8], "blk")
    g.b([7.5, 6.2, -1.0], [8.5, 8.0, 0.2], "blk")
    g.b([7.3, 7.6, 9.0], [8.7, 10.8, 13.0], "purple", rot=("x", 6, (X, 10.8, 9.0)))
    return g.E


def m_nailgun():
    g = G()
    g.b([7.0, 8.6, -4.0], [9.0, 11.0, 6.0], "orange")                           # power-tool body
    g.b([7.1, 11.0, -1.0], [8.9, 11.4, 4.0], "blk")
    g.b([7.4, 9.0, -6.5], [8.6, 10.4, -4.0], "dsteel")                          # nose
    g.b([7.6, 9.3, -6.6], [8.4, 10.1, -6.5], "steel")
    g.b([7.2, 5.6, -3.5], [8.8, 8.6, -2.3], "steel")                            # nail strip
    for y in (6.0, 6.6, 7.2, 7.8):
        g.b([7.15, y, -3.4], [8.85, y + 0.2, -2.4], "gray")
    with g.R("x", -14, (X, 8.6, 4.0)):                                          # pistol grip with battery
        g.b([7.35, 5.2, 3.4], [8.65, 8.6, 4.9], "blk")
        g.b([6.9, 4.0, 2.6], [9.1, 5.2, 5.8], "orange")
    g.b([7.8, 7.6, 1.8], [8.2, 8.6, 2.2], "dsteel")
    return g.E


def m_sonic():
    g = G()
    g.b([7.0, 8.4, 0.0], [9.0, 11.2, 9.0], "dsteel")                            # body
    g.octo((X, 9.8), 0.75, -6.6, 0.0, "dsteel")                                 # horn tube (2026-12-17: rings floated)
    for i, z in enumerate((-1.5, -3.0, -4.5, -6.0)):                            # widening horn rings
        r = 1.0 + 0.35 * i
        g.octo((X, 9.8), r, z, z + 0.5, "cyan" if i % 2 else "prism")
    g.octo((X, 9.8), 2.2, -6.6, -6.0, "obsid")
    g.b([7.1, 8.9, -6.65], [8.9, 10.7, -6.6], "lblue", glow=True)
    g.b([9.0, 9.0, 1.0], [9.6, 10.6, 7.0], "cyan", glow=True)                   # side resonator
    g.b([6.4, 9.0, 1.0], [7.0, 10.6, 7.0], "cyan", glow=True)
    with g.R("x", -18, (X, 8.4, 8.0)):
        g.b([7.35, 4.8, 7.2], [8.65, 8.4, 8.8], "blk")
    g.b([7.3, 7.8, 9.0], [8.7, 10.8, 13.5], "dsteel", rot=("x", 6, (X, 10.8, 9.0)))
    g.b([7.5, 6.4, -0.5], [8.5, 8.4, 0.6], "blk")
    return g.E


def m_harpoon():
    g = G()
    g.octo((X, 9.6), 0.7, -6.0, 6.0, "steel")                                   # long barrel
    g.b([7.9, 10.2, -11.0], [8.1, 10.4, -6.0], "lgray")                         # harpoon shaft
    g.b([7.6, 10.0, -12.2], [8.4, 10.6, -11.0], "dsteel", rot=("y", 45, (8.0, 10.3, -11.6)))   # barbed head
    g.b([7.0, 10.2, -11.2], [9.0, 10.4, -10.8], "dsteel")
    g.octo((X, 7.6), 0.9, -2.0, 4.0, "yellow")                                  # air tank under the barrel
    g.b([7.2, 8.4, 4.0], [8.8, 11.0, 8.0], "olive")                             # receiver
    g.b([7.5, 11.0, 0.0], [8.5, 11.4, 6.0], "brown")                 # rope reel
    g.octo((X, 11.9), 0.6, 2.0, 4.0, "tan")
    with g.R("x", -16, (X, 8.4, 7.4)):
        g.b([7.35, 4.8, 6.6], [8.65, 8.4, 8.2], "rwood")
    g.b([7.3, 7.8, 8.0], [8.7, 10.6, 13.0], "rwood", rot=("x", 6, (X, 10.6, 8.0)))
    return g.E


def m_shockgun():
    return _lg("sk_shockgun", dict(cls="shotgun", sch="volt", hg="pump", mag="tube", stock="tube", opt="holo", muz="glow",
                                   ex=("shells", "glowline"), m=dict(acc="lblue")))


def m_frostlance():
    return _lg("sk_frostlance", dict(cls="sniper", sch="snow", rl=10.5, hg="slim", bl=4.0, bar="heavy", mag="cell",
                                     stock="pad", opt="long", muz="glow", m=dict(acc="lblue")))


def m_arcsmg():
    return _lg("sk_arcsmg", dict(cls="smg", sch="arc", lay="vector", hg="none", hgl=1.0, mag="cell", opt="holo", muz="glow"))


def m_multigl():
    return _lg("sk_multigl", dict(cls="shotgun", sch="od", rl=8.6, hg="heavy", hgl=4.2, bar="sg", mag="drum", stock="tube",
                                  opt="holo", muz="choke", und="vgrip", m=dict(acc="orange")))


def m_gilded():
    return _lg("sk_gilded", dict(cls="rifle", sch="gold", hg="mlok", hgl=5.0, mag="pmag", ml=3.2, stock="solid", opt="dot",
                                 muz="brake"))


def m_voidbeam():
    return _lg("sk_voidbeam", dict(cls="rifle", sch="purple", hg="none", hgl=0.8, bl=10.0, bar="coil", mag="cell",
                                   stock="pad", opt="holo", muz="glow", ex=("coil3",)))


def m_phasebore():
    # 2026-12-17: wall-piercing rifle (151): long rails, power cell, glowing coils
    return _lg("sk_phasebore", dict(cls="sniper", sch="volt", rl=9.0, hg="shroud", hgl=5.0, bl=9.0, bar="rails",
                                    mag="cell", ml=2.4, stock="skel", opt="thermal", muz="glow", ex=("coil3",)))


def m_frostscat():
    return _lg("sk_frostscat", dict(cls="shotgun", sch="snow", rl=7.4, bl=5.0, hg="pump", mag="tube", stock="solid",
                                    opt="holo", muz="choke", m=dict(acc="lblue")))


def m_gravcannon():
    # 2026-12-18 (user approved C8): was a scoped rifle -> a fat cannon: purple tube, glowing rings, side grip
    g = G()
    g.octo((X, 9.6), 1.25, -6.5, 6.0, "purple")                                 # barrel
    g.octo((X, 9.6), 1.45, -7.0, -6.2, "blk")                                   # muzzle
    g.octo((X, 9.6), 0.7, -7.05, -7.0, "blk")                                   # bore
    for z in (-4.5, -2.0, 0.5):
        g.octo((X, 9.6), 1.35, z, z + 0.5, "lblue", glow=True)                  # glowing rings
    g.octo((X, 9.6), 1.5, 3.0, 6.5, "blk")                                      # breech block
    g.b([7.3, 10.9, 4.0], [8.7, 11.6, 6.0], "lblue", glow=True)                 # core window
    with g.R("x", -15, (X, 8.2, 4.8)):
        g.b([7.35, 4.6, 4.2], [8.65, 8.4, 5.6], "blk")                          # grip
    g.b([7.4, 7.0, 1.0], [8.6, 8.4, 2.4], "blk")                                # front grip
    g.b([7.2, 8.0, 6.5], [8.8, 11.0, 9.5], "blk")                               # shoulder pad
    return g.E


def m_ghostsmg():
    return _lg("sk_ghostsmg", dict(cls="smg", sch="white", rl=6.0, hg="slim", hgl=2.6, bl=1.2, mag="cell", ml=2.4,
                                   stock="wire", opt="holo", muz="glow", und="agrip"))


def m_arcsniper():
    return _lg("sk_arcsniper", dict(cls="sniper", sch="arc", rl=11.0, hg="mlok", hgl=6.4, bl=8.0, bar="coil",
                                    mag="cell", ml=2.2, stock="skel", opt="long", muz="glow", und="bipod"))


def m_siege():
    # 2026-12-17 (user: "스킬 무기 모델도 다 확인"): was a scoped sniper rifle -> a shoulder mortar: fat tube, base plate,
    # front legs, side scope (same 3.5x zoom as before)
    g = G()
    g.octo((X, 9.7), 1.6, -7.0, 7.0, "olive")
    g.octo((X, 9.7), 1.8, -7.4, -6.6, "dsteel")                                 # muzzle ring
    g.octo((X, 9.7), 1.75, 1.0, 1.6, "dsteel")                                  # clamp ring
    g.octo((X, 9.7), 1.0, -7.45, -7.4, "blk")                                   # bore
    g.octo((X, 9.7), 2.0, 7.0, 7.6, "gun")                                      # base cap (a full plate hid the view)
    g.octo((X, 9.7), 1.6, 7.6, 8.0, "dsteel")
    g.mirror([6.6, 5.0, -4.2], [6.9, 8.3, -3.8], "dsteel")                      # front legs
    g.b([6.6, 5.0, -4.2], [9.4, 5.3, -3.8], "dsteel")
    with g.R("x", -15, (X, 8.2, 3.0)):
        g.b([7.35, 4.8, 2.4], [8.65, 8.2, 3.8], "blk")
    models._OPT.add("big")
    g.b([9.6, 10.0, -1.0], [10.6, 11.6, 3.0], "blk")                            # side scope
    g.b([9.7, 10.3, -1.05], [10.5, 11.3, -1.0], "lblue", glow=True)
    g.b([7.6, 11.3, 2.0], [8.4, 11.9, 6.0], "yellow")                           # warning stripe
    return g.E


def m_embercaster():
    return _lg("sk_embercaster", dict(cls="shotgun", sch="ember", rl=8.8, hg="heavy", hgl=4.4, bar="sg", mag="cell", ml=2.4,
                                      stock="tube", opt="dot", muz="glow", m=dict(acc="orange")))


def sw_scopes():
    """Drawn skill weapon number -> t.scope level (table value S scope, else the optic its model draws)."""
    out = {}
    for n, key, *_, S in NEW_ALL:
        sc = S.get("scope") or models.optic_scope(BUILDERS[key])
        if sc:
            out[n] = sc
    return out


BUILDERS = {"plasma": m_plasma, "nailgun": m_nailgun, "sonic": m_sonic, "harpoon": m_harpoon,
            "mlmg": m_mlmg, "gl": m_gl, "barrage": m_barrage, "missile": m_missile, "flaregun": m_flaregun,
            "atrocket": m_atrocket, "pierce": m_pierce, "pointblank": m_pointblank, "dart": m_dart,
            "railgun": m_railgun, "minigun": m_minigun, "flamer": m_flamer, "tesla": m_tesla, "cryo": m_cryo,
            "handcannon": m_handcannon, "xbow": m_xbow, "lrifle": m_laser, "dice": m_dice, "verdict": m_verdict,
            "shockgun": m_shockgun, "frostlance": m_frostlance, "arcsmg": m_arcsmg, "multigl": m_multigl,
            "gilded": m_gilded, "voidbeam": m_voidbeam, "siege": m_siege, "embercaster": m_embercaster,
            "phasebore": m_phasebore, "frostscat": m_frostscat, "gravcannon": m_gravcannon,
            "ghostsmg": m_ghostsmg, "arcsniper": m_arcsniper}
assert set(BUILDERS) == set(MODELLED.values()) | {r[1] for r in NEW_ALL}


def model(key):
    return fit(models.attach(BUILDERS[key]()))


# ------------------------------------------------------------------ datapack: drawn weapons
def build(p):
    F = p.fn
    msg = lambda key, ko, en, color: f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'
    for n, key, ko, en, mx, cd, kills, dko, den, S in NEW_ALL:
        # using the skill: draw it (spends a charge); already drawn: firing is done by skill/sw/tick
        F(f"skill/s{n}/use", f"""
execute if score @s t.swa matches 1.. run return run scoreboard players set #skok t.tmp 0
scoreboard players set @s t.swa {S['mag']}
scoreboard players set @s t.swt {S['t'] * 20}
scoreboard players set @s t.swc 6
playsound minecraft:item.armor.equip_netherite player @a ~ ~ ~ 1 1.2
{msg(f"sk.sw{n}", f"{ko} · 우클릭을 누르고 있으면 발사", f"{en} · hold right-click to fire", "gold")}
""")
        if "proj" in S:
            P = S["proj"]
            shot = f"""
scoreboard players set #pdmg t.tmp {S['d']}
scoreboard players set #prad t.tmp {P['rad']}
scoreboard players set #pspd t.tmp {P['spd']}
scoreboard players set #pgrav t.tmp {P['grav']}
scoreboard players set #ptype t.tmp 0
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players operation #own t.tmp = @s t.pid
execute anchored eyes positioned ^ ^ ^0.6 summon minecraft:marker run function tinp:proj/init"""
        else:
            shot = f"""
function tinp:skill/me
scoreboard players set #skd t.tmp 1
scoreboard players set #dmg t.tmp {S['d']}
scoreboard players set #head t.tmp {S['h']}
scoreboard players set #range t.tmp {S['rng'] * 4}
scoreboard players set #pc t.tmp {S['pc']}
scoreboard players set #fx t.tmp {S['fx']}
scoreboard players set #tr t.tmp {S['tr']}
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players set #anyhit t.tmp 0
scoreboard players set #headhit t.tmp 0
scoreboard players set #wp t.tmp {S.get('wall', 0) * 4}
data modify storage tinp:tmp sws set value {{s:{S['sp']}}}""" + """
function tinp:skill/sw/aim with storage tinp:tmp sws
function tinp:skill/sw/shoot with storage tinp:tmp sws""" * max(1, S["pel"]) + """
scoreboard players set #wp t.tmp 0
function tinp:skill/unown"""
        if S.get("dice"):
            # 주사위: roll before every shot (dmg/apply reads #dice while the shot runs)
            shot = """
scoreboard players set #dice t.tmp 0
execute store result score #r t.tmp run random value 1..100
execute if score #r t.tmp matches 71.. run scoreboard players set #dice t.tmp 1
execute if score #dice t.tmp matches 0 run title @s actionbar {"translate":"tinp.sk.dice1","fallback":"🎲 한방!","color":"red","bold":true}
execute if score #dice t.tmp matches 1 run title @s actionbar {"translate":"tinp.sk.dice2","fallback":"🎲 반샷 · 체력만 조금 남겨요","color":"yellow","bold":true}""" + shot + """
scoreboard players set #dice t.tmp 0"""
        fxp = {2: "minecraft:flame ^ ^1.4 ^1.2 0.15 0.15 0.15 0.06 6", 3: "minecraft:snowflake ^ ^1.4 ^1 0.1 0.1 0.1 0.02 4",
               4: "minecraft:electric_spark ^ ^1.4 ^1 0.1 0.1 0.1 0.2 6"}.get(S["fx"], "minecraft:small_flame ^ ^1.4 ^0.8 0 0 0 0.01 2")
        F(f"skill/sw/f{n}", shot + f"""
particle {fxp} normal @a
playsound {S['snd']} player @a ~ ~ ~ 0.7 {S['pit']}
""")
    # spread: random yaw / pitch offsets within +-s (1/100 degree)
    F("skill/sw/aim", """
$execute store result storage tinp:tmp sws.rx float 0.01 run random value -$(s)..$(s)
$execute store result storage tinp:tmp sws.ry float 0.01 run random value -$(s)..$(s)
""")
    F("skill/sw/shoot", "$execute anchored eyes positioned ^ ^ ^0.3 rotated ~$(rx) ~$(ry) run function tinp:shot/start")
    # per tick while drawn (skill/tick for slot 1, skill/tick2 with the slot-2 scores swapped in)
    held = ("execute if entity @s[tag=t.sw2] if items entity @s weapon.mainhand *[minecraft:custom_data~{sq2:1b}] run scoreboard players set #swh t.tmp 1\n"
            "execute unless entity @s[tag=t.sw2] if items entity @s weapon.mainhand *[minecraft:custom_data~{sq1:1b}] run scoreboard players set #swh t.tmp 1")
    # 2026-12-16 (user report): sniper-type drawn skill weapons (S scope) zoom with Shift like sniper rifles (gun/tick
    # reads t.scope; gun/switch clears it, so it is set again every tick while the weapon is drawn and held)
    # 2026-12-16 (user request): every drawn skill weapon whose model has an optic aims too (models.optic_scope)
    scl = "".join(f"execute if score @s t.sk matches {n} if score #swh t.tmp matches 1 run scoreboard players set @s t.scope {sc}\n"
                  for n, sc in sw_scopes().items())
    xr = "".join(f"execute if score @s t.sk matches {n} if score #swh t.tmp matches 1 if score #t20 t.sys matches 0 at @s run function tinp:skill/sw/xray\n"
                 for n, *_, S in NEW_ALL if S.get("xray"))
    F("skill/sw/xray", """
function tinp:skill/me
effect give @e[tag=t.en,distance=..30] minecraft:glowing 2 0 true
function tinp:skill/unown
""")
    F("skill/sw/tick", f"""
scoreboard players remove @s t.swt 1
execute if score @s t.swc matches 1.. run scoreboard players remove @s t.swc 1
execute if score @s t.swt matches ..0 run return run function tinp:skill/sw/end
scoreboard players set #swh t.tmp 0
{held}
execute if score @s t.sk matches 80 if score #swh t.tmp matches 1 run effect give @s minecraft:slowness 1 1 true
{scl}{xr}execute unless score #swh t.tmp matches 1 run return 0
execute unless score @s t.hold matches 1.. run return 0
execute if score @s t.swc matches 1.. run return 0
execute if score @s t.sdis matches 1.. run return 0
execute if score @s t.jam matches 1.. run return 0
function tinp:skill/sw/fire
""")
    F("skill/sw/fire", "\n".join(
        [f"execute if score @s t.sk matches {n} run scoreboard players set @s t.swc {S['cd']}" for n, *_, S in NEW_ALL] +
        ["scoreboard players remove @s t.swa 1"] +
        [f"execute if score @s t.sk matches {n} at @s run function tinp:skill/sw/f{n}" for n, *_, S in NEW_ALL] +
        ["execute if score @s t.swa matches ..0 run function tinp:skill/sw/end"]))
    F("skill/sw/end", f"""
scoreboard players set #swh t.tmp 0
{held}
execute if score #swh t.tmp matches 1 run scoreboard players set @s t.scope 0
scoreboard players set @s t.swa 0
scoreboard players set @s t.swt 0
function tinp:skill/item
playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 0.8 0.8
{msg("sk.sw_end", "스킬 무기를 넣었어요", "Skill weapon put away", "gray")}
""")
    F("skill/sw/hud", """
scoreboard players operation #s t.tmp = @s t.swt
scoreboard players add #s t.tmp 19
scoreboard players operation #s t.tmp /= #20 t.c
title @s actionbar [{"translate":"tinp.sk.sw_hud","fallback":"✦ 스킬 무기","color":"gold"},{"text":"   "},{"score":{"name":"@s","objective":"t.swa"},"color":"yellow","bold":true},{"translate":"tinp.sk.sw_rounds","fallback":"발","color":"yellow"},{"text":"   "},{"score":{"name":"#s","objective":"t.tmp"},"color":"aqua"},{"translate":"tinp.sk.sec","fallback":"초","color":"aqua"}]
""")
    # a random weapon skill (skill bomb mode): the modelled skills + the drawn ones
    pool = sorted(MODELLED) + [r[0] for r in NEW_ALL]
    F("skill/sw/random", "\n".join(
        [f"execute store result score #r t.tmp run random value 0..{len(pool) - 1}"] +
        [f"execute if score #r t.tmp matches {i} run return run function tinp:skill/equip_{n}" for i, n in enumerate(pool)]))
    p.t("sk.sw_hud", "✦ 스킬 무기", "✦ Skill weapon")
    p.t("sk.dice1", "🎲 한방!", "🎲 One shot!")
    p.t("sk.dice2", "🎲 반샷 · 체력만 조금 남겨요", "🎲 Half shot · leaves them a sliver of health")
    # 30 %: the target keeps 1..4 HP (bots: their health pool bot.dth is not real health)
    F("skill/s138/half", """
execute store result score #h t.tmp run data get entity @s Health 10
scoreboard players set #bd t.tmp 0
scoreboard players operation #bd t.tmp = @s bot.dth
scoreboard players operation #bd t.tmp *= #10 t.c
scoreboard players operation #h t.tmp -= #bd t.tmp
execute store result score #r t.tmp run random value 10..40
scoreboard players operation #h t.tmp -= #r t.tmp
scoreboard players operation #d t.tmp = #h t.tmp
""")
    p.t("sk.sw_rounds", "발", " rds")
