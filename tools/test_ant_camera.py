"""Ant Colony tests: the ant camera keeps out of the ground and out of walls.

The camera hangs on a stick behind the ant; scripts/camera.js shortens the stick when ground or a
wall is in the way. A server cannot see the picture, so this checks the arithmetic: where the far end
of the stick is (the add-on prints it in its debug dump) for an ant that looks up, stands with its
back to a wall, or walks through a low, narrow tunnel.

Usage: python tools/test_ant_camera.py [server-folder] [port]
A run takes about 2 minutes.

Things a server test cannot see (check these in the real game): that the picture really follows
(the camera sliding in and out smoothly enough, no flicker when it changes length).
"""
import math
import sys

from ant_bds import AntServer

args = sys.argv[1:]
SERVER = args[0] if args else "server_cow"
PORT = int(args[1]) if len(args) > 1 else 19350
results = []
X, Z = 110, 105            # where the ant stands: on the grass of the test hill (which is kept loaded)
EYE = [0.0]                # the height the simulated player looks from (set in main)


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)


def cam(s):
    return s.dump()["camera"]


def look(s, pitch, wait=0.8):
    """pitch: 0 = level, minus = up; always towards +z (so the camera is on the -z side).
    (setRotation does not last on a simulated player: its head swings back. lookAtLocation does.)"""
    r = math.radians(-pitch)
    s.js(f"P.Tester.lookAtLocation({{x: {X + 0.5}, y: {EYE[0] + 20 * math.sin(r)}, z: {Z + 0.5 + 20 * math.cos(r)}}})")
    s.wait(wait)


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")
            s.cmd("scriptevent ants:raid off Tester")
            ground = d["colony"]["nest"]["exit"]["y"]         # the top of the grass = where feet stand
            s.js(f"P.Tester.teleport({{x: {X + 0.5}, y: {ground}, z: {Z + 0.5}}})")
            s.wait(1)
            EYE[0] = s.js("P.Tester.getHeadLocation().y")

            # ---- open ground
            look(s, 0, wait=2.5)
            c = cam(s)
            check("on open ground, looking level, the camera is at its full distance (ant view: 2.2)",
                  c["view"] == "ant" and c["radius"] == 2.2 and c["preset"] == "ants:cam_220", c)
            check("...and sits just above the grass, behind the ant",
                  0.1 < c["at"]["y"] - ground < 0.6 and abs(c["at"]["z"] - (Z + 0.5 - 2.2)) < 0.05, c["at"])

            # ---- looking up: the old camera went under the grass here
            seen = {}
            for pitch in (-5, -10, -20, -35, -60, -89):
                look(s, pitch)
                c = cam(s)
                seen[pitch] = (c["radius"], round(c["at"]["y"] - ground, 3))
            check("looking up, the camera never goes under the ground (it stays 0.1 or more above the grass)",
                  all(h >= 0.1 for _, h in seen.values()), seen)
            check("...because it slides in towards the ant, further the more you look up",
                  [r for r, _ in seen.values()] == sorted((r for r, _ in seen.values()), reverse=True) and seen[-20][0] < 1.0 and seen[-89][0] <= 0.25, seen)
            look(s, 20, wait=3.5)
            c = cam(s)
            check("looking down again, it slides back out to the full distance", c["radius"] == 2.2, c)

            # ---- a wall behind the ant
            look(s, 0, wait=1)
            s.cmd(f"fill {X - 2} {ground} {Z - 2} {X + 2} {ground + 3} {Z - 2} stone")       # its near face is 1.5 behind the ant
            s.wait(1)
            c = cam(s)
            check("a wall 1.5 blocks behind the ant: the camera stays in front of it",
                  c["radius"] <= 1.3 and c["at"]["z"] > Z - 1 + 0.2, c)
            check("...and no closer to the ant than it needs to be", c["radius"] >= 0.9, c)
            s.cmd("scriptevent ants:cam far Tester")
            s.wait(1)
            c = cam(s)
            check("choosing the far view with the wall there does not put the camera behind the wall", c["view"] == "far" and c["at"]["z"] > Z - 1 + 0.2, c)
            s.cmd(f"fill {X - 2} {ground} {Z - 2} {X + 2} {ground + 3} {Z - 2} air")
            s.wait(4)
            c = cam(s)
            check("wall gone: the far view goes out to 4 blocks", c["radius"] == 4.0, c)
            s.cmd("scriptevent ants:cam close Tester")
            s.wait(1)
            check("the close view is 1.3 blocks", cam(s)["radius"] == 1.3, cam(s))
            s.cmd("scriptevent ants:cam ant Tester")
            s.wait(1)

            # ---- a tunnel one block high and one wide: there is room behind, so the camera must not come in
            s.cmd(f"fill {X - 1} {ground} {Z - 5} {X + 1} {ground + 1} {Z + 2} stone")
            s.cmd(f"fill {X} {ground} {Z - 5} {X} {ground} {Z + 2} air")
            look(s, 0, wait=3)
            c = cam(s)
            check("in a tunnel one block high and one wide the camera keeps its full distance", c["radius"] == 2.2, c)
            look(s, -30)
            c = cam(s)
            check("...and looking up in the tunnel it comes in, not through the floor", c["radius"] < 1.0 and c["at"]["y"] - ground > 0.04, c)
            s.cmd(f"fill {X - 1} {ground} {Z - 5} {X + 1} {ground + 1} {Z + 2} air")

            # ---- switching it off, and the human view
            s.cmd("scriptevent ants:cam pull off Tester")
            look(s, -30, wait=1)
            c = cam(s)
            check("'cam pull off' gives the old camera back (full distance whatever is behind)", c["radius"] == 2.2 and c["at"]["y"] < ground, c)
            s.cmd("scriptevent ants:cam pull on Tester")
            s.wait(1)
            c = cam(s)
            check("'cam pull on' switches it on again", c["radius"] < 1.0, c)
            s.cmd("scriptevent ants:cam human Tester")
            s.wait(1)
            c = cam(s)
            check("the normal Minecraft view has no ant camera", c["view"] == "human" and c["preset"] == "", c)
            s.cmd("scriptevent ants:cam ant Tester")
            look(s, 0, wait=2.5)
            check("...and the ant view comes back", cam(s)["radius"] == 2.2, cam(s))

            print("tps:", s.js("tps(5)", timeout=30))
            late = s.ant_errors()
            check("no script or content errors during the tests", not late, "\n   " + "\n   ".join(e[:260] for e in late[:12]))
        finally:
            (s.dir / "ant_camera_test.log").write_text("\n".join(s.log), encoding="utf-8")
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} passed")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
