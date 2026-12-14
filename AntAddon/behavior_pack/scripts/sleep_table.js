// MADE BY tools/make_ants.py from tools/ants/sleep.py - change it there, not here.
export const BED = "ants:leaf_bed"; // the leaf bed in the Resting Room (state ants:comfy 0 to 2)
export const JAR = "ants:firefly_jar"; // the Resting Room's dim lamp
export const BEDS = [
  {
    "name": "Leaf Bed",
    "has": "a soft pile of leaves and moss"
  },
  {
    "name": "Comfy Bed",
    "has": "a soft petal pillow"
  },
  {
    "name": "Super Comfy Bed",
    "has": "a petal pillow and a warm blanket"
  }
]; // what a bed is called at each comfy level
export const ROOM_KEY = "rest_room"; // the Ant Shop upgrade that digs the Resting Room (shop.py)
export const COMFY_KEY = "comfy_bed"; // the Ant Shop upgrade that makes beds comfy (shop.py)
