"""The test server for the Trampoline Park (BounceAddon): the Water Park's (tools/park_bds.py) with our names."""
from park_bds import DEEP_GROUND, FLOOR, GROUND, ROOT, ParkServer  # noqa: F401


class BounceServer(ParkServer):
    HOME, FOLDERS, DEBUG, WORD = ROOT / "BounceAddon", "TrampolinePark", "bounce:debug", "bounce"

    def __init__(self, server="server_water", world="BounceTest", port=19450, **more):
        super().__init__(server, world=world, port=port, **more)
