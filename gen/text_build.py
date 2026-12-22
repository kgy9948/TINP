"""Fast rebuild after editing only gen/text_override.txt (2026-12-24).

    python gen/text_build.py

The final editions (out/final/...) are made again from the zips already in out/ (made by the last full
`python gen/build.py`), with the texts of gen/text_override.txt. The generators run once without writing anything,
only so every translation key is known (the English edition needs them). If anything else in gen/ changed, run the
full build instead.
"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
t0 = time.time()
import build as B  # noqa: E402
from pack import Pack  # noqa: E402
import dp_core, dp_modes, dp_skills, dp_items, dp_augs, gimmicks, extra  # noqa: E402,F401

OUT = B.OUT
if not os.path.exists(os.path.join(OUT, "There Is No Player_resourcepack.zip")):
    raise SystemExit("run the full build first: python gen/build.py")
dp = Pack(tempfile.mkdtemp())
metas = []
for gen, i, th in B.map_sources():
    g, meta = gen(i, th)
    metas.append(meta)
dp_core.build(dp)
dp_modes.build(dp, metas)
dp_skills.build(dp)
dp_items.build(dp)
dp_augs.build(dp)
gimmicks.build(dp)
tmp_extra = tempfile.mkdtemp()
extra.build(tmp_extra, metas)             # the utility / mode packs register their texts too (written to a temp folder)
import variants  # noqa: E402
variants.make_final(OUT)
print("text build:", round(time.time() - t0, 1), "s")
