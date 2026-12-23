# The hotel

Asked for 2026-12-21: "Let's also add a waterpark hotel you can buy!"

One building with three levels on the same 17 x 15 squares. A better level is bought at the hotel's own page and only
makes it taller, so it never needs more ground.

| Level | Price | Stars | A night | Fun | Guests | Beds | Bedroom floors | On top |
|---|---|---|---|---|---|---|---|---|
| Splash Hotel (`hotel1`) | $5500 | 6 | $24 | 24 | 10 | 14 | 2 | a giant rubber duck |
| Wave Hotel (`hotel2`) | $14000 | | $30 | 32 | 16 | 30 | 4 | a wave with a surfing duck |
| Royal Splash Resort (`hotel3`) | $32000 | | $42 | 44 | 22 | 36 | 5 | a swimming pool with a crowned duck |

Pictures (drawn by `tools/preview_park_hotel.py`, not by the game): [outside](hotel_preview.png),
[inside](hotel_inside.png), [beds, Quackers, treats and kits](hotel_models.png).

Files: plan and numbers `tools/park/things/hotel.py`, models `tools/park/hotel_models.py`, behaviour
`ParkAddon/behavior_pack/scripts/brains/hotel.js`, tests `tools/test_park_hotel.py [turns] [guests] [player] [money]`.

## Guests

They queue at one of three places at the reception, float up the bubble lift, walk to a free bed (a tidy one if there is
one) and sleep 16 to 26 seconds: "Zzz... one more slide, Mum...". One in five snores, and the others on that floor say
"Shhh!". Awake again they want `GO.MORE_GOES` (4) more things to do, once in each visit. At the best hotel nearly half of
them take a dip in the rooftop pool first. They come down by the other lift, so nobody meets anybody in a lift.

A guest lies on a real bed: the mob stands at the foot end and the animation lays it on its back. The bed's own blocks
change while somebody is in it (the blanket goes over them), and afterwards it may be messy. How a bed looks is kept in
its blocks, so a mess is still there after the game was closed.

## For the player

* **The bubble lift** (left as you come in) carries you up, slowly past every floor (the
  name of the floor is on the screen); walk out where you like, sneak to sink. The lift on the right
  lets you float down. Falling near the hotel never hurts.
* **Your suite** on the top floor has a door and a bed you can really sleep in; you wake up there from then on. When the
  hotel gets taller the suite moves up, and so does the place you wake up. At the best hotel the suite is the whole front
  of the top floor, with an aquarium.
* **Quackers**, the duck on wheels: tap the duck telephone in your suite and he rolls up with pancakes, cocoa or a duck
  cookie.
* **Pillow fights:** a pile of pillows gives you one. Throw it (it always comes back). Guests throw back. No damage.
* **Messy beds:** tap one to make it for a tip ($12, and $30 more for every fifth). After 50 to 90 seconds Quackers
  makes it himself.
* **The bell:** ring it and the receptionist answers; ring it too often and they have had enough, and Quackers quacks.

## Good to know for changes

* The suite's bed and door need block states that a plan cannot give, so the brain puts them there (`HOTEL.extras`,
  `putExtras`) and takes them away before the hotel is cleared (`takeExtras`).
* The lifts run in a loop of their own (every 4 ticks, only for players beside a hotel), not in the brain's `tick`: they
  must also work while the park is closed. The same loop puts a player outside when the builders start.
* The plan checks itself when it is made (`check()`): every bed, room, balcony and the pool can be reached, guests' ways
  go through no wall, no water can run out.
* Lying down uses the core's pose `sleep` if `people.py` has one. Without it the brain plays an animation of its own over
  standing still, and starts it again every five seconds for players who come later.
