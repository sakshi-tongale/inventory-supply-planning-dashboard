import numpy as np, pandas as pd
from pathlib import Path

def main(seed=42):
    rng = np.random.default_rng(seed)
    cats = ["Sensors", "Valves", "Controllers", "Actuators", "Cables"]
    whs = ["Pune DC", "Mumbai DC", "Chennai DC"]
    rows, demand = [], []
    weeks = pd.date_range(end=pd.Timestamp.today().normalize(), periods=52, freq="W")
    for i in range(1, 51):
        cat = cats[i % 5]
        cost = round(rng.uniform(5, 400), 2)
        base = rng.choice([5, 20, 60, 150], p=[.25, .35, .3, .1])
        for wh in whs:
            sku = f"SKU-{i:03d}"
            avg = max(1, base * rng.uniform(.6, 1.4))
            cv = rng.uniform(.1, .6)
            season = 1 + .2 * np.sin(np.linspace(0, 2 * np.pi, 52) + rng.uniform(0, 6))
            d = np.maximum(0, rng.normal(avg * season, avg * cv)).round()
            dead = i % 13 == 0                       # inject slow / obsolete SKUs
            if dead:
                d[-20:] = 0
            lt = int(rng.choice([7, 14, 21, 35]))
            on_hand = int(avg * rng.uniform(0.5, 24))
            rows.append(dict(sku=sku, category=cat, warehouse=wh, unit_cost=cost,
                             unit_price=round(cost * rng.uniform(1.2, 1.8), 2),
                             lead_time_days=lt, lead_time_std_days=round(lt * rng.uniform(.1, .3), 1),
                             on_hand=on_hand, on_order=int(avg * rng.uniform(0, 4)),
                             moq=int(rng.choice([10, 25, 50]))))
            demand += [dict(sku=sku, warehouse=wh, week=w, demand=int(x)) for w, x in zip(weeks, d)]
    out = Path(__file__).parent / "data"; out.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "inventory_master.csv", index=False)
    pd.DataFrame(demand).to_csv(out / "weekly_demand.csv", index=False)
    print("Data written to", out)

if __name__ == "__main__":
    main()
