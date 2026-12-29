"""Birthday parties: every now and then a birthday child comes to the park with friends and grown-ups. What happens is in
scripts/party.js; here are the numbers and words, the cake table with its balloons (a mob: no blocks, so nothing is left
behind), the slice of cake and the confetti. The paper hats and the birthday crown are bones of the guests (people.py).
"""
import json

from . import people
from . import slides_models as SM
from . import thrill_models as TM
from .common import grid, hexc, outline
from .plan import PAY
from .things import coasters as CO
from .things import slides as SL

TABLE, CAKE, CONFETTI = "park:party_table", "park:birthday_cake", "park:confetti"
PINATA, CANDY = "park:pinata", "park:party_candy"

PARTY = {
    "STARS": 1,             # parties come when the park has this many stars...
    "THINGS": 2,            # ...and this many things to do (the Check-In Station not counted)
    "FIRST": 120,           # seconds of play before the first party
    "EVERY": [270, 420],    # seconds from the end of one party to the next
    "KIDS": [3, 5],         # friends, besides the birthday child
    "GROWN_UPS": [2, 3],
    "AGES": [4, 10],
    "RING": 1.75,           # blocks from the middle of the table to where they stand
    "FROM": [5, 34],        # the table goes this many steps' walk from the Check-In Station
    "WAIT": 50,             # seconds they wait for a friend who does not turn up
    "BEAT": 8,              # ticks a beat of the song takes
    "EAT": 7,               # seconds of cake
    "STAY": 45,             # seconds the table stays after the party (time to get a slice yourself)
    "GIFT": 25 * PAY,       # dollars the family gives the park...
    "GIFT_STAR": 10 * PAY,  # ...and this many more for each star
    "MOOD": 95,
    # in a Party Room (things/partyroom.py) a party is bigger: these numbers instead of the ones above
    "ROOM": {
        "KIDS": [8, 11], "GROWN_UPS": [3, 4],
        "RING": 2.55, "SCALE": 1.4,      # a giant cake, and a wider ring round it
        "FIRST": 40,                     # seconds until the first party after the room is built (at most)
        "EVERY": [200, 300],
        "WAIT": 70,
        "TIMES": 3,                      # the family's present is this many times as big
        "HITS": 9,                       # hits until the pinata bursts (the birthday child hits it every HIT ticks; players help)
        "HIT": 26,
        "SWEETS": 14,                    # sweets that fall out of it
    },
}
NAMES = ["Mia", "Leo", "Zoe", "Max", "Ruby", "Sam", "Ella", "Finn", "Lily", "Noah", "Ivy", "Theo", "Rosie", "Kai", "Maya", "Oscar",
         "Luna", "Hugo", "Nora", "Jack", "Ada", "Felix", "Poppy", "Ravi", "Yuki", "Omar", "Sofia", "Tom", "Amara", "Diego"]
# the song: a line's words, then its notes [semitones above the first note, beats]
SONG = [
    ["Happy birthday to you!", [[0, .75], [0, .25], [2, 1], [0, 1], [5, 1], [4, 2]]],
    ["Happy birthday to you!", [[0, .75], [0, .25], [2, 1], [0, 1], [7, 1], [5, 2]]],
    ["Happy birthday, dear {name}!", [[0, .75], [0, .25], [12, 1], [9, 1], [5, 1], [4, 1], [2, 2]]],
    ["Happy birthday to you!", [[10, .75], [10, .25], [9, 1], [5, 1], [7, 1], [5, 2]]],
]
SONG_LOW = -4               # the first note, in semitones from the note block's middle note
SAYS = {
    "come": ["Party time!", "I can't wait for the cake!", "Where's the cake?", "Yippee!", "A pool party!"],
    "me": ["It's my birthday!", "I'm {age} today!", "This is the best birthday ever!"],
    "blow": ["Make a wish!", "Blow out the candles!"],
    "cheer": ["Hooray!", "Hip hip hooray!", "Yay!", "Happy birthday!"],
    "cake": ["Yum, cake!", "Can I have the piece with the sprinkles?", "Mmm!", "More, please!", "Delicious!"],
    "pinata": ["Hit it!", "Harder!", "My turn, my turn!", "Go go go!", "It's wobbling!"],
    "sweets": ["SWEETS!", "It's raining candy!", "Mine! Mine! Mine!", "Hooray!"],
    "go": ["Let's go on the rides!", "Who's coming swimming?", "Last one in is a jellyfish!"],
}


# ---------------------------------------------------------------- the table
def table_bones():
    """In blocks from the middle of the table on the ground."""
    B = lambda *a: (*a[:6], hexc(a[6]))
    cloth, dots = "ff7fb8", "ffffff"
    table = [B(-.12, 0, -.12, .12, .75, .12, "8a6a48"), B(-.5, 0, -.5, .5, .08, .5, "8a6a48"),
             B(-.95, .75, -.95, .95, .87, .95, cloth),
             B(-.95, .45, -.97, .95, .76, -.93, cloth), B(-.95, .45, .93, .95, .76, .97, cloth),
             B(-.97, .45, -.95, -.93, .76, .95, cloth), B(.93, .45, -.95, .97, .76, .95, cloth)]
    for i in range(5):                                             # white dots on the cloth
        v = -.76 + i * .36
        table += [B(v, .56, -.99, v + .1, .66, -.95, dots), B(v, .56, .95, v + .1, .66, .99, dots),
                  B(-.99, .56, v, -.95, .66, v + .1, dots), B(.95, .56, v, .99, .66, v + .1, dots)]
    cake = [B(-.5, .87, -.5, .5, .91, .5, "f4f4f4"),                # the plate
            B(-.42, .91, -.42, .42, 1.2, .42, "f6c98a"), B(-.44, 1.14, -.44, .44, 1.23, .44, "fff4fb"),
            B(-.25, 1.23, -.25, .25, 1.46, .25, "ffb3d6"), B(-.27, 1.41, -.27, .27, 1.49, .27, "fff4fb")]
    for i, c in enumerate(("e8463c", "ffd23f", "3fae4a", "3f8fe0", "b07ae8")):
        v = -.4 + i * .18
        cake += [B(v, 1.0, -.45, v + .07, 1.07, -.42, c), B(v, 1.0, .42, v + .07, 1.07, .45, c),
                 B(-.45, 1.0, v, -.42, 1.07, v + .07, c), B(.42, 1.0, v, .45, 1.07, v + .07, c)]
    spots = ((-.17, -.17), (.17, -.17), (0, 0), (-.17, .17), (.17, .17))
    for (x, z), c in zip(spots, ("3f8fe0", "e8463c", "ffd23f", "3fae4a", "b07ae8")):
        cake.append(B(x - .03, 1.49, z - .03, x + .03, 1.68, z + .03, c))
    flames = [b for x, z in spots for b in (B(x - .04, 1.69, z - .04, x + .04, 1.77, z + .04, "ffb01f"), B(x - .02, 1.77, z - .02, x + .02, 1.83, z + .02, "fff2a0"))]
    gifts = []
    for x, z, s, c, r in ((-.72, -.7, .19, "3f8fe0", "ffd23f"), (.7, .72, .17, "3fae4a", "ffffff"), (.72, -.68, .15, "b07ae8", "ff7fb8")):
        gifts += [B(x - s, .87, z - s, x + s, .87 + 1.7 * s, z + s, c), B(x - s - .01, .87, z - .04, x + s + .01, .88 + 1.7 * s, z + .04, r),
                  B(x - .04, .87, z - s - .01, x + .04, .88 + 1.7 * s, z + s + .01, r), B(x - .08, .88 + 1.7 * s, z - .05, x + .08, .95 + 1.7 * s, z + .05, r)]
    bones = [TM.bone("table", boxes=table + gifts), TM.bone("cake", "table", boxes=cake), TM.bone("flames", "table", boxes=flames)]
    # a bunch of three balloons tied to two corners of the table
    for name, x, z, cols in (("balloons_a", -.72, .72, ("e8463c", "ffd23f", "3f8fe0")), ("balloons_b", .72, .72, ("3fae4a", "ff7fb8", "b07ae8"))):
        bx = []
        for i, (dx, dz, h) in enumerate(((-.3, 0, 2.35), (.3, .1, 2.5), (0, -.25, 2.85))):
            bx += [B(x + dx / 2 - .012, .87, z + dz / 2 - .012, x + dx / 2 + .012, h, z + dz / 2 + .012, "f4f4f4"),
                   B(x + dx - .2, h + .05, z + dz - .2, x + dx + .2, h + .55, z + dz + .2, cols[i]),
                   B(x + dx - .15, h - .02, z + dz - .15, x + dx + .15, h + .62, z + dz + .15, cols[i]),
                   B(x + dx + .06, h + .36, z + dz - .215, x + dx + .13, h + .46, z + dz - .2, "ffffff")]
        bones.append(TM.bone(name, "table", pivot=(x, .87, z), boxes=bx))
    return bones


def pinata_bones():
    """A little donkey in stripes of paper, on a rope from the ceiling (3.8 blocks over its feet); it swings about the rope's end."""
    B = lambda *a: (*a[:6], hexc(a[6]))
    cols = ("e8463c", "ff8a2a", "ffd23f", "3fae4a", "3f8fe0", "b07ae8", "ff7fb8")
    body = [B(-.03, 1.15, -.03, .03, 3.8, .03, "e8d6b0")]
    for i, c in enumerate(cols):                                    # its body: seven stripes from front to back
        z = -.56 + i * .16
        body.append(B(-.3, .5, z, .3, 1.02, z + .16, c))
        body.append(B(-.33, .5, z, .33, .58, z + .08, c))
    for x in (-.28, .1):
        for z in (-.5, .34):
            body += [B(x, .2, z, x + .18, .5, z + .18, "ff7fb8"), B(x - .01, .1, z - .01, x + .19, .22, z + .19, "ffd23f")]
    body += [B(-.17, .85, -.78, .17, 1.35, -.5, "3f8fe0"), B(-.2, 1.2, -1.12, .2, 1.56, -.56, "ff7fb8"), B(-.21, 1.2, -1.16, .21, 1.4, -.94, "ffffff"),
             B(-.19, 1.56, -.74, -.07, 1.9, -.64, "3fae4a"), B(.07, 1.56, -.74, .19, 1.9, -.64, "3fae4a"),
             B(-.215, 1.42, -.9, -.19, 1.5, -.82, "26262c"), B(.19, 1.42, -.9, .215, 1.5, -.82, "26262c"),
             B(-.05, 1.02, -.62, .05, 1.66, -.46, "ffd23f"), B(-.05, .6, .56, .05, .98, .68, "ffd23f")]
    return [TM.bone("swing", pivot=(0, 3.8, 0), boxes=body)]


def candy_icon():
    return outline(grid([
        "................",
        "................",
        "................",
        "............r...",
        "...........rw...",
        "......rrr.rwr...",
        ".....rwwrrwr....",
        "....rwrrwwr.....",
        "....rwrrwwr.....",
        "....rrwwrrr.....",
        "...rwrrrrr......",
        "..rwr.rrr.......",
        "..wr............",
        "..r.............",
        "................",
        "................"], {"r": "ff5a9a", "w": "ffe3f0"}))


def cake_icon():
    return outline(grid([
        "................",
        "................",
        ".........r......",
        ".........wr.....",
        ".......wwwww....",
        ".....wwwwwwww...",
        "...wwwpwwwbwww..",
        "..wwwwwwwwwwww..",
        "..yyyyyyyyyyyw..",
        "..yyyyyyyyyyyw..",
        "..PPPPPPPPPPPw..",
        "..yyyyyyyyyyyw..",
        "..yyyyyyyyyyyw..",
        "..wwwwwwwwwwww..",
        "................",
        "................"], {"w": "fff4fb", "y": "f6c98a", "P": "ff7fb8", "r": "e8463c", "p": "ff7fb8", "b": "3f8fe0"}))


def confetti():
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": CONFETTI, "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/park/particle/party_paper"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 45},
            "minecraft:emitter_lifetime_once": {"active_time": 0.1},
            "minecraft:emitter_shape_sphere": {"radius": 0.4, "direction": [0, 1, 0]},
            "minecraft:particle_initial_speed": "math.random(2.0, 5.0)",
            "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-300, 300)"},
            "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.random(-3, 3)", -3.2, "math.random(-3, 3)"], "linear_drag_coefficient": 1.1},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.6, 2.8)"},
            "minecraft:particle_appearance_billboard": {
                "size": ["0.05 + v.particle_random_1 * 0.03", "0.035"], "facing_camera_mode": "rotate_xyz",
                "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_tinting": {"color": {"interpolant": "v.particle_random_3", "gradient": {
                "0.0": "#FFE8463C", "0.2": "#FFFFD23F", "0.4": "#FF3FAE4A", "0.6": "#FF3F8FE0", "0.8": "#FFB07AE8", "1.0": "#FFFF7FB8"}}}}}}


def build_pinata(pack, folder):
    pal = SM.Palette()
    geo, _ = TM.model("geometry.park.pinata", pinata_bones(), pal, reach=(2.5, 0, 4))
    pal.image().save(folder / "pinata.png")
    pack.json(pack.rp / "models/entity/pinata.geo.json", geo)
    mob = SL._mob(PINATA, (1.1, 1.6), props={"park:swing": {"type": "int", "range": [0, 1], "default": 0, "client_sync": True}})
    ent = mob["minecraft:entity"]
    ent["components"]["minecraft:interact"] = {"interactions": [{"on_interact": {
        "filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": "park:tapped"}, "interact_text": "action.park.pinata"}]}
    ent["events"] = {"park:tapped": {}}
    pack.json(pack.bp / "entities/pinata.json", mob)
    ctrl = "controller.render.park.pinata"
    pack.json(pack.rp / "animations/pinata.animation.json", {"format_version": "1.8.0", "animations": {"animation.park.pinata.swing": {"loop": True, "bones": {"swing": {
        "rotation": ["math.sin(q.life_time * 420) * (q.property('park:swing') ? 24 : 4)", "math.sin(q.life_time * 60) * 25", "math.sin(q.life_time * 300) * (q.property('park:swing') ? 14 : 3)"]}}}}})
    pack.json(pack.rp / "entity/pinata.entity.json", CO._client(PINATA, {"default": "textures/park/entity/pinata"}, "geometry.park.pinata", ctrl,
                                                                anims={"swing": "animation.park.pinata.swing"}, scripts={"animate": ["swing"]}))
    pack.json(pack.rp / "render_controllers/pinata.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {ctrl: {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    pack.lang(f"entity.{PINATA}.name", "Pi\u00f1ata")
    pack.lang("action.park.pinata", "Hit the pi\u00f1ata")
    pack.item(CANDY, "Pi\u00f1ata Sweet", icon=candy_icon(), stack=64, components=pack.food(2, saturation=0.3, seconds=0.8, always=True))


def build(pack):
    folder = pack.rp / "textures/park/entity"
    folder.mkdir(parents=True, exist_ok=True)
    pal = SM.Palette()
    geo, _ = TM.model("geometry.park.party_table", table_bones(), pal, reach=(2.2, 0, 3.6))
    pal.image().save(folder / "party_table.png")
    pack.json(pack.rp / "models/entity/party_table.geo.json", geo)
    mob = SL._mob(TABLE, (1.9, 1.5), props={"park:candles": {"type": "int", "range": [0, 1], "default": 1, "client_sync": True}})
    ent = mob["minecraft:entity"]
    ent["components"]["minecraft:interact"] = {"interactions": [{"on_interact": {
        "filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": "park:tapped"}, "interact_text": "action.park.cake"}]}
    ent["component_groups"] = {"park:giant": {"minecraft:scale": {"value": PARTY["ROOM"]["SCALE"]}}}          # (the Party Room's cake)
    ent["events"] = {"park:tapped": {}, "park:big": {"add": {"component_groups": ["park:giant"]}}}
    pack.json(pack.bp / "entities/party_table.json", mob)
    ctrl = "controller.render.park.party_table"
    sway = lambda a, b: {"rotation": [f"math.sin(q.life_time * {a}) * 3", 0, f"math.sin(q.life_time * {b} + 40) * 4"]}
    pack.json(pack.rp / "animations/party.animation.json", {"format_version": "1.8.0", "animations": {"animation.park.party_table.sway": {
        "loop": True, "bones": {"balloons_a": sway(70, 90), "balloons_b": sway(80, 60), "flames": {"position": [0, "math.sin(q.life_time * 700) * 0.15", 0]}}}}})
    pack.json(pack.rp / "entity/party_table.entity.json", CO._client(
        TABLE, {"default": "textures/park/entity/party_table"}, "geometry.park.party_table", ctrl,
        anims={"sway": "animation.park.party_table.sway"}, scripts={"animate": ["sway"]}))
    pack.json(pack.rp / "render_controllers/party.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {ctrl: {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        "part_visibility": [{"*": True}, {"flames": "q.property('park:candles') > 0"}]}}})
    build_pinata(pack, folder)
    pack.lang(f"entity.{TABLE}.name", "Birthday Cake")
    pack.lang("action.park.cake", "Have some cake")
    pack.item(CAKE, "Slice of Birthday Cake", icon=cake_icon(), stack=16, components=pack.food(6, saturation=0.6, seconds=1.5, always=True))
    from PIL import Image
    (pack.rp / "textures/park/particle").mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (8, 8), (255, 255, 255, 255)).save(pack.rp / "textures/park/particle/party_paper.png")
    pack.json(pack.rp / "particles/confetti.json", confetti())
    pack.text(pack.bp / "scripts/party_table.js", table_js())


def table_js():
    assert sum(b for _, notes in SONG for _, b in notes) == 25
    assert all(-12 <= SONG_LOW + n <= 12 for _, notes in SONG for n, _ in notes)
    assert max(PARTY["KIDS"]) + max(PARTY["GROWN_UPS"]) + 1 <= 10
    assert max(PARTY["ROOM"]["KIDS"]) + max(PARTY["ROOM"]["GROWN_UPS"]) + 1 <= 16
    return ("// MADE BY tools/make_park.py from tools/park/party.py - change it there, not here.\n"
            f"export const PARTY = {json.dumps(PARTY)};\n"
            f"export const NAMES = {json.dumps(NAMES)};\n"
            f"export const SONG = {json.dumps(SONG)};\n"
            f"export const SONG_LOW = {SONG_LOW};\n"
            f"export const PARTY_SAYS = {json.dumps(SAYS)};\n"
            f"export const PARTY_IDS = {json.dumps({'table': TABLE, 'cake': CAKE, 'confetti': CONFETTI, 'pinata': PINATA, 'candy': CANDY})};\n"
            f"export const HATS = {json.dumps(people.HATS)};\n")
