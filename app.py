import streamlit as st, plotly.express as px, pandas as pd
import planning as pl

st.set_page_config(page_title="Inventory & Supply Planning", layout="wide")
st.title("Inventory & Supply Planning Dashboard")
st.caption("Case study using simulated data")

try:
    inv, dem = pl.load()
except FileNotFoundError:
    st.error("Data missing. Run `python generate_data.py` first."); st.stop()

sl = st.sidebar.slider("Target service level", 0.80, 0.99, 0.95, 0.01)
od = st.sidebar.number_input("Overstock threshold (days of inventory)", 30, 365, 120)
sw = st.sidebar.number_input("Slow-moving: weeks without sales", 4, 52, 12)
df = pl.planning_table(inv, dem, sl, od, sw)
wh = st.sidebar.multiselect("Warehouse", df.warehouse.unique(), df.warehouse.unique())
cat = st.sidebar.multiselect("Category", df.category.unique(), df.category.unique())
f = df[df.warehouse.isin(wh) & df.category.isin(cat)]

c = st.columns(5)
c[0].metric("Inventory value", f"₹{f.inventory_value.sum()/1e5:,.1f} L")
c[1].metric("Avg days of inventory", f"{f.days_of_inventory.clip(upper=365).mean():,.0f}")
c[2].metric("Stockout / reorder items", int(f.status.isin(["Stockout Risk", "Reorder Now"]).sum()))
c[3].metric("Overstock items", int((f.status == "Overstock").sum()))
c[4].metric("Slow/obsolete value", f"₹{f[f.status=='Slow/Obsolete'].inventory_value.sum()/1e5:,.1f} L")

t1, t2, t3, t4, t5 = st.tabs(["Inventory health", "ABC / XYZ", "Safety stock & ROP",
                              "Forecast & supply plan", "Exceptions"])
with t1:
    a, b = st.columns(2)
    a.plotly_chart(px.histogram(f, x="status", color="warehouse", barmode="group",
                                title="Items by status"), use_container_width=True)
    b.plotly_chart(px.bar(f.groupby("category").inventory_value.sum().reset_index(),
                          x="category", y="inventory_value", title="Inventory value by category"),
                   use_container_width=True)
with t2:
    m = f.groupby(["abc", "xyz"]).size().reset_index(name="items")
    st.plotly_chart(px.density_heatmap(m, x="xyz", y="abc", z="items", text_auto=True,
                                       title="ABC x XYZ matrix (item count)"), use_container_width=True)
    st.dataframe(f.groupby("abc").agg(items=("sku", "count"), revenue=("revenue_12m", "sum"),
                                      inv_value=("inventory_value", "sum")).round(0))
with t3:
    st.dataframe(f[["sku", "warehouse", "abc", "avg_weekly", "std_weekly", "lead_time_days", "on_hand",
                    "safety_stock", "reorder_point", "days_of_inventory", "status"]].round(1),
                 use_container_width=True)
    st.caption("Safety stock = Z × √(LT × σd² + d² × σLT²); ROP = d × LT + SS")
with t4:
    k = f.assign(key=f.sku + " | " + f.warehouse)
    pick = st.selectbox("Select SKU | warehouse", k.key)
    row = k[k.key == pick].iloc[0]
    hist = dem[(dem.sku == row.sku) & (dem.warehouse == row.warehouse)].set_index("week").demand
    fc, mape = pl.forecast(hist)
    st.write(f"**Forecast next 12 weeks:** {fc:,.0f}/week · **MAPE (8-wk holdout):** {mape:,.1f}%")
    st.plotly_chart(px.line(hist.reset_index(), x="week", y="demand", title="Weekly demand history"),
                    use_container_width=True)
    plan, pb = pl.supply_plan(row)
    st.plotly_chart(px.line(plan, x="week", y=["projected_on_hand", "reorder_point"],
                            title="12-week projected inventory vs reorder point"), use_container_width=True)
    st.info(f"Place PO by week {pb}" if pb else "No PO needed in the 12-week horizon")
with t5:
    ex = f[f.status != "Healthy"][["sku", "warehouse", "abc", "status", "days_of_inventory", "on_hand",
                                   "reorder_point", "suggested_order_qty", "recommended_action"]]
    ex = ex.assign(owner="Planner", exception_status="Open")
    st.dataframe(ex, use_container_width=True)
    st.download_button("Download exception log (CSV)", ex.to_csv(index=False), "exceptions.csv")
