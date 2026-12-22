"""Resource pack: weapon/tool models from a colour palette, post-effect shaders, translations."""
import os
import hashlib
import io
import json
from PIL import Image, ImageDraw
from pack import RP_FORMAT, TITLE, SUBTITLE, VERSION
from weapons import ALL_WEAPONS as WEAPONS, TOOLS
import models
import skill_weapons
import skill_anim

# palette: 16 cells of 4x4 px in a 16x16 texture
PAL = [(28, 29, 33), (54, 57, 64), (96, 100, 108), (160, 164, 170),   # 0-3 metals
       (120, 78, 44), (74, 48, 30), (96, 104, 58), (176, 150, 104),    # 4-7 wood / olive / tan
       (196, 52, 52), (232, 128, 40), (236, 204, 64), (72, 168, 84),   # 8-11
       (64, 196, 212), (60, 104, 200), (150, 80, 200), (240, 244, 248)]  # 12-15
NAMES = dict(black=0, dark=1, gray=2, light=3, wood=4, dwood=5, olive=6, tan=7, red=8, orange=9, yellow=10,
             green=11, cyan=12, blue=13, purple=14, white=15)


def palette_png():
    im = Image.new("RGBA", (16, 16))
    px = im.load()
    for i, c in enumerate(PAL):
        cx, cy = (i % 4) * 4, (i // 4) * 4
        for dx in range(4):
            for dy in range(4):
                shade = 1.0 + (0.06 if (dx + dy) % 3 == 0 else 0) - (0.08 if dy == 3 else 0)
                px[cx + dx, cy + dy] = tuple(max(0, min(255, int(v * shade))) for v in c) + (255,)
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def uv(ci):
    cx, cy = (ci % 4) * 4, (ci // 4) * 4
    return [cx + 0.5, cy + 0.5, cx + 3.5, cy + 3.5]


def fit(E, lo=-16.0, hi=32.0):
    """26.3 rejects model elements outside -16..32: shift the whole model back inside on each axis."""
    for ax in range(3):
        mn = min(min(e["from"][ax], e["to"][ax]) for e in E)
        mx = max(max(e["from"][ax], e["to"][ax]) for e in E)
        d = (lo - mn) if mn < lo else (hi - mx) if mx > hi else 0
        if d:
            for e in E:
                e["from"][ax] = round(e["from"][ax] + d, 2)
                e["to"][ax] = round(e["to"][ax] + d, 2)
    return E


def box(f, t, col):
    faces = {d: {"uv": uv(col), "texture": "#p"} for d in ("north", "south", "east", "west", "up", "down")}
    return {"from": [round(v, 2) for v in f], "to": [round(v, 2) for v in t], "faces": faces}


DISPLAY = {
    "firstperson_righthand": {"rotation": [1.5, 3, 0], "translation": [0, 4.5, -2], "scale": [0.55, 0.55, 0.55]},
    "firstperson_lefthand": {"rotation": [1.5, 3, 0], "translation": [0, 4.5, -2], "scale": [0.55, 0.55, 0.55]},
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 1.5, -3], "scale": [0.6, 0.6, 0.6]},
    "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 1.5, -3], "scale": [0.6, 0.6, 0.6]},
    "gui": {"rotation": [15, -90, 0], "translation": [0, 0, 0], "scale": [0.42, 0.42, 0.42]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.3, 0.3, 0.3]},
    "fixed": {"rotation": [0, -90, 0], "translation": [0, 0, 0], "scale": [0.5, 0.5, 0.5]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.6, 0.6, 0.6]},
}

def tool_model(key):
    if key == "frag":
        return [box([6.5, 6, 6.5], [9.5, 10, 9.5], NAMES["olive"]), box([7.5, 10, 7.5], [8.5, 11, 8.5], NAMES["gray"])]
    if key == "smoke":
        return [box([6.8, 5, 6.8], [9.2, 11, 9.2], NAMES["gray"]), box([7.5, 11, 7.5], [8.5, 12, 8.5], NAMES["dark"])]
    if key == "flash":
        return [box([6.8, 5, 6.8], [9.2, 11, 9.2], NAMES["light"]), box([7.5, 11, 7.5], [8.5, 12, 8.5], NAMES["yellow"])]
    if key == "molotov":
        return [box([6.8, 4, 6.8], [9.2, 9, 9.2], NAMES["dwood"]), box([7.4, 9, 7.4], [8.6, 12, 8.6], NAMES["tan"]),
                box([7.6, 12, 7.6], [8.4, 13.5, 8.4], NAMES["orange"])]
    if key == "tknife":
        return [box([7.6, 7.6, 2], [8.4, 8.4, 7], NAMES["black"]),                 # handle
                box([7.2, 7.2, 7], [8.8, 8.8, 7.6], NAMES["gray"]),                # guard
                box([7.85, 7.4, 7.6], [8.15, 8.8, 14], NAMES["light"]),            # blade
                box([7.85, 7.7, 14], [8.15, 8.4, 15], NAMES["white"])]             # tip
    if key == "taxe":
        return [box([7.5, 7.5, 1], [8.5, 8.5, 13], NAMES["wood"]),                 # haft
                box([7.4, 7.4, 1], [8.6, 8.6, 2], NAMES["dwood"]),
                box([7.7, 8.5, 10], [8.3, 12.5, 13], NAMES["gray"]),              # head
                box([7.8, 12.5, 9.5], [8.2, 13.2, 13.5], NAMES["light"]),         # edge
                box([7.6, 6.8, 11], [8.4, 7.5, 12.5], NAMES["dark"])]             # back spike
    if key == "c4":
        return [box([5.5, 6, 5], [10.5, 8.5, 11], NAMES["olive"]), box([6.5, 8.5, 6], [9.5, 9.2, 8], NAMES["black"]),
                box([7.5, 8.5, 9], [8.5, 9.0, 10], NAMES["red"])]
    if key == "menu":
        return [box([5, 4, 7.5], [11, 12, 8.5], NAMES["dark"]), box([5.5, 4.5, 7.4], [10.5, 11.5, 7.5], NAMES["cyan"])]
    raise KeyError(key)


TOOL_DISPLAY = {
    "firstperson_righthand": {"rotation": [0, -20, 0], "translation": [1, 3, 0], "scale": [0.6, 0.6, 0.6]},
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.6, 0.6, 0.6]},
    "gui": {"rotation": [20, 30, 0], "translation": [0, 0, 0], "scale": [0.9, 0.9, 0.9]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.8, 0.8, 0.8]},
}


# ---------------------------------------------------------------- shaders
HEAD = """#version 330
#extension GL_ARB_separate_shader_objects : require

#include <minecraft:globals.glsl>

layout(std140) uniform SamplerInfo {
    vec2 OutSize;
    vec2 InSize;
};

layout(location = 0) in vec2 texCoord;
layout(location = 0) out vec4 fragColor;

uniform sampler2D InSampler;
"""

SHADERS = {
    "copy": """
void main() {
    fragColor = vec4(texture(InSampler, texCoord).rgb, 1.0);
}
""",
    # X-shaped hit marker; Cfg.Color, Cfg.Size
    "mark": """
layout(std140) uniform Cfg {
    vec4 Color;
    float Size;
};

float seg(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    float k = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * k);
}

void main() {
    vec3 col = texture(InSampler, texCoord).rgb;
    float u = max(OutSize.y / 1080.0, 0.5);
    vec2 q = abs((texCoord - 0.5) * OutSize);
    vec2 dir = vec2(0.70710678);
    float d = seg(q, dir * 9.0 * u * Size, dir * 22.0 * u * Size);
    float th = 1.8 * u * Size;
    col = mix(col, col * 0.2, (1.0 - smoothstep(th + 0.8, th + 2.6 * u, d)) * 0.6);
    col = mix(col, Color.rgb, (1.0 - smoothstep(th - 0.5, th + 0.5, d)) * Color.a);
    fragColor = vec4(col, 1.0);
}
""",
    # coloured screen-edge vignette; Cfg.Color, Cfg.Strength, Cfg.Pulse, Cfg.Desat
    "vignette": """
layout(std140) uniform Cfg {
    vec4 Color;
    float Strength;
    float Pulse;
    float Desat;
};

void main() {
    vec3 col = texture(InSampler, texCoord).rgb;
    float g = dot(col, vec3(0.2126, 0.7152, 0.0722));
    col = mix(col, vec3(g), Desat);
    vec2 d = (texCoord - 0.5) * vec2(OutSize.x / OutSize.y, 1.0);
    float r = length(d) / length(vec2(OutSize.x / OutSize.y, 1.0) * 0.5);
    float beat = 1.0 - Pulse + Pulse * (0.5 + 0.5 * sin(GameTime * 24000.0 * 0.35));
    float v = smoothstep(0.35, 1.05, r) * Strength * beat;
    col = mix(col, Color.rgb, clamp(v, 0.0, 1.0) * Color.a);
    fragColor = vec4(col, 1.0);
}
""",
    # optical zoom with a round scope mask and reticle; Cfg.Zoom, Cfg.Radius, Cfg.Reticle
    "scope": """
layout(std140) uniform Cfg {
    float Zoom;
    float Radius;
    vec4 Reticle;
};

void main() {
    float asp = OutSize.x / OutSize.y;
    vec2 c = texCoord - 0.5;
    vec2 d = c * vec2(asp, 1.0);
    float r = length(d);
    vec3 col = texture(InSampler, 0.5 + c / Zoom).rgb;
    float u = 1.0 / OutSize.y;
    float line = min(abs(d.x), abs(d.y));
    float rc = (1.0 - smoothstep(0.0, 1.6 * u, line)) * step(r, Radius * 0.95);
    float gapc = step(0.012, r);
    col = mix(col, Reticle.rgb, rc * gapc * Reticle.a);
    col = mix(col, Reticle.rgb, (1.0 - smoothstep(0.0, 2.5 * u, abs(r - 0.004))) * Reticle.a);
    float edge = smoothstep(Radius - 0.004, Radius + 0.004, r);
    col *= 1.0 - 0.35 * smoothstep(Radius * 0.6, Radius, r);
    col = mix(col, vec3(0.0), edge);
    fragColor = vec4(col, 1.0);
}
""",
    # 2026-12-16: red-dot / holo sight aim (t.scope 3): light zoom, small glowing dot, soft edge, no black mask;
    # Cfg.Zoom, Cfg.Size (dot radius in screen heights), Cfg.Dot
    "dot": """
layout(std140) uniform Cfg {
    float Zoom;
    float Size;
    vec4 Dot;
};

void main() {
    float asp = OutSize.x / OutSize.y;
    vec2 c = texCoord - 0.5;
    vec2 d = c * vec2(asp, 1.0);
    float r = length(d);
    vec3 col = texture(InSampler, 0.5 + c / Zoom).rgb;
    float u = 1.0 / OutSize.y;
    float pt = 1.0 - smoothstep(Size, Size + 1.5 * u, r);
    float glow = (1.0 - smoothstep(Size, Size * 3.0, r)) * 0.35;
    col = mix(col, Dot.rgb, clamp(pt + glow, 0.0, 1.0) * Dot.a);
    col *= 1.0 - 0.3 * smoothstep(0.45, 0.95, r);
    fragColor = vec4(col, 1.0);
}
""",
    # 2026-12-24 (attachments): holographic sight (t.scope 4): a light zoom, a red dot inside a thin ring, no mask
    "holo": """
layout(std140) uniform Cfg {
    float Zoom;
    float Size;
    float Ring;
    vec4 Dot;
};

void main() {
    float asp = OutSize.x / OutSize.y;
    vec2 c = texCoord - 0.5;
    vec2 d = c * vec2(asp, 1.0);
    float r = length(d);
    vec3 col = texture(InSampler, 0.5 + c / Zoom).rgb;
    float u = 1.0 / OutSize.y;
    float pt = 1.0 - smoothstep(Size, Size + 1.5 * u, r);
    float ring = 1.0 - smoothstep(0.0, 1.6 * u, abs(r - Ring));
    float glow = (1.0 - smoothstep(Size, Size * 3.0, r)) * 0.3;
    col = mix(col, Dot.rgb, clamp(pt + glow + ring * 0.85, 0.0, 1.0) * Dot.a);
    col *= 1.0 - 0.25 * smoothstep(0.5, 0.95, r);
    fragColor = vec4(col, 1.0);
}
""",
    # white-out for flashbangs; Cfg.Amount
    "flash": """
layout(std140) uniform Cfg {
    float Amount;
};

void main() {
    vec3 col = texture(InSampler, texCoord).rgb;
    col = mix(col, vec3(1.0, 1.0, 0.97), Amount);
    fragColor = vec4(col, 1.0);
}
""",
}


def post(shader, uniforms):
    fields = []
    for name, typ, val in uniforms:
        fields.append({"name": name, "type": typ, "value": val})
    return {
        "targets": {"swap": {}},
        "passes": [
            {"vertex_shader": "minecraft:core/screenquad", "fragment_shader": f"tinp:post/{shader}",
             "inputs": [{"sampler_name": "In", "target": "minecraft:main", "bilinear": True}],
             "output": "swap", "uniforms": {"Cfg": fields}},
            {"vertex_shader": "minecraft:core/screenquad", "fragment_shader": "tinp:post/copy",
             "inputs": [{"sampler_name": "In", "target": "swap"}], "output": "minecraft:main"}]}


POSTS = {
    "hit": post("mark", [("Color", "vec4", [1.0, 1.0, 1.0, 0.95]), ("Size", "float", 1.0)]),
    "head": post("mark", [("Color", "vec4", [1.0, 0.25, 0.2, 1.0]), ("Size", "float", 1.3)]),
    "kill": post("mark", [("Color", "vec4", [1.0, 0.1, 0.1, 1.0]), ("Size", "float", 1.8)]),
    "hurt": post("vignette", [("Color", "vec4", [0.8, 0.0, 0.0, 0.8]), ("Strength", "float", 1.2),
                              ("Pulse", "float", 0.0), ("Desat", "float", 0.0)]),
    "lowhp": post("vignette", [("Color", "vec4", [0.6, 0.0, 0.0, 0.9]), ("Strength", "float", 1.4),
                               ("Pulse", "float", 0.6), ("Desat", "float", 0.45)]),
    "scope": post("scope", [("Zoom", "float", 1.8), ("Radius", "float", 0.47),
                            ("Reticle", "vec4", [0.05, 0.05, 0.05, 0.9])]),
    "scope2": post("scope", [("Zoom", "float", 3.5), ("Radius", "float", 0.44),
                             ("Reticle", "vec4", [0.0, 0.0, 0.0, 1.0])]),
    "scope3": post("dot", [("Zoom", "float", 1.35), ("Size", "float", 0.0035),
                           ("Dot", "vec4", [1.0, 0.12, 0.1, 0.95])]),
    "flash": post("flash", [("Amount", "float", 0.92)]),
    # 2026-12-24: attachment optics (gen/attach.py OPTIC_SCOPE): holo 1.1x, 1.25x, 1.5x, 2x
    "scope4": post("holo", [("Zoom", "float", 1.1), ("Size", "float", 0.003), ("Ring", "float", 0.03),
                            ("Dot", "vec4", [1.0, 0.15, 0.12, 0.95])]),
    "scope5": post("scope", [("Zoom", "float", 1.25), ("Radius", "float", 0.48),
                             ("Reticle", "vec4", [0.05, 0.05, 0.05, 0.85])]),
    "scope6": post("scope", [("Zoom", "float", 1.5), ("Radius", "float", 0.47),
                             ("Reticle", "vec4", [0.05, 0.05, 0.05, 0.9])]),
    "scope7": post("scope", [("Zoom", "float", 2.0), ("Radius", "float", 0.46),
                             ("Reticle", "vec4", [0.0, 0.0, 0.0, 0.95])]),
    # 2026-12-24 (more attachments): 3x, 4x, 6x, 8x scopes and the reflex sight (1.15x, green dot)
    "scope8": post("scope", [("Zoom", "float", 3.0), ("Radius", "float", 0.45), ("Reticle", "vec4", [0.0, 0.0, 0.0, 1.0])]),
    "scope9": post("scope", [("Zoom", "float", 4.0), ("Radius", "float", 0.44), ("Reticle", "vec4", [0.0, 0.0, 0.0, 1.0])]),
    "scope10": post("scope", [("Zoom", "float", 6.0), ("Radius", "float", 0.43), ("Reticle", "vec4", [0.0, 0.0, 0.0, 1.0])]),
    "scope11": post("scope", [("Zoom", "float", 8.0), ("Radius", "float", 0.42), ("Reticle", "vec4", [0.0, 0.0, 0.0, 1.0])]),
    "scope12": post("dot", [("Zoom", "float", 1.15), ("Size", "float", 0.004), ("Dot", "vec4", [0.3, 1.0, 0.3, 0.95])]),
}


def pack_png():
    # 2026-12-16 (user request): the user's logo (light version) is the resource pack icon
    art = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "pack_resourcepack.png")
    if os.path.exists(art):
        return open(art, "rb").read()
    im = Image.new("RGBA", (128, 128), (14, 18, 24, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([10, 10, 117, 117], outline=(64, 196, 212, 255), width=4)
    d.line([36, 64, 92, 64], fill=(64, 196, 212, 255), width=4)
    d.line([64, 36, 64, 92], fill=(64, 196, 212, 255), width=4)
    d.ellipse([50, 50, 78, 78], outline=(240, 244, 248, 255), width=3)
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


# 2026-12-14 user request: no experience bar / locator bar (it shows where other players are). The datapack also
# sets gamerule locator_bar false and keeps every player at level 0 (no level number); these blank sprites make sure
# the bar is gone even when the gamerule is changed. Sizes / .mcmeta copied from the 26.3 client jar.
HUD_BLANK = {"experience_bar_background": (182, 5), "experience_bar_progress": (182, 5),
             "locator_bar_arrow_down": (7, 10), "locator_bar_arrow_up": (7, 10), "locator_bar_background": (12, 5),
             "locator_bar_dot/bowtie": (9, 9), "locator_bar_dot/default_0": (9, 9), "locator_bar_dot/default_1": (9, 9),
             "locator_bar_dot/default_2": (9, 9), "locator_bar_dot/default_3": (9, 9)}
HUD_ANIM = {"animation": {"frames": [{"index": 0, "time": 10}, {"index": 1, "time": 4}], "height": 5}}
# locator-bar edition (out/wp): gen/variants.py drops the locator_bar* blank sprites from its resource pack
# letters for the site waypoints (5x7, white with a dark outline; the waypoint colour tints the white)
LETTERS = {0: ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
           1: ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
           2: ["01111", "10000", "10000", "10000", "10000", "10000", "01111"]}


def site_styles(rp):
    for i, rows in LETTERS.items():
        img = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
        on = {(x + 2, y + 1) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "1"}
        for x, y in on:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= x + dx < 9 and 0 <= y + dy < 9 and (x + dx, y + dy) not in on:
                        img.putpixel((x + dx, y + dy), (20, 20, 20, 255))
        for x, y in on:
            img.putpixel((x, y), (255, 255, 255, 255))
        b = io.BytesIO()
        img.save(b, "PNG")
        rp.raw(f"assets/tinp/textures/gui/sprites/hud/locator_bar_dot/site_{i}.png", b.getvalue())
        rp.json(f"assets/tinp/waypoint_style/site_{i}.json", {"sprites": [f"tinp:site_{i}"]})
HUD_ANIM = {"animation": {"frames": [{"index": 0, "time": 10}, {"index": 1, "time": 4}], "height": 5}}
HUD_META = {"locator_bar_arrow_down": HUD_ANIM, "locator_bar_arrow_up": HUD_ANIM,
            "locator_bar_background": {"gui": {"scaling": {"type": "nine_slice", "width": 12, "height": 5,
                                                           "border": {"left": 5, "right": 5, "top": 1, "bottom": 1}}}}}
HUD_META = {"locator_bar_arrow_down": HUD_ANIM, "locator_bar_arrow_up": HUD_ANIM,
            "locator_bar_background": {"gui": {"scaling": {"type": "nine_slice", "width": 12, "height": 5,
                                                           "border": {"left": 5, "right": 5, "top": 1, "bottom": 1}}}}}


def hide_hud_bars(rp):
    for name, size in HUD_BLANK.items():
        b = io.BytesIO()
        Image.new("RGBA", size, (0, 0, 0, 0)).save(b, "PNG")
        rp.raw(f"assets/minecraft/textures/gui/sprites/hud/{name}.png", b.getvalue())
        if name in HUD_META:
            rp.json(f"assets/minecraft/textures/gui/sprites/hud/{name}.png.mcmeta", HUD_META[name])


def crosshair(rp):
    """2026-12-17 (user request: "기본 조준점을 + 가 아니라 [ ]"): the vanilla 15x15 crosshair sprite as [ ]"""
    im = Image.new("RGBA", (15, 15), (0, 0, 0, 0))
    px = [(3, y) for y in range(3, 12)] + [(11, y) for y in range(3, 12)] + \
         [(4, 3), (5, 3), (4, 11), (5, 11), (10, 3), (9, 3), (10, 11), (9, 11)]
    for xy in px:
        im.putpixel(xy, (255, 255, 255, 255))
    b = io.BytesIO()
    im.save(b, "PNG")
    rp.raw("assets/minecraft/textures/gui/sprites/hud/crosshair.png", b.getvalue())


def build(rp, lang):
    rp.json("pack.mcmeta", {"pack": {"description": [{"text": TITLE + " ", "color": "aqua", "bold": True},
                                                     {"text": f"{SUBTITLE} · v{VERSION} · guns, UI, screen effects", "color": "gray"}],
                                     "min_format": RP_FORMAT, "max_format": RP_FORMAT}})
    rp.raw("pack.png", pack_png())
    hide_hud_bars(rp)
    crosshair(rp)
    site_styles(rp)
    rp.raw("assets/tinp/textures/item/pal.png", palette_png())
    tex = {"p": "tinp:item/pal", "particle": "tinp:item/pal"}
    import arms_simple
    for w in WEAPONS:
        E = models.weapon_model(w)
        rp.json(f"assets/tinp/models/item/w/{w.key}.json",
                {"textures": models.textures(E), "elements": E, "display": arms_simple.wdisplay(w, DISPLAY)})
    # 2026-12-17 (reload animation copy): item definitions pick reload frames by the item's damage (gen/reload_anim.py)
    import reload_anim
    reload_anim.write_rp(rp, DISPLAY)
    import attach
    attach.write_items(rp)                       # 2026-12-24: attachment items (battle royale loot)
    # skill weapons (2026-12-14): the skill item shows the weapon
    for key in skill_weapons.BUILDERS:
        E = skill_weapons.model(key)
        rp.json(f"assets/tinp/models/item/sk/{key}.json", {"textures": models.textures(E), "elements": E, "display": DISPLAY})
        # 2026-12-17: F plays an animation (skill_anim: custom_model_data frames, no swap animation)
        rp.json(f"assets/tinp/items/sk/{key}.json", skill_anim.item_definition(key))
        for i, (E2, disp) in enumerate(skill_anim.frames(key, DISPLAY), 1):
            rp.raw(f"assets/tinp/models/item/skr/{key}/{i}.json",
                   json.dumps({"textures": models.textures(E2), "elements": E2, "display": disp},
                              ensure_ascii=False, separators=(",", ":")))
    # checkmate (skill 139): one item model per chess piece
    import skills_v11
    for c in skills_v11.CHESS:
        E = fit(skills_v11.chess_model(c[0]))
        rp.json(f"assets/tinp/models/item/sk/chess_{c[0]}.json", {"textures": models.textures(E), "elements": E, "display": TOOL_DISPLAY})
        rp.json(f"assets/tinp/items/sk/chess_{c[0]}.json", {"model": {"type": "minecraft:model", "model": f"tinp:item/sk/chess_{c[0]}"}})
    for key in [t[1] for t in TOOLS] + ["c4"]:
        rp.json(f"assets/tinp/models/item/t/{key}.json",
                {"textures": tex, "elements": fit(tool_model(key)), "display": TOOL_DISPLAY})
        rp.json(f"assets/tinp/items/t/{key}.json", {"model": {"type": "minecraft:model", "model": f"tinp:item/t/{key}"}})
    rp.json("assets/tinp/models/item/ui/menu.json", {"textures": tex, "elements": fit(tool_model("menu")), "display": TOOL_DISPLAY})
    rp.json("assets/tinp/items/ui/menu.json", {"model": {"type": "minecraft:model", "model": "tinp:item/ui/menu"}})
    for name, src in SHADERS.items():
        rp.raw(f"assets/tinp/shaders/post/{name}.fsh", HEAD + src)
    for name, obj in POSTS.items():
        rp.json(f"assets/tinp/post_effect/{name}.json", obj)
    ko = {k: v[0] for k, v in sorted(lang.items())}
    en = {k: v[1] for k, v in sorted(lang.items())}
    rp.json("assets/tinp/lang/ko_kr.json", ko)
    rp.json("assets/tinp/lang/en_us.json", en)
