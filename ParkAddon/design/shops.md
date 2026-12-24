# Gift shops and the Supply Store

Asked for 2026-12-23: "Can you add some gift shops and for some rides like in Sea World you can exit into a gift shop", "a supply store you
need to enter that can give ingredients for the cafeteria and gift shop so you can do some run besides waiting to earn money", and (the
son's idea) more guests on the cheap rides.

Picture (drawn by `tools/preview_park_shops.py`, not by the game): [shops_preview.png](shops_preview.png).

Files: plans and all numbers `tools/park/things/shops.py`, models `tools/park/shops_models.py`, guests and exits
`scripts/brains/shops.js`, crates and rush orders `scripts/brains/supply.js`, tests `tools/test_park_shops.py [exits] [exits2] [shops] [supply] [winter]`.

| Thing | Price | Stars | What a guest pays | Size |
|---|---|---|---|---|
| Souvenir Cart | $280 | 1 | $12 | 3 x 3 |
| Gift Shop | $1500 | 3 | $24 | 11 x 10 |
| Gift Emporium | $6500 more | | $39 | 15 x 13 |
| Snowy Gift Shop | W$350 | 2 snowflakes | W$6 | 11 x 10 |
| A ride's own shop | a fifth of the ride, at least $400 | as the ride | two fifths of the ride's ticket | 7 x 9 |
| Supply Store | $450 | 1 | no guests | 11 x 10 |

## A shop at a ride's exit

- One plan for all rides (`exit_shop_r`, and `exit_shop_l` the other way round). It is not sold as a kit but built from the ride's page.
- The thing in the save has `theme` (the ride's key) and `of` (the ride's id). `state.js defOf()` then gives the plan in the ride's colours
  (`dressShop`): blocks of the plan with a name `n` (a, aw, b, toy, sign) are swapped.
- It stands right against the ride: `canPlace(def, o, ignoreId, hostId)` leaves out the gap to its ride only.
- The way out: `EXITS[ride].rows` are the ride's front rows as Python sees them in the plan (free squares only). Every ride's brain ends with
  `backToEntrance()`; with a shop, that takes the guest along those rows to the side door instead, and `finish()` starts them in the shop.
  A full shop is skipped: they leave by the entrance as before. Walking through does not use up one of a guest's goes.
- To give another ride a shop: a row in `RIDES` and a toy in `shops_models.py`. The build stops if no guest could get to a side.
  The Ferris Wheel, the Mermaid Grotto and rides without a free front row can't have one.

## Fresh stock

`th.stock = { kind: sales left }`. A crate is 8 sales, a shop stores 16 of a kind. Each sale picks one of the shop's kinds (`NEEDS`); if there
is some, the guest pays double. Without stock the price is the normal one, so no older park earns less.

A rush order asks for 2 to 4 crates for one shop. The time depends on how far it is. It comes every 2 to 3 minutes while somebody is in the
park; after three that nobody cared about they stop until somebody takes a crate again.

## More guests on the cheap rides

How much a ride pulls a guest used to be its fun, so a big coaster pulled ten times as much as the Baby Pool. Now it is `12 + 0.45 x fun`
(`PARK.PULL` in `core_gen.py`), and half of the goes on a ride with at most 10 fun are extra: they don't use up one of the guest's goes.

## Hooks (so that the core works without this module)

`addons.js registerDresser`, `rides.js exitHooks.wayOut`, `guests.js hooks.finished / paid / fresh / toyTapped`, `kits.js onPackUp`,
`desk.js pageExtras / tipExtras`, `hud.js hudWords`.
