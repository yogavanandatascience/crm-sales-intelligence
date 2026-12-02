"""Publish interactive, spreadsheet, and static reports from the same SQL results."""

from html import escape
from pathlib import Path
import os

import numpy as np
import pandas as pd
import plotly.express as px
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".cache"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def dashboard(output, reports, detail):
    kpi = reports["kpis"].iloc[0]
    won = detail[detail.deal_stage.eq("Won")]
    closed = detail[detail.is_closed]
    pages = {
        "Sales Executive Overview": [
            px.line(reports["quarterly"], x="quarter", y="won_revenue", markers=True, title="Won revenue by close quarter"),
            px.bar(reports["quarterly"], x="quarter", y=["won", "closed"], barmode="group", title="Won and closed deal counts"),
        ],
        "Sales Team Performance": [
            px.bar(reports["representatives"].head(12), x="segment", y="won_revenue", title="Top 12 representatives by won revenue"),
            px.bar(reports["regions"], x="segment", y="won_revenue", hover_data=["closed", "win_rate_pct"], title="Won revenue by sales office"),
            px.bar(reports["products"], x="segment", y="win_rate_pct", hover_data=["closed", "won_revenue"], title="Closed-deal win rate by product"),
            px.histogram(won, x="close_value", nbins=55, title="Won deal size distribution"),
        ],
        "Pipeline & Opportunity Analysis": [
            px.funnel(reports["stages"], y="deal_stage", x="opportunities", title="Stage snapshot by outcome and open stage"),
            px.box(closed, x="deal_stage", y="cycle_days", title="Engagement to close by outcome"),
            px.bar(reports["engagement_cohorts"], x="engagement_quarter", y=["closed", "still_open"], title="Recorded engagement cohorts by snapshot status"),
            px.bar(reports["lost_segments"].head(10), x="lost", y="product", color="regional_office",
                   orientation="h", barmode="group", title="Ten product–office segments with the most losses"),
        ],
    }
    cards = {"Opportunities": f"{kpi.opportunities:,.0f}", "Won revenue": f"${kpi.won_revenue:,.0f}",
             "Closed win rate": f"{kpi.win_rate_pct:.2f}%", "Average won deal": f"${kpi.avg_won_deal:,.2f}"}
    buttons, panels = [], []
    for index, (name, figures) in enumerate(pages.items()):
        buttons.append(f'<button aria-pressed="{str(index == 0).lower()}" onclick="show({index})">{escape(name)}</button>')
        charts = []
        for position, figure in enumerate(figures):
            figure.update_layout(template="plotly_white", font_color="#183249", height=360, title_font_size=16,
                                 colorway=["#087f74", "#eb8c40", "#385c94"])
            figure.for_each_xaxis(lambda axis: axis.update(title_text={"close_value": "Won deal value (USD)", "engagement_quarter": "Engagement quarter"}.get(axis.title.text, "")))
            figure.for_each_yaxis(lambda axis: axis.update(title_text={"won_revenue": "USD", "win_rate_pct": "% of closed deals", "cycle_days": "Days"}.get(axis.title.text, "")))
            charts.append(figure.to_html(full_html=False, include_plotlyjs=index == position == 0,
                                         config={"responsive": True, "displaylogo": False}))
        hidden = " hidden" if index else ""
        panels.append(f'<section{hidden}><h2>{escape(name)}</h2><div class="grid">{"".join(charts)}</div></section>')
    cards_html = "".join(f'<div class="card">{name}<strong>{value}</strong></div>' for name, value in cards.items())
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CRM Sales Intelligence</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#edf3f7;color:#183249;font:16px system-ui}}
header{{background:#16344a;color:white;padding:30px max(5vw,18px)}}h1{{margin:0}}
main{{max-width:1440px;margin:auto;padding:24px 5vw}}.grid,.cards{{display:grid;gap:14px}}
.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:900px){{.grid{{grid-template-columns:minmax(0,1fr)}}}}
.cards{{grid-template-columns:repeat(auto-fit,minmax(155px,1fr));margin:20px 0}}
.card, .grid>div{{background:white;border-radius:12px;padding:14px;min-width:0}}
strong{{display:block;font-size:27px;margin-top:4px}}
nav{{display:flex;flex-wrap:wrap;gap:8px}}button{{font:inherit;padding:10px 15px;border:1px solid #087f74;
border-radius:8px;background:white;color:#164744;cursor:pointer}}button[aria-pressed=true]{{background:#07685f;color:white}}
</style>
<header><h1>CRM Sales Intelligence</h1><p>MavenTech sales opportunities · Independent portfolio analysis · USD</p></header>
<main><div class="cards">{cards_html}</div><nav aria-label="Dashboard pages">{''.join(buttons)}</nav>
{''.join(panels)}
<p>Win rate uses closed outcomes. The stage snapshot counts one recorded status per opportunity. Engagement cohorts can have different follow-up time.</p></main>
<script>
function show(index) {{
 document.querySelectorAll('main section').forEach((panel,i)=>{{
   panel.hidden=i!==index;
   if(i===index) panel.querySelectorAll('.js-plotly-plot').forEach(chart=>Plotly.Plots.resize(chart));
 }});
 document.querySelectorAll('nav button').forEach((button,i)=>button.setAttribute('aria-pressed',i===index));
}}
</script></html>"""
    (output / "dashboard.html").write_text(html)


def workbook(output, reports):
    book = Workbook()
    guide = book.active
    guide.title = "Read me"
    for row in [
        ("CRM Sales Intelligence", "Management workbook"),
        ("Win and loss rates", "Share of Won plus Lost opportunities"),
        ("Won revenue", "Sum of close value on Won records in USD"),
        ("Average won deal", "Won revenue divided by won count"),
        ("Sales cycle", "Calendar days from engagement to close"),
        ("Stage counts", "Observed snapshot of one stage per opportunity"),
        ("Regional office", "Sales team location"),
    ]:
        guide.append(row)
    for name, frame in reports.items():
        sheet = book.create_sheet(name.replace("_", " ").title())
        sheet.append(list(frame.columns))
        for row in frame.itertuples(index=False, name=None):
            sheet.append([None if pd.isna(value) else value for value in row])
        sheet.auto_filter.ref = sheet.dimensions
        for index, column in enumerate(frame.columns, 1):
            for cells in sheet.iter_cols(min_col=index, max_col=index, min_row=2):
                for cell in cells:
                    if "revenue" in column or "usd" in column or column == "avg_won_deal":
                        cell.number_format = '"$"#,##0.00'
                    elif column.endswith("pct"):
                        cell.number_format = '0.00"%"'
                    elif "quarter" in column:
                        cell.number_format = "yyyy-mm-dd"
        if name in {"quarterly", "regions", "products"}:
            chart = LineChart() if name == "quarterly" else BarChart()
            chart.title = f"Won revenue by {name if name != 'quarterly' else 'quarter'}"
            chart.y_axis.title = "USD"
            idx = frame.columns.get_loc("won_revenue") + 1
            chart.add_data(Reference(sheet, min_col=idx, min_row=1, max_row=sheet.max_row), titles_from_data=True)
            chart.set_categories(Reference(sheet, min_col=1, min_row=2, max_row=sheet.max_row))
            sheet.add_chart(chart, f"{get_column_letter(sheet.max_column + 2)}2")
    for sheet in book:
        sheet.freeze_panes = "B2"
        for col in sheet.columns:
            col[0].fill = PatternFill("solid", fgColor="173A50")
            col[0].font = Font(color="FFFFFF", bold=True)
            sheet.column_dimensions[col[0].column_letter].width = min(64, max(15, max(len(str(c.value or "")) for c in col) + 3))
    book.save(output / "crm_sales_report.xlsx")


def statistical_chart(docs, detail):
    won = detail.loc[detail.deal_stage.eq("Won"), "close_value"].to_numpy()
    groups = [detail.loc[detail.deal_stage.eq(stage), "cycle_days"].dropna().to_numpy()
              for stage in ("Won", "Lost")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained")
    axes[0].hist(won, bins=np.geomspace(won.min(), won.max() + 1, 28), color="#087f74")
    axes[0].set(xscale="log", title="Won deal sizes", xlabel="Close value in USD (log scale)", ylabel="Opportunities")
    axes[1].boxplot(groups, tick_labels=["Won", "Lost"], patch_artist=True, boxprops={"facecolor": "#86cdc1"})
    axes[1].set(title="Sales-cycle distribution", ylabel="Days from engagement to close")
    fig.savefig(docs / "sales_distributions.png", dpi=150, facecolor="white")
    plt.close(fig)


def publish(output, docs, reports, detail):
    tableau = output / "tableau"
    tableau.mkdir(exist_ok=True)
    for name, frame in reports.items():
        frame.to_csv(tableau / f"{name}.csv", index=False)
    detail.to_csv(tableau / "opportunity_detail.csv", index=False)
    dashboard(output, reports, detail)
    workbook(output, reports)
    statistical_chart(docs, detail)
