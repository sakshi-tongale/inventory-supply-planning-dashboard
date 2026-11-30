# Inventory & Supply Planning Dashboard

An interactive supply planning dashboard built with Python and Streamlit. It monitors inventory health, calculates safety stock and reorder points, forecasts demand, and produces a 12-week supply plan with an exception log.

> **Note:** This is a case study using simulated data. It does not represent real company data or results.

## Business Problem
Planners need to balance customer service levels against inventory cost. Too little stock causes stockouts, and too much ties up cash and creates excess and obsolete (E&O) inventory. This project helps a planner see where stock is at risk and what action to take.

## Features
- **Inventory health:** stock on hand, days of inventory, and status flags (Healthy, Reorder Now, Stockout Risk, Overstock, Slow/Obsolete)
- **ABC / XYZ classification:** items ranked by revenue contribution and demand variability
- **Safety stock and reorder point:** calculated at an adjustable target service level
- **Demand forecast:** exponential smoothing with MAPE measured on an 8-week holdout
- **12-week supply plan:** projected on-hand inventory and the week a PO should be placed
- **Exception log:** recommended action, suggested order quantity, owner and status, downloadable as CSV

## Key Formulas
- Safety stock = Z × √(LT × σd² + d² × σLT²)
- Reorder point = average weekly demand × lead time (weeks) + safety stock
- Days of inventory = on-hand units ÷ average daily demand

where Z is the service-level factor, LT is lead time, σd is demand standard deviation, and σLT is lead-time standard deviation.

## Tech Stack
Python, Pandas, NumPy, Plotly, Streamlit

## Project Structure
```
project1_inventory_planning/
├── app.py              # Streamlit dashboard
├── planning.py         # ABC/XYZ, safety stock, ROP, forecast, supply plan
├── generate_data.py    # Simulated data generator
├── data/               # inventory_master.csv, weekly_demand.csv
└── requirements.txt
```

## How to Run
```
python -m venv .venv
.venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python generate_data.py       # optional, data is included
streamlit run app.py
```
Open http://localhost:8501 in your browser.

## Screenshots
![Inventory health](screenshots/inventory_health.png)
![Safety stock and ROP](screenshots/safety_stock.png)
![Supply plan](screenshots/supply_plan.png)

## Sample Insights
- [e.g., X of 150 items flagged Reorder Now or Stockout Risk at a 95% service level]
- [e.g., Y items overstocked, representing ₹Z lakh of inventory value]
- [e.g., Raising the service level from 95% to 99% increased safety stock by about N%]

## Assumptions and Limitations
- Data is simulated, and demand is modeled with seasonality and random variation.
- The forecast uses simple exponential smoothing, not a production forecasting model.
- Lead times are treated as normally distributed.

## Author
Sakshi Tongale