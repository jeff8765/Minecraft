"""Plain boxes in place of the three Lodges, for the tests of a winter ride alone. Not part of the game."""
from ..plan import thing

SNOW, WOOD = "minecraft:snow", "minecraft:spruce_planks"


def _box(w, d, h):
    return [(WOOD, 0, 0, 0, w - 1, 0, d - 1), (WOOD, 0, 1, d - 1, w - 1, h, d - 1)]


def _lodge(n, w, d, up):
    return thing(f"lodge{n}", ["Winter Lodge", "Ski Lodge", "Grand Ice Lodge"][n - 1], "start", 0, (w, d), _box(w, d, 5) + [("minecraft:gold_block", w // 2, 1, 1, w // 2, 1, 1)],
                 "A test lodge.", brain="lodge", high=6, zone="winter", ONLY="lodge", **({"up": up} if up else {}))


THINGS = [_lodge(1, 15, 13, {"key": "lodge2", "price": 400}), _lodge(2, 19, 15, {"key": "lodge3", "price": 2000}), _lodge(3, 23, 17, None)]
