"""There Is No Player - weapon table (118 weapons).

Units
  dmg / head : tenths of a heart-point (HP). 45 = 4.5 HP. Players have 20 HP.
  cd         : ticks between shots (20 ticks = 1 s)
  mag / res  : magazine / reserve rounds (0 = melee, no ammo)
  rl         : reload time in ticks
  rng        : range in blocks
  sp / spa   : spread in 1/100 degree, hip fire / crouched (aimed)
  pel        : pellets per shot (1 = single bullet)
  pc         : how many targets one bullet can pierce
  price      : Breach-mode price ($)
  rew        : Breach-mode kill reward ($)
Modes
  S semi-auto  A automatic  B burst  M spin-up (minigun)  K melee
  P projectile (explosive)  F flame / cryo stream (short pellets)
Effects (fx)
  silent fire frost arc stun explode
Slots
  0 melee  1 primary  2 secondary
"""

# id, key, ko, en, cls, mode, dmg, head, cd, mag, res, rl, rng, sp, spa, pel, pc, price, fx, scope, extra
_RAW = [
    # ---------------- pistols (secondary) ----------------
    (1, "saber", "세이버 P9", "Saber P9", "pistol", "S", 45, 110, 4, 15, 60, 26, 50, 80, 20, 1, 1, 200, "", 0, {}),
    (2, "raven45", "레이븐 .45", "Raven .45", "pistol", "S", 60, 150, 5, 10, 40, 30, 50, 90, 25, 1, 1, 300, "", 0, {}),
    (3, "cougar", "쿠거 머신 피스톨", "Cougar Machine Pistol", "pistol", "A", 25, 60, 2, 20, 80, 28, 40, 200, 120, 1, 1, 500, "", 0, {}),
    (4, "phantom", "팬텀 소음 권총", "Phantom Suppressed", "pistol", "S", 55, 140, 5, 12, 48, 30, 55, 70, 15, 1, 1, 400, "silent", 0, {}),
    (5, "bulldog", "불독 리볼버", "Bulldog Revolver", "pistol", "S", 150, 380, 14, 6, 24, 50, 60, 110, 30, 1, 2, 700, "", 0, {}),
    (6, "onyx", "오닉스 핸드캐넌", "Onyx Hand Cannon", "pistol", "S", 140, 420, 10, 7, 28, 40, 65, 150, 40, 1, 2, 750, "", 0, {}),
    (7, "twinfang", "트윈팽 듀얼 권총", "Twinfang Dual Pistols", "pistol", "S", 35, 85, 2, 30, 90, 40, 40, 140, 70, 1, 1, 500, "", 0, {}),
    (8, "stinger", "스팅어 3점사 권총", "Stinger Burst Pistol", "pistol", "B", 40, 95, 8, 18, 72, 30, 45, 90, 30, 1, 1, 450, "", 0, {"bn": 3}),
    (9, "jolt", "졸트 스턴 권총", "Jolt Stun Pistol", "pistol", "S", 70, 150, 6, 10, 40, 32, 45, 80, 25, 1, 1, 600, "stun", 0, {}),
    (10, "flare", "플레어 피스톨", "Flare Pistol", "pistol", "S", 50, 80, 12, 1, 12, 20, 40, 60, 20, 1, 1, 400, "fire", 0, {}),
    # ---------------- SMGs ----------------
    (11, "wasp", "와스프 SMG", "Wasp SMG", "smg", "A", 23, 52, 1, 25, 100, 28, 37, 220, 120, 1, 1, 1250, "", 0, {}),
    (12, "viper9", "바이퍼-9", "Viper-9", "smg", "A", 28, 62, 2, 30, 120, 30, 40, 180, 100, 1, 1, 1200, "", 0, {}),
    (13, "hound", "하운드 PDW", "Hound PDW", "smg", "A", 19, 43, 1, 50, 150, 34, 35, 240, 140, 1, 1, 1400, "", 0, {}),
    (14, "trio", "트리오 3점사 SMG", "Trio Burst SMG", "smg", "B", 30, 70, 5, 30, 120, 30, 42, 150, 80, 1, 1, 1300, "", 0, {"bn": 3}),
    (15, "tango", "탱고 소음 SMG", "Tango Suppressed SMG", "smg", "A", 25, 58, 2, 30, 120, 30, 40, 170, 90, 1, 1, 1500, "silent", 0, {}),
    (16, "vector", "벡터-X", "Vector-X", "smg", "A", 21, 48, 1, 33, 99, 30, 33, 200, 110, 1, 1, 1600, "", 0, {}),
    (17, "typhoon", "타이푼 드럼 SMG", "Typhoon Drum SMG", "smg", "A", 30, 66, 2, 64, 128, 46, 42, 210, 120, 1, 1, 1800, "", 0, {}),
    (18, "pico", "피코 미니 SMG", "Pico Mini SMG", "smg", "A", 18, 40, 1, 20, 100, 22, 30, 240, 150, 1, 1, 900, "", 0, {}),
    (19, "helix", "헬릭스 SMG", "Helix SMG", "smg", "A", 26, 60, 2, 50, 150, 38, 42, 190, 100, 1, 1, 1500, "", 0, {}),
    (20, "ranger", "레인저 카빈 SMG", "Ranger Carbine SMG", "smg", "A", 33, 75, 2, 30, 90, 32, 48, 160, 80, 1, 1, 1700, "", 0, {}),
    # ---------------- assault rifles ----------------
    (21, "caracal", "카라칼 AR", "Caracal AR", "rifle", "A", 42, 98, 2, 30, 90, 36, 55, 140, 50, 1, 1, 2700, "", 0, {}),
    (22, "falcon", "팰컨 M4", "Falcon M4", "rifle", "A", 38, 90, 2, 30, 90, 34, 60, 110, 35, 1, 1, 2900, "", 0, {}),
    (23, "grizzly", "그리즐리 전투소총", "Grizzly Battle Rifle", "rifle", "A", 55, 125, 3, 20, 80, 40, 65, 130, 45, 1, 2, 3100, "", 0, {}),
    (24, "trident", "트라이던트 3점사 소총", "Trident Burst Rifle", "rifle", "B", 50, 120, 7, 30, 90, 38, 65, 80, 25, 1, 1, 2500, "", 0, {"bn": 3}),
    (25, "spartan", "스파르탄 불펍", "Spartan Bullpup", "rifle", "A", 40, 92, 2, 30, 90, 32, 55, 120, 45, 1, 1, 2600, "", 0, {}),
    (26, "aurora", "오로라 레이저 소총", "Aurora Laser Rifle", "rifle", "A", 32, 70, 1, 40, 80, 42, 70, 30, 10, 1, 1, 3300, "", 0, {"trail": "laser"}),
    (27, "atlas", "아틀라스 중소총", "Atlas Heavy Rifle", "rifle", "A", 48, 110, 3, 25, 75, 42, 60, 150, 55, 1, 1, 2800, "", 0, {}),
    (28, "cobra", "코브라 소음 소총", "Cobra Suppressed Rifle", "rifle", "A", 36, 88, 2, 25, 75, 36, 55, 120, 40, 1, 1, 2900, "silent", 0, {}),
    (29, "nova", "노바 2점사 소총", "Nova Double-Tap", "rifle", "B", 60, 140, 6, 30, 90, 38, 65, 70, 20, 1, 1, 2700, "", 0, {"bn": 2}),
    (30, "titan", "타이탄 카빈", "Titan Carbine", "rifle", "A", 37, 85, 2, 35, 105, 34, 50, 130, 50, 1, 1, 2300, "", 0, {}),
    (31, "fenrir", "펜리르 AK", "Fenrir AK", "rifle", "A", 46, 105, 2, 30, 90, 38, 55, 170, 60, 1, 1, 2700, "", 0, {}),
    (32, "zephyr", "제피르 경량 소총", "Zephyr Light Rifle", "rifle", "A", 34, 80, 2, 30, 90, 30, 55, 110, 40, 1, 1, 2100, "", 0, {}),
    # ---------------- marksman rifles ----------------
    (33, "marksman", "마크스맨 M14", "Marksman M14", "dmr", "S", 85, 210, 5, 20, 60, 44, 90, 120, 0, 1, 2, 3500, "", 1, {}),
    (34, "hawk", "호크 레버액션", "Hawk Lever-Action", "dmr", "S", 150, 400, 9, 8, 32, 48, 80, 140, 20, 1, 2, 3000, "", 0, {}),
    (35, "sentinel", "센티넬 DMR", "Sentinel DMR", "dmr", "S", 110, 280, 7, 15, 45, 46, 95, 160, 0, 1, 2, 3800, "", 1, {}),
    (36, "scout", "스카우트 경저격총", "Scout Light Sniper", "dmr", "S", 170, 450, 14, 10, 30, 40, 110, 200, 0, 1, 2, 1700, "", 2, {}),
    (37, "requiem", "레퀴엠 반자동 소총", "Requiem Semi-Auto", "dmr", "S", 95, 240, 6, 12, 48, 42, 85, 150, 0, 1, 2, 3300, "", 1, {}),
    (38, "glaive", "글레이브 3점사 DMR", "Glaive Burst DMR", "dmr", "B", 70, 170, 9, 24, 72, 44, 85, 90, 0, 1, 1, 3600, "", 1, {"bn": 3}),
    # ---------------- sniper rifles ----------------
    (39, "longbow", "롱보우 볼트액션", "Longbow Bolt-Action", "sniper", "S", 300, 1000, 28, 5, 20, 58, 140, 500, 0, 1, 3, 4750, "", 2, {}),
    (40, "behemoth", "베헤모스 .50", "Behemoth .50", "sniper", "S", 380, 1000, 30, 5, 15, 64, 150, 500, 0, 1, 5, 5500, "", 2, {}),
    (41, "railspear", "레일 스피어", "Rail Spear", "sniper", "S", 450, 1000, 24, 4, 12, 54, 160, 400, 0, 1, 10, 6000, "", 2, {"trail": "rail"}),
    (42, "condor", "콘도르 자동 저격총", "Condor Auto-Sniper", "sniper", "S", 200, 600, 8, 10, 30, 56, 130, 400, 0, 1, 2, 5000, "", 2, {}),
    (43, "halo", "헤일로 장거리 소총", "Halo Long Rifle", "sniper", "S", 260, 800, 20, 6, 24, 52, 150, 450, 0, 1, 3, 4500, "", 2, {}),
    (44, "ghost", "고스트 소음 저격총", "Ghost Suppressed Sniper", "sniper", "S", 240, 900, 22, 5, 20, 54, 140, 450, 0, 1, 2, 4800, "silent", 2, {}),
    # ---------------- shotguns ----------------
    (45, "breacher", "브리처 펌프 산탄총", "Breacher Pump", "shotgun", "S", 30, 45, 18, 6, 24, 50, 24, 600, 450, 8, 1, 1050, "", 0, {}),
    (46, "twin12", "트윈-12 더블배럴", "Twin-12 Double Barrel", "shotgun", "S", 32, 48, 5, 2, 24, 36, 18, 700, 550, 10, 1, 1100, "", 0, {}),
    (47, "storm8", "스톰-8 자동 산탄총", "Storm-8 Auto Shotgun", "shotgun", "A", 26, 40, 6, 8, 32, 64, 20, 650, 500, 6, 1, 2000, "", 0, {}),
    (48, "slugger", "슬러거 슬러그 산탄총", "Slugger", "shotgun", "S", 140, 260, 14, 5, 20, 46, 40, 120, 40, 1, 2, 1500, "", 0, {}),
    (49, "dragon", "드래곤 브레스", "Dragon Breath", "shotgun", "S", 22, 30, 18, 6, 24, 50, 18, 650, 500, 7, 1, 1700, "fire", 0, {}),
    (50, "stubby", "스터비 미니 산탄총", "Stubby Mini Shotgun", "shotgun", "S", 28, 42, 6, 2, 20, 30, 16, 700, 550, 7, 1, 600, "", 0, {}),
    (51, "wrecker", "레커 드럼 산탄총", "Wrecker Drum Shotgun", "shotgun", "A", 24, 36, 5, 20, 40, 70, 20, 650, 500, 6, 1, 2400, "", 0, {}),
    (52, "frostbite", "프로스트바이트", "Frostbite", "shotgun", "S", 24, 36, 16, 6, 24, 48, 20, 600, 450, 8, 1, 1600, "frost", 0, {}),
    (53, "outlaw", "아웃로 레버 산탄총", "Outlaw Lever Shotgun", "shotgun", "S", 33, 50, 10, 7, 28, 52, 22, 600, 450, 6, 1, 1300, "", 0, {}),
    # ---------------- LMG / heavy ----------------
    (54, "mamba", "맘바 경기관총", "Mamba LMG", "lmg", "A", 45, 100, 2, 100, 200, 80, 55, 200, 90, 1, 2, 5200, "", 0, {}),
    (55, "hailstorm", "헤일스톰 미니건", "Hailstorm Minigun", "lmg", "M", 35, 75, 1, 200, 200, 90, 50, 260, 180, 1, 1, 6500, "", 0, {"spin": 12}),
    (56, "goliath", "골리앗 중기관총", "Goliath HMG", "lmg", "A", 60, 130, 3, 75, 150, 84, 60, 220, 100, 1, 3, 5700, "", 0, {}),
    (57, "rampage", "램페이지 M60", "Rampage M60", "lmg", "A", 50, 110, 2, 120, 240, 86, 55, 210, 100, 1, 2, 5500, "", 0, {}),
    (58, "chaincannon", "체인 캐논", "Chain Cannon", "lmg", "A", 80, 160, 4, 40, 120, 76, 60, 180, 90, 1, 2, 5800, "", 0, {}),
    (59, "eraser", "이레이저 펄스 LMG", "Eraser Pulse LMG", "lmg", "A", 42, 95, 2, 80, 160, 78, 60, 160, 80, 1, 1, 6000, "arc", 0, {}),
    (60, "berserker", "버서커 경량 LMG", "Berserker Light LMG", "lmg", "A", 38, 85, 1, 150, 150, 80, 45, 240, 140, 1, 1, 5000, "", 0, {}),
    # ---------------- special ----------------
    (61, "inferno", "인페르노 화염방사기", "Inferno Flamethrower", "special", "F", 8, 8, 1, 150, 150, 60, 8, 900, 900, 3, 6, 3500, "fire", 0, {}),
    (62, "cryo", "크라이오 냉각기", "Cryo Projector", "special", "F", 9, 9, 1, 120, 120, 56, 10, 800, 800, 3, 5, 3200, "frost", 0, {}),
    (63, "arclight", "아크라이트 전격소총", "Arclight", "special", "S", 120, 260, 7, 12, 36, 46, 65, 120, 40, 1, 1, 3800, "arc", 0, {}),
    (64, "nailstorm", "네일스톰 못총", "Nailstorm", "special", "A", 16, 26, 1, 60, 120, 44, 22, 260, 160, 1, 2, 1800, "", 0, {}),
    (65, "nightbolt", "나이트볼트 석궁", "Nightbolt Crossbow", "special", "S", 200, 500, 20, 1, 15, 26, 60, 40, 0, 1, 2, 2200, "silent", 1, {}),
    (66, "raptor", "랩터 컴뱃 보우", "Raptor Combat Bow", "special", "S", 140, 320, 10, 1, 20, 16, 40, 40, 0, 1, 2, 1900, "silent", 0, {}),
    (67, "taser", "테이저 스턴건", "Taser", "special", "S", 10, 10, 10, 1, 4, 6, 8, 20, 20, 1, 0, 400, "stun", 0, {}),
    (68, "pulsar", "펄서 플라즈마 소총", "Pulsar Plasma Rifle", "special", "A", 55, 110, 3, 30, 60, 48, 60, 90, 40, 1, 1, 4200, "fire", 0, {"trail": "plasma"}),
    # ---------------- explosive launchers ----------------
    (69, "jupiter", "주피터 로켓 런처", "Jupiter Rocket Launcher", "launcher", "P", 250, 250, 20, 1, 3, 60, 80, 0, 0, 1, 0, 6000, "explode", 0, {"spd": 12, "grav": 0, "rad": 35}),
    (70, "thunder", "썬더 유탄 발사기", "Thunder Grenade Launcher", "launcher", "P", 150, 150, 14, 4, 8, 60, 60, 0, 0, 1, 0, 5000, "explode", 0, {"spd": 8, "grav": 1, "rad": 30}),
    (71, "swarm", "스웜 미사일 포드", "Swarm Missile Pod", "launcher", "P", 90, 90, 4, 6, 12, 64, 70, 150, 150, 1, 0, 5500, "explode", 0, {"spd": 10, "grav": 0, "rad": 20}),
    (72, "sticky", "스티키 폭탄 발사기", "Sticky Launcher", "launcher", "P", 180, 180, 18, 3, 6, 54, 50, 0, 0, 1, 0, 4800, "explode", 0, {"spd": 7, "grav": 1, "rad": 30}),
    # ---------------- melee (slot 0) ----------------
    (73, "knife", "전술 나이프", "Tactical Knife", "melee", "K", 90, 160, 8, 0, 0, 0, 3, 0, 0, 1, 1, 0, "", 0, {}),
    (74, "katana", "카타나", "Katana", "melee", "K", 260, 420, 6, 0, 0, 0, 4, 0, 0, 1, 3, 1500, "", 0, {}),
    (75, "warhammer", "전쟁 망치", "War Hammer", "melee", "K", 480, 700, 22, 0, 0, 0, 3, 0, 0, 1, 3, 1800, "", 0, {}),
    (76, "reaper", "사신의 낫", "Reaper Scythe", "melee", "K", 400, 600, 18, 0, 0, 0, 5, 0, 0, 1, 6, 2000, "", 0, {}),
    (77, "ripper", "리퍼 전기톱", "Ripper Chainsaw", "melee", "K", 100, 130, 4, 0, 0, 0, 3, 0, 0, 1, 3, 1600, "", 0, {"auto": 1}),
    (78, "slugbat", "슬러그 배트", "Slug Bat", "melee", "K", 150, 220, 4, 0, 0, 0, 3, 0, 0, 1, 6, 800, "", 0, {}),
    (79, "machete", "마체테", "Machete", "melee", "K", 200, 320, 10, 0, 0, 0, 3, 0, 0, 1, 2, 900, "", 0, {}),
    (80, "eblade", "에너지 블레이드", "Energy Blade", "melee", "K", 360, 560, 9, 0, 0, 0, 4, 0, 0, 1, 4, 2500, "", 0, {}),
    # ---------------- v0.5 additions (81..100, two per class) ----------------
    (81, "wraith", "레이스 자동 권총", "Wraith Auto Pistol", "pistol", "A", 30, 70, 2, 18, 72, 30, 40, 170, 100, 1, 1, 600, "", 0, {}),
    (82, "tyrant", "타이런트 매그넘", "Tyrant Magnum", "pistol", "S", 170, 450, 16, 5, 20, 48, 65, 100, 25, 1, 3, 800, "", 0, {}),
    (83, "razorback", "레이저백 SMG", "Razorback SMG", "smg", "A", 27, 60, 1, 32, 128, 32, 38, 200, 110, 1, 1, 1450, "", 0, {}),
    (84, "lynx", "링스 2점사 SMG", "Lynx Twin-Burst SMG", "smg", "B", 34, 78, 4, 36, 108, 30, 44, 140, 70, 1, 1, 1350, "", 0, {"bn": 2}),
    (85, "vanguard", "뱅가드 돌격소총", "Vanguard AR", "rifle", "A", 44, 100, 2, 30, 90, 36, 60, 120, 40, 1, 1, 2800, "", 0, {}),
    (86, "tempest", "템페스트 이온 소총", "Tempest Ion Rifle", "rifle", "A", 36, 82, 2, 36, 72, 40, 65, 60, 20, 1, 1, 3200, "arc", 0, {"trail": "laser"}),
    (87, "harrier", "해리어 DMR", "Harrier DMR", "dmr", "S", 100, 250, 6, 18, 54, 44, 95, 140, 0, 1, 2, 3600, "", 1, {}),
    (88, "judge", "저지 2점사 DMR", "Judge Twin DMR", "dmr", "B", 80, 190, 8, 20, 60, 44, 90, 100, 0, 1, 2, 3700, "", 1, {"bn": 2}),
    (89, "valkyrie", "발키리 반자동 저격총", "Valkyrie Semi Sniper", "sniper", "S", 220, 700, 12, 8, 24, 56, 140, 450, 0, 1, 2, 5200, "", 2, {}),
    (90, "leviathan", "리바이어선 대물 저격총", "Leviathan Anti-Materiel", "sniper", "S", 420, 1000, 34, 4, 12, 70, 160, 500, 0, 1, 8, 6500, "", 2, {}),
    (91, "reaver", "리버 반자동 산탄총", "Reaver Semi Shotgun", "shotgun", "S", 27, 40, 9, 8, 32, 56, 22, 650, 500, 7, 1, 1800, "", 0, {}),
    (92, "volt12", "볼트-12 전격 산탄총", "Volt-12 Arc Shotgun", "shotgun", "S", 25, 38, 16, 6, 24, 50, 20, 600, 450, 8, 1, 1900, "arc", 0, {}),
    (93, "juggernaut", "저거너트 중기관총", "Juggernaut HMG", "lmg", "A", 55, 120, 2, 100, 200, 90, 60, 230, 110, 1, 2, 6000, "", 0, {}),
    (94, "cyclone", "사이클론 개틀링", "Cyclone Gatling", "lmg", "M", 30, 65, 1, 250, 250, 96, 50, 280, 200, 1, 1, 6800, "", 0, {"spin": 16}),
    (95, "tesla", "테슬라 코일건", "Tesla Coil Gun", "special", "F", 10, 10, 1, 100, 100, 56, 9, 800, 800, 3, 5, 3600, "arc", 0, {}),
    (96, "harpoon", "하푼 건", "Harpoon Gun", "special", "S", 220, 480, 22, 1, 10, 30, 45, 30, 0, 1, 4, 2600, "", 1, {}),
    (97, "meteor", "미티어 박격포", "Meteor Mortar", "launcher", "P", 200, 200, 24, 1, 4, 64, 90, 0, 0, 1, 0, 6200, "explode", 0, {"spd": 9, "grav": 1, "rad": 40}),
    (98, "hornet", "호넷 연발 로켓", "Hornet Rocket Rifle", "launcher", "P", 110, 110, 8, 4, 12, 60, 70, 60, 60, 1, 0, 5300, "explode", 0, {"spd": 14, "grav": 0, "rad": 22}),
    (99, "baxe", "전투 도끼", "Battle Axe", "melee", "K", 300, 480, 14, 0, 0, 0, 3, 0, 0, 1, 3, 1400, "", 0, {}),
    (100, "rapier", "레이피어", "Rapier", "melee", "K", 180, 380, 5, 0, 0, 0, 4, 0, 0, 1, 2, 1200, "", 0, {}),
    # ---------------- v0.6 additions (101..118) ----------------
    (101, "viper", "바이퍼 기관 권총", "Viper Machine Pistol", "pistol", "B", 38, 85, 4, 21, 84, 30, 42, 150, 70, 1, 1, 550, "", 0, {"bn": 3}),
    (102, "hawkeye", "호크아이 사격 권총", "Hawkeye Target Pistol", "pistol", "S", 80, 230, 7, 10, 40, 34, 70, 30, 5, 1, 1, 650, "", 0, {}),
    (103, "yjacket", "말벌 소형 SMG", "Yellowjacket Compact SMG", "smg", "A", 24, 52, 1, 40, 160, 30, 36, 230, 140, 1, 1, 1250, "", 0, {}),
    (104, "kodiak", "코디악 .45 SMG", "Kodiak .45 SMG", "smg", "A", 36, 80, 2, 25, 100, 34, 42, 160, 80, 1, 1, 1500, "", 0, {}),
    (105, "warden", "워든 전투소총", "Warden Battle Rifle", "rifle", "B", 52, 125, 5, 24, 72, 40, 70, 90, 25, 1, 1, 3000, "", 0, {"bn": 3}),
    (106, "ember", "엠버 소이 소총", "Ember Incendiary Rifle", "rifle", "A", 32, 72, 2, 25, 100, 38, 55, 140, 50, 1, 1, 3100, "fire", 0, {}),
    (107, "pathfinder", "패스파인더 정찰 소총", "Pathfinder Scout Rifle", "dmr", "S", 120, 300, 9, 12, 36, 44, 110, 120, 0, 1, 2, 3800, "", 1, {}),
    (108, "glacier", "글레이셔 냉기 DMR", "Glacier Cryo DMR", "dmr", "S", 85, 210, 6, 15, 45, 42, 90, 140, 0, 1, 1, 3500, "frost", 1, {}),
    (109, "specter", "스펙터 소음 저격총", "Specter Silent Sniper", "sniper", "S", 260, 800, 22, 6, 18, 58, 140, 450, 0, 1, 2, 5600, "silent", 2, {}),
    (110, "zeus", "제우스 레일건", "Zeus Railgun", "sniper", "S", 300, 750, 30, 3, 12, 64, 170, 300, 0, 1, 10, 6800, "arc", 2, {"trail": "laser"}),
    (111, "phoenix", "피닉스 소이 산탄총", "Phoenix Incendiary Shotgun", "shotgun", "S", 18, 26, 18, 6, 24, 54, 16, 700, 550, 8, 1, 2000, "fire", 0, {}),
    (112, "breaker", "브레이커 슬러그 산탄총", "Breaker Slug Shotgun", "shotgun", "S", 160, 300, 18, 6, 24, 54, 45, 80, 20, 1, 2, 1900, "", 0, {}),
    (113, "bastion", "바스티온 분대 지원화기", "Bastion SAW", "lmg", "A", 40, 90, 2, 80, 240, 84, 55, 210, 100, 1, 1, 5200, "", 0, {}),
    (114, "titanfall", "타이탄폴 회전포", "Titanfall Rotary Cannon", "lmg", "M", 42, 90, 2, 150, 150, 100, 55, 300, 220, 1, 2, 7000, "", 0, {"spin": 20}),
    (115, "blizzard", "블리자드 냉기 분사기", "Blizzard Cryo Sprayer", "special", "F", 8, 8, 1, 120, 120, 56, 10, 800, 800, 3, 4, 3200, "frost", 0, {}),
    (116, "stunner", "스터너 충격총", "Stunner Shock Pistol", "special", "S", 60, 90, 18, 4, 16, 40, 30, 60, 20, 1, 1, 2200, "stun", 0, {"trail": "laser"}),
    (117, "titanic", "타이타닉 열압력포", "Titanic Thermobaric", "launcher", "P", 260, 260, 30, 1, 3, 70, 80, 0, 0, 1, 0, 7200, "explode", 0, {"spd": 8, "grav": 1, "rad": 50}),
    (118, "locust", "로커스트 소형 로켓", "Locust Micro Rockets", "launcher", "P", 70, 70, 5, 6, 18, 70, 70, 120, 120, 1, 0, 5800, "explode", 0, {"spd": 16, "grav": 0, "rad": 16}),
    # ---------------- 2026-12-15 additions: 119 and 252..255 (120..251 are skills / supplies / upgrades / tools) ----
    (119, "arcwave", "아크웨이브 전격 소총", "Arcwave Shock Rifle", "special", "A", 30, 60, 3, 40, 120, 44, 45, 120, 60, 1, 2, 3600, "arc", 0, {"trail": "laser"}),
    (252, "skimmer", "스키머 PDW", "Skimmer PDW", "smg", "A", 22, 52, 1, 60, 180, 40, 38, 180, 90, 1, 1, 1700, "", 0, {}),
    (253, "quadra", "쿼드라 4점사 소총", "Quadra Burst Rifle", "rifle", "B", 40, 95, 6, 32, 96, 40, 65, 100, 30, 1, 1, 3200, "", 0, {"bn": 4}),
    (254, "dragoon", "드라군 자동 산탄총", "Dragoon Auto Shotgun", "shotgun", "A", 14, 22, 5, 12, 36, 60, 14, 650, 500, 6, 1, 2600, "", 0, {}),
    (255, "colossus", "콜로서스 대물 저격총", "Colossus Anti-Materiel Rifle", "sniper", "S", 340, 900, 34, 4, 12, 70, 180, 500, 0, 1, 4, 7400, "", 2, {}),
    # ---------------- 2026-12-15 more weapons: 256..285 (ids above 255 use custom_data bit b8) ----------------
    (256, "vesper", "베스퍼 자동권총", "Vesper Auto Pistol", "pistol", "A", 22, 50, 2, 20, 80, 30, 32, 140, 70, 1, 1, 900, "", 0, {}),
    (257, "brute", "브루트 대구경 리볼버", "Brute Heavy Revolver", "pistol", "S", 120, 260, 12, 6, 30, 50, 45, 60, 10, 1, 2, 1600, "", 0, {}),
    (258, "flick", "플릭 점사 권총", "Flick Burst Pistol", "pistol", "B", 35, 80, 6, 18, 72, 30, 35, 90, 30, 1, 1, 1100, "", 0, {"bn": 3}),
    (259, "riptide", "립타이드 SMG", "Riptide SMG", "smg", "A", 24, 55, 1, 35, 140, 36, 34, 170, 90, 1, 1, 1800, "", 0, {}),
    (260, "kestrel", "케스트렐 SMG", "Kestrel SMG", "smg", "A", 30, 70, 2, 32, 128, 34, 40, 150, 70, 1, 1, 1900, "", 0, {}),
    (261, "swarmer", "스워머 기관권총", "Swarmer Machine Pistol", "smg", "A", 18, 40, 1, 45, 180, 40, 28, 220, 120, 1, 1, 1500, "", 0, {}),
    (262, "outrider", "뱅가드 돌격소총", "Vanguard Assault Rifle", "rifle", "A", 47, 105, 3, 25, 100, 38, 58, 130, 45, 1, 1, 2900, "", 0, {}),
    (263, "halberd", "핼버드 전투소총", "Halberd Battle Rifle", "rifle", "A", 58, 130, 3, 20, 80, 42, 66, 140, 50, 1, 2, 3200, "", 0, {}),
    (264, "lancer", "랜서 3점사 소총", "Lancer Burst Rifle", "rifle", "B", 48, 115, 7, 30, 90, 38, 66, 80, 25, 1, 1, 2700, "", 0, {"bn": 3}),
    (265, "sentry9", "워든 지정사수소총", "Warden Marksman Rifle", "dmr", "S", 95, 220, 6, 15, 60, 44, 90, 60, 10, 1, 2, 3400, "", 0, {}),
    (266, "piercer", "피어서 반자동 소총", "Piercer Semi-auto Rifle", "dmr", "S", 120, 280, 8, 10, 40, 46, 100, 50, 5, 1, 3, 3700, "", 0, {}),
    (267, "seraph", "세라프 저격총", "Seraph Sniper Rifle", "sniper", "S", 280, 700, 26, 5, 20, 60, 170, 400, 0, 1, 3, 6200, "", 2, {}),
    (268, "whisper", "위스퍼 소음 저격총", "Whisper Silenced Sniper", "sniper", "S", 220, 600, 20, 6, 24, 56, 160, 350, 0, 1, 2, 5800, "silent", 2, {}),
    (269, "gale", "게일 반자동 저격총", "Gale Semi-auto Sniper", "sniper", "S", 170, 450, 10, 8, 32, 54, 150, 300, 10, 1, 2, 5600, "", 2, {}),
    (270, "mauler", "몰러 펌프 산탄총", "Mauler Pump Shotgun", "shotgun", "S", 30, 45, 16, 6, 30, 50, 14, 700, 600, 8, 1, 2400, "", 0, {}),
    (271, "scatter", "스캐터 반자동 산탄총", "Scatter Semi-auto Shotgun", "shotgun", "S", 22, 34, 7, 10, 40, 54, 13, 650, 550, 7, 1, 2500, "", 0, {}),
    (272, "boomstick", "붐스틱 이연발 산탄총", "Boomstick Double Barrel", "shotgun", "S", 36, 50, 6, 2, 24, 36, 12, 750, 650, 10, 1, 1800, "", 0, {}),
    (273, "anvil", "앤빌 경기관총", "Anvil Light Machine Gun", "lmg", "A", 46, 100, 2, 100, 200, 90, 60, 200, 90, 1, 2, 4600, "", 0, {}),
    (274, "bulwark", "불워크 중기관총", "Bulwark Heavy Machine Gun", "lmg", "A", 62, 130, 3, 80, 160, 100, 66, 220, 110, 1, 2, 5200, "", 0, {}),
    (275, "monsoon", "몬순 회전 기관총", "Monsoon Rotary Gun", "lmg", "A", 30, 66, 1, 150, 300, 110, 50, 260, 160, 1, 1, 5600, "", 0, {}),
    (276, "sparkler", "스파클러 화염 소총", "Sparkler Incendiary Rifle", "special", "A", 28, 60, 2, 40, 120, 44, 40, 140, 70, 1, 1, 3300, "fire", 0, {}),
    (277, "rimefrost", "프로스트바이트 냉기 소총", "Frostbite Cryo Rifle", "special", "A", 26, 55, 2, 40, 120, 44, 45, 120, 60, 1, 1, 3300, "frost", 0, {}),
    (278, "lumen", "루멘 레이저 저격총", "Lumen Laser Marksman", "special", "S", 150, 360, 12, 6, 24, 50, 120, 30, 0, 1, 3, 4800, "", 1, {"trail": "laser"}),
    (279, "dazer", "데이저 충격 소총", "Dazer Shock Carbine", "special", "S", 50, 80, 10, 8, 32, 44, 40, 60, 20, 1, 1, 2600, "stun", 0, {"trail": "laser"}),
    (280, "comet", "코멧 로켓 발사기", "Comet Rocket Launcher", "launcher", "P", 220, 220, 18, 2, 6, 64, 80, 0, 0, 1, 0, 6400, "explode", 0, {"spd": 13, "grav": 0, "rad": 30}),
    (281, "rumbler", "럼블러 유탄 발사기", "Rumbler Grenade Launcher", "launcher", "P", 130, 130, 10, 6, 12, 64, 60, 0, 0, 1, 0, 5200, "explode", 0, {"spd": 9, "grav": 1, "rad": 26}),
    (282, "halfmoon", "하프문 언월도", "Halfmoon Glaive", "melee", "K", 320, 500, 12, 0, 0, 0, 4, 0, 0, 1, 3, 1700, "", 0, {}),
    (283, "talon", "탈론 쌍단검", "Talon Twin Daggers", "melee", "K", 130, 260, 4, 0, 0, 0, 3, 0, 0, 1, 1, 1100, "", 0, {}),
    (284, "crusher", "크러셔 대형 망치", "Crusher Great Hammer", "melee", "K", 520, 760, 24, 0, 0, 0, 3, 0, 0, 1, 4, 2100, "", 0, {}),
    (285, "spear", "스피어 장창", "Spear", "melee", "K", 240, 400, 10, 0, 0, 0, 5, 0, 0, 1, 2, 1500, "", 0, {}),
    # ---------------- 2026-12-15 (user request: more guns) 286..309 ----------------
    (286, "emberline", "엠버 기관권총", "Ember Machine Pistol", "pistol", "A", 20, 45, 1, 25, 100, 32, 30, 180, 100, 1, 1, 1000, "", 0, {}),
    (287, "duelist", "듀얼리스트 권총", "Duelist Pistol", "pistol", "S", 70, 170, 7, 9, 45, 34, 42, 40, 5, 1, 1, 1300, "", 0, {}),
    (288, "stingray", "스팅레이 점사 권총", "Stingray Burst Pistol", "pistol", "B", 32, 75, 5, 21, 84, 30, 36, 80, 25, 1, 1, 1200, "", 0, {"bn": 2}),
    (289, "mako", "마코 SMG", "Mako SMG", "smg", "A", 25, 60, 1, 40, 160, 34, 36, 160, 80, 1, 1, 1850, "", 0, {}),
    (290, "zephyrx", "제퍼 SMG", "Zephyr SMG", "smg", "A", 21, 50, 1, 50, 200, 38, 32, 190, 110, 1, 1, 1750, "", 0, {}),
    (291, "ratchet", "래칫 점사 SMG", "Ratchet Burst SMG", "smg", "B", 28, 65, 4, 36, 144, 32, 38, 100, 40, 1, 1, 1900, "", 0, {"bn": 4}),
    (292, "striker", "스트라이커 돌격소총", "Striker Assault Rifle", "rifle", "A", 46, 105, 3, 28, 112, 36, 60, 120, 40, 1, 1, 2800, "", 0, {}),
    (293, "ironclad", "아이언클래드 전투소총", "Ironclad Battle Rifle", "rifle", "A", 60, 135, 3, 20, 80, 44, 68, 150, 55, 1, 2, 3300, "", 0, {}),
    (294, "tempestc", "템페스트 카빈", "Tempest Carbine", "rifle", "A", 35, 80, 2, 27, 108, 32, 52, 110, 40, 1, 1, 2600, "", 0, {}),
    (295, "harbinger", "하빈저 2점사 소총", "Harbinger Burst Rifle", "rifle", "B", 55, 125, 6, 24, 96, 40, 68, 70, 20, 1, 1, 3000, "", 0, {"bn": 2}),
    (296, "vigil", "비질 지정사수소총", "Vigil Marksman Rifle", "dmr", "S", 100, 240, 6, 12, 48, 44, 95, 50, 8, 1, 2, 3500, "", 0, {}),
    (297, "pathfindr", "패스파인더 반자동 소총", "Pathfinder Semi-auto Rifle", "dmr", "S", 85, 200, 5, 16, 64, 42, 88, 60, 12, 1, 2, 3300, "", 0, {}),
    (298, "eclipse", "이클립스 저격총", "Eclipse Sniper Rifle", "sniper", "S", 330, 800, 32, 4, 16, 62, 175, 400, 0, 1, 3, 6500, "", 2, {}),
    (299, "nocturne", "녹턴 소음 저격총", "Nocturne Silenced Sniper", "sniper", "S", 210, 560, 18, 7, 28, 56, 160, 350, 0, 1, 2, 5700, "silent", 2, {}),
    (300, "stormbow", "스톰보우 대물 저격총", "Stormbow Anti-materiel Rifle", "sniper", "S", 400, 900, 40, 4, 12, 70, 190, 450, 0, 1, 4, 7200, "", 2, {}),
    (301, "breakline", "브레이커 자동 산탄총", "Breaker Auto Shotgun", "shotgun", "A", 20, 30, 4, 12, 48, 56, 12, 650, 560, 7, 1, 2700, "", 0, {}),
    (302, "salvo", "살보 펌프 산탄총", "Salvo Pump Shotgun", "shotgun", "S", 32, 48, 15, 7, 35, 52, 15, 700, 600, 8, 1, 2300, "", 0, {}),
    (303, "thumper", "썸퍼 슬러그 산탄총", "Thumper Slug Shotgun", "shotgun", "S", 130, 200, 14, 6, 30, 50, 40, 120, 40, 1, 2, 2500, "", 0, {}),
    (304, "rampart", "램파트 경기관총", "Rampart Light Machine Gun", "lmg", "A", 44, 95, 2, 100, 200, 88, 58, 210, 95, 1, 2, 4500, "", 0, {}),
    (305, "avalanche", "애벌랜치 회전 기관총", "Avalanche Rotary Gun", "lmg", "A", 28, 60, 1, 160, 320, 110, 48, 270, 170, 1, 1, 5700, "", 0, {}),
    (306, "novarl", "노바 로켓 발사기", "Nova Rocket Launcher", "launcher", "P", 240, 240, 20, 1, 6, 70, 85, 0, 0, 1, 0, 6600, "explode", 0, {"spd": 14, "grav": 0, "rad": 32}),
    (307, "mortar", "모르타르 유탄 발사기", "Mortar Grenade Launcher", "launcher", "P", 140, 140, 12, 4, 12, 60, 62, 0, 0, 1, 0, 5300, "explode", 0, {"spd": 8, "grav": 1, "rad": 28}),
    (308, "blitz", "블리츠 충격 SMG", "Blitz Shock SMG", "special", "A", 20, 45, 1, 40, 120, 40, 34, 160, 80, 1, 1, 3100, "stun", 0, {"trail": "laser"}),
    (309, "hailfire", "헤일파이어 화염 산탄총", "Hailfire Incendiary Shotgun", "special", "S", 22, 34, 12, 8, 32, 52, 13, 650, 550, 7, 1, 3400, "fire", 0, {}),
    # ---------------- 2026-12-16 묵직한 한방 (user request): one round, 9 spare, 5 s reload, 999 damage. Mode-only
    # weapon (nopool): never in random weapons, menus, kits, chests, shops or bots (WEAPONS), only ALL_WEAPONS
    (310, "verdict", "버딕트 한 발 권총", "Verdict One-shot Pistol", "pistol", "S", 9990, 9990, 10, 1, 15, 100, 80, 20, 5, 1, 1, 0, "", 0, {"nopool": True, "kick": 400}),
    # ---------------- 2026-12-17 (user request: more guns, each with its reload motion) 311..334 ----------------
    (311, "quillon", "퀼론 권총", "Quillon Pistol", "pistol", "S", 75, 180, 7, 12, 48, 32, 42, 40, 5, 1, 1, 1300, "", 0, {}),
    (312, "brigand", "브리건드 리볼버", "Brigand Revolver", "pistol", "S", 110, 260, 10, 6, 30, 44, 45, 30, 5, 1, 1, 1500, "", 0, {}),
    (313, "sparrow", "스패로우 기관권총", "Sparrow Machine Pistol", "pistol", "A", 18, 40, 1, 30, 120, 30, 28, 200, 110, 1, 1, 1100, "", 0, {}),
    (314, "gadfly", "개드플라이 SMG", "Gadfly SMG", "smg", "A", 22, 52, 1, 40, 160, 34, 34, 170, 90, 1, 1, 1800, "", 0, {}),
    (315, "cinder", "신더 SMG", "Cinder SMG", "smg", "A", 27, 62, 2, 30, 120, 32, 38, 140, 70, 1, 1, 1900, "", 0, {}),
    (316, "rook", "룩 3점사 SMG", "Rook Burst SMG", "smg", "B", 30, 68, 4, 33, 132, 34, 38, 110, 50, 1, 1, 1950, "", 0, {"bn": 3}),
    (317, "corsair", "코르세어 돌격소총", "Corsair Assault Rifle", "rifle", "A", 40, 90, 2, 40, 160, 36, 58, 120, 45, 1, 1, 2700, "", 0, {}),
    (318, "basalt", "바살트 전투소총", "Basalt Battle Rifle", "rifle", "A", 62, 140, 3, 20, 80, 44, 70, 160, 60, 1, 2, 3300, "", 0, {}),
    (319, "hydra", "히드라 3점사 소총", "Hydra Burst Rifle", "rifle", "B", 50, 115, 6, 30, 120, 38, 64, 80, 25, 1, 1, 3000, "", 0, {"bn": 3}),
    (320, "ocelot", "오셀롯 카빈", "Ocelot Carbine", "rifle", "A", 36, 82, 2, 35, 140, 34, 52, 110, 45, 1, 1, 2600, "", 0, {}),
    (321, "longwatch", "롱워치 지정사수소총", "Longwatch Marksman Rifle", "dmr", "S", 105, 250, 7, 10, 40, 46, 100, 45, 6, 1, 2, 3600, "", 0, {}),
    (322, "osprey", "오스프리 반자동 소총", "Osprey Semi-auto Rifle", "dmr", "S", 90, 210, 5, 15, 60, 42, 90, 55, 10, 1, 2, 3400, "", 0, {}),
    (323, "kingfisher", "킹피셔 볼트액션 저격총", "Kingfisher Bolt Sniper", "sniper", "S", 270, 740, 24, 6, 24, 60, 170, 380, 0, 1, 3, 6200, "", 2, {}),
    (324, "solace", "솔라스 반자동 저격총", "Solace Semi-auto Sniper", "sniper", "S", 200, 520, 14, 8, 32, 58, 150, 330, 0, 1, 2, 5600, "", 2, {}),
    (325, "heron", "헤론 탄창식 볼트 저격총", "Heron Box-fed Bolt Sniper", "sniper", "S", 320, 800, 30, 5, 20, 64, 180, 420, 0, 1, 3, 6800, "", 2, {}),
    (326, "harrow", "해로우 탄창식 산탄총", "Harrow Box-fed Shotgun", "shotgun", "S", 30, 45, 10, 8, 32, 52, 14, 680, 580, 8, 1, 2600, "", 0, {}),
    (327, "drover", "드로버 펌프 산탄총", "Drover Pump Shotgun", "shotgun", "S", 34, 50, 15, 7, 35, 54, 15, 700, 600, 8, 1, 2300, "", 0, {}),
    (328, "coachgun", "코치건 중절식 산탄총", "Coach Break-action Shotgun", "shotgun", "S", 38, 55, 8, 2, 30, 36, 13, 750, 650, 9, 1, 2000, "", 0, {}),
    (329, "citadel", "시타델 경기관총", "Citadel Light Machine Gun", "lmg", "A", 46, 100, 2, 90, 180, 90, 60, 220, 100, 1, 2, 4600, "", 0, {}),
    (330, "tremor", "트레머 회전 기관총", "Tremor Rotary Gun", "lmg", "A", 34, 75, 1, 120, 240, 100, 52, 250, 140, 1, 1, 5200, "", 0, {}),
    (331, "drummer", "드러머 유탄 발사기", "Drummer Grenade Launcher", "launcher", "P", 120, 120, 10, 6, 12, 64, 60, 0, 0, 1, 0, 5100, "explode", 0, {"spd": 9, "grav": 1, "rad": 24}),
    (332, "lancet", "란셋 로켓 발사기", "Lancet Rocket Launcher", "launcher", "P", 230, 230, 20, 1, 6, 68, 85, 0, 0, 1, 0, 6500, "explode", 0, {"spd": 14, "grav": 0, "rad": 30}),
    (333, "frostbyte", "프로스트바이트 냉기 SMG", "Frostbyte Frost SMG", "special", "A", 22, 50, 1, 36, 108, 40, 34, 160, 80, 1, 1, 3100, "frost", 0, {"trail": "laser"}),
    (334, "arcbolt", "아크볼트 전기 소총", "Arcbolt Arc Rifle", "special", "S", 70, 160, 8, 10, 40, 46, 80, 60, 10, 1, 3, 3600, "arc", 0, {}),
    # ---------------- 2026-12-17 (user request: weapons with motifs from other games) 335..337 ----------------
    (335, "quadline", "쿼드라인 4점사 전투소총", "Quadline Burst Battle Rifle", "rifle", "B", 44, 110, 8, 36, 144, 40, 75, 60, 15, 1, 1, 3200, "", 0, {"bn": 4}),
    (336, "lawgiver", "로기버 핸드캐넌", "Lawgiver Hand Cannon", "pistol", "S", 125, 300, 12, 6, 30, 46, 55, 25, 4, 1, 1, 1800, "", 0, {}),
    (337, "ionrep", "이온 리피터", "Ion Repeater", "special", "A", 28, 55, 2, 48, 192, 60, 50, 150, 70, 1, 2, 4200, "arc", 0, {"trail": "laser"}),
    # ---------------- 2026-12-18 (user request: "대규모로 많이") 338..349 ----------------
    (338, "hushline", "허시라인 소음 SMG", "Hushline Suppressed SMG", "smg", "A", 22, 50, 1, 30, 120, 36, 34, 160, 80, 1, 1, 2000, "silent", 0, {}),
    (339, "magpie", "맥파이 PDW", "Magpie PDW", "smg", "A", 20, 46, 1, 50, 150, 44, 32, 180, 100, 1, 1, 2300, "", 0, {}),
    (340, "sabre", "세이버 불펍 소총", "Sabre Bullpup Rifle", "rifle", "A", 34, 80, 1, 32, 128, 38, 55, 130, 50, 1, 1, 2800, "", 0, {}),
    (341, "warhorse", "워호스 중형 소총", "Warhorse Heavy Rifle", "rifle", "A", 52, 120, 3, 25, 100, 44, 66, 150, 55, 1, 2, 3400, "", 0, {}),
    (342, "merlin", "멀린 지정사수소총", "Merlin Marksman Rifle", "dmr", "S", 80, 200, 4, 20, 80, 40, 85, 70, 12, 1, 2, 3400, "", 0, {}),
    (343, "peregrine", "페레그린 소음 볼트 저격총", "Peregrine Suppressed Bolt Sniper", "sniper", "S", 260, 700, 24, 7, 28, 60, 160, 420, 0, 1, 2, 6300, "silent", 2, {}),
    (344, "doorkick", "도어킥 단축 산탄총", "Doorkick Short Shotgun", "shotgun", "S", 34, 48, 14, 6, 30, 50, 12, 720, 620, 8, 1, 1900, "", 0, {}),
    (345, "kraken", "크라켄 슬러그 산탄총", "Kraken Slug Shotgun", "shotgun", "S", 140, 220, 16, 5, 25, 52, 30, 60, 20, 1, 1, 2400, "", 0, {}),
    (346, "ironhide", "아이언하이드 경기관총", "Ironhide Light Machine Gun", "lmg", "A", 40, 90, 2, 100, 200, 96, 55, 230, 110, 1, 1, 4400, "", 0, {}),
    (347, "sunder", "선더 소이 SMG", "Sunder Incendiary SMG", "special", "A", 20, 45, 2, 40, 160, 40, 26, 170, 90, 1, 1, 3000, "fire", 0, {}),
    (348, "voltaic", "볼테익 기절 소총", "Voltaic Stun Rifle", "special", "S", 60, 140, 8, 12, 48, 44, 70, 40, 8, 1, 1, 3300, "stun", 0, {}),
    (349, "phantomp", "팬텀 3점사 권총", "Phantom Burst Pistol", "pistol", "B", 34, 80, 6, 21, 84, 30, 40, 100, 35, 1, 1, 900, "", 0, {'bn': 3}),
    # 2026-12-24 night (user request "특수 무기 (랜덤한 무기를 제공하는 모드 전용)"): the special pool, ids 410..421 (350..409
    # are attachment items). nopool + spec: never in menus, kits, chests, shops or bots; give/rand_ws and arena/kit_rand
    # hand one out now and then (SPEC_PCT). Homages to famous game weapons with made-up names and our own models.
    (410, "briefcase", "단단한 서류 가방", "Hardcase Briefcase", "melee", "K", 110, 160, 12, 0, 0, 0, 3, 0, 0, 1, 1, 0, "stun", 0, {"nopool": True, "spec": True}),
    (411, "railcannon", "오버차지 레일캐논", "Overcharge Railcannon", "sniper", "M", 280, 650, 30, 4, 12, 80, 140, 10, 0, 1, 6, 0, "arc", 2, {"nopool": True, "spec": True, "spin": 30, "trail": "laser", "kick": 500}),
    (412, "goldie", "황금 한 발 권총", "Gilded One-Round", "pistol", "S", 300, 999, 10, 1, 12, 60, 70, 30, 5, 1, 1, 0, "", 0, {"nopool": True, "spec": True}),
    (413, "raygun", "광자 광선 권총", "Photon Ray Pistol", "pistol", "P", 70, 70, 6, 12, 48, 36, 50, 20, 10, 1, 0, 0, "explode", 0, {"nopool": True, "spec": True, "spd": 14, "grav": 0, "rad": 15}),
    (414, "plasmacan", "플라즈마 공성포", "Plasma Siege Cannon", "lmg", "P", 200, 200, 24, 4, 12, 70, 70, 0, 0, 1, 0, 0, "explode", 0, {"nopool": True, "spec": True, "spd": 6, "grav": 0, "rad": 40}),
    (415, "skillet", "무쇠 프라이팬", "Cast-Iron Skillet", "melee", "K", 90, 160, 8, 0, 0, 0, 3, 0, 0, 1, 1, 0, "", 0, {"nopool": True, "spec": True}),
    (416, "needler", "전격 침 발사기", "Volt Needler", "smg", "A", 14, 30, 1, 40, 160, 34, 35, 160, 90, 1, 1, 0, "arc", 0, {"nopool": True, "spec": True}),
    (417, "sawrifle", "톱날 돌격소총", "Buzzsaw Rifle", "rifle", "A", 44, 92, 2, 36, 108, 40, 45, 120, 50, 1, 2, 0, "", 0, {"nopool": True, "spec": True}),
    (418, "crowbar", "쇠지렛대", "Pry Bar", "melee", "K", 60, 90, 3, 0, 0, 0, 3, 0, 0, 1, 1, 0, "", 0, {"nopool": True, "spec": True}),
    (419, "antimat", "바스티온 대물 저격총", "Bastion AM Rifle", "sniper", "S", 330, 999, 46, 5, 15, 80, 200, 400, 0, 1, 5, 0, "", 2, {"nopool": True, "spec": True, "kick": 600}),
    (420, "frostray", "빙하 광선총", "Glacier Ray", "special", "F", 10, 10, 1, 140, 140, 56, 12, 700, 700, 3, 5, 0, "frost", 0, {"nopool": True, "spec": True}),
    (421, "tether", "중력 견인총", "Gravity Tether", "pistol", "S", 30, 50, 14, 6, 24, 40, 16, 30, 10, 1, 1, 0, "stun", 0, {"nopool": True, "spec": True}),
]

CLASS_KO = {"pistol": "권총", "smg": "기관단총", "rifle": "돌격소총", "dmr": "지정사수소총", "sniper": "저격총",
            "shotgun": "산탄총", "lmg": "중화기", "special": "특수 무기", "launcher": "폭발 무기", "melee": "근접 무기"}
CLASS_EN = {"pistol": "Pistol", "smg": "SMG", "rifle": "Assault Rifle", "dmr": "Marksman Rifle", "sniper": "Sniper",
            "shotgun": "Shotgun", "lmg": "Heavy", "special": "Special", "launcher": "Explosive", "melee": "Melee"}
CLASS_ORDER = ["pistol", "smg", "rifle", "dmr", "sniper", "shotgun", "lmg", "special", "launcher", "melee"]
# Breach kill reward by class
REWARD = {"pistol": 300, "smg": 600, "rifle": 300, "dmr": 300, "sniper": 100, "shotgun": 900, "lmg": 300,
          "special": 300, "launcher": 200, "melee": 1500}


class W:
    def __init__(self, row):
        (self.id, self.key, self.ko, self.en, self.cls, self.mode, self.dmg, self.head, self.cd, self.mag,
         self.res, self.rl, self.rng, self.sp, self.spa, self.pel, self.pc, self.price, self.fx, self.scope,
         extra) = row
        self.bn = extra.get("bn", 0)
        self.spin = extra.get("spin", 0)
        self.auto = 1 if self.mode in ("A", "M", "F") or extra.get("auto") else 0
        self.trail = extra.get("trail", "")
        self.spd = extra.get("spd", 0)
        self.grav = extra.get("grav", 0)
        self.rad = extra.get("rad", 0)
        self.slot = 0 if self.cls == "melee" else (2 if self.cls == "pistol" else 1)
        self.reward = REWARD[self.cls]
        # recoil (1/100 deg): kick up, sideways jitter
        base = {"pistol": 90, "smg": 70, "rifle": 85, "dmr": 160, "sniper": 300, "shotgun": 350, "lmg": 90,
                "special": 60, "launcher": 400, "melee": 0}[self.cls]
        self.kick = extra.get("kick", base + (self.dmg // 6 if self.cls not in ("shotgun", "melee") else 0))
        self.nopool = extra.get("nopool", False)
        self.spec = extra.get("spec", False)      # 2026-12-24 night: the special pool (random-weapon modes only)
        # ray steps: 4 per block
        self.steps = self.rng * 4

    @property
    def fx_code(self):
        return {"": 0, "silent": 1, "fire": 2, "frost": 3, "arc": 4, "stun": 5, "explode": 6}[self.fx]


# ALL_WEAPONS: every weapon (db, items, ammo, models, give functions). WEAPONS: the pool (random weapons, menus,
# kits, chests, shops, bots) = without the mode-only weapons (nopool, 2026-12-16: 310 for 묵직한 한방)
ALL_WEAPONS = [W(r) for r in _RAW]
WEAPONS = [w for w in ALL_WEAPONS if not w.nopool]
NOPOOL_IDS = [w.id for w in ALL_WEAPONS if w.nopool]
SPEC_IDS = [w.id for w in ALL_WEAPONS if w.spec]
BY_ID = {w.id: w for w in ALL_WEAPONS}
BY_KEY = {w.key: w for w in ALL_WEAPONS}
NW = 118   # the first block of weapon ids is 1..NW+1 (120..159 skills; tools moved to 246..251 in v0.6)
# 2026-12-15: weapon ids are 1..119 and 252..309 (286..309 added later the same day) (256.. need custom_data bit b8). GUN_RANGES is what every "is this a weapon" check must cover.
# 2026-12-16: 310 (묵직한 한방 pistol, nopool). GUN_HI = the last weapon id (code ranges use it: "252..{GUN_HI}")
# 2026-12-18 (user approved C2): 252 292 294 317 106 298 262 314 323 got their own numbers (were equal to an older gun)
# 2026-12-17: 311..334 more guns, 335..337 (game motifs) (after the nopool 310: gun_random skips nopool ids wherever they are)
# 2026-12-24 night: 410..421 special weapons (350..409 are attachment items). GUN_HI stays the end of the 252 block:
# "252..{GUN_HI}" checks (attachments) must not take in the attachment items; the special range is SPEC_RANGE.
SPEC_RANGE = (410, 421)
SPEC_PCT = 7                 # % of random weapon rolls (give/rand_ws, arena/kit_rand) that become a special weapon
GUN_RANGES = [(1, 119), (252, 349), SPEC_RANGE]
GUN_HI = 349
assert SPEC_IDS == list(range(SPEC_RANGE[0], SPEC_RANGE[1] + 1))
GUN_IDS = [i for lo, hi in GUN_RANGES for i in range(lo, hi + 1)]
assert sorted(BY_ID) == GUN_IDS, "weapon ids must be exactly GUN_RANGES"
assert len(BY_KEY) == len(ALL_WEAPONS)
# the random weapon pick below maps 1..n onto the pool ids, stepping over the nopool ids (all in the 252.. range)
assert all(i >= 252 for i in NOPOOL_IDS)


def gun_unless(score, then):
    """'execute unless <score> is a weapon id run <then>' (several ranges)."""
    return "execute " + " ".join(f"unless score {score} matches {lo}..{hi}" for lo, hi in GUN_RANGES) + f" run {then}"


def gun_if(prefix, score, rest):
    """One line per weapon id range: '<prefix> if score <score> matches lo..hi <rest>'."""
    return "\n".join(f"{prefix} if score {score} matches {lo}..{hi} {rest}".replace("  ", " ") for lo, hi in GUN_RANGES)


def gun_random(target):
    """Store a random weapon id into <target> (an 'execute store result ...' destination)."""
    n = len(GUN_IDS) - len(NOPOOL_IDS)
    return "\n".join([f"execute store result score #grn t.tmp run random value 1..{n}",
                      f"execute if score #grn t.tmp matches 120.. run scoreboard players add #grn t.tmp {252 - 120}"] +
                     [f"execute if score #grn t.tmp matches {i}.. run scoreboard players add #grn t.tmp 1" for i in sorted(NOPOOL_IDS)] +
                     [f"execute store result {target} run scoreboard players get #grn t.tmp"])

DEFAULT_PISTOL = 1
DEFAULT_MELEE = 73

# Throwable tools (buy menu + kits). ids 246..251 (were 101..106 before v0.6)
TOOLS = [
    # id, key, ko, en, price, max
    (246, "frag", "파편 수류탄", "Frag Grenade", 300, 3),
    (247, "smoke", "연막탄", "Smoke Grenade", 300, 2),
    (248, "flash", "섬광탄", "Flashbang", 200, 3),
    (249, "molotov", "화염병", "Molotov", 400, 2),
    (250, "tknife", "투척 칼", "Throwing Knife", 150, 4),
    (251, "taxe", "투척 도끼", "Throwing Axe", 250, 2),
]
# throwing blades: (direct hit damage in 0.1 HP, speed in 0.1 blocks/tick)
BLADES = {250: (70, 16), 251: (140, 12)}

# 2026-12-14 (user request): weapon names and descriptions come from gen/weapon_text.txt, which the user edits.
# Names are made-up English names (no real gun model codes, brands, products or characters). w.ko_desc keeps the
# old Korean name. w.desc / w.desc_en are lists of lore lines (wrapped).
def _wrap(text, width=28):
    out = []
    for part in text.split("\\n"):
        line = ""
        for word in part.strip().split(" "):
            if line and len(line) + 1 + len(word) > width:
                out.append(line)
                line = word
            else:
                line = (line + " " + word) if line else word
        if line:
            out.append(line)
    return out


def _load_text():
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weapon_text.txt")
    names, desc, desc_en = {}, {}, {}
    for no, raw in enumerate(open(path, encoding="utf-8"), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cols = [c.strip() for c in line.split("|")]
        where = f"weapon_text.txt {no}번째 줄"
        bad = [ch for ch in "'\"" if any(ch in c for c in cols[1:])]
        if bad:
            raise SystemExit(f"{where}: 쓸 수 없는 문자 {bad} -> {line}")
        if any("\\" in c.replace("\\n", "") for c in cols[1:]):
            raise SystemExit(f"{where}: \\ 는 \\n(줄바꿈)으로만 쓸 수 있어요 -> {line}")
        if cols[0].endswith(".en"):
            if len(cols) != 2:
                raise SystemExit(f"{where}: '번호.en | 설명' 형식이 아니에요 -> {line}")
            desc_en[int(cols[0][:-3])] = cols[1]
            continue
        if len(cols) != 3 or not cols[0].isdigit():
            raise SystemExit(f"{where}: '번호 | 이름 | 설명' 형식이 아니에요 -> {line}")
        i = int(cols[0])
        if i in names:
            raise SystemExit(f"{where}: {i}번 무기가 두 번 나와요")
        if not cols[1]:
            raise SystemExit(f"{where}: 이름이 비어 있어요")
        names[i], desc[i] = cols[1], cols[2]
    return names, desc, desc_en


_NAMES, _DESC, _DESC_EN = _load_text()
_missing = [w.id for w in ALL_WEAPONS if w.id not in _NAMES]
if _missing:
    raise SystemExit(f"weapon_text.txt에 없는 무기 번호: {_missing}")
_dup = {n for n in _NAMES.values() if list(_NAMES.values()).count(n) > 1}
if _dup:
    raise SystemExit(f"weapon_text.txt: 이름이 겹쳐요: {sorted(_dup)}")
for _w in ALL_WEAPONS:
    _w.ko_desc = _w.ko
    _w.ko = _w.en = _NAMES[_w.id]
    _w.desc = _wrap(_DESC[_w.id])
    _w.desc_en = _wrap(_DESC_EN[_w.id], 40) if _w.id in _DESC_EN else _w.desc
