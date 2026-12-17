"""What a daily commute costs in fuel, in Egyptian pounds.

Distance comes from OSRM (OpenStreetMap routing, free, no key) when you give
two coordinates, or straight from --km when you already know it. The price per
litre comes from prices.json, which records the official pump prices and the
date they took effect.

    python commute.py --from "29.31,30.84" --to "30.06,31.25" --fuel 92 --consumption 7.5
    python commute.py --km 52 --fuel 92 --consumption 7.5 --days 20 --people 3
    python commute.py --km 52 --fuel 92 --consumption 7.5 --json
"""

import argparse
import json
import urllib.request
from pathlib import Path

PRICES_PATH = Path(__file__).with_name("prices.json")
OSRM = "https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"


def load_prices(path=PRICES_PATH):
    """Read the pump price table."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_point(text):
    """'29.31,30.84' to (lat, lon), with a clear error when it is not that."""
    parts = text.split(",")
    if len(parts) != 2:
        raise ValueError("expected 'lat,lon', got {!r}".format(text))
    try:
        lat, lon = float(parts[0]), float(parts[1])
    except ValueError:
        raise ValueError("latitude and longitude must be numbers, got {!r}".format(text))
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("coordinates out of range: {!r}".format(text))
    return lat, lon


def route(origin, destination, timeout=30):
    """Driving distance in km and duration in minutes between two points."""
    url = OSRM.format(lon1=origin[1], lat1=origin[0], lon2=destination[1], lat2=destination[0])
    request = urllib.request.Request(url, headers={"User-Agent": "commute-cost"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    if data.get("code") != "Ok" or not data.get("routes"):
        raise RuntimeError("no route found: {}".format(data.get("code")))
    best = data["routes"][0]
    return best["distance"] / 1000.0, best["duration"] / 60.0


def litres_for(km, litres_per_100km):
    """Fuel used over a distance, in litres."""
    if km < 0 or litres_per_100km <= 0:
        raise ValueError("distance cannot be negative and consumption must be positive")
    return km / 100.0 * litres_per_100km


def cost_for(km, litres_per_100km, price_per_litre):
    """Fuel cost of a distance, in EGP."""
    return litres_for(km, litres_per_100km) * price_per_litre


def main():
    parser = argparse.ArgumentParser(description="Fuel cost of an Egyptian commute.")
    parser.add_argument("--from", dest="origin", help="start point as 'lat,lon'")
    parser.add_argument("--to", dest="destination", help="end point as 'lat,lon'")
    parser.add_argument("--km", type=float, help="one-way distance, when you already know it")
    parser.add_argument("--fuel", default="92", help="95, 92, 80 or diesel (default: 92)")
    parser.add_argument("--consumption", type=float, default=7.5, metavar="L/100KM",
                        help="car consumption in litres per 100 km (default: 7.5)")
    parser.add_argument("--days", type=int, default=22, help="commuting days per month (default: 22)")
    parser.add_argument("--people", type=int, default=1, help="people sharing the car (default: 1)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    prices = load_prices()
    if args.fuel not in prices["fuels"]:
        raise SystemExit("unknown fuel {!r}; choose one of {}".format(args.fuel, ", ".join(prices["fuels"])))
    fuel = prices["fuels"][args.fuel]

    if args.km is not None:
        one_way_km, minutes = args.km, None
    elif args.origin and args.destination:
        one_way_km, minutes = route(parse_point(args.origin), parse_point(args.destination))
    else:
        raise SystemExit("give --km, or both --from and --to as 'lat,lon'")

    if args.people < 1:
        raise SystemExit("--people must be at least 1")

    one_way = cost_for(one_way_km, args.consumption, fuel["price_per_litre"])
    round_trip = one_way * 2
    monthly = round_trip * args.days

    result = {
        "fuel": fuel["label"],
        "price_per_litre": fuel["price_per_litre"],
        "price_effective_date": prices["effective_date"],
        "one_way_km": round(one_way_km, 1),
        "one_way_minutes": None if minutes is None else round(minutes),
        "consumption_l_per_100km": args.consumption,
        "one_way_litres": round(litres_for(one_way_km, args.consumption), 2),
        "one_way_egp": round(one_way, 2),
        "round_trip_egp": round(round_trip, 2),
        "days_per_month": args.days,
        "monthly_egp": round(monthly, 2),
        "people": args.people,
        "monthly_per_person_egp": round(monthly / args.people, 2),
    }

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print("{} at {:.2f} EGP per litre (prices of {})".format(
        fuel["label"], fuel["price_per_litre"], prices["effective_date"]))
    print("One way: {:.1f} km{}".format(
        result["one_way_km"], "" if minutes is None else " in about {} min".format(result["one_way_minutes"])))
    print()
    print("  one way          {:>9,.2f} EGP   ({:.2f} L)".format(result["one_way_egp"], result["one_way_litres"]))
    print("  there and back   {:>9,.2f} EGP".format(result["round_trip_egp"]))
    print("  {} days a month  {:>9,.2f} EGP".format(args.days, result["monthly_egp"]))
    if args.people > 1:
        print("  split {} ways     {:>9,.2f} EGP per person".format(args.people, result["monthly_per_person_egp"]))
    print()
    print("Fuel only. Tolls, parking, tyres, oil and depreciation are not included.")


if __name__ == "__main__":
    main()
