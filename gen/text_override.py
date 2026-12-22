"""Every in-game text in one editable file (2026-12-24 user request "게임 내 모든 문구 파일").

gen/text_override.txt: one line per Korean text segment the final build writes
    원래 문구 | 새 문구 | English (optional)
The final editions (variants.make_final) pass every text file through apply_ko / apply_en:
- Korean edition: a segment equal to an original whose 새 문구 differs is replaced (fallbacks, plain text, lang values).
- English edition: only lines with the English column filled change anything (that English is used for the segment,
  for every translation key whose Korean is the original, and in en_us.json); otherwise the normal translation of the
  original stays.
A segment is a run of text with Hangul between quotes / braces / brackets / backslashes (the same scanner as the
English pass, variants.SEG), so a sentence built from macro parts shows as its pieces.
After the build, merge() rewrites the file: the user's lines stay, new segments go under "새로 생긴 문구", changed lines
whose original is gone are printed as warnings. gen/weapon_text.txt is read first (weapon names / descriptions);
a changed line here wins over it in the final editions.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "text_override.txt")
FORBID = re.compile(r"[\"']|\\(?!n)")   # quotes, and a backslash that is not the \n line break
NEW_HEAD = "새로 생긴 문구"

GUIDE = """# ==================================================================================================
#  There Is No Player — 게임 안의 모든 문구 (한국어)
#
#  한 줄 = 문구 하나:   원래 문구 | 새 문구 | English(비워 둬도 됨)
#  · "새 문구" 칸만 고치세요. 처음에는 원래 문구와 같습니다(같으면 아무것도 바뀌지 않음).
#  · English 칸을 채우면 영어판에서 그 문구가 이 영어로 바뀝니다. 비워 두면 원래 번역 그대로입니다.
#  · 새 문구와 English에는  |  "  '  \\  를 쓰면 안 됩니다(빌드가 줄 번호와 함께 멈춥니다).
#    단 \\n (역슬래시+n) 은 쓸 수 있고, 줄바꿈이 되는 곳(채팅·설명·툴팁)에서 줄바꿈이 됩니다.
#  · 같은 문구가 여러 곳에 쓰이면 모두 함께 바뀝니다. 문장이 여러 조각으로 나뉘어 나오는 것은 조각마다 고칩니다.
#  · 원래 문구 칸은 고치지 마세요(그 문구를 찾는 열쇠입니다). 줄을 지워도 됩니다(지우면 원래대로).
#  · 무기 이름·설명은 gen/weapon_text.txt 가 먼저 적용되고, 여기서 바꾼 줄이 있으면 여기가 이깁니다.
#  · 고친 뒤:  python gen/build.py  (최종판 out/final/... 에 반영). 새로 생긴 문구는 맨 아래 "새로 생긴 문구"에 자동으로 붙습니다.
# ==================================================================================================
"""

# section of a text by where it was found (first match wins); lang keys by prefix
SECTIONS = [
    ("메뉴 · 설정 · 대화상자", lambda r, k: "/dialog/" in r or r.startswith(("data/tinp/function/menu/", "data/tinp/function/buy/", "data/tinp/function/kit/")) or k.startswith(("tinp.ui.", "tinp.kit"))),
    ("무기 · 부착물 · 퍼크 · 무기고", lambda r, k: r.startswith(("data/tinp/function/att/", "data/tinp/function/arm/", "data/tinp/function/give/", "data/tinp/function/gun/", "data/tinp/function/up/")) or k.startswith(("tinp.w.", "tinp.wd.", "tinp.att.", "tinp.arm.", "tinp.cls.", "tinp.lore.", "tinp.tool.", "tinp.up"))),
    ("스킬", lambda r, k: r.startswith("data/tinp/function/skill/") or k.startswith(("tinp.sk", "tinp.skd"))),
    ("증강 · 패시브", lambda r, k: r.startswith("data/tinp/function/aug/") or k.startswith(("tinp.aug", "tinp.ag"))),
    ("결투전 (배틀로얄) · 보급품 · 자기장", lambda r, k: r.startswith(("data/tinp/function/br/", "data/tinp/function/ship/", "data/tinp/function/sup/", "data/zone/")) or k.startswith(("tinp.br", "tinp.sup", "tinp.zone"))),
    ("맵 · 기믹", lambda r, k: r.startswith(("data/tinp/function/map/", "data/tinp/function/ev/", "data/tinp/function/gim/", "data/tinp/function/arena/", "data/tmap/")) or k.startswith(("tinp.map", "tinp.ev", "tinp.gim"))),
    ("로비 · 사격장 · 튜토리얼 · 크레딧", lambda r, k: r.startswith(("data/tinp/function/range/",)) or any(x in r for x in ("mode/function/sys/lb", "mode/function/sys/lobby", "mode/function/sys/range", "mode/function/sys/tut", "mode/function/sys/credits", "mode/function/range", "mode/function/tutorial", "mode/function/credits"))),
    ("모드 (모드 선택 · 결투전 규칙 · 승리 조건)", lambda r, k: r.startswith("data/mode/")),
    ("아케이드 · 감염 · 점령전 · VS 언데드 · 돌파전", lambda r, k: r.startswith(("data/vx/", "data/inf/", "data/cq/", "data/df/", "data/bomb/"))),
    ("봇", lambda r, k: r.startswith("data/bot/")),
    ("유틸리티 (타이머 · 킬데스 · 상점 · 무작위 이동)", lambda r, k: r.startswith(("data/timer/", "data/kd/", "data/shop/", "data/rtp/"))),
    ("메시지 · HUD · 기타 (TINP)", lambda r, k: True),
]


def _section(rel, key):
    for name, f in SECTIONS:
        if f(rel, key):
            return name
    return SECTIONS[-1][0]


# a text found in several places goes to the most specific feature (the menus list skills, weapons, maps ...)
PRIORITY = [n for n, _ in SECTIONS if not n.startswith("메뉴")] + [n for n, _ in SECTIONS if n.startswith("메뉴")]
PRIORITY.remove(SECTIONS[-1][0])
PRIORITY.append(SECTIONS[-1][0])


def _best(occ):
    secs = {_section(r, k) for r, k in occ}
    return min(secs, key=PRIORITY.index)


def load(path=PATH):
    """{original: (new, english)} of every line; raises on a malformed line or a forbidden character"""
    out = {}
    if not os.path.exists(path):
        return out
    for n, ln in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        parts = [x.strip() for x in ln.split("|")]
        if len(parts) not in (2, 3):
            raise ValueError(f"text_override.txt line {n}: needs 원래 | 새 | English(optional): {ln!r}")
        orig, new = parts[0], parts[1]
        en = parts[2] if len(parts) == 3 else ""
        for v in (new, en):
            if FORBID.search(v):
                raise ValueError(f"text_override.txt line {n}: \" ' \\ can't be used (only \\n): {v!r}")
        if not new:
            raise ValueError(f"text_override.txt line {n}: 새 문구 is empty")
        out[orig] = (new, en)
    return out


class Override:
    def __init__(self, seg_re):
        self.seg = seg_re
        self.rows = load()
        self.ko = {o: n for o, (n, e) in self.rows.items() if n != o}
        self.en = {o: e for o, (n, e) in self.rows.items() if e}
        self.seen = {}            # original segment -> (rel, lang key or "")

    def _sub(self, text, table):
        if not table:
            return text

        def rep(m):
            s = m.group(0)
            k = s.strip()
            return s.replace(k, table[k]) if k in table else s
        return self.seg.sub(rep, text)

    def collect(self, rel, text):
        """remember every Korean segment of the Korean final edition (where it was first seen)"""
        lang = rel.endswith("lang/ko_kr.json")
        for ln in text.split("\n"):
            if rel.endswith(".mcfunction") and ln.lstrip().startswith("#"):
                continue
            key = ""
            if lang:
                m = re.match(r'\s*"([^"]+)"\s*:', ln)
                key = m.group(1) if m else ""
            for m in self.seg.finditer(ln):
                k = m.group(0).strip()
                if k and "|" not in k:
                    occ = self.seen.setdefault(k, [])
                    if len(occ) < 8 and (rel, key) not in occ:
                        occ.append((rel, key))

    def apply_ko(self, rel, text):
        return self._sub(text, self.ko)

    def patch_lang(self):
        """English column: every translation key whose Korean is an overridden original gets that English"""
        import pack
        if not self.en:
            return
        for k, (ko, en) in list(pack.LANG.items()):
            if ko.strip() in self.en:
                pack.LANG[k] = (ko, self.en[ko.strip()])

    def apply_en_pre(self, rel, text):
        return self._sub(text, self.en)

    def en_us(self, d):
        import pack
        for k in d:
            v = pack.LANG.get(k)
            if v and v[0].strip() in self.en:
                d[k] = self.en[v[0].strip()]
        return d

    def merge(self, path=PATH):
        """rewrite the file: the user's lines kept in place, new segments appended under NEW_HEAD; warnings for
        changed lines whose original is no longer in the build"""
        stale = [o for o, (n, e) in self.rows.items() if (n != o or e) and o not in self.seen]
        for o in stale:
            print("  [text_override] warning: changed line not in the build any more:", o)
        if not os.path.exists(path):
            groups = {}
            for k, occ in self.seen.items():
                groups.setdefault(_best(occ), []).append(k)
            lines = [GUIDE]
            for name, _ in SECTIONS:
                if name not in groups:
                    continue
                lines.append(f"\n# ---------------------------------------------------------------- {name} ({len(groups[name])})")
                lines += [f"{k} | {k} |" for k in sorted(groups[name])]
            open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
            return len(self.seen), len(groups), stale
        new = sorted(k for k in self.seen if k not in self.rows)
        if new:
            body = open(path, encoding="utf-8").read().rstrip("\n")
            if f"# ---------------------------------------------------------------- {NEW_HEAD}" not in body:
                body += f"\n\n# ---------------------------------------------------------------- {NEW_HEAD}"
            body += "\n" + "\n".join(f"{k} | {k} |" for k in new)
            open(path, "w", encoding="utf-8", newline="\n").write(body + "\n")
            print(f"  [text_override] {len(new)} new texts added under '{NEW_HEAD}'")
        return len(self.rows) + len(new), None, stale
