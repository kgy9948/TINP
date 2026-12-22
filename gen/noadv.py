"""Turns off every vanilla advancement (user request 2026-12-14), recipe unlocks included.

Each file in gen/vanilla_advancements.txt (all 1866 of data/minecraft/advancement in the 26.3 jar) is replaced by an
advancement with one `minecraft:impossible` criterion and no display: nothing can be earned, nothing shows in the
advancements screen, no toasts or chat messages. IRONSIGHT overrode vanilla advancements the same way
(reference: data/minecraft/advancement/adventure/arbalistic.json). TINP's own advancements (tinp namespace) are not
touched. A new Minecraft version may add advancements: refresh the list from its jar.
"""
import os

LIST = os.path.join(os.path.dirname(__file__), "vanilla_advancements.txt")
OFF = {"criteria": {"never": {"trigger": "minecraft:impossible"}}, "requirements": [["never"]]}


def names():
    with open(LIST, encoding="utf-8") as f:
        return [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]


def build(p):
    for n in names():
        p.json(f"data/minecraft/advancement/{n}.json", OFF)
