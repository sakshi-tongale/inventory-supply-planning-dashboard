import numpy as np, pandas as pd
from statistics import NormalDist
from pathlib import Path

DATA = Path(__file__).parent / "data"

def load():
    inv = pd.read_csv(DATA / "inventory_master.csv")
    dem = pd.read_csv(DATA / "weekly_demand.csv", parse_dates=["week"])
    return inv, dem

def planning_table(inv, dem, service_level=0.95, overstock_days=120, slow_weeks=12):
    z = NormalDist().inv_cdf(service_level)
    g = dem.groupby(["sku", "warehouse"])["demand"]
    st = g.agg(avg_weekly="mean", std_weekly="std").reset_index()
    last = dem[dem.demand > 0].groupby(["sku", "warehouse"])["week"].max().rename("last_sale")
    st = st.merge(last, on=["sku", "warehouse"], how="left")
    st["weeks_since_sale"] = ((dem.week.max() - st.last_sale).dt.days // 7).fillna(99)
    df = inv.merge(st, on=["sku", "warehouse"])
    lt_w, lt_sd_w = df.lead_time_days / 7, df.lead_time_std_days / 7
    # SS = Z * sqrt(LT * sigma_d^2 + d^2 * sigma_LT^2)
    df["safety_stock"] = (z * np.sqrt(lt_w * df.std_weekly**2 + df.avg_weekly**2 * lt_sd_w**2)).round()
    df["reorder_point"] = (df.avg_weekly * lt_w + df.safety_stock).round()
    df["inv_position"] = df.on_hand + df.on_order
    df["days_of_inventory"] = (df.on_hand / (df.avg_weekly / 7).replace(0, np.nan)).fillna(999).round(1)
    df["inventory_value"] = df.on_hand * df.unit_cost
    df["revenue_12m"] = df.avg_weekly * 52 * df.unit_price
    df["status"] = "Healthy"
    df.loc[df.days_of_inventory > overstock_days, "status"] = "Overstock"
    df.loc[df.inv_position < df.reorder_point, "status"] = "Reorder Now"
    df.loc[df.on_hand < df.avg_weekly, "status"] = "Stockout Risk"
    df.loc[df.weeks_since_sale >= slow_weeks, "status"] = "Slow/Obsolete"
    action = {"Healthy": "Monitor", "Reorder Now": "Raise PO (>= MOQ)",
              "Stockout Risk": "Expedite / transfer stock", "Overstock": "Pause reorders, review transfer",
              "Slow/Obsolete": "Stop reorder, markdown or liquidate"}
    df["recommended_action"] = df.status.map(action)
    df["suggested_order_qty"] = np.where(
        df.status.isin(["Reorder Now", "Stockout Risk"]),
        np.maximum(df.moq, (df.reorder_point + df.avg_weekly * 4 - df.inv_position).clip(lower=0)).round(), 0)
    return abc_class(df)

def abc_class(df):
    s = df.groupby("sku").revenue_12m.sum().sort_values(ascending=False)
    cum = s.cumsum() / s.sum()
    cls = np.where(cum <= .8, "A", np.where(cum <= .95, "B", "C"))
    df = df.merge(pd.Series(cls, index=s.index, name="abc"), left_on="sku", right_index=True)
    cv = df.std_weekly / df.avg_weekly.replace(0, np.nan)
    df["xyz"] = np.select([cv <= .25, cv <= .5], ["X", "Y"], "Z")
    return df

def forecast(series, alpha=0.3, horizon=12, holdout=8):
    """Simple exponential smoothing; MAPE on a holdout window."""
    def ses(x):
        lvl = x[0]
        for v in x[1:]: lvl = alpha * v + (1 - alpha) * lvl
        return lvl
    x = series.values.astype(float)
    train, test = x[:-holdout], x[-holdout:]
    pred = ses(train)
    mask = test > 0
    mape = float(np.mean(np.abs(test[mask] - pred) / test[mask]) * 100) if mask.any() else np.nan
    return ses(x), mape

def supply_plan(row, horizon=12):
    """Projected on-hand over `horizon` weeks; flags the week a PO must be placed."""
    lt_w = int(np.ceil(row.lead_time_days / 7))
    inv, recs, out = row.on_hand, {1: row.on_order}, []
    place_by = None
    for w in range(1, horizon + 1):
        inv = inv + recs.get(w, 0) - row.avg_weekly
        proj = inv + sum(q for k, q in recs.items() if k > w)
        if proj < row.reorder_point and place_by is None and w + lt_w <= horizon + lt_w:
            place_by = w
            recs[w + lt_w] = recs.get(w + lt_w, 0) + max(row.moq, row.reorder_point + row.avg_weekly * 4 - proj)
        out.append(dict(week=w, projected_on_hand=round(inv), demand=round(row.avg_weekly),
                        reorder_point=row.reorder_point))
    return pd.DataFrame(out), place_by
