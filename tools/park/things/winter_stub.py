"""Plain boxes in place of the winter park's things, to test the core's rules alone (tools/test_park_winter.py; needs winter_lodge_stub too).
Not part of the game."""
from ..plan import thing
from .winter_lodge_stub import _box


def _ride(key, name, group, price, stars, ticket, fun, beauty=0, food=False):
    ride = dict(brain="spots", spots=[(1.5, 1, 1.5), (3.5, 1, 1.5), (1.5, 1, 3.5), (3.5, 1, 3.5)], cap=4, time=(4, 6)) if ticket else {}
    return thing(key, name, group, price, (5, 6), _box(5, 6, 3), "A test thing.", stars=stars, ticket=ticket, fun=fun, beauty=beauty, zone="winter", food=food, **ride)


THINGS = [_ride("tube_hill", "Tumble Tube Hill", "rides", 60, 0, 2, 5), _ride("snowman_yard", "Build-a-Snowman Yard", "rides", 120, 1, 3, 8), _ride("ski_slalom", "Ski Lift & Slalom", "rides", 1200, 3, 7, 18),
          _ride("cocoa_cabin", "Cocoa Cabin", "food", 80, 0, 2, 4, food=True), _ride("singing_pine", "Singing Pine", "decor", 10, 0, 0, 0, 2)]
