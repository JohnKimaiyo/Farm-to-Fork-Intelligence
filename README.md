Farm-to-Fork Intelligence Dashboard
A business intelligence dashboard analyzing end-to-end food supply chain operations — from procurement and inventory to transport, forecasting, and waste management.

📊 Overview
This project presents a comprehensive Power BI dashboard ("Farm-to-Fork Intelligence") tracking key operational metrics across the food supply chain. It covers revenue, product costs, shelf life, transport logistics, demand forecasting, inventory health, and waste analysis.

📁 Repository Contents
File	Description
From Farm to Fork.pdf	Exported dashboard report (7 pages)
README.md	Project documentation
📈 Dashboard Pages
Page 1 — Executive Summary
Total Revenue: 9.51M

Gross Profit: 3.81M

Gross Margin %: 0.40 (40%)

Sum of Inventory: 699.66K

Revenue distribution over date range

Monthly performance breakdown (March–December)

Page 2 — Product & Cost Analysis
Sum of Unit Cost by Product Name — ranked bar chart (Salmon, Prawns, Goat Meat, Cheddar Cheese, Beef Mince, etc.)

Unit Cost vs. Unit Price vs. Shelf Life Days by product

Shelf Life Days by Category — pie chart:

Dry Goods: 720 days (73.39%)

Dairy: 80 days (8.15%)

Fruits: 60 days (6.12%)

Vegetables: 60 days (6.12%)

Meat: 28 days (2.85%)

Bakery: 15 days (1.53%)

Seafood: included in remaining share

Page 3 — Transport & Logistics
Total Transport Cost, Total Deliveries, and Sum of Distance_KM by Month

Total Deliveries by Month (seasonal trend, ~1,000/month peak)

Total Transport Cost and Total Deliveries by Quarter

Year filter: 2025 / 2026 / (Blank)

Page 4 — Demand Forecasting
Sum of Forecast_Qty by Month — peaks ~180K, sharp decline in December

Sum of Forecast_Qty by Quarter — declining trend from ~520K to ~380K

Year filter: 2025 / 2026

Page 5 — Monthly Inventory Insights
Inventory Value at Risk, Sum of Inventory_Value, and Inventory Quantity by Month

Inventory value peaks near 70K (March), drops sharply in December

Inventory Value at Risk and Quantity tracked monthly (20K–30K range)

Page 6 — Revenue & Profit Trends
Total Revenue and Gross Profit by Date — daily granularity

Revenue oscillates ~10K–20K; Gross Profit ~4K–7K

Page 7 — Waste Analysis
Sum of Waste_Value by Waste_Reason:

Expired: ~47K

Spoiled: ~36K

Damaged: ~18K

Prep Loss: ~16K

Sum of Waste_Value by Month — peaks in June (~12.5K), low in December (~5.5K)

🔑 Key Insights
Revenue concentration: High-value proteins (Salmon, Prawns, Goat Meat) drive the largest unit costs.

Shelf life skew: Dry Goods account for ~73% of total shelf-life days, while perishables (Meat, Bakery, Seafood) have very short windows.

Seasonal patterns: Deliveries and transport costs peak mid-year; December shows a sharp decline across forecasts, inventory, and waste.

Waste drivers: "Expired" and "Spoiled" account for the majority of waste value — suggesting opportunities in demand forecasting and inventory rotation.

Inventory risk: Inventory Value at Risk remains steady (~20K–30K), with a notable drop in December.

🛠️ Tools & Technologies
Power BI — dashboard creation and visualization

Data modeling — measures for revenue, margin, inventory, transport, forecast, and waste

PDF export — report distribution

🚀 How to Use
Clone the repository:

bash
git clone https://github.com/<your-username>/farm-to-fork-intelligence.git
Open From Farm to Fork.pdf to review the exported dashboard.

To edit interactively, open the source .pbix file (if included) in Power BI Desktop.

📌 Notes
Dashboard includes a Year slicer (2025 / 2026) on transport and forecasting pages.

Some charts use "(Blank)" category for unassigned records.

Metrics are aggregated sums; currency units are not specified in the source report.

👤 Author
github.com/JohnKimaiyo

LinkedIn: linkedin.com/johnkimaiyo

You tube Video Demo: https://youtu.be/WRXdIUAzDWk

📄 License
This project is for portfolio/educational purposes. See LICENSE for details if applicable.
