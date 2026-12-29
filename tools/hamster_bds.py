"""The test server for the Hamster Habitat (HamsterAddon): the Water Park's (tools/park_bds.py) with our names."""
from park_bds import FLOOR, GROUND, ROOT, ParkServer  # noqa: F401


class HamsterServer(ParkServer):
    HOME, FOLDERS, DEBUG, WORD = ROOT / "HamsterAddon", "HamsterHabitat", "hamster:debug", "hamster"

    def __init__(self, server="server_water", world="HamsterTest", port=19450, **more):
        super().__init__(server, world=world, port=port, **more)
