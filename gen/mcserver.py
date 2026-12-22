"""Headless 26.3 test server: runs the built packs on a real dedicated server and feeds console commands.

Uses the vanilla 26.3 client jar from the Prism Launcher libraries (it contains the dedicated server).
No player joins, so only things that work from the console can be tested (functions, storage, scores,
blocks, predicates).

    python gen/mcserver.py script.txt [--fresh]

Script lines are console commands (no leading /). `#wait <seconds>` pauses. Output is printed.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time

PRISM = os.path.expandvars(r"%APPDATA%\PrismLauncher")
JAVA = os.path.join(PRISM, "java", "java-runtime-epsilon", "bin", "java.exe")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(os.environ.get("TEMP", ROOT), "tinp_server")
PACKS = ["There Is No Player_datapack.zip", "TINP_Timer_datapack.zip", "TINP_KillDeath_datapack.zip",
         "TINP_Shop_datapack.zip", "TINP_RandomTP_datapack.zip", "TINP_Zone_datapack.zip", "TINP_Bomb_datapack.zip",
         "TINP_Mode_datapack.zip", "TINP_MapSelect_datapack.zip", "TINP_Bot_datapack.zip",
         "TINP_Infection_datapack.zip", "TINP_Conquest_datapack.zip", "TINP_Defense_datapack.zip",
         "TINP_Variants_datapack.zip"]


def classpath():
    meta = json.load(open(os.path.join(PRISM, "meta", "net.minecraft", "26.3.json"), encoding="utf-8"))
    base = os.path.join(PRISM, "libraries")
    cp = []
    for lib in meta["libraries"]:
        g, a, v, *cls = lib["name"].split(":")
        if cls:
            continue
        p = os.path.join(base, *g.split("."), a, v, f"{a}-{v}.jar")
        if os.path.exists(p):
            cp.append(p)
    cp.append(os.path.join(base, "com", "mojang", "minecraft", "26.3", "minecraft-26.3-client.jar"))
    return ";".join(cp)


def prepare(fresh, edition=""):
    if fresh and os.path.isdir(RUN):
        shutil.rmtree(RUN)
    dp = os.path.join(RUN, "world", "datapacks")
    os.makedirs(dp, exist_ok=True)
    for z in os.listdir(dp):
        if z.endswith(".zip"):
            os.remove(os.path.join(dp, z))
    # --edition one|en|wp: every datapack zip of out/<edition> (gen/variants.py) instead of the normal ones
    if edition:
        src = os.path.join(ROOT, "out", edition)
        for z in sorted(os.listdir(src)):
            if z.endswith("_datapack.zip"):
                shutil.copy(os.path.join(src, z), os.path.join(dp, z))
        return _props()
    for z in PACKS:
        shutil.copy(os.path.join(ROOT, "out", z), os.path.join(dp, z))
    return _props()


def _props():
    with open(os.path.join(RUN, "eula.txt"), "w") as f:
        f.write("eula=true\n")
    with open(os.path.join(RUN, "server.properties"), "w") as f:
        f.write("online-mode=false\nlevel-name=world\nspawn-protection=0\nmax-players=2\n"
                "server-port=25599\nsync-chunk-writes=false\nview-distance=4\nsimulation-distance=4\n"
                "log-ips=false\npause-when-empty-seconds=-1\n")


def run(script, fresh=False, edition=""):
    prepare(fresh, edition)
    p = subprocess.Popen([JAVA, "-Xmx3G", "-cp", classpath(), "net.minecraft.server.Main", "--nogui"],
                         cwd=RUN, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace")
    lines = []
    ready = threading.Event()

    def reader():
        for ln in p.stdout:
            lines.append(ln.rstrip())
            print(ln.rstrip(), flush=True)
            if "Done (" in ln:
                ready.set()
    threading.Thread(target=reader, daemon=True).start()
    if not ready.wait(240):
        p.kill()
        raise SystemExit("server did not start")
    time.sleep(2)
    for cmd in script:
        cmd = cmd.strip()
        if not cmd or cmd.startswith("//"):
            continue
        if cmd.startswith("#wait"):
            time.sleep(float(cmd.split()[1]))
            continue
        print(">>> " + cmd, flush=True)
        p.stdin.write(cmd + "\n")
        p.stdin.flush()
        time.sleep(0.15)
    p.stdin.write("stop\n")
    p.stdin.flush()
    p.wait(120)
    return lines


if __name__ == "__main__":
    src = open(sys.argv[1], encoding="utf-8").read().splitlines()
    ed = sys.argv[sys.argv.index("--edition") + 1] if "--edition" in sys.argv else ""
    run(src, fresh="--fresh" in sys.argv, edition=ed)
