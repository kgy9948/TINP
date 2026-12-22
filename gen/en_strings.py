"""English edition: text written for this edition (see en_text.py). Values never contain quotes or backslashes."""
SUB = {
    "레드 md.tk": "Red md.tk",
    "블루 md.tk": "Blue md.tk",
    "공격팀 bomb.win": "Attack bomb.win",
    "수비팀 bomb.win": "Defense bomb.win",
    "<플레이어>": "<player>",
}
EXACT = {
    "맵 데이터를 불러오는 중이에요 · 잠시 뒤 다시 해 주세요": "Loading the map data · try again in a moment",
    "지금은 근접 점령전을 시작할 수 없어요": "Melee Conquest cannot start right now",
    "지금은 돌파전을 시작할 수 없어요": "Breakthrough cannot start right now",
    "지금은 VS 언데드를 시작할 수 없어요": "VS Undead cannot start right now",
    "지금은 VS 플레이어를 시작할 수 없어요": "VS Players cannot start right now",
    "지금은 점령전을 시작할 수 없어요": "Conquest cannot start right now",
    "지금은 VS 언데드 상점을 열 수 없어요": "The VS Undead shop cannot open right now",
    "지금은 로비로 갈 수 없어요": "You cannot go to the lobby right now",
    "지금은 봇 설정을 열 수 없어요": "Bot settings cannot open right now",
    "VS 플레이어 · VS 언데드": "VS Players · VS Undead",
    "⚔ 키트를 고르세요 ·": "⚔ Pick your kit ·",
    "⚔ 키트를 고르세요 · 모두 고르면 5초 뒤 시작해요 (최대 30초)": "⚔ Pick your kit · the round starts 5 s after everyone has one (30 s at most)",
    "라운드 시작까지": "Round starts in",
    "명 남음 · 최대": "left · at most",
    "TINP 맵 선택 · 맵별 랜덤 이동": "TINP Map Select · random spots per map",}


def _add(text):
    for line in text.strip("\n").split("\n"):
        if "\t" in line:
            k, v = line.split("\t", 1)
            EXACT[k.strip()] = v.strip()


_add("""
$(b) 블루	$(b) Blue
$(fuse)초 뒤 폭발	explodes in $(fuse) s
$(hurt)칸 안 피해	damage within $(hurt) blocks
$(n) 팀	$(n) team
$(s)초	$(s) s
$(sec)초 동안 $(size)칸까지	down to $(size) blocks over $(sec) s
$(side) 스폰 지점으로 보냈어요	sent to the $(side) spawn points
$(site) 구역	site $(site)
$(team) 팀	$(team) team
$(w)칸	$(w) blocks
(+ tinp = 지금 There Is No Player 맵)	(+ tinp = the current There Is No Player map)
(9판 5선승)	(best of 9, first to 5)
(배틀로얄)	(battle royale)
(소형)	(small)
(우클릭시 8번 슬롯 / Shift + 우클릭시 9번 슬롯에 스킬 등록)	(right-click: skill to slot 8 / Shift + right-click: slot 9)
(우클릭시 9번 슬롯에 스킬 등록)	(right-click: skill to slot 9)
(중형)	(medium)
0 = 시간 제한 없음	0 = no time limit
0 좀비 모습(허스크)	0 zombie look (husk)
0부터 600까지의 수를 써 주세요	Enter a number from 0 to 600
1 사람 모습(마네킹)	1 player look (mannequin)
10분 (6~10인)	10 min (6-10 players)
12칸 안 피해 10	10 damage within 12 blocks
15분 (11~15인)	15 min (11-15 players)
16칸 안에 적이 없어요	No enemy within 16 blocks
방탄 헬멧	Combat Helmet
자기장 방호복 15초	Zone Suit 15 s
자기장 방호복 30초	Zone Suit 30 s
자기장 방호복 45초	Zone Suit 45 s
1부터 99999까지의 수를 써 주세요	Enter a number from 1 to 99999
1부터 9999까지의 수를 써 주세요	Enter a number from 1 to 9999
1부터 99까지의 수를 써 주세요	Enter a number from 1 to 99
2 보통(기관단총·소총·산탄총)	2 normal (SMGs, rifles, shotguns)
경량 헬멧 Lv1	Light Helmet Lv1
전술 헬멧 Lv2	Tactical Helmet Lv2
강화 헬멧 Lv4	Reinforced Helmet Lv4
중장갑 헬멧 Lv5	Heavy Helmet Lv5
20분 (16~20인)	20 min (16-20 players)
20칸 안에 적이 없어요	No enemy within 20 blocks
25m 표적은 움직여요	the 25 m target moves
25분 (21인 이상)	25 min (21+ players)
2개의 스킬 슬롯을 가지고 시작합니다.	You start with two skill slots.
2인	duos
2인 팀	Teams of 2
2초 보호)	2 s protection)
3 어려움(소총·지정사수·기관총·저격)	3 hard (rifles, DMRs, LMGs, snipers)
3~4인 팀	Teams of 3-4
3~4인 팀 (사람 수에 맞춰 팀 2~8개)	Teams of 3-4 (2-8 teams by player count)
3번 맵을 지음	builds map 3
3번 죽은 사람마다 탈락 + @s 로 cmd 실행	out after 3 deaths + runs cmd as @s
3초 뒤 부활	respawn after 3 s
3초 뒤 자기 진영에서 부활	respawn on your side after 3 s
4라운드 뒤 공수 교대	sides swap after round 4
5라운드마다 보스	a boss every 5 rounds
5분 (5인 이내)	5 min (up to 5 players)
8번 칸의 스킬이 바뀌어요	replaces the skill in slot 8
8번·9번 칸	slots 8 and 9
9판 5선승	best of 9, first to 5
? 명령어 도움말	? Command help
AI가 발전하면서 예전에 제작했던 프로젝트를 다시 살릴 수 있을까? 라는 생각으로 만들게 되었습니다.	As AI kept improving, I wondered whether I could bring an old project back to life, and that is how this came to be.
A·B·C 지점 점령	capture points A, B and C
C 지점을 점령하세요	C points
근접 점령전	Melee Conquest
근접 점령전: 근접 무기만	Melee Conquest: melee only
근접 점령전은 TINP_Conquest 데이터팩이 있어야 해요	Melee Conquest needs the TINP_Conquest datapack
스타트업 모드	Startup Mode
스타트업 모드 솔로	Startup Mode Solo
Shift + 우클릭 9번)	Shift + right-click: slot 9)
Shift: 뛰어내리기	Shift: jump out
Shift로 뛰어내리고 스페이스로 활강	Shift to jump, Space to glide
Shift로 뛰어내리기	Shift to jump out
TINP 봇	TINP Bots
TINP_Bomb 데이터팩 필요	needs the TINP_Bomb datapack
There Is No Player 관리	There Is No Player Admin
There Is No Player 데이터팩이 필요해요	Needs the There Is No Player datapack
There Is No Player 맵이 아직 없어요	There is no There Is No Player map yet
There Is No Player 무기·투척물·보급품을 번호로 추가 (이름·탄약 자동)	Add There Is No Player weapons, throwables and supplies by number (name and ammo automatic)
There Is No Player 물건 번호 목록	There Is No Player item number list
b 배틀로얄)	b battle royale)
b(배틀로얄)	b (battle royale)
bomb:stop 라운드 중지	bomb:stop stops the round
bot:clear 지금 있는 봇만 없애기	bot:clear removes current bots only
bot:reset_score 초기화	bot:reset_score resets it
bot:toggle 바꾸기	bot:toggle switches
buy/sell 을 -1로 하면 그쪽은 막힘	buy/sell -1 disables that side
def(수비)를 만들었어요	def (defense) teams made
def(수비, 파랑) 만들고 사용	def (defense, blue) made and used
drop_tinp 는 바로 낙하	drop_tinp drops at once
hide 숨기기	hide hides it
kd.deaths (사망)	kd.deaths (deaths)
kd.kills (플레이어 처치)	kd.kills (player kills)
kd:clear 는 설정까지 지움	kd:clear also clears the settings
kd:join 중간 참가	kd:join joins late
kd:revive 되살리기	kd:revive revives
kd:start 때부터 셈, 끝나면 최다 킬 우승	counted from kd:start, most kills wins at the end
kd:start 부터 600초 뒤 킬이 가장 많은 사람(동점이면 모두)에게 kd.win + cmd 실행	600 s after kd:start the player with the most kills (all on a tie) gets kd.win + runs cmd
kd:time_now 로 바로 시작	kd:time_now starts it now
kind 는 m(중형)	kind is m (medium)
kind는 1(중형 맵) 또는 2(소형 맵)이에요	kind is 1 (medium map) or 2 (small map)
q 소형	q small
q(소형)	q (small)
resume 으로 다시	resume continues
rtp:auto_off 끄기	rtp:auto_off turns it off
say @s 우승!	say @s wins!
say 게임 끝	say Game over
say 공격 승리	say Attack wins
say 끝	say Finished
say 수비 승리	say Defense wins
say 시간 끝	say Time up
shop:npc_remove 로 지우기	shop:npc_remove removes it
shop:show_money 사이드바	shop:show_money sidebar
shop:sys/tinp_preset 은 무기 상점 예시	shop:sys/tinp_preset is a weapon shop example
show 로 다시 보이기	show shows it again
show_deaths 데스	show_deaths deaths
side 는 t(공격) 또는 ct(수비)	side is t (attack) or ct (defense)
tab_kills 탭 목록	tab_kills tab list
tmap:me 는 나만	tmap:me just me
top 아래의 가장 높은 땅에 내려줌	drops you on the highest ground below top
zone:add 로 만드세요	make one with zone:add
zone:bus_stop 비행 멈춤	zone:bus_stop stops the flight
zone:clear 구역 지우기	zone:clear deletes the zone
zone:undo 마지막 지점 지우기	zone:undo removes the last point
가진 자금	money
교란	jammed
기절	stunned
남은 몬스터 $(m)	monsters left $(m)
다음 공격까지 $(s)초	next wave in $(s) s
먼저	first to
무력화	disabled
비행선	airship
쉬는 시간	break
시간	time
장전	reload
점사	burst
처치하면 자금이 모여요	kills earn money
쿨	cooldown
탑승	boarding
태그	tag
팀원:	teammates:
횟수	charges
🎯 주무기	🎯 Primary
🎯 주무기 2	🎯 Primary 2
💣 투척무기	💣 Throwables
🔫 보조무기	🔫 Secondary
🔪 근접 무기	🔪 Melee
← 결투전	← Duel
← 모드 선택	← Mode select
← 모드 종류	← Mode types
← 상점	← Shop
← 승리 조건	← Win conditions
↺ 기록 지우기	↺ Clear records
↺ 마네킹 초기화	↺ Reset mannequins
↺ 사격장 마네킹을 모두 처음 자리로 되돌렸어요	↺ All range mannequins are back in place
⏱ $(s)초	⏱ $(s) s
⏱ 멈추고 기록	⏱ Stop and record
⏱ 스톱워치 시작	⏱ Start stopwatch
⏱ 시간 제한	⏱ Time limit
⏱ 시간 제한 (kd:start 때 시작)	⏱ Time limit (starts with kd:start)
⏱ 시간 제한 (최다 킬 우승)	⏱ Time limit (most kills wins)
⏱ 시간 제한 (최다 킬 우승) ▸	⏱ Time limit (most kills wins) ▸
⏸ 일시정지	⏸ Pause
── TINP 봇 ──	── TINP Bots ──
── TINP 상태 ──	── TINP Status ──
── VS 언데드 ──	── VS Undead ──
── VS 언데드 설정 ──	── VS Undead settings ──
── 랜덤 텔레포트 ──	── Random teleport ──
── 모드 선택 ──	── Mode select ──
── 상점 ──	── Shop ──
── 승리 조건 ──	── Win conditions ──
── VS 플레이어 (좀비 vs 시민) ──	── VS Players (zombies vs citizens) ──
── VS 플레이어 설정 ──	── VS Players settings ──
── 점령전 ──	── Conquest ──
── 점령전 설정 ──	── Conquest settings ──
── 폭탄전 ──	── Breach (bomb) ──
■ 게임 끝내기	■ End game
■ 끝내기	■ Stop
■ 라운드 중지	■ Stop round
■ 봇 끄기	■ Bots off
■ 혼자일 때 봇: 끄기	■ Bots when alone: off
▶ 게임 시작 (킬·데스 0)	▶ Start game (kills and deaths to 0)
▶ 다시 시작	▶ Restart
▶ 다시 진행	▶ Resume
▶ VS 언데드	▶ VS Undead
▶ 라운드 시작	▶ Start round
▶ VS 플레이어 시작	▶ Start VS Players
▶ 점령전	▶ Conquest
▶ 혼자일 때 봇: 켜기	▶ Bots when alone: on
☠ 목숨 (N번 죽으면 탈락)	☠ Lives (out after N deaths)
☠ 목숨 (N번 죽으면 탈락) ▸	☠ Lives (out after N deaths) ▸
☠ 보스 좀비	☠ Boss zombie
☠ 보스 좀비가 나타났어요!	☠ A boss zombie appeared!
☠ 부활	☠ Revive
☠ 이번 라운드에는 보스가 나와요	☠ A boss comes this round
☣ 당신이 숙주	☣ You are the host
☣ 숙주 스킬	☣ Host skill
☣ 숙주:	☣ Host:
☰ 다른 모드	☰ Other mode
⚔ 개인 데스매치	⚔ Free-for-all
⚔ 데스매치	⚔ Deathmatch
⚔ 라운드	⚔ Round
⚔ 라운드 $(r)/$(mr)	⚔ Round $(r)/$(mr)
⚔ 모드 선택	⚔ Mode select
⚔ 반격	⚔ Return fire
⚔ 반격 마네킹	⚔ Return-fire mannequins
⚔ 팀 합계	⚔ Team total
⚔ 팀 합계 킬 우승	⚔ Team kill total wins
⚔ 팀 합계 킬 우승 ▸	⚔ Team kill total wins ▸
⚙ 승리 조건	⚙ Win conditions
⚡ 스타트업 모드	⚡ Startup Mode
⚡ 스타트업 모드 시작 장비	⚡ Startup Mode starting gear
⛑ 헬멧	⛑ Helmet
헬멧	helmet
✂ 해체 중	✂ Defusing
✈ 비행선 (TINP 맵 위)	✈ Airship (over the TINP map)
✈ 비행선 탑승	✈ Airship boarding
✋ 없음	✋ None
✔ 라운드	✔ Rounds
✔ 정하기	✔ Set
✔ 직접 입력한 수로	✔ Use the number typed
✔ 확인	✔ OK
✖ 비행 멈춤	✖ Stop flight
✖ 스톱워치 지우기	✖ Delete stopwatch
✖ 자동 끄기	✖ Auto off
✖ 조건 모두 끄기	✖ Clear all conditions
✖ 타이머 지우기	✖ Delete timer
✚ 라운드를 넘겨 부활했어요	✚ Revived for the new round
✚ 부활 중 $(p)%	✚ Reviving $(p)%
✚ 회복 중	✚ Healing
✦ 스킬	✦ Skill
✦ 스킬 일반 데스매치	✦ Skill Standard Deathmatch
✦ 스킬 훈련장	✦ Skill training area
✦ 무작위 능력 모드	✦ Random Ability Mode
✦✦ 스킬 더블 데스매치	✦✦ Skill Double Deathmatch
✨ 증강 모드 결투전	✨ Augment Mode Duel
✨ 증강 모드 데스매치	✨ Augment Mode Deathmatch
❤ 체력 마네킹	❤ Health mannequins
❤ 체력 회복	❤ Heal
가까운 상인 지우기	remove the nearest trader
가운데	middle
가운데 무리는 범위 스킬	the group in the middle is for area skills
가장 가까운 상인을 지웠어요	Removed the nearest trader
가장 먼저 목표 킬을 채운 사람이 우승	the first to reach the kill goal wins
가장 먼저 이만큼 처치하면 우승	first to this many kills wins
가장 먼저 이만큼 처치하면 우승 (시간이 끝나면 최다 킬)	first to this many kills wins (most kills when time runs out)
가져온 버전 :	Imported from :
가진 지점 하나마다 1초에 1점	1 point per second for each point held
감염	infection
감염 데이터팩 필요	needs the VS Players datapack
감염 봇 수	outbreak bot count
감염!	Infected!
감염되지 말고	without getting infected
감염에도 참가)	outbreak too)
감염체	infected
감염체 부활	infected respawn
감염체 부활 대기(초)	infected respawn wait (s)
감염체 부활 대기: $(sec)초	infected respawn wait: $(sec) s
감염체는 죽으면 잠시 뒤 부활	the infected respawn shortly after dying
감염체로부터 생존하거나, 모든 생존자를 감염시키세요.	Survive the infected, or infect every survivor.
같은 칸의 무기는 바뀌어요 (근접 1번	weapons in the same slot are replaced (melee 1
같은 칸의 무기는 바뀜	weapons in the same slot are replaced
같은 팀은 서로 공격 불가	no friendly fire
같은 팀이면 부활	revives a teammate
개	pcs
개인 데스매치	Free-for-all
개인 데스매치 + 처치할 때마다 증강 카드 1장	Free-for-all + an augment card for every kill
개인·팀 데스매치	free-for-all and team deathmatch
게임 끝	Game over
게임 동안 무적	invulnerable for the game
게임 모드	game mode
게임 시간	game time
게임 시간(분)	game time (min)
게임 시작	game start
게임 시작 때부터 셈	counted from the game start
게임 중에는 로비로 갈 수 없어요	You cannot go to the lobby during a game
게임 중에는 못 바꿈)	cannot change during a game)
게임 중에는 사격장에 갈 수 없어요	You cannot go to the range during a game
게임 중에는 승리 조건을 바꿀 수 없어요	You cannot change win conditions during a game
게임 중에는 시작 무기를 바꿀 수 없어요	You cannot change the starting weapon during a game
게임 중에는 크레딧 룸에 갈 수 없어요	You cannot go to the credits room during a game
게임이 진행 중이라 관전해요	A game is running, so you spectate
결투전	Duel
결투전 듀오	Duel Duo
결투전 솔로	Duel Solo
결투전 스쿼드	Duel Squad
결투전 시작 무기: ✋ 없음	Duel starting weapon: ✋ none
결투전 시작 무기: 고정 권총	Duel starting weapon: fixed pistol
결투전 시작 무기: 🎲 무작위 권총 (칼 + 권총 하나)	Duel starting weapon: 🎲 random pistol (knife + a pistol)
결투전 시작 무기: 🔪 근접 무기만	Duel starting weapon: 🔪 melee only
결투전 시작 무기: 🔫 고정 권총 (칼 + 세이버 P9)	Duel starting weapon: 🔫 fixed pistol (knife + Saber P9)
결투전에서 죽으면 그 자리에 묘비	dying in a duel leaves a tombstone
결투전을 시작할 때 처음 가지고 있는 무기 (모든 결투전에 적용)	The weapons you start a duel with (all duel modes)
""")

_add("""
경량 헬멧 Lv1	Light Helmet Lv1
경형 방탄복 (빠름)	Light Vest (fast)
고르면 그 맵을 짓기만 해요 (텔레포트 없음)	Only builds that map (no teleport)
고르지 않으면 시작할 때 사람이 적은 팀으로 들어가요	if you do not pick, you join the smaller team at the start
곧 숙주가 정해져요	The host is chosen soon
골드 팀 승리	Gold team wins
공격	Attack
공격 = 팀 $(atk)	attack = team $(atk)
공격(t)	attack (t)
공격: 구역에 폭탄 설치	Attack: plant the bomb at a site
공격력	attack
공격팀	Attack
공격팀 들어가기	Join attack
공격팀 승리	Attack wins
공격팀 전멸	Attack eliminated
공격팀에 아무도 없어요	Nobody is on the attacking team
관리자 메뉴 비밀번호를 입력하세요	Enter the admin menu password
관전 중	Spectating
관전을 고르면 게임을 지켜봐요	pick spectate to watch the game
구매 $(buy)	Buy $(buy)
구매 불가	not for sale
구매:	Buy:
구역 $(name)에 지점 추가	point added to zone $(name)
구역 $(name)을 지웠어요	Zone $(name) deleted
구역 $(name)의 마지막 지점을 지웠어요	Removed the last point of zone $(name)
구역 A·B 자동 배치	place sites A and B automatically
구역 모두 지우기	delete all zones
구역 목록	zone list
구역 지점들 위 하늘에서 낙하	drop from the sky above the zone points
구역 텔레포트	Zone teleport
구역:	Zones:
권장 인원 11~15인	recommended 11-15 players
권장 인원 16~20인	recommended 16-20 players
권장 인원 21인 이상	recommended 21+ players
권장 인원 5인 이내	recommended up to 5 players
권장 인원 6~10인	recommended 6-10 players
규칙	Rules
그 구역에 지점이 없어요	That zone has no points
그래플 훅 중 하나(스킬, 8번 칸)	or Grappling Hook (skill, slot 8)
그런 맵이 없어요	No such map
그런 번호가 없어요	No such number
그런 이름의 타이머가 없어요	No timer with that name
그린	Green
그린 팀 승리	Green team wins
근접	melee
근접 무기 + 3발짜리 원거리 무기 + 무작위 스킬 3개(각 1회, 하나 쓰면 3초 뒤 다음 것)	melee weapon + a 3-round ranged weapon + 3 random skills (once each, the next 3 s after one is used)
근접 무기 + 점령 보상 권총	melee weapon + capture reward pistol
근접 무기 + 치유 드론	melee weapon + Heal Drone
근접 무기 10종 중 하나만	one of 10 melee weapons only
근접 무기로 시작	start with a melee weapon
근접 무기만	melee only
근접 무기만 들고 점령전	Conquest with melee weapons only
기절: 사격 불가	Stunned: cannot shoot
꺼짐	off
끄기	Off
끝까지 살아남으세요	survive to the end
끝까지 생존	Survive to the end
끝나면 cmd 실행 (cmd는 / 없이, 비우려면	runs cmd at the end (cmd without /, to empty it
끝나면 최다 킬 우승	most kills wins at the end
끝내려면 ■ 게임 끝내기	use ■ End game to stop
나가면 멈춤	stops when you leave
나만 무작위 위치로	only me to a random spot
낙하	drop
낙하 ──	drop ──
낙하 피해 없음)	no fall damage)
난이도 $(lv)	level $(lv)
난이도 1	Level 1
난이도 1 쉬움(권총·기관단총)	Level 1 easy (pistols, SMGs)
난이도 2	Level 2
난이도 3	Level 3
남는 인원 (1–99999)	Players left (1–99999)
남은 다음 스킬	next skill in
남은 사람 $(n)명	$(n) players left
남은 시간	time left
남은 시간 $(s)초	$(s) s left
남은 틱	ticks left
남은 틱은 점수판 tm.t 의 #이름 (예: #round)	ticks left are in objective tm.t as #name (e.g. #round)
내 팀:	My team:
내구도 100	durability 100
내구도 130	durability 130
내구도 160	durability 160
내구도 60	durability 60
내구도 80	durability 80
높이 $(top) 아래	below height $(top)
높이 top 확인)	check top height)
누구나 /trigger shop.open 으로 main 상점	anyone can open the main shop with /trigger shop.open
누적	total
는 전부	is all
님이 VS 언데드에 들어왔어요	joined VS Undead
님이 부활했어요 (체력 50%)	was revived (50% health)
님이 살렸어요	revived them
님이 쓰러졌어요	is down
님이 점령 보상으로 권총을 받았어요 (죽으면 사라짐)	got a pistol as a capture reward (gone on death)
님이 점령전에 들어왔어요	joined Conquest
님이 폭탄을 들었어요	has the bomb
님이 폭탄을 설치했어요	planted the bomb
님이 폭탄을 해체했어요	defused the bomb
다른 게임은 멈춤	other games stop
다른 데이터팩이 필요한 모드	modes that need another datapack
다시 실행하면 끔	run again to turn off
다시 진행	resume
다양한 증강을 이용하여 최후의 1인이 되세요.	Use all kinds of augments to be the last one standing.
다음 게임부터 적용	applies from the next game
다음 게임을 골라 주세요	Choose the next game
다음 게임을 기다려 주세요	Please wait for the next game
다음 라운드	next round
다이아 검	diamond sword
섬멸전	Annihilation
섬멸전 먼저	Annihilation first to
섬멸전: 먼저 $(wins)승	Annihilation: first to $(wins) wins
섬멸전: 먼저 3라운드 이기면 우승 (1 = 한 판)	Annihilation: first to win 3 rounds wins (1 = one round)
대상을 구역의 지점들에 나눠 보냄 (겹치지 않게, 모자라면 다시 사용)	spreads targets over the zone points (no overlap, reused when short)
스킬 더블	Skill Double
스킬 더블 결투전	Skill Double Duel
스킬 더블 결투전 솔로	Skill Double Duel Solo
스킬 더블 데스매치	Skill Double Deathmatch
데스	Deaths
데스 조건 ──	death conditions ──
데스매치	Deathmatch
독특한 시스템을 가진 버전에서 가져왔습니다.	Imported from a version with unusual systems.
돈 주기	give money
돈이 모자라요	Not enough money
돌파전	Breach
돌파전 + 라운드마다 무작위 스킬 무기 1개(레일건	Breach + one random skill weapon each round (Railgun
돌파전 9판 5선승	Breach best of 9, first to 5
돌파전 장비	Breach gear
돌파전은 TINP_Bomb 데이터팩이 있어야 해요	Breach needs the TINP_Bomb datapack
돌파전은 항상 9판 5선승	Breach is always best of 9, first to 5
두 팀의 이름과 목표 킬을 쓰세요 (팀이 더 많으면 kd:team_kill_goal 명령)	Enter the two team names and the kill goal (for more teams use kd:team_kill_goal)
듀오	Duo
들어가기: bomb:join_atk / bomb:join_def	join: bomb:join_atk / bomb:join_def
VS 언데드	VS Undead
VS 언데드 데이터팩 필요	needs the VS Undead datapack
VS 언데드 중에는 로비로 갈 수 없어요	You cannot go to the lobby during VS Undead
VS 언데드는 TINP_Defense 데이터팩이 있어야 해요	VS Undead needs the TINP_Defense datapack
라운드	Round
라운드 $(round)초	round $(round) s
라운드 사이 쉬는 시간(초)	break between rounds (s)
라운드 시작: 공격팀 한 명이 폭탄을 받음	round start: one attacker gets the bomb
라운드 중지	stop round
라운드를 넘기면 100×라운드	100 × round for clearing a round
라운드를 넘기면 모두 부활	everyone revives when a round is cleared
라운드를 모두 막아냈어요	All rounds held off
라운드마다 9번 칸에 무작위 스킬 무기	a random skill weapon in slot 9 each round
라운드마다 몬스터가 많아지고 체력	each round brings more monsters with more health
랜덤 이동	random move
랜덤 텔레포트	Random teleport
레드	Red
레드 $(r)	Red $(r)
레드 / 블루 팀을 고르거나 관전하세요 (고르지 않으면 사람이 적은 팀으로)	pick Red / Blue or spectate (if you do not pick, the smaller team)
레드 공격	Red attacks
레드 대 블루	Red vs Blue
레드 대 블루 팀전입니다. 사망 후 3초 뒤 부활합니다.	Red vs Blue team game. You respawn 3 s after dying.
레드 라운드 승리	Red wins the round
레드 팀 승리	Red team wins
로비 → 비행선 → Shift로 뛰어내려 겉날개 활강	lobby → airship → Shift to jump and glide with an elytra
로비를 짓는 중이에요	Building the lobby
로비에서 기다려 주세요	Please wait in the lobby
하드코어 결투전	Hardcore Duel
하드코어 결투전 솔로	Hardcore Duel Solo
마네킹을 처음 자리로	mannequins back in place
마리가 몰려와요	are coming
마리가 배틀로얄에 참가했어요	joined the battle royale
· 20초 동안 빛나요	· glowing for 20 s
· 45초마다 플레이어 근처에 벼락이 떨어져요 (2초 전 불꽃 경고)	· every 45 s lightning strikes near players (sparks 2 s before)
· 55초마다 한 줄로 폭탄이 떨어져요 (3초 전 빨간 경고)	· every 55 s a line of bombs drops (red warning 3 s before)
· 5초마다 불길이 솟아요 (연기 → 불꽃 경고)	· flames burst every 5 s (smoke, then sparks as a warning)
· 60초마다 15초 동안 모두 빨라져요	· every 60 s everyone is faster for 15 s
· 70초마다 15초 동안 높이 뛰고 천천히 떨어져요	· every 70 s you jump high and fall slowly for 15 s
· 80초마다 12초 동안 스킬을 쓸 수 없어요	· every 80 s skills are disabled for 12 s
· 90초마다 한 명이 20초 동안 빛나는 표적이 돼요	· every 90 s one player glows as a target for 20 s
· 노란·검은 테두리의 구멍 · 떨어지면 즉사	· holes with yellow-black edges · falling in kills you
· 늘 옅은 안개 · 80초마다 20초 동안 앞이 거의 안 보여요	· light mist all the time · every 80 s you can barely see for 20 s
· 돌 발판을 밟으면 가시가 솟아요 (피해 · 느려짐)	· step on a stone plate and spikes shoot up (damage · slowness)
· 보라색 발판 두 곳이 서로 이어져요	· pairs of purple pads are linked to each other
· 초록 웅덩이에 들어가면 계속 피해를 입어요	· standing in a green pool keeps hurting you
· 키 큰 풀숲 안에 있으면 투명해져요	· you turn invisible inside tall grass
· 파란 얼음 위는 미끄러워요	· blue ice is slippery
· 하늘색 발판을 밟으면 빨라져요	· step on a light blue pad to speed up
☣ 산성 웅덩이	☣ Acid pools
🟫 진흙탕	🟫 Mud
🍯 끈끈이 바닥	🍯 Sticky floor
🕸 거미줄	🕸 Cobwebs
· 영혼 모래 진흙 위에서는 느려져요	· soul sand mud slows you down
· 꿀 블록 위에서는 느려지고 낮게 뛰어요	· honey blocks slow you and you jump lower
· 거미줄에 걸리면 크게 느려져요 (총알은 지나가요)	· cobwebs slow you a lot (bullets pass through)
🧩 지형:	🧩 Terrain:
🕳 낙사 지형	🕳 Deadly drops
· 맵 밖이나 구멍으로 떨어지면 즉사해요	· falling off the map or into a hole kills you
⚠ 가시 함정	⚠ Spike traps
⚡ 뇌우	⚡ Thunderstorm
님이 구멍에 떨어졌어요	fell into a pit
🌀 순간이동 포탈	🌀 Teleport pads
🌫 5초 뒤 짙은 안개가 깔려요!	🌫 Thick fog rolls in in 5 s!
🌫 짙은 안개	🌫 Thick fog
🌬 5초 뒤 질풍이 불어요 · 모두 빨라져요!	🌬 A gale blows in 5 s · everyone gets faster!
🌬 질풍	🌬 Gale
🌿 부쉬	🌿 Bushes
🎯 현상금	🎯 Bounty
🎯 현상금 표적:	🎯 Bounty target:
💣 3초 뒤 폭격이 시작돼요! (빨간 연기 밖으로)	💣 Bombardment in 3 s! (get out of the red smoke)
💣 폭격	💣 Bombardment
💨 가속 발판	💨 Boost pads
📡 5초 뒤 전자기 폭풍 · 12초 동안 스킬을 못 써요!	📡 Electromagnetic storm in 5 s · no skills for 12 s!
📡 전자기 폭풍	📡 EM storm
🔥 화염 분사구	🔥 Fire vents
🕳 낙사 구멍	🕳 Pits
🧊 빙판	🧊 Ice
🧩 지형 기믹:	🧩 Terrain gimmick:
🪐 5초 뒤 중력이 약해져요!	🪐 Gravity weakens in 5 s!
🪐 저중력	🪐 Low gravity
🪐 중력이 돌아왔어요	🪐 Gravity is back
X자 교차로	X crossroads
· 점령지 A·B·C	· capture points A·B·C
· 폭파지 A·B	· bomb sites A·B
결투전 맵 중 하나를 무작위로 골라요	Picks one of the battle royale maps at random
굽은 길	Bent roads
대형 맵 중 하나를 무작위로 골라요	Picks one of the large maps at random
무작위로 할까요, 맵을 고를까요?	Random, or pick a map?
바둑판 시가지	City grid
세 갈래 길	Three lanes
소형 맵 중 하나를 무작위로 골라요	Picks one of the small maps at random
순환로	Ring road
스폰 지점	spawn points
어느 크기의 맵에서 할까요? 다음 창에서 무작위 또는 맵을 골라요	Which map size? Next you choose a random map or a specific one
중앙 광장	Central plaza
중형 맵 중 하나를 무작위로 골라요	Picks one of the medium maps at random
🎲 무작위 맵	🎲 Random map
🗺 결투전 맵 고르기	🗺 Choose a battle royale map
🗺 대형 맵 고르기	🗺 Choose a large map
100 웨이브 · 몬스터 체력 · 공격력 ×1.5 · 저항이 더 빨리 붙음 · 맵 크기: 소형 · 중형	100 waves · monster HP and attack ×1.5 · resistance comes sooner · map size: small · medium
☠ 언데드 하드코어	☠ Undead Hardcore
☠ 언데드 하드코어 (100 웨이브)	☠ Undead Hardcore (100 waves)
☠ 익스트림 · 100 웨이브 · 몬스터 체력 · 공격력 ×1.5 · 저항이 더 빨리 붙어요	☠ Extreme · 100 waves · monster HP and attack ×1.5 · resistance comes sooner
숫자는 1부터 200까지 써 주세요	Enter a number from 1 to 200
일반 또는 익스트림	Normal or Extreme
협동전 · 밤에 몰려오는 언데드를 50 웨이브까지 막아냄 · 처치하면 자금 · 상점 · 맵 크기: 소형 · 중형	Co-op · hold off 50 waves of undead at night · kills earn money · shop · map size: small · medium
협동전 · 밤에 몰려오는 언데드를 막아냄 · 처치하면 자금 · 상점에서 무기 · 스킬 · 탄약 · 회복 · 일반(50 웨이브) · 익스트림(100 웨이브)	Co-op · hold off the undead at night · kills earn money · buy weapons, skills, ammo and healing · Normal (50 waves) · Extreme (100 waves)
🛡 VS 언데드 (50 웨이브)	🛡 VS Undead (50 waves)
게임 시작까지	Game starts in
1 / 5  🚶 이동	1 / 5  🚶 Move
1 / 5  🚶 이동 · WASD로 움직이고 스페이스로 턱을 넘어 앞쪽 금빛 발판까지 가세요	1 / 5  🚶 Move · Move with WASD, jump the kerbs with Space and reach the gold pad ahead
🚶 이동	🚶 Move
WASD로 움직이고 스페이스로 턱을 넘어 앞쪽 금빛 발판까지 가세요	Move with WASD, jump the kerbs with Space and reach the gold pad ahead
2 / 5  🔫 무기 사용	2 / 5  🔫 Use a weapon
2 / 5  🔫 무기 사용 · 우클릭으로 사격 · F로 재장전 · 앞의 표적을 5번 맞히세요	2 / 5  🔫 Use a weapon · Right-click to fire · F to reload · hit the targets ahead 5 times
🔫 무기 사용	🔫 Use a weapon
우클릭으로 사격 · F로 재장전 · 앞의 표적을 5번 맞히세요	Right-click to fire · F to reload · hit the targets ahead 5 times
3 / 5  💀 적 처치	3 / 5  💀 Defeat enemies
3 / 5  💀 적 처치 · 다가오는 허스크 3마리를 모두 쓰러뜨리세요	3 / 5  💀 Defeat enemies · Take down all 3 husks coming at you
💀 적 처치	💀 Defeat enemies
다가오는 허스크 3마리를 모두 쓰러뜨리세요	Take down all 3 husks coming at you
4 / 5  ✦ 스킬 사용	4 / 5  ✦ Use a skill
4 / 5  ✦ 스킬 사용 · 9번 칸의 테스트 스킬(순간 질주)을 들고 우클릭하세요	4 / 5  ✦ Use a skill · Hold the test skill in slot 9 (Sprint Burst) and right-click
✦ 스킬 사용	✦ Use a skill
9번 칸의 테스트 스킬(순간 질주)을 들고 우클릭하세요	Hold the test skill in slot 9 (Sprint Burst) and right-click
5 / 5  ✨ 증강 사용	5 / 5  ✨ Use an augment
5 / 5  ✨ 증강 사용 · 증강 카드를 들고 우클릭한 뒤 3개 중 하나를 고르세요	5 / 5  ✨ Use an augment · Hold the augment card, right-click, then pick one of the 3
✨ 증강 사용	✨ Use an augment
증강 카드를 들고 우클릭한 뒤 3개 중 하나를 고르세요	Hold the augment card, right-click, then pick one of the 3
이동 · 무기 · 처치 · 스킬 · 증강	Move · weapons · kills · skills · augments
✔ 잘했어요! 다음 단계로 이동해요	✔ Well done! On to the next step
✦ 테스트 스킬 순간 질주를 받았어요 (9번 칸) · 들고 우클릭	✦ You got the test skill Sprint Burst (slot 9) · hold it and right-click
✨ 증강 카드를 받았어요 · 들고 우클릭하면 3개 중 하나를 고를 수 있어요	✨ You got an augment card · hold it and right-click to pick one of 3
게임 중에는 튜토리얼에 갈 수 없어요	You can't go to the tutorial during a game
연습용 적	Practice enemy
이제 ⚔ 모드 선택에서 게임을 시작해 보세요	Now start a game from ⚔ Mode select
튜토리얼을 그만두고 로비로	Leave the tutorial for the lobby
튜토리얼을 짓는 중이에요 · 잠시 뒤 다시	The tutorial is being built · try again in a moment
🎉 튜토리얼 완료!	🎉 Tutorial complete!
🎉 튜토리얼을 마쳤어요 · 로비로 돌아갑니다	🎉 Tutorial finished · back to the lobby
🏠 나가기	🏠 Leave
💀 허스크 3마리가 다가와요 · 총으로 쓰러뜨리세요 (공격받아도 다치지 않아요)	💀 3 husks are coming · shoot them down (their hits don't hurt)
📘 튜토리얼	📘 Tutorial
🗄 무기고	🗄 Armory
총마다 부착물 저장	Saved attachments per gun
🔫 소총과 권총을 받았어요 · 우클릭 사격 · F 재장전 · Q 버리기	🔫 You got a rifle and a pistol · right-click fire · F reload · Q drop
🎯 표적	🎯 Target
결투전 · 개인/팀 대결 · 아케이드 존	Duels · Solo/Team Battles · Arcade Zone
◆ 선봉	◆ Vanguard
직업: 선봉	Class: Vanguard
스킬: 아드레날린	Skill: Adrenaline
◆ 의무병	◆ Medic
직업: 의무병	Class: Medic
스킬: 의료 비컨	Skill: Medic Beacon
◆ 정찰병	◆ Scout
직업: 정찰병	Class: Scout
스킬: 정찰 드론	Skill: Scout Drone
⚔ 돌파병	⚔ Breacher
직업: 돌파병	Class: Breacher
스킬: 돌진	Skill: Charge
돌파병: 공격 전용 직업이라 수비 팀은 고를 수 없어요	Breacher: an attack-only class, defenders can't pick it
⚔ 폭파병	⚔ Demolisher
직업: 폭파병	Class: Demolisher
스킬: 대전차 로켓	Skill: AT Rocket
폭파병: 공격 전용 직업이라 수비 팀은 고를 수 없어요	Demolisher: an attack-only class, defenders can't pick it
⚔ 침투조	⚔ Infiltrator
직업: 침투조	Class: Infiltrator
스킬: 위장	Skill: Cloak
침투조: 공격 전용 직업이라 수비 팀은 고를 수 없어요	Infiltrator: an attack-only class, defenders can't pick it
⚔ 돌격대	⚔ Raider
직업: 돌격대	Class: Raider
스킬: 전술 대시	Skill: Tactical Dash
돌격대: 공격 전용 직업이라 수비 팀은 고를 수 없어요	Raider: an attack-only class, defenders can't pick it
⚔ 화력 지원	⚔ Fire Support
직업: 화력 지원	Class: Fire Support
스킬: 공습 요청	Skill: Airstrike
화력 지원: 공격 전용 직업이라 수비 팀은 고를 수 없어요	Fire Support: an attack-only class, defenders can't pick it
🛡 파수꾼	🛡 Sentinel
직업: 파수꾼	Class: Sentinel
스킬: 센트리 터렛	Skill: Sentry Turret
파수꾼: 수비 전용 직업이라 공격 팀은 고를 수 없어요	Sentinel: a defence-only class, attackers can't pick it
🛡 공병	🛡 Engineer
직업: 공병	Class: Engineer
스킬: 바리케이드	Skill: Barricade
공병: 수비 전용 직업이라 공격 팀은 고를 수 없어요	Engineer: a defence-only class, attackers can't pick it
🛡 함정 전문가	🛡 Trapper
직업: 함정 전문가	Class: Trapper
스킬: 지뢰	Skill: Mine
함정 전문가: 수비 전용 직업이라 공격 팀은 고를 수 없어요	Trapper: a defence-only class, attackers can't pick it
🛡 감시병	🛡 Watcher
직업: 감시병	Class: Watcher
스킬: 레이더	Skill: Radar
감시병: 수비 전용 직업이라 공격 팀은 고를 수 없어요	Watcher: a defence-only class, attackers can't pick it
🛡 방패병	🛡 Warden
직업: 방패병	Class: Warden
스킬: 휴대용 전술 방패	Skill: Portable Tactical Shield
방패병: 수비 전용 직업이라 공격 팀은 고를 수 없어요	Warden: a defence-only class, attackers can't pick it
공용	Shared
공격 전용	Attack only
수비 전용	Defence only
파편 수류탄	Frag grenade
연막탄	Smoke grenade
섬광탄	Flashbang
화염병	Molotov
경형 방탄복	Light vest
방탄복	Vest
중기갑 방탄복	Heavy vest
고효율 방탄복	High-grade vest
n결투전 · 개인/팀 대결 · 아케이드 존	nDuels · Solo/Team Battles · Arcade Zone
← 개인 · 팀 대결	← Solo · Team Battles
← 아케이드 존	← Arcade Zone
⚔ 개인 · 팀 대결	⚔ Solo · Team Battles
⚡ 처치 보상 · 무작위 무기	⚡ Kill reward · random weapon
⚡ 처치 보상 · 무작위 스킬 (1번, 충전 없음)	⚡ Kill reward · random skill (one use, no recharge)
✦ 스킬 모드	✦ Skill Mode
✨ 증강 모드	✨ Augment Mode
개인 데스매치 · 팀 데스매치 중 고르기 · 죽으면 3초 뒤 부활 · 부활할 때마다 무작위 장비	Free-for-all or team deathmatch · respawn 3 s after dying · random gear on every respawn
개인전 · 저격소총과 근접 무기만 · 맵 크기: 중형 · 대형	Free-for-all · sniper rifles and melee only · map size: medium · large
개인전 또는 팀전	Free-for-all or teams
결투전 + 한 번 더 기회: 처음 죽으면 비행선을 타고 다시 착지 (아이템은 묘비에) · 솔로 · 듀오	Duel + one more chance: the first death puts you back on the airship (items stay in your grave) · solo · duo
결투전 · 팀 인원	Duel · team size
공용 3 · 공격 전용 5 · 직업마다 무기 · 방어구 · 직업 스킬 · 라운드 시작 15초 안에 바꾸면 바로 바뀌어요	3 shared · 5 attack-only · each class has weapons, armour and a class skill · a change in the first 15 s of a round applies at once
공용 3 · 수비 전용 5 · 직업마다 무기 · 방어구 · 직업 스킬 · 라운드 시작 15초 안에 바꾸면 바로 바뀌어요	3 shared · 5 defence-only · each class has weapons, armour and a class skill · a change in the first 15 s of a round applies at once
규칙을 바꾼 특별한 모드들 · 고른 뒤 맵 크기	Special modes with changed rules · then the map size
기본 모드(개인 데스매치 · 팀 데스매치 · 결투전 · 슈퍼믹스)에 규칙을 더한 모드들 · 모드 선택 → 🕹 아케이드 존	Base modes (deathmatch · team deathmatch · duel · supermix) with extra rules · Mode select → 🕹 Arcade Zone
다양한 증강을 이용하여 최후의 1팀이 되세요.	Use all kinds of augments to be the last team standing.
스킬 더블 결투전 듀오	Skill Double Duel Duo
데스매치 · 스킬 · 증강 · 팀 라운드 · 돌파 · 점령 · 고른 뒤 맵 크기	Deathmatch · skills · augments · team rounds · breach · conquest · then the map size
돌파전 + 직업 13종(공용 3 · 공격 전용 5 · 수비 전용 5): 직업마다 무기 · 방어구 · 직업 스킬 · 맵 크기: 중형 · 대형	Breach + 13 classes (3 shared · 5 attack-only · 5 defence-only): each with weapons, armour and a class skill · map size: medium · large
돌파전 · 스킬 돌파전 중 고르기 · 레드 공격 · 블루 수비 · 폭탄 설치/해체	Breach or Skill Breach · red attacks · blue defends · plant / defuse the bomb
레드 공격 · 블루 수비 · 폭탄 설치/해체 · 먼저 5승(목표 · 시간에서 바꿈) · 맵 크기: 중형 · 대형	Red attacks · blue defends · plant / defuse the bomb · first to 5 wins (change it in Goals · Time) · map size: medium · large
레드 대 블루 · 키트를 골라 싸움 · 죽으면 관전 · 한 팀을 모두 쓰러뜨리면 라운드 승리 · 맵 크기: 소형 · 중형 · 대형	Red vs blue · pick a kit · spectate when dead · wipe the other team to win the round · map size: small · medium · large
셔플 모드:	Shuffle Mode:
하드코어 결투전 듀오	Hardcore Duel Duo
모드마다 목표(킬 · 라운드 · 점수)와 시간 제한 · 아케이드 존 모드 포함	Goals (kills · rounds · points) and time limit for every mode · arcade zone included
목표에 먼저 닿으면 우승 · 시간이 끝나면 가장 많이 처치한 사람이 우승	Reach the goal first to win · when time runs out, most kills wins
무작위 스킬 1개로 시작(9번 칸, 상자의 스킬 카드를 주우면 교체) · 증강 없음 · 총 · 보급품 · 방탄복 · 생명의 심장 · 무기 강화 (TINP 시스템을 가져왔습니다.) · 솔로 · 듀오 · 스쿼드	Start with one random skill (slot 9, a skill card from a chest replaces it) · no augments · guns · supplies · vests · life hearts · weapon upgrades (the TINP system) · solo · duo · squad
묵직한 한방:	Heavy One Shot:
바로 시작 (v: 25 묵직한 한방 · 26 셔플 · 27 흡혈 · 29 인질전(mode:2) · 30 방어전(mode:2) · 31 스피드업 · 32 혼돈 데스매치(mode:11), kind: 2 소형 · 1 중형 · 4 대형)	Start directly (v: 25 Heavy One Shot · 26 Shuffle · 27 Vampire · 29 Hostage (mode:2) · 30 Defense (mode:2) · 31 Speed-Up · 32 Chaos Deathmatch (mode:11), kind: 2 small · 1 medium · 4 large)
방어전:	Defense:
부활할 때마다 무작위 장비 · 목표 킬(기본 25) · 맵 크기: 소형 · 중형 · 대형	Random gear on every respawn · kill goal (default 25) · map size: small · medium · large
비행선에서 뛰어내려 활강 · 상자에서 장비 · 자기장 · 죽으면 묘비 · 마지막 한 명(팀) · 고른 뒤 팀 인원 → 자기장 시간	Jump from the airship and glide · gear from chests · zone · a grave when you die · last one (team) standing · then team size → zone time
스킬 2개 · 1초 충전 · 처치마다 증강 · 먼저	Two skills · 1 s recharge · augment per kill · first to
스킬 일반 데스매치(스킬 칸 1개) · 스킬 더블 데스매치(스킬 칸 2개) 중 고르기 · 처치하거나 기다리면 스킬 +1	Skill Standard Deathmatch (1 skill slot) or Skill Double Deathmatch (2 slots) · kill or wait for +1 skill use
스킬 돌파전 · 공격 직업	Skill Breach · attack classes
스킬 돌파전 · 수비 직업	Skill Breach · defence classes
스킬 칸 2개(무작위 스킬 2개로 시작) · 스킬 충전 무조건 1초 · 스킬별 요구 킬 75% 감소 · 처치할 때마다 증강 · 무작위 무기에 묵직한 한방 권총도 나옴 · 개인전	2 skill slots (start with 2 random skills) · skills always recharge in 1 s · kills needed per skill −75 % · an augment per kill · the Heavy One Shot pistol can come with the random weapons · free-for-all
스킬 칸 2개(무작위 스킬 2개로 시작) · 스킬 충전 무조건 1초 · 스킬별 요구 킬 75% 감소 · 처치할 때마다 증강 · 무작위 무기에 묵직한 한방 권총도 나옴 · 개인전 · 맵: 소형 · 중형 · 대형	2 skill slots (start with 2 random skills) · skills always recharge in 1 s · kills needed per skill −75 % · an augment per kill · the Heavy One Shot pistol can come with the random weapons · free-for-all · maps: small · medium · large
스킬 쿨타임 1초, 스킬 두개, 증강, 한 방 권총까지.	1-second skill cooldowns, two skills, augments, even a one-shot pistol.
스킬도 증강도 없는 결투전입니다.	A duel with no skills and no augments.
스킬도 증강도 없음 · 총 · 보급품 · 방탄복 · 생명의 심장 · 무기 강화 · 상자에 스킬 카드 없음 · 솔로 · 듀오	No skills, no augments · guns · supplies · vests · life hearts · weapon upgrades · no skill cards in chests · solo · duo
스텝업	Step-Up
스텝업 ▸	Step-Up ▸
스텝업:	Step-Up:
시간이 끝나면 코어 체력이 많은 팀이 승리	When time runs out, the team whose core has more HP wins
시간이 끝날 때까지 인질이 탈출하지 못하면 블루 승리	Blue wins if the hostage hasn't escaped when time runs out
아케이드 존 메뉴 (모드 선택 → 🕹 아케이드 존과 같음)	Arcade Zone menu (same as Mode select → 🕹 Arcade Zone)
완전한 클래식 배틀로얄 · 스킬 · 증강 · 무기 강화 없음 · 인벤토리는 핫바 9칸, 배낭(신발 칸)으로 1~3줄 늘림 · 방탄복 · 헬멧 · 생명의 심장 · 방호복은 나옴 · 솔로 · 듀오	Fully classic battle royale · no skills, augments or weapon upgrades · inventory is the 9-slot hotbar, backpacks (boots slot) add 1–3 rows · vests, helmets, life hearts and hazmat suits still drop · solo · duo
이동 속도 2배 · 연사 · 장전 2배 · 시간 제한과 부활 대기가 2배로 빠르게 흐름 · 처치할 때마다 무작위 무기, 낮은 확률로 무작위 스킬(충전 없음) · 개인 데스매치	Movement ×2 · fire rate · reload ×2 · the time limit and respawn wait run twice as fast · every kill gives a random weapon, sometimes a random skill (no recharge) · free-for-all deathmatch
이동 속도 2배 · 연사 · 장전 2배 · 시간 제한과 부활 대기가 2배로 빠르게 흐름 · 처치할 때마다 무작위 무기, 낮은 확률로 무작위 스킬(충전 없음) · 개인 데스매치 · 맵: 소형 · 중형 · 대형	Movement ×2 · fire rate · reload ×2 · the time limit and respawn wait run twice as fast · every kill gives a random weapon, sometimes a random skill (no recharge) · free-for-all deathmatch · maps: small · medium · large
인질전:	Hostage:
일반 또는 KO	Normal or KO
일반 또는 스킬 더블	Normal or Skill Double
일반 또는 스킬	Normal or Skill
점령전 · 근접 점령전 중 고르기 · 맵마다 다른 A·B·C 지점	Conquest or Melee Conquest · A·B·C points differ per map
증강 모드 결투전 듀오	Augment Mode Duel Duo
처치할 때마다 무작위 무기, 운이 좋으면 무작위 스킬을 얻습니다.	Every kill gives a random weapon, with luck a random skill.
총과 보급품만으로 끝까지 살아남으세요.	Survive to the end with guns and supplies alone.
일반 결투전	Standard Duel
일반 결투전 · 듀오	Standard Duel · Duo
일반 결투전 · 스쿼드	Standard Duel · Squad
일반 결투전 듀오	Standard Duel Duo
일반 결투전 솔로	Standard Duel Solo
탄창 1발 · 예비탄 15발 · 장전 5초 · 피해 999 권총 하나만 · 개인 데스매치	Only a pistol with a 1-round magazine · 15 spare rounds · 5 s reload · 999 damage · free-for-all deathmatch
탄창 1발 · 예비탄 15발 · 장전 5초 · 피해 999 권총 하나만 · 개인 데스매치 · 맵: 소형 · 중형	Only a pistol with a 1-round magazine · 15 spare rounds · 5 s reload · 999 damage · free-for-all deathmatch · maps: small · medium
스피드업:	Speed-Up:
혼돈 데스매치 개인전	Chaos Deathmatch (Free-for-all)
혼돈 데스매치:	Chaos Deathmatch:
혼자 · 마지막 1명	Alone · last one standing
혼자 할까요, 팀으로 할까요? 다음은 자기장 시간	Alone or in a team? Next: the zone time
흡혈 데스매치:	Vampire Deathmatch:
🌪 혼돈 데스매치	🌪 Chaos Deathmatch
🌪 혼돈 데스매치 ▸	🌪 Chaos Deathmatch ▸
🏆 스텝업	🏆 Step-Up
🏆 혼돈 데스매치	🏆 Chaos Deathmatch
🏹 일반 결투전	🏹 Standard Duel
📈 스텝업	📈 Step-Up
🕹 아케이드 존	🕹 Arcade Zone
(시간 0 = 없음 · 스페이스 모드은 고른 자기장 시간)	(time 0 = none · Space Mode uses the chosen zone time)
45초마다 모두의 무기가 같은 무작위 무기로 바뀜 (칼은 늘 있음) · 개인 데스매치	Every 45 s everyone's weapon changes to the same random weapon (you always keep a knife) · free-for-all deathmatch
45초마다 모두의 무기가 같은 무작위 무기로 바뀜 (칼은 늘 있음) · 개인 데스매치 · 맵: 소형 · 중형 · 대형	Every 45 s everyone's weapon changes to the same random weapon (you always keep a knife) · free-for-all deathmatch · maps: small · medium · large
45초마다 모두의 무기가 같은 무작위 무기로 바뀝니다.	Every 45 seconds everyone's weapon changes to the same random weapon.
45초마다 무기 교체 · 먼저	New weapon every 45 s · first to
결투전 자기장 시간	Duel zone time
← 변형 모드	← Variant Modes
⏱ 시간 종료 · 레드 코어가 더 튼튼해요	⏱ Time's up · the red core has more HP
⏱ 시간 종료 · 블루 코어가 더 튼튼해요	⏱ Time's up · the blue core has more HP
⏱ 시간 종료 · 블루 팀이 인질을 지켜냈어요!	⏱ Time's up · Blue kept the hostage!
── 변형 모드 목표 · 시간 ──	── Variant mode goals · time ──
⚡ 스피드업	⚡ Speed-Up
⚡ 스피드업 · 이동 2배 · 연사 · 장전 2배 · 시간 2배	⚡ Speed-Up · movement ×2 · fire rate · reload ×2 · time ×2
게임 중에는 바꿀 수 없어요	Can't change this during a game
게임이 진행 중이에요 · 끝난 뒤에 시작해 주세요	A game is running · start after it ends
결투전 솔로 + 낮은 중력: 높이 뛰고 천천히 떨어짐 · 마지막 1명	Duel solo + low gravity: jump high and fall slowly · last one standing
결투전 솔로 + 낮은 중력: 높이 뛰고 천천히 떨어짐 · 마지막 1명 · 맵: 초대형(결투전)	Duel solo + low gravity: jump high and fall slowly · last one standing · map: huge (duel)
기본 모드(개인 데스매치 · 팀 데스매치 · 결투전)에 규칙을 더한 모드들 · There Is No Player + 모드 팩이 필요	Base modes (free-for-all deathmatch · team deathmatch · duel) with extra rules · uses There Is No Player and the mode pack
까지 ·	·
낮은 중력 · 높이 뛰고 천천히 떨어짐 · 마지막 1명	Low gravity · jump high, fall slowly · last one standing
는 시간이 끝날 때까지 막기	hold out until the time runs out
는 인질(빛나는 사람)을 데려와	take the hostage (the glowing person) to the
님이 인질을 구출했어요!	rescued the hostage!
님이 인질을 데리고 가요! (🚁 탈출 지점으로)	is taking the hostage! (to the 🚁 extraction point)
다음 게임부터 적용 · 게임 중에는 바꿀 수 없어요	Applies from the next game · can't change during a game
레드 팀은 인질을 탈출 지점까지 호송하세요.	Red team: escort the hostage to the extraction point.
레드: 블루 진영의 인질에게 다가가 데려와 레드 진영의 탈출 지점까지 호송 · 블루: 시간이 끝날 때까지 막기 · 죽으면 3초 뒤 부활	Red: reach the hostage on Blue's side and escort it to the extraction point on Red's side · Blue: hold out until the time runs out · respawn 3 s after dying
레드: 블루 진영의 인질에게 다가가 데려와 레드 진영의 탈출 지점까지 호송 · 블루: 시간이 끝날 때까지 막기 · 죽으면 3초 뒤 부활 · 맵: 소형 · 중형 · 대형	Red: reach the hostage on Blue's side and escort it to the extraction point on Red's side · Blue: hold out until the time runs out · respawn 3 s after dying · maps: small · medium · large
레드: 인질을 탈출 지점으로 · 블루: 시간까지 막기	Red: hostage to the extraction point · Blue: hold out
셔플 모드	Shuffle Mode
모드를 고르면 맵 크기를 고르고 맵을 새로 지어 시작해요 (짓는 동안 로비)	Pick a mode, then a map size; the map is built and the game starts (you wait in the lobby)
모든 것이 두 배 빠르게 · 먼저	Everything twice as fast · first to
모든 것이 두 배로 빠릅니다. 이동, 연사, 장전, 시간까지.	Everything is twice as fast: movement, fire rate, reload, even time.
묵직한 한방	Heavy One Shot
묵직한 한방 · 셔플 · 흡혈 · 스페이스 모드 · 인질전 · 방어전 · 스피드업 (TINP_Variants 팩)	Heavy One Shot · Shuffle · Vampire · Space Mode · Hostage · Defense · Speed-Up (TINP_Variants pack)
바로 시작 (v: 25 묵직한 한방 · 26 셔플 · 27 흡혈 · 29 인질전(mode:2) · 30 방어전(mode:2) · 31 스피드업, kind: 2 소형 · 1 중형 · 4 대형)	Start directly (v: 25 Heavy One Shot · 26 Shuffle · 27 Vampire · 29 Hostage (mode:2) · 30 Defense (mode:2) · 31 Speed-Up, kind: 2 small · 1 medium · 4 large)
방어전	Defense
변형 모드	Variant Modes
변형 모드 메뉴 (모드 선택 → 🧪 변형 모드와 같음)	Variant modes menu (same as Mode select → 🧪 Variant Modes)
변형 모드는 TINP_Variants 팩(별도 zip)을 함께 넣어야 쓸 수 있어요	Variant modes need the TINP_Variants pack (a separate zip) installed too
변형 모드마다 목표 킬과 시간 제한	Kill goal and time limit for each variant mode
블루 팀은 시간이 끝날 때까지 막아내세요.	Blue team: hold out until the time runs out.
상대 코어 옆(5칸)에 서 있으면 코어가 깎여요 · 지키는 사람이 있으면 멈춰요 · 상대 코어를 부수면 승리	Standing next to (5 blocks) the enemy core wears it down · a defender there stops it · destroy the enemy core to win
상대 코어 옆에 서서 파괴 · 우리 코어를 지키기	Stand by the enemy core to destroy it · guard ours
상대 코어 파괴	Destroy the enemy core
시간이 끝나면 코어 체력이 많은 팀이 승리합니다.	When time runs out, the team whose core has more HP wins.
우리 코어를 지키고 상대 코어를 파괴하세요.	Guard your core and destroy the enemy's.
이동 속도 2배 · 연사 · 장전 2배 · 시간 제한과 부활 대기가 2배로 빠르게 흐름 · 개인 데스매치	Movement ×2 · fire rate · reload ×2 · the time limit and respawn wait run twice as fast · free-for-all deathmatch
이동 속도 2배 · 연사 · 장전 2배 · 시간 제한과 부활 대기가 2배로 빠르게 흐름 · 개인 데스매치 · 맵: 소형 · 중형 · 대형	Movement ×2 · fire rate · reload ×2 · the time limit and respawn wait run twice as fast · free-for-all deathmatch · maps: small · medium · large
인질 호송 (레드) · 시간까지 막기 (블루)	Escort the hostage (Red) · hold out (Blue)
인질전	Hostage
자기장 10분	Zone 10 min
자기장 15분	Zone 15 min
자기장 5분	Zone 5 min
자기장이 10분 동안 줄어듦	The zone shrinks over 10 minutes
자기장이 15분 동안 줄어듦	The zone shrinks over 15 minutes
자기장이 5분 동안 줄어듦	The zone shrinks over 5 minutes
스페이스 모드	Space Mode
중력이 약해졌습니다. 높이 뛰어 최후의 1인이 되세요.	Gravity is weak. Jump high and be the last one standing.
체력이 저절로 회복되지 않습니다. 적을 처치해 체력을 되찾으세요.	Health doesn't regenerate. Take it back by getting kills.
체력이 저절로 회복되지 않음 · 처치하면 체력을 모두 회복 + 흡수 체력 · 부활할 때마다 무작위 장비	No health regeneration · a kill heals you fully + absorption hearts · random gear on every respawn
체력이 저절로 회복되지 않음 · 처치하면 체력을 모두 회복 + 흡수 체력 · 부활할 때마다 무작위 장비 · 맵: 소형 · 중형 · 대형	No health regeneration · a kill heals you fully + absorption hearts · random gear on every respawn · maps: small · medium · large
탄창 1발 · 예비탄 9발 · 장전 5초 · 피해 999 권총 하나만 · 개인 데스매치	Only a pistol with a 1-round magazine · 9 spare rounds · 5 s reload · 999 damage · free-for-all deathmatch
탄창 1발 · 예비탄 9발 · 장전 5초 · 피해 999 권총 하나만 · 개인 데스매치 · 맵: 소형 · 중형	Only a pistol with a 1-round magazine · 9 spare rounds · 5 s reload · 999 damage · free-for-all deathmatch · maps: small · medium
팀마다 자기 진영에 코어 · 상대 코어 옆에 서 있으면 코어가 깎임(지키는 사람이 있으면 멈춤) · 코어를 부수면 승리 · 죽으면 3초 뒤 부활	Each team has a core on its side · standing next to the enemy core wears it down (a defender there stops it) · destroy it to win · respawn 3 s after dying
팀마다 자기 진영에 코어 · 상대 코어 옆에 서 있으면 코어가 깎임(지키는 사람이 있으면 멈춤) · 코어를 부수면 승리 · 죽으면 3초 뒤 부활 · 맵: 소형 · 중형 · 대형	Each team has a core on its side · standing next to the enemy core wears it down (a defender there stops it) · destroy it to win · respawn 3 s after dying · maps: small · medium · large
한 발 · 한 방 · 먼저	One round · one hit · first to
한 발짜리 권총, 한 방의 데미지.	A one-round pistol, one-hit damage.
스피드업	Speed-Up
회복은 처치로만 · 먼저	Heal only by killing · first to
흡혈 데스매치	Vampire Deathmatch
🎰 다음 무기 교체	🎰 Next weapon change
🎰 셔플 모드	🎰 Shuffle Mode
🎰 무기 교체!	🎰 Weapon change!
🏆 변형 모드 목표 · 시간	🏆 Variant mode goals · time
🏆 목표 · 시간	🏆 Goals · time
🏰 방어전	🏰 Defense
🏰 방어전 ·	🏰 Defense ·
💥 원 샷, 원 킬	💥 Heavy One Shot
🚁 탈출 지점	🚁 Extraction point
🟥 레드 코어	🟥 Red core
🟥 레드 팀이 블루 코어를 파괴했어요!	🟥 Red destroyed the blue core!
🟦 블루 코어	🟦 Blue core
🟦 블루 팀이 레드 코어를 파괴했어요!	🟦 Blue destroyed the red core!
🧑 인질	🧑 Hostage
🧑 인질이 블루 진영으로 돌아갔어요	🧑 The hostage went back to Blue's side
🧑 인질전	🧑 Hostage
🧑 인질전 ·	🧑 Hostage ·
🧪 변형 모드	🧪 Variant Modes
🧪 변형 모드 메뉴	🧪 Variant modes menu
🩸 흡혈 데스매치	🩸 Vampire Deathmatch
🪶 스페이스 모드	🪶 Space Mode
$(lo)부터 $(hi)까지의 수를 써 주세요	Type a number from $(lo) to $(hi)
(대형) · 짓는 중, 텔레포트 없음	(large) · building, no teleport
(먼저	(first to
(시간 0 = 없음 · 결투전은 고른 자기장 시간)	(time 0 = none · Duels use the chosen zone time)
(초대형 배틀로얄) · 짓는 중, 텔레포트 없음	(huge battle royale) · building, no teleport
(하늘의 빛 기둥)	(the light beam in the sky)
/ 25단계	/ 25 steps
1단계 · 인벤토리 9칸(1줄)	Level 1 · 9 inventory slots (1 row)
25킬을 먼저 달성하면 승리합니다.	The first to 25 kills wins.
2~6명에게 알맞아요 · 빠른 교전	Good for 2-6 players · fast fights
2단계 · 인벤토리 18칸(2줄)	Level 2 · 18 inventory slots (2 rows)
2인 팀 · 처음 죽으면 비행선을 타고 다시 착지 · 마지막 한 팀	Teams of 2 · after the first death ride the airship and land again · last team standing
3단계 · 인벤토리 27칸(3줄)	Level 3 · 27 inventory slots (3 rows)
4~10명에게 알맞아요 · 기본 크기	Good for 4-10 players · the usual size
8명 이상에게 알맞아요 · 넓은 시가지와 높은 건물	Good for 8+ players · wide streets and tall buildings
kind 는 q(소형) · m(중형) · l(대형) · b(초대형 배틀로얄)	kind is q (small) · m (medium) · l (large) · b (huge battle royale)
kind는 1(중형 맵) · 2(소형 맵) · 4(대형 맵)이에요	kind is 1 (medium map) · 2 (small map) · 4 (large map)
· 100초마다 20초 동안 시야가 가려져요	· every 100 s your view is blocked for 20 s
· 35초마다 플레이어 근처에서 용암이 솟아요 (3초 전 경고)	· every 35 s lava bursts near players (warning 3 s before)
· 40초마다 플레이어 근처에 바위가 떨어져요 (3초 전 경고)	· every 40 s rocks fall near players (warning 3 s before)
· 60초마다 모두의 위치가 6초 동안 드러나요	· every 60 s everyone is revealed for 6 s
· 60초마다 플레이어 근처에 보급 상자가 떨어져요 (좌표 안내)	· every 60 s a supply chest drops near players (coordinates shown)
· 80초마다 20초 동안 독안개 구역이 생겨요	· every 80 s a toxic fog area appears for 20 s
· 90초마다 20초 동안 느려져요	· every 90 s you are slowed for 20 s
· 맵에 샘 3곳 · 근처에 서 있으면 회복 · 2분마다 자리가 바뀌어요	· 3 springs on the map · stand near one to heal · they move every 2 minutes
↺ 모두 기본값으로	↺ All back to default
── 승리 조건 (모드별) ──	── Win conditions (per mode) ──
━━━━━━ 🗺 맵 정보 ━━━━━━	━━━━━━ 🗺 Map info ━━━━━━
☣ 2초 뒤 근처에 독안개가 퍼져요! (초록 연기 밖으로)	☣ Toxic fog nearby in 2 s! (get out of the green smoke)
☣ 독안개	☣ Toxic fog
✔ 직접 입력한 목표로	✔ Use the typed goal
✔ 직접 입력한 시간으로	✔ Use the typed time
❄ 5초 뒤 눈보라가 몰아쳐요!	❄ A blizzard in 5 s!
❄ 눈보라	❄ Blizzard
개인 데스매치:	Free-for-all deathmatch:
결투전 + 한 번 더 기회: 처음 죽으면 비행선을 타고 다시 착지 (아이템은 묘비에) · 마지막 1명	Duel + one more chance: after the first death ride the airship and land again (items stay in the grave) · last one standing
곳	spots
규격:	Size:
근접 무기로 처치하면 우승!	A melee kill wins!
근접 무기만 들고 점령전 · 지점을 점령하면 가장 가까운 우리 팀원이 무작위 권총 · 맵 크기: 소형 · 중형 · 대형	Conquest with melee weapons only · taking a point gives the nearest teammate a random pistol · map size: small · medium · large
님이 한 번 더 기회를 써요 (비행선으로 다시 착지)	uses the second chance (lands again from the airship)
단계 · 인벤토리	level · inventory
단계를 낮추면 닫히는 칸의 아이템은 바닥에 떨어져요	A smaller backpack drops the items of the closed slots on the ground
섬멸전:	Team match:
대형	large
대형 · 256×256	Large · 256×256
대형 맵 · 256×256	Large map · 256×256
돌파전 + 라운드마다 무작위 스킬 무기 1개(레일건 · 미니건 · 유탄 발사기 …) · 맵 크기: 중형 · 대형	Breach + one random skill weapon each round (railgun · minigun · grenade launcher …) · map size: medium · large
돌파전 · 스킬 돌파전:	Breach · Skill Breach:
레드 공격 · 블루 수비 · 폭탄 설치/해체 · 먼저 5승(승리 조건에서 바꿈) · 맵 크기: 중형 · 대형	Red attacks · Blue defends · plant / defuse the bomb · first to 5 wins (change it in win conditions) · map size: medium · large
레드 대 블루 · 3초 뒤 부활 · 팀 합계 목표 킬(기본 50) · 맵 크기: 소형 · 중형 · 대형	Red vs Blue · respawn after 3 s · team kill goal (default 50) · map size: small · medium · large
레드 대 블루 · 맵마다 다른 A·B·C 지점 · 죽으면 우리 진영에서 바로 부활 · 목표 점수 · 맵 크기: 소형 · 중형 · 대형	Red vs Blue · A·B·C points on every map · respawn at your side at once · score goal · map size: small · medium · large
저격수 대결	Sniper Duel
저격수 대결 ▸	Sniper Duel ▸
저격수 대결:	Sniper Duel:
맵 번호는 1..54 · /function tmap:list	Map numbers 1..54 · /function tmap:list
먼저 이만큼 라운드를 이기면 우승 · 절반이 지나면 공수 교대 · 라운드 시간은 돌파전 규칙	Win this many rounds first · sides swap at half · the round time follows the Breach rules
모드마다 목표(킬 · 라운드 · 점수)와 시간 제한을 따로 정해요 · 다음 게임부터 적용	Set each mode's goal (kills · rounds · score) and time limit · applies from the next game
목표	goal
목표 직접 입력 (승(라운드))	Type a goal (round wins)
목표 직접 입력 (점)	Type a goal (points)
목표 직접 입력 (킬(팀 합계))	Type a goal (team kills)
목표 직접 입력 (킬)	Type a goal (kills)
목표는 25킬(최종 근접 무기 처치)로 정해져 있어요 · 시간이 끝나면 가장 높은 단계가 우승	The goal is fixed at 25 kills (the last one with the melee weapon) · when time runs out the highest step wins
목표에 먼저 닿으면 우승 · 시간이 끝나면 가장 높은 쪽이 우승	First to the goal wins · when time runs out the highest wins
배낭(신발 칸)을 신으면 열려요	Opens with a backpack (feet slot)
부서지는 벽 · 폭발 배럴 · 점프대	breakable walls · explosive barrels · jump pads
부활할 때마다 무작위 무기 · 스킬 카드로 스킬 1개(9번 칸, 다른 카드를 주우면 교체) · 처치하거나 기다리면 스킬 +1 · 맵 크기: 소형 · 중형 · 대형	Random weapons at every respawn · one skill from skill cards (slot 9, another card replaces it) · kills or waiting give +1 skill · map size: small · medium · large
부활할 때마다 무작위 장비 · 목표 킬(기본 25)은 승리 조건에서 · 맵 크기: 소형 · 중형 · 대형	Random gear at every respawn · kill goal (default 25) in win conditions · map size: small · medium · large
슈퍼믹스 모드:	Supermix Chaos:
스킬 2칸(스킬 카드) · 처치하거나 기다리면 스킬 +1 + 처치할 때마다 증강 카드 · 무작위 무기 · 맵 크기: 소형 · 중형 · 대형	2 skill slots (skill cards) · kills or waiting give +1 skill + an augment card for every kill · random weapons · map size: small · medium · large
스킬 일반 데스매치 + 스킬 칸 2개 · 스킬 카드 우클릭은 8번, Shift + 우클릭은 9번 칸 · 맵 크기: 소형 · 중형 · 대형	Skill deathmatch + 2 skill slots · skill card right-click slot 8, Shift + right-click slot 9 · map size: small · medium · large
스킬 일반 데스매치 · 스킬 더블:	Skill Standard Deathmatch · Skill Double:
스텝업 개인전 데스매치	Step-up Deathmatch
스텝업 개인전 데스매치 ▸	Step-up Deathmatch ▸
스텝업 개인전 데스매치:	Step-up Deathmatch:
스폰 지점:	Spawn points:
승 · 절반이 지나면 공수 교대	wins · sides swap at half
승(라운드)	round wins
승)	wins)
시간 없음	no limit
시간 직접 입력 (분)	Type a time (minutes)
시간 직접 입력 (분, 0 = 없음)	Type a time (minutes, 0 = none)
신발 칸에 신으면 인벤토리가 열려요 · 우클릭으로 바꿔 신기	Wear it in the feet slot to open inventory rows · right-click to swap
어느 크기의 맵에서 할까요? 고른 크기의 맵 중 하나가 무작위로 골라져요	Which map size? A random map of that size is picked
잠시 뒤 비행선을 타고 다시 내려갑니다 · 아이템은 묘비에	You ride the airship down again shortly · your items are in the grave
저격소총과 근접 무기만 · 맵 크기: 중형 · 대형 · 목표 킬은 승리 조건에서	Sniper rifles and melee weapons only · map size: medium · large · kill goal in win conditions
저격소총만 쓸 수 있습니다. 완벽한 저격수가 되어보세요.	Sniper rifles only. Become the perfect sniper.
점령전 · 근접 점령전:	Conquest · Melee Conquest:
점령한 지점마다 1초에 1점 · 목표 점수 또는 시간이 끝났을 때 높은 팀	1 point per held point every second · the goal, or the higher team when time runs out
좀비 대 시민 · 숙주에게 당하면 감염체로 부활 · 시간까지 버티면 시민 승리 · 중형 맵(고정)	Zombies vs citizens · killed by the host you come back infected · citizens win if they last · medium map (fixed)
증강 모드 데스매치:	Augment Mode Deathmatch:
처치할 때마다 증강 카드 1장 · 우클릭해서 증강 3개 중 1개 · 스킬 없음 · 맵 크기: 소형 · 중형 · 대형	An augment card for every kill · right-click to pick 1 of 3 augments · no skills · map size: small · medium · large
초대형	huge
초대형 · 512×512	Huge · 512×512
초대형 배틀로얄 맵	huge battle royale map
초대형 배틀로얄:	Huge battle royale:
최종 무기로 적 처치 (도합 25킬)	A kill with the final weapon (25 kills in all)
칸이 바뀌었어요	slots changed
투핸드 모드	Two-Hand Mode
투핸드 모드 듀오	Two-Hand Mode Duo
투핸드 모드 솔로	Two-Hand Mode Solo
킬(고정)	kills (fixed)
킬(팀 합계)	kills (team total)
킬을 할 때마다 무기가 바뀜 · 쉬운 무기에서 점점 어려운 무기로 · 24킬이면 무작위 근접 무기, 그걸로 처치하면 우승(도합 25킬) · 맵 크기: 소형 · 중형 · 대형	Every kill changes your weapon · from easy to harder weapons · at 24 kills a random melee weapon, a kill with it wins (25 kills in all) · map size: small · medium · large
킬을 할 때마다 무기가 바뀝니다.	Every kill changes your weapon.
팀 데스매치:	Team deathmatch:
팀 매치 · 키트를 골라 싸움 · 몇 판 이길지는 승리 조건에서 · 맵 크기: 소형 · 중형 · 대형	Team match · pick a kit and fight · rounds to win in win conditions · map size: small · medium · large
한 번 더!	One more time!
한번의 기회를 더 줍니다. 생존하세요.	You get one more chance. Survive.
협동전 · 밤에 몰려오는 언데드를 막아냄 · 처치하면 자금 · 상점에서 무기 · 스킬 · 탄약 · 회복 · 맵 크기: 소형 · 중형	Co-op · hold off the undead at night · kills give money · buy weapons · skills · ammo · healing · map size: small · medium
🃏 스킬 · 아이템 드롭 지점:	🃏 Skill · item drop spots:
🌋 용암 분출	🌋 Lava burst
🌪 5초 뒤 모래 폭풍이 불어와요!	🌪 A sandstorm in 5 s!
🌪 모래 폭풍	🌪 Sandstorm
🎆 3초 뒤 조명탄이 터져요 · 모두의 위치가 드러나요!	🎆 A flare in 3 s · everyone will be revealed!
🎆 조명탄	🎆 Flare
🎒 대형 배낭	🎒 Large backpack
🎒 배낭	🎒 Backpack
🎒 작은 배낭	🎒 Small backpack
🎒 중형 배낭	🎒 Medium backpack
🎯 저격수 대결	🎯 Sniper Duel
🎲 특수 기믹:	🎲 Special event:
🏆 저격수 대결	🏆 Sniper Duel
🏆 스텝업 개인전 데스매치	🏆 Step-up Deathmatch
🏆 승리 조건	🏆 Win conditions
💚 회복의 샘	💚 Healing springs
💚 회복의 샘이 새로 솟았어요 (초록 빛 기둥)	💚 New healing springs (green light beams)
💣 폭파지:	💣 Bomb sites:
💫 투핸드 모드 · 듀오	💫 Two-Hand Mode · Duo
💫 투핸드 모드 · 솔로	💫 Two-Hand Mode · Solo
📈 스텝업	📈 Step-up
📈 스텝업 개인전 데스매치	📈 Step-up Deathmatch
📈 스텝업 단계	📈 Step-up level
📍 점령지:	📍 Capture points:
📦 10초 뒤 보급품이 떨어져요!	📦 Supplies drop in 10 s!
📦 보급 상자:	📦 Supply chests:
📦 보급 투하	📦 Supply drop
📦 보급품이 도착했어요!	📦 The supplies landed!
🔑 봇이 탈출 열쇠를 떨어뜨렸어요!	🔑 A bot dropped an escape key!
🔒 잠긴 칸	🔒 Locked slot
🔪 최종 단계	🔪 Final step
🗺 맵 크기	🗺 Map size
🧱 맵 기믹:	🧱 Map gimmicks:
🪨 낙석	🪨 Rockfall
완전한 클래식 배틀로얄 · 스킬 · 증강 · 무기 강화 없음 · 인벤토리는 핫바 9칸, 배낭(신발 칸)으로 1~3줄 늘림 · 방탄복 · 헬멧 · 생명의 심장 · 방호복은 나옴 · 솔로	A fully classic battle royale · no skills, augments or weapon upgrades · the inventory is the 9-slot hotbar, backpacks (feet slot) add 1-3 rows · vests, helmets, hearts of life and zone suits drop · solo
30초 버티기 · 열쇠 우클릭 10초	stay 30 s · key right-click 10 s
30초 버티면 탈출 · 열쇠를 우클릭하면 10초 · 구역을 벗어나면 취소	stay 30 s to escape · right-click a key for 10 s · leaving the exit cancels
✖ 탈출 취소 · 탈출 구역을 벗어났어요	✖ Escape stopped · you left the exit
님이 탈출을 시작했어요!	started to escape!
열쇠 사용 · 10초 버티면 탈출!	Key used · stay 10 s to escape!
초 · 구역을 벗어나면 취소	s · leaving the exit cancels
탈출 구역(로케이터 바의 초록 점, 맵 가운데)에서 30초 버티면 탈출 · 맵의 상자 8~10개에 열쇠가 있어요(🔑 표시 상자), 탈출 구역에서 열쇠를 우클릭하면 10초 · 봇 50마리가 맵 곳곳에서 나와 플레이어를 찾아와요 · 자기장도 줄어들어요	Stay 30 s in the exit (the green dot on the locator bar, map centre) to escape · 8-10 chests hold a key (marked 🔑), right-click it in the exit for 10 s · 50 bots spawn all over the map and come for you · the zone shrinks too
탈출 구역에서 우클릭하면 10초 만에 탈출	right-click in the exit to escape in 10 s
🔑 이미 열쇠로 탈출하는 중이에요	🔑 Already escaping with a key
🔑 탈출 모드 · 탈출 구역(로케이터 바의 초록 점, 맵 가운데)에서 30초 버티면 탈출 · 🔑 표시 상자의 열쇠를 탈출 구역에서 우클릭하면 10초 · 봇 50마리가 맵 곳곳에서 플레이어를 찾아와요	🔑 Escape mode · stay 30 s in the exit (the green dot on the locator bar, map centre) to escape · right-click a key from a 🔑 chest there for 10 s · 50 bots all over the map come for you
🚪 탈출 중	🚪 Escaping
🚪 탈출까지	🚪 Escape in
로비에 혼자 있어요. 탈출 모드로 들어갈까요?	You are alone in the lobby. Play the escape mode?
맵의 상자 5~7개에 열쇠가 있어요(🔑 표시 상자) · 열쇠를 들고 탈출 구역(로케이터 바의 초록 점, 맵 가운데)에서 우클릭하면 탈출 · 봇 30~35마리가 계속 나와서 탈출 구역으로 몰려가요 · 자기장도 줄어들어요	5-7 chests on the map hold a key (marked 🔑) · hold a key and right-click in the exit (the green dot on the locator bar, map centre) to escape · 30-35 bots keep coming and head for the exit · the zone shrinks too
열쇠를 들고 우클릭	right-click with the key
탈출 구역에서 우클릭하면 탈출	right-click in the exit to escape
탈출 실패	Escape failed
🔑 예 · 탈출 모드	🔑 Yes · escape mode
🔑 탈출 모드 · 🔑 표시가 있는 상자에서 열쇠를 찾아 탈출 구역(로케이터 바의 초록 점, 맵 가운데)에서 우클릭하세요 · 봇 30~35마리가 계속 나와 탈출 구역으로 몰려가요	🔑 Escape mode · find a key in a chest marked 🔑 and right-click in the exit (the green dot on the locator bar, map centre) · 30-35 bots keep coming and head for the exit
🔑 탈출 성공!	🔑 Escaped!
🔑 탈출 열쇠	🔑 Escape key
🚪 탈출 구역	🚪 Exit
🚪 탈출 구역(로케이터 바의 초록 점)에서 열쇠를 우클릭하세요	🚪 Right-click the key in the exit (the green dot on the locator bar)
2인 팀 · 같은 팀은 서로 공격 불가 · 묘비로 팀원 부활 · 무작위 스킬 1개로 시작 · 증강 없음 (TINP 시스템을 가져왔습니다.)	teams of 2 · no friendly fire · revive teammates at graves · start with one random skill · no augments (TINP systems imported.)
3~4인 팀 · 같은 팀은 서로 공격 불가 · 묘비로 팀원 부활 · 무작위 스킬 1개로 시작 · 증강 없음 (TINP 시스템을 가져왔습니다.)	teams of 3-4 · no friendly fire · revive teammates at graves · start with one random skill · no augments (TINP systems imported.)
▶ 아니요 · 그냥 시작	▶ No · just start
✦ 변형 결투전	✦ Variant Duel
변형 결투전	Variant Duel
난이도 0 · 근접	Level 0 · melee
난이도 0 근접(근접 무기로 달려와 때림) · 1 쉬움(권총·기관단총) · 2 보통(기관단총·소총·산탄총) · 3 어려움(소총·지정사수·기관총·저격) · 체력은 같음	level 0 melee (runs at you with a melee weapon) · 1 easy (pistols, SMGs) · 2 normal (SMGs, rifles, shotguns) · 3 hard (rifles, DMRs, LMGs, snipers) · same health
로비에 혼자 있어요. 자유 모드로 들어갈까요? 자유 모드는 봇 20마리와 싸우고 자기장도 줄어들어요 · 봇을 모두 쓰러뜨리면 우승	You are alone in the lobby. Play the free mode? In the free mode you fight 20 bots and the zone shrinks · beat every bot to win
무작위 스킬 1개로 시작 · 스킬 카드를 주우면 교체 · 증강 없음 · 마지막 1명	start with one random skill · a skill card replaces it · no augments · last one standing
이미 게임이 진행 중이에요	A game is already running
클래식 배틀로얄 · 무작위 스킬 1개로 시작(9번 칸, 상자의 스킬 카드를 주우면 교체) · 증강 없음 · 총 · 보급품 · 방탄복 · 생명의 심장 · 무기 강화 (TINP 시스템을 가져왔습니다.)	classic battle royale · start with one random skill (slot 9, a skill card from a chest replaces it) · no augments · guns · supplies · body armor · hearts of life · weapon upgrades (TINP systems imported.)
혼자예요	You are alone
무작위 능력 모드(시작 특수 능력) · 스킬 더블 · 증강 · 믹스 모드(증강 + 스킬) · 스탠다드(무작위 스킬로 시작, 상자에 스킬 없음)	Random Ability Mode (a special ability at the start) · double-up · augments · chaos (augments + skills) · standard (start with a random skill, no skills in chests)
🤖 남은 봇 	🤖 Bots left: 
🤖 봇을 모두 처치했어요!	🤖 Every bot is down!
마리가 시민으로 감염에 참가했어요	joined the outbreak as citizens
마지막 1명	last one standing
마지막 1명 (솔로	last one standing (solo
마지막 한 명(팀) (TINP 시스템을 가져왔습니다.)	last player (team) standing (TINP systems imported.)
마지막 한 팀	last team standing
만든 사람	credits
맞은편 발판	platforms opposite
맵 $(name) 저장: 가운데 $(x) $(z)	Map $(name) saved: center $(x) $(z)
맵 $(name) 저장: 여기를 가운데로 반지름 $(r)	Map $(name) saved: center here, radius $(r)
맵 $(name) 지움	Map $(name) deleted
맵 :	Map :
맵 목록	map list
맵 번호는 1..35	map numbers are 1..35
맵 선택	Map select
맵 선택은 맵만 새로 짓고 아무도 텔레포트하지 않아요	Map select only builds the map and teleports nobody
맵 이름 tinp	map name tinp
맵 크기 :	Map size :
맵:	Map:
맵마다 다른 A·B·C 지점	A, B and C points differ per map
맵만 바꿈	only changes the map
맵별 랜덤 이동 ──	random move per map ──
맵을 짓는 중	Building the map
맵이 없어요	No map
머리 피해 30% 흡수	absorbs 30% head damage
머리 피해 40% 흡수	absorbs 40% head damage
머리 피해 50% 흡수	absorbs 50% head damage
머리 피해 60% 흡수	absorbs 60% head damage
머리 피해 70% 흡수	absorbs 70% head damage
먼저 25킬 (10분이 지나면 킬이 가장 많은 사람)	first to 25 kills (most kills after 10 min)
먼저 이만큼 이기면 우승 (1 = 한 판)	first to this many wins (1 = one round)
먼저 팀을 정하세요: bomb:make_teams 또는 bomb:teams	Set the teams first: bomb:make_teams or bomb:teams
메인 로비로 돌아가기	back to the main lobby
명	players
명 이하 남으면 끝	ends when this many or fewer are left
명령어	commands
몇 판 이길지는 승리 조건에서	rounds to win are set in the win conditions
모두 뛰어내렸어요	Everyone jumped
모두 서로 다른 스폰 지점으로 흩어 놓기	spread everyone over different spawn points
모두 시민으로 시작 → 준비 시간 뒤 숙주 등장	everyone starts as a citizen → the host appears after the prep time
모드	Mode
모드 :	Mode :
모드 고르기 (ESC 화면	choose a mode (ESC screen
모드 끝내고 자유 모드로	end the mode, back to free mode
모드 선택	Mode select
모드 선택 팩의 게임은 멈춤	the mode pack game stops
모드를 고르는 곳 (로비에서는 다치지 않아요)	where you pick a mode (no damage in the lobby)
모드를 고르면 맵을 새로 짓고 시작해요 (짓는 동안 로비)	picking a mode builds a new map and starts (lobby while building)
모드마다 이기는 조건을 정해요	set the win condition of each mode
모든 시스템을 응용하여 최후의 1인이 되세요.	Use every system to be the last one standing.
모든 시스템을 응용하여 최후의 1팀이 되세요.	Use every system to be the last team standing.
모든 조건 끄기 (설정은 남음)	all conditions off (settings kept)
모든 표적	all targets
모습: 사람(마네킹)	Look: player (mannequin)
모습: 좀비(허스크)	Look: zombie (husk)
목표 $(g)	goal $(g)
목표 점수	score goal
목표 점수에 먼저 닿거나, 시간이 끝났을 때 점수가 높은 팀 승리	first to the score goal, or the higher score when time runs out, wins
목표 킬	kill goal
목표 킬 ▸	Kill goal ▸
목표 킬 달성	kill goal reached
목표 킬 수 바꾸기 (개인	change kill goals (free-for-all
목표 킬(개인 데스매치와 같음)	kill goal (same as free-for-all)
목표 킬(기본 15)	kill goal (default 15)
목표 킬(기본 25)은 승리 조건에서	kill goal (default 25) in the win conditions
목표 킬(스킬 일반 데스매치와 같음)	kill goal (same as Skill Standard Deathmatch)
목표 킬: $(kills)킬을 처음 채운 사람이 명령을 실행해요	Kill goal: the first to $(kills) kills runs the command
목표: 개인 $(ffa)킬	Goal: free-for-all $(ffa) kills
목표물 파괴 / 보호 또는 상대 팀 전멸	destroy / protect the objective or wipe out the other team
목표물 파괴/보호 또는 상대 팀 전멸	destroy / protect the objective or wipe out the other team
몬스터	monsters
몬스터로부터 생존하세요. 끝까지 달려가세요.	Survive the monsters. Keep going to the end.
묘비	tombstone
묘비로 팀원 부활	revive teammates at tombstones
묘비를 꾹 눌러 부활	hold right-click on the tombstone to revive
묘비를 우클릭으로 꾹 누르면 부활 (💰	hold right-click on the tombstone to revive (💰
무기	Weapon
무기 강화	weapon upgrades
무기 강화 (TINP 시스템을 가져왔습니다.)	weapon upgrades (TINP systems imported.)
무기 상점	Weapon Shop
무기:	Weapons:
무료	free
무승부	Draw
무승부 라운드	Round draw
무작위 권총	random pistol
무작위 무기	random weapons
무작위 스킬 하나 (8번 칸의 스킬이 바뀜)	one random skill (replaces the slot 8 skill)
무작위 스킬 하나를 가지고 시작	start with one random skill
무작위 스킬을 가지고 시작합니다.	You start with a random skill.
무한 탄약	infinite ammo
물건 빼기	remove item
물건 추가	add item
바로 끝내기	end now
바로 끝내기 (모두 로비로)	end now (everyone to the lobby)
반지름 $(r)	radius $(r)
받침대로 무기	weapons at the stands
발사 끝	firing over
발사 함수 호출	calls the fire function
발판 위 표적은 로켓 점프	targets on the platforms: Rocket Jump
밤에 몰려오는 언데드를 막아냄	hold off the undead that come at night
밤에 몰려오는 언데드를 함께 막아내세요	hold off the undead that come at night, together
밤에 몰려오는 언데드를 함께 막아냄	hold off the night undead together
방탄 헬멧	Combat Helmet
배틀로얄	Battle royale
배틀로얄 $(nb)마리	battle royale $(nb)
배틀로얄 맵	battle royale map
배틀로얄 봇 12	Battle royale bots 12
배틀로얄 봇 18	Battle royale bots 18
배틀로얄 봇 6	Battle royale bots 6
배틀로얄:	Battle royale:
배틀로얄에 참가하는 봇 수	bots joining a battle royale
버텨야 하는 라운드 수	rounds to survive
버튼과 같음, 누구나 /trigger 로 고를 수 있음)	same as the buttons, anyone can pick with /trigger)
버튼으로 고르기 (ESC 화면	pick with buttons (ESC screen
버튼으로 바로 쓰기	use directly with the buttons
번 죽으면 탈락	deaths and you are out
범위를 벗어나면 설정이 바뀌지 않아요	out-of-range values change nothing
보급품:	Supplies:
보너스 💰	bonus 💰
보스바 숨기기	hide boss bar
보스바 표시	boss bar
보스바에 보일 이름	name shown on the boss bar
보유:	Owned:
보조무기	Secondary
보조무기 3번)	secondary 3)
보통	normal
봇 $(n)마리	$(n) bots
봇 2마리	2 bots
봇 4마리	4 bots
봇 6마리	6 bots
봇 8마리	8 bots
봇 모두 끄기 (강제 유지도)	bots all off (forced ones too)
봇 모두 없애고 자동·강제 유지 끄기	remove all bots and turn auto / forced off
봇 설정 창 (TINP 메뉴의 🤖 봇, ESC 화면의 TINP 봇과 같음)	bot settings (same as 🤖 Bots in the TINP menu and TINP Bots on the ESC screen)
봇 처치	Bot kills
부활	respawn
부활 비용	revive cost
부활!	Revived!
부활하면 자동으로 $(name) 맵 무작위 위치	respawns go to a random spot of map $(name)
부활할 때마다 무작위 무기	random weapons at every respawn
부활할 때마다 무작위 장비	random gear at every respawn
분	min
분 (0 = 없음)	min (0 = none)
분 동안 살아남으세요	min - survive
블루	Blue
블루 라운드 승리	Blue wins the round
블루 수비	Blue defends
블루 자동 배정	Blue assigned automatically
블루 팀 승리	Blue team wins
비밀번호	Password
비밀번호가 필요해요	A password is needed
비행 끝	flight over
비행선에서 뛰어내려 활강	jump from the airship and glide
비행선에서는 쏠 수 없어요	You cannot shoot from the airship
비행선에서는 쓸 수 없어요	Cannot be used on the airship
비행선을 멈췄어요	Airship stopped
비행선이 맵을 가로지름	the airship crosses the map
비행선이 이미 떠 있어요	An airship is already flying
빛나는 폭탄 위를 지나가면 주워요	walk over the glowing bomb to pick it up
빠른 메뉴에도 있음, 누구나 쓸 수 있음)	also in the quick menu, anyone can use it)
빠른 메뉴의	the quick menu
빨간 선 안에 들어오면 나를 쏨	shoots you inside the red lines
빵	bread
사격장을 짓는 중이에요	Building the range
사람 모습	player look
사람 수와 상관없이 봇 n마리 유지 (배틀로얄	keep n bots whatever the player count (battle royale
사망 시 부활하지 않습니다. 상대를 전부 섬멸하거나 목표를 파괴 / 보호하세요.	No respawn after death. Wipe out the enemy or destroy / protect the objective.
사망 시 부활하지 않습니다. 상대를 전부 섬멸하세요.	No respawn after death. Wipe out the enemy.
사이드바 숨기기	hide sidebar
사이드바 숨김	sidebar hidden
사이드바: 데스	Sidebar: deaths
사이드바: 돈	Sidebar: money
사이드바: 승리 수	Sidebar: wins
사이드바: 연속 킬	Sidebar: streaks
사이드바: 킬	Sidebar: kills
사이드바: 팀 킬	Sidebar: team kills
사이드바에 봇 처치 수	bot kills on the sidebar
""")

_add("""
사이드바에 승리 수	wins on the sidebar
사이드바에 킬	kills on the sidebar
살 수 없는 물건이에요	That item is not for sale
살아 있는 팀원이 묘비를 우클릭으로 꾹(2.5초) 누르고 자금(200 + 50×라운드)을 내면 체력 50%로 부활	a living teammate holds right-click on the tombstone (2.5 s) and pays (200 + 50 × round) to revive them at 50% health
살아남은 사람이 1명 이하가 되면 cmd 실행 (생존자 태그 kd.alive)	runs cmd when 1 or fewer survive (survivor tag kd.alive)
살아남은 사람이 이 수 이하가 되면 게임 끝 (목숨 조건과 같이 쓰세요)	the game ends when this many or fewer survive (use with the lives condition)
살아남은 시민:	Citizens left:
살아남은 팀이 1팀 이하가 되면 cmd 실행	runs cmd when 1 or fewer teams survive
상대 팀 전멸	Wipe out the other team
상대 팀을 모두 쓰러뜨리세요	take down the whole other team
상인	trader
상인 세우기 (여기)	place a trader (here)
상인을 세웠어요 (상점 $(shop))	Trader placed (shop $(shop))
상자 파밍	chest looting
상자에서 스킬 카드와 증강 카드	skill cards and augment cards in chests
상자에서 스킬을 얻을 수 없습니다.	Chests give no skills.
상자에서 스킬을 얻을 수 없음	chests give no skills
상자에서 장비	gear from chests
상자에서 증강 카드	augment cards in chests
상자에서 찾기	found in chests
상자의 스킬 카드	skill cards in chests
상점	Shop
상점 $(shop) 제목: $(text)	Shop $(shop) title: $(text)
상점 $(shop)에 TINP 물건 $(id)번 추가	TINP item $(id) added to shop $(shop)
상점 $(shop)에 추가:	Added to shop $(shop):
상점 $(shop)에서 뺌: $(name)	Removed from shop $(shop): $(name)
상점 $(shop)을 비웠어요	Shop $(shop) emptied
상점 열기 (플레이어로 실행)	open the shop (run as a player)
상점 창 제목	shop window title
상점: 메뉴 → 🎮 게임 내 메뉴 → 🛒 VS 언데드 상점	Shop: menu → 🎮 In-game → 🛒 VS Undead shop
상점에서 무기	weapons from the shop
상점은 VS 언데드 중에만 열려요	The shop only opens during VS Undead
상점은 VS 언데드에 참가한 사람만 쓸 수 있어요	Only VS Undead players can use the shop
상점은 메뉴 → 🎮 게임 내 메뉴 → 🛒 VS 언데드 상점	the shop is in menu → 🎮 In-game → 🛒 VS Undead shop
상점이 열렸어요	The shop is open
생존	Survival
생존 ──	survival ──
생존 조건: $(players)명 이하가 남으면 명령 실행 (kd:start 로 참가자를 정하세요)	Survival: runs the command when $(players) or fewer are left (set the players with kd:start)
생존:	Alive:
서로 최소 $(blocks)칸 떨어뜨려요	at least $(blocks) blocks apart
설치	plant
설치 $(plant)초	plant $(plant) s
설치 구역 $(name) (반지름 $(r)칸)	Bomb site $(name) (radius $(r))
설치 구역 $(name) 지움	Bomb site $(name) deleted
설치 구역 안에서 Shift 또는 우클릭을 누르고 있으면 설치	hold Shift or right-click inside a site to plant
설치 구역(주황 테두리) 안에서만 설치할 수 있어요	You can only plant inside a bomb site (orange border)
설치 구역을 모두 지웠어요	All bomb sites deleted
설치 구역이 없어요: bomb:site (가까이 있어야 보여요)	No bomb sites: bomb:site (visible up close)
설치 취소	plant cancelled
설치: 폭탄을 들고 구역 안에서 Shift(또는 우클릭)를 누르고 있기	plant: hold Shift (or right-click) inside a site with the bomb
세부 설정은 도움말의 명령으로	details with the commands in the help
소형	Small
소형 맵	small map
소형:	Small:
손	hand
손 id	held id
솔로	Solo
수비	Defense
수비 = 팀 $(def)	defense = team $(def)
수비(ct) 스폰 지점 중 무작위 (없는 맵은 일반 스폰)	random defense (ct) spawn point (normal spawns on maps without them)
수비: 막거나 Shift로 해체	Defense: stop them or defuse with Shift
수비는 폭탄 옆에서 Shift로 해체	defenders defuse with Shift next to the bomb
수비팀	Defense
수비팀 들어가기	Join defense
수비팀 승리	Defense wins
수비팀 전멸	Defense eliminated
숙주	host
숙주 1명 /	1 host /
숙주 수: 몇 명마다 1명 (최소 1명)	hosts: 1 per this many players (at least 1)
숙주: $(per)명마다 1명	hosts: 1 per $(per) players
숙주가 나오기 전 준비 시간(초)	prep time before the host appears (s)
숙주가 나타났다!	The host appeared!
숙주가 정해지기까지 $(s)초	host chosen in $(s) s
숙주에게 당하면 감염체로 부활	killed by the host you respawn infected
숫자 범위	number range
숫자는 0부터 120까지 써 주세요	Enter a number from 0 to 120
숫자는 0부터 99999까지 써 주세요	Enter a number from 0 to 99999
숫자는 1부터 25까지 써 주세요	Enter a number from 1 to 25
숫자는 1부터 60까지 써 주세요	Enter a number from 1 to 60
숫자는 1부터 86400까지 써 주세요	Enter a number from 1 to 86400
숫자는 1부터 99999까지 써 주세요	Enter a number from 1 to 99999
숫자는 1부터 99까지 써 주세요	Enter a number from 1 to 99
숫자는 20부터 5000까지 써 주세요	Enter a number from 20 to 5000
숫자는 2부터 64까지 써 주세요	Enter a number from 2 to 64
숫자는 5부터 120까지 써 주세요	Enter a number from 5 to 120
숫자는 5부터 300까지 써 주세요	Enter a number from 5 to 300
쉬움	easy
슈퍼믹스 모드	Supermix Mode
스쿼드	Squad
스쿼드, TINP 시스템)	squad, TINP systems)
스쿼드에서 같은 팀이 열면 그 사람이 묘비 자리에서 부활	in duo / squad a teammate opening it revives them there
스킬	Skill
스킬 + 증강 시스템이 합쳐진 믹스 모드입니다.	A mayhem of skills plus augments.
스킬 2개	two skills
스킬 2개 + 처치마다 증강 카드	two skills + an augment card per kill
스킬 2칸(스킬 카드)	two skill slots (skill cards)
스킬 PvP	Skill PvP
스킬 결투전(스킬 카드)	Skill Duel (skill cards)
스킬 일반 데스매치	Skill Standard Deathmatch
스킬 일반 데스매치 + 스킬 칸 2개	Skill Standard Deathmatch + two skill slots
스킬 일반 데스매치 목표 킬	Skill Standard Deathmatch kill goal
스킬 일반 데스매치 목표: $(kills)킬	Skill Standard Deathmatch goal: $(kills) kills
스킬 일반 데스매치 시간 제한 (분, 0 = 없음)	Skill Standard Deathmatch time limit (min, 0 = none)
스킬 일반 데스매치(스킬 2칸	Skill Standard Deathmatch (two skill slots
스킬 일반 데스매치)	Skill Standard Deathmatch)
스킬 일반 데스매치) ▸	Skill Standard Deathmatch) ▸
스킬 돌파전	Skill Breach
스킬 무한	unlimited skills
스킬 없음	no skills
스킬 없이 시작	start without skills
스킬 카드	skill cards
스킬 카드 대신 상자에서 증강 카드	augment cards in chests instead of skill cards
스킬 카드 없음	no skill cards
스킬 카드 우클릭은 8번, Shift + 우클릭은 9번 칸	skill card right-click: slot 8, Shift + right-click: slot 9
스킬 카드가 맵 전체에 떨어집니다. 최대한 많은 적을 처치하세요.	Skill cards drop all over the map. Take down as many enemies as you can.
스킬 카드로 8번 → 9번 칸, 스킬 2개까지	skill cards fill slot 8 → 9, up to two skills
스킬 카드로 스킬 1개(9번 칸, 다른 카드를 주우면 교체)	one skill from skill cards (slot 9, another card replaces it)
스킬 칸 1개	one skill slot
스킬 칸 1개(9번): 처음부터 무작위 스킬 1개, 스킬 카드를 주우면 교체	one skill slot (9): a random skill from the start, skill cards replace it
스킬 칸 1개(상자의 스킬 카드)	one skill slot (skill cards in chests)
스킬 칸 1개(상자의 스킬 카드, 9번 칸)	one skill slot (skill cards in chests, slot 9)
스킬 칸 2개	two skill slots
스킬 폭파전	Skill Breach
스킬 하나 (8번 칸)	one skill (slot 8)
스킬 훈련장	Skill training area
스킬로 싸우세요	fight with skills
스킬을 가지고 전투합니다. 전투에 맞게 응용하세요.	You fight with skills. Use them wisely.
스킬이 맵에 떨어지고, 적 처치시 증강을 획득합니다.	Skills drop on the map and kills give augments.
스탠다드 결투전	Standard Duel
스탠다드 결투전 솔로	Standard Duel Solo
스탠다드(무작위 스킬로 시작, 상자에 스킬 없음)	Standard (start with a random skill, no skills in chests)
스톱워치	Stopwatch
스톱워치 $(name) 시작	Stopwatch $(name) started
스톱워치 ──	stopwatch ──
스톱워치 멈추고 기록 알림	stop the stopwatch and announce the time
스톱워치 시작 (0부터)	start a stopwatch (from 0)
스페이스: 겉날개 활강	Space: glide with the elytra
스페이스로 겉날개	Space for the elytra
스페이스를 눌러 겉날개를 펼치세요	Press Space to open the elytra
승	wins
승리	Win
승리 명령을 저장했어요	Win command saved
승리 수를 0으로	wins to 0
승리 조건 :	Win condition :
승리 조건 메뉴 (모드 선택 메뉴의 ⚙ 승리 조건과 같음, 누구나 고를 수 있음	win condition menu (same as ⚙ Win conditions in the mode menu, anyone can pick
승리 킬 수 :	Kills to win :
시간 내 생존 또는 전원 감염	Survive the time or infect everyone
시간 더하기 (빼려면 음수)	add time (negative to subtract)
시간 제한	Time limit
시간 제한 (개인·팀 데스매치	time limit (free-for-all and team deathmatch
시간 제한 바꾸기	change the time limit
시간 제한(분)	time limit (min)
시간 제한: $(min)분 (0 = 없음)	Time limit: $(min) min (0 = none)
시간 제한: $(sec)초	Time limit: $(sec) s
시간 종료	Time up
시간까지 버티면 시민 승리	citizens win by holding out until time runs out
시간이 끝나면 최다 킬	most kills when time runs out
시간이 끝나면 킬이 가장 많은 사람이 우승	when time runs out, the player with the most kills wins
시간이 끝나면 킬이 가장 많은 쪽이 우승	when time runs out, the side with the most kills wins
시간이 끝날 때 시민이 남아 있으면 시민 승리	citizens win if any are left when time runs out
시민	citizen
시민을 쓰러뜨려 감염시키세요	take down citizens to infect them
시민이 모두 감염됐어요	Every citizen is infected
시민이 모두 감염되면 감염체 승리	the infected win when every citizen is infected
시민이 죽으면 감염체로 부활	citizens respawn infected when they die
시작 무기	Starting weapon
시작 스킬	starting skill
시작 자금	starting money
시작!	Start!
시작할 때 무작위 특수 능력 1개 (증강	a random special ability at the start (augment
시작할 때 특수 능력을 받습니다. 잘 응용해서 끝까지 살아남으세요.	You get a special ability at the start. Use it well and survive to the end.
신속	speed
쓰러뜨리면 3초 뒤 다시 나와요	comes back 3 s after you take it down
쓰러지면 묘비가 생김	downed players leave a tombstone
쓰러진 팀원의 묘비를 우클릭으로 꾹 누르면 부활	hold right-click on a downed teammate tombstone to revive them
아무 무기 없이 시작	start with no weapon
믹스 모드 결투전	Mix Mode Duel
믹스 모드 결투전 듀오	Mix Mode Duel Duo
믹스 모드 결투전 솔로	Mix Mode Duel Solo
믹스 모드(증강 + 스킬)	Mix Mode (augments + skills)
VS 플레이어	VS Players
VS 플레이어 (좀비 vs 시민)	VS Players (zombies vs citizens)
VS 플레이어 게임 시간: $(min)분	VS Players game time: $(min) min
VS 플레이어 끝	VS Players over
VS 플레이어 준비	VS Players prep
VS 플레이어 중에는 로비로 갈 수 없어요	You cannot go to the lobby during VS Players
VS 플레이어는 2명 이상이 있어야 시작할 수 있어요 (혼자라면 TINP 메뉴의 🤖 봇에서 혼자일 때 봇을 켜 주세요)	VS Players needs 2 or more players (alone, turn on bots when alone in 🤖 Bots of the TINP menu)
VS 플레이어는 TINP_Infection 데이터팩이 있어야 해요	VS Players needs the TINP_Infection datapack
아이템을 주우세요	pick up the items
아쿠아	Aqua
아쿠아 팀 승리	Aqua team wins
안전한 자리를 찾지 못했어요 (범위 r	No safe spot found (range r
어려움	hard
어짜피 1명만 살아남으니 신경쓰지 마세요.	Only one survives anyway, so do not worry about it.
엄폐물 뒤 표적	targets behind cover
없음	none
에서 모두 쓰러졌어요	everyone fell in
여러 개 가능	several allowed
여러 명을 보낼 때 서로의 최소 거리 (기본 6)	minimum distance between players sent together (default 6)
여러 명을 서로 떨어뜨려 무작위 위치로 (간격 rtp:gap)	several players to random spots apart (gap rtp:gap)
연막	smoke
연속 킬 (1–99999)	Streak kills (1–99999)
연속 킬 달성	streak reached
연속 킬 조건: 죽지 않고 $(kills)킬을 처음 채운 사람이 명령을 실행해요	Streak: the first to $(kills) kills without dying runs the command
영어 소문자·숫자·_ 만	lowercase letters, digits and _ only
예시 물건 5개 넣기	add 5 example items
옐로	Yellow
옐로 팀 승리	Yellow team wins
오직 실력만으로 승부를 봅니다.	Only skill decides it.
올림	
완전한 클래식 배틀로얄	a completely classic battle royale
완전히 기본적인 배틀로얄 입니다.	A completely basic battle royale.
용병	mercenary
우승!	Winner!
우승자 태그 kd.win	winner tag kd.win
우클릭 감지	right-click detection
우클릭 점수	right-click score
우클릭: 아이템 꺼내기	Right-click: take the items
우클릭으로 사용	right-click to use
우클릭을 꾹	hold right-click
우클릭하면 상점	right-click for the shop
우클릭하면 열려요	opens on right-click
우클릭하면 죽은 사람의 아이템이 쏟아짐	right-click spills the dead player items
우클릭해서 고르기	right-click to pick
우클릭해서 증강 3개 중 1개	right-click to pick 1 of 3 augments
우클릭해서 증강 고르기	right-click to pick an augment
을 골랐어요	picked
이	
이 맵은 2022년에 제작했던 TINP 시리즈 (SE,KO,BO,WW,FN) 의 리마스터 작품입니다.	This map is a remaster of the TINP series (SE, KO, BO, WW, FN) made in 2022.
이 상점에는 물건이 없어요	This shop has no items
이게 바로 제대로 된 믹스 모드 아니겠어요?	Now this is what real mayhem looks like, right?
이겨야 하는 라운드	rounds to win
이겨야 하는 라운드 ▸	Rounds to win ▸
이긴 쪽에 따라 명령 실행 (/ 없이)	runs a command by the winning side (without /)
이동하지 않음	nobody moves
이런! 여기서 죽으면 제작자가 혼내요! 쓰지 마세요!!	Whoa! If you die here the creator will scold you! Do not use it!!
이름 규칙	naming rules
이미 있는 팀을 공격·수비로 쓰기	use existing teams as attack / defense
이번 게임 동안 무적	invulnerable for this game
이제 블루 팀이 공격합니다	Blue team attacks now
인원이 홀수라 직접 팀을 골라요	An odd number of players, so pick your team
일시정지	pause
자금	Money
자기장 방호복 15초	Zone Suit 15 s
자기장 방호복 30초	Zone Suit 30 s
자기장 방호복 45초	Zone Suit 45 s
자기장 방호복도 없음	no zone suits either
자기장 방호복이 없는 완전한 클래식 배틀로얄	a completely classic battle royale without zone suits
자기장 시간	Zone time
자기장 중심 = 여기	zone center = here
자기장: $(sec)초 동안 $(size)칸까지 줄어들어요	Zone: shrinks to $(size) blocks over $(sec) s
자기장을 풀었어요	Zone removed
자기장이 10분 동안 줄어 24칸이 됨	the zone shrinks to 24 blocks over 10 min
자기장이 15분 동안 줄어 24칸이 됨	the zone shrinks to 24 blocks over 15 min
자기장이 20분 동안 줄어 24칸이 됨	the zone shrinks to 24 blocks over 20 min
자기장이 25분 동안 줄어 24칸이 됨	the zone shrinks to 24 blocks over 25 min
자기장이 5분 동안 줄어 24칸이 됨	the zone shrinks to 24 blocks over 5 min
자기장이 줄어드는 시간	How long the zone shrinks
자기장이 줄어들기 시작합니다	The zone starts shrinking
자동 낙하까지 $(left)초	auto drop in $(left) s
자동 텔레포트 끔	Auto teleport off
자유 모드	Free mode
자유 모드)에 봇이 나와 싸워요. 배틀로얄은 시작할 때 한 번 참가(탈락하면 끝), 감염은 시민으로 참가하고 감염되면 좀비가 돼요.	free mode) bots come and fight. In a battle royale they join once at the start (out when eliminated); in VS Players they join as citizens and turn into zombies when infected.
잠시 기다려 주세요	please wait
잠시 뒤 다시	again shortly
재미도 두배, 효율도 두배, 응용도 두배.	Double the fun, double the power, double the tricks.
재밌게 플레이 해주시면 감사하겠습니다.	Thank you for playing, and have fun.
저장된 맵	saved maps
저항이 올라감	and resistance go up
적을 처치할 때 마다 증강 카드를 획득합니다.	You get an augment card for every kill.
전멸 승리: $(on)	Elimination win: $(on)
전술 헬멧 Lv2	Tactical Helmet Lv2
점	pts
점령 속도	capture speed
점령 속도 (1명이 0→100%까지 0.25초마다 n%)	capture speed (one player adds n% every 0.25 s up to 100%)
점령 속도: $(n)	Capture speed: $(n)
점령 후 목표 점수 도달	Capture points and reach the score goal
점령전	Conquest
점령전 끝	Conquest over
점령전 데이터팩 필요	needs the Conquest datapack
점령전 목표 점수: $(n)	Conquest score goal: $(n)
점령전 시간: $(min)분	Conquest time: $(min) min
점령전 중에는 로비로 갈 수 없어요	You cannot go to the lobby during Conquest
점령전은 TINP_Conquest 데이터팩이 있어야 해요	Conquest needs the TINP_Conquest datapack
점령지 확보시 무작위 보조 무기를 획득합니다.	Capturing a point gives a random secondary weapon.
점령지를 확보하고 목표 점수에 도달하세요.	Hold the points and reach the score goal.
점수	score
점수판	objective
점프 강화	jump boost
정한 횟수만큼 죽으면 관전으로 탈락	out to spectator after the set number of deaths
제한 없음	no limit
조건 다시 켜기	conditions back on
조작	controls
좀비 대 시민	zombies vs citizens
좀비 모습	zombie look
종류 안에서 무작위 맵 (m 중형	random map of the kind (m medium
종류를 고르세요	Pick a type
종류별 무기	weapons by type
좌표로 맵 저장	save a map by coordinates
주무기	Primary
주무기 2	Primary 2
주무기 2번	primary 2
죽는 횟수 (1–99999)	Deaths (1–99999)
죽었다 살아나면 자동으로 그 맵의 무작위 위치	respawns go to a random spot of that map automatically
죽으면 3초 뒤 무작위 위치에서 부활	respawn at a random spot 3 s after dying
죽으면 3초 뒤 부활	respawn 3 s after dying
죽으면 관전	spectate after dying
죽으면 묘비	tombstone on death
죽으면 바로 우리 팀 진영에서 부활 (키트 그대로	respawn on your side right away (kit kept
죽으면 우리 진영에서 바로 부활	respawn on your side right away
죽지 않고 연달아 목표 킬을 채운 사람이 우승	the first to reach the kill goal in a row without dying wins
죽지 않고 연속 5킬을 처음 한 사람이 @s 로 cmd 실행 (연속 킬 점수판 kd.sk)	the first to 5 kills in a row without dying runs cmd as @s (streak objective kd.sk)
준비	Prep
준비 시간: $(sec)초	Prep time: $(sec) s
중장갑 헬멧 Lv5	Heavy Helmet Lv5
중형	Medium
중형 맵을 무작위로 지어 시작 (2명 이상)	build a random medium map and start (2 or more players)
중형 맵을 무작위로 지어 시작 (kind:2 = 소형 맵)	build a random medium map and start (kind:2 = small map)
중형 맵을 짓는 중	Building a medium map
중형:	Medium:
증강	Augment
증강 + 스킬	augments + skills
증강 모드 결투전	Augment Mode Duel
증강 모드 결투전 솔로	Augment Mode Duel Solo
증강 모드 데스매치	Augment Mode Deathmatch
증강 없음	no augments
증강 없음 (TINP 시스템을 가져왔습니다.)	no augments (TINP systems imported.)
증강 카드	augment cards
증강은 게임이 끝날 때까지 유지	augments last until the game ends
증강이 있는 결투전	duels with augments
지금	now
지금 There Is No Player 맵 위로 비행선	airship over the current There Is No Player map
지금 맵 번호	current map number
지금 맵 번호:	Current map number:
지금 맵에 흩어 놓았어요	Spread over the current map
지금 맵의 무작위 스폰 지점으로 보냈어요	Sent to random spawn points of the current map
지금 맵의 스폰 지점 중 무작위로 (맵마다 지점이 다름, 모두 맵 안 바닥)	a random spawn point of the current map (points differ per map, all on the map floor)
지금 설정 보기	show the current settings
지금 시간을 채팅에 알림	announce the current time in chat
지금 위치(바라보는 방향 포함)를 구역 atk의 지점으로 추가	add your position (and facing) as a point of zone atk
""")

_add("""
지금 위치를 가운데로 반지름 60칸 맵 저장 (높이: 지금 +20칸 아래에서 찾음)	save a map centered here with radius 60 (height: searched below +20)
지금 위치에 상인	a trader at your position
지금 위치에 설치 구역 (반지름 5칸)	a bomb site at your position (radius 5)
지금 있는 봇 없애기	Remove current bots
지금 지어진 There Is No Player 맵의 스폰 지점 (맵 안 바닥에만, 여러 명이면 서로 다른 지점)	spawn points of the built There Is No Player map (map floor only, different points for several players)
지금 켜진 조건 보기	show the active conditions
지우기	delete
지점 번호를 10초 동안 보여줌	shows the point numbers for 10 s
지점 보기 (공격)	show points (attack)
지점 보기 (수비)	show points (defense)
지점 위(반경 4.5칸)에 상대보다 많이 서 있으면 점령이 진행됨	outnumber the enemy on a point (radius 4.5) to capture it
지점을 점령하면 가장 가까운 팀원에게 권총	capturing a point gives the nearest teammate a pistol
지점을 점령하면 가장 가까운 팀원에게 무작위 권총 (죽으면 사라짐)	capturing a point gives the nearest teammate a random pistol (gone on death)
지점을 점령하면 그 지점에 가장 가까운 우리 팀원이 무작위 권총을 받아요 (죽으면 사라짐)	capturing a point gives the teammate nearest to it a random pistol (gone on death)
지점을 점령하면 그 지점에 가장 가까운 우리 팀원이 무작위 권총을 받음(죽으면 사라짐)	capturing a point gives the teammate nearest to it a random pistol (gone on death)
지점을 점령했어요	captured point
지점이 중립이 됐어요	point is neutral again
직접 쓰려면 0–600	type 0–600 yourself
직접 쓰려면 1–99	type 1–99 yourself
직접 쓰려면 1–9999	type 1–9999 yourself
직접 쓰려면 1–99999	type 1–99999 yourself
직접 입력 (분)	Type it (min)
직접 입력 (승)	Type it (wins)
직접 입력 (킬)	Type it (kills)
직접 탈락	eliminate directly
진행 중인 게임을 끝내고 모두 메인 로비로 (자유 모드로 가지 않아요)	Ends the running game and sends everyone to the main lobby
짓는 중, 텔레포트 없음	building, no teleport
착지!	Landed!
참가	join
참가자 정하기(관전자 제외 모두)	set the players (everyone but spectators)
처음 10킬 한 사람이 @s 로 cmd 실행 (한 번)	the first to 10 kills runs cmd as @s (once)
처치마다 50 + 5×라운드	50 + 5 × round per kill
처치하거나 기다리면 스킬 +1	skill +1 by kills or waiting
처치하거나 기다리면 스킬 +1 (스킬마다 처치 수가 다름)	skill +1 by kills or waiting (kill count differs per skill)
처치하거나 기다리면 스킬 +1 + 처치할 때마다 증강 카드	skill +1 by kills or waiting + an augment card per kill
처치하거나 기다리면 스킬 +1) + 처치할 때마다 증강 카드	skill +1 by kills or waiting) + an augment card per kill
처치하면 자금	kills earn money
처치하면 증강 카드	kills give augment cards
처치하면 💰	kills give 💰
처치할 때마다 증강 카드 1장	an augment card for every kill
천장까지 30칸	30 blocks to the ceiling
철 검	iron sword
체력 20	20 health
체력 20칸	20 hearts of health
체력 3칸 이하면 쏘지 않음	does not shoot at 3 hearts or less
체력은 같음	same health
초 뒤 몬스터가 몰려와요	s until the monsters come
총	guns
총과 보급품만	guns and supplies only
최다 킬:	Most kills:
최대 체력 +1칸	max health +1 heart
최대 체력 +2칸	max health +2 hearts
최대 체력 +4칸	max health +4 hearts
최후의 1인이 되어 승자의 맛을 느끼세요.	Be the last one standing and taste victory.
최후의 2인이 되어 승자의 맛을 느끼세요.	Be the last two standing and taste victory.
최후의 팀이 되어 승자의 맛을 느끼세요.	Be the last team standing and taste victory.
추적 끔	trace off
추적 켬: 우클릭할 때마다 채팅에 단계가 나와요	trace on: every right-click prints the steps in chat
추적0	trace0
추적1	trace1
추적2	trace2
추적3	trace3
추적4	trace4
출발까지 1	Departing in 1
출발까지 2	Departing in 2
충격파로	or Shockwave
칼 + 권총 14종 중 하나	knife + one of 14 pistols
칼 + 세이버 P9 (기본)	knife + Saber P9 (default)
켜짐	on
코인	coins
쿨	cooldown
크기	size
클래식 배틀로얄	Classic battle royale
클레식 데스매치 입니다. 사망 후 부활시 무작위 무기를 가지고 시작합니다.	A classic deathmatch. You respawn with random weapons after dying.
클리어	clear
키트: 돌격	Kit: Assault
키트: 돌진	Kit: Rush
키트: 돌파	Kit: Breacher
키트: 저격	Kit: Sniper
키트: 지원	Kit: Support
키트: 지정사수	Kit: Marksman
키트는 TINP 메뉴에서 바꿈	change kits in the TINP menu
키트를 골라 싸움	fight with a chosen kit
킬	Kills
킬 수 (1–99999)	Kills (1–99999)
킬/데스 0으로	kills / deaths to 0
킬/데스 초기화	reset kills / deaths
킬/데스만 0으로	only kills / deaths to 0
킬·데스: 모든 조건을 껐어요	Kills and deaths: all conditions off
킬·데스: 설정을 모두 지웠어요	Kills and deaths: all settings cleared
킬·데스를 0으로 돌렸어요	Kills and deaths reset to 0
킬·목숨·인원·연속 킬·팀 킬은 1–99999, 시간은 1–86400초	kills, lives, players, streaks and team kills 1–99999, time 1–86400 s
타이머	Timer
타이머 $(name) 다시 진행	Timer $(name) resumed
타이머 $(name) 보스바 보임	Timer $(name) boss bar shown
타이머 $(name) 보스바 숨김	Timer $(name) boss bar hidden
타이머 $(name) 시작: $(sec)초	Timer $(name) started: $(sec) s
타이머 $(name) 에 $(sec)초 더함	Added $(sec) s to timer $(name)
타이머 $(name) 이름: $(text)	Timer $(name) name: $(text)
타이머 $(name) 일시정지	Timer $(name) paused
타이머 $(name) 지움	Timer $(name) deleted
타이머 시작	start a timer
타이머·스톱워치 지우기 (명령 실행 안 함)	delete a timer / stopwatch (runs no command)
탄약	ammo
탄약과 스킬 횟수 무한	unlimited ammo and skill charges
탄창	magazine
탈락	Out
탈락 조건: $(deaths)번 죽으면 탈락	Lives: out after $(deaths) deaths
태그:	Tag:
탭 목록: 킬	Tab list: kills
텔레포트 없음	no teleport
텔레포트 없음 (번호: tmap:list)	no teleport (numbers: tmap:list)
투척무기 중 무작위 1~3종류로 시작 (투척무기만은 없음)	throwables - start with 1-3 random kinds (never throwables alone)
투척물:	Throwables:
특수	Special
틱	ticks
팀 $(tdm)킬	team $(tdm) kills
팀 1 이름	Team 1 name
팀 2 이름	Team 2 name
팀 atk(공격)	team atk (attack)
팀 atk(공격, 빨강)	team atk (attack, red)
팀 고르기	Pick a team
팀 데스매치	Team Deathmatch
팀 데스매치)	team deathmatch)
팀 만들기 (공격·수비)	make teams (attack / defense)
팀 매치	Team match
팀 매치 라운드 수	team match rounds
팀 목표 킬 달성	team kill goal reached
팀 생존 조건: $(teams)팀 이하가 남으면 명령 실행	Team survival: runs the command when $(teams) or fewer teams are left
팀 승리 킬 수 :	Team kills to win :
팀 이하 남으면 끝	ends when this many teams or fewer are left
팀 전체를 구역으로	whole team to the zone
팀 킬	Team kills
팀 킬 조건: 팀 합계 $(kills)킬을 처음 채운 팀이 우승 (사이드바: kd:show_teams)	Team kills: the first team to a total of $(kills) kills wins (sidebar: kd:show_teams)
팀 합계	team total
팀 합계 50킬	team total 50 kills
팀 합계 목표 킬(기본 50)	team total kill goal (default 50)
팀 합계 목표 킬을 먼저 채우세요.	Be the first to reach the team kill goal.
팀 합계 킬	team total kills
팀 합계 킬 (1–99999)	Team total kills (1–99999)
팀 합계 킬 ▸	Team total kills ▸
팀원 처치 합계가 먼저 이만큼 되면 우승	the first team to this many kills in total wins
팀원 킬 합계가 50인 팀이 처음 나오면 그 팀원에게 kd.win 태그 + cmd 실행 (팀 킬 점수판 kd.tk)	the first team to 50 kills in total gets the kd.win tag + runs cmd (team kill objective kd.tk)
팀은 게임이 시작되기 전에만 고를 수 있어요	You can only pick a team before the game starts
팀전	Team
판매 $(sell)	Sell $(sell)
판매 불가	cannot be sold
판매:	Sell:
팔 물건이 모자라요	Not enough items to sell
팔 수 없는 물건이에요	That item cannot be sold
패시브 100종 중)	or one of 100 passives)
퍼플	Purple
퍼플 팀 승리	Purple team wins
폭발 $(fuse)초	fuse $(fuse) s
폭발: $(kill)칸 안 즉사	blast: instant kill within $(kill) blocks
폭발: 6칸 안 즉사	blast: instant kill within 6 blocks
폭발까지	until the blast
폭탄 설치 실패	Bomb plant failed
폭탄 폭발	Bomb exploded
폭탄 해체	Bomb defused
폭탄전	Breach
폭탄전 데이터팩 필요	needs the Breach datapack
폭탄전 승리	Breach win
폭파전	Breach
표적	targets
표적은 죽지 않아요	targets never die
풀기	release
플레이어 틱 실행 중	player tick running
피해량	damage
피해량이 떠올라요	damage numbers pop up
필요	needed
하나에 💰 1200	💰 1200 each
하늘 무작위 지점에서 낙하 (겉날개 활강	drop from a random point in the sky (elytra glide
한 팀만 남으면 끝	ends when one team is left
한 팀을 모두 쓰러뜨리면 라운드 승리	wipe out a team to win the round
한 팀이 모두 관전 모드면 상대 승리 (0 = 끄기)	if a whole team is spectating, the other wins (0 = off)
해체 $(defuse)초	defuse $(defuse) s
해체 시간(초)	defuse time (s)
해체 취소	defuse cancelled
해체: 수비가 폭탄 옆에서 Shift	defuse: a defender holds Shift next to the bomb
헤드샷	headshots
헬멧	helmet
협동전	Co-op
혼자 있을 때 맵(데스매치	when you are alone on a map (deathmatch
혼자일 때 봇 매치 켜기 (기본) ·	bot matches when alone on (default) ·
혼자일 때 봇 매치:	Bot matches when alone:
혼자일 때 봇: 끄기	Bots when alone: off
혼자일 때 봇: 켜기	Bots when alone: on
화살	arrows
화이트	White
화이트 팀 승리	White team wins
화폐 = 아이템	currency = item
화폐 = 점수판 shop.money (기본)	currency = objective shop.money (default)
화폐: $(item) ($(name))	Currency: $(item) ($(name))
화폐: 점수판 shop.money ($(name))	Currency: objective shop.money ($(name))
무작위 능력 모드	Random Ability Mode
무작위 능력 모드 듀오	Random Ability Mode Duo
무작위 능력 모드 솔로	Random Ability Mode Solo
무작위 능력 모드 스쿼드	Random Ability Mode Squad
황금 사과	golden apple
회복	heal
훈련장에서는 횟수 무한	unlimited charges in training
흩어져서 무기를 챙기세요 ·	spread out and grab weapons ·
🌀 슈퍼믹스 모드	🌀 Supermix Mode
🌀 믹스 모드 결투전	🌀 Mix Mode Duel
🌙 라운드	🌙 Round
🌙 라운드 $(r)/$(mr)	🌙 Round $(r)/$(mr)
🎁 시작 능력: 무작위 스킬 1개 (9번 칸)	🎁 Starting ability: one random skill (slot 9)
🎁 시작 능력: 무작위 주무기 1자루	🎁 Starting ability: one random primary weapon
🎁 시작 능력: 무작위 증강 1개	🎁 Starting ability: one random augment
🎁 시작 능력: 무작위 패시브 (100종 중 1개)	🎁 Starting ability: a random passive (1 of 100)
🎁 시작 능력: 스킬 칸 2개 (스킬 카드 우클릭 8번	🎁 Starting ability: two skill slots (skill card right-click: slot 8
🎖 결투전	🎖 Duel
🎯 하드코어 결투전	🎯 Hardcore Duel
🎯 목표 100점	🎯 Goal 100 pts
🎯 목표 200점	🎯 Goal 200 pts
🎯 목표 300점	🎯 Goal 300 pts
🎯 목표 500점	🎯 Goal 500 pts
🎯 사격장	🎯 Shooting range
🎲 나만 TINP 맵 무작위 위치	🎲 Only me to a random TINP map spot
🎲 모두 TINP 맵 무작위 위치	🎲 Everyone to random TINP map spots
🎲 모두 arena 무작위	🎲 Everyone random in arena
🎲 무작위 권총	🎲 Random pistol
🎲 무작위 스킬	🎲 Random skill
🎲 배틀로얄 무작위	🎲 Random battle royale
🎲 소형 무작위	🎲 Random small
🎲 스탠다드 결투전	🎲 Standard Duel
🎲 중형 무작위	🎲 Random medium
🏆 VS 언데드 성공	🏆 VS Undead cleared
🏆 먼저	🏆 First to
🏆 먼저 N킬 우승	🏆 First to N kills wins
🏆 먼저 N킬 우승 ▸	🏆 First to N kills wins ▸
🏠 로비로	🏠 To lobby
🏠 로비로 이동	🏠 Go to lobby
🏠 메인 로비로	🏠 Main lobby
👁 관전	👁 Spectate
👁 관전으로 들어가요	👁 You join as a spectator
👤 마지막 N명 생존 → 끝	👤 Last N players alive → end
👤 마지막 N명 생존 → 끝 ▸	👤 Last N players alive → end ▸
👥 모두 공격 스폰으로	👥 Everyone to attack spawns
👥 모두 수비 스폰으로	👥 Everyone to defense spawns
👥 인원이 홀수예요	👥 Odd number of players
👥 팀 데스매치	👥 Team Deathmatch
💀 VS 언데드 실패	💀 VS Undead failed
💣 돌파전	💣 Breach
💣 라운드 시작	💣 Round start
💣 설치 구역에서 Shift 또는 우클릭을 누르고 있으면 설치	💣 Hold Shift or right-click in a bomb site to plant
💣 설치 전	💣 Not planted
💣 설치 중	💣 Planting
💣 폭발까지	💣 Until the blast
💣 폭탄	💣 Bomb
💣 폭탄 설치됨	💣 Bomb planted
💣 폭탄이 떨어졌어요!	💣 The bomb was dropped!
💥 스킬 돌파전	💥 Skill Breach
💰 나에게 100 코인	💰 100 coins to me
💰 자금	💰 Money
💰 자금이 부족해요	💰 Not enough money
📋 지금 설정	📋 Current settings
📋 지금 설정 보기	📋 Show current settings
📋 지금 조건 보기	📋 Show conditions
📍 나만 이 맵 무작위 위치	📍 Only me to a random spot of this map
📍 모두 이 맵 무작위 위치	📍 Everyone to random spots of this map
📍 모두 흩어 놓기	📍 Spread everyone
📍 여기를 공격 스폰에 추가	📍 Add here as an attack spawn
📍 여기를 구역 A	📍 Here as site A
📍 여기를 구역 B	📍 Here as site B
📍 여기를 맵 arena 로 (60칸)	📍 Here as map arena (60 blocks)
📍 여기를 수비 스폰에 추가	📍 Add here as a defense spawn
📜 크레딧	📜 Credits
🔁 부활하면 자동 (TINP 맵)	🔁 Auto on respawn (TINP map)
🔄 공수 교대	🔄 Sides swap
🔋 탄약 가득	🔋 Full ammo
🔑 비밀번호	🔑 Password
🔑 비밀번호 입력	🔑 Enter password
🔒 관리자 메뉴	🔒 Admin menu
🔓 관리자 메뉴	🔓 Admin menu
🔥 연속 킬 우승	🔥 Kill streak wins
🔥 연속 킬 우승 ▸	🔥 Kill streak wins ▸
🔥 죽지 않고 연속	🔥 In a row without dying
🔪 근접 점령전	🔪 Melee Conquest
🔪 근접 무기만	🔪 Melee only
🔫 TINP 무기 상점 예시	🔫 TINP weapon shop example
🔫 TINP 물건 번호	🔫 TINP item numbers
🔫 고정 권총	🔫 Fixed pistol
🔫 무기	🔫 Weapons
🔫 시작 무기 설정	🔫 Starting weapon
🔴 자기장 10분	🔴 Zone 10 min
🔴 자기장 15분	🔴 Zone 15 min
🔴 자기장 20분	🔴 Zone 20 min
🔴 자기장 25분	🔴 Zone 25 min
🔴 자기장 5분	🔴 Zone 5 min
🔴 자기장 멈춤	🔴 Stop zone
🗺 맵 선택:	🗺 Map select:
🗺 배틀로얄 맵 고르기	🗺 Choose a battle royale map
🗺 소형 맵 고르기	🗺 Choose a small map
🗺 중형 맵 고르기	🗺 Choose a medium map
🙂 모두 시민	🙂 All citizens
🙂 시민 $(h)	🙂 Citizens $(h)
🙂 시민 승리	🙂 Citizens win
🚩 $(t) 팀 승리	🚩 $(t) team wins
🚩 무승부	🚩 Draw
🚩 점령 시작!	🚩 Capture!
🚩 점령전	🚩 Conquest
🛒 상점	🛒 Shop
🛒 상점 열기	🛒 Open shop
🛒 상점: 메뉴 → 게임 내 메뉴	🛒 Shop: menu → In-game
🛡 섬멸전	🛡 Annihilation
🛡 VS 언데드	🛡 VS Undead
🛡 팀전	🛡 Team
🟥 레드 팀	🟥 Red team
🟦 블루 팀	🟦 Blue team
🤖 봇	🤖 Bots
🤖 봇 설정 창	🤖 Bot settings
🤖 봇 승리	🤖 Bots win
🧟 감염됨	🧟 Infected
🧟 감염체 $(z)	🧟 Infected $(z)
🧟 감염체 승리	🧟 Infected win
🧟 부활까지	🧟 Respawn in
🧟 VS 플레이어	🧟 VS Players
🧟 특수	🧟 Special
🪂 결투전 (배틀로얄)	🪂 Duel (battle royale)
🪂 스킬 더블 결투전	🪂 Skill Double Duel
🪂 하늘에서 낙하 (TINP 맵)	🪂 Drop from the sky (TINP map)
""")


_add("""
⏱ 게임 3분	⏱ Game 3 min
⏱ 게임 5분	⏱ Game 5 min
⏱ 게임 7분	⏱ Game 7 min
⏱ 게임 10분	⏱ Game 10 min
⏱ 게임 15분	⏱ Game 15 min
⏱ 쉬는 시간 10초	⏱ Break 10 s
⏱ 쉬는 시간 15초	⏱ Break 15 s
⏱ 쉬는 시간 30초	⏱ Break 30 s
⏱ 시간 5분	⏱ Time 5 min
⏱ 시간 10분	⏱ Time 10 min
⏱ 시간 15분	⏱ Time 15 min
⏱ 시간 20분	⏱ Time 20 min
⏳ 1분 타이머	⏳ 1 min timer
⏳ 3분 타이머	⏳ 3 min timer
⏳ 5분 타이머	⏳ 5 min timer
⏳ 10분 타이머	⏳ 10 min timer
⏳ 준비 10초	⏳ Prep 10 s
⏳ 준비 20초	⏳ Prep 20 s
⏳ 준비 30초	⏳ Prep 30 s
☣ 숙주 4명당 1명	☣ 1 host per 4 players
☣ 숙주 6명당 1명	☣ 1 host per 6 players
☣ 숙주 8명당 1명	☣ 1 host per 8 players
☣ 숙주 12명당 1명	☣ 1 host per 12 players
🧟 부활 3초	🧟 Respawn 3 s
🧟 부활 5초	🧟 Respawn 5 s
🧟 부활 10초	🧟 Respawn 10 s
🧟 부활 15초	🧟 Respawn 15 s
↺ 기본값으로 (25 · 50 · 15킬 · 1승 · 10분)	↺ Defaults (25 · 50 · 15 kills · 1 win · 10 min)
투척무기	Throwables
잠시후 부활	Respawning soon
""")

# 2026-12-17 탈출 모드 as its own mode (아케이드 존), solo 결투전 warning
_add("""
30초 버티기 · 🔑 열쇠 15초	Hold 30 s · 🔑 key 15 s
30초 버티면 탈출 · 🔑 열쇠를 우클릭하면 15초 · 구역을 벗어나면 취소	Hold 30 s to escape · right-click a 🔑 key for 15 s · leaving cancels
5초 뒤 탈출 · 죽으면 취소	Escape in 5 s · dying cancels
⏱ 탈출 시간이 끝났어요 · 자기장이 모두 닫혔어요	⏱ Time is up · the zone has closed
⏱ 탈출까지 1분 남았어요 · 자기장이 다 닫히면 탈출 실패	⏱ 1 minute left to escape · when the zone closes the escape fails
▶ 그래도 결투전	▶ Battle Royale anyway
⚠ 플레이어 부족	⚠ Not enough players
⚠ 플레이어가 부족해요 · 결투전은 여러 명이 함께 하는 모드예요 · 혼자라면 🕹 아케이드 존의 🔑 탈출 모드를 해 보세요	⚠ Not enough players · Battle Royale is for several players · alone, try 🔑 Escape in the 🕹 Arcade Zone
✖ 로프 탈출 취소	✖ Rope escape stopped
✖ 탈출 취소 · 탈출 지점을 벗어났어요	✖ Escape stopped · you left the exit
➰ 로프 탈출까지	➰ Rope escape in
➰ 봇이 탈출 로프를 떨어뜨렸어요!	➰ A bot dropped an escape rope!
➰ 이미 로프로 탈출하는 중이에요	➰ Already escaping with a rope
➰ 탈출 로프	➰ Escape Rope
결투전은 여러 명이 함께 하는 모드인데, 지금 로비에 혼자 있어요.	Battle Royale is for several players, and you are alone in the lobby.
곳이 열렸어요 · 로케이터 바의 초록 점	opened · the green dots on the locator bar
남은 플레이어를 지켜봐요	Watch the remaining players
님이 ➰ 탈출 로프를 걸었어요!	tied an ➰ escape rope!
님이 탈출했어요!	escaped!
님이 🗺 지도를 펼쳤어요 · 탈출 지점이 나타났어요 (로케이터 바의 초록 점, 최대 3곳)	opened a 🗺 map · exits appeared (green dots on the locator bar, up to 3)
몰려오는 봇을 피해 자기장이 닫히기 전에 탈출하세요.	Dodge the bots and escape before the zone closes.
상자에서 지도를 찾아 탈출 지점을 여세요.	Find a map in the chests to open the exits.
열쇠 사용 · 15초 버티면 탈출!	Key used · hold 15 s to escape!
우클릭하면 어디서든 5초 뒤 탈출 · 죽으면 취소	Right-click to escape anywhere in 5 s · dying cancels
우클릭하면 자기장 안에 탈출 지점이 최대 3곳 나타나요	Right-click: up to 3 exits appear inside the zone
탈출 모드	Escape
탈출 성공	Escaped
탈출 지점	Exits
탈출 지점에서 우클릭하면 15초 만에 탈출	Right-click at an exit to escape in 15 s
혼자라면 🕹 아케이드 존의 🔑 탈출 모드를 추천해요: 상자에서 🗺 지도를 찾아 탈출 지점을 열고, 점점 몰려오는 봇을 피해 자기장이 닫히기 전에 탈출하세요. 그래도 시작하면 봇과 함께 결투전을 해요.	Alone, try 🔑 Escape in the 🕹 Arcade Zone: find a 🗺 map in the chests to open the exits, dodge the growing bot horde and escape before the zone closes. Starting anyway plays Battle Royale with bots.
혼자서도 · 여럿이서도 · 무작위 결투전 맵 · 자기장 10분 = 남은 탈출 시간 · 상자의 🗺 지도로 탈출 지점(최대 3곳)을 열고 30초 버티기 · 🔑 열쇠는 15초 · ➰ 탈출 로프는 어디서든 5초 · 봇이 점점 많아지고(최대 50) 강해져요	Solo or with others · a random Battle Royale map · 10 min zone = time left to escape · a 🗺 map from a chest opens up to 3 exits, hold 30 s there · 🔑 key 15 s · ➰ escape rope anywhere in 5 s · the bots grow in number (up to 50) and strength
🌀 탈출 지점 하나가 자기장에 삼켜졌어요 · 🗺 지도를 또 쓰면 새 탈출 지점이 나와요	🌀 The zone swallowed an exit · use another 🗺 map for a new one
🔑 탈출 모드	🔑 Escape
🔑 탈출 모드 · 상자에서 🗺 지도를 찾아 우클릭하면 자기장 안에 탈출 지점이 최대 3곳 나타나요 · 탈출 지점에서 30초 버티면 탈출 (🔑 열쇠를 우클릭하면 15초) · ➰ 탈출 로프는 어디서든 5초 · 자기장이 다 닫히면 탈출 실패	🔑 Escape · right-click a 🗺 map from a chest: up to 3 exits appear inside the zone · hold 30 s at an exit to escape (right-click a 🔑 key: 15 s) · ➰ escape rope anywhere in 5 s · when the zone closes the escape fails
🔑 탈출 모드로	🔑 Play Escape
🗺 먼저 지도를 우클릭해서 탈출 지점을 여세요	🗺 Right-click a map first to open the exits
🗺 탈출 지도	🗺 Escape Map
🗺 탈출 지점이 이미 3곳 있어요 · 자기장에 삼켜지면 다시 쓸 수 있어요	🗺 There are already 3 exits · use it again when the zone swallows one
🚪 탈출 성공!	🚪 Escaped!
🚪 탈출 지점	🚪 Exit
🚪 탈출 지점(로케이터 바의 초록 점)에서 열쇠를 우클릭하세요	🚪 Right-click the key at an exit (green dot on the locator bar)
🚪 탈출 지점이 열렸어요 · x $(x) · z $(z)	🚪 An exit opened · x $(x) · z $(z)
🤖 봇은 처음엔 적고 근접 무기만 들다가, 시간이 지날수록 많아지고(최대 50마리) 더 강한 총을 들어요	🤖 Bots start few and with melee weapons only, then grow in number (up to 50) and carry stronger guns
""")

# 2026-12-18 arcade variants 33..36 (one weapon class)
_add("""가까이 붙어서 한 방에 끝내세요.	Get close and finish it in one shot.
권총만 · 먼저	Pistols only · first to
권총잡이	Gunslinger
권총잡이:	Gunslinger:
근접 무기만 · 부활할 때마다 무작위 근접 무기 · 개인 데스매치	Melee weapons only · a random melee weapon at every respawn · free-for-all deathmatch
근접 무기만 · 부활할 때마다 무작위 근접 무기 · 개인 데스매치 · 맵: 소형 · 중형 · 대형	Melee weapons only · a random melee weapon at every respawn · free-for-all deathmatch · maps: small · medium · large
모두가 폭발물을 듭니다. 발밑을 조심하세요.	Everyone carries explosives. Watch your feet.
발사기만 · 먼저	Launchers only · first to
산탄총만 · 먼저	Shotguns only · first to
브레이커스	Breakers
브레이커스:	Breakers:
주무기 없이 권총 하나로 승부하세요.	No primary: settle it with a pistol.
총은 없습니다. 근접 무기 하나로 싸우세요.	No guns. Fight with a single melee weapon.
칼 + 권총만 · 부활할 때마다 무작위 권총 · 개인 데스매치	Knife + pistol only · a random pistol at every respawn · free-for-all deathmatch
칼 + 권총만 · 부활할 때마다 무작위 권총 · 개인 데스매치 · 맵: 소형 · 중형 · 대형	Knife + pistol only · a random pistol at every respawn · free-for-all deathmatch · maps: small · medium · large
칼 + 발사기만 · 부활할 때마다 무작위 발사기 · 개인 데스매치	Knife + launcher only · a random launcher at every respawn · free-for-all deathmatch
칼 + 발사기만 · 부활할 때마다 무작위 발사기 · 개인 데스매치 · 맵: 중형 · 대형	Knife + launcher only · a random launcher at every respawn · free-for-all deathmatch · maps: medium · large
칼 + 산탄총만 · 부활할 때마다 무작위 산탄총 · 개인 데스매치	Knife + shotgun only · a random shotgun at every respawn · free-for-all deathmatch
칼 + 산탄총만 · 부활할 때마다 무작위 산탄총 · 개인 데스매치 · 맵: 소형 · 중형	Knife + shotgun only · a random shotgun at every respawn · free-for-all deathmatch · maps: small · medium
“칼” 전	“Knife” Fight
“칼” 전:	“Knife” Fight:
폭발물 장인들	Demolition Experts
폭발물 장인들:	Demolition Experts:
🏆 권총잡이	🏆 Gunslinger
🏆 브레이커스	🏆 Breakers
🏆 “칼” 전	🏆 “Knife” Fight
🏆 폭발물 장인들	🏆 Demolition Experts
💥 브레이커스	💥 Breakers
💥 브레이커스 ▸	💥 Breakers ▸
🔪 “칼” 전	🔪 “Knife” Fight
🔪 “칼” 전 ▸	🔪 “Knife” Fight ▸
🔫 권총잡이	🔫 Gunslinger
🔫 권총잡이 ▸	🔫 Gunslinger ▸
🧨 폭발물 장인들	🧨 Demolition Experts
🧨 폭발물 장인들 ▸	🧨 Demolition Experts ▸
""")

# 2026-12-18 skill manual book title
_add("""스킬 설명서	Skill Manual
""")

# 2026-12-18 approved changes (D8: 스탠다드 결투전 removed from the help line; C3 / C4..C9 texts come with p.t)
_add("""무작위 능력 모드(시작 특수 능력) · 스킬 더블 · 증강 · 믹스 모드(증강 + 스킬)	Random Ability Mode (a special ability at the start) · double-up · augments · chaos (augments + skills)
""")

# 2026-12-24 tutorial, three courses (gen/tutorial.py registers every text it writes in tutorial.EN)
_add("""간단 · 심화 · 고급 세 코스	Three courses: basics · intermediate · advanced
""")
import tutorial as _tut
_tut.register_all()
EXACT.update(_tut.EN)

# 2026-12-24 augment weapons can be special weapons
_add("""★ 특수 무기!	★ Special weapon!
""")

# 2026-12-24 tactical medium maps (전략용 중형 맵)
_add("""🏢 전략용 중형 맵 · 여러 층	🏢 Tactical medium map · several floors
2~3층 건물 · 계단 · 사다리 · 부서지는 벽 · 공격은 바깥에서, 수비는 안에서 시작	2-3 floor buildings · stairs · ladders · breakable walls · attackers start outside, defenders inside
🗺 전략용 중형 맵 고르기	🗺 Choose a tactical medium map
전략용 중형 맵 중 하나를 무작위로 골라요	Picks one of the tactical medium maps at random
전략용 중형 맵 · 128×128 · 여러 층	Tactical medium map · 128×128 · several floors
""")
_add("""맵 번호는 1..59 · /function tmap:list	Map numbers 1..59 · /function tmap:list
전략용 중형 맵은 돌파전 · 스킬 돌파전 · 섬멸전에서만 써요	Tactical medium maps are only for Breakthrough · Skill Breakthrough · Annihilation
""")

# 2026-12-25 credits text (user)
_add("""AI를 응용하여 예전에 만들었던 배틀로얄 시리즈를 새롭게 개편 시켰습니다.	With the help of AI, the battle royale series I made years ago has been rebuilt from the ground up.
버그가 많을수도 있으나 최대한 전부 찾아서 해결하려고 노력하고 있습니다.	There may be bugs, but I am doing my best to find and fix every one of them.
오늘도 플레이 해주셔서 감사합니다.	Thank you for playing today.
""")

# 2026-12-25 new mode menu (user's names and descriptions)
_add("""100 웨이브를 버티면 종료됩니다만, 난이도가 꽤 높으니 숙련된 자에게 추천합니다.	It ends after 100 waves, but it is quite hard - recommended for experienced players.
50 웨이브를 버티면 종료됩니다. 끝까지 생존하세요.	It ends after 50 waves. Survive to the end.
← 결투 모드	← Duel modes
← 대결 모드	← Versus modes
← 팀 대결	← Team battles
← 협동 모드	← Co-op modes
■ 게임 종료	■ End the game
⚔ 대결 모드	⚔ Versus modes
✦ 스킬 일반	✦ Skill Standard
✦ 확장 결투전	✦ Extended Duel
✦ 확장 데스매치	✦ Extended Deathmatch
✦✦ 스킬 더블	✦✦ Skill Double
감염 모드입니다. 감염체는 모든 생존자를 감염시켜야 하며, 생존자는 감염체로부터 버텨야 합니다.	An infection mode. The infected must infect every survivor; the survivors must hold out against them.
게임 진행 속도가 어어엄청 빨라집니다. · 개인전	The game runs sooo much faster. · Free-for-all
결투전을 시작할 때 들고 있는 무기 (일부 게임 미적용)	The weapons you start a Duel with (not in every game)
고정된 무기로 진행하는 데스매치 입니다.	Deathmatches with fixed weapons.
공공의 적으로부터 도망치고 살아남거나 탈출하세요.	Run from the common enemy and survive - or escape.
규칙을 바꾼 데스매치	Deathmatches with changed rules
근접 무기만 허용됩니다. · 개인전	Melee weapons only. · Free-for-all
기본적인 규칙을 가진 데스매치 입니다.	Deathmatch with the basic rules.
기본적인 규칙을 가진 모드입니다.	Modes with the basic rules.
다른 플레이어와 겨루는 모드	Modes against other players
돌파전 + 직업 13종(공용 3 · 공격 전용 5 · 수비 전용 5): 직업마다 무기 · 방어구 · 직업 스킬	Breakthrough + 13 classes (3 shared · 5 attack · 5 defense): each with weapons · armor · a class skill
런처 계열의 무기만 허용됩니다. · 개인전	Launchers only. · Free-for-all
모드마다 목표(킬 · 라운드 · 점수)와 시간 제한	Goal (kills · rounds · score) and time limit per mode
모든 적을 제거하거나, 목표 지점을 폭파/보호 해야 합니다.	Eliminate every enemy, or blow up / protect the target.
모든 적을 제거하거나, 목표 지점을 폭파/보호 해야 합니다. · 팀	Eliminate every enemy, or blow up / protect the target. · Team
모든 적을 제거하면 승리합니다. · 팀	Eliminate every enemy to win. · Team
무작위 능력을 가지고 시작합니다. · 솔로	Start with a random ability. · Solo
무작위 무장을 가지고 시작합니다. · 솔로	Start with random gear. · Solo
무작위 스킬을 1개 가지고 시작합니다. · 솔로 · 듀오	Start with one random skill. · Solo · Duo
변형 규칙이 추가된 모드입니다.	Modes with changed rules.
보조 무기만 허용됩니다. · 개인전	Sidearms only. · Free-for-all
비행선에서 뛰어내려 상자에서 장비를 모으고, 줄어드는 자기장 안에서 마지막까지 살아남는 모드	Jump from the airship, loot crates and be the last one standing inside the shrinking zone
산탄총만 허용됩니다. · 개인전	Shotguns only. · Free-for-all
생존 모드입니다. 웨이브를 버티며 끝까지 팀원과 생존해야 합니다.	A survival mode. Hold out through the waves and survive to the end with your team.
스킬 · 증강이 더해진 데스매치	Deathmatches with skills · augments
스킬 슬롯이 2개로 늘어납니다. · 솔로 · 듀오	Two skill slots. · Solo · Duo
스킬 시스템이 추가된 모드입니다.	Modes with the skill system.
스킬 일반 결투전	Skill Standard Duel
스킬 일반 결투전 · 듀오	Skill Standard Duel · Duo
스킬 일반 결투전 · 스쿼드	Skill Standard Duel · Squad
스킬 일반 결투전 듀오	Skill Standard Duel Duo
스킬 일반 결투전 솔로	Skill Standard Duel Solo
시간이 지날때 마다 무기가 바뀝니다. · 개인전	Your weapon changes as time goes by. · Free-for-all
아군의 기지를 방어하고, 적군의 기지를 파괴해야 합니다. · 팀	Defend your base and destroy the enemy's. · Team
인질을 보호하거나, 목표 지점까지 호송해야 합니다. · 팀	Protect the hostage, or escort it to the target point. · Team
일반 결투전 스쿼드	Standard Duel Squad
일반적인 개인 데스매치 모드입니다.	The usual free-for-all deathmatch.
일반적인 배틀로얄 모드입니다. · 솔로 · 듀오 · 스쿼드	The usual battle royale. · Solo · Duo · Squad
일반적인 팀 데스매치 모드입니다.	The usual team deathmatch.
저격소총만 허용됩니다. · 개인전	Sniper rifles only. · Free-for-all
적 처치시 레벨이 오르며, 25레벨 달성시 승리합니다. · 개인전	Each kill levels you up; reach level 25 to win. · Free-for-all
적 처치시 증강을 얻으며, 필드에 스킬이 드롭됩니다. · 개인전	Kills give augments and skills drop on the field. · Free-for-all
적 처치시 증강을 획득합니다. · 개인전	Kills give augments. · Free-for-all
조금 더 현실적인 배틀로얄 모드입니다. 스킬 · 무기 강화 · 증강 없음, 무기 파츠는 나옴 · 솔로 · 듀오 · 스쿼드	A more realistic battle royale. No skills · upgrades · augments, weapon parts drop · Solo · Duo · Squad
조금 더 현실적인 배틀로얄 입니다. 스킬 · 무기 강화 · 증강은 없고, 무기 파츠는 나옵니다.	A more realistic battle royale. No skills, upgrades or augments; weapon parts drop.
중력이 낮아진 상태로 시작합니다. · 솔로	Start with low gravity. · Solo
증강 및 스킬 시스템이 같이 나옵니다. · 솔로 · 듀오	Augments and skills together. · Solo · Duo
증강 시스템이 추가된 모드입니다. · 솔로 · 듀오	With the augment system. · Solo · Duo
지점을 점령하는건 똑같으나, 점령에 성공할 시 총기를 줍니다. · 팀	Capture points as usual, but a capture gives you a gun. · Team
지점을 점령하여 목표 점수에 도달해야 합니다. · 팀	Capture points to reach the target score. · Team
진행 중인 게임을 끝내고 모두 메인 로비로	End the game and take everyone to the main lobby
처치해서 목표를 채우는 모드들	Modes where kills reach the goal
총과 보급품만으로 최후의 팀이 되세요.	Be the last team with only guns and supplies.
최후의 팀이 되세요.	Be the last team standing.
카테고리 → 모드 → 팀 인원 → 맵 크기 → 맵 · 모드를 고르면 맵을 새로 짓고 시작해요 (짓는 동안 로비)	Category → mode → team size → map size → map · picking a mode builds a new map and starts (lobby while it builds)
팀으로 목표를 겨루는 모드들	Team modes with an objective
필드에 스킬이 드롭되며, 스킬 슬롯이 두개로 늘어납니다. · 개인전	Skills drop on the field and you get two skill slots. · Free-for-all
필드에 스킬이 드롭됩니다. · 개인전	Skills drop on the field. · Free-for-all
하드코어 결투전 스쿼드	Hardcore Duel Squad
한 발 권총을 줍니다만, 데미지는 막대합니다. · 개인전	You get a one-round pistol - but the damage is huge. · Free-for-all
한번의 기회를 더 줍니다. · 솔로 · 듀오	Gives you one more chance. · Solo · Duo
함께 버티는 모드	Modes to survive together
혼자라면 🪂 결투 모드의 🔑 탈출 모드를 추천해요: 상자에서 🗺 지도를 찾아 탈출 지점을 열고, 점점 몰려오는 봇을 피해 자기장이 닫히기 전에 탈출하세요. 그래도 시작하면 봇과 함께 결투전을 해요.	If you are alone, try 🔑 Escape in 🪂 Duel modes: find 🗺 maps in crates to open exits and escape the bots before the zone closes. Starting anyway plays a Duel with bots.
⚠ 플레이어가 부족해요 · 결투전은 여러 명이 함께 하는 모드예요 · 혼자라면 🪂 결투 모드의 🔑 탈출 모드를 해 보세요	⚠ Not enough players · Duels are for many players · alone, try 🔑 Escape in 🪂 Duel modes
🌀 믹스 모드	🌀 Mix Mode
🌀 변형 데스매치	🌀 Variant Deathmatch
🌀 변형 결투전	🌀 Variant Duel
🏆 목표 · 시간 설정	🏆 Goals · time
👥 팀 대결	👥 Team battles
💥 원 샷, 원 킬.	💥 One Shot, One Kill.
💥 원 샷, 원 킬	💥 One Shot, One Kill
원 샷, 원 킬:	One Shot, One Kill:
원 샷, 원 킬	One Shot, One Kill
🔒 고정 데스매치	🔒 Fixed-weapon Deathmatch
🔫 결투전 시작 무기 설정	🔫 Duel starting weapons
🛡 언데드 스탠다드	🛡 Undead Standard
☠ 언데드 하드코어	☠ Undead Hardcore
🤝 협동 모드	🤝 Co-op modes
🪂 결투 모드	🪂 Duel modes
🪂 결투전	🪂 Duel
🎖 일반 결투전	🎖 Standard Duel
🎯 하드코어 결투전	🎯 Hardcore Duel
💫 투핸드 모드	💫 Two-Hand Mode
🎲 무작위 능력 모드	🎲 Random Ability Mode
⚡ 스타트업 모드	⚡ Startup Mode
🪶 스페이스 모드	🪶 Space Mode
🔪 “칼” 전	🔪 “Knife” Fight
🔫 권총잡이	🔫 Gunslinger
💥 브레이커스	💥 Breakers
🧨 폭발물 장인들	🧨 Demolition Experts
📈 스텝업	📈 Step-Up
⚡ 스피드업	⚡ Speed-Up
🎰 셔플 모드	🎰 Shuffle Mode
🧟 VS 플레이어	🧟 VS Players
🛡 VS 언데드	🛡 VS Undead
🔪 근접 점령전	🔪 Melee Conquest
✨ 증강 모드	✨ Augment Mode
🌀 슈퍼믹스 모드	🌀 Supermix Mode
⚔ 데스매치	⚔ Deathmatch
""")
_add("""결투 모드 · 대결 모드 · 협동 모드	Duel · Versus · Co-op modes
기본 모드(개인 데스매치 · 팀 데스매치 · 결투전 · 슈퍼믹스)에 규칙을 더한 모드들 · 모드 선택 → 대결 모드	Modes that add rules to the basic ones (deathmatch · team deathmatch · Duel · Supermix) · Mode select → Versus modes
모드 선택 메뉴	Mode select menu
바로 시작 (v: 25 원 샷, 원 킬 · 26 셔플 · 27 흡혈 · 29 인질전(mode:2) · 30 방어전(mode:2) · 31 스피드업 · 32 혼돈 데스매치(mode:11), kind: 2 소형 · 1 중형 · 4 대형)	Start now (v: 25 One Shot, One Kill · 26 Shuffle · 27 Vampire · 29 Hostage (mode:2) · 30 Defense (mode:2) · 31 Speed-Up · 32 Chaos Deathmatch (mode:11), kind: 2 small · 1 medium · 4 large)
스킬 칸 2개(무작위 스킬 2개로 시작) · 스킬 충전 무조건 1초 · 스킬별 요구 킬 75% 감소 · 처치할 때마다 증강 · 무작위 무기에 원 샷, 원 킬 권총도 나옴 · 개인전	Two skill slots (start with two random skills) · skills recharge in 1 s · 75% fewer kills needed per skill · an augment per kill · random weapons include the One Shot, One Kill pistol · free-for-all
""")
