"""네 개의 문 — 공통 기반: 파일 모음, 복셀 그리기, 대사, 클릭 지점, 짓기.  (네임스페이스 fd, 점수판 fd)"""
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nbt
REG = json.load(open(os.path.join(HERE, "reg263.json")))
DV = 5023
TITLE = "네 개의 문"


def J(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def tx(t, c=None, **k):
    d = {"text": t}
    if c:
        d["color"] = c
    d.update(k)
    return d


class Pack:
    def __init__(self):
        self.files = {}
        self.setup = {}          # 맵 키 -> 개체 소환 줄
        self.build = []          # 짓는 줄 (한 틱에 하나씩)
        self.objs = {}
        self.trig = {}           # fd.t 값 -> 함수

    def raw(self, rel, d):
        assert rel not in self.files, "중복 " + rel
        self.files[rel] = d

    def json(self, rel, o):
        self.raw(rel, json.dumps(o, ensure_ascii=False, indent=1))

    def d(self, kind, name, o):
        self.json(f"data/fd/{kind}/{name}.json", o)

    def f(self, name, body, ns="fd"):
        out = []
        for ln in (body if isinstance(body, list) else body.split("\n")):
            for s in ln.split("\n"):
                s = s.strip()
                if s:
                    s = S(s)
                    if "$(" in s and s[0] not in "$#":
                        s = "$" + s
                    out.append(s)
        self.raw(f"data/{ns}/function/{name}.mcfunction", "\n".join(out) + "\n")
        return f"fd:{name}"

    def on(self, val, fn):
        assert val not in self.trig, val
        self.trig[val] = fn


# ---- 짧은 표기: `#x = 3`, `#x += #y`, `if #x 1..`, `if #x >= #y`, `@s.obj` ----
R_ = r"(?:#[\w.]+|@s\.\w+)"
OBJ, CONST = set(), set()


def ref(t):
    if t[0] == "#":
        return f"{t} fd"
    OBJ.add(t[3:])
    return f"@s fd.{t[3:]}"


def S(ln):
    if ln[0] == "#" and not re.match(R_ + r" (:=|=|[-+*/%]=|<|>) ", ln):
        return ln
    ln = re.sub(rf"\b(if|unless) ({R_}) (-?\d+\.\.-?\d+|-?\d+\.\.|\.\.-?\d+|-?\d+)(?= |$)", lambda m: f"{m[1]} score {ref(m[2])} matches {m[3]}", ln)
    ln = re.sub(rf"\b(if|unless) ({R_}) (<=|>=|<|>|=) ({R_})(?= |$)", lambda m: f"{m[1]} score {ref(m[2])} {m[3]} {ref(m[4])}", ln)

    def asg(m):
        pre, a, op, b = m.groups()
        if op == ":=":
            return f"{pre}execute store result score {ref(a)} run {b}"
        if re.fullmatch(R_, b):
            return f"{pre}scoreboard players operation {ref(a)} {op} {ref(b)}"
        if op in ("=", "+=", "-="):
            return f"{pre}scoreboard players {dict(zip(('=', '+=', '-='), ('set', 'add', 'remove')))[op]} {ref(a)} {b}"
        CONST.add(int(b))
        return f"{pre}scoreboard players operation {ref(a)} {op} #c{b} fd"
    ln = re.sub(rf"^(\$?|.*?\brun )({R_}) (:=) (.+)$", asg, ln)
    ln = re.sub(rf"^(\$?|.*\brun )({R_}) (=|\+=|-=|\*=|/=|%=|<|>) ({R_}|-?\d+|\$\(\w+\))$", asg, ln)
    return re.sub(r"(^\$?|\brun )call ([a-z0-9_/$().]+)", r"\1function fd:\2", ln)


# ---- 복셀 ----
AIR = 0
_AX = ("_log", "_wood", "_stem", "_hyphae", "_pillar")


def norm(b):
    """'oak_stairs[facing=east]' 를 검사하고 빠진 속성은 첫 값이 아니라 게임 기본값에 맡긴다."""
    nm, _, pr = b.partition("[")
    assert nm in REG["blocks"], "없는 블록 " + nm
    props = dict(p.split("=") for p in pr.rstrip("]").split(",")) if pr else {}
    ok = REG["blocks"][nm]
    for k, v in props.items():
        assert k in ok and v in ok[k], f"잘못된 상태 {b}"
    if nm.endswith("_leaves"):
        props.setdefault("persistent", "true")
    return nm + ("[" + ",".join(f"{k}={v}" for k, v in sorted(props.items())) + "]" if props else "")


class Vox:
    """크기 (X,Y,Z), 원점 org, 차원 dim. 좌표는 모두 지역 좌표."""

    def __init__(self, key, size, org, dim):
        self.key, self.size, self.org, self.dim = key, size, org, dim
        self.a = np.zeros(size, np.uint16)
        self.pal, self.ix = ["air"], {"air": 0}

    def id(self, b):
        if b in (0, "air"):
            return 0
        b = norm(b)
        if b not in self.ix:
            self.ix[b] = len(self.pal)
            self.pal.append(b)
        return self.ix[b]

    def fill(self, x1, y1, z1, x2, y2, z2, b):
        s = tuple(slice(max(min(p, q), 0), max(p, q) + 1) for p, q in ((x1, x2), (y1, y2), (z1, z2)))
        if isinstance(b, (list, tuple)):          # 섞기: 앞에 있을수록 많이
            sh = self.a[s].shape
            w = np.array([1 / (i * 1.6 + 1) for i in range(len(b))])
            rng = np.random.default_rng(x1 * 7 + y1 * 13 + z1 * 31 + x2)
            self.a[s] = np.array([self.id(q) for q in b], np.uint16)[rng.choice(len(b), sh, p=w / w.sum())]
        else:
            self.a[s] = self.id(b)

    def set(self, x, y, z, b):
        self.a[x, y, z] = self.id(b)

    def nm(self, x, y, z):
        return self.pal[self.a[x, y, z]].split("[")[0]

    def room(self, x1, y1, z1, x2, y2, z2, floor=None, wall=None, ceil=None):
        """안쪽 공간을 비우고 (좌표는 안쪽), 바닥 · 벽 · 천장 겉면을 칠한다."""
        if wall:
            self.fill(x1 - 1, y1 - 1, z1 - 1, x2 + 1, y2 + 1, z2 + 1, wall)
        self.fill(x1, y1, z1, x2, y2, z2, 0)
        if floor:
            self.fill(x1, y1 - 1, z1, x2, y1 - 1, z2, floor)
        if ceil:
            self.fill(x1, y2 + 1, z1, x2, y2 + 1, z2, ceil)

    def w(self, x, y, z):
        """지역 → 월드 (정수면 블록 좌표 그대로)."""
        o = self.org
        return tuple(round(p + q, 3) for p, q in zip((x, y, z), o))

    def at(self, x, y, z):
        return " ".join(str(v) for v in self.w(x, y, z))

    def finish(self, p):
        """울타리 · 창살 연결 → 구조물 조각 → 짓는 명령."""
        self._connect()
        X, Y, Z = self.size
        ox, oy, oz = self.org
        assert ox % 16 == 0 and oz % 16 == 0
        p.build.append(f"execute in {self.dim} run forceload add {ox} {oz} {ox + min(X, 256) - 1} {oz + min(Z, 256) - 1}")
        self.tiles = []
        for x in range(0, X, 32):
            for z in range(0, Z, 32):
                for y in range(0, Y, 32):
                    t = self.a[x:x + 32, y:y + 32, z:z + 32]
                    if not t.any():
                        continue
                    n = f"{self.key}/{x // 32}_{y // 32}_{z // 32}"
                    ids = [int(i) for i in np.unique(t) if i]
                    mp = {i: k for k, i in enumerate(ids)}
                    pal = []
                    for i in ids:
                        nm, _, pr = self.pal[i].partition("[")
                        pal.append(("minecraft:" + nm, dict(q.split("=") for q in pr[:-1].split(",")) if pr else {}))
                    bl = [(int(i), int(j), int(k), mp[int(t[i, j, k])]) for i, j, k in zip(*np.nonzero(t))]
                    p.raw(f"data/fd/structure/{n}.nbt", nbt.structure(t.shape, pal, bl, DV))
                    a, b, c = ox + x, oy + y, oz + z
                    self.tiles.append((a, b, c))
                    p.build.append(f"execute in {self.dim} run fill {a} {b} {c} {a + t.shape[0] - 1} {b + t.shape[1] - 1} {c + t.shape[2] - 1} air strict\n"
                                   f"execute in {self.dim} run place template fd:{n} {a} {b} {c}")

    def _connect(self):
        fam = lambda n: "fence" if n.endswith("_fence") else "wall" if n.endswith("_wall") else "pane" if n.endswith(("_pane", "_bars")) else None
        part = ("_slab", "_stairs", "_carpet", "_button", "_torch", "_trapdoor", "_door", "_sign", "lantern", "_chain", "_plate", "_rail", "light", "rail", "ladder", "vine", "lever", "_head", "_skull", "_pot", "_candle", "cobweb", "water", "lava", "_banner", "campfire", "_leaves")
        nms = [q.split("[")[0] for q in self.pal]
        fs = [fam(n) for n in nms]
        for x, y, z in zip(*np.nonzero(np.isin(self.a, [i for i, f in enumerate(fs) if f]))):
            i = int(self.a[x, y, z])
            con = {}
            for d, dx, dz in (("north", 0, -1), ("south", 0, 1), ("east", 1, 0), ("west", -1, 0)):
                a, c = x + dx, z + dz
                if 0 <= a < self.size[0] and 0 <= c < self.size[2]:
                    j = int(self.a[a, y, c])
                    con[d] = bool(j) and (fs[j] == fs[i] or (fs[j] is None and not nms[j].endswith(part)))
                else:
                    con[d] = False
            if fs[i] == "wall":
                st = (con["north"] and con["south"] and not con["east"] and not con["west"]) or (con["east"] and con["west"] and not con["north"] and not con["south"])
                pr = {d: "low" if v else "none" for d, v in con.items()}
                pr["up"] = "false" if st else "true"
            else:
                pr = {d: "true" if v else "false" for d, v in con.items()}
            self.a[x, y, z] = self.id(nms[i] + "[" + ",".join(f"{k}={v}" for k, v in pr.items()) + "]")

    PASS = ("light", "torch", "_sign", "_carpet", "_button", "lever", "_banner", "_plate", "rail", "air", "wheat", "short_grass", "fern", "redstone_wire", "_mushroom", "dead_bush", "vine", "ladder", "structure_void")

    def solid(self, x, y, z):
        if not (0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]):
            return False
        n = self.nm(x, y, z)
        return n != "air" and not n.endswith(self.PASS)

    def reach(self, a, b, opened=()):
        """걸어서(1칸 턱, 3칸까지 떨어지기, 사다리) a→b 를 갈 수 있는지. opened = 열린 문 상자들."""
        from collections import deque
        op = lambda x, y, z: any(q[0] <= x <= q[3] and q[1] <= y <= q[4] and q[2] <= z <= q[5] for q in opened)
        sol = lambda x, y, z: self.solid(x, y, z) and not op(x, y, z)
        lad = lambda x, y, z: self.nm(x, y, z) in ("ladder", "scaffolding")
        st = lambda x, y, z: not sol(x, y, z) and not sol(x, y + 1, z) and (sol(x, y - 1, z) or lad(x, y, z) or lad(x, y - 1, z))
        assert st(*a), ("시작 자리에 설 수 없음", a)
        dq, seen = deque([a]), {a}
        while dq:
            x, y, z = dq.popleft()
            if (x, y, z) == b:
                return True
            nx = [(x, y + 1, z), (x, y - 1, z)] if lad(x, y, z) or lad(x, y - 1, z) or lad(x, y + 1, z) else []
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dy in (1, 0, -1, -2, -3):
                    nx.append((x + dx, y + dy, z + dz))
            for q in nx:
                if q not in seen and st(*q) and not (q[1] == y + 1 and sol(x, y + 2, z)):
                    seen.add(q)
                    dq.append(q)
        return False


# ---- 개체 ----
def q3(t):
    return "[" + ",".join(f"{v}f" for v in t) + "]"


def nbt_s(o):
    return J(o)


def label(v, x, y, z, comp, tags="", s=1.0, extra="", bill="center", bg=1073741824):
    return (f"summon text_display {v.at(x, y, z)} {{Tags:[\"fd.e\",\"fd.{v.key}\"{tags}],billboard:\"{bill}\",background:{bg},line_width:240,brightness:{{sky:15,block:15}},"
            f"text:{J(comp)},transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:{q3((s, s, s))}}}{extra}}}")


def click(v, x, y, z, fn, w=1.0, h=1.0, tags="", data=""):
    """우클릭하면 fn 을 그 플레이어로, 그 자리에서 실행."""
    return f"summon interaction {v.at(x, y, z)} {{Tags:[\"fd.e\",\"fd.i\",\"fd.{v.key}\"{tags}],width:{w}f,height:{h}f,response:1b,data:{{fn:\"fd:{fn}\"{data}}}}}"


def idisp(v, x, y, z, item, tags="", s=1.0, rot=(0, 0, 0, 1), extra="", ctx="fixed", bill="fixed"):
    """item = 'id[컴포넌트]' 대신 (id, 컴포넌트 SNBT)"""
    i, c = item if isinstance(item, tuple) else (item, "")
    return (f"summon item_display {v.at(x, y, z)} {{Tags:[\"fd.e\",\"fd.{v.key}\"{tags}],item:{{id:\"minecraft:{i}\",count:1{',components:{' + c + '}' if c else ''}}},item_display:\"{ctx}\",billboard:\"{bill}\","
            f"transformation:{{left_rotation:{q3(rot)},right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:{q3((s, s, s))}}}{extra}}}")


def bdisp(v, x, y, z, blk, tags="", s=(1, 1, 1), t=(0, 0, 0), extra=""):
    nm, _, pr = norm(blk).partition("[")
    ps = ",properties:{" + ",".join('{}:"{}"'.format(*q.split("=")) for q in pr[:-1].split(",")) + "}" if pr else ""
    return (f"summon block_display {v.at(x, y, z)} {{Tags:[\"fd.e\",\"fd.{v.key}\"{tags}],block_state:{{id:\"minecraft:{nm}\"{ps}}},"
            f"transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:{q3(t)},scale:{q3(s)}}}{extra}}}")


def npc(v, x, y, z, yaw, name, skin="wide/steve", tags="", extra="", pose=None):
    return (f"summon mannequin {v.at(x, y, z)} {{Tags:[\"fd.e\",\"fd.{v.key}\"{tags}],Rotation:[{yaw}f,0f],profile:{{texture:\"minecraft:entity/player/{skin}\",model:\"{skin[:4]}\"}},Invulnerable:1b,immovable:1b,"
            f"hide_description:1b,CustomName:{J(name)},CustomNameVisible:1b{',pose:' + chr(34) + pose + chr(34) if pose else ''}{extra}}}")


def mk(v, x, y, z, tags, data=""):
    return f"summon marker {v.at(x, y, z)} {{Tags:[\"fd.e\",\"fd.{v.key}\",{tags}]{data}}}"


# ---- 대사 ----
WHO = {}         # 이름 -> (색, 소리, 높이)


def say(lines, then=None, hold=34):
    """(누가, 말) 목록 → 대사 줄에 넣는 명령들. 끝나면 then 함수를 실행."""
    out = []
    for who, t in lines:
        c, snd, pit = WHO.get(who, ("#aaaaaa", "ui.button.click", 0))
        assert '"' not in t and "\\" not in t and "'" not in t, t
        n = who + "  " if who else ""
        out.append(f'data modify storage fd:talk q append value {{w:"{n}",c:"{c}",t:"{t}",s:"{snd}",p:{pit},h:{hold + len(t) // 3}}}')
    if then:
        out.append(f'data modify storage fd:talk q append value {{fn:"fd:{then}"}}')
    return "\n".join(out)


def clear_talk():
    return "data modify storage fd:talk q set value []\n#ton = 0"


def dlg(p, name, title, body, actions, cols=1, inputs=None, esc=True, exit_=None, body_item=None, width=300):
    """body 는 글 목록, actions 는 (라벨, 색, 동작) — 동작이 숫자면 /trigger fd.t set N, 문자열이면 템플릿, dict 는 그대로."""
    bs = []
    if body_item:
        bs.append({"type": "minecraft:item", "item": body_item, "show_tooltip": False})
    bs += [{"type": "minecraft:plain_message", "width": width, "contents": b if isinstance(b, (dict, list)) else tx(b, "gray")} for b in body]
    acts = []
    for a in actions:
        lab, col, ac = a[:3]
        if isinstance(ac, int):
            ac = {"type": "minecraft:run_command", "command": f"/trigger fd.t set {ac}"}
        elif isinstance(ac, str):
            ac = {"type": "minecraft:dynamic/run_command", "template": ac}
        e = {"label": tx(lab, col), "width": a[4] if len(a) > 4 else 200, "action": ac}
        if len(a) > 3 and a[3]:
            e["tooltip"] = tx(a[3], "gray")
        acts.append(e)
    d = {"type": "minecraft:multi_action", "title": title if isinstance(title, dict) else tx(title, "gold", bold=True), "body": bs, "columns": cols, "pause": False,
         "after_action": "close", "can_close_with_escape": esc, "actions": acts}
    if inputs:
        d["inputs"] = inputs
    if exit_:
        d["exit_action"] = {"label": tx(exit_, "gray"), "width": 200}
    p.d("dialog", name, d)


def once(p, key, body):
    """한 번만 실행되는 토막 (맵 상태 #key)."""
    return f"execute if #{key} 1.. run return 0\n#{key} = 1\n{body}"


def door(v, box, open_, blk=None):
    x1, y1, z1, x2, y2, z2 = box
    return f"execute in {v.dim} run fill {v.at(x1, y1, z1)} {v.at(x2, y2, z2)} {'air' if open_ else blk}"


def snd(s, vol=1, pit=1, src="master", who="@s"):
    if ":" not in s:
        assert s in REG["sounds"], "없는 소리 " + s
    return f"playsound {s if ':' in s else 'minecraft:' + s} {src} {who} ~ ~ ~ {vol} {pit}"
