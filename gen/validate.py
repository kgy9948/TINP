"""Static checks for the generated packs (no game available here)."""
import json, os, re, sys, gzip, glob, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
DP = os.path.join(OUT, "datapack")
RP = os.path.join(OUT, "resourcepack")
REF_ZIP = os.path.join(os.path.dirname(__file__), "..", "reference", "IRONSIGHT_datapack.zip")  # original 26.3 pack = grammar reference
errs = collections.defaultdict(list)


# 2026-12-22: 200k loose files opened one by one took ~25 minutes; the zips the build made from exactly these files are
# read instead (same relative paths). A file that is not in its zip is opened from the disk as before.
import io as _io
import zipfile as _zfq
_ZIPS = {}
for _root, _zn in ((DP, "There Is No Player_datapack.zip"), (RP, "There Is No Player_resourcepack.zip")):
    _zp = os.path.join(OUT, _zn)
    if os.path.exists(_zp):
        _z0 = _zfq.ZipFile(_zp)
        _ZIPS[os.path.normcase(os.path.abspath(_root))] = (_z0, set(_z0.namelist()))
_open = open


def open(p, mode="r", *a, **k):                    # noqa: A001
    if isinstance(p, str) and "w" not in mode and "a" not in mode:
        q = os.path.abspath(p)
        for r, (z, names) in _ZIPS.items():
            if os.path.normcase(q).startswith(r + os.sep):
                rel = q[len(r) + 1:].replace(os.sep, "/")
                if rel in names:
                    b = z.read(rel)
                    if "b" in mode:
                        return _io.BytesIO(b)
                    return _io.StringIO(b.decode(k.get("encoding") or "utf-8").replace("\r\n", "\n"))
    return _open(p, mode, *a, **k)


def E(kind, msg):
    errs[kind].append(msg)


# ---------- json
for root in (DP, RP):
    for p in glob.glob(root + "/**/*.json", recursive=True) + glob.glob(root + "/*.mcmeta"):
        try:
            json.load(open(p, encoding="utf-8"))
        except Exception as e:
            E("json", f"{p}: {e}")

# ---------- functions
funcs = {}
for p in glob.glob(DP + "/data/*/function/**/*.mcfunction", recursive=True):
    rel = os.path.relpath(p, DP + "/data")
    ns, _, rest = rel.split(os.sep, 2)
    name = f"{ns}:{rest[:-11].replace(os.sep, '/')}"
    funcs[name] = open(p, encoding="utf-8").read().splitlines()
macro_params = {}
for n, lines in funcs.items():
    ps = set()
    for ln in lines:
        if ln.startswith("$"):
            ps |= set(re.findall(r"\$\(([a-zA-Z0-9_]+)\)", ln))
            if "$(" not in ln:
                E("macro", f"{n}: macro line without variable: {ln[:80]}")
        elif "$(" in ln:
            E("macro", f"{n}: variable in non-macro line: {ln[:80]}")
    if ps:
        macro_params[n] = ps

# objectives
objs = set()
for ln in funcs.get("tinp:sys/load", []):
    m = re.match(r"scoreboard objectives add (\S+) ", ln) or re.match(r'function \w+:sys/obj_add \{n:"([^"]+)"', ln)
    if m:
        objs.add(m.group(1))

# reference command roots from the original pack
ref_roots = collections.Counter()
if os.path.exists(REF_ZIP):
    import zipfile
    with zipfile.ZipFile(REF_ZIP) as z:
        for name in z.namelist():
            if name.endswith(".mcfunction"):
                for ln in z.read(name).decode("utf-8", "replace").splitlines():
                    ln = ln.strip().lstrip("$")
                    if ln and not ln.startswith("#"):
                        ref_roots[ln.split()[0]] += 1
else:
    print("note: reference/IRONSIGHT_datapack.zip not found - command-root check skipped")
ALLOWED_EXTRA = {"spreadplayers", "fillbiome", "place", "rotate", "weather", "time", "spawnpoint", "setworldspawn", "forceload",
                 "schedule", "posteffect", "dialog", "attribute", "damage", "random", "return", "worldborder",
                 "waypoint",  # waypoint: locator-bar edition, checked on the 26.3 dedicated server
                 "defaultgamemode"}  # tinp:sys/world_setup (2026-12-16), checked on the 26.3 dedicated server
EXEC_KW = {"as", "at", "if", "unless", "positioned", "rotated", "facing", "anchored", "align", "in", "store", "run",
           "summon", "on"}

WEAPON_KEYS = {"id", "key", "auto", "mag", "res", "rl", "cd", "dmg", "head", "steps", "sp", "spa", "pel", "pc", "fx",
               "scope", "kick", "bn", "spin", "spd", "grav", "rad", "slot", "price", "rew", "tr", "melee", "proj", "flame",
               "ci", "pit"}


def _top_keys(snbt):
    """Top-level keys of the compound after 'set value'."""
    body = snbt.split("set value", 1)[1].strip()
    keys, depth, tok, quote = set(), 0, "", None
    for ch in body:
        if quote:
            quote = None if ch == quote else quote
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "{[":
            depth += 1
            tok = ""
        elif ch in "}]":
            depth -= 1
        elif ch == ":" and depth == 1:
            keys.add(tok.strip(" ,"))
            tok = ""
        elif ch == ",":
            tok = ""
        else:
            tok += ch
    return keys


# keys every map's data function provides (medium, quick and battle royale maps differ)
_map_dir = os.path.join(DP, "data", "tinp", "function", "map")
_sets = [_top_keys(open(os.path.join(_map_dir, d, "data.mcfunction"), encoding="utf-8").read())
         for d in os.listdir(_map_dir) if os.path.isfile(os.path.join(_map_dir, d, "data.mcfunction"))]
MAP_KEYS = set.intersection(*_sets) if _sets else set()

call_re = re.compile(r"(?:^|\s)function\s+([a-z0-9_]+:[a-z0-9_/$()]+)(.*)$")
sched_re = re.compile(r"schedule function ([a-z0-9_]+:[a-z0-9_/]+)")


def check_cmd(n, ln):
    s = ln.lstrip("$")
    root = s.split()[0]
    if ref_roots and root not in ref_roots and root not in ALLOWED_EXTRA:
        E("root", f"{n}: unknown command root '{root}'")
    # balanced brackets
    for a, b in ("[]", "{}", "()"):
        if s.count(a) != s.count(b):
            E("brackets", f"{n}: unbalanced {a}{b}: {s[:100]}")
    if s.count('"') % 2:
        E("quotes", f"{n}: odd quotes: {s[:100]}")
    # objectives referenced
    for o in re.findall(r"\b(t\.[a-z0-9]+)\b", s):
        if o not in objs and not o.startswith(("t.c4", "t.zonem", "t.znew", "t.in", "t.dead", "t.armed", "t.tgt")):
            pass
    for m in re.finditer(r"scoreboard players (?:set|add|remove|reset|get|operation|enable) (\S+) (t\.[a-z0-9]+)(?![a-z0-9$])", s):
        if m.group(2) not in objs and "$(" not in m.group(2):
            E("objective", f"{n}: unknown objective {m.group(2)}")
    # add / remove only take 0 or more (26.3: "Integer must not be less than 0")
    if re.search(r"scoreboard players (?:add|remove) \S+ \S+ -\d", s):
        E("objective", f"{n}: negative scoreboard add/remove: {s[:100]}")
    for m in re.finditer(r"(?:if|unless) score (\S+) (t\.[a-z0-9]+)(?![a-z0-9$])", s):
        if m.group(2) not in objs:
            E("objective", f"{n}: unknown objective {m.group(2)}")
    for m in re.finditer(r"scores=\{([^}]*)\}", s):
        for kv in m.group(1).split(","):
            o = kv.split("=")[0]
            if o not in objs:
                E("objective", f"{n}: unknown objective in selector {o}")
    # execute chain keywords
    if root == "execute":
        toks = s.split()
        if "run" not in toks and not any(t in ("if", "unless") for t in toks[1:2]):
            pass


for n, lines in funcs.items():
    for ln in lines:
        if not ln.strip() or ln.startswith("#"):
            continue
        check_cmd(n, ln)
        for m in sched_re.finditer(ln):
            if m.group(1) not in funcs:
                E("ref", f"{n}: schedule missing {m.group(1)}")
        m = call_re.search(ln.lstrip("$"))
        if not m:
            continue
        target, rest = m.group(1), m.group(2).strip()
        if "$(" in target:
            # dynamic name: check that some function matches the pattern
            pat = "^" + re.sub(r"\\\$\\\([a-z0-9_]+\\\)", "[a-z0-9_]+", re.escape(target)) + "$"
            if not any(re.match(pat, f) for f in funcs):
                E("ref", f"{n}: no function matches {target}")
            continue
        if target not in funcs:
            E("ref", f"{n}: missing function {target}")
            continue
        has_args = rest.startswith("{") or rest.startswith("with ")
        if target in macro_params and not has_args:
            E("macrocall", f"{n}: calls macro {target} without arguments")
        if target not in macro_params and has_args:
            E("macrocall", f"{n}: passes arguments to non-macro {target}")
        if rest.startswith("{") and target in macro_params:
            keys = set(re.findall(r"([a-zA-Z0-9_]+):", rest.split("}")[0]))
            miss = macro_params[target] - keys
            if miss:
                E("macroargs", f"{n}: {target} missing args {miss}")
        if rest.startswith("with storage tinp:tmp cur") or rest.startswith("with storage tinp:tmp hw") \
                or rest.startswith("with storage tinp:tmp bwk"):
            miss = macro_params.get(target, set()) - WEAPON_KEYS
            if miss:
                E("macroargs", f"{n}: {target} needs {miss} not in weapon db")
        if rest.startswith("with storage tinp:map cur"):
            miss = macro_params.get(target, set()) - MAP_KEYS
            if miss:
                E("macroargs", f"{n}: {target} needs {miss} not in map data")

# function tags
for p in glob.glob(DP + "/data/*/tags/function/*.json"):
    for v in json.load(open(p))["values"]:
        if v not in funcs:
            E("ref", f"tag {p}: missing {v}")
# advancement reward
for p in glob.glob(DP + "/data/*/advancement/*.json"):
    f = json.load(open(p)).get("rewards", {}).get("function")
    if f and f not in funcs:
        E("ref", f"adv {p}: missing {f}")
# dialog tags
for p in glob.glob(DP + "/data/minecraft/tags/dialog/*.json"):
    for v in json.load(open(p))["values"]:
        ns, nm = v.split(":")
        if not os.path.exists(f"{DP}/data/{ns}/dialog/{nm}.json"):
            E("ref", f"dialog {v} missing")

# 26.3 data formats (each of these made the game refuse the pack: "Failed to validate datapack")
def walk(o, path, fn):
    if isinstance(o, dict):
        fn(o, path)
        for k, v in o.items():
            walk(v, f"{path}.{k}", fn)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, f"{path}[{i}]", fn)


def old_keys(o, path):
    # loot conditions / item functions are keyed by "type" in 26.3 (old: "condition": "minecraft:..", "function": "minecraft:..")
    for k in ("condition", "function"):
        if isinstance(o.get(k), str) and o[k].startswith("minecraft:"):
            E("format", f"{path}: '{k}' must be 'type' in 26.3")


for p in glob.glob(DP + "/data/*/*/**/*.json", recursive=True):
    rel = os.path.relpath(p, DP).replace(os.sep, "/")
    if "/tags/" in rel or "/dialog/" in rel:
        continue
    walk(json.load(open(p, encoding="utf-8")), rel, old_keys)
# advancements: the reference pack only uses condition-free triggers; 26.3 rejected our entity condition
for p in glob.glob(DP + "/data/*/advancement/**/*.json", recursive=True):
    for k, c in json.load(open(p, encoding="utf-8")).get("criteria", {}).items():
        if c.get("conditions"):
            E("format", f"{os.path.basename(p)}: criterion '{k}' has conditions (not used in the 26.3 reference)")
# block ids / tags that no longer exist in 26.3
RENAMED = {"minecraft:chain": "minecraft:iron_chain", "#minecraft:carpets": "#minecraft:wool_carpets",
           "minecraft:grass": "minecraft:short_grass"}
for p in glob.glob(DP + "/data/*/tags/block/*.json"):
    for v in json.load(open(p, encoding="utf-8"))["values"]:
        if v in RENAMED:
            E("format", f"block tag {os.path.basename(p)}: {v} -> {RENAMED[v]}")
# model elements must stay inside -16..32
for p in glob.glob(RP + "/assets/*/models/**/*.json", recursive=True):
    for el in json.load(open(p, encoding="utf-8")).get("elements", []):
        if any(v < -16 or v > 32 for v in el["from"] + el["to"]):
            E("rp", f"{p}: element outside -16..32 {el['from']} {el['to']}")
            break
        r = el.get("rotation")
        if r is not None and ("origin" not in r or not (("axis" in r and "angle" in r and r["axis"] in "xyz")
                                                        or (set(r) - {"origin", "rescale"} <= {"x", "y", "z"}))):
            E("rp", f"{p}: bad element rotation {r}")
            break

# structures referenced by place template
structs = {os.path.relpath(p, DP + "/data").replace(os.sep, "/") for p in glob.glob(DP + "/data/*/structure/**/*.nbt", recursive=True)}
for n, lines in funcs.items():
    for ln in lines:
        m = re.search(r"place template ([a-z0-9_]+):(\S+)", ln)
        if m and f"{m.group(1)}/structure/{m.group(2)}.nbt" not in structs:
            E("ref", f"{n}: missing structure {m.group(1)}:{m.group(2)}")
for p in list(glob.glob(DP + "/data/*/structure/**/*.nbt", recursive=True))[:5]:
    gzip.decompress(open(p, "rb").read())

# translation keys used in the datapack exist in the resource pack lang
lang = json.load(open(RP + "/assets/tinp/lang/ko_kr.json", encoding="utf-8"))
used = set()
for n, lines in funcs.items():
    for ln in lines:
        used |= set(re.findall(r'"translate":"(tinp\.[a-z0-9_.]+)"', ln))
        used |= set(k for k in re.findall(r'translate:"(tinp\.[a-z0-9_.]+)"', ln))
for p in glob.glob(DP + "/data/**/*.json", recursive=True):
    used |= set(re.findall(r'"translate": "(tinp\.[a-z0-9_.]+)"', open(p, encoding="utf-8").read()))
for k in sorted(used):
    if k not in lang and "$(" not in k:
        E("lang", f"missing translation {k}")

# resource pack references
models = {os.path.relpath(p, RP + "/assets").replace(os.sep, "/") for p in glob.glob(RP + "/assets/*/models/**/*.json", recursive=True)}
# 2026-12-17 (reload animation): weapon item definitions are select (display_context) -> range_dispatch (damage)
# trees; every model they name must exist and only known property / context names are used
_ITEM_PROPS = {"minecraft:display_context", "minecraft:damage", "minecraft:custom_model_data"}  # cmd: skill weapon F frames
_ITEM_TOP = {"model", "hand_animation_on_swap"}   # client item fields (26.3 ClientItem$Properties)
_CTX = {"none", "thirdperson_lefthand", "thirdperson_righthand", "firstperson_lefthand", "firstperson_righthand",
        "head", "gui", "ground", "fixed", "on_shelf"}


def _item_models(node, p):
    t = node.get("type")
    if t == "minecraft:model":
        yield node["model"]
    elif t == "minecraft:select":
        if node.get("property") not in _ITEM_PROPS:
            E("rp", f"{p}: select property {node.get('property')}")
        for c in node["cases"]:
            for v in (c["when"] if isinstance(c["when"], list) else [c["when"]]):
                if node.get("property") == "minecraft:display_context" and v not in _CTX:
                    E("rp", f"{p}: display context {v}")
            yield from _item_models(c["model"], p)
        if "fallback" in node:
            yield from _item_models(node["fallback"], p)
    elif t == "minecraft:range_dispatch":
        if node.get("property") not in _ITEM_PROPS:
            E("rp", f"{p}: range_dispatch property {node.get('property')}")
        th = [e["threshold"] for e in node["entries"]]
        if th != sorted(th) or len(set(th)) != len(th):
            E("rp", f"{p}: range_dispatch thresholds {th}")
        for e in node["entries"]:
            yield from _item_models(e["model"], p)
        if "fallback" in node:
            yield from _item_models(node["fallback"], p)
    elif t == "minecraft:composite":            # 2026-12-24 (attachments): body + one part per slot (26.3 ItemModels)
        if not node.get("models"):
            E("rp", f"{p}: empty composite")
        for m in node.get("models", []):
            yield from _item_models(m, p)
    elif t == "minecraft:empty":                # a slot option with no part
        return
    else:
        E("rp", f"{p}: item model type {t}")


for p in glob.glob(RP + "/assets/*/items/**/*.json", recursive=True):
    _d = json.load(open(p))
    if set(_d) - _ITEM_TOP:
        E("rp", f"{p}: unknown item fields {set(_d) - _ITEM_TOP}")
    for m in _item_models(_d["model"], p):
        ns, path = m.split(":")
        if f"{ns}/models/{path}.json" not in models:
            E("rp", f"{p}: model {m} missing")
# 2026-12-24: resource ids are lowercase - a function file named bomb:sys/sfx_A can't be loaded, and a macro line that
# names it makes the whole calling function fail (seen in a server test)
for _p in glob.glob(OUT + "/extra/*/data/*/function/**/*.mcfunction", recursive=True) + glob.glob(OUT + "/datapack/data/*/function/**/*.mcfunction", recursive=True):
    _rel = _p.replace(os.sep, "/").split("/function/", 1)[1]
    if re.search(r"[^a-z0-9_./-]", _rel):
        E("dp", f"{_p}: function name must be lowercase a-z 0-9 _ . / -")
# 2026-12-24: every attachment item id must reach att/item_use on right-click (gun/tick once said 350..365 while the
# items went to 391: 26 items, every perk among them, did nothing)
import attach as _att
_tick = open(DP + "/data/tinp/function/gun/tick.mcfunction", encoding="utf-8").read()
_cov = set()
for _a, _b in re.findall(r"t\.held matches (\d+)\.\.(\d+) if score #fresh t\.tmp matches 1 run function tinp:att/item_use", _tick):
    _cov |= set(range(int(_a), int(_b) + 1))
for _iid in _att.ITEM_IDS.values():
    if _iid not in _cov:
        E("dp", f"gun/tick: attachment item {_iid} has no right-click dispatch to att/item_use")
# 2026-12-24: gen/text_override.txt (every in-game text, user-editable) must parse
try:
    import text_override as _to
    _to.load()
except ValueError as _e:
    E("text", str(_e))
# 2026-12-24: an item modifier file must be one JSON object (26.3 refuses a top-level list: registry error, pack off)
for _p in glob.glob(OUT + "/datapack/data/*/item_modifier/**/*.json", recursive=True):
    if not isinstance(json.load(open(_p, encoding="utf-8")), dict):
        E("dp", f"{_p}: item modifier is not one object (use minecraft:sequence)")
# 2026-12-24 (attachments): part frames that only change the display name their part model as parent
for _m in sorted(models):
    if not _m.startswith("tinp/models/item/wq/"):
        continue
    _d = json.load(open(RP + "/assets/" + _m, encoding="utf-8"))
    if "parent" in _d:
        _ns, _pp = _d["parent"].split(":")
        if f"{_ns}/models/{_pp}.json" not in models:
            E("rp", f"{_m}: parent {_d['parent']} missing")
    elif not _d.get("elements"):
        E("rp", f"{_m}: no elements")
for p in glob.glob(RP + "/assets/*/post_effect/*.json"):
    d = json.load(open(p))
    for ps in d["passes"]:
        ns, path = ps["fragment_shader"].split(":")
        sp = f"{RP}/assets/{ns}/shaders/{path}.fsh"
        if not os.path.exists(sp):
            E("rp", f"{p}: shader {sp} missing"); continue
        src = open(sp).read()
        for blk, fields in ps.get("uniforms", {}).items():
            if f"uniform {blk}" not in src:
                E("rp", f"{p}: uniform block {blk} not in {path}")
            for f in fields:
                if f["name"] not in src:
                    E("rp", f"{p}: field {f['name']} not in {path}")
# item_model ids used in datapack exist (minecraft: ones against the 26.3 jar when it is installed)
VANILLA_ITEMS = None
_jar = os.path.expandvars(r"%APPDATA%\PrismLauncher\libraries\com\mojang\minecraft\26.3\minecraft-26.3-client.jar")
if os.path.exists(_jar):
    import zipfile
    with zipfile.ZipFile(_jar) as _z:
        VANILLA_ITEMS = {x[len("assets/minecraft/items/"):-5] for x in _z.namelist()
                         if x.startswith("assets/minecraft/items/") and x.endswith(".json")}
items = {os.path.relpath(p, RP + "/assets").replace(os.sep, "/") for p in glob.glob(RP + "/assets/*/items/**/*.json", recursive=True)}
for n, lines in funcs.items():
    for ln in lines:
        for m in re.finditer(r'item_model="([a-z0-9_]+):([a-z0-9_/$()]+)"', ln):
            if "$(" in m.group(2):
                continue
            if m.group(1) == "minecraft":
                if VANILLA_ITEMS is not None and m.group(2) not in VANILLA_ITEMS:
                    E("rp", f"{n}: vanilla item_model {m.group(2)} unknown")
                continue
            if f"{m.group(1)}/items/{m.group(2)}.json" not in items:
                E("rp", f"{n}: item_model {m.group(1)}:{m.group(2)} missing")

# stand-alone utility packs (timer / kd / shop)
import validate_extra
for k, v in validate_extra.check(ref_roots, ALLOWED_EXTRA).items():
    for x in v:
        E("extra-" + k, x)

# final editions (gen/variants.py make_final, 2026-12-15): merged + locator bar, ko / en, 26.3 / 26.4
import zipfile as _zf
for _ver, _fmt in (("26.3", (121, 97)), ("26.4", (129, 104))):
    for _lang in ("ko", "en"):
        _d = os.path.join(OUT, "final", _ver, _lang)
        _dz, _rz = os.path.join(_d, "TINP_datapack.zip"), os.path.join(_d, "TINP_resourcepack.zip")
        if not (os.path.exists(_dz) and os.path.exists(_rz)):
            E("final", f"{_ver}/{_lang}: zips missing (run build.py)")
            continue
        with _zf.ZipFile(_dz) as _z:
            _names = _z.namelist()
            _txt = " ".join(_z.read(n).decode("utf-8") for n in _names if n.endswith((".mcfunction", ".json")))
            _meta = json.loads(_z.read("pack.mcmeta").decode("utf-8"))
            _load = _z.read("data/tinp/function/sys/load.mcfunction").decode("utf-8")
        for _n in _names:
            if _n.startswith("data/minecraft/tags/dialog/") and not _n.endswith("/quick_actions.json"):
                E("final", f"{_ver}/{_lang}: dialog tag left: {_n}")
        _qa = "data/minecraft/tags/dialog/quick_actions.json"
        with _zf.ZipFile(_dz) as _z:
            if _qa not in _names or json.loads(_z.read(_qa).decode("utf-8")).get("values") != ["tinp:quick"]:
                E("final", f"{_ver}/{_lang}: the G key must open the TINP menu only (tinp:quick)")
        for _ns in ("tinp", "mode", "timer", "kd", "shop", "rtp", "zone", "bomb", "tmap", "bot", "inf", "cq", "df", "vx"):
            if not any(_n.startswith(f"data/{_ns}/") for _n in _names):
                E("final", f"{_ver}/{_lang}: namespace {_ns} missing")
        for _w in ("데이터팩 필요", "데이터팩이 필요", "데이터팩이 있어야"):
            if _w in _txt:
                E("final", f"{_ver}/{_lang}: still says '{_w}'")
        if "scoreboard players set #wpv t.sys 1" not in _load:
            E("final", f"{_ver}/{_lang}: locator bar (#wpv) not on")
        if _meta["pack"].get("min_format") != _fmt[0]:
            E("final", f"{_ver}/{_lang}: datapack format {_meta['pack'].get('min_format')} != {_fmt[0]}")
        with _zf.ZipFile(_rz) as _z:
            _rn = _z.namelist()
            _rmeta = json.loads(_z.read("pack.mcmeta").decode("utf-8"))
        if any(n.startswith(("assets/minecraft/textures/gui/sprites/hud/locator_bar",
                             "assets/minecraft/textures/gui/sprites/hud/experience_bar")) for n in _rn):
            E("final", f"{_ver}/{_lang}: locator / experience bar sprites are still blanked")
        if _rmeta["pack"].get("min_format") != _fmt[1]:
            E("final", f"{_ver}/{_lang}: resource pack format {_rmeta['pack'].get('min_format')} != {_fmt[1]}")
_ut = os.path.join(OUT, "final", "untranslated.txt")
if os.path.exists(_ut):
    for _l in open(_ut, encoding="utf-8").read().splitlines():
        if _l.strip():
            E("final-en", "Korean left: " + _l)

# 2026-12-16: a text colour that is not a vanilla name or #rrggbb makes the whole function fail to load (and a bad
# load function drops the minecraft:load tag of every pack). "lime" slipped through once.
_COLORS = {"black", "dark_blue", "dark_green", "dark_aqua", "dark_red", "dark_purple", "gold", "gray", "dark_gray", "blue",
           "green", "aqua", "red", "light_purple", "yellow", "white"}
_col_re = re.compile(r'"?color"?\s*:\s*"([^"$]+)"')
for _p in glob.glob(DP + "/data/**/*.mcfunction", recursive=True) + glob.glob(os.path.join(OUT, "extra", "**", "*.mcfunction"), recursive=True) + \
        glob.glob(DP + "/data/*/dialog/**/*.json", recursive=True) + glob.glob(os.path.join(OUT, "extra", "*", "data", "*", "dialog", "**", "*.json"), recursive=True):
    for _c in _col_re.findall(open(_p, encoding="utf-8").read()):
        if _c not in _COLORS and not re.fullmatch(r"#[0-9A-Fa-f]{6}", _c):
            E("color", f"{os.path.relpath(_p, OUT)}: text colour '{_c}'")
tot = sum(len(v) for v in errs.values())
for k, v in errs.items():
    print(f"== {k}: {len(v)}")
    for x in v[:12]:
        print("  ", x)
print("functions", len(funcs), "macro functions", len(macro_params), "objectives", len(objs), "TOTAL ISSUES", tot)
sys.exit(1 if tot else 0)
