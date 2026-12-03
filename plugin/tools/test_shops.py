"""Runs the shop scripts (CQSShopScript*, from CoopQuestSync.esp) against the model of the game in test_new_start.
A shop is public in the player's game while a door into it from outside is unlocked, and private once they are all
locked: the server's door schedule decides when a shop is open, not the owner's schedule in this game.

    python3 -I plugin/tools/test_shops.py mod/Content/CoopQuestSync.esp
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tes4
from test_new_start import Game, Script

JENSINE = "CQSPlace0002C166"          # ICMarketDistrictJensinesGoodasNewMerchandise
JENSINE_DOOR = "CQSRef0002C3D7"
THREE_BROTHERS = "CQSPlace0002C165"   # faction-owned (ThreeBrothersFaction)
LELLES = "CQSPlace0000A6BD"           # placeholder, replaced below by a shop with two doors
HOUSE = "CQSPlace0002C16A"            # never a shop: a cell nobody sells in


def main():
    plugin = tes4.load(sys.argv[1])
    texts = {r.edid: r.get("SCTX").decode("cp1252") for r in tes4.iter_records(plugin, want={"SCPT"})
             if r.edid and r.edid.startswith("CQSShopScript")}
    failures = []

    def check(label, ok, detail=""):
        print(("ok   " if ok else "FAIL ") + label + (f"  ({detail})" if detail and not ok else ""))
        if not ok:
            failures.append(label)

    text = "".join(texts.values())
    shops = re.findall(r"SetCellPublicFlag (CQSPlace\w+) 1", text)
    check("shop scripts in the plugin", bool(texts), len(texts))
    check("at least 60 shops", len(shops) >= 60, len(shops))
    check("each shop once", len(shops) == len(set(shops)))
    for name, cell in (("Jensine's", JENSINE), ("Three Brothers", THREE_BROTHERS)):
        check(f"{name} shop is watched", cell in shops)
    check("back rooms stay private (no upstairs or basement)",
          not any(c in text for c in ("CQSPlace0004A1E1",)))  # spot check only; the generator takes sellers' cells
    two = next((m.group(1), m.group(2), m.group(3)) for m in
               re.finditer(r"if (CQSRef\w+)\.GetLocked == 0 \|\| (CQSRef\w+)\.GetLocked == 0\r?\n.*?SetCellPublicFlag (CQSPlace\w+) 1", text, re.S))
    scripts = [Script(src) for src in texts.values()]

    def run(g, n=2):
        for _ in range(n):
            for s in scripts:
                s.run(g)

    g = Game()
    run(g)
    check("open door: public", g.public.get(JENSINE) == 1, g.public.get(JENSINE))
    calls = g.public_calls
    run(g, 3)
    check("flag set once, not every second", g.public_calls == calls, g.public_calls - calls)
    g.locked.add(JENSINE_DOOR)
    run(g)
    check("locked door: private", g.public.get(JENSINE) == 0)
    check("other shops untouched by that door", g.public.get(THREE_BROTHERS) == 1)
    g.locked.discard(JENSINE_DOOR)
    run(g)
    check("unlocked again: public", g.public.get(JENSINE) == 1)
    door_a, door_b, cell = two
    g.locked.add(door_a)
    run(g)
    check("two doors, one locked: still public", g.public.get(cell) == 1)
    g.locked.add(door_b)
    run(g)
    check("two doors, both locked: private", g.public.get(cell) == 0)
    # A new game (each join loads the start save): the flags come back from what the doors say.
    scripts = [Script(src) for src in texts.values()]
    g2 = Game()
    g2.locked.add(JENSINE_DOOR)
    run(g2)
    check("join at night: private", g2.public.get(JENSINE) == 0)
    print("all passed" if not failures else f"{len(failures)} failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
