"""무기 · 스킬 · 증강 · 패시브 목록을 엑셀 파일(TINP_목록.xlsx)로 씀 (2026-12-16 사용자 요청).

python gen/lists_xlsx.py  ->  G:/TINP/TINP_목록.xlsx
빌드와 별개. 생성기 데이터(weapons · dp_skills · dp_augs)를 그대로 읽으므로 무기·스킬을 바꾼 뒤 다시 돌리면 맞춰짐.
추가 패키지 없이 xlsx(zip + XML)를 직접 만듦.
"""
import os
import sys
import numpy as np
import zipfile
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(__file__))
import weapons  # noqa: E402
import dp_skills  # noqa: E402  (also extends the skill categories with skills_v11.CAT_ADD)
import dp_augs  # noqa: E402
import skills_v10  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "TINP_목록.xlsx")
JAR = os.path.join(os.environ.get("APPDATA", ""), "PrismLauncher", "libraries", "com", "mojang", "minecraft", "26.3",
                   "minecraft-26.3-client.jar")
IMG = 300          # map picture size in the sheet (pixels)


# ---------------------------------------------------------------- map top views (2026-12-16 user request)
class BlockColors:
    """Average colour of a block's texture from the vanilla client jar (top texture first)."""
    TINT = {"grass_block": (110, 160, 70), "leaves": (70, 130, 50), "water": (60, 90, 200), "vine": (70, 120, 50),
            "short_grass": (100, 150, 60), "tall_grass": (100, 150, 60), "fern": (90, 140, 60), "lily_pad": (60, 120, 50)}
    CUT = ("_stairs", "_slab", "_wall", "_fence_gate", "_fence", "_pressure_plate", "_button", "_carpet", "_pane", "_trapdoor")

    def __init__(self):
        from PIL import Image
        import io
        self.Image, self.io = Image, io
        self.z = zipfile.ZipFile(JAR) if os.path.exists(JAR) else None
        self.names = set(self.z.namelist()) if self.z else set()
        self.cache, self.miss = {}, set()

    def _tex(self, n):
        p = f"assets/minecraft/textures/block/{n}.png"
        if p not in self.names:
            return None
        im = self.Image.open(self.io.BytesIO(self.z.read(p))).convert("RGBA")
        im = im.crop((0, 0, im.width, min(im.height, im.width)))      # animated textures: first frame
        a = np.asarray(im).reshape(-1, 4).astype(float)
        a = a[a[:, 3] > 20]
        return tuple(int(v) for v in a[:, :3].mean(0)) if len(a) else None

    def get(self, name):
        n = name.split(":")[1]
        if n in self.cache:
            return self.cache[n]
        c = None
        for k, v in self.TINT.items():
            if n == k or (k == "leaves" and n.endswith("_leaves")):
                c = v
        base = n
        for suf in self.CUT:
            if base.endswith(suf):
                base = base[:-len(suf)]
                break
        base = {"wool_carpet": "white_wool", "smooth_quartz": "quartz_block", "smooth_red_sandstone": "red_sandstone",
                "smooth_sandstone": "sandstone", "snow_block": "snow", "smooth_stone": "smooth_stone", "magma_block": "magma"}.get(base, base)
        cands = [n + "_top", n, base + "_top", base, base + "s", base + "_planks", base + "_block", base + "_bricks",
                 base.replace("_brick", "_bricks"), base.replace("waxed_", ""), base + "_log_top", base + "_side"]
        if base.endswith("_carpet"):
            cands.append(base[:-7] + "_wool")
        for t in cands:
            if c:
                break
            c = self._tex(t)
        if not c:
            self.miss.add(n)
            c = (128, 128, 128)
        self.cache[n] = c
        return c


SKIP = {"minecraft:light", "minecraft:barrier", "minecraft:structure_void", "minecraft:air"}


def top_view(g, meta, bc):
    """PNG bytes: highest visible block of each column, darker when lower; spawns and points drawn on top."""
    from PIL import Image, ImageDraw
    import io
    a = g.a
    vis = np.array([0 if n in SKIP else 1 for n, _ in g.pal], dtype=bool)
    m = vis[a]                                                    # (x, y, z)
    # indoor maps: a layer that covers most of the map is a ceiling - draw what is under it
    cover = m.mean(axis=(0, 2))
    roof = [y for y in range(3, a.shape[1]) if cover[y] > 0.7]
    if roof:
        m = m[:, :roof[0], :]
        a = a[:, :roof[0], :]
    sy = a.shape[1]
    top = sy - 1 - np.argmax(m[:, ::-1, :], axis=1)               # (x, z)
    has = m.any(axis=1)
    top = np.where(has, top, 0)
    idx = np.take_along_axis(a, top[:, None, :], axis=1)[:, 0, :]
    pal = np.array([bc.get(n) if n not in SKIP else (20, 20, 20) for n, _ in g.pal], dtype=float)
    col = pal[idx]
    shade = 0.55 + 0.45 * (top / max(sy - 1, 1))
    col = col * shade[:, :, None]
    # edges between heights so walls and roofs read clearly
    dz = np.zeros_like(top); dz[:, 1:] = top[:, 1:] - top[:, :-1]
    col[dz > 0] *= 1.15
    col[dz < 0] *= 0.75
    col = np.where(has[:, :, None], col, 15)
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8).transpose(1, 0, 2), "RGB")   # x right, z down = north up
    S = img.width
    sc = max(1, IMG // S) if S < IMG else 1
    img = img.resize((S * sc, S * sc), Image.NEAREST)
    d = ImageDraw.Draw(img)
    r = max(2, S * sc // 110)
    for x, z, *_ in meta.get("ffa", []):
        d.ellipse([x * sc - r, z * sc - r, x * sc + r, z * sc + r], fill=(255, 255, 255), outline=(0, 0, 0))
    for x, z, *_ in meta.get("t", []):
        d.rectangle([x * sc - r, z * sc - r, x * sc + r, z * sc + r], outline=(230, 40, 40))
    for x, z, *_ in meta.get("ct", []):
        d.rectangle([x * sc - r, z * sc - r, x * sc + r, z * sc + r], outline=(40, 110, 240))
    for i, c in enumerate(meta.get("caps", [])):
        x, z = c[0], c[-1]
        d.ellipse([x * sc - 3 * r, z * sc - 3 * r, x * sc + 3 * r, z * sc + 3 * r], outline=(255, 200, 0), width=2)
        d.text((x * sc - r, z * sc - 2 * r), "ABC"[i % 3], fill=(255, 220, 0))
    if img.width > IMG * 2:
        img = img.resize((IMG * 2, IMG * 2), Image.LANCZOS)
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


def tac_view(g, meta, bc):
    """tactical maps: the top view and every floor (reachable floor light, walls dark, sites pink) in one picture"""
    import io
    from PIL import Image, ImageDraw
    tiles = [Image.open(io.BytesIO(top_view(g, meta, bc))).convert("RGB").resize((256, 256))]
    a, seen = g.a, g.seen
    S = a.shape[0]
    for y, name in meta["floors"]:
        img = np.zeros((S, S, 3), np.uint8)
        img[a[:, y - 1, :] != 0] = (70, 70, 70)
        img[a[:, y, :] != 0] = (35, 30, 28)
        img[seen[:, y, :]] = (175, 175, 175)
        im = Image.fromarray(img.transpose(1, 0, 2)).resize((256, 256), Image.NEAREST)
        d = ImageDraw.Draw(im)
        for nm, (x, z, yy) in meta["site"].items():
            if yy == y:
                d.ellipse([x * 2 - 9, z * 2 - 9, x * 2 + 9, z * 2 + 9], outline=(255, 80, 200), width=3)
        d.text((4, 4), f"y {y}", fill=(255, 255, 0))
        tiles.append(im)
    cols = 3
    rows_ = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (256 * cols, 256 * rows_), (15, 15, 15))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * 256, (i // cols) * 256))
    side = max(out.size)
    sq = Image.new("RGB", (side, side), (15, 15, 15))
    sq.paste(out, (0, 0))
    sq = sq.resize((IMG * 2, IMG * 2), Image.LANCZOS)
    b = io.BytesIO()
    sq.save(b, "PNG", optimize=True)
    return b.getvalue()


def map_rows():
    import build, gimmicks
    bc = BlockColors()
    kinds = {"q": "소형 64", "m": "중형 128", "l": "대형 256", "b": "초대형 512 (결투전)"}
    rows = [["k", "이름", "영어 이름", "규격", "무작위 묶음", "개인 스폰", "레드 / 블루 스폰", "점령지", "폭파지", "드롭 지점", "보급 상자", "이벤트", "지형 기믹", "설명", "탑뷰"]]
    pics = []
    rand = {"m": "중형 (#maprand 1)", "q": "소형 (#maprand 2)", "b": "초대형 (#maprand 3)", "l": "대형 (#maprand 4)"}
    for k, (gen, i, th) in enumerate(build.map_sources(), 1):
        g, meta = gen(i, th)
        evs = " · ".join(gimmicks.EVENTS[e][0] for e in (meta.get("ev", 0), meta.get("ev2", 0)) if e)
        ter = " · ".join(gimmicks.TERRAIN[t][0] for t in meta.get("gs", []))
        if meta.get("vd") and "pit" not in meta.get("gs", []):
            ter += " · 🕳 낙사 지형 (공허)"
        tac = bool(meta.get("tac"))           # 2026-12-24: tactical medium maps (돌파전 · 스킬 돌파전 · 섬멸전 only)
        rows.append([k, meta["ko"], meta["en"], "전략용 중형 128 (여러 층)" if tac else kinds.get(meta["kind"], meta["kind"]),
                     "전략용 (#maprand 5) · 돌파전 · 스킬 돌파전 · 섬멸전" if tac else rand.get(meta["kind"], ""),
                     len(meta.get("ffa", [])), f'{len(meta.get("t", []))} / {len(meta.get("ct", []))}',
                     len(meta.get("caps", [])), "A · B" if meta.get("site") else "", len(meta.get("drops", [])),
                     len(meta.get("crates", [])), evs, ter, meta.get("desc", ""), ""])
        pics.append((k, tac_view(g, meta, bc) if tac else top_view(g, meta, bc)))
        print("map", k, meta["ko"], flush=True)
    if bc.miss:
        print("no texture colour (grey):", sorted(bc.miss))
    return rows, pics


def col(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def sheet_xml(rows, widths, row_ht=None, drawing=False):
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
           '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>',
           "<cols>" + "".join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths)) + "</cols>",
           "<sheetData>"]
    for r, row in enumerate(rows):
        cells = []
        for c, v in enumerate(row):
            ref = f"{col(c)}{r + 1}"
            st = ' s="1"' if r == 0 else ""
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                cells.append(f'<c r="{ref}"{st}><v>{v}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"{st}><is><t xml:space="preserve">{escape(str(v))}</t></is></c>')
        ht = f' ht="{row_ht}" customHeight="1"' if row_ht and r > 0 else ""
        out.append(f'<row r="{r + 1}"{ht}>' + "".join(cells) + "</row>")
    out.append("</sheetData>")
    out.append(f'<autoFilter ref="A1:{col(len(rows[0]) - 1)}{len(rows)}"/>')
    if drawing:
        out.append('<drawing r:id="rId1"/>')
    out.append("</worksheet>")
    return "".join(out)


def drawing_xml(pics, img_col):
    """pics: [(row index 1-based in the sheet data, png)], one picture per row in column img_col."""
    E = 9525
    parts = []
    for n, (r, _png) in enumerate(pics, 1):
        parts.append(f'<xdr:oneCellAnchor><xdr:from><xdr:col>{img_col}</xdr:col><xdr:colOff>{4 * E}</xdr:colOff>'
                     f'<xdr:row>{r}</xdr:row><xdr:rowOff>{4 * E}</xdr:rowOff></xdr:from><xdr:ext cx="{IMG * E}" cy="{IMG * E}"/>'
                     f'<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{n + 1}" name="map{n}"/><xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>'
                     f'<xdr:blipFill><a:blip r:embed="rId{n}"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>'
                     f'<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{IMG * E}" cy="{IMG * E}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr>'
                     f'</xdr:pic><xdr:clientData/></xdr:oneCellAnchor>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            + "".join(parts) + "</xdr:wsDr>")


def write(path, sheets):
    """sheets: (name, rows, widths) or (name, rows, widths, pics, img_col) - pics [(sheet row 1-based, png)]."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Default Extension="png" ContentType="image/png"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>' +
                   "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                           for i in range(len(sheets))) +
                   "".join(f'<Override PartName="/xl/drawings/drawing{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
                           for i, sh in enumerate(sheets) if len(sh) > 3) + "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>' +
                   "".join(f'<sheet name="{escape(sh[0])}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, sh in enumerate(sheets)) +
                   "</sheets>" +
                   "<definedNames>" + "".join(f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i}" hidden="1">\'{escape(sh[0])}\'!$A$1:${col(len(sh[1][0]) - 1)}${len(sh[1])}</definedName>'
                                              for i, sh in enumerate(sheets)) + "</definedNames></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
                   "".join(f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i + 1}.xml"/>'
                           for i in range(len(sheets))) +
                   f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   '<fonts count="2"><font><sz val="11"/><name val="맑은 고딕"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="맑은 고딕"/></font></fonts>'
                   '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
                   '<fill><patternFill patternType="solid"><fgColor rgb="FF2F4F6F"/></patternFill></fill></fills>'
                   '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
                   '<cellXfs count="2"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1"/></cellXfs></styleSheet>')
        img_n = 0
        for i, sh in enumerate(sheets):
            name, rows, widths = sh[:3]
            if len(sh) == 3:
                z.writestr(f"xl/worksheets/sheet{i + 1}.xml", sheet_xml(rows, widths))
                continue
            pics, img_col = sh[3], sh[4]
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", sheet_xml(rows, widths, row_ht=IMG * 0.75 + 6, drawing=True))
            z.writestr(f"xl/worksheets/_rels/sheet{i + 1}.xml.rels",
                       '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                       f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing{i + 1}.xml"/></Relationships>')
            z.writestr(f"xl/drawings/drawing{i + 1}.xml", drawing_xml(pics, img_col))
            rels = []
            for n, (_r, png) in enumerate(pics, 1):
                img_n += 1
                z.writestr(f"xl/media/image{img_n}.png", png)
                rels.append(f'<Relationship Id="rId{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image{img_n}.png"/>')
            z.writestr(f"xl/drawings/_rels/drawing{i + 1}.xml.rels",
                       '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                       + "".join(rels) + "</Relationships>")


def main():
    # weapons (units in the generator: damage 0.1 HP, times in ticks, spread 0.01 deg)
    wr = [["ID", "이름", "종류", "피해", "헤드샷 피해", "연사 간격(초)", "탄창", "예비탄", "장전(초)", "사거리", "산탄 수", "관통", "비고", "설명"]]
    for w in sorted(weapons.ALL_WEAPONS, key=lambda w: (weapons.CLASS_ORDER.index(w.cls) if w.cls in weapons.CLASS_ORDER else 99, w.id)):
        note = ("★ 특수 무기 · 무작위 무기 모드 전용 (가끔 나옴, 메뉴·상자·무기고 없음)" if getattr(w, "spec", False) else
                "묵직한 한방 · 혼돈 데스매치 전용 (무작위 무기에 안 나옴)" if w.nopool else "")
        melee = w.cls == "melee"
        wr.append([w.id, w.ko, weapons.CLASS_KO.get(w.cls, w.cls), w.dmg / 10, w.head / 10, round(w.cd / 20, 2),
                   "" if melee else w.mag, "" if melee else w.res, "" if melee else round(w.rl / 20, 2), w.rng,
                   w.pel, w.pc, note, " ".join(w.desc) if isinstance(w.desc, list) else w.desc])
    # skills
    cat = {}
    for key, ko, en, color, ns in skills_v10.CATS:
        for n in ns:
            cat[n] = ko
    sr = [["번호", "이름", "분류", "최대 횟수", "재사용(초)", "처치 충전(명)", "설명"]]
    for n, key, ko, en, model, mx, cd, kills, dko, den in sorted(dp_skills.SKILLS, key=lambda s: s[0]):
        sr.append([n, ko, cat.get(n, ""), mx, cd, kills, dko])
    # augments and passives
    ar = [["번호", "이름", "등급", "효과"]]
    pr = [["번호", "이름", "효과"]]
    for i, (ko, en, eff) in sorted(dp_augs.SPEC.items()):
        tier = dp_augs.TIERS[dp_augs.tier_of(i)]
        d = dp_augs.describe(eff)[0]
        if tier[3] == "Passive":
            pr.append([i, ko, d])
        else:
            ar.append([i, ko, tier[2], d])
    # attachments (2026-12-24, gen/attach.py): options and which guns take them
    import attach
    xr = [["칸", "부착물", "효과", "BR 아이템 id", "달 수 있는 총 수"]]
    al = {w.key: attach.allowed(w) for w in attach.ELIGIBLE}
    for s in attach.SLOTS:
        for o in range(1, len(attach.OPTS[s])):
            n = sum(1 for k, a in al.items() if o in a[s])
            xr.append([attach.SLOT_KO[s][0], attach.OPT_KO[(s, attach.OPTS[s][o])][0], attach.OPT_FX[(s, attach.OPTS[s][o])][0],
                       attach.ITEM_IDS[(s, o)], n])
    xr.append([])
    xr.append(["무기", "종류", "개머리판", "총구", "조준경", "손잡이", "탄창"])
    for w in attach.ELIGIBLE:
        a = al[w.key]
        xr.append([w.ko, weapons.CLASS_KO.get(w.cls, w.cls)] +
                  [" · ".join(attach.OPT_KO[(s, attach.OPTS[s][o])][0] for o in a[s]) or "✗" for s in attach.SLOTS])
    mr, mp = map_rows()
    write(OUT, [("맵", mr, [5, 18, 20, 16, 18, 9, 13, 7, 7, 9, 9, 24, 30, 60, IMG / 7 + 2], [(k, png) for k, png in mp], 14),
                ("무기", wr, [6, 20, 9, 7, 11, 12, 7, 8, 9, 8, 8, 6, 30, 70]),
                ("스킬", sr, [6, 24, 22, 9, 10, 12, 90]),
                ("증강", ar, [6, 22, 11, 80]),
                ("패시브", pr, [6, 22, 80]),
                ("부착물", xr, [20, 22, 60, 60, 60, 60, 60])])
    print(os.path.abspath(OUT), "맵", len(mr) - 1, "무기", len(wr) - 1, "스킬", len(sr) - 1, "증강", len(ar) - 1, "패시브", len(pr) - 1, "부착물", len(xr) - 1)


if __name__ == "__main__":
    main()
