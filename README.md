# commute-cost

What a daily commute actually costs in fuel, in Egyptian pounds.

```bash
python commute.py --from "29.31,30.84" --to "30.06,31.25" --fuel 92 --consumption 7.5 --days 20
```

```
Petrol 92 at 24.50 EGP per litre (prices of 2026-12-10)
One way: 102.7 km in about 77 min

  one way             188.69 EGP   (7.70 L)
  there and back      377.37 EGP
  20 days a month   7,547.44 EGP

Fuel only. Tolls, parking, tyres, oil and depreciation are not included.
```

## The problem

Nobody budgets a commute in litres. They budget it in "I fill up twice a week", which hides the number that matters: what the trip costs per month, and what sharing the car would actually save. With petrol at 24.50 EGP a litre, a 100 km daily round trip is a serious line item, and it is easy to underestimate because the cost arrives in small payments at the pump.

This tool turns a distance into pounds: per trip, per month, and per person when the car is shared.

## What it does

- Takes a distance from **OSRM** (OpenStreetMap driving routes) when you give two coordinates, or from `--km` when you already know it.
- Reads the official pump price for the fuel you name from `prices.json`.
- Multiplies out one way, there and back, a month of commuting days, and the split when several people share.

```bash
python commute.py --km 52 --fuel 92 --consumption 7.5 --days 20 --people 3
```

```
  one way              95.55 EGP   (3.90 L)
  there and back      191.10 EGP
  20 days a month   3,822.00 EGP
  split 3 ways      1,274.00 EGP per person
```

## Where the numbers come from

**Fuel prices** are in [`prices.json`](prices.json), set by Egypt's automatic fuel pricing committee and in force from **10 December 2026**:

| Fuel | EGP per litre |
|---|---|
| Petrol 95 | 26.50 |
| Petrol 92 | 24.50 |
| Petrol 80 | 22.75 |
| Diesel | 22.50 |

Sources: [Youm7, 10 December 2026](https://www.youm7.com/story/2026/12/10/7650013), [Masrawy fuel prices](https://www.masrawy.com/fuel-prices), [Egypt Telegraph, 16 December 2026](https://www.egypttelegraph.com/news/306136). The committee meets quarterly and the next meeting was reported for the end of March 2027. If a new decision is announced, edit `prices.json`: no code change is needed, and the tests check the table against the cited prices.

**Distance** comes from the public OSRM routing server (`router.project-osrm.org`), which routes on OpenStreetMap data. It is a free demo service, so treat an occasional slow response as normal; if it fails, the program stops with the error rather than inventing a distance. Coordinates can be copied from any map by right-clicking a point, in `lat,lon` order.

**Consumption** is your own car's figure in litres per 100 km. The default of 7.5 is a common figure for a small petrol car, not a measurement of your car: replace it with your own.

## The arithmetic

```
litres      = km / 100 * litres_per_100km
cost        = litres * price_per_litre
monthly     = cost * 2 * days_per_month
per person  = monthly / people
```

## What this is not

- **Fuel only.** Tolls, parking, tyres, oil changes and depreciation are real costs and are not included. A full cost per kilometre is roughly double the fuel figure for many cars.
- **Not a traffic forecast.** The duration is OSRM's estimate on a normal day, not the Cairo ring road at 8 AM.
- **Not a price for a ride.** It does not know what a taxi or a Careem trip would cost.

## Run it

Python 3.8 or newer, no packages.

```bash
git clone https://github.com/escanor-A/commute-cost.git
cd commute-cost
python commute.py --km 52 --fuel 92 --consumption 7.5
python commute.py --from "29.31,30.84" --to "30.06,31.25" --fuel diesel --consumption 9
python commute.py --km 52 --fuel 92 --consumption 7.5 --json
```

## Tests

```bash
python -m unittest -v test_commute
```

The tests cover the litre and cost maths, a rejected negative distance, the coordinate parsing in four failure modes, and the price table against the cited figures. They need no network.

## Layout

```
commute.py        distance, litres, cost, monthly and carpool split
prices.json       official pump prices with their effective date and sources
test_commute.py   unit tests for the maths and the price table
```

## Licence

MIT.
