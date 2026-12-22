"""Skills: the IRONSIGHT skills (+ 22 new ones in v0.5, 10 more in v0.6: 70 total), rebuilt for There Is No Player (free-for-all PvP). Added 2026-12-13.

One skill at a time in hotbar slot 8 (hotbar.7); the second skill slot is slot 9 (hotbar.8). The item count shows the charges.
  t.sk  equipped skill (IRONSIGHT numbering 1..29, 36..44)   t.skc charges   t.skx max charges
  t.skd recharge ticks per charge   t.skr recharge progress   t.skq kills that give a charge at once   t.skk kills so far
Skill items are carrot_on_a_stick with custom_data tw:121..159 (+ sk:1b); 120 is the empty "recharging" item.
"Enemy" = every other player (tag t.tgt, not spectator). Damage goes through dmg/apply with the owner tagged
t.shooter, so kills count for the owner.
"""
import json
from pack import comp, T
from dp_core import cdata
from weapons import ALL_WEAPONS as WEAPONS

# n, key, ko, en, model, max charges, recharge s, kills, desc ko, desc en
SKILLS = [
    (1, "turret", "센트리 터렛", "Sentry Turret", "iron_golem_spawn_egg", 2, 75, 10,
     "앞 바닥에 자동 터렛 · 24칸 안의 적을 초당 5발 사격 · 탄 150 · 체력 30 · 45초", "Auto turret on the floor ahead · shoots enemies within 24 at 5/s · 150 rounds · 30 HP · 45 s"),
    (2, "mlmg", "거치식 경기관총", "Mounted LMG", "crossbow", 1, 60, 8,
     "그 자리에 설치하고 탑승 · 우클릭 사격 · 탄 300 · 웅크리면 내림(남은 탄 유지)", "Set up and mount · right-click to fire · 300 rounds · sneak to get off (ammo kept)"),
    (3, "gl", "유탄 발사기", "Grenade Launcher", "blaze_rod", 3, 40, 6,
     "우클릭마다 유탄 1발 · 닿는 곳에서 폭발 (반경 3.5칸)", "One grenade per click · explodes on impact (3.5 block radius)"),
    (4, "invuln", "무적", "Invulnerable", "totem_of_undying", 2, 60, 8,
     "5초 동안 모든 피해를 받지 않음", "Take no damage for 5 s"),
    (5, "eshield", "에너지 방패", "Energy Shield", "shield", 3, 45, 6,
     "20초 동안 체력 6칸짜리 방어막 (흡수)", "6-heart absorption shield for 20 s"),
    (6, "radar", "레이더", "Radar", "recovery_compass", 4, 25, 4,
     "5초 동안 모든 적이 벽 너머로 보임 (발광)", "All enemies glow through walls for 5 s"),
    (7, "barricade", "바리케이드", "Barricade", "waxed_oxidized_copper_grate", 3, 40, 6,
     "2칸 앞에 폭 5 · 높이 2 철망 · 사람은 막고 총알은 통과 · 45초", "5x2 grate 2 blocks ahead · stops people, not bullets · 45 s"),
    (8, "mine", "지뢰", "Mine", "heavy_weighted_pressure_plate", 3, 40, 6,
     "발밑에 지뢰 · 1.5초 뒤 작동 · 적이 밟으면 폭발", "Mine at your feet · arms after 1.5 s · explodes under enemies"),
    (9, "airstrike", "공습 요청", "Airstrike", "target", 2, 90, 12,
     "바라보는 곳(64칸)에 2초 뒤 세 번 폭격 · 빨간 표시를 피하세요", "Three bombs where you look (64 blocks) after 2 s"),
    (10, "medic", "의료 비컨", "Medic Beacon", "beacon", 3, 55, 8,
     "발밑에 비컨 · 15초 동안 반경 5칸 안에서 2초마다 체력 2칸 회복", "Beacon at your feet · heals 2 hearts every 2 s within 5 blocks for 15 s"),
    (11, "frost", "냉기 파동", "Frost Wave", "blue_ice", 3, 40, 6,
     "주변 8칸의 적에게 피해 6 · 6초 동안 크게 느려지고 약해짐", "Enemies within 8: 6 damage, heavy slow and weakness for 6 s"),
    (12, "adrenaline", "아드레날린", "Adrenaline", "blaze_powder", 3, 35, 5,
     "10초 신속 · 8초 재생 · 흡수 4칸 · 모든 무기 예비탄 가득", "Speed 10 s · regen 8 s · 4 absorption hearts · full reserve ammo"),
    (13, "dash", "전술 대시", "Tactical Dash", "feather", 3, 20, 3,
     "바라보는 방향으로 8칸 돌진 · 2초 신속 II · 1초 피해 감소", "Dash 8 blocks · Speed II 2 s · 1 s damage resistance"),
    (14, "rwall", "강화 벽", "Reinforced Wall", "reinforced_deepslate", 2, 50, 7,
     "2칸 앞에 폭 5 · 높이 3 벽 · 사람도 총알도 막음 · 20초", "5x3 wall 2 blocks ahead · stops people and bullets · 20 s"),
    (15, "blink", "순간 이동기", "Blink", "ender_pearl", 5, 15, 3,
     "바라보는 방향으로 10칸 순간 이동 (벽 앞에서 멈춤)", "Teleport 10 blocks forward (stops at walls)"),
    (16, "anchor", "차원 닻", "Dimension Anchor", "lodestone", 3, 30, 4,
     "우클릭: 발밑에 닻 · 한 번 더: 어디서든 닻으로 순간 이동", "Click: drop an anchor · click again: teleport back to it"),
    (17, "rewind", "시간 역행", "Rewind", "clock", 2, 45, 6,
     "3초 전 자리로 되돌아가고 체력도 그때만큼 되돌림 (최대 8칸 회복)", "Jump back to where you were 3 s ago with the health you had then (heals up to 8 hearts)"),
    (18, "charge", "돌진", "Charge", "minecart", 3, 35, 5,
     "2초 동안 앞으로 돌진 · 맞은 적 기절 2초 + 피해 5 · 바리케이드·벽 파괴 · 웅크리면 멈춤", "Charge for 2 s · hit enemies: stun 2 s + 5 damage · breaks barricades and walls"),
    (19, "disrupt", "무력화 파동", "Disrupt Pulse", "heavy_core", 2, 60, 8,
     "주변 10칸의 적은 10초 동안 스킬 금지 · 무적·돌진·거치 기관총 끊김", "Enemies within 10: no skills for 10 s · breaks invulnerability, charge, mounted LMG"),
    (20, "wolves", "추적 늑대", "Tracker Wolves", "bone", 2, 50, 7,
     "늑대 2마리 15초 · 가장 가까운 적을 쫓아 발광 · 1초마다 물어 피해 3", "2 wolves for 15 s · hunt and reveal the nearest enemy · bite 3 damage per second"),
    (21, "tshield", "전술 방패", "Tactical Shield", "light_blue_stained_glass", 3, 40, 6,
     "2칸 앞에 폭 3 · 높이 2 방탄 유리 · 총알을 막음 · 25초", "3x2 bulletproof glass 2 blocks ahead · 25 s"),
    (22, "blades", "날아다니는 칼날", "Flying Blades", "netherite_sword", 2, 50, 7,
     "칼날 3개가 20초 동안 주변을 돎 · 7칸 안의 적을 0.5초마다 베기 (피해 2.5)", "3 blades orbit you for 20 s · slash enemies within 7 every 0.5 s (2.5)"),
    (23, "mercs", "용병 소환", "Mercenaries", "villager_spawn_egg", 2, 70, 10,
     "총을 든 용병 2명 25초 · 나를 따라오며 24칸 안의 적을 초당 4발 사격", "2 armed mercenaries for 25 s · follow you, shoot enemies within 24 at 4/s"),
    (24, "slam", "충격파", "Shockwave", "mace", 3, 35, 5,
     "높이 뛰어올라 내리꽂기 · 착지하면 반경 5칸 피해 6 + 띄움 · 낙하 피해 없음", "Leap and slam · 5 block radius: 6 damage + knock-up · no fall damage"),
    (25, "ammo", "탄약고", "Ammo Cache", "barrel", 3, 30, 5,
     "가진 모든 총의 예비탄을 탄창 1개만큼 보급", "Adds one magazine of reserve ammo to every gun"),
    (26, "barrage", "포화", "Barrage", "firework_rocket", 1, 80, 12,
     "8초 동안 바라보는 곳으로 로켓 자동 연사 · 로켓마다 작은 폭발", "Auto-fires rockets where you look for 8 s"),
    (27, "missile", "유도 미사일", "Homing Missiles", "fire_charge", 3, 35, 5,
     "미사일 3발 · 가장 가까운 적을 쫓아가 폭발", "3 missiles that home in on the nearest enemy"),
    (28, "flare", "신호탄 총", "Flare Gun", "firework_star", 3, 25, 4,
     "운을 시험: 꽝 · 탄약 · 무작위 무기 · 아드레날린 · 회복 · 바라보는 곳 폭격", "Try your luck: nothing, ammo, random gun, adrenaline, heal or a bomb"),
    (29, "xbarrel", "폭발 배럴", "Explosive Barrel", "tnt", 2, 40, 6,
     "앞에 배럴 · 3번 맞으면 5초 뒤 폭발 · 그 안에 또 맞으면 즉시 (모두에게 피해)", "Barrel in front · 3 hits: explodes in 5 s · another hit: at once"),
    (36, "grapple", "그래플 훅", "Grapple Hook", "lead", 5, 12, 2,
     "바라보는 곳(14칸)으로 몸을 끌어당김 · 착지 피해 없음", "Pull yourself to where you look (14 blocks) · no landing damage"),
    (37, "rapid", "탄환 폭풍", "Bullet Storm", "blaze_rod", 2, 45, 6,
     "8초 동안 모든 총 연사 속도 2배 · 재장전도 2배 빠름", "Double fire rate and reload speed for 8 s"),
    (38, "medkit", "응급 키트", "Med Kit", "golden_apple", 2, 40, 6,
     "체력 4칸 회복 · 5초 재생 II · 기절·화상·느려짐·발광 등 제거", "Heal 4 hearts · Regen II 5 s · clears stun, burn, slow, glow"),
    (39, "laser", "궤도 레이저", "Orbital Laser", "end_rod", 2, 70, 10,
     "바라보는 곳(64칸)에 하늘에서 레이저 · 4초 동안 0.5초마다 반경 2.5칸 피해 5", "Sky laser where you look (64) · 5 damage in 2.5 blocks every 0.5 s for 4 s"),
    (40, "gravity", "중력 수류탄", "Gravity Grenade", "ender_eye", 2, 55, 8,
     "바라보는 곳에 중력장 · 8칸 안의 적을 3초 동안 끌어당긴 뒤 폭발", "Gravity well where you look · pulls enemies within 8 for 3 s, then explodes"),
    (41, "golden", "골든 타임", "Golden Time", "gold_nugget", 1, 90, 12,
     "20초 동안 처치할 때마다 체력 회복 + 탄약 가득", "20 s: every kill heals you and refills ammo"),
    (42, "cloak", "위장", "Cloak", "phantom_membrane", 2, 40, 6,
     "6초 동안 투명 · 총을 쏘거나 맞으면 풀림", "Invisible for 6 s · ends when you shoot or get hit"),
    (43, "trap", "덫 와이어", "Tripwire Trap", "tripwire_hook", 2, 40, 6,
     "2칸 앞에 폭 5 덫 · 40초 · 지나간 적은 3초 느려지고 5초 발광", "5-wide trap 2 blocks ahead · 40 s · slows (3 s) and reveals (5 s)"),
    (44, "jam", "교란 펄스", "Jam Pulse", "sculk_shrieker", 2, 45, 6,
     "주변 7칸의 적은 2초 동안 총을 못 쏨 · 시야가 어두워짐", "Enemies within 7 can't shoot for 2 s · vision darkens"),
    (45, "pshield", "휴대용 전술 방패", "Portable Tactical Shield", "shield", 2, 45, 6,
     "12초 동안 앞을 막는 방패를 들고 다님 · 정면 총알·폭발을 막음 (내구 40) · 들고 있는 동안 조금 느려짐 · 내 총알은 통과",
     "Carry a shield in front of you for 12 s · stops bullets and blasts from the front (40 HP) · a bit slower · your own shots pass"),
    # ---------------- v0.5 additions (46..66) ----------------
    (46, "smoke", "연막 장막", "Smoke Screen", "gray_dye", 3, 35, 5,
     "바라보는 곳에 10초 연막 · 안에 있는 적은 앞이 안 보임", "10 s smoke where you look · enemies inside are blinded"),
    (47, "emp", "EMP 폭탄", "EMP Blast", "redstone", 2, 55, 8,
     "바라보는 곳 6칸 안의 적: 3초 사격 금지 · 6초 스킬 금지", "Enemies within 6 of where you look: no shooting 3 s, no skills 6 s"),
    (48, "napalm", "네이팜 지대", "Napalm Zone", "fire_charge", 2, 50, 7,
     "바라보는 곳에 6초 불바다 · 반경 3칸 0.5초마다 피해 2", "6 s fire field where you look · 2 damage every 0.5 s within 3"),
    (49, "overclock", "오버클럭", "Overclock", "sugar", 3, 30, 4,
     "8초 동안 신속 III · 점프 강화 II", "Speed III and Jump Boost II for 8 s"),
    (50, "flashout", "섬광 폭발", "Flash Burst", "glowstone_dust", 3, 35, 5,
     "주변 10칸의 적은 3초 동안 앞이 안 보임", "Enemies within 10 are blinded for 3 s"),
    (51, "quake", "지진", "Earthquake", "cracked_stone_bricks", 2, 45, 6,
     "주변 7칸의 적에게 피해 4 · 4초 느려짐 · 화면 흔들림", "Enemies within 7: 4 damage, slowed 4 s, screen shake"),
    (52, "lightning", "번개 소환", "Call Lightning", "lightning_rod", 3, 40, 6,
     "바라보는 곳에 0.75초 뒤 번개 · 반경 2.5칸 피해 9", "Lightning where you look after 0.75 s · 9 damage within 2.5"),
    (53, "cluster", "집속탄", "Cluster Bomb", "gunpowder", 2, 55, 8,
     "바라보는 곳 주변에 작은 폭발 5번", "Five small blasts around where you look"),
    (54, "beartrap", "곰덫", "Bear Trap", "light_weighted_pressure_plate", 3, 35, 5,
     "발밑에 덫 · 밟은 적은 피해 5 + 3초 못 움직임", "Trap at your feet · enemies who step in: 5 damage + rooted 3 s"),
    (55, "ironskin", "강철 피부", "Iron Skin", "iron_chestplate", 2, 45, 6,
     "8초 동안 받는 피해 40% 감소 · 넉백 무시", "Take 40% less damage for 8 s · no knockback"),
    (56, "phantom", "유령 걸음", "Phantom Step", "phantom_membrane", 3, 30, 4,
     "3초 동안 투명 + 신속 III (쏴도 안 풀림)", "Invisible + Speed III for 3 s (shooting does not cancel)"),
    (57, "rjump", "로켓 점프", "Rocket Jump", "firework_rocket", 3, 25, 4,
     "높이 솟아오른 뒤 천천히 내려옴 · 낙하 피해 없음", "Shoot up high, then float down · no fall damage"),
    (58, "vampire", "흡혈 파동", "Vampire Pulse", "red_dye", 2, 50, 7,
     "주변 6칸의 적에게 피해 5 · 맞힌 적마다 체력 2칸 회복", "Enemies within 6: 5 damage · heal 2 hearts per enemy hit"),
    (59, "drone", "정찰 드론", "Scout Drone", "phantom_spawn_egg", 2, 50, 7,
     "바라보는 곳 위에 드론 10초 · 14칸 안의 적을 계속 표시", "Drone above where you look for 10 s · keeps enemies within 14 revealed"),
    (60, "gas", "독가스", "Toxic Gas", "slime_ball", 2, 50, 7,
     "바라보는 곳에 8초 독가스 · 반경 3.5칸 0.5초마다 피해 1.5 + 멀미", "8 s gas cloud where you look · 1.5 damage every 0.5 s within 3.5 + nausea"),
    (61, "repulse", "반발 파동", "Repulsor", "piston", 3, 30, 5,
     "주변 6칸의 적을 4칸 밀어냄 · 피해 3", "Push enemies within 6 back 4 blocks · 3 damage"),
    (62, "warcry", "함성", "War Cry", "goat_horn", 2, 45, 6,
     "흡수 4칸 · 6초 신속 · 주변 10칸의 적은 6초 약해짐", "4 absorption hearts · speed 6 s · enemies within 10 weakened 6 s"),
    (63, "atrocket", "대전차 로켓", "AT Rocket", "end_crystal", 2, 50, 8,
     "곧게 날아가는 강한 로켓 1발 (피해 25 · 반경 4칸)", "One powerful straight rocket (25 damage, 4 block radius)"),
    (64, "timeslow", "시간 감속", "Time Slow", "amethyst_shard", 2, 50, 7,
     "주변 12칸의 적은 3초 동안 매우 느려지고 1초 사격 금지", "Enemies within 12: very slow 3 s, can't shoot 1 s"),
    (65, "swap", "위치 교환", "Swap", "chorus_fruit", 2, 40, 6,
     "20칸 안의 가장 가까운 적과 자리를 바꿈", "Swap places with the nearest enemy within 20"),
    (66, "bunker", "방탄 돔", "Bunker Dome", "cyan_stained_glass", 2, 60, 8,
     "내 주위에 5×5 방탄 유리 돔 8초 · 빈 공간에만 생김", "5x5 bulletproof glass dome around you for 8 s · only fills empty space"),
    (67, "pierce", "관통 저격탄", "Piercing Round", "spectral_arrow", 2, 45, 6,
     "120칸을 꿰뚫는 한 발 · 적 6명까지 관통 · 피해 18 (머리 26)", "One shot through 120 blocks · pierces up to 6 enemies · 18 damage (26 head)"),
    (68, "blackhole", "블랙홀", "Black Hole", "obsidian", 2, 55, 8,
     "바라보는 곳에 3초 동안 주변 7칸의 적을 끌어당긴 뒤 폭발 (피해 6)", "Pulls enemies within 7 of where you look for 3 s, then bursts (6 damage)"),
    (69, "chain", "연쇄 번개", "Chain Lightning", "prismarine_crystals", 3, 40, 6,
     "16칸 안의 가장 가까운 적에게 번개 · 근처 적에게 2번 더 튐 (각 피해 7)", "Strikes the nearest enemy within 16 · jumps to 2 more nearby (7 damage each)"),
    (70, "pointblank", "근접 산탄", "Point Blank", "flint", 3, 30, 5,
     "앞으로 산탄 9발 (14칸 · 한 발 피해 2.5)", "Nine pellets ahead (14 blocks, 2.5 damage each)"),
    (71, "dart", "독침", "Toxic Dart", "spider_eye", 3, 25, 4,
     "40칸 독침 · 피해 4 + 5초 독 + 6초 발광", "40-block dart · 4 damage + poison 5 s + glowing 6 s"),
    (72, "decoy", "미끼 인형", "Decoy", "armor_stand", 2, 40, 5,
     "앞에 10초 동안 총알을 막는 허수아비", "A dummy in front that blocks bullets for 10 s"),
    (73, "overshield", "과충전 보호막", "Overshield", "heart_of_the_sea", 2, 50, 7,
     "10초 동안 흡수 체력 6칸", "6 absorption hearts for 10 s"),
    (74, "healdrone", "치유 드론", "Heal Drone", "beacon", 2, 55, 7,
     "10초 동안 머리 위를 따라다니며 재생 II", "Follows above your head for 10 s · Regeneration II"),
    (75, "meteor", "유성 낙하", "Meteor Strike", "magma_block", 2, 55, 8,
     "바라보는 곳에 1.5초 뒤 유성 · 반경 4칸 피해 12", "A meteor lands where you look after 1.5 s · 12 damage within 4"),
    (76, "fireball", "화염구", "Fireball", "blaze_powder", 3, 35, 5,
     "바라보는 곳에서 폭발 (피해 7) + 주변 3칸의 적에게 불", "Explodes where you look (7 damage) + sets enemies within 3 on fire"),
    (77, "zoneward", "자기장 차단막", "Zone Ward", "conduit", 2, 45, 6,
     "자기장 피해를 12초 동안 막음 (자기장 밖에 있을 때만 줄어듦) + 4초 재생", "Blocks zone damage for 12 s (only counts down outside the zone) + 4 s regeneration"),
    (78, "planb", "플랜 B", "Plan B", "tnt", 1, 150, 8,
     "자폭: 1초 뒤 반경 4칸 적에게 피해 50, 4~7칸 피해 25 · 8% 확률로 체력 반 칸을 남기고 살아남고, 아니면 즉사",
     "Self-destruct after 1 s: 50 damage to enemies within 4, 25 within 7 · 8% chance to survive on half a heart, otherwise you die"),
]
# skill weapons (2026-12-14): weapon skills show a 3D model, and new skills 79.. are weapons you draw (skill_weapons.py)
import skill_weapons as _sw  # noqa: E402
import skills_v7 as _v7  # noqa: E402  (2026-12-15: effect skills 91-95)
import skills_v8 as _v8  # noqa: E402  (2026-12-15: 96 beam, 97 barricade, 31 quake, 30 reset, 98 mystery)
import skills_v10 as _v10  # noqa: E402  (2026-12-15: skills 99-122 + menu categories)
import skills_v11 as _v11  # noqa: E402  (2026-12-15: skills 123-136, 행운의 카드 · 지점 강하 …)
import skills_v12 as _v12  # noqa: E402  (2026-12-17: skills 152-156, 원격 폭탄 · 점프 패드 …)
for _c in _v10.CATS:
    _c[4].extend(_v11.CAT_ADD.get(_c[0], []))
    _c[4].extend(_v12.CAT_ADD.get(_c[0], []))
    if _c[0] == "weapon":                        # 2026-12-17: skill weapons 143..150
        _c[4].extend(r[0] for r in _sw.NEW_LATE2)
import skills_v9 as _v9  # noqa: E402  (2026-12-15: melee skills 32-35; before v8, whose one-use skills stay last)
SKILLS = [s[:4] + (f"tinp:sk/{_sw.MODELLED[s[0]]}",) + s[5:] if s[0] in _sw.MODELLED else s for s in SKILLS] + _sw.ROWS + _v7.ROWS + _v9.ROWS + _v10.ROWS + _v11.ROWS + _sw.ROWS_LATE + _sw.ROWS_LATE2 + _v12.ROWS + _v8.ROWS

# 2026-12-18 (user approved D1..D7 of 삭제_변경_후보.md): skills that copied another one are gone. Their numbers stay
# empty (t.buy, skill-card bits and the other skills' numbers do not move); _purge drops their generated functions so
# validate fails on any reference that is left.
REMOVED = {114, 116, 118, 128, 129, 132, 134}
SKILLS = [s for s in SKILLS if s[0] not in REMOVED]
for _c in _v10.CATS:
    _c[4][:] = [n for n in _c[4] if n not in REMOVED]
BY_N = {s[0]: s for s in SKILLS}
IID = {s[0]: 121 + i % 39 for i, s in enumerate(SKILLS)}  # item id (121..159; the skill itself is t.sk, so ids may repeat)
EMPTY = 120                                                 # the gray "recharging" item


def _item(p, s, count_macro):
    n, key, ko, en, model, mx, cd, kills, dko, den = s
    name = T(p, f"sk.{key}", "✦ " + ko, "✦ " + en, italic=False, color="light_purple")
    lore = [T(p, f"skd.{key}", dko, den, italic=False, color="gray"),
            {"translate": p.t("sk.meta", "스킬 · 최대 %s회 · 재사용 %s초 (처치 %s명이면 바로)", "Skill · %s charges · %s s recharge (or %s kills)"),
             "fallback": "스킬 · 최대 %s회 · 재사용 %s초 (처치 %s명이면 바로)", "with": [str(mx), str(cd), str(kills)],
             "italic": False, "color": "dark_purple"}]
    cd_ = cdata(IID[n])[:-1] + ",sk:1b,$(f):1b}"
    return (f'minecraft:carrot_on_a_stick[!minecraft:max_damage,minecraft:max_stack_size={max(mx, 6)},'
            f'minecraft:item_model="{model if ":" in model else "minecraft:" + model}",minecraft:custom_name={comp(name)},minecraft:custom_data={cd_},'
            f'minecraft:lore={comp(lore)},minecraft:enchantment_glint_override=true] {count_macro}')


def _shield(p):
    F = p.fn
    t = lambda key, ko, en, color: f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}'
    # 45 portable shield: an interaction (bullet target, 40 HP in t.skm) + a big shield model 1.1 blocks ahead
    F("skill/s45/use", f"""
scoreboard players operation #own t.tmp = @s t.pid
execute as @e[type=minecraft:interaction,tag=t.shld] if score @s t.own = #own t.tmp run function tinp:skill/s45/end
execute rotated ~ 0 positioned ^ ^ ^1.1 run summon minecraft:interaction ~ ~ ~ {{Tags:["t.ske","t.shld","t.tgt","t.snew"],width:1.3f,height:2.0f,response:0b}}
execute rotated ~ 0 positioned ^ ^1 ^1.1 run summon minecraft:item_display ~ ~ ~ {{Tags:["t.ske","t.shldv","t.snew"],item:{{id:"minecraft:shield",count:1}},item_display:"fixed",teleport_duration:1,transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[2.4f,2.4f,2.4f]}}}}
scoreboard players set @e[tag=t.snew,tag=t.shld] t.skm 400
function tinp:skill/claim {{life:240}}
attribute @s minecraft:movement_speed modifier remove tinp:shld
attribute @s minecraft:movement_speed modifier add tinp:shld -0.2 add_multiplied_total
playsound minecraft:item.armor.equip_netherite player @a ~ ~ ~ 1 0.9
{t("sk.m45", "휴대용 전술 방패 12초", "Portable shield 12 s", "aqua")}
""")
    F("skill/s45/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s45/end
scoreboard players operation #own t.tmp = @s t.own
tag @a remove t.wown
execute as @a[tag=!t.dead,gamemode=!spectator] if score @s t.pid = #own t.tmp run tag @s add t.wown
execute unless entity @a[tag=t.wown] run return run function tinp:skill/s45/end
execute at @a[tag=t.wown,limit=1] rotated ~ 0 positioned ^ ^ ^1.1 run tp @s ~ ~ ~ ~ 0
execute as @e[type=minecraft:item_display,tag=t.shldv] if score @s t.own = #own t.tmp at @a[tag=t.wown,limit=1] rotated ~ 0 positioned ^ ^1 ^1.1 run tp @s ~ ~ ~ ~ 0
tag @a remove t.wown
""")
    F("skill/s45/hit", """
scoreboard players operation @s t.skm -= #d t.tmp
particle minecraft:crit ~ ~1 ~ 0.4 0.5 0.4 0.1 6 normal @a
playsound minecraft:item.shield.block player @a ~ ~ ~ 0.8 1.1
execute if score @s t.skm matches ..0 run function tinp:skill/s45/end
""")
    F("skill/s45/end", """
scoreboard players operation #own t.tmp = @s t.own
execute as @e[type=minecraft:item_display,tag=t.shldv] if score @s t.own = #own t.tmp run kill @s
execute as @a if score @s t.pid = #own t.tmp run attribute @s minecraft:movement_speed modifier remove tinp:shld
execute at @s run playsound minecraft:item.shield.break player @a ~ ~ ~ 0.8 1
kill @s
""")


def NOPICK(p):
    # with the mode pack, skills come only from skill cards in Skill PvP / battle royale / double-up
    return comp(T(p, "msg.nopick", "스킬은 고를 수 없어요 · 스킬 PvP · 배틀로얄 · 스킬 더블 배틀로얄에서 스킬 카드를 주워 얻어요",
                  "Skills can't be picked · pick up skill cards in Skill PvP / battle royale / double-up", color="gray"))


def build(p):
    _more(p)
    _more2(p)
    _shield(p)
    _core(p)
    _helpers(p)
    _skills(p)
    _menu(p)
    _sw.build(p)
    import skill_anim
    skill_anim.build_dp(p)
    _v7.build(p)
    _v8.build(p, SKILLS)
    _v9.build(p)
    _v10.build(p)
    _v11.build(p)
    _v12.build(p)
    _v12.build_manual(p, SKILLS, _v10.CATS)
    _purge(p)


def _purge(p):
    for n in REMOVED:
        pre = f"data/tinp/function/skill/s{n}/"
        for rel in [r for r in p.files if r.startswith(pre)]:
            del p.files[rel]


# ------------------------------------------------------------------ v0.5 skills 46..66
def _more(p):
    F = p.fn
    msg = lambda key, ko, en, color="light_purple": (
        f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}')
    # marker on the ground where you look: {tag,life}
    F("skill/at_look", """
function tinp:skill/ray {n:128}
execute as @e[type=minecraft:marker,tag=t.rayp] at @s run function tinp:skill/drop
$execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run summon minecraft:marker ~ ~ ~ {Tags:["t.ske","$(tag)","t.snew"]}
kill @e[type=minecraft:marker,tag=t.rayp]
$function tinp:skill/claim {life:$(life)}
""")
    # every #per ticks (life %% per == 0): hurt enemies of the owner within the given radius. {r,d,per}
    F("skill/zone_hit", """
scoreboard players operation #tt t.tmp = @s t.life
$scoreboard players set #k t.tmp $(per)
scoreboard players operation #tt t.tmp %= #k t.tmp
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
$scoreboard players set #d t.tmp $(d)
$execute as @e[tag=t.en,distance=..$(r)] run function tinp:dmg/apply
function tinp:skill/unown
""")
    # 46 smoke screen
    F("skill/s46/use", f"""
function tinp:skill/at_look {{tag:"t.s46",life:200}}
playsound minecraft:block.fire.extinguish player @a ~ ~ ~ 1 0.6
{msg("sk.m46", "연막 장막 10초", "Smoke screen 10 s", "gray")}
""")
    F("skill/s46/ent", """
execute if score @s t.life matches ..0 run return run kill @s
particle minecraft:campfire_cosy_smoke ~ ~1 ~ 2 1.2 2 0.01 12 force @a
execute unless score #t20 t.sys matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
effect give @e[tag=t.en,distance=..4.5] minecraft:blindness 2 0 true
function tinp:skill/unown
""")
    # 47 EMP
    F("skill/s47/use", """
function tinp:skill/ray {n:128}
function tinp:skill/me
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] as @e[tag=t.en,distance=..6] run function tinp:skill/s47/hit
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run particle minecraft:electric_spark ~ ~1 ~ 3 1 3 0.3 120 force @a
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run playsound minecraft:block.beacon.deactivate player @a ~ ~ ~ 2 1.5
kill @e[type=minecraft:marker,tag=t.rayp]
function tinp:skill/unown
""")
    F("skill/s47/hit", """
scoreboard players set @s t.jam 60
scoreboard players set @s t.sdis 120
effect give @s minecraft:darkness 2 0 true
""")
    # 48 napalm
    F("skill/s48/use", f"""
function tinp:skill/at_look {{tag:"t.s48",life:120}}
playsound minecraft:item.firecharge.use player @a ~ ~ ~ 1 0.7
{msg("sk.m48", "네이팜 6초", "Napalm 6 s", "gold")}
""")
    F("skill/s48/ent", """
execute if score @s t.life matches ..0 run return run kill @s
particle minecraft:flame ~ ~0.3 ~ 2 0.2 2 0.02 14 force @a
particle minecraft:lava ~ ~0.3 ~ 2 0.1 2 0 1 force @a
function tinp:skill/zone_hit {r:3,d:20,per:10}
""")
    # 49 overclock
    F("skill/s49/use", f"""
effect give @s minecraft:speed 8 2 true
effect give @s minecraft:jump_boost 8 1 true
particle minecraft:electric_spark ~ ~1 ~ 0.3 0.6 0.3 0.1 20 normal @a
playsound minecraft:block.beacon.power_select player @a ~ ~ ~ 1 2
{msg("sk.m49", "오버클럭 8초", "Overclock 8 s", "aqua")}
""")
    # 50 flash burst
    F("skill/s50/use", """
function tinp:skill/me
effect give @e[tag=t.en,distance=..10] minecraft:blindness 3 0 true
effect give @e[tag=t.en,distance=..10] minecraft:darkness 3 0 true
function tinp:skill/unown
particle minecraft:flash{color:[1.0,1.0,1.0,1.0]} ~ ~1.5 ~ 0 0 0 0 1 force @a
playsound minecraft:entity.firework_rocket.twinkle player @a ~ ~ ~ 2 1.4
""")
    # 51 earthquake
    F("skill/s51/use", """
function tinp:skill/me
execute as @e[tag=t.en,distance=..7] run function tinp:skill/s51/hit
function tinp:skill/unown
particle minecraft:block{block_state:"minecraft:dirt"} ~ ~0.2 ~ 3.5 0.1 3.5 0 120 normal @a
playsound minecraft:entity.warden.sonic_boom player @a ~ ~ ~ 1 0.6
playsound minecraft:block.basalt.break player @a ~ ~ ~ 1.5 0.5
""")
    F("skill/s51/hit", """
scoreboard players set #d t.tmp 40
function tinp:dmg/apply
effect give @s minecraft:slowness 4 1 true
effect give @s minecraft:nausea 4 0 true
""")
    # 52 lightning
    F("skill/s52/use", f"""
function tinp:skill/at_look {{tag:"t.s52",life:15}}
playsound minecraft:block.beacon.activate player @a ~ ~ ~ 1 2
{msg("sk.m52", "번개 소환", "Lightning called", "yellow")}
""")
    F("skill/s52/ent", """
execute if score @s t.life matches 1.. run return run particle minecraft:dust{color:[1.0,1.0,0.3],scale:2.0} ~ ~0.2 ~ 1.5 0.05 1.5 0 8 force @a
particle minecraft:electric_spark ~ ~6 ~ 0.2 6 0.2 0 200 force @a
particle minecraft:flash{color:[0.8,0.9,1.0,1.0]} ~ ~1 ~ 0 0 0 0 1 force @a
playsound minecraft:entity.lightning_bolt.thunder player @a ~ ~ ~ 2 1.2
playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 2 1
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
scoreboard players set #d t.tmp 90
execute as @e[tag=t.en,distance=..2.5] run function tinp:dmg/apply
function tinp:skill/unown
kill @s
""")
    # 53 cluster bomb
    F("skill/s53/use", f"""
function tinp:skill/at_look {{tag:"t.s53",life:40}}
playsound minecraft:item.goat_horn.sound.2 player @a ~ ~ ~ 1.5 1.3
{msg("sk.m53", "집속탄", "Cluster bomb", "red")}
""")
    F("skill/s53/ent", """
execute if score @s t.life matches 20.. run particle minecraft:dust{color:[1.0,0.4,0.1],scale:1.5} ~ ~0.2 ~ 3 0.05 3 0 10 force @a
execute if score @s t.life matches 25 run function tinp:skill/s53/bomb
execute if score @s t.life matches 20 run function tinp:skill/s53/bomb
execute if score @s t.life matches 15 run function tinp:skill/s53/bomb
execute if score @s t.life matches 10 run function tinp:skill/s53/bomb
execute if score @s t.life matches 5 run function tinp:skill/s53/bomb
execute if score @s t.life matches ..0 run kill @s
""")
    F("skill/s53/bomb", """
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 100
scoreboard players set #prad t.tmp 25
execute store result storage tinp:tmp ab.x float 0.1 run random value -35..35
execute store result storage tinp:tmp ab.z float 0.1 run random value -35..35
function tinp:skill/s9/bomb_m with storage tinp:tmp ab
""")
    # 54 bear trap
    F("skill/s54/use", f"""
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.s54","t.snew"]}}
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.s54d","t.snew"],block_state:{{id:"minecraft:light_weighted_pressure_plate"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.5f,0f,-0.5f],scale:[1f,1f,1f]}}}}
function tinp:skill/claim {{life:2400}}
playsound minecraft:block.iron_trapdoor.close player @a ~ ~ ~ 1 0.6
{msg("sk.m54", "곰덫 설치 · 1.5초 뒤 작동", "Bear trap set · arms in 1.5 s", "red")}
""")
    F("skill/s54/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s54/gone
execute if score @s t.life matches 2371.. run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
scoreboard players set #hit t.tmp 0
execute as @e[tag=t.en,distance=..1.2] store success score #hit t.tmp run function tinp:skill/s54/hit
function tinp:skill/unown
execute if score #hit t.tmp matches 1 run function tinp:skill/s54/gone
""")
    F("skill/s54/hit", """
scoreboard players set #d t.tmp 50
function tinp:dmg/apply
effect give @s minecraft:slowness 3 9 true
effect give @s minecraft:jump_boost 3 128 true
playsound minecraft:block.iron_trapdoor.close player @a ~ ~ ~ 1.5 1.4
return 1
""")
    F("skill/s54/gone", """
kill @e[tag=t.s54d,distance=..0.6]
kill @s
""")
    # 55 iron skin
    F("skill/s55/use", f"""
effect give @s minecraft:resistance 8 1 true
attribute @s minecraft:knockback_resistance modifier remove tinp:iron
attribute @s minecraft:knockback_resistance modifier add tinp:iron 1 add_value
schedule function tinp:skill/s55/off 8s append
particle minecraft:block{{block_state:"minecraft:iron_block"}} ~ ~1 ~ 0.4 0.6 0.4 0 20 normal @a
playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 1 0.7
{msg("sk.m55", "강철 피부 8초", "Iron skin 8 s", "gray")}
""")
    F("skill/s55/off", "execute as @a run attribute @s minecraft:knockback_resistance modifier remove tinp:iron")
    # 56 phantom step
    F("skill/s56/use", """
effect give @s minecraft:invisibility 3 0 true
effect give @s minecraft:speed 3 2 true
particle minecraft:large_smoke ~ ~1 ~ 0.3 0.6 0.3 0.02 15 normal @a
playsound minecraft:entity.phantom.flap player @a ~ ~ ~ 1 1.4
""")
    # 57 rocket jump
    F("skill/s57/use", """
effect give @s minecraft:levitation 1 14 true
effect give @s minecraft:slow_falling 7 0 true
particle minecraft:explosion ~ ~ ~ 0 0 0 0 1 normal @a
particle minecraft:flame ~ ~ ~ 0.3 0.1 0.3 0.05 20 normal @a
playsound minecraft:entity.firework_rocket.launch player @a ~ ~ ~ 1.5 0.8
""")
    # 58 vampire pulse
    F("skill/s58/use", """
function tinp:skill/me
scoreboard players set #vh t.tmp 0
execute as @e[tag=t.en,distance=..6] run function tinp:skill/s58/hit
function tinp:skill/unown
execute if score #vh t.tmp matches 1.. run effect give @s minecraft:instant_health 1 0 true
execute if score #vh t.tmp matches 2.. run effect give @s minecraft:regeneration 3 2 true
particle minecraft:dust{color:[0.7,0.0,0.1],scale:1.5} ~ ~1 ~ 3 0.6 3 0 80 normal @a
playsound minecraft:entity.evoker.prepare_attack player @a ~ ~ ~ 1 1.3
""")
    F("skill/s58/hit", """
scoreboard players set #d t.tmp 50
function tinp:dmg/apply
scoreboard players add #vh t.tmp 1
particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.3 0.2 0.1 5 normal @a
""")
    # 59 scout drone
    F("skill/s59/use", f"""
function tinp:skill/at_look {{tag:"t.s59",life:200}}
execute as @e[type=minecraft:marker,tag=t.s59] at @s if score @s t.life matches 200 run tp @s ~ ~6 ~
playsound minecraft:entity.bee.loop player @a ~ ~ ~ 1 1.6
{msg("sk.m59", "정찰 드론 10초", "Scout drone 10 s", "green")}
""")
    F("skill/s59/ent", """
execute if score @s t.life matches ..0 run return run kill @s
particle minecraft:end_rod ~ ~ ~ 0.2 0.1 0.2 0 2 force @a
execute unless score #t20 t.sys matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
effect give @e[tag=t.en,distance=..14] minecraft:glowing 2 0 true
function tinp:skill/unown
playsound minecraft:block.note_block.bit player @a ~ ~ ~ 0.5 2
""")
    # 60 toxic gas
    F("skill/s60/use", f"""
function tinp:skill/at_look {{tag:"t.s60",life:160}}
playsound minecraft:entity.llama.spit player @a ~ ~ ~ 1 0.5
{msg("sk.m60", "독가스 8초", "Toxic gas 8 s", "dark_green")}
""")
    F("skill/s60/ent", """
execute if score @s t.life matches ..0 run return run kill @s
particle minecraft:dust{color:[0.4,0.9,0.2],scale:2.5} ~ ~1 ~ 2.5 1 2.5 0 14 force @a
function tinp:skill/zone_hit {r:3.5,d:15,per:10}
execute unless score #t20 t.sys matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
effect give @e[tag=t.en,distance=..3.5] minecraft:nausea 4 0 true
function tinp:skill/unown
""")
    # 61 repulsor
    F("skill/s61/use", """
function tinp:skill/me
execute as @e[tag=t.en,distance=..6] run function tinp:skill/s61/hit
function tinp:skill/unown
particle minecraft:gust_emitter_small ~ ~1 ~ 0 0 0 0 1 normal @a
playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 1.5 0.7
""")
    F("skill/s61/hit", """
scoreboard players set #d t.tmp 30
function tinp:dmg/apply
scoreboard players set #ds t.tmp 8
execute at @s facing entity @a[tag=t.shooter,limit=1] feet rotated ~180 0 run function tinp:skill/step
""")
    # 62 war cry
    F("skill/s62/use", f"""
effect give @s minecraft:absorption 20 1 true
effect give @s minecraft:speed 6 1 true
function tinp:skill/me
effect give @e[tag=t.en,distance=..10] minecraft:weakness 6 1 true
function tinp:skill/unown
playsound minecraft:item.goat_horn.sound.0 player @a ~ ~ ~ 2 1
{msg("sk.m62", "함성!", "War cry!", "red")}
""")
    # 63 AT rocket (straight, strong)
    F("skill/s63/use", """
scoreboard players set #pdmg t.tmp 250
scoreboard players set #prad t.tmp 40
scoreboard players set #pspd t.tmp 20
scoreboard players set #pgrav t.tmp 0
scoreboard players set #ptype t.tmp 0
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players operation #own t.tmp = @s t.pid
execute anchored eyes positioned ^ ^ ^0.6 summon minecraft:marker run function tinp:proj/init
playsound minecraft:entity.firework_rocket.launch player @a ~ ~ ~ 1.5 0.5
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.4 1.6
""")
    # 64 time slow
    F("skill/s64/use", """
function tinp:skill/me
execute as @e[tag=t.en,distance=..12] run function tinp:skill/s64/hit
function tinp:skill/unown
particle minecraft:reverse_portal ~ ~1 ~ 5 1 5 0.02 120 normal @a
playsound minecraft:block.bell.resonate player @a ~ ~ ~ 1.5 0.6
""")
    F("skill/s64/hit", """
effect give @s minecraft:slowness 3 4 true
effect give @s minecraft:jump_boost 3 128 true
scoreboard players set @s t.jam 20
""")
    # 65 swap with the nearest enemy
    F("skill/s65/use", """
function tinp:skill/me
tag @e[tag=t.swp] remove t.swp
tag @e[tag=t.en,distance=..20,sort=nearest,limit=1] add t.swp
function tinp:skill/unown
execute unless entity @e[tag=t.swp] run scoreboard players set #skok t.tmp 0
execute unless entity @e[tag=t.swp] run return run title @s actionbar {"text":"20칸 안에 적이 없어요","color":"gray"}
summon minecraft:marker ~ ~ ~ {Tags:["t.swpm"]}
tp @s @e[tag=t.swp,limit=1]
tp @e[tag=t.swp] @e[type=minecraft:marker,tag=t.swpm,limit=1]
kill @e[type=minecraft:marker,tag=t.swpm]
tag @e[tag=t.swp] remove t.swp
particle minecraft:portal ~ ~1 ~ 0.3 0.6 0.3 0.5 40 normal @a
playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 0.8
""")
    # 66 bunker dome: glass only in empty space, removed after 8 s
    F("skill/s66/use", f"""
execute align xyz positioned ~0.5 ~ ~0.5 run function tinp:skill/s66/build
playsound minecraft:block.glass.place player @a ~ ~ ~ 1 0.8
{msg("sk.m66", "방탄 돔 8초", "Bunker dome 8 s", "aqua")}
""")
    F("skill/s66/build", """
fill ~-2 ~ ~-2 ~2 ~2 ~-2 minecraft:cyan_stained_glass replace minecraft:air
fill ~-2 ~ ~2 ~2 ~2 ~2 minecraft:cyan_stained_glass replace minecraft:air
fill ~-2 ~ ~-2 ~-2 ~2 ~2 minecraft:cyan_stained_glass replace minecraft:air
fill ~2 ~ ~-2 ~2 ~2 ~2 minecraft:cyan_stained_glass replace minecraft:air
fill ~-2 ~3 ~-2 ~2 ~3 ~2 minecraft:cyan_stained_glass replace minecraft:air
summon minecraft:marker ~ ~ ~ {Tags:["t.ske","t.s66","t.snew"]}
function tinp:skill/claim {life:160}
""")
    F("skill/s66/ent", """
execute if score @s t.life matches 1.. run return 0
fill ~-2 ~ ~-2 ~2 ~3 ~2 minecraft:air replace minecraft:cyan_stained_glass
playsound minecraft:block.glass.break player @a ~ ~ ~ 1 1
kill @s
""")


# ------------------------------------------------------------------ v0.6 skills 67..76
def _more2(p):
    F = p.fn
    msg = lambda key, ko, en, color="light_purple": (
        f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}')
    shot = """scoreboard players set #fx t.tmp 0
scoreboard players set #tr t.tmp 0
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players set #anyhit t.tmp 0
scoreboard players set #headhit t.tmp 0"""
    # 67 piercing round
    F("skill/s67/use", f"""
function tinp:skill/me
scoreboard players set #dmg t.tmp 180
scoreboard players set #head t.tmp 260
scoreboard players set #range t.tmp 480
scoreboard players set #pc t.tmp 6
{shot}
execute anchored eyes positioned ^ ^ ^0.3 run function tinp:shot/start
function tinp:skill/unown
execute anchored eyes run particle minecraft:end_rod ^ ^ ^1 0 0 0 0.05 6 normal @a
playsound minecraft:entity.firework_rocket.blast player @a ~ ~ ~ 2 0.6
playsound minecraft:item.trident.thunder player @a ~ ~ ~ 0.6 2
""")
    # 68 black hole
    F("skill/s68/use", f"""
function tinp:skill/at_look {{tag:"t.s68",life:60}}
playsound minecraft:block.portal.trigger player @a ~ ~ ~ 0.6 1.6
{msg("sk.m68", "블랙홀", "Black hole", "dark_purple")}
""")
    F("skill/s68/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s68/pop
particle minecraft:portal ~ ~1 ~ 1.5 1.5 1.5 1 30 force @a
particle minecraft:reverse_portal ~ ~1 ~ 0.2 0.2 0.2 0.02 6 force @a
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute as @e[tag=t.en,distance=0.8..7] at @s facing entity @e[type=minecraft:marker,tag=t.s68,sort=nearest,limit=1] feet positioned ^ ^ ^0.25 if block ~ ~ ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass run tp @s ~ ~ ~
function tinp:skill/unown
""")
    F("skill/s68/pop", """
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 60
scoreboard players set #prad t.tmp 35
function tinp:skill/boom
particle minecraft:reverse_portal ~ ~1 ~ 0 0 0 1.2 120 force @a
kill @s
""")
    # 69 chain lightning
    F("skill/s69/use", """
function tinp:skill/me
tag @e[tag=t.chn] remove t.chn
scoreboard players set #ch t.tmp 0
execute as @e[tag=t.en,distance=..16,sort=nearest,limit=1] at @s run function tinp:skill/s69/hit
function tinp:skill/unown
tag @e[tag=t.chn] remove t.chn
execute if score #ch t.tmp matches 0 run scoreboard players set #skok t.tmp 0
execute if score #ch t.tmp matches 0 run return run title @s actionbar {"text":"16칸 안에 적이 없어요","color":"gray"}
playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 1 1.6
""")
    F("skill/s69/hit", """
tag @s add t.chn
scoreboard players add #ch t.tmp 1
particle minecraft:electric_spark ~ ~1 ~ 0.3 0.8 0.3 0.3 40 force @a
playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 0.8 1.8
scoreboard players set #d t.tmp 70
function tinp:dmg/apply
execute if score #ch t.tmp matches 3.. run return 0
execute as @e[tag=t.en,tag=!t.chn,distance=..8,sort=nearest,limit=1] at @s run function tinp:skill/s69/hit
""")
    # 70 point blank: 3x3 pellets
    pel = "\n".join(f"execute anchored eyes positioned ^ ^ ^0.3 rotated ~{x} ~{y} run function tinp:shot/start"
                    for x in (-6, 0, 6) for y in (-4, 0, 4))
    F("skill/s70/use", f"""
function tinp:skill/me
scoreboard players set #dmg t.tmp 25
scoreboard players set #head t.tmp 35
scoreboard players set #range t.tmp 56
scoreboard players set #pc t.tmp 1
{shot}
{pel}
function tinp:skill/unown
particle minecraft:large_smoke ^ ^1.5 ^1 0.2 0.2 0.2 0.02 8 normal @a
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.8 1.6
""")
    # 71 toxic dart
    F("skill/s71/use", """
function tinp:skill/me
scoreboard players set #rs t.tmp 80
execute anchored eyes positioned ^ ^ ^0.5 run function tinp:skill/s71/step
function tinp:skill/unown
playsound minecraft:entity.arrow.shoot player @a ~ ~ ~ 1 1.8
""")
    F("skill/s71/step", """
execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[tag=t.en,dx=0,dy=0,dz=0,limit=1] run return run function tinp:skill/s71/hit
execute unless block ~ ~ ~ #tinp:ray_pass run return 0
scoreboard players remove #rs t.tmp 1
execute if score #rs t.tmp matches ..0 run return 0
particle minecraft:dust{color:[0.3,0.9,0.2],scale:0.6} ~ ~ ~ 0 0 0 0 1 force @a
execute positioned ^ ^ ^0.5 run function tinp:skill/s71/step
""")
    F("skill/s71/hit", """
scoreboard players set #d t.tmp 40
function tinp:dmg/apply
effect give @s minecraft:poison 5 1 true
effect give @s minecraft:glowing 6 0 true
return 1
""")
    # 72 decoy: an invulnerable armor stand (bullets stop on it); the generic skill/ent rule removes it at life 0
    F("skill/s72/use", f"""
function tinp:skill/spot
execute at @e[type=minecraft:marker,tag=t.spot,limit=1] run summon minecraft:armor_stand ~ ~ ~ {{Tags:["t.ske","t.s72","t.snew","t.tgt"],Invulnerable:1b,ShowArms:1b,equipment:{{head:{{id:"minecraft:player_head",count:1}},chest:{{id:"minecraft:leather_chestplate",count:1}},legs:{{id:"minecraft:leather_leggings",count:1}},feet:{{id:"minecraft:leather_boots",count:1}},mainhand:{{id:"minecraft:carrot_on_a_stick",count:1,components:{{"minecraft:item_model":"tinp:w/saber"}}}}}}}}
execute as @e[type=minecraft:armor_stand,tag=t.snew] positioned as @s run tp @s ~ ~ ~ ~ 0
kill @e[type=minecraft:marker,tag=t.spot]
function tinp:skill/claim {{life:200}}
playsound minecraft:entity.armor_stand.place player @a ~ ~ ~ 1 1
{msg("sk.m72", "미끼 인형 10초", "Decoy 10 s", "yellow")}
""")
    # 73 overshield
    F("skill/s73/use", f"""
effect give @s minecraft:absorption 10 2 true
particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.8 0.4 0.3 30 normal @a
playsound minecraft:block.beacon.power_select player @a ~ ~ ~ 1 1.4
{msg("sk.m73", "과충전 보호막 10초", "Overshield 10 s", "aqua")}
""")
    # 74 heal drone
    F("skill/s74/use", f"""
summon minecraft:item_display ~ ~2.6 ~ {{Tags:["t.ske","t.s74","t.snew"],item:{{id:"minecraft:beacon",count:1}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.4f,0.4f,0.4f]}},teleport_duration:2}}
function tinp:skill/claim {{life:200}}
playsound minecraft:entity.bee.loop player @a ~ ~ ~ 1 1.8
{msg("sk.m74", "치유 드론 10초", "Heal drone 10 s", "green")}
""")
    F("skill/s74/ent", """
execute if score @s t.life matches ..0 run return run kill @s
scoreboard players operation #own t.tmp = @s t.own
tag @a remove t.ow
execute as @a if score @s t.pid = #own t.tmp run tag @s add t.ow
execute unless entity @a[tag=t.ow,tag=!t.dead] run return run kill @s
execute at @a[tag=t.ow,limit=1] run tp @s ~ ~2.6 ~
execute if score #t20 t.sys matches 0 run effect give @a[tag=t.ow,limit=1] minecraft:regeneration 2 1 true
execute if score #t20 t.sys matches 0 at @s run particle minecraft:heart ~ ~-0.3 ~ 0.2 0.1 0.2 0 1 normal @a
tag @a remove t.ow
""")
    # 75 meteor
    F("skill/s75/use", f"""
function tinp:skill/at_look {{tag:"t.s75",life:30}}
playsound minecraft:entity.blaze.shoot player @a ~ ~ ~ 1 0.5
{msg("sk.m75", "유성 낙하", "Meteor incoming", "gold")}
""")
    F("skill/s75/ent", """
execute if score @s t.life matches 1.. run particle minecraft:dust{color:[1.0,0.3,0.0],scale:2.0} ~ ~0.2 ~ 2 0.05 2 0 10 force @a
execute if score @s t.life matches 1.. run particle minecraft:flame ~ ~10 ~ 0.4 3 0.4 0.05 12 force @a
execute if score @s t.life matches 1.. run return 0
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 120
scoreboard players set #prad t.tmp 40
function tinp:skill/boom
particle minecraft:lava ~ ~0.5 ~ 1.5 0.3 1.5 0 30 force @a
kill @s
""")
    # 78 Plan B: 1 s fuse (t.pb ticks), then a blast that only hurts enemies (credited to the user), then the user
    # survives on 1 HP (8%) or dies
    F("skill/s78/use", f"""
# 2026-12-15 (user request): not in the shooting range (t.skfree)
execute if entity @s[tag=t.skfree] run scoreboard players set #skok t.tmp 0
execute if entity @s[tag=t.skfree] run return run title @s actionbar {{"text":"이런! 여기서 죽으면 제작자가 혼내요! 쓰지 마세요!!","color":"red","bold":true}}
scoreboard players set @s t.pb 20
playsound minecraft:entity.tnt.primed player @a ~ ~ ~ 1.5 1
particle minecraft:flame ~ ~1 ~ 0.3 0.6 0.3 0.05 30 normal @a
{msg("sk.m78", "플랜 B 작동!", "Plan B armed!", "red")}
""")
    F("skill/s78/tick", """
scoreboard players remove @s t.pb 1
particle minecraft:smoke ~ ~1.2 ~ 0.3 0.5 0.3 0.02 6 normal @a
execute if score @s t.pb matches 10 run playsound minecraft:block.note_block.pling player @a ~ ~ ~ 1.5 2
execute if score @s t.pb matches ..0 run function tinp:skill/s78/boom
""")
    F("skill/s78/boom", """
scoreboard players reset @s t.pb
execute if entity @s[gamemode=spectator] run return 0
function tinp:skill/me
scoreboard players set #skd t.tmp 1
execute as @e[tag=t.en,distance=..4] run function tinp:skill/s78/hit {d:500}
execute as @e[tag=t.en,distance=4..7] run function tinp:skill/s78/hit {d:250}
function tinp:skill/unown
particle minecraft:explosion_emitter ~ ~1 ~ 1.5 0.5 1.5 0 4 force @a
particle minecraft:flame ~ ~1 ~ 2.5 1 2.5 0.2 120 force @a
particle minecraft:large_smoke ~ ~1 ~ 2 1 2 0.05 60 force @a
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 3 0.6
playsound minecraft:entity.dragon_fireball.explode player @a ~ ~ ~ 2 0.8
effect clear @s minecraft:absorption
execute store result score #pb t.tmp run random value 1..100
execute if score #pb t.tmp matches ..8 run return run function tinp:skill/s78/live
damage @s 1000 tinp:skill
""")
    F("skill/s78/hit", """
$scoreboard players set #d t.tmp $(d)
execute if score @s t.kev matches 1.. run function tinp:dmg/kev
function tinp:dmg/apply
""")
    # survive on half a heart: take (health - 1) damage
    F("skill/s78/live", f"""
execute store result score #h t.tmp run data get entity @s Health 10
scoreboard players remove #h t.tmp 10
execute if score #h t.tmp matches 1.. store result storage tinp:tmp pb.d float 0.1 run scoreboard players get #h t.tmp
execute if score #h t.tmp matches 1.. run function tinp:skill/s78/live_m with storage tinp:tmp pb
title @s title {comp(T(p, "sk.m78b", "기적의 생존!", "Miraculous survival!", color="gold", bold=True))}
""")
    F("skill/s78/live_m", "$damage @s $(d) tinp:zone")
    # 77 zone ward: 12 s of zone protection (t.zsh, seconds spent outside the zone), at most 60
    F("skill/s77/use", f"""
scoreboard players add @s t.zsh 12
execute if score @s t.zsh matches 61.. run scoreboard players set @s t.zsh 60
effect give @s minecraft:regeneration 4 0 true
particle minecraft:end_rod ~ ~1 ~ 0.5 0.9 0.5 0.05 30 normal @a
playsound minecraft:block.conduit.activate player @a ~ ~ ~ 1 1.3
{msg("sk.m77", "자기장 차단막 +12초", "Zone ward +12 s", "aqua")}
""")
    # 76 fireball
    F("skill/s76/use", """
function tinp:skill/ray {n:80}
function tinp:skill/me
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run scoreboard players set @e[tag=t.en,distance=..3] t.burn 60
function tinp:skill/unown
scoreboard players operation #own t.tmp = @s t.pid
scoreboard players set #pdmg t.tmp 70
scoreboard players set #prad t.tmp 25
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run function tinp:skill/boom
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run particle minecraft:flame ~ ~0.5 ~ 1.2 0.6 1.2 0.05 60 force @a
kill @e[type=minecraft:marker,tag=t.rayp]
execute anchored eyes run particle minecraft:flame ^ ^ ^1.5 0.1 0.1 0.1 0.02 10 normal @a
playsound minecraft:entity.blaze.shoot player @a ~ ~ ~ 1 1
""")


# ------------------------------------------------------------------ charges, items, use
def _core(p):
    for s in SKILLS:
        n, key, ko, en, model, mx, cd, kills = s[:8]
        p.fn(f"skill/equip_{n}", f"""
scoreboard players set @s t.sk {n}
scoreboard players set @s t.skx {mx}
scoreboard players set @s t.skd {cd * 20}
scoreboard players set @s t.skq {kills}
scoreboard players set @s t.skc {mx}
scoreboard players set @s t.skr 0
scoreboard players set @s t.skk 0
scoreboard players set @s t.skm 0
scoreboard players set @s t.swa 0
function tinp:skill/item
""")
        if n in _v11.ITEM_DYN:
            # the model changes (checkmate: one per chess piece, si.m set from the player's score)
            sd = s[:4] + (_v11.ITEM_DYN[n][0],) + s[5:]
            p.fn(f"skill/s{n}/item", "\n".join(['$data modify storage tinp:tmp si.sl set value "$(sl)"'] + _v11.ITEM_DYN[n][1] +
                                               [f"function tinp:skill/s{n}/item_m with storage tinp:tmp si"]))
            p.fn(f"skill/s{n}/item_m", f"$item replace entity @s $(sl) with {_item(p, sd, '$(c)').replace(',sk:1b,', ',sk:1b,' + _v11.ITEM_DYN[n][2] + ',')}")
        else:
            p.fn(f"skill/s{n}/item", f"$item replace entity @s $(sl) with {_item(p, s, '$(c)')}")
        # slot 2 (double skills): the same, with the slot-2 scores swapped in
        p.fn(f"skill/equip2_{n}", f"""
function tinp:skill/swap
function tinp:skill/equip_{n}
function tinp:skill/swap
""")
    empty = T(p, "sk.empty", "✦ 스킬 충전 중", "✦ Skill recharging", italic=False, color="dark_gray")
    # slot 1 = hotbar.7 (custom_data sq1), slot 2 = hotbar.8 (sq2, slot 9 since 2026-12-14) while the slot-2 scores are swapped in (tag t.sw2)
    p.fn("skill/item", "\n".join([
        # t.skfree (mode pack shooting range, 2026-12-15): skills on for this player whatever #skon says
        "execute unless score #skon t.sys matches 1 unless entity @s[tag=t.skfree] unless entity @s[tag=t.skaug] run return 0",
        'data modify storage tinp:tmp si.sl set value "hotbar.7"',
        # 2026-12-15 (user request): one skill slot -> slot 9 (hotbar.8); two slots (#dbl) -> slots 8 and 9
        'execute unless score @s t.dbl matches 1 run data modify storage tinp:tmp si.sl set value "hotbar.8"',
        'data modify storage tinp:tmp si.f set value "sq1"',
        'execute if entity @s[tag=t.sw2] run data modify storage tinp:tmp si.sl set value "hotbar.8"',
        'execute if entity @s[tag=t.sw2] run data modify storage tinp:tmp si.f set value "sq2"',
        "function tinp:skill/clear_m with storage tinp:tmp si",
        "execute store result storage tinp:tmp si.c int 1 run scoreboard players get @s t.skc",
        # no skill in this slot: a gray placeholder keeps the slot locked (battle royale lock #sklock, or slot 2 with #dbl)
        "execute unless score @s t.sk matches 1.. if score #sklock t.sys matches 1 run return run function tinp:skill/none_m with storage tinp:tmp si",
        "execute unless score @s t.sk matches 1.. if entity @s[tag=t.sw2] if score @s t.dbl matches 1 run return run function tinp:skill/none_m with storage tinp:tmp si",
        "execute unless score @s t.sk matches 1.. run return 0",
        # a drawn skill weapon stays in the hand even when that was the last charge
        "execute if score @s t.skc matches ..0 if score @s t.swa matches 1.. run data modify storage tinp:tmp si.c set value 1",
        "execute if score @s t.skc matches ..0 unless score @s t.swa matches 1.. run return run function tinp:skill/empty_m with storage tinp:tmp si"] +
        [f"execute if score @s t.sk matches {s[0]} run return run function tinp:skill/s{s[0]}/item with storage tinp:tmp si" for s in SKILLS]))
    p.fn("skill/clear_m", "$clear @s *[minecraft:custom_data~{$(f):1b}]")
    p.fn("skill/empty_m", f'$item replace entity @s $(sl) with minecraft:carrot_on_a_stick[minecraft:item_model="minecraft:gray_dye",minecraft:custom_name={comp(empty)},minecraft:custom_data={cdata(EMPTY)[:-1]},sk:1b,$(f):1b}}]')
    none = T(p, "sk.none", "✦ 빈 스킬 칸", "✦ Empty skill slot", italic=False, color="dark_gray")
    none_l = [T(p, "sk.none_l", "스킬 카드를 쓰면 이 칸에 스킬이 들어옵니다", "Use a skill card to fill this slot", italic=False, color="gray")]
    p.fn("skill/none_m", f'$item replace entity @s $(sl) with minecraft:carrot_on_a_stick[minecraft:item_model="minecraft:light_gray_dye",minecraft:custom_name={comp(none)},minecraft:lore={comp(none_l)},minecraft:custom_data={cdata(EMPTY)[:-1]},sk:1b,sn:1b,$(f):1b}}]')
    # skill hotbar slots hold only their skill item: anything else put there is moved to a free inventory slot
    # (or dropped at the feet when the inventory is full), then the skill item is put back
    free = [f"inventory.{i}" for i in range(27) if i != 8] + [f"hotbar.{i}" for i in range(7)]   # inventory.8 = menu
    # copy to the first free slot (or drop it), then always empty the source slot: before 2026-12-14 the source was left
    # for skill/item to overwrite, and when that failed the item was copied again every tick (duplication bug)
    p.fn("skill/evict", """
$function tinp:skill/evict_go {sl:"$(sl)"}
$item replace entity @s $(sl) with minecraft:air
""")
    p.fn("skill/evict_go", "\n".join(
        [f"$execute unless items entity @s {sl} * run return run item replace entity @s {sl} from entity @s $(sl)" for sl in free] +
        ['summon minecraft:item ~ ~0.5 ~ {Tags:["t.ev"],PickupDelay:40,Item:{id:"minecraft:stone",count:1}}',
         "$item replace entity @e[type=minecraft:item,tag=t.ev,limit=1] contents from entity @s $(sl)",
         "tag @e[type=minecraft:item,tag=t.ev] remove t.ev"]))
    p.fn("skill/lock1", """
execute if score @s t.dbl matches 1 if items entity @s hotbar.7 * unless items entity @s hotbar.7 *[minecraft:custom_data~{sk:1b}] run function tinp:skill/evict {sl:"hotbar.7"}
execute unless score @s t.dbl matches 1 if items entity @s hotbar.8 * unless items entity @s hotbar.8 *[minecraft:custom_data~{sk:1b}] run function tinp:skill/evict {sl:"hotbar.8"}
function tinp:skill/item
""")
    p.fn("skill/lock2", """
execute if items entity @s hotbar.8 * unless items entity @s hotbar.8 *[minecraft:custom_data~{sk:1b}] run function tinp:skill/evict {sl:"hotbar.8"}
function tinp:skill/swap
function tinp:skill/item
function tinp:skill/swap
""")
    # swap the slot-1 and slot-2 skill scores (t.sk2 ... ) so every skill function works on slot 2 unchanged
    pairs = [("t.sk", "t.sk2"), ("t.skc", "t.s2c"), ("t.skx", "t.s2x"), ("t.skd", "t.s2d"), ("t.skq", "t.s2q"),
             ("t.skr", "t.s2r"), ("t.skk", "t.s2k"), ("t.skm", "t.s2m"),
             ("t.swa", "t.w2a"), ("t.swt", "t.w2t"), ("t.swc", "t.w2c")]   # drawn skill weapon of the slot
    p.fn("skill/swap", "\n".join(
        [f"scoreboard players operation @s {a} >< @s {b}" for a, b in pairs] +
        ["execute if entity @s[tag=t.sw2] run return run tag @s remove t.sw2", "tag @s add t.sw2"]))
    p.fn("skill/use2", """
function tinp:skill/swap
function tinp:skill/use
function tinp:skill/swap
""")
    p.fn("skill/hud2", """
function tinp:skill/swap
function tinp:skill/hud
function tinp:skill/swap
""")
    p.fn("skill/tick2", """
function tinp:skill/swap
execute if score @s t.skc < @s t.skx run function tinp:skill/recharge
execute if score @s t.sk matches 17 run function tinp:skill/s17/track
execute if score @s t.swa matches 1.. run function tinp:skill/sw/tick
function tinp:skill/swap
""")
    p.fn("skill/onkill2", """
function tinp:skill/swap
scoreboard players add @s t.skk 1
execute if score @s t.skk >= @s t.skq if score @s t.skc < @s t.skx run function tinp:skill/gain
function tinp:skill/swap
""")
    # skill PvP (#skpvp t.sys 1): every kill refills both slots
    p.fn("skill/refill", """
scoreboard players operation @s t.skc = @s t.skx
scoreboard players set @s t.skr 0
scoreboard players set @s t.skk 0
execute if score @s t.sk matches 1.. run function tinp:skill/item
execute unless score @s t.sk2 matches 1.. run return 0
function tinp:skill/swap
scoreboard players operation @s t.skc = @s t.skx
scoreboard players set @s t.skr 0
scoreboard players set @s t.skk 0
function tinp:skill/item
function tinp:skill/swap
""")
    # double skills on/off (#dbl t.sys): slot 2 only exists while it is on. {on:0|1}
    p.fn("skill/double", """
$scoreboard players set #dbl t.sys $(on)
execute if score #dbl t.sys matches 0 as @a run function tinp:skill/remove2
""")
    p.fn("skill/remove2", """
clear @s *[minecraft:custom_data~{sq2:1b}]
scoreboard players set @s t.sk2 0
scoreboard players set @s t.s2c 0
scoreboard players set @s t.s2x 0
""")
    # random skill into slot 2 (double-up when nothing was chosen)
    p.fn("skill/rand2", f"""
execute store result score #ri t.tmp run random value 1..{len(SKILLS)}
function tinp:skill/rand2_i
execute if score @s t.sk2 = @s t.sk run function tinp:skill/rand2_again
""")
    # random skill into slot 1 when a player has none (skill PvP); not saved as the menu choice
    p.fn("skill/rand1", f"""
execute store result score #ri t.tmp run random value 1..{len(SKILLS)}
function tinp:skill/rand1_i
""")
    p.fn("skill/rand1_i", "\n".join(f"execute if score #ri t.tmp matches {i + 1} run return run function tinp:skill/equip_{sk[0]}" for i, sk in enumerate(SKILLS)))
    # put both skill items back (after a clear)
    p.fn("skill/items_all", """
function tinp:skill/item
execute unless score @s t.dbl matches 1 unless score @s t.sk2 matches 1.. run return 0
function tinp:skill/swap
function tinp:skill/item
function tinp:skill/swap
""")
    p.fn("skill/rand2_again", f"""
execute store result score #ri t.tmp run random value 1..{len(SKILLS)}
function tinp:skill/rand2_i
""")
    p.fn("skill/rand2_i", "\n".join(f"execute if score #ri t.tmp matches {i + 1} run return run function tinp:skill/equip2_{sk[0]}" for i, sk in enumerate(SKILLS)))
    # new game: back to the skill chosen in the menu (t.skb); skills from battle-royale skill cards do not carry over
    p.fn("skill/base", """
execute unless score @s t.skb matches -2147483648.. run scoreboard players operation @s t.skb = @s t.sk
function tinp:skill/reset_state
execute if score #dblc t.sys matches 1 run return run function tinp:skill/remove
execute unless score @s t.skb matches 1.. run return run function tinp:skill/remove
execute store result storage tinp:tmp sb.n int 1 run scoreboard players get @s t.skb
function tinp:skill/equip_m with storage tinp:tmp sb
""")
    p.fn("skill/equip_m", "$function tinp:skill/equip_$(n)")
    p.fn("skill/equip2_m", "$function tinp:skill/equip2_$(n)")
    # slot 2 at a new game: the menu choice (t.s2b), a random skill in double-up modes, nothing when doubles are off
    p.fn("skill/base2", """
function tinp:skill/remove2
execute unless score @s t.dbl matches 1 run return 0
execute if score #dblc t.sys matches 1 run return run function tinp:skill/items_all
execute if score @s t.s2b matches 1.. store result storage tinp:tmp sb.n int 1 run scoreboard players get @s t.s2b
execute if score @s t.s2b matches 1.. run return run function tinp:skill/equip2_m with storage tinp:tmp sb
function tinp:skill/rand2
""")
    p.fn("skill/remove", """
clear @s *[minecraft:custom_data~{sq1:1b}]
scoreboard players set @s t.sk 0
scoreboard players set @s t.skc 0
scoreboard players set @s t.skx 0
""")
    # per player, every tick (only once a skill was chosen)
    # skills are allowed only while #skon is 1 (mode pack: Skill PvP / battle royale / double-up; alone: battle royale
    # maps). Otherwise every skill item disappears and none is given. Nobody has skill items in the mode lobby.
    p.fn("skill/off", """
execute if items entity @s container.* *[minecraft:custom_data~{sk:1b}] run clear @s *[minecraft:custom_data~{sk:1b}]
execute if items entity @s weapon.offhand *[minecraft:custom_data~{sk:1b}] run item replace entity @s weapon.offhand with minecraft:air
""")
    p.fn("skill/tick", """
# 2026-12-15: two skill slots per player (#dbl for everyone, or the tag t.dbl2 from a 무작위 능력 모드 passive)
scoreboard players operation @s t.dbl = #dbl t.sys
execute if entity @s[tag=t.dbl2] run scoreboard players set @s t.dbl 1
# gun lock (교란 · 최면) and skill lock count down even where skills are off (2026-12-16)
execute if score @s t.jam matches 1.. run scoreboard players remove @s t.jam 1
execute if score @s t.sdis matches 1.. run scoreboard players remove @s t.sdis 1
execute if entity @s[tag=md.lobby] run return 0
execute unless score #skon t.sys matches 1 unless entity @s[tag=t.skfree] unless entity @s[tag=t.skaug] run return run function tinp:skill/off
execute if score @s t.dbl matches 1 if score @s t.sk matches 1.. unless entity @s[gamemode=spectator] unless items entity @s hotbar.7 *[minecraft:custom_data~{sq1:1b}] run function tinp:skill/lock1
execute if score @s t.dbl matches 1 if score #sklock t.sys matches 1 unless entity @s[gamemode=spectator] unless items entity @s hotbar.7 *[minecraft:custom_data~{sq1:1b}] run function tinp:skill/lock1
execute unless score @s t.dbl matches 1 if score @s t.sk matches 1.. unless entity @s[gamemode=spectator] unless items entity @s hotbar.8 *[minecraft:custom_data~{sq1:1b}] run function tinp:skill/lock1
execute unless score @s t.dbl matches 1 if score #sklock t.sys matches 1 unless entity @s[gamemode=spectator] unless items entity @s hotbar.8 *[minecraft:custom_data~{sq1:1b}] run function tinp:skill/lock1
execute if score @s t.dbl matches 1 unless entity @s[gamemode=spectator] unless items entity @s hotbar.8 *[minecraft:custom_data~{sq2:1b}] run function tinp:skill/lock2
execute if score @s t.skg matches 1.. run scoreboard players remove @s t.skg 1
execute if score @s t.skc < @s t.skx run function tinp:skill/recharge
execute if score @s t.sk2 matches 1.. unless entity @s[tag=t.sw2] run function tinp:skill/tick2
# checkmate (skill 139): a new chess piece every time the item is taken in hand
execute if score @s t.sk matches 139 run function tinp:skill/s139/tick
execute if score @s t.sk2 matches 139 run function tinp:skill/s139/tick
execute if score @s t.sk matches 17 run function tinp:skill/s17/track
execute if entity @s[tag=t.mg] run function tinp:skill/s2/tick
execute if score @s t.sbar matches 1.. run function tinp:skill/s26/tick
execute if entity @s[tag=t.qk] run function tinp:skill/s24/tick
execute if entity @s[tag=t.qkf] run function tinp:skill/s24/after
execute if score @s t.chg matches 1.. run function tinp:skill/s18/tick
execute if score @s t.grt matches 1.. run function tinp:skill/s36/tick
execute if score @s t.scl matches 1.. run function tinp:skill/s42/tick
execute if score @s t.srap matches 1.. run function tinp:skill/s37/tick
execute if score @s t.sgold matches 1.. run scoreboard players remove @s t.sgold 1
execute if score @s t.pb matches 1.. run function tinp:skill/s78/tick
execute if score @s t.swa matches 1.. run function tinp:skill/sw/tick
""")
    p.fn("skill/recharge", """
scoreboard players add @s t.skr 1
execute if score @s t.skr >= @s t.skd run function tinp:skill/gain
""")
    p.fn("skill/gain", """
scoreboard players set @s t.skr 0
scoreboard players set @s t.skk 0
scoreboard players add @s t.skc 1
function tinp:skill/item
playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 1 1.4
""")
    p.fn("skill/onkill", """
execute if score @s t.sgold matches 1.. run function tinp:skill/s41/kill
scoreboard players add @s t.skk 1
execute if score @s t.skk >= @s t.skq if score @s t.skc < @s t.skx run function tinp:skill/gain
execute if score @s t.sk2 matches 1.. run function tinp:skill/onkill2
# 2026-12-15 (user request): skill PvP no longer refills every skill on a kill (the cycle was too fast); like every
# mode, a charge comes back after the skill's wait or after its own number of kills (t.skq), whichever comes first
""")
    p.fn("skill/use", "\n".join([
        "execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sn:1b}] run return run title @s actionbar " + comp(T(p, "sk.none_u", "빈 스킬 칸 · 스킬 카드를 쓰면 채워져요", "Empty skill slot · use a skill card to fill it", color="gray")),
        "execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sq2:1b}] unless entity @s[tag=t.sw2] run return run function tinp:skill/use2",
        "execute if score @s t.swa matches 1.. run return 0",   # a drawn skill weapon fires from skill/sw/tick
        "execute if score @s t.skg matches 1.. run return 0",
        "execute if entity @s[tag=t.mg] run return 0",
        "scoreboard players set @s t.skg 6"] + _v12.USE_PRE + [
        f"execute if score @s t.held matches {EMPTY} run return run title @s actionbar {{\"translate\":\"tinp.sk.wait\",\"fallback\":\"스킬 충전 중\",\"color\":\"gray\"}}",
        "execute if score @s t.sdis matches 1.. run return run title @s actionbar {\"translate\":\"tinp.sk.dis\",\"fallback\":\"무력화됨: 스킬을 쓸 수 없어요\",\"color\":\"red\"}",
        "execute if score @s t.skc matches ..0 run return run title @s actionbar {\"translate\":\"tinp.sk.wait\",\"fallback\":\"스킬 충전 중\",\"color\":\"gray\"}",
        "scoreboard players set #skok t.tmp 1"] +
        [f"execute if score @s t.sk matches {s[0]} run function tinp:skill/s{s[0]}/use" for s in SKILLS] +
        ["execute if score #skok t.tmp matches 1 run function tinp:skill/spend"]))
    p.t("sk.wait", "스킬 충전 중", "Skill recharging")
    p.t("sk.dis", "무력화됨: 스킬을 쓸 수 없어요", "Disrupted: no skills")
    p.fn("skill/spend", """
scoreboard players remove @s t.skc 1
function tinp:skill/item
""")
    p.fn("skill/hud", """
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sn:1b}] run return run title @s actionbar {"translate":"tinp.sk.none_u","fallback":"빈 스킬 칸 · 스킬 카드를 쓰면 채워져요","color":"gray"}
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{sq2:1b}] unless entity @s[tag=t.sw2] run return run function tinp:skill/hud2
execute if score @s t.swa matches 1.. run return run function tinp:skill/sw/hud
scoreboard players operation @s t.ssec = @s t.skd
scoreboard players operation @s t.ssec -= @s t.skr
scoreboard players add @s t.ssec 19
scoreboard players operation @s t.ssec /= #20 t.c
execute if score @s t.skc >= @s t.skx run return run title @s actionbar [{"translate":"tinp.sk.hud","fallback":"✦ 우클릭: 스킬","color":"light_purple"},{"text":"   "},{"score":{"name":"@s","objective":"t.skc"},"color":"yellow","bold":true},{"text":" / ","color":"dark_gray"},{"score":{"name":"@s","objective":"t.skx"},"color":"gray"}]
title @s actionbar [{"translate":"tinp.sk.hud","fallback":"✦ 우클릭: 스킬","color":"light_purple"},{"text":"   "},{"score":{"name":"@s","objective":"t.skc"},"color":"yellow","bold":true},{"text":" / ","color":"dark_gray"},{"score":{"name":"@s","objective":"t.skx"},"color":"gray"},{"text":"   +1: ","color":"dark_gray"},{"score":{"name":"@s","objective":"t.ssec"},"color":"aqua"},{"translate":"tinp.sk.sec","fallback":"초","color":"aqua"},{"translate":"tinp.sk.orkill","fallback":" 또는 처치 ","color":"dark_gray"},{"score":{"name":"@s","objective":"t.skk"},"color":"red"},{"text":"/","color":"dark_gray"},{"score":{"name":"@s","objective":"t.skq"},"color":"red"}]
""")
    p.t("sk.orkill", " 또는 처치 ", " or kills ")
    p.t("sk.hud", "✦ 우클릭: 스킬", "✦ Right-click: skill")
    p.t("sk.sec", "초", "s")
    # skill entities (markers etc.) tick from sys/tick
    p.fn("skill/ent", """
scoreboard players remove @s t.life 1
execute if entity @s[tag=t.stur] run return run function tinp:skill/s1/ent
execute if entity @s[tag=t.mgseat] run return run function tinp:skill/s2/seat
execute if entity @s[tag=t.swall] run return run function tinp:skill/wall_tick
execute if entity @s[tag=t.smine] run return run function tinp:skill/s8/ent
execute if entity @s[tag=t.sair] run return run function tinp:skill/s9/ent
execute if entity @s[tag=t.smed] run return run function tinp:skill/s10/ent
execute if entity @s[tag=t.sanc] run return 0
execute if entity @s[tag=t.srw] run return 0
execute if entity @s[tag=t.swolf] run return run function tinp:skill/s20/ent
execute if entity @s[tag=t.sblade] run return run function tinp:skill/s22/ent
execute if entity @s[tag=t.smerc] run return run function tinp:skill/s23/ent
execute if entity @s[tag=t.smsl] run return run function tinp:skill/s27/ent
execute if entity @s[tag=t.brl] run return run function tinp:skill/s29/ent
execute if entity @s[tag=t.slas] run return run function tinp:skill/s39/ent
execute if entity @s[tag=t.sgrav] run return run function tinp:skill/s40/ent
execute if entity @s[tag=t.strap] run return run function tinp:skill/s43/ent
execute if entity @s[tag=t.shld] run return run function tinp:skill/s45/ent
execute if entity @s[tag=t.s46] run return run function tinp:skill/s46/ent
execute if entity @s[tag=t.s48] run return run function tinp:skill/s48/ent
execute if entity @s[tag=t.s52] run return run function tinp:skill/s52/ent
execute if entity @s[tag=t.s53] run return run function tinp:skill/s53/ent
execute if entity @s[tag=t.s54] run return run function tinp:skill/s54/ent
execute if entity @s[tag=t.s59] run return run function tinp:skill/s59/ent
execute if entity @s[tag=t.s60] run return run function tinp:skill/s60/ent
execute if entity @s[tag=t.s66] run return run function tinp:skill/s66/ent
execute if entity @s[tag=t.s68] run return run function tinp:skill/s68/ent
execute if entity @s[tag=t.s74] run return run function tinp:skill/s74/ent
execute if entity @s[tag=t.s75] run return run function tinp:skill/s75/ent
""" + _v7.ENT_LINES + _v8.ENT_LINES + _v9.ENT_LINES + _v10.ENT_LINES + _v11.ENT_LINES + _v12.ENT_LINES + """execute if entity @s[tag=t.shldv] if score @s t.life matches 1.. run return 0
execute if score @s t.life matches ..0 run kill @s
""")


# ------------------------------------------------------------------ shared helpers
def _helpers(p):
    # owner = player whose t.pid equals #own; tags him t.shooter and every other live player t.en
    p.fn("skill/own", """
tag @a remove t.shooter
tag @e[tag=t.en] remove t.en
execute as @a if score @s t.pid = #own t.tmp run tag @s add t.shooter
tag @a[tag=t.tgt,tag=!t.shooter,tag=!t.dead,gamemode=!spectator] add t.en
scoreboard players set #skd t.tmp 1
tag @e[type=!minecraft:player,tag=t.tgt,tag=!t.ske,tag=!t.stp] add t.en
# teams (t.team >= 1, infection pack): teammates of the owner are not enemies
scoreboard players set #ot t.tmp 0
execute as @a[tag=t.shooter,limit=1] run scoreboard players operation #ot t.tmp = @s t.team
execute if score #ot t.tmp matches 1.. as @a[tag=t.en] if score @s t.team = #ot t.tmp run tag @s remove t.en
""")
    p.fn("skill/me", """
scoreboard players operation #own t.tmp = @s t.pid
function tinp:skill/own
""")
    p.fn("skill/unown", """
tag @a remove t.shooter
tag @e[tag=t.en] remove t.en
""")
    # new skill entities: tag t.snew -> owner, life
    p.fn("skill/claim", """
$scoreboard players set @e[tag=t.snew] t.life $(life)
scoreboard players operation @e[tag=t.snew] t.own = @s t.pid
tag @e[tag=t.snew] remove t.snew
""")
    # explosion at the current position: #own #pdmg (0.1 HP) #prad (0.1 blocks)
    p.fn("skill/boom", """
scoreboard players set #skd t.tmp 1
summon minecraft:marker ~ ~ ~ {Tags:["t.bm"]}
execute as @e[type=minecraft:marker,tag=t.bm,limit=1] run function tinp:skill/boom2
""")
    p.fn("skill/boom2", """
scoreboard players operation @s t.own = #own t.tmp
scoreboard players operation @s t.pdmg = #pdmg t.tmp
scoreboard players operation @s t.prad = #prad t.tmp
scoreboard players set @s t.team 0
function tinp:proj/boom
""")
    # hitscan shot from the current position/rotation, owner already tagged t.shooter. {d}
    p.fn("skill/gunfire", """
$scoreboard players set #dmg t.tmp $(d)
$scoreboard players set #head t.tmp $(d)
scoreboard players set #range t.tmp 100
scoreboard players set #pc t.tmp 1
scoreboard players set #fx t.tmp 0
scoreboard players set #tr t.tmp 0
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players set #anyhit t.tmp 0
scoreboard players set #headhit t.tmp 0
function tinp:shot/start
particle minecraft:small_flame ^ ^ ^0.6 0 0 0 0.01 2 normal @a
playsound minecraft:entity.firework_rocket.blast player @a ~ ~ ~ 0.6 1.7
""")
    # look-point raycast from the eyes: leaves a marker t.rayp. {n} half-blocks
    p.fn("skill/ray", """
$scoreboard players set #rs t.tmp $(n)
execute anchored eyes positioned ^ ^ ^ run function tinp:skill/ray_step
""")
    p.fn("skill/ray_step", """
execute unless block ~ ~ ~ #tinp:ray_pass positioned ^ ^ ^-0.5 run return run summon minecraft:marker ~ ~ ~ {Tags:["t.rayp"]}
scoreboard players remove #rs t.tmp 1
execute if score #rs t.tmp matches ..0 run return run summon minecraft:marker ~ ~ ~ {Tags:["t.rayp"]}
execute positioned ^ ^ ^0.5 run function tinp:skill/ray_step
""")
    # drop a marker to the ground (max 64), then settle in 0.1 steps so it stands on the floor
    p.fn("skill/drop", """
scoreboard players set #rs t.tmp 128
function tinp:skill/drop_step
scoreboard players set #rs t.tmp 5
execute at @s run function tinp:skill/settle
""")
    p.fn("skill/settle", """
execute unless block ~ ~-0.1 ~ #tinp:ray_pass run return 0
scoreboard players remove #rs t.tmp 1
execute if score #rs t.tmp matches ..0 run return 0
tp @s ~ ~-0.1 ~
execute at @s run function tinp:skill/settle
""")
    # floor spot for placed skills: marker t.spot 1.5 blocks ahead (level, ignoring pitch), at the feet if a wall is
    # in the way, dropped onto the floor
    p.fn("skill/spot", """
kill @e[type=minecraft:marker,tag=t.spot]
execute rotated ~ 0 positioned ^ ^ ^1.5 align xz positioned ~0.5 ~0.5 ~0.5 if block ~ ~ ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass run summon minecraft:marker ~ ~ ~ {Tags:["t.spot"]}
execute unless entity @e[type=minecraft:marker,tag=t.spot] align xz positioned ~0.5 ~0.5 ~0.5 run summon minecraft:marker ~ ~ ~ {Tags:["t.spot"]}
execute as @e[type=minecraft:marker,tag=t.spot] at @s run function tinp:skill/drop
""")
    p.fn("skill/drop_step", """
execute unless block ~ ~-0.5 ~ #tinp:ray_pass run return 0
scoreboard players remove #rs t.tmp 1
execute if score #rs t.tmp matches ..0 run return 0
tp @s ~ ~-0.5 ~
execute at @s run function tinp:skill/drop_step
""")
    # walk forward in half blocks while feet and head are free: #ds steps
    p.fn("skill/step", """
execute unless block ^ ^ ^0.5 #tinp:ray_pass run return 0
execute unless block ^ ^1 ^0.5 #tinp:ray_pass run return 0
execute positioned ^ ^ ^0.5 run tp @s ~ ~ ~
scoreboard players remove #ds t.tmp 1
execute if score #ds t.tmp matches 1.. positioned ^ ^ ^0.5 run function tinp:skill/step
""")
    # walls: {blk,hw,h1,life,tag}; along x when facing south/north, else along z
    p.fn("skill/wall", """
$data modify storage tinp:tmp wl set value {blk:"$(blk)",hw:$(hw),h1:$(h1),life:$(life)}
execute if entity @s[y_rotation=-45..45] rotated ~ 0 positioned ^ ^ ^2 align xyz positioned ~0.5 ~ ~0.5 run return run function tinp:skill/wall_x with storage tinp:tmp wl
execute if entity @s[y_rotation=135..180] rotated ~ 0 positioned ^ ^ ^2 align xyz positioned ~0.5 ~ ~0.5 run return run function tinp:skill/wall_x with storage tinp:tmp wl
execute if entity @s[y_rotation=-180..-135] rotated ~ 0 positioned ^ ^ ^2 align xyz positioned ~0.5 ~ ~0.5 run return run function tinp:skill/wall_x with storage tinp:tmp wl
execute rotated ~ 0 positioned ^ ^ ^2 align xyz positioned ~0.5 ~ ~0.5 run function tinp:skill/wall_z with storage tinp:tmp wl
""")
    p.fn("skill/wall_x", """
$fill ~-$(hw) ~ ~ ~$(hw) ~$(h1) ~ $(blk) keep
$summon minecraft:marker ~ ~ ~ {Tags:["t.ske","t.swall","t.wx","t.snew"],data:{blk:"$(blk)",hw:$(hw),h1:$(h1)}}
$function tinp:skill/claim {life:$(life)}
""")
    p.fn("skill/wall_z", """
$fill ~ ~ ~-$(hw) ~ ~$(h1) ~$(hw) $(blk) keep
$summon minecraft:marker ~ ~ ~ {Tags:["t.ske","t.swall","t.wz","t.snew"],data:{blk:"$(blk)",hw:$(hw),h1:$(h1)}}
$function tinp:skill/claim {life:$(life)}
""")
    p.fn("skill/wall_tick", """
execute if score @s t.life matches 1.. run return 0
execute if entity @s[tag=t.wx] run function tinp:skill/wall_rx with entity @s data
execute if entity @s[tag=t.wz] run function tinp:skill/wall_rz with entity @s data
kill @s
""")
    p.fn("skill/wall_rx", "$fill ~-$(hw) ~ ~ ~$(hw) ~$(h1) ~ minecraft:air replace $(blk)")
    p.fn("skill/wall_rz", "$fill ~ ~ ~-$(hw) ~ ~$(h1) ~$(hw) minecraft:air replace $(blk)")
    # reserve ammo: one magazine more for every gun / full
    p.fn("skill/ammo_mag", "\n".join(f"scoreboard players add @s t.r{w.id} {w.mag}" for w in WEAPONS if w.mag))
    p.fn("skill/ammo_res", "\n".join(f"scoreboard players set @s t.r{w.id} {w.res}" for w in WEAPONS if w.mag))
    # cleanup when a player dies or leaves
    # ---------------------------------------------------------------- labels over placed skills (2026-12-15)
    # User request: placed skills show the time left and their health. A text_display (t.slab, same t.slid) floats
    # over each one; every 5 ticks skill/lbl_tick rewrites it and moves it along (rolling barrels). Hidden traps
    # (mine 8, trip wire 43, bear trap 54) get none; the turret (1) has its own label.
    # tag, height over the entity (blocks), health: (score, divisor, max text) or None
    LBL = [("t.shld", 2.4, ("t.skm", 10, "40")), ("t.s66", 4.4, None), ("t.s72", 2.3, None), ("t.s74", 0.7, None),
           ("t.swall", 3.4, None), ("t.smed", 1.6, None), ("t.brl", 1.4, ("#brl", 1, "3")), ("t.s91", 3.2, None),
           ("t.s92", 1.8, None), ("t.wls", 2.1, ("t.wlh", 2, "3"))]
    p.fn("skill/lbl_all", "\n".join(
        ["tag @e[type=minecraft:text_display,tag=t.slab] remove t.slok"] +
        [f"execute as @e[tag=t.ske,tag={t},tag=!t.slb] at @s run function tinp:skill/lbl_new {{h:{h},hs:{round(h * 10)}}}" for t, h, hp in LBL] +
        ["execute as @e[tag=t.slb] at @s run function tinp:skill/lbl_tick",
         "kill @e[type=minecraft:text_display,tag=t.slab,tag=!t.slok]"]))
    p.fn("skill/lbl_new", """
tag @s add t.slb
scoreboard players add #slid t.sys 1
scoreboard players operation @s t.slid = #slid t.sys
$scoreboard players set @s t.slh $(hs)
$summon minecraft:text_display ~ ~$(h) ~ {Tags:["t.slab","t.slnew"],billboard:"center",background:1073741824,shadow:1b,brightness:{sky:15,block:15},teleport_duration:3,text:"",transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.8f,0.8f,0.8f]}}
scoreboard players operation @e[type=minecraft:text_display,tag=t.slnew] t.slid = @s t.slid
tag @e[type=minecraft:text_display,tag=t.slnew] add t.slok
tag @e[type=minecraft:text_display,tag=t.slnew] remove t.slnew
""")
    hp_lines = []
    for t, h, hp in LBL:
        if not hp:
            continue
        obj, div, mx = hp
        if obj == "#brl":   # barrel: 3 hits
            hp_lines += [f"execute if entity @s[tag={t}] run scoreboard players set #hp t.tmp 3",
                         f"execute if entity @s[tag={t}] run scoreboard players operation #hp t.tmp -= @s t.qkt"]
        else:
            hp_lines += [f"execute if entity @s[tag={t}] run scoreboard players operation #hp t.tmp = @s {obj}"]
            if div > 1:
                hp_lines += [f"execute if entity @s[tag={t}] run scoreboard players set #k t.tmp {div}",
                             f"execute if entity @s[tag={t}] run scoreboard players operation #hp t.tmp /= #k t.tmp"]
        hp_lines += [f'execute if entity @s[tag={t}] run data modify storage tinp:tmp sl.mx set value "{mx}"']
    p.fn("skill/lbl_tick", "\n".join(
        ["scoreboard players set #hp t.tmp -1",
         "scoreboard players operation #s t.tmp = @s t.life",
         "scoreboard players add #s t.tmp 19",
         "scoreboard players operation #s t.tmp /= #20 t.c",
         "execute store result storage tinp:tmp sl.s int 1 run scoreboard players get #s t.tmp",
         "execute store result storage tinp:tmp sl.h float 0.1 run scoreboard players get @s t.slh",
         'data modify storage tinp:tmp sl.mx set value ""'] + hp_lines +
        ["scoreboard players set #m t.tmp 0",
         "execute if score #hp t.tmp matches 0.. run scoreboard players set #m t.tmp 1",
         # map barrels (life of years): health only
         "execute if score @s t.life matches 100000.. run scoreboard players set #m t.tmp 2",
         "execute if score #hp t.tmp matches ..0 run scoreboard players set #hp t.tmp 0",
         "execute store result storage tinp:tmp sl.p int 1 run scoreboard players get #hp t.tmp",
         "scoreboard players operation #sid t.tmp = @s t.slid",
         "execute as @e[type=minecraft:text_display,tag=t.slab] if score @s t.slid = #sid t.tmp run function tinp:skill/lbl_set with storage tinp:tmp sl"]))
    p.fn("skill/lbl_set", """
tag @s add t.slok
$tp @s ~ ~$(h) ~
$execute if score #m t.tmp matches 0 run data modify entity @s text set value {text:"⏱ $(s)초",color:"aqua",bold:true}
$execute if score #m t.tmp matches 1 run data modify entity @s text set value [{text:"⏱ $(s)초",color:"aqua",bold:true},{text:"  ❤ $(p)/$(mx)",color:"red",bold:true}]
$execute if score #m t.tmp matches 2 run data modify entity @s text set value {text:"❤ $(p)/$(mx)",color:"red",bold:true}
""")
    # 2026-12-15 (user request): leaving the shooting range removes what the player's skills placed (their own
    # end functions run next tick: life 1, e.g. skill walls take their blocks away) and resets the skill state
    p.fn("skill/clean_own", """
scoreboard players operation #cid t.tmp = @s t.pid
execute as @e[tag=t.ske] if score @s t.own = #cid t.tmp run scoreboard players set @s t.life 1
function tinp:skill/reset_state
function tinp:skill/refill
""")
    p.fn("skill/reset_state", "\n".join(_v12.RESET_LINES) + """
scoreboard players reset @s t.pb
attribute @s minecraft:fall_damage_multiplier modifier remove tinp:pdrop
scoreboard players set @s t.lcs 0
scoreboard players set @s t.pdo 0
scoreboard players set @s t.swa 0
scoreboard players set @s t.w2a 0
execute if entity @s[tag=t.mg] run function tinp:skill/s2/off
ride @s dismount
effect clear @s minecraft:invisibility
tag @s remove t.qk
tag @s remove t.qkf
tag @s remove t.rapid
tag @s remove t.cloak
scoreboard players set @s t.sbar 0
scoreboard players set @s t.chg 0
scoreboard players set @s t.grt 0
scoreboard players set @s t.scl 0
scoreboard players set @s t.srap 0
scoreboard players set @s t.sgold 0
attribute @s minecraft:fall_damage_multiplier modifier remove tinp:qk
attribute @s minecraft:gravity modifier remove tinp:qkg
scoreboard players operation #own t.tmp = @s t.pid
execute as @e[type=minecraft:interaction,tag=t.shld] if score @s t.own = #own t.tmp run function tinp:skill/s45/end
attribute @s minecraft:movement_speed modifier remove tinp:shld
""")


# ------------------------------------------------------------------ the skills
def _skills(p):
    F = p.fn
    msg = lambda key, ko, en, color="light_purple": (
        f'title @s actionbar {{"translate":"{p.t(key, ko, en)}","fallback":"{ko}","color":"{color}","bold":true}}')

    # 1 sentry turret --------------------------------------------------------
    # 2026-12-14: placed on the floor in front (skill/spot; was ^ ^ ^1.5, under the floor when looking down),
    # 45 s, 30 HP hitbox (t.sturh, enemy bullets and blasts), label with HP and seconds left
    F("skill/s1/use", f"""
function tinp:skill/spot
execute at @e[type=minecraft:marker,tag=t.spot,limit=1] run function tinp:skill/s1/place
kill @e[type=minecraft:marker,tag=t.spot]
playsound minecraft:block.anvil.place player @a ~ ~ ~ 0.7 1.4
{msg("sk.m1", "⚙ 센트리 터렛 설치 (45초 · 체력 30 · 탄 150)", "⚙ Sentry turret placed (45 s, 30 HP, 150 rounds)", "aqua")}
""")
    F("skill/s1/place", f"""
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.stur","t.snew"]}}
summon minecraft:interaction ~ ~ ~ {{Tags:["t.stp","t.sturh","t.tgt","t.snew"],width:0.9f,height:1.1f,response:0b}}
summon minecraft:text_display ~ ~1.95 ~ {{Tags:["t.stp","t.sturl","t.snew"],billboard:"center",background:0,shadow:1b,brightness:{{sky:15,block:15}},text:{{text:"⚙ 30 HP · 45s",color:"aqua"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.6f,0.6f]}}}}
summon minecraft:block_display ~ ~ ~ {{Tags:["t.stp","t.snew"],block_state:{{id:"minecraft:polished_deepslate"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.45f,0f,-0.45f],scale:[0.9f,0.2f,0.9f]}}}}
summon minecraft:block_display ~ ~ ~ {{Tags:["t.stp","t.snew"],block_state:{{id:"minecraft:iron_block"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.12f,0.2f,-0.12f],scale:[0.24f,0.9f,0.24f]}}}}
summon minecraft:item_display ~ ~1.3 ~ {{Tags:["t.stp","t.sthead","t.snew"],item:{{id:"minecraft:crossbow",count:1}},item_display:"fixed",teleport_duration:2,transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.8f,0.8f,0.8f]}}}}
scoreboard players set @e[tag=t.snew,tag=t.stur] t.skm 150
scoreboard players set @e[tag=t.snew,tag=t.sturh] t.qkt 0
function tinp:skill/claim {{life:900}}
""")
    F("skill/s1/hit", """
scoreboard players set #sh t.tmp -1
scoreboard players operation #sh t.tmp = @a[tag=t.shooter,limit=1] t.pid
execute if score @s t.own = #sh t.tmp run return 0
scoreboard players operation @s t.qkt += #d t.tmp
playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.4 1.8
particle minecraft:crit ~ ~0.6 ~ 0.2 0.3 0.2 0.1 6 normal @a
""")
    F("skill/s1/label", """
$data modify entity @e[type=minecraft:text_display,tag=t.sturl,distance=..2.5,limit=1] text set value {text:"⚙ $(hp) HP · $(s)s",color:"aqua"}
""")
    F("skill/s1/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s1/end
execute if score @s t.skm matches ..0 run return run function tinp:skill/s1/end
scoreboard players set #tdm t.tmp 0
scoreboard players operation #tdm t.tmp = @e[type=minecraft:interaction,tag=t.sturh,distance=..0.3,limit=1] t.qkt
execute if score #tdm t.tmp matches 300.. run return run function tinp:skill/s1/end
execute if score #t20 t.sys matches 0 run function tinp:skill/s1/hud
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players operation #tt t.tmp %= #4 t.c
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute positioned ~ ~1.3 ~ if entity @e[tag=t.en,distance=..24] facing entity @e[tag=t.en,distance=..24,sort=nearest,limit=1] eyes run function tinp:skill/s1/fire
function tinp:skill/unown
""")
    F("skill/s1/fire", """
scoreboard players remove @s t.skm 1
execute positioned ~ ~-1.3 ~ as @e[type=minecraft:item_display,tag=t.sthead,distance=..0.2] positioned ~ ~1.3 ~ run tp @s ~ ~ ~ ~ ~
function tinp:skill/gunfire {d:15}
""")
    F("skill/s1/hud", """
scoreboard players set #k t.tmp 300
scoreboard players operation #k t.tmp -= #tdm t.tmp
scoreboard players set #c t.tmp 10
scoreboard players operation #k t.tmp /= #c t.tmp
execute store result storage tinp:tmp th.hp int 1 run scoreboard players get #k t.tmp
scoreboard players operation #k t.tmp = @s t.life
scoreboard players set #c t.tmp 20
scoreboard players operation #k t.tmp /= #c t.tmp
execute store result storage tinp:tmp th.s int 1 run scoreboard players get #k t.tmp
function tinp:skill/s1/label with storage tinp:tmp th
""")
    F("skill/s1/end", """
kill @e[tag=t.stp,distance=..2.5]
particle minecraft:poof ~ ~0.8 ~ 0.3 0.4 0.3 0.02 10 normal @a
playsound minecraft:block.anvil.destroy player @a ~ ~ ~ 0.5 1.4
kill @s
""")

    # 2 mounted LMG ------------------------------------------------------------
    F("skill/s2/use", f"""
scoreboard players set #skok t.tmp 0
execute unless block ~ ~-0.2 ~ #tinp:ray_pass unless entity @s[tag=t.mg] run function tinp:skill/s2/mount
execute if block ~ ~-0.2 ~ #tinp:ray_pass run {msg("sk.m2no", "땅 위에서만 설치할 수 있어요", "Set it up on the ground", "red")}
""")
    F("skill/s2/mount", f"""
execute unless score @s t.mga matches 1.. run scoreboard players set @s t.mga 300
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:item_display ~ ~0.6 ~ {{Tags:["t.ske","t.mgseat","t.snew"]}}
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.mgp","t.snew"],block_state:{{id:"minecraft:polished_blackstone"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.6f,0f,-0.06f],scale:[1.2f,0.12f,0.12f]}}}}
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.mgp","t.snew"],block_state:{{id:"minecraft:polished_blackstone"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.06f,0f,-0.6f],scale:[0.12f,0.12f,1.2f]}}}}
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.mgp","t.snew"],block_state:{{id:"minecraft:iron_block"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.08f,0f,-0.08f],scale:[0.16f,0.6f,0.16f]}}}}
function tinp:skill/claim {{life:72000}}
ride @s mount @e[type=minecraft:item_display,tag=t.mgseat,distance=..2,sort=nearest,limit=1]
tag @s add t.mg
playsound minecraft:block.anvil.place player @a ~ ~ ~ 0.8 0.8
{msg("sk.m2", "거치식 경기관총 · 우클릭 사격 · 웅크리면 내림", "Mounted LMG · right-click to fire · sneak to get off", "gold")}
""")
    # while mounted: fire every 2 ticks while right-click is held; leaving the seat (sneak) ends it
    F("skill/s2/tick", """
scoreboard players set #onv t.tmp 0
execute on vehicle if entity @s[tag=t.mgseat] run scoreboard players set #onv t.tmp 1
execute if score #onv t.tmp matches 0 run return run function tinp:skill/s2/off
title @s actionbar [{"translate":"tinp.sk.mlmg","fallback":"✦ 거치식 경기관총","color":"gold"},{"text":"   "},{"score":{"name":"@s","objective":"t.mga"},"color":"yellow","bold":true}]
execute unless score @s t.hold matches 1.. run return 0
execute unless score @s t.held matches 122 run return 0
scoreboard players add @s t.skm 1
scoreboard players operation #tt t.tmp = @s t.skm
scoreboard players operation #tt t.tmp %= #2 t.c
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players remove @s t.mga 1
tag @s add t.shooter
scoreboard players set #dmg t.tmp 45
scoreboard players set #head t.tmp 90
scoreboard players set #range t.tmp 160
scoreboard players set #pc t.tmp 2
scoreboard players set #fx t.tmp 0
scoreboard players set #tr t.tmp 0
scoreboard players set #pl t.tmp 1
scoreboard players set #sp t.tmp 60
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players set #anyhit t.tmp 0
scoreboard players set #headhit t.tmp 0
function tinp:shot/pellets
function tinp:gun/sound {pit:1.9}
function tinp:fx/muzzle
execute if score #anyhit t.tmp matches 1 run function tinp:fx/hitmark
tag @s remove t.shooter
execute if score @s t.mga matches ..0 run function tinp:skill/s2/empty
""")
    p.t("sk.mlmg", "✦ 거치식 경기관총", "✦ Mounted LMG")
    F("skill/s2/off", """
tag @s remove t.mg
scoreboard players operation #own t.tmp = @s t.pid
execute as @e[type=minecraft:item_display,tag=t.mgseat] if score @s t.own = #own t.tmp run scoreboard players set @s t.life 0
""")
    F("skill/s2/empty", """
ride @s dismount
function tinp:skill/s2/off
scoreboard players set @s t.mga 0
function tinp:skill/spend
playsound minecraft:block.dispenser.fail player @s ~ ~ ~ 0.8 1
""")
    F("skill/s2/seat", """
execute if score @s t.life matches 1.. run return 0
kill @e[tag=t.mgp,distance=..1.5]
kill @s
""")

    # 3 grenade launcher -----------------------------------------------------
    F("skill/s3/use", """
scoreboard players set #pdmg t.tmp 160
scoreboard players set #prad t.tmp 35
scoreboard players set #pspd t.tmp 18
scoreboard players set #pgrav t.tmp 1
scoreboard players set #ptype t.tmp 0
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players operation #own t.tmp = @s t.pid
execute anchored eyes positioned ^ ^ ^0.6 summon minecraft:marker run function tinp:proj/init
playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.4 1.8
playsound minecraft:item.crossbow.shoot player @a ~ ~ ~ 1 0.7
""")

    # 4 invulnerable ---------------------------------------------------------
    F("skill/s4/use", f"""
scoreboard players set @s t.prot 100
effect give @s minecraft:resistance 5 4 true
particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.3 30 normal @a
playsound minecraft:item.totem.use player @a ~ ~ ~ 0.6 1.4
{msg("sk.m4", "무적 5초", "Invulnerable 5 s", "gold")}
""")
    # 5 energy shield ---------------------------------------------------------
    F("skill/s5/use", f"""
effect give @s minecraft:absorption 20 2 true
particle minecraft:enchanted_hit ~ ~1 ~ 0.5 0.7 0.5 0.1 20 normal @a
playsound minecraft:item.shield.block player @a ~ ~ ~ 1 1.3
{msg("sk.m5", "에너지 방패 (6칸)", "Energy shield (6 hearts)", "aqua")}
""")
    # 6 radar ----------------------------------------------------------------
    F("skill/s6/use", f"""
function tinp:skill/me
effect give @e[tag=t.en] minecraft:glowing 5 0 true
function tinp:skill/unown
playsound minecraft:block.beacon.activate player @s ~ ~ ~ 1 1.8
{msg("sk.m6", "레이더: 적 위치 표시 5초", "Radar: enemies revealed for 5 s", "green")}
""")
    # 7 barricade / 14 reinforced wall / 21 tactical shield ------------------------
    F("skill/s7/use", """
function tinp:skill/wall {blk:"minecraft:waxed_oxidized_copper_grate",hw:2,h1:1,life:900}
playsound minecraft:block.copper_grate.place player @a ~ ~ ~ 1 0.8
""")
    F("skill/s14/use", """
function tinp:skill/wall {blk:"minecraft:reinforced_deepslate",hw:2,h1:2,life:400}
playsound minecraft:block.deepslate.place player @a ~ ~ ~ 1 0.6
""")
    F("skill/s21/use", """
function tinp:skill/wall {blk:"minecraft:light_blue_stained_glass",hw:1,h1:1,life:500}
playsound minecraft:block.glass.place player @a ~ ~ ~ 1 1.2
""")
    # 8 mine ------------------------------------------------------------------
    F("skill/s8/use", f"""
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.smine","t.snew"]}}
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.smp","t.snew"],block_state:{{id:"minecraft:heavy_weighted_pressure_plate"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.5f,0f,-0.5f],scale:[1f,1f,1f]}}}}
function tinp:skill/claim {{life:2400}}
playsound minecraft:block.stone_pressure_plate.click_on player @a ~ ~ ~ 1 0.6
{msg("sk.m8", "지뢰 설치 · 1.5초 뒤 작동", "Mine placed · arms in 1.5 s", "red")}
""")
    F("skill/s8/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s8/gone
execute if score @s t.life matches 2371.. run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute if entity @e[tag=t.en,distance=..1.3] run function tinp:skill/s8/boom
function tinp:skill/unown
""")
    F("skill/s8/boom", """
scoreboard players set #pdmg t.tmp 150
scoreboard players set #prad t.tmp 35
function tinp:skill/boom
function tinp:skill/s8/gone
""")
    F("skill/s8/gone", """
kill @e[tag=t.smp,distance=..0.6]
kill @s
""")
    # 9 airstrike ------------------------------------------------------------
    F("skill/s9/use", f"""
function tinp:skill/ray {{n:128}}
execute as @e[type=minecraft:marker,tag=t.rayp] at @s run function tinp:skill/drop
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.sair","t.snew"]}}
kill @e[type=minecraft:marker,tag=t.rayp]
function tinp:skill/claim {{life:70}}
playsound minecraft:item.goat_horn.sound.1 player @a ~ ~ ~ 1.5 1
{msg("sk.m9", "공습 요청: 2초 뒤 폭격", "Airstrike incoming in 2 s", "red")}
""")
    F("skill/s9/ent", """
execute if score @s t.life matches 30.. run particle minecraft:dust{color:[1.0,0.1,0.1],scale:2.0} ~ ~0.2 ~ 2.5 0.05 2.5 0 12 force @a
execute if score @s t.life matches 30 run function tinp:skill/s9/bomb
execute if score @s t.life matches 20 run function tinp:skill/s9/bomb
execute if score @s t.life matches 10 run function tinp:skill/s9/bomb
execute if score @s t.life matches ..0 run kill @s
""")
    F("skill/s9/bomb", """
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 200
scoreboard players set #prad t.tmp 40
execute store result storage tinp:tmp ab.x float 0.1 run random value -25..25
execute store result storage tinp:tmp ab.z float 0.1 run random value -25..25
function tinp:skill/s9/bomb_m with storage tinp:tmp ab
""")
    F("skill/s9/bomb_m", "$execute positioned ~$(x) ~ ~$(z) run function tinp:skill/boom")
    # 10 medic beacon ----------------------------------------------------------
    F("skill/s10/use", f"""
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.smed","t.snew"]}}
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.smdp","t.snew"],block_state:{{id:"minecraft:beacon"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.3f,0f,-0.3f],scale:[0.6f,0.6f,0.6f]}}}}
function tinp:skill/claim {{life:300}}
playsound minecraft:block.beacon.activate player @a ~ ~ ~ 1 1.4
{msg("sk.m10", "의료 비컨 15초", "Medic beacon 15 s", "green")}
""")
    F("skill/s10/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s10/gone
particle minecraft:happy_villager ~ ~0.5 ~ 2.5 0.3 2.5 0 2 normal @a
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players operation #tt t.tmp %= #40 t.c
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
execute as @a[distance=..5] if score @s t.pid = #own t.tmp run effect give @s minecraft:instant_health 1 0 true
particle minecraft:heart ~ ~1 ~ 2 0.5 2 0 6 normal @a
""")
    F("skill/s10/gone", """
kill @e[tag=t.smdp,distance=..0.6]
kill @s
""")
    # 11 frost wave -----------------------------------------------------------
    F("skill/s11/use", """
function tinp:skill/me
scoreboard players set #d t.tmp 60
execute as @e[tag=t.en,distance=..8] run function tinp:skill/s11/hit
function tinp:skill/unown
particle minecraft:snowflake ~ ~1 ~ 4 0.5 4 0.05 120 normal @a
playsound minecraft:block.glass.break player @a ~ ~ ~ 1 0.6
playsound minecraft:entity.player.hurt_freeze player @a ~ ~ ~ 1 1
""")
    F("skill/s11/hit", """
scoreboard players set #d t.tmp 60
function tinp:dmg/apply
effect give @s minecraft:slowness 6 2 true
effect give @s minecraft:weakness 6 1 true
""")
    # 12 adrenaline -----------------------------------------------------------
    F("skill/s12/use", f"""
function tinp:skill/s12/fx
{msg("sk.m12", "아드레날린!", "Adrenaline!", "red")}
""")
    F("skill/s12/fx", """
effect give @s minecraft:speed 10 1 true
effect give @s minecraft:regeneration 8 1 true
effect give @s minecraft:absorption 30 1 true
function tinp:skill/ammo_res
playsound minecraft:entity.player.levelup player @s ~ ~ ~ 0.6 1.6
""")
    # 13 dash / 15 blink --------------------------------------------------------
    F("skill/s13/use", """
scoreboard players set #ds t.tmp 16
execute rotated ~ 0 run function tinp:skill/step
effect give @s minecraft:speed 2 1 true
effect give @s minecraft:resistance 1 3 true
playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 0.9 1.2
particle minecraft:gust ~ ~0.5 ~ 0 0 0 0 1 normal @a
""")
    F("skill/s15/use", """
particle minecraft:portal ~ ~1 ~ 0.3 0.6 0.3 0.5 30 normal @a
scoreboard players set #ds t.tmp 20
execute rotated ~ 0 run function tinp:skill/step
particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.6 0.3 0.05 30 normal @a
playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 1.2
""")
    # 16 anchor ----------------------------------------------------------------
    F("skill/s16/use", f"""
scoreboard players operation #own t.tmp = @s t.pid
tag @e[tag=t.sanc] remove t.mine
execute as @e[type=minecraft:marker,tag=t.sanc] if score @s t.own = #own t.tmp run tag @s add t.mine
execute if entity @e[tag=t.sanc,tag=t.mine] run return run function tinp:skill/s16/go
scoreboard players set #skok t.tmp 0
summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.sanc","t.snew"]}}
execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:block_display ~ ~ ~ {{Tags:["t.sancd","t.snew"],block_state:{{id:"minecraft:lodestone"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.25f,0f,-0.25f],scale:[0.5f,0.5f,0.5f]}}}}
function tinp:skill/claim {{life:72000}}
playsound minecraft:block.lodestone.place player @a ~ ~ ~ 1 1
{msg("sk.m16", "닻을 놓았어요 · 다시 우클릭하면 돌아와요", "Anchor dropped · click again to return", "aqua")}
""")
    F("skill/s16/go", """
particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.6 0.3 0.05 30 normal @a
tp @s @e[tag=t.sanc,tag=t.mine,limit=1]
execute at @e[tag=t.sanc,tag=t.mine,limit=1] run kill @e[tag=t.sancd,distance=..1]
kill @e[tag=t.sanc,tag=t.mine]
playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 0.8
""")
    # 17 rewind ----------------------------------------------------------------
    # 2026-12-18 (user approved C4): was "remember a spot every 3 s" (like 16 차원 닻) -> where you were 3 s ago, with
    # that health: a history marker t.srw every 10 ticks (life 61, its t.rwt = the health then), use takes the oldest
    F("skill/s17/track", """
scoreboard players add @s t.rwt 1
execute if score @s t.rwt matches 10.. run function tinp:skill/s17/mark
""")
    F("skill/s17/mark", """
scoreboard players set @s t.rwt 0
execute if entity @s[gamemode=spectator] run return 0
# markers of the old 17 lived 72000 ticks
kill @e[type=minecraft:marker,tag=t.srw,scores={t.life=62..}]
summon minecraft:marker ~ ~ ~ {Tags:["t.ske","t.srw","t.snew"]}
execute store result score @e[type=minecraft:marker,tag=t.snew,limit=1] t.rwt run data get entity @s Health
tp @e[type=minecraft:marker,tag=t.snew,limit=1] @s
function tinp:skill/claim {life:61}
""")
    F("skill/s17/use", """
scoreboard players operation #own t.tmp = @s t.pid
scoreboard players set #rwl t.tmp 999
execute as @e[type=minecraft:marker,tag=t.srw] if score @s t.own = #own t.tmp run scoreboard players operation #rwl t.tmp < @s t.life
execute if score #rwl t.tmp matches 999 run return run scoreboard players set #skok t.tmp 0
tag @e[tag=t.srw] remove t.mine
execute as @e[type=minecraft:marker,tag=t.srw] if score @s t.own = #own t.tmp if score @s t.life = #rwl t.tmp run tag @s add t.mine
particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.6 0.3 0.05 30 normal @a
execute store result score #rwh t.tmp run data get entity @s Health
scoreboard players operation #rwd t.tmp = @e[type=minecraft:marker,tag=t.srw,tag=t.mine,limit=1] t.rwt
scoreboard players operation #rwd t.tmp -= #rwh t.tmp
tp @s @e[type=minecraft:marker,tag=t.srw,tag=t.mine,limit=1]
execute if score #rwd t.tmp matches 12.. run effect give @s minecraft:instant_health 1 2 true
execute if score #rwd t.tmp matches 6..11 run effect give @s minecraft:instant_health 1 1 true
execute if score #rwd t.tmp matches 2..5 run effect give @s minecraft:instant_health 1 0 true
execute as @e[type=minecraft:marker,tag=t.srw] if score @s t.own = #own t.tmp run kill @s
execute at @s run particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.6 0.3 0.05 30 normal @a
playsound minecraft:block.respawn_anchor.deplete player @a ~ ~ ~ 1 1.4
""")
    # 18 charge ----------------------------------------------------------------
    F("skill/s18/use", f"""
scoreboard players set @s t.chg 40
tag @a remove t.chit
playsound minecraft:entity.minecart.riding player @a ~ ~ ~ 1 1.2
{msg("sk.m18", "돌진! (웅크리면 멈춤)", "Charge! (sneak to stop)", "gold")}
""")
    F("skill/s18/tick", """
scoreboard players remove @s t.chg 1
execute if entity @s[tag=t.crouch] run scoreboard players set @s t.chg 0
scoreboard players set #ds t.tmp 1
execute rotated ~ 0 run function tinp:skill/step
execute if score #ds t.tmp matches 1.. run scoreboard players set @s t.chg 0
particle minecraft:cloud ~ ~0.3 ~ 0.3 0.2 0.3 0.02 3 normal @a
execute as @e[type=minecraft:marker,tag=t.swall,distance=..3] run scoreboard players set @s t.life 0
function tinp:skill/me
execute as @e[tag=t.en,tag=!t.chit,distance=..1.6] run function tinp:skill/s18/hit
function tinp:skill/unown
""")
    F("skill/s18/hit", """
tag @s add t.chit
scoreboard players set #d t.tmp 50
function tinp:dmg/apply
scoreboard players set @s t.stun 40
playsound minecraft:entity.player.attack.knockback player @a ~ ~ ~ 1 0.7
""")
    # 19 disrupt ---------------------------------------------------------------
    F("skill/s19/use", """
function tinp:skill/me
execute as @e[tag=t.en,distance=..10] run function tinp:skill/s19/hit
function tinp:skill/unown
particle minecraft:sculk_soul ~ ~1 ~ 4 0.5 4 0.02 60 normal @a
playsound minecraft:block.beacon.deactivate player @a ~ ~ ~ 1.5 0.6
""")
    F("skill/s19/hit", """
scoreboard players set @s t.sdis 200
scoreboard players set @s t.prot 0
effect clear @s minecraft:resistance
scoreboard players set @s t.chg 0
execute if entity @s[tag=t.mg] run ride @s dismount
effect give @s minecraft:glowing 3 0 true
title @s actionbar {"translate":"tinp.sk.dis","fallback":"무력화됨: 스킬을 쓸 수 없어요","color":"red"}
""")
    # 20 wolves ----------------------------------------------------------------
    F("skill/s20/use", f"""
execute positioned ^1 ^ ^1 run summon minecraft:wolf ~ ~ ~ {{NoAI:1b,Invulnerable:1b,PersistenceRequired:1b,Silent:1b,Tags:["t.ske","t.swolf","t.snew"]}}
execute positioned ^-1 ^ ^1 run summon minecraft:wolf ~ ~ ~ {{NoAI:1b,Invulnerable:1b,PersistenceRequired:1b,Silent:1b,Tags:["t.ske","t.swolf","t.snew"]}}
function tinp:skill/claim {{life:300}}
playsound minecraft:entity.wolf.howl player @a ~ ~ ~ 1 1
{msg("sk.m20", "추적 늑대 15초", "Tracker wolves 15 s", "gray")}
""")
    F("skill/s20/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/gone
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
tag @e[tag=t.wtg] remove t.wtg
tag @e[tag=t.en,distance=..24,sort=nearest,limit=1] add t.wtg
execute unless entity @e[tag=t.wtg] run function tinp:skill/s20/home
execute if entity @e[tag=t.wtg] run function tinp:skill/s20/hunt
execute if block ~ ~-0.2 ~ #tinp:ray_pass run tp @s ~ ~-0.4 ~
function tinp:skill/unown
""")
    F("skill/s20/hunt", """
execute if score #t20 t.sys matches 0 run effect give @e[tag=t.wtg] minecraft:glowing 1 0 true
scoreboard players remove @s t.skm 1
execute if score @s t.skm matches ..0 if entity @e[tag=t.wtg,distance=..1.8] run return run function tinp:skill/s20/bite
execute unless entity @e[tag=t.wtg,distance=..1.4] facing entity @e[tag=t.wtg,limit=1] feet rotated ~ 0 run function tinp:skill/s20/step
""")
    F("skill/s20/home", """
execute if entity @a[tag=t.shooter,distance=..3] run return 0
execute if entity @a[tag=t.shooter,distance=24..] run return run tp @s @a[tag=t.shooter,limit=1]
execute facing entity @a[tag=t.shooter,limit=1] feet rotated ~ 0 run function tinp:skill/s20/step
""")
    F("skill/s20/step", """
execute if block ^ ^0.4 ^0.6 #tinp:ray_pass if block ^ ^1 ^0.6 #tinp:ray_pass run return run tp @s ^ ^ ^0.32 ~ ~
execute if block ^ ^1.4 ^0.6 #tinp:ray_pass if block ^ ^2 ^0.6 #tinp:ray_pass if block ~ ~1.5 ~ #tinp:ray_pass run return run tp @s ^ ^1 ^0.32 ~ ~
tp @s ~ ~ ~ ~ ~
""")
    F("skill/s20/bite", """
scoreboard players set @s t.skm 20
execute facing entity @e[tag=t.wtg,limit=1] feet run tp @s ~ ~ ~ ~ 0
playsound minecraft:entity.wolf.growl player @a ~ ~ ~ 1 1.2
particle minecraft:crit ~ ~0.8 ~ 0.3 0.3 0.3 0.1 6 normal @a
scoreboard players set #d t.tmp 30
execute as @e[tag=t.wtg,limit=1] run function tinp:dmg/apply
effect give @e[tag=t.wtg] minecraft:slowness 1 1 true
""")
    F("skill/gone", """
particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 8 normal @a
tp @s ~ -200 ~
kill @s
""")
    # 22 flying blades ------------------------------------------------------------
    blade = ('summon minecraft:item_display ~ ~1.2 ~ {{Tags:["t.ske","t.sblade","t.snew"],Rotation:[{r}f,0f],'
             'item:{{id:"minecraft:netherite_sword",count:1}},item_display:"fixed",teleport_duration:2,'
             'transformation:{{left_rotation:[0f,0f,0.3827f,0.9239f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.9f,0.9f,0.9f]}}}}')
    F("skill/s22/use", f"""
{blade.format(r=0)}
{blade.format(r=120)}
{blade.format(r=240)}
function tinp:skill/claim {{life:400}}
playsound minecraft:item.trident.riptide_1 player @a ~ ~ ~ 1 1.4
{msg("sk.m22", "날아다니는 칼날 20초", "Flying blades 20 s", "aqua")}
""")
    F("skill/s22/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/gone
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute unless entity @a[tag=t.shooter] run return run function tinp:skill/gone
scoreboard players remove @s t.skm 1
execute if score @s t.skm matches ..0 at @a[tag=t.shooter,limit=1] if entity @e[tag=t.en,distance=..7] run function tinp:skill/s22/slash
execute if score @s t.skm matches 6.. run function tinp:skill/unown
execute if score @s t.skm matches 6.. run return 0
execute at @a[tag=t.shooter,limit=1] rotated as @s positioned ^ ^ ^1.4 run tp @s ~ ~1.2 ~ ~15 0
function tinp:skill/unown
""")
    F("skill/s22/slash", """
scoreboard players set @s t.skm 10
tag @e[tag=t.wtg] remove t.wtg
tag @e[tag=t.en,distance=..7,sort=nearest,limit=1] add t.wtg
execute at @e[tag=t.wtg,limit=1] run tp @s ~ ~1.2 ~
scoreboard players set #d t.tmp 25
execute as @e[tag=t.wtg,limit=1] run function tinp:dmg/apply
execute at @e[tag=t.wtg,limit=1] run particle minecraft:sweep_attack ~ ~1 ~ 0.3 0.3 0.3 0 2 normal @a
execute at @e[tag=t.wtg,limit=1] run playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 0.8 1.3
""")
    # 23 mercenaries ------------------------------------------------------------
    merc = ('summon minecraft:villager ~ ~ ~ {{NoAI:1b,Invulnerable:1b,PersistenceRequired:1b,Silent:1b,'
            'Tags:["t.ske","t.smerc","t.snew"],CustomName:{{text:"{name}",color:"gold"}},CustomNameVisible:1b}}')
    F("skill/s23/use", f"""
execute positioned ^1.2 ^ ^1 run {merc.format(name="용병")}
execute positioned ^-1.2 ^ ^1 run {merc.format(name="용병")}
function tinp:skill/claim {{life:500}}
playsound minecraft:item.crossbow.loading_end player @a ~ ~ ~ 1 0.8
{msg("sk.m23", "용병 2명 25초", "2 mercenaries 25 s", "gold")}
""")
    F("skill/s23/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/gone
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute unless entity @a[tag=t.shooter] run return run function tinp:skill/gone
execute unless entity @a[tag=t.shooter,distance=..4] facing entity @a[tag=t.shooter,limit=1] feet rotated ~ 0 run function tinp:skill/s20/step
execute if entity @a[tag=t.shooter,distance=20..] run tp @s @a[tag=t.shooter,limit=1]
execute if block ~ ~-0.2 ~ #tinp:ray_pass run tp @s ~ ~-0.4 ~
scoreboard players remove @s t.skm 1
execute if score @s t.skm matches ..0 positioned ~ ~1.5 ~ if entity @e[tag=t.en,distance=..24] facing entity @e[tag=t.en,distance=..24,sort=nearest,limit=1] eyes run function tinp:skill/s23/fire
function tinp:skill/unown
""")
    F("skill/s23/fire", """
scoreboard players set @s t.skm 5
function tinp:skill/gunfire {d:15}
""")
    # 24 shockwave ----------------------------------------------------------------
    F("skill/s24/use", f"""
execute if entity @s[tag=t.qk] run return run scoreboard players set #skok t.tmp 0
tag @s add t.qk
scoreboard players set @s t.qkt 0
effect give @s minecraft:levitation 1 44 true
attribute @s minecraft:fall_damage_multiplier modifier remove tinp:qk
attribute @s minecraft:gravity modifier remove tinp:qkg
attribute @s minecraft:fall_damage_multiplier modifier add tinp:qk -1 add_multiplied_total
playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 0.7
{msg("sk.m24", "충격파: 착지하면 터져요", "Shockwave: explodes when you land", "red")}
""")
    F("skill/s24/tick", """
scoreboard players add @s t.qkt 1
execute if score @s t.qkt matches 5 run effect clear @s minecraft:levitation
execute if score @s t.qkt matches 7 run attribute @s minecraft:gravity modifier add tinp:qkg 5 add_multiplied_total
particle minecraft:cloud ~ ~ ~ 0.2 0.1 0.2 0.01 2 normal @a
execute if score @s t.qkt matches 7.. unless block ~ ~-0.3 ~ #tinp:ray_pass run return run function tinp:skill/s24/slam
execute if score @s t.qkt matches 60.. run function tinp:skill/s24/slam
""")
    F("skill/s24/slam", """
tag @s remove t.qk
tag @s add t.qkf
attribute @s minecraft:gravity modifier remove tinp:qkg
scoreboard players set @s t.qkt 0
function tinp:skill/me
execute as @e[tag=t.en,distance=..5] run function tinp:skill/s24/hit
function tinp:skill/unown
particle minecraft:explosion_emitter ~ ~ ~ 0 0 0 0 1 normal @a
particle minecraft:block{block_state:"minecraft:stone"} ~ ~0.2 ~ 2.5 0.1 2.5 0 80 normal @a
playsound minecraft:item.mace.smash_ground_heavy player @a ~ ~ ~ 1.5 0.8
""")
    F("skill/s24/hit", """
scoreboard players set #d t.tmp 60
function tinp:dmg/apply
effect give @s minecraft:levitation 1 3 true
effect give @s minecraft:slowness 2 1 true
""")
    F("skill/s24/after", """
scoreboard players add @s t.qkt 1
execute if score @s t.qkt matches 20.. run function tinp:skill/s24/off
""")
    F("skill/s24/off", """
tag @s remove t.qk
tag @s remove t.qkf
attribute @s minecraft:fall_damage_multiplier modifier remove tinp:qk
attribute @s minecraft:gravity modifier remove tinp:qkg
""")
    # 25 ammo cache ---------------------------------------------------------------
    F("skill/s25/use", f"""
function tinp:skill/ammo_mag
playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 1 0.9
{msg("sk.m25", "탄약 보급", "Ammo resupplied", "yellow")}
""")
    # 26 barrage -----------------------------------------------------------------
    F("skill/s26/use", f"""
scoreboard players set @s t.sbar 160
{msg("sk.m26", "포화: 8초 동안 로켓 자동 발사", "Barrage: rockets for 8 s", "red")}
""")
    F("skill/s26/tick", """
scoreboard players remove @s t.sbar 1
scoreboard players operation #tt t.tmp = @s t.sbar
scoreboard players operation #tt t.tmp %= #4 t.c
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players set #pdmg t.tmp 50
scoreboard players set #prad t.tmp 22
scoreboard players set #pspd t.tmp 24
scoreboard players set #pgrav t.tmp 0
scoreboard players set #ptype t.tmp 0
scoreboard players set #steam t.tmp 0
execute if score @s t.team matches 1.. run scoreboard players operation #steam t.tmp = @s t.team
scoreboard players operation #own t.tmp = @s t.pid
execute store result storage tinp:ray y float 0.01 run random value -250..250
execute store result storage tinp:ray p float 0.01 run random value -250..250
function tinp:proj/launch with storage tinp:ray
playsound minecraft:entity.firework_rocket.launch player @a ~ ~ ~ 1 1.1
""")
    # 27 homing missiles --------------------------------------------------------
    msl = ('execute anchored eyes positioned ^ ^ ^0.8 rotated ~{y} ~-4 summon minecraft:marker run '
           'function tinp:skill/s27/init')
    F("skill/s27/use", f"""
scoreboard players operation #own t.tmp = @s t.pid
{msl.format(y=-12)}
{msl.format(y=0)}
{msl.format(y=12)}
playsound minecraft:entity.firework_rocket.launch player @a ~ ~ ~ 1 0.7
""")
    F("skill/s27/init", """
tag @s add t.ske
tag @s add t.smsl
rotate @s ~ ~
scoreboard players operation @s t.own = #own t.tmp
scoreboard players set @s t.life 70
""")
    F("skill/s27/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s27/boom
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute if score @s t.life matches ..64 if entity @e[tag=t.en,distance=..24] facing entity @e[tag=t.en,distance=..24,sort=nearest,limit=1] eyes run tp @s ~ ~ ~ ~ ~
scoreboard players set #ms t.tmp 3
function tinp:skill/s27/move
function tinp:skill/unown
particle minecraft:flame ~ ~ ~ 0 0 0 0.01 1 force @a
particle minecraft:smoke ~ ~ ~ 0.03 0.03 0.03 0.01 2 force @a
""")
    F("skill/s27/move", """
execute unless block ^ ^ ^0.5 #tinp:ray_pass run return run function tinp:skill/s27/boom
tp @s ^ ^ ^0.5
execute at @s positioned ~ ~-1 ~ if entity @e[tag=t.en,distance=..1.1] run return run function tinp:skill/s27/boom
scoreboard players remove #ms t.tmp 1
execute if score #ms t.tmp matches 1.. at @s run function tinp:skill/s27/move
""")
    F("skill/s27/boom", """
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 90
scoreboard players set #prad t.tmp 25
execute at @s run function tinp:skill/boom
kill @s
""")
    # 28 flare gun ---------------------------------------------------------------
    F("skill/s28/use", """
particle minecraft:firework ~ ~2 ~ 0.2 1 0.2 0.1 30 normal @a
playsound minecraft:entity.firework_rocket.launch player @a ~ ~ ~ 1 1.4
execute store result score #fl t.tmp run random value 1..6
execute if score #fl t.tmp matches 1 run title @s actionbar {"translate":"tinp.sk.f1","fallback":"꽝!","color":"gray","bold":true}
execute if score #fl t.tmp matches 2 run function tinp:give/refill_all
execute if score #fl t.tmp matches 2 run title @s actionbar {"translate":"tinp.sk.f2","fallback":"탄약 보급!","color":"yellow","bold":true}
execute if score #fl t.tmp matches 3 run function tinp:br/crate_give
execute if score #fl t.tmp matches 4 run function tinp:skill/s12/fx
execute if score #fl t.tmp matches 5 run effect give @s minecraft:instant_health 1 2 true
execute if score #fl t.tmp matches 5 run title @s actionbar {"translate":"tinp.sk.f5","fallback":"완전 회복!","color":"green","bold":true}
execute if score #fl t.tmp matches 6 run function tinp:skill/s28/bomb
""")
    p.t("sk.f1", "꽝!", "Nothing!")
    p.t("sk.f2", "탄약 보급!", "Ammo!")
    p.t("sk.f5", "완전 회복!", "Full heal!")
    F("skill/s28/bomb", """
function tinp:skill/ray {n:128}
execute as @e[type=minecraft:marker,tag=t.rayp] at @s run function tinp:skill/drop
scoreboard players operation #own t.tmp = @s t.pid
scoreboard players set #pdmg t.tmp 200
scoreboard players set #prad t.tmp 40
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run function tinp:skill/boom
kill @e[type=minecraft:marker,tag=t.rayp]
""")
    # 29 explosive barrel (bullets hit it: tag t.tgt + interaction hitbox) -----------------
    F("skill/s29/use", f"""
function tinp:skill/spot
execute at @e[type=minecraft:marker,tag=t.spot,limit=1] run summon minecraft:interaction ~ ~ ~ {{Tags:["t.ske","t.brl","t.tgt","t.snew"],width:0.9f,height:1.0f}}
execute at @e[type=minecraft:marker,tag=t.spot,limit=1] run summon minecraft:block_display ~ ~ ~ {{Tags:["t.brlp","t.snew"],block_state:{{id:"minecraft:tnt"}},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[-0.45f,0f,-0.45f],scale:[0.9f,0.9f,0.9f]}}}}
kill @e[type=minecraft:marker,tag=t.spot]
function tinp:skill/claim {{life:2400}}
playsound minecraft:block.wood.place player @a ~ ~ ~ 1 0.8
{msg("sk.m29", "폭발 배럴 · 3번 맞으면 터져요", "Explosive barrel · 3 hits to blow", "red")}
""")
    # hits (from shot/hit and explosions): 3rd hit lights a 5 s fuse, a hit while burning = boom
    F("skill/s29/hit", """
execute if score @s t.skm matches 1.. run return run scoreboard players set @s t.skm 1
scoreboard players add @s t.qkt 1
playsound minecraft:block.wood.hit player @a ~ ~ ~ 1 0.8
execute if score @s t.qkt matches 3.. run scoreboard players set @s t.skm 100
""")
    F("skill/s29/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s29/end
# hold right-click to aim, let go to roll it (gimmicks.py, 2026-12-15)
execute if data entity @s interaction run function tinp:skill/s29/grab
execute if score @s t.brv matches 1.. run function tinp:skill/s29/roll
execute unless score @s t.skm matches 1.. run return 0
scoreboard players remove @s t.skm 1
particle minecraft:smoke ~ ~1 ~ 0.1 0.1 0.1 0.02 2 normal @a
execute if score @s t.skm matches ..0 run function tinp:skill/s29/boom
""")
    F("skill/s29/boom", """
tag @s remove t.tgt
tag @s remove t.brl
scoreboard players operation #own t.tmp = @s t.own
scoreboard players set #pdmg t.tmp 160
scoreboard players set #prad t.tmp 45
execute positioned ~ ~0.5 ~ run function tinp:skill/boom
function tinp:skill/s29/end
""")
    F("skill/s29/end", """
kill @e[tag=t.brlp,distance=..0.6]
kill @s
""")
    # 36 grapple ------------------------------------------------------------------
    F("skill/s36/use", """
function tinp:skill/ray {n:28}
scoreboard players operation #own t.tmp = @s t.pid
execute as @e[type=minecraft:marker,tag=t.rayp] run function tinp:skill/s36/mark
scoreboard players set @s t.grt 16
playsound minecraft:entity.leash_knot.place player @a ~ ~ ~ 1 0.8
""")
    F("skill/s36/mark", """
tag @s remove t.rayp
tag @s add t.ske
tag @s add t.sgrp
scoreboard players operation @s t.own = #own t.tmp
scoreboard players set @s t.life 20
""")
    F("skill/s36/tick", """
scoreboard players remove @s t.grt 1
scoreboard players operation #own t.tmp = @s t.pid
tag @e[tag=t.sgrp] remove t.mine
execute as @e[type=minecraft:marker,tag=t.sgrp] if score @s t.own = #own t.tmp run tag @s add t.mine
execute unless entity @e[tag=t.sgrp,tag=t.mine] run return run scoreboard players set @s t.grt 0
execute if entity @e[tag=t.sgrp,tag=t.mine,distance=..1.6] run return run function tinp:skill/s36/stop
scoreboard players set #ds t.tmp 2
execute facing entity @e[tag=t.sgrp,tag=t.mine,limit=1] feet run function tinp:skill/step
execute if score #ds t.tmp matches 1.. run return run function tinp:skill/s36/stop
particle minecraft:crit ~ ~1 ~ 0.1 0.1 0.1 0 2 normal @a
effect give @s minecraft:slow_falling 2 0 true
execute if score @s t.grt matches ..0 run function tinp:skill/s36/stop
""")
    F("skill/s36/stop", """
scoreboard players set @s t.grt 0
kill @e[tag=t.sgrp,tag=t.mine]
effect give @s minecraft:slow_falling 1 0 true
""")
    # 37 bullet storm ---------------------------------------------------------------
    F("skill/s37/use", f"""
scoreboard players set @s t.srap 160
tag @s add t.rapid
playsound minecraft:block.beacon.power_select player @a ~ ~ ~ 1 1.6
{msg("sk.m37", "탄환 폭풍 8초", "Bullet storm 8 s", "gold")}
""")
    F("skill/s37/tick", """
scoreboard players remove @s t.srap 1
execute if score @s t.srap matches ..0 run tag @s remove t.rapid
""")
    # 38 med kit -----------------------------------------------------------------
    F("skill/s38/use", """
effect give @s minecraft:instant_health 1 1 true
effect give @s minecraft:regeneration 5 1 true
effect clear @s minecraft:slowness
effect clear @s minecraft:weakness
effect clear @s minecraft:glowing
effect clear @s minecraft:blindness
effect clear @s minecraft:darkness
effect clear @s minecraft:nausea
effect clear @s minecraft:poison
scoreboard players set @s t.stun 0
scoreboard players set @s t.burn 0
scoreboard players set @s t.jam 0
playsound minecraft:entity.generic.drink player @a ~ ~ ~ 1 1.2
particle minecraft:heart ~ ~1.8 ~ 0.3 0.2 0.3 0 5 normal @a
""")
    # 39 orbital laser -----------------------------------------------------------------
    F("skill/s39/use", f"""
function tinp:skill/ray {{n:128}}
execute as @e[type=minecraft:marker,tag=t.rayp] at @s run function tinp:skill/drop
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.slas","t.snew"]}}
kill @e[type=minecraft:marker,tag=t.rayp]
function tinp:skill/claim {{life:80}}
playsound minecraft:block.beacon.activate player @a ~ ~ ~ 2 0.6
{msg("sk.m39", "궤도 레이저", "Orbital laser", "aqua")}
""")
    F("skill/s39/ent", """
execute if score @s t.life matches ..0 run return run kill @s
particle minecraft:end_rod ~ ~8 ~ 0.15 8 0.15 0 30 force @a
particle minecraft:dust{color:[0.4,0.9,1.0],scale:2.0} ~ ~0.2 ~ 1.5 0.05 1.5 0 8 force @a
scoreboard players operation #tt t.tmp = @s t.life
scoreboard players operation #tt t.tmp %= #10 t.c
execute unless score #tt t.tmp matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
scoreboard players set #d t.tmp 50
execute as @e[tag=t.en,distance=..2.5] run function tinp:dmg/apply
function tinp:skill/unown
playsound minecraft:block.beacon.ambient player @a ~ ~ ~ 2 2
""")
    # 40 gravity grenade -------------------------------------------------------------
    F("skill/s40/use", f"""
function tinp:skill/ray {{n:128}}
execute at @e[type=minecraft:marker,tag=t.rayp,limit=1] run summon minecraft:marker ~ ~ ~ {{Tags:["t.ske","t.sgrav","t.snew"]}}
kill @e[type=minecraft:marker,tag=t.rayp]
function tinp:skill/claim {{life:60}}
playsound minecraft:block.respawn_anchor.charge player @a ~ ~ ~ 1.5 0.6
{msg("sk.m40", "중력 수류탄", "Gravity grenade", "dark_purple")}
""")
    F("skill/s40/ent", """
particle minecraft:reverse_portal ~ ~ ~ 2 2 2 0.1 30 force @a
scoreboard players operation #own t.tmp = @s t.own
execute if score @s t.life matches ..0 run return run function tinp:skill/s40/boom
function tinp:skill/own
execute as @e[tag=t.en,distance=1.2..8] at @s facing entity @e[type=minecraft:marker,tag=t.sgrav,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.25 if block ~ ~ ~ #tinp:ray_pass if block ~ ~1 ~ #tinp:ray_pass run tp @s ~ ~ ~
function tinp:skill/unown
""")
    F("skill/s40/boom", """
scoreboard players set #pdmg t.tmp 120
scoreboard players set #prad t.tmp 45
function tinp:skill/boom
kill @s
""")
    # 41 golden time ------------------------------------------------------------------
    F("skill/s41/use", f"""
scoreboard players set @s t.sgold 400
playsound minecraft:entity.player.levelup player @a ~ ~ ~ 1 0.8
{msg("sk.m41", "골든 타임 20초: 처치하면 회복 + 탄약", "Golden time 20 s: kills heal and refill", "gold")}
""")
    F("skill/s41/kill", """
effect give @s minecraft:instant_health 1 2 true
function tinp:give/refill_all
particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.2 15 normal @a
""")
    # 42 cloak -----------------------------------------------------------------------
    F("skill/s42/use", """
effect give @s minecraft:invisibility 6 0 true
scoreboard players set @s t.scl 120
tag @s add t.cloak
playsound minecraft:entity.illusioner.mirror_move player @a ~ ~ ~ 1 1.2
particle minecraft:large_smoke ~ ~1 ~ 0.3 0.6 0.3 0.02 15 normal @a
""")
    F("skill/s42/tick", """
scoreboard players remove @s t.scl 1
execute if score @s t.hurt matches 1.. run scoreboard players set @s t.scl 0
execute if score @s t.hold matches 1.. if score @s t.held matches 1..119 run scoreboard players set @s t.scl 0
execute if score @s t.hold matches 1.. if score @s t.held matches 252..349 run scoreboard players set @s t.scl 0
execute if score @s t.hold matches 1.. if score @s t.held matches 410..421 run scoreboard players set @s t.scl 0
execute if score @s t.scl matches ..0 run function tinp:skill/s42/off
""")
    F("skill/s42/off", """
scoreboard players set @s t.scl 0
tag @s remove t.cloak
effect clear @s minecraft:invisibility
""")
    # 43 tripwire trap -----------------------------------------------------------------
    trap = 'positioned ^{x} ^ ^2 align xyz positioned ~0.5 ~ ~0.5 run function tinp:skill/s43/one'
    F("skill/s43/use", "\n".join(f"execute rotated ~ 0 {trap.format(x=x)}" for x in (-2, -1, 0, 1, 2)) + f"""
function tinp:skill/claim {{life:800}}
playsound minecraft:block.tripwire.attach player @a ~ ~ ~ 1 1
{msg("sk.m43", "덫 와이어 40초", "Tripwire 40 s", "gray")}
""")
    F("skill/s43/one", """
execute if block ~ ~ ~ minecraft:air run setblock ~ ~ ~ minecraft:tripwire
summon minecraft:marker ~ ~ ~ {Tags:["t.ske","t.strap","t.snew"]}
""")
    F("skill/s43/ent", """
execute if score @s t.life matches ..0 run return run function tinp:skill/s43/end
execute unless score #t20 t.sys matches 0 run return 0
scoreboard players operation #own t.tmp = @s t.own
function tinp:skill/own
execute as @e[tag=t.en,distance=..0.9] run function tinp:skill/s43/hit
function tinp:skill/unown
""")
    F("skill/s43/hit", """
effect give @s minecraft:slowness 3 2 true
effect give @s minecraft:glowing 5 0 true
playsound minecraft:block.tripwire.click_on player @a ~ ~ ~ 1 1
""")
    F("skill/s43/end", """
execute if block ~ ~ ~ minecraft:tripwire run setblock ~ ~ ~ minecraft:air
kill @s
""")
    # 44 jam pulse -------------------------------------------------------------------
    F("skill/s44/use", """
function tinp:skill/me
execute as @e[tag=t.en,distance=..7] run function tinp:skill/s44/hit
function tinp:skill/unown
particle minecraft:sonic_boom ~ ~1 ~ 0 0 0 0 1 normal @a
playsound minecraft:block.sculk_shrieker.shriek player @a ~ ~ ~ 1 1.2
""")
    F("skill/s44/hit", """
scoreboard players set @s t.jam 40
effect give @s minecraft:darkness 2 0 true
""")


# ------------------------------------------------------------------ selection menu (t.buy 300 / 301..)
def _menu(p):
    from dp_modes import btn, dialog
    # 2026-12-15 (user request): the skill menu is split into categories (skills_v10.CATS); skill numbers above 98
    # use t.buy 1000+n (slot 1) / 2000+n (slot 2), category pages 3901.. / 3911..
    by_n = {s[0]: s for s in SKILLS}
    allc = [n for _k, _ko, _en, _c, ns in _v10.CATS for n in ns]
    assert sorted(allc) == sorted(by_n), ("skill categories", sorted(set(by_n) - set(allc)), sorted(set(allc) - set(by_n)))
    for slot, base, cat0, title_k, title_ko, title_en, body, none_code, none_k, none_ko, none_en in (
            (1, 300, 3901, "ui.skills", "스킬 고르기", "Choose skill",
             T(p, 'ui.sk_body', '하나를 고르면 스킬 칸에 들어갑니다(스킬 칸이 1개면 9번, 2개면 8번) · 우클릭으로 사용 · 시간이 지나거나 처치하면 다시 충전', 'Goes into your skill slot (slot 9, or 8 with two slots) · right-click to use · recharges over time or with kills'),
             399, "ui.sk_none", "스킬 빼기", "Remove skill"),
            (2, 500, 3911, "ui.skills2", "두 번째 스킬 고르기", "Choose second skill",
             T(p, 'ui.sk2_body', '스킬 칸이 2개인 모드의 9번 칸에 들어갑니다 (스킬 카드로도 채움)', 'Goes into slot 9 in modes with two skill slots (skill cards fill it too)'),
             599, "ui.sk2_none", "두 번째 스킬 빼기", "Remove second skill")):
        cat_btns = []
        for ci, (ck, cko, cen, col, ns) in enumerate(_v10.CATS):
            cat_btns.append(btn(T(p, f"ui.skcat.{ck}", cko, cen, color=col), f"/trigger t.buy set {cat0 + ci}",
                                T(p, f"ui.skcat_n", "%s종", "%s skills") | {"with": [str(len(ns))]}, width=150))
            acts = []
            for n in ns:
                s = by_n[n]
                code = (base + n) if n <= 98 else (slot * 1000 + n)
                acts.append(btn({"translate": f"tinp.sk.{s[1]}", "fallback": "✦ " + s[2]}, f"/trigger t.buy set {code}",
                                {"translate": f"tinp.skd.{s[1]}", "fallback": s[8]}, width=150))
            acts.append(btn(T(p, "ui.sk_back", "← 스킬 종류", "← Categories", color="gray"), f"/trigger t.buy set {base}", width=150))
            p.fn(f"buy/skc{slot}_{ci}", f"dialog show @s {dialog(p, T(p, f'ui.skcat.{ck}', cko, cen, color=col, bold=True), [body], acts, columns=3)}")
        cat_btns.append(btn(T(p, none_k, none_ko, none_en, color="gray"), f"/trigger t.buy set {none_code}", width=150))
        _dj = dialog(p, {'translate': 'tinp.' + title_k, 'fallback': title_ko, 'bold': True}, [body], cat_btns, columns=2)
        p.fn("buy/skills" if slot == 1 else "buy/skills2", f"dialog show @s {_dj}")
        # 2026-12-15 (user report: 훈련장 메뉴의 스킬 고르기가 자주 안 열림): the same list as a dialog file, opened by
        # the menu buttons on the client (show_dialog) - no round trip to the server that could race the menu closing
        p.json(f"data/tinp/dialog/skills{slot}.json", json.loads(_dj))
    p.fn("buy/skcat", "\n".join(f"execute if score #b t.tmp matches {3900 + 10 * (slot - 1) + 1 + ci} run return run function tinp:buy/skc{slot}_{ci}"
                                 for slot in (1, 2) for ci in range(len(_v10.CATS))))
    p.t("ui.skills2", "두 번째 스킬 고르기", "Choose second skill")
    off = '{"translate":"tinp.msg.dbl_off","fallback":"두 번째 스킬은 스킬 더블 배틀로얄 · 스킬 PvP에서만 쓰여요 (골라 두면 그때 들어가요)","color":"gray"}'
    p.t("msg.dbl_off", "두 번째 스킬은 스킬 더블 배틀로얄 · 스킬 PvP에서만 쓰여요 (골라 두면 그때 들어가요)", "The second skill is used in Skill Double battle royale and Skill PvP")
    p.fn("buy/skill2", "\n".join(
        [f"execute if score #b t.tmp matches {500 + s_[0] if s_[0] <= 98 else 2000 + s_[0]} run scoreboard players set @s t.s2b {s_[0]}" for s_ in SKILLS] +
        ["execute if score #b t.tmp matches 599 run scoreboard players set @s t.s2b 0",
         "execute if score #b t.tmp matches 599 run return run function tinp:skill/remove2",
         "execute unless score @s t.dbl matches 1 run return run tellraw @s " + off,
         "execute if score #skfix t.sys matches 1 run return run tellraw @s " + NOPICK(p),
         "execute store result storage tinp:tmp sb.n int 1 run scoreboard players get @s t.s2b",
         "function tinp:skill/equip2_m with storage tinp:tmp sb",
         "playsound minecraft:block.enchantment_table.use player @s ~ ~ ~ 0.8 1.6"]))
    p.fn("buy/skill", "\n".join(
        ["execute if score #skfix t.sys matches 1 run return run tellraw @s " + NOPICK(p)] + [f"execute if score #b t.tmp matches {300 + s[0] if s[0] <= 98 else 1000 + s[0]} run function tinp:skill/equip_{s[0]}" for s in SKILLS] +
        ["execute if score #b t.tmp matches 301..398 run scoreboard players operation @s t.skb = @s t.sk",
         "execute if score #b t.tmp matches 1099..1199 run scoreboard players operation @s t.skb = @s t.sk",
         "execute if score #b t.tmp matches 399 run scoreboard players set @s t.skb 0",
         "execute if score #b t.tmp matches 399 run function tinp:skill/remove",
         "playsound minecraft:block.enchantment_table.use player @s ~ ~ ~ 0.8 1.4"]))
