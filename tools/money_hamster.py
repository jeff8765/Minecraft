"""How long until a player can buy each room? A pretend player who always buys the next new room (with a tube) as soon as there is money, and
now and then a hamster, food and a safety thing.   python tools/money_hamster.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hamster import rooms, rules  # noqa: E402

R = rules.RULES
money, t, pay, parts, bonus, beds = R["START_MONEY"], 0, 3, 1, .05, 1
hams, safe = sorted(rules.HAMSTERS[1:], key=lambda h: h["price"]), sorted(rules.SAFETY, key=lambda s: s["price"])
todo = rooms.ROOMS[1:]
extra = 0
while todo and t < 24 * 3600:
    t += R["PAY_EVERY"]
    money += round(pay * (1 + bonus * .8))             # (one in five is hungry or dirty just now)
    if t % 60 == 0:
        money -= 2 * beds                              # food
    r = todo[0]
    tube = [x for x in rooms.TUBES if x["need"] <= parts and x["price"] <= max(25, r["price"] * .2)][-1]
    if parts + 1 < r["need"]:                          # not big enough yet: another tube between two rooms
        if money >= tube["price"]:
            money, pay, parts = money - tube["price"], pay + tube["pay"], parts + 1
        continue
    if money >= r["price"] + tube["price"]:
        money, pay, parts = money - r["price"] - tube["price"], pay + r["pay"] + tube["pay"], parts + 2
        todo.pop(0)
        print(f"{t // 60:3}:{t % 60:02}  {r['name']:16} ${r['price']:6}   now ${round(pay * (1 + bonus * .8)):4} every {R['PAY_EVERY']} s, {parts} rooms and tubes")
        for shop in (hams, safe):
            if shop and money + pay * 20 > shop[0]["price"] and t > 120:
                x = shop.pop(0)
                money -= x["price"]
                bonus += x.get("bonus", 0)
                beds += "bonus" in x
