"""Editions built from the same generator run (2026-12-15, user request: every edition must get exactly the same
changes). build.py writes the normal (Korean, separate packs) zips to out/, then this module derives:

  out/one/  merged edition: every datapack in one zip, no ESC "custom settings" / G-key dialog tags, and no text
            that says another datapack is needed (variant_one.ONE_TEXT); same resource pack with those texts fixed.
  out/en/   English edition: every text file through pack.english() (translation keys -> English fallbacks, the
            rest through en_text / en_strings.py); the resource pack's ko_kr.json carries English too.
            Korean left over is listed in out/en/untranslated.txt (validate.py reports it).
  out/wp/   locator-bar edition: #wpv t.sys 1 (locator bar on, conquest / bomb sites on it, players hidden) and
            the resource pack keeps the vanilla locator-bar sprites.
build.py then makes Java 26.4 copies of all of them (out/26.4/, out/26.4/one, ...).
"""
import json
import os
import re
import zipfile

MAIN_DP = "There Is No Player_datapack.zip"
RP = "There Is No Player_resourcepack.zip"
MERGED = "TINP_ONE_datapack.zip"
# 2026-12-16 (user: "변형 모드들도 별도 데이터팩으로 일단 나눠줘"): never merged; the final folders get it as its own zip
SEPARATE = ()
# 2026-12-16 (user: "변형 모드들을 기존 데이터팩에 통합시켜줘"): vx is merged again; drop the old separate copies
STALE = ("TINP_Variants_datapack.zip",)
TEXT_EXT = (".mcfunction", ".json", ".mcmeta", ".txt")
HANGUL = re.compile(r"[가-힣]")
SEG = re.compile(r"[^\"'{}\[\]\\\n\x00]*[가-힣][^\"'{}\[\]\\\n\x00]*")


def _zips(out):
    return sorted(n for n in os.listdir(out) if n.endswith(".zip"))


def _rewrite(src, dst, fn):
    """Copy zip src to dst; fn(rel, bytes) -> bytes or None (drop the file)."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            if it.filename.endswith("/"):
                continue
            data = fn(it.filename, zi.read(it.filename))
            if data is not None:
                zo.writestr(it.filename, data)


def _text(rel):
    return rel.endswith(TEXT_EXT)


# ------------------------------------------------------------------ merged edition
def make_one(out):
    from variant_one import ONE_TEXT
    from pack import SUBTITLE, VERSION
    reps = sorted(ONE_TEXT.items(), key=lambda kv: -len(kv[0]))

    def fix(data):
        s = data.decode("utf-8")
        for a, b in reps:
            s = s.replace(a, b)
        return s.encode("utf-8")

    od = os.path.join(out, "one")
    os.makedirs(od, exist_ok=True)
    singles = [n for n in _zips(out) if n.endswith("_datapack.zip") and n not in SEPARATE]
    singles.sort(key=lambda n: (n != MAIN_DP, n))
    files, tags, repl = {}, {}, set()
    for name in singles:
        with zipfile.ZipFile(os.path.join(out, name)) as z:
            for rel in z.namelist():
                if rel.endswith("/"):
                    continue
                data = z.read(rel)
                if rel == "pack.mcmeta":
                    if name == MAIN_DP:
                        files[rel] = data
                    continue
                if rel.startswith("data/minecraft/tags/dialog/"):
                    continue          # no ESC / G-key panels in the merged edition
                if rel.startswith("data/minecraft/tags/"):
                    cur = tags.setdefault(rel, [])
                    tj = json.loads(data.decode("utf-8"))
                    if tj.get("replace"):              # 2026-12-16: world preset tags replace the vanilla list
                        repl.add(rel)
                    for v in tj.get("values", []):
                        if v not in cur:
                            cur.append(v)
                    continue
                if rel in files and files[rel] != data:
                    raise SystemExit(f"merge: {rel} differs between packs ({name})")
                files[rel] = data
    for rel, vals in tags.items():
        files[rel] = json.dumps({"replace": True, "values": vals} if rel in repl else {"values": vals},
                                ensure_ascii=False, indent=1).encode("utf-8")
    m = json.loads(files["pack.mcmeta"].decode("utf-8"))
    m["pack"]["description"] = [{"text": "There Is No Player ", "color": "aqua", "bold": True},
                                {"text": f"{SUBTITLE} · v{VERSION} · 통합판 · Java 26.3", "color": "gray"}]
    files["pack.mcmeta"] = json.dumps(m, ensure_ascii=False, indent=1).encode("utf-8")
    zp = os.path.join(od, MERGED)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(files):
            z.writestr(rel, fix(files[rel]) if _text(rel) else files[rel])
    _rewrite(os.path.join(out, RP), os.path.join(od, RP), lambda rel, d: fix(d) if _text(rel) else d)
    print("edition one ->", od, len(files), "files from", len(singles), "packs")


# ------------------------------------------------------------------ English edition
def make_en(out):
    import pack
    ed = os.path.join(out, "en")
    os.makedirs(ed, exist_ok=True)
    left = {}

    def tr(name):
        def f(rel, data):
            if not _text(rel):
                return data
            s = data.decode("utf-8")
            if rel.endswith("lang/ko_kr.json") or rel.endswith("lang/en_us.json"):
                # both languages show English (values of en_us through en_text)
                return None
            s = pack.english(s)
            for seg in SEG.findall(s):
                left.setdefault(seg.strip(), f"{name}:{rel}")
            return s.encode("utf-8")
        return f

    for name in _zips(out):
        _rewrite(os.path.join(out, name), os.path.join(ed, name), tr(name))
    # resource pack lang: English in both files
    with zipfile.ZipFile(os.path.join(out, RP)) as z:
        langs = [n for n in z.namelist() if n.endswith("lang/en_us.json")]
        add = {n: z.read(n) for n in langs}
    with zipfile.ZipFile(os.path.join(ed, RP), "a", zipfile.ZIP_DEFLATED) as z:
        for n, data in add.items():
            en = {k: pack.en_text(v) for k, v in json.loads(data.decode("utf-8")).items()}
            txt = json.dumps(en, ensure_ascii=False, indent=1)
            for seg in SEG.findall(txt):
                left.setdefault(seg.strip(), f"{RP}:{n}")
            z.writestr(n, txt)
            z.writestr(n.replace("en_us.json", "ko_kr.json"), txt)
    with open(os.path.join(ed, "untranslated.txt"), "w", encoding="utf-8") as f:
        for seg, where in sorted(left.items()):
            f.write(f"{seg}\t{where}\n")
    print("edition en ->", ed, "untranslated:", len(left))


# ------------------------------------------------------------------ locator-bar edition
WP_LINE = "scoreboard players set #wpv t.sys 0"


def make_wp(out):
    wd = os.path.join(out, "wp")
    os.makedirs(wd, exist_ok=True)

    def dp(rel, data):
        if rel == "data/tinp/function/sys/load.mcfunction":
            s = data.decode("utf-8")
            assert WP_LINE in s, "wp: #wpv line missing from tinp:sys/load"
            return s.replace(WP_LINE, WP_LINE[:-1] + "1").encode("utf-8")
        return data

    def rp(rel, data):
        # keep the vanilla locator-bar sprites (the normal editions blank them)
        if rel.startswith("assets/minecraft/textures/gui/sprites/hud/locator_bar"):
            return None
        return data

    for name in _zips(out):
        _rewrite(os.path.join(out, name), os.path.join(wd, name), rp if name == RP else (dp if name == MAIN_DP else (lambda r, d: d)))
    print("edition wp ->", wd)


def make_all(out):
    """The deliverables are the final editions (out/final); the earlier separate editions (out/one, out/en,
    out/wp, out/26.4) are no longer made and are removed so nothing stale is left."""
    import shutil
    for old in ("one", "en", "wp", "26.4", "final"):
        p = os.path.join(out, old)
        if os.path.isdir(p):
            shutil.rmtree(p)
    make_final(out)


# ------------------------------------------------------------------ final editions (2026-12-15 user decision)
# "기능을 합친 최종판": the merged edition with the locator bar on, in Korean and English, for 26.3 and 26.4:
#   out/final/26.3/ko  out/final/26.3/en  out/final/26.4/ko  out/final/26.4/en
# each holding TINP_datapack.zip (every pack merged) + TINP_resourcepack.zip.
FINAL_DP = "TINP_datapack.zip"
FINAL_RP = "TINP_resourcepack.zip"
VER_FMT = {"26.3": {"dp": None, "rp": None}, "26.4": {"dp": 129, "rp": 104}}


def _merged_files(out):
    """{rel: bytes} of every datapack in out/ merged (no dialog tags, minecraft tags united)."""
    singles = [n for n in _zips(out) if n.endswith("_datapack.zip") and n not in SEPARATE]
    singles.sort(key=lambda n: (n != MAIN_DP, n))
    files, tags, repl = {}, {}, set()
    for name in singles:
        with zipfile.ZipFile(os.path.join(out, name)) as z:
            for rel in z.namelist():
                if rel.endswith("/"):
                    continue
                data = z.read(rel)
                if rel == "pack.mcmeta":
                    if name == MAIN_DP:
                        files[rel] = data
                    continue
                # no ESC / G-key panels - except the G key = the TINP menu (tinp:quick, 2026-12-15 user request)
                if rel.startswith("data/minecraft/tags/dialog/") and not rel.endswith("/quick_actions.json"):
                    continue
                if rel.startswith("data/minecraft/tags/"):
                    cur = tags.setdefault(rel, [])
                    tj = json.loads(data.decode("utf-8"))
                    if tj.get("replace"):              # 2026-12-16: world preset tags replace the vanilla list
                        repl.add(rel)
                    for v in tj.get("values", []):
                        if v not in cur:
                            cur.append(v)
                    continue
                if rel in files and files[rel] != data:
                    raise SystemExit(f"merge: {rel} differs between packs ({name})")
                files[rel] = data
    for rel, vals in tags.items():
        files[rel] = json.dumps({"replace": True, "values": vals} if rel in repl else {"values": vals},
                                ensure_ascii=False, indent=1).encode("utf-8")
    return files


def make_final(out):
    import pack
    from variant_one import ONE_TEXT
    from pack import SUBTITLE, VERSION
    reps = sorted(ONE_TEXT.items(), key=lambda kv: -len(kv[0]))
    left = {}

    def one(s):
        for a, b in reps:
            s = s.replace(a, b)
        return s

    # 2026-12-24 (user request): every in-game text editable in gen/text_override.txt (text_override.py)
    import text_override
    OV = text_override.Override(SEG)
    OV.patch_lang()
    dp = _merged_files(out)
    # locator bar on
    lf = "data/tinp/function/sys/load.mcfunction"
    s = dp[lf].decode("utf-8")
    assert WP_LINE in s
    dp[lf] = s.replace(WP_LINE, WP_LINE[:-1] + "1").encode("utf-8")
    with zipfile.ZipFile(os.path.join(out, RP)) as z:
        # 2026-12-15 user report ("레벨 바는 또 어디갔어"): the final editions show the bar again - every blank HUD
        # sprite (experience bar and locator bar, gen/rp.py HUD_BLANK) is left out, so the game's own ones are used
        rp = {n: z.read(n) for n in z.namelist() if not n.endswith("/")
              and not n.startswith(("assets/minecraft/textures/gui/sprites/hud/locator_bar",
                                    "assets/minecraft/textures/gui/sprites/hud/experience_bar"))}
    runs = [(ver, fm, lang, lang, dp) for ver, fm in VER_FMT.items() for lang in ("ko", "en")]
    for ver, fm, lang, sub, dpx in runs:
        if True:
            d = os.path.join(out, "final", ver, sub)
            os.makedirs(d, exist_ok=True)

            def conv(rel, data, kind):
                if rel == "pack.mcmeta":
                    m = json.loads(data.decode("utf-8"))
                    if fm[kind]:
                        m["pack"]["min_format"] = m["pack"]["max_format"] = fm[kind]
                    tag = "통합 · 로케이터 바" if lang == "ko" else "All-in-one · locator bar"
                    m["pack"]["description"] = [{"text": "There Is No Player ", "color": "aqua", "bold": True},
                                                {"text": f"{SUBTITLE} · v{VERSION} · {tag} · Java {ver}", "color": "gray"}]
                    return json.dumps(m, ensure_ascii=False, indent=1).encode("utf-8")
                if not _text(rel):
                    return data
                t = one(data.decode("utf-8"))
                if lang == "ko":
                    if ver == "26.3":
                        OV.collect(rel, t)
                    t = OV.apply_ko(rel, t)
                else:
                    t = OV.apply_en_pre(rel, t)
                if lang == "en":
                    if rel.endswith("lang/ko_kr.json"):
                        return None          # written below from en_us
                    if rel.endswith("lang/en_us.json"):
                        t = json.dumps(OV.en_us({k: pack.en_text(one(v)) for k, v in json.loads(t).items()}), ensure_ascii=False, indent=1)
                    else:
                        t = pack.english(t)
                    for seg in SEG.findall(t):
                        left.setdefault(seg.strip(), rel)
                return t.encode("utf-8")

            with zipfile.ZipFile(os.path.join(d, FINAL_DP), "w", zipfile.ZIP_DEFLATED) as z:
                for rel in sorted(dpx):
                    v = conv(rel, dpx[rel], "dp")
                    if v is not None:
                        z.writestr(rel, v)
            with zipfile.ZipFile(os.path.join(d, FINAL_RP), "w", zipfile.ZIP_DEFLATED) as z:
                for rel in sorted(rp):
                    v = conv(rel, rp[rel], "rp")
                    if v is not None:
                        z.writestr(rel, v)
                        if lang == "en" and rel.endswith("lang/en_us.json"):
                            z.writestr(rel.replace("en_us.json", "ko_kr.json"), v)
            # 2026-12-16: a ready new world (adventure · normal · cheats on · void superflat), world_template.py
            import world_template
            with open(os.path.join(d, FINAL_DP), "rb") as f:
                world_template.write_zip(os.path.join(d, "TINP_world.zip"),
                                         "TINP_World", FINAL_DP, f.read())
            for st in STALE:
                if os.path.exists(os.path.join(d, st)):
                    os.remove(os.path.join(d, st))
            # separate packs (not merged): same text conversion, own pack.mcmeta description
            for sep in SEPARATE:
                with zipfile.ZipFile(os.path.join(out, sep)) as zi, zipfile.ZipFile(os.path.join(d, sep), "w", zipfile.ZIP_DEFLATED) as zo:
                    for rel in sorted(n for n in zi.namelist() if not n.endswith("/")):
                        if rel.startswith("data/minecraft/tags/dialog/"):
                            continue          # no ESC panel in the final editions (as the merged pack)
                        data = zi.read(rel)
                        if rel == "pack.mcmeta":
                            m = json.loads(data.decode("utf-8"))
                            if fm["dp"]:
                                m["pack"]["min_format"] = m["pack"]["max_format"] = fm["dp"]
                            v = json.dumps(m, ensure_ascii=False, indent=1).replace("Java 26.3", "Java " + ver)
                            v = (pack.english(v) if lang == "en" else v).encode("utf-8")
                        else:
                            v = conv(rel, data, "dp")
                        if v is not None:
                            zo.writestr(rel, v)
    with open(os.path.join(out, "final", "untranslated.txt"), "w", encoding="utf-8") as f:
        for seg, where in sorted(left.items()):
            f.write(f"{seg}\t{where}\n")
    print("final editions ->", os.path.join(out, "final"), "(26.3 / 26.4 · ko / en) untranslated:", len(left))
    n, secs, stale = OV.merge()
    print(f"text_override.txt: {n} lines" + (f", {secs} sections" if secs else "") + f", {len(OV.ko)} changed (ko), {len(OV.en)} with English, {len(stale)} stale")
