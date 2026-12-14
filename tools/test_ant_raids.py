"""Ant Colony tests, part 4: raids (design/ant_raids.md, section 9).

Same set-up as tools/test_ant_jobs.py: a throw-away flat world, the Beta APIs experiment and a GameTest
simulated player ("Tester", in creative so raiders leave it alone) with a colony dug into a dirt hill.

Usage: python tools/test_ant_raids.py [server-folder] [port] [slices]
    slices: any of 1 2 3 4 5 6 7 (default: all), e.g.  python tools/test_ant_raids.py server_cow 19350 4 5
      1 one raid from alarm to prizes   2 losing gently, fallen ants   3 surprise raids   4 thieves
      5 the army and spiders            6 the Alarm Scent              7 the antlion and the anteater
A full run takes about 12 minutes.

Things to keep in mind:
  - the colony's clock is stopped ("debug fast 0"), so no eggs, mess or surprise raids get in the way;
    the raid itself runs on real time (two thinks a second)
  - "raid wave" skips ahead: it removes the wave's raiders, or ends a wait
  - "debug rset NAME value" changes one of the R numbers at the top of scripts/raids.js until the server stops
  - stay on the hill: it has a ticking area; mobs elsewhere freeze when the simulated player leaves
"""
import sys
import time

from ant_bds import AntServer

args = sys.argv[1:]
SERVER = args[0] if args else "server_cow"
PORT = int(args[1]) if len(args) > 1 else 19350
SLICES = [int(a) for a in args[2:]] or [1, 2, 3, 4, 5, 6, 7]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    line = f"[{'PASS' if ok else 'FAIL'}] {name} {detail if not ok or detail and len(str(detail)) < 90 else ''}"
    print(line.encode("ascii", "backslashreplace").decode(), flush=True)      # (the Windows console cannot print arrows)


def dbg(s, text, wait=0.4):
    s.cmd(f"scriptevent ants:debug {text} Tester")
    s.wait(wait)


def raid_cmd(s, text, wait=0.8):
    s.cmd(f"scriptevent ants:raid {text} Tester")
    s.wait(wait)


def raid(s):
    return s.dump()["raid"]


def jobs(s):
    return s.dump()["jobs"]


def food(s):
    return s.dump()["colony"]["food"]


def points(s):
    return s.dump()["points"]["points"]


def until(s, seconds, fn, every=1.0):
    """Poll fn() until it returns something true; that value, or None when time runs out."""
    end = time.time() + seconds
    while True:
        v = fn()
        if v:
            return v
        if time.time() >= end:
            return None
        s.wait(every)


def state_is(s, state, seconds=20, **more):
    """Wait until the raid is in that state (and, with alive=n, has at least n raiders out)."""
    def ok():
        r = raid(s)
        return r if r["state"] == state and r["alive"] >= more.get("alive", 0) and r["queued"] <= more.get("queued", 99) else None
    return until(s, seconds, ok, 0.5)


def stand(s, x, y, z, yaw=None):
    s.js(f"P.Tester.teleport({{x: {x}, y: {y}, z: {z}}})")
    if yaw is not None:
        s.js(f"P.Tester.setRotation({{x: 0, y: {yaw}}})")
    s.wait(0.6)


def hatch(s, want):
    """Make sure the colony has `want` workers."""
    for _ in range(12):
        have = len(jobs(s)["ants"])
        if have >= want:
            return have
        dbg(s, "hatch", 0.6)
    return len(jobs(s)["ants"])


def calm(s):
    """No raid, no raiders, a rested colony."""
    raid_cmd(s, "clear", 1.5)
    # ants that fell in the last raid are back 10 seconds after it: wait for them, or hatch() counts too few,
    # hatches a replacement, and the colony ends up with seven workers (and a bigger antlion in slice 7)
    until(s, 14, lambda: raid(s)["fallen"] == 0, 1)


class Nest:
    def __init__(self, record):
        self.c, self.f, self.rt = record["c"], record["f"], record["r"]
        self.exit, self.pile = record["exit"], record["pile"]
        self.door = (self.exit["x"] + 0.5, self.exit["z"] + 0.5)


def far_from_door(s, n):
    return s.js(f"flatTo({n.door[0]}, {n.door[1]})")


# ---------------------------------------------------------------- slice 1: one raid, alarm to prizes
def slice1(s, n):
    hatch(s, 6)
    dbg(s, "set food 30")
    before = {a["id"]: a["job"] for a in jobs(s)["ants"]}
    ants = len(before)
    check("the colony has six workers with jobs", ants == 6 and None not in before.values(), before)
    p0, f0 = points(s), food(s)

    raid_cmd(s, "start scouts")
    r = raid(s)
    check("'raid start scouts': the alarm sounds (warning), raiders are trap-jaw ants", r["state"] == "warning" and r["sp"] == "trapjaw", r)
    check("every ant is rallied at once", r["rallied"] == ants and s.js("tagged('ants_rally')") == ants, r["rallied"])
    check("the queen is healed to full for the fight", r["queen"] == r["queen_max"] == 80, r["queen"])
    at_door = until(s, 10, lambda: all(d <= 6 and y >= n.exit["y"] - 2.5 for d, y in far_from_door(s, n)), 0.5)
    check("within 10 seconds every ant is at the nest door", at_door, far_from_door(s, n))
    check("their jobs are not forgotten during the alarm", {a["id"]: a["job"] for a in jobs(s)["ants"]} == before)

    r = state_is(s, "wave", 15, alive=3)
    check("after the warning wave 1 appears: 3 scouts for a colony of 6", r and r["alive"] == 3 and r["wave"] == 1 and r["waves"] == 2, r)
    rs = s.js("raiders()")
    check("raiders are ants:ant in family ant_raider, trap-jaw kind (7), tagged",
          len(rs) == 3 and all(x[1] == "ant" and x[6] == 7 and x[7] for x in rs), rs)
    spots = (r or {}).get("spots", [])
    dists = [((x - n.door[0]) ** 2 + (z - n.door[1]) ** 2) ** 0.5 for x, y, z in spots]
    check("they appear 8-16 blocks from the door, on the hill top", spots and all(8 <= d <= 16.5 and y == n.exit["y"] for d, (x, y, z) in zip(dists, spots)),
          [round(d, 1) for d in dists])
    s.wait(0.8)      # (the last scout only just appeared; its health is trimmed a few ticks later)
    hp = [x[5] for x in s.js("raiders()")]
    check("scouts are a bit weaker than a worker (6 of 9 health)", all(h <= 6 for h in hp), hp)

    def fight():
        r = raid(s)
        return r["killed"] > 0 or any(x[5] < 6 for x in s.js("raiders()")) or len(jobs(s)["ants"]) < ants
    check("raiders and defenders fight each other", until(s, 30, fight, 1))
    line = raid(s)["status"]
    check("the raid line says wave, raiders left and the queen's health", "wave 1/2" in line and "left" in line and "Queen" in line, line)

    raid_cmd(s, "wave", 1.2)
    check("wave beaten: a short lull", raid(s)["state"] == "lull", raid(s)["state"])
    raid_cmd(s, "wave", 1.5)
    r = state_is(s, "wave", 10, alive=4, queued=0)
    check("wave 2 is bigger: 4 scouts", r and r["wave"] == 2 and r["alive"] == 4, r)
    lost_ants = ants - len(jobs(s)["ants"])
    raid_cmd(s, "wave", 1.5)
    r = raid(s)
    check("last wave beaten: the raid is won", r["state"] == "idle" and r["last"] == "won", r)
    s.wait(1)
    got = points(s) - p0
    check("winning pays 30 Ant Points (plus a little for each fight the ants won)", 30 <= got <= 30 + 2 * 7 + 10, got)
    check("...and 8 food straight into the store", food(s) == f0 + 8, (f0, food(s)))
    inv = s.js("inv(P.Tester)")
    check("...and the Trap-Jaw Trophy", inv.count("ants:trophy_scouts") == 1, inv)
    r = raid(s)
    check("the next raid is unlocked (level 2) and the win is written down", r["level"] == 2 and r["log"]["won"] == {"scouts": 1}, r["log"])
    check("the next surprise raid is 10-15 minutes away", 600 <= r["timer"] <= 900, r["timer"])
    check("no raider is left", s.js("raiders()") == [])
    s.wait(2)
    d = jobs(s)
    check("the alarm is over: nobody is rallied, every ant is back on its own job",
          s.js("tagged('ants_rally')") == 0 and all(before[a["id"]] == a["job"] for a in d["ants"]), d["ants"])
    crew = s.js("crew()")
    # (2 seconds on, a quick ant is already on the next step of its job: that is fine)
    check("...and working at it (a job step, not standing about)", all((c[2] >= 1) == (c[1] != 0) for c in crew), [c[1:3] for c in crew])
    if lost_ants:
        s.wait(11)
        check(f"the {lost_ants} ant(s) that fell are back", len(jobs(s)["ants"]) == ants, len(jobs(s)["ants"]))
    f1 = food(s)
    check("a gatherer brings food home again within 100 seconds", until(s, 100, lambda: food(s) > f1, 3), food(s))

    # winning again: points and food, but only one trophy
    p1, f1 = points(s), food(s)
    raid_cmd(s, "start scouts")
    raid_cmd(s, "win", 1.5)
    inv = s.js("inv(P.Tester)")
    check("a second win pays again but gives no second trophy", points(s) - p1 >= 30 and food(s) >= f1 + 8 and inv.count("ants:trophy_scouts") == 1,
          (points(s) - p1, food(s) - f1, inv))

    # stopping
    raid_cmd(s, "start scouts")
    raid_cmd(s, "wave", 1.5)
    state_is(s, "wave", 10, alive=2)
    raid_cmd(s, "stop", 1.5)
    r = raid(s)
    check("'raid stop': cancelled, raiders gone, nothing won or lost", r["state"] == "idle" and r["last"] == "cancelled" and s.js("raiders()") == [] and r["timer"] == 180, r)
    s.wait(1)
    check("...and the ants stand down", s.js("tagged('ants_rally')") == 0)

    # a raider without a raid does not hang around
    y = n.exit["y"]
    lost = s.js(f"mk('ghost', {n.door[0] + 6}, {y}, {n.door[1] + 3}, 'raider')")
    s.js(f"E('{lost}').addTag('ants_raider')")
    check("a raider that belongs to no raid is cleared away within 15 seconds", until(s, 15, lambda: s.js(f"st('{lost}')") is None, 1))


# ---------------------------------------------------------------- slice 2: losing gently, fallen ants
def slice2(s, n):
    calm(s)
    hatch(s, 6)
    dbg(s, "set food 30")
    s.cmd("damage @e[type=ants:queen] 20")
    s.wait(0.6)
    check("only raiders can hurt the queen (the damage command does nothing)", raid(s)["queen"] == 80, raid(s)["queen"])

    raid_cmd(s, "start scouts")
    raid_cmd(s, "wave", 1.5)
    r = state_is(s, "wave", 10, alive=1)
    raider = r["raiders"][0]["id"]
    queen = s.js("queen().id")
    after = s.js(f"bite('{queen}', '{raider}', 20)")
    check("a raider's bite does hurt her", after == 60, after)
    s.wait(1)
    check("...and at 75% health the raid goes on", raid(s)["state"] == "wave")
    s.js(f"bite('{queen}', '{raider}', 30)")
    s.wait(1)
    r = raid(s)
    check("queen down to 40%: the raid ends at once, lost", r["state"] == "idle" and r["last"] == "lost", (r["state"], r["last"]))
    check("...she is healed to 60% and shielded", r["queen"] >= 48 and s.js(f"fx('{queen}', 'resistance')") > 0, r["queen"])
    check("...every raider is gone", s.js("raiders()") == [])
    check("...the raiders took a quarter of the food (at most 8), 22 left", food(s) == 22, food(s))
    check("...and the next surprise raid is at least 15 minutes away", r["timer"] >= 900, r["timer"])
    after = s.js(f"bite('{queen}', '{queen}', 5)")
    s.cmd("effect @e[type=ants:queen] clear")

    # a loss never empties the store
    dbg(s, "set food 6")
    raid_cmd(s, "start scouts")
    raid_cmd(s, "lose", 1.2)
    check("a lost raid never takes the store below 5 food", food(s) == 5, food(s))
    s.cmd("effect @e[type=ants:queen] clear")

    # two losses in a row: the next raid is smaller
    raid_cmd(s, "start scouts")
    r = raid(s)
    check("after two losses in a row the raid is smaller (mercy 0.7)", r["mercy"] == 0.7 and r["log"]["streak"] == -2, (r["mercy"], r["log"]))
    raid_cmd(s, "wave", 1.5)
    r = state_is(s, "wave", 10, alive=2, queued=0)
    check("...2 scouts instead of 3", r and r["alive"] == 2, r and r["alive"])

    # ants that fall come back
    before = sorted(a["job"] for a in jobs(s)["ants"])
    ids = [a["id"] for a in jobs(s)["ants"]]
    for a in ids[:2]:
        s.js(f"E('{a}').kill()")
    s.wait(1)
    r = raid(s)
    check("two workers fall in the raid", r["fallen"] == 2 and len(jobs(s)["ants"]) == len(ids) - 2, r["fallen"])
    raid_cmd(s, "win", 1)
    s.wait(13)
    d = jobs(s)
    check("...and are back on their feet, with their old jobs, 10 seconds after it",
          len(d["ants"]) == len(ids) and sorted(a["job"] for a in d["ants"]) == before, sorted(a["job"] for a in d["ants"]))
    raid_cmd(s, "gentle off")
    raid_cmd(s, "start scouts")
    for a in [a["id"] for a in jobs(s)["ants"]][:2]:
        s.js(f"E('{a}').kill()")
    s.wait(1)
    raid_cmd(s, "win", 1)
    s.wait(13)
    check("with 'gentle off' fallen ants stay gone", len(jobs(s)["ants"]) == len(ids) - 2, len(jobs(s)["ants"]))
    raid_cmd(s, "gentle on")


# ---------------------------------------------------------------- slice 3: surprise raids
def slice3(s, n):
    calm(s)
    hatch(s, 6)
    dbg(s, "rset WARNING 3")
    x, y, z = n.door[0], n.exit["y"], n.door[1]
    stand(s, x + 2, y, z - 3)
    raid_cmd(s, "off")
    raid_cmd(s, "due")
    s.wait(12)
    check("surprise raids switched off: a due raid does not start", raid(s)["state"] == "idle" and raid(s)["on"] is False)
    raid_cmd(s, "on")
    dbg(s, "rset MIN_ANTS 9")
    s.wait(12)
    check("a colony that is too small is left alone", raid(s)["state"] == "idle")
    dbg(s, "rset MIN_ANTS 4")
    # the owner is 45 blocks from the door: no raid yet
    stand(s, x - 45, -60, z)
    raid_cmd(s, "due")
    s.wait(12)
    check("a due raid waits while the owner is more than 40 blocks from the door", raid(s)["state"] == "idle" and raid(s)["timer"] == 0, raid(s)["timer"])
    stand(s, x + 2, y, z - 3)
    r = until(s, 16, lambda: (lambda r: r if r["state"] != "idle" else None)(raid(s)), 1)
    check("...and starts within 15 seconds of the owner coming home", r and r["by"] == "auto" and r["type"] == "scouts", r)

    # the compass on the raid line
    stand(s, x - 20, y, z, yaw=180)       # 20 blocks west of the door, looking north
    arrow = raid(s)["compass"]
    check("far from the door the raid line points the way home (nest to the east = arrow right)", "→" in arrow and "nest 20" in arrow, repr(arrow))
    stand(s, x + 2, y, z - 3)
    check("...and no arrow when you are there", raid(s)["compass"] == "", repr(raid(s)["compass"]))

    # tunnel home
    stand(s, x - 18, y, z + 6)
    raid_cmd(s, "home", 1.2)
    here = s.js("v3(P.Tester.location)")
    check("'Tunnel home!' puts the player beside the trail mark", abs(here[0] - x) <= 3.5 and abs(here[2] - z) <= 3.5, here)

    # the owner walks off: the raiders give up
    dbg(s, "rset OWNER_FAR_SECONDS 4")
    stand(s, x, -60, z - 100 + 0.0)
    r = until(s, 12, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 1)
    stand(s, x + 2, y, z - 3)
    s.wait(2)
    r = raid(s)
    check("owner 100 blocks away: the raid is cancelled", r["state"] == "idle" and r["last"] == "cancelled", (r["state"], r["last"]))
    dbg(s, "rset OWNER_FAR_SECONDS 30")
    dbg(s, "rset WARNING 15")
    check("...and nobody stays rallied", until(s, 8, lambda: s.js("tagged('ants_rally')") == 0, 1))


# ---------------------------------------------------------------- slice 4: thieves
def slice4(s, n):
    calm(s)
    hatch(s, 6)
    dbg(s, "set food 30")
    raid_cmd(s, "start thieves")
    r = raid(s)
    check("thieves: ghost ants, and they may take 9 of 30 food", r["sp"] == "ghost" and r["limit"] == 9, (r["sp"], r["limit"]))
    raid_cmd(s, "wave", 1.5)
    r = state_is(s, "wave", 10, alive=4, queued=0)
    check("wave 1: 4 thieves for a colony of 6", r and r["alive"] == 4, r and r["alive"])
    if r and r["raiders"]:
        # (six defenders at the door often beat every thief before one gets in: one thief is too tough for them,
        #  so the checks below do not hang on how that fight goes)
        s.js(f"E('{r['raiders'][0]['id']}').addEffect('resistance', 1500, {{amplifier: 255, showParticles: false}})")

    def carrying():
        r = raid(s)
        loot = [x for x in r["raiders"] if x["loot"]]
        return (r, loot) if loot else None
    got = until(s, 75, carrying, 1)
    check("a thief reaches the food pile and grabs food", got, raid(s)["raiders"])
    if got:
        r, loot = got
        thief = loot[0]["id"]
        check("...2 food, and the store shrinks by what was stolen", loot[0]["loot"] == 2 and r["stolen"] % 2 == 0 and food(s) == 30 - raid(s)["stolen"], (r["stolen"], food(s)))
        st = s.js(f"st('{thief}')")
        check("...it shows the crumb in its jaws and heads for the door", st and st["carry"] == 1 and loot[0]["step"] == "out", st)
        stolen = raid(s)["stolen"]
        s.js(f"E('{thief}').kill()")
        s.wait(1)
        r = raid(s)
        check("beat a thief that carries food and the food comes back", r["stolen"] == stolen - 2 and food(s) == 30 - r["stolen"], (stolen, r["stolen"], food(s)))
    raid_cmd(s, "stop", 1.5)

    # they win when they got enough (thieves are hurried along so it does not depend on the fight)
    dbg(s, "rset THIEF_STUCK 2")
    dbg(s, "set food 14")
    raid_cmd(s, "start thieves")
    limit = raid(s)["limit"]
    raid_cmd(s, "wave", 1)
    r = until(s, 25, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 1)
    check("thieves that carry off enough food (4 of 14) win the raid", r and r["last"] == "lost" and limit == 4, (limit, r and r["last"]))
    check("...the store keeps the rest (10)", food(s) == 10, food(s))
    s.cmd("effect @e[type=ants:queen] clear")
    # nothing worth stealing
    dbg(s, "set food 5")
    dbg(s, "rset LULL 2")
    raid_cmd(s, "start thieves")
    raid_cmd(s, "wave", 1)
    r = until(s, 70, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 2)
    check("with only 5 food in the store thieves take nothing and the raid is won", r and r["last"] == "won" and food(s) >= 5 and r["log"]["won"].get("thieves") == 1,
          (r and r["last"], food(s)))
    dbg(s, "rset THIEF_STUCK 25")
    dbg(s, "rset LULL 10")


# ---------------------------------------------------------------- slice 5: the army, spiders
def slice5(s, n):
    calm(s)
    hatch(s, 6)
    dbg(s, "set food 30")
    dbg(s, "rset MAX_ANTS_AT_ONCE 4")
    raid_cmd(s, "start army")
    r = raid(s)
    check("the army: army ants, four waves", r["sp"] == "army" and r["waves"] == 4, (r["sp"], r["waves"]))
    raid_cmd(s, "wave", 1)
    seen, most = [], 0
    for _ in range(8):
        r = raid(s)
        most = max(most, r["alive"])
        seen.append((r["alive"], r["queued"]))
        s.wait(0.7)
    check("never more raider ants out at once than allowed (4 here); the rest wait", most <= 4 and seen[0][1] > 0, seen)
    check("the army marches in one column (everybody from the same spot)", all(x["spot"] == 0 for x in raid(s)["raiders"]))
    dbg(s, "rset MAX_ANTS_AT_ONCE 16")
    for _ in range(3):          # on to wave 4
        raid_cmd(s, "wave", 1.2)
        raid_cmd(s, "wave", 1.2)
    r = state_is(s, "wave", 15, alive=7, queued=0)
    rs = s.js("raiders()")
    captain = [x for x in rs if x[8] == "Army Ant Captain"]
    check("the last wave (4 of 4) brings 7 soldiers and their Captain", r and r["wave"] == 4 and len(rs) == 8 and len(captain) == 1, (r and r["wave"], len(rs)))
    if captain:
        check("the Captain is tough (Resistance) and strong (Strength)", s.js(f"fx('{captain[0][0]}', 'resistance')") and s.js(f"fx('{captain[0][0]}', 'strength')"))
    raid_cmd(s, "stop", 1.5)

    # spiders
    hard = s.js("String(mc.world.getDifficulty())")
    s.cmd("time set midnight")
    raid_cmd(s, "start spiders")
    raid_cmd(s, "wave", 1.5)
    r = state_is(s, "wave", 10, alive=1, queued=0)
    rs = s.js("raiders()")
    check(f"spider raid (difficulty {hard}): one real spider, tagged as a raider", r and len(rs) == 1 and rs[0][1] == "spider", rs)
    q0 = raid(s)["queen"]

    def bitten():
        rs = s.js("raiders()")
        return not rs or rs[0][5] < 16 or raid(s)["killed"] > 0
    check("the rallied ants go for the spider", until(s, 40, bitten, 1), s.js("raiders()"))
    check("...and the queen is never in danger from spiders", raid(s)["queen"] == q0)
    raid_cmd(s, "stop", 1.5)
    s.cmd("difficulty peaceful")
    s.wait(1)
    raid_cmd(s, "start spiders")
    check("on Peaceful a spider raid does not start", raid(s)["state"] == "idle")
    s.cmd(f"difficulty {hard.lower()}")
    s.cmd("time set noon")
    s.wait(1)


# ---------------------------------------------------------------- slice 6: the Alarm Scent
def slice6(s, n):
    calm(s)
    hatch(s, 6)
    x, y, z = n.door[0], n.exit["y"], n.door[1]
    before = {a["id"]: a["job"] for a in jobs(s)["ants"]}
    guards = sum(1 for j in before.values() if j == 1)
    stand(s, x + 9, y, z - 3)
    here = s.js("v3(P.Tester.location)")

    # the level 1 scent calls guards only
    s.cmd("scriptevent ants:points level scent 1 Tester")
    s.wait(0.6)
    s.cmd("scriptevent ants:points use scent Tester")
    s.wait(1)
    r = raid(s)
    check(f"Alarm Scent level 1 (16 blocks): only the guards answer ({guards})", guards >= 1 and r["called"] <= guards and s.js("tagged('ants_rally')") == r["called"],
          (guards, r["called"]))
    # the best one calls everybody
    raid_cmd(s, "alarm", 1)
    r = raid(s)
    check("the best scent calls every ant", r["called"] == len(before) and r["state"] == "idle", r["called"])

    def all_here():
        return all(abs(c[5] - here[0]) < 6 and abs(c[7] - here[2]) < 6 and abs(c[6] - here[1]) < 3 for c in s.js("crew()"))
    check("...and they come to the PLAYER, 9 blocks from the door (not to the door)", until(s, 30, all_here, 1), [c[5:8] for c in s.js("crew()")])
    some = next(iter(before))
    check("...running fast (Speed) and strong (Strength)", s.js(f"fx('{some}', 'speed')") == 2 and s.js(f"fx('{some}', 'strength')") == 1)
    done = until(s, 30, lambda: raid(s)["called"] == 0 and s.js("tagged('ants_rally')") == 0, 2)
    check("20 seconds later they stand down", done)
    s.wait(1)
    check("...and are back at their own jobs", {a["id"]: a["job"] for a in jobs(s)["ants"]} == before)

    # in a raid the scent means "charge!"
    raid_cmd(s, "start scouts")
    s.cmd("effect @e[type=ants:ant] clear")
    s.wait(0.5)
    raid_cmd(s, "alarm", 1)
    check("during a raid the scent makes every defender charge (Speed)", s.js(f"fx('{some}', 'speed')") >= 1 and raid(s)["called"] == 0)
    raid_cmd(s, "stop", 1.5)


# ---------------------------------------------------------------- slice 7: the antlion and the anteater
def slice7(s, n):
    calm(s)
    hatch(s, 6)
    dbg(s, "set food 30")
    if not s.js("!!mc.EntityTypes.get('ants:antlion') && !!mc.EntityTypes.get('ants:anteater')"):
        check("the boss animals are in the add-on", False, "ants:antlion / ants:anteater missing")
        return
    x, z = n.door
    raid_cmd(s, "start antlion")
    raid_cmd(s, "wave", 1.5)
    r = state_is(s, "wave", 10, alive=1, queued=0)
    rs = s.js("raiders()")
    check("antlion raid: one antlion", r and len(rs) == 1 and rs[0][1] == "antlion", rs)
    if rs:
        d = ((rs[0][2] - x) ** 2 + (rs[0][4] - z) ** 2) ** 0.5
        check("...8-10 blocks from the door, small one (60 health) for a small colony", 7 <= d <= 11 and rs[0][5] == 60, (round(d, 1), rs[0][5]))
        spot = rs[0][2:5]
        hp0 = sum(c for c in [1])

        def flicked():
            return s.js("ow.getEntities({type: 'ants:ant', tags: ['ants_colony']}).some(e => e.getEffect('slowness'))")
        check("it flicks sand at the defenders (they get slow feet)", until(s, 25, flicked, 0.5))
        s.wait(5)
        now = s.js("raiders()")
        check("...and never moves", (not now) or now[0][2:5] == spot, (spot, now and now[0][2:5]))
        check("the raid line shows the antlion's health", "Antlion" in raid(s)["status"], raid(s)["status"])
    dbg(s, "rset ANTLION_TIME 3")
    r = until(s, 12, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 1)
    check("an antlion nobody beats burrows away in the end (escaped)", r and r["last"] == "escaped", r and r["last"])
    dbg(s, "rset ANTLION_TIME 180")

    dbg(s, "set food 30")
    raid_cmd(s, "start anteater")
    raid_cmd(s, "wave", 1.5)
    r = state_is(s, "wave", 10, alive=1, queued=0)
    rs = s.js("raiders()")
    check("anteater raid: one anteater", r and len(rs) == 1 and rs[0][1] == "anteater", rs)
    if rs:
        boss = rs[0][0]
        near = until(s, 45, lambda: (lambda p: p and ((p[0][2] - x) ** 2 + (p[0][4] - z) ** 2) ** 0.5 <= 5)(s.js("raiders()")), 1)
        check("it walks to the nest door within 45 seconds", near, s.js("raiders()"))
        f0 = food(s)
        check("at the door it slurps food out of the store", until(s, 16, lambda: raid(s)["stolen"] >= 2, 1) and food(s) < f0, (raid(s)["stolen"], food(s)))
        max_hp = s.js(f"E('{boss}').getComponent('minecraft:health').effectiveMax")
        s.js(f"E('{boss}').getComponent('minecraft:health').setCurrentValue({max_hp * 0.1})")
        r = until(s, 6, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 0.5)
        check("at 15% health it has had enough and runs: the raid is won", r and r["last"] == "won", r and r["last"])
        check("...and the Anteater Claw trophy is yours", "ants:trophy_anteater" in s.js("inv(P.Tester)"))
    dbg(s, "rset ANTEATER_STAY 3")
    dbg(s, "set food 30")
    raid_cmd(s, "start anteater")
    raid_cmd(s, "wave", 1.5)
    r = until(s, 70, lambda: (lambda r: r if r["state"] == "idle" else None)(raid(s)), 2)
    check("left alone it goes away by itself after a while at the door (escaped)", r and r["last"] == "escaped", r and r["last"])
    dbg(s, "rset ANTEATER_STAY 120")


def main():
    with AntServer(SERVER, port=PORT) as s:
        try:
            errors = s.ant_errors()
            check("packs load with no content-log errors", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
            s.cmd("gamerule domobspawning false")
            s.cmd("time set noon")
            d = s.colony("Tester", "weaver")
            s.cmd("scriptevent ants:wild off Tester")
            s.js("P.Tester.setGameMode('Creative')")
            dbg(s, "fast 0")
            n = Nest(d["colony"]["nest"])
            s.wait(1)
            for number, fn in ((1, slice1), (2, slice2), (3, slice3), (4, slice4), (5, slice5), (6, slice6), (7, slice7)):
                if number in SLICES:
                    print(f"--- slice {number}", flush=True)
                    try:
                        fn(s, n)
                    except Exception as e:      # one broken slice should not hide the others
                        check(f"slice {number} ran to the end", False, repr(e)[:300])
            errors = s.ant_errors()
            check("no content-log errors during the tests", not errors, "\n   " + "\n   ".join(e[:260] for e in errors[:12]))
        finally:
            passed = sum(ok for _, ok in results)
            print(f"\nraids: {passed}/{len(results)} passed")
            for name, ok in results:
                if not ok:
                    print("   FAILED:", name)


if __name__ == "__main__":
    main()
