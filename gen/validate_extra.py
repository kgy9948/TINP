"""Static checks for the stand-alone utility packs in out/extra/<ns> (called from validate.py)."""
import glob
import json
import os
import re

OUT = os.path.join(os.path.dirname(__file__), "..", "out", "extra")
call_re = re.compile(r"(?:^|\s)function\s+([a-z0-9_]+:[a-z0-9_/]+)(.*)$")


def check(ref_roots, allowed):
    errs = {}

    def E(kind, msg):
        errs.setdefault(kind, []).append(msg)

    packs = sorted(glob.glob(OUT + "/*"))
    # the mode / rtp / zone packs may call into the There Is No Player pack: its functions and objectives count too
    main = os.path.join(OUT, "..", "datapack", "data")
    main_funcs, main_params, main_objs = set(), set(), set()
    for p in glob.glob(main + "/tinp/function/**/*.mcfunction", recursive=True):
        rel = os.path.relpath(p, main + "/tinp/function")
        fid = "tinp:" + rel[:-11].replace(os.sep, "/")
        main_funcs.add(fid)
        txt = open(p, encoding="utf-8").read()
        if any(l.startswith("$") for l in txt.splitlines()):
            main_params.add(fid)
        main_objs |= set(re.findall(r"scoreboard objectives add (\S+) ", txt))
        main_objs |= set(re.findall(r'function \w+:sys/obj_add \{n:"([^"]+)"', txt))
    if not packs:
        E("extra", "no packs in out/extra (run build.py)")
    for root in packs:
        name = os.path.basename(root)
        for p in glob.glob(root + "/**/*.json", recursive=True) + glob.glob(root + "/*.mcmeta"):
            try:
                json.load(open(p, encoding="utf-8"))
            except Exception as e:
                E("json", f"{name}: {p}: {e}")
        funcs = {}
        for p in glob.glob(root + "/data/*/function/**/*.mcfunction", recursive=True):
            rel = os.path.relpath(p, root + "/data")
            ns, _, rest = rel.split(os.sep, 2)
            funcs[f"{ns}:{rest[:-11].replace(os.sep, '/')}"] = open(p, encoding="utf-8").read().splitlines()
        params, objs = {}, set()
        for n, lines in funcs.items():
            ps = set()
            for ln in lines:
                if ln.startswith("$"):
                    ps |= set(re.findall(r"\$\(([a-zA-Z0-9_]+)\)", ln))
                    if "$(" not in ln:
                        E("macro", f"{n}: macro line without variable: {ln[:80]}")
                elif "$(" in ln:
                    E("macro", f"{n}: variable in non-macro line: {ln[:80]}")
                m = re.match(r"scoreboard objectives add (\S+) ", ln) or re.match(r'function \w+:sys/obj_add \{n:"([^"]+)"', ln)
                if m:
                    objs.add(m.group(1))
            if ps:
                params[n] = ps
        objs |= main_objs
        for tag in glob.glob(root + "/data/minecraft/tags/function/*.json"):
            for v in json.load(open(tag))["values"]:
                if v not in funcs:
                    E("ref", f"{name}: tag {os.path.basename(tag)} -> missing {v}")
        for n, lines in funcs.items():
            for ln in lines:
                s = ln.lstrip("$")
                if not s or s.startswith("#"):
                    continue
                root_cmd = s.split()[0]
                if root_cmd != "$(cmd)" and ref_roots and root_cmd not in ref_roots and root_cmd not in allowed:
                    E("root", f"{n}: unknown command root '{root_cmd}'")
                for a, b in ("[]", "{}", "()"):
                    if s.count(a) != s.count(b):
                        E("brackets", f"{n}: unbalanced {a}{b}: {s[:100]}")
                if s.count('"') % 2:
                    E("quotes", f"{n}: odd quotes: {s[:100]}")
                for m in re.finditer(r"scoreboard players (?:set|add|remove|reset|get|operation|enable) (\S+) ([a-z]+\.[a-z0-9]+)", s):
                    if m.group(2) not in objs:
                        E("objective", f"{n}: unknown objective {m.group(2)}")
                for m in re.finditer(r"(?:if|unless) score (\S+) ([a-z]+\.[a-z0-9]+)", s):
                    if m.group(2) not in objs:
                        E("objective", f"{n}: unknown objective {m.group(2)}")
                for m in re.finditer(r"scores=\{([^}]*)\}", s):
                    for kv in m.group(1).split(","):
                        if kv.split("=")[0] not in objs:
                            E("objective", f"{n}: unknown objective in selector {kv}")
                m = call_re.search(s)
                if not m:
                    continue
                target, rest = m.group(1), m.group(2).strip()
                if rest.startswith("$("):
                    continue  # dynamic call built from a macro argument
                if target in main_funcs:
                    has_args = rest.startswith("{") or rest.startswith("with ")
                    if (target in main_params) != has_args:
                        E("macrocall", f"{n}: macro / argument mismatch calling {target}")
                    continue
                if target not in funcs:
                    E("ref", f"{n}: missing function {target}")
                    continue
                has_args = rest.startswith("{") or rest.startswith("with ")
                if target in params and not has_args:
                    E("macrocall", f"{n}: calls macro {target} without arguments")
                if target not in params and has_args:
                    E("macrocall", f"{n}: passes arguments to non-macro {target}")
                if rest.startswith("{") and target in params:
                    keys = set(re.findall(r"([a-zA-Z0-9_]+):", rest.split("}")[0]))
                    miss = params[target] - keys
                    if miss:
                        E("macroargs", f"{n}: {target} missing args {miss}")
    return errs
