import json

import streamlit as st


# These are the same four pipelines as sections 8–11 of the worksheet.
REPORTS = {
    "Monthly revenue": [
        {"$match": {"status": "paid"}},
        {"$unwind": "$tickets"},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m", "date": "$orderDate"}},
            "revenue": {"$sum": {"$multiply": ["$tickets.quantity", "$tickets.unitPrice"]}},
        }},
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "month": "$_id", "revenue": 1}},
    ],
    "Sales by ticket category": [
        {"$match": {"status": "paid"}},
        {"$unwind": "$tickets"},
        {"$group": {
            "_id": "$tickets.category",
            "ticketsSold": {"$sum": "$tickets.quantity"},
            "revenue": {"$sum": {"$multiply": ["$tickets.quantity", "$tickets.unitPrice"]}},
        }},
        {"$sort": {"ticketsSold": -1, "_id": 1}},
        {"$project": {"_id": 0, "category": "$_id", "ticketsSold": 1, "revenue": 1}},
    ],
    "Concerts above 80% occupancy": [
        {"$match": {"status": "paid"}},
        {"$unwind": "$tickets"},
        {"$group": {"_id": "$concertId", "ticketsSold": {"$sum": "$tickets.quantity"}}},
        {"$lookup": {
            "from": "concerts", "localField": "_id", "foreignField": "_id", "as": "concert",
        }},
        {"$unwind": "$concert"},
        {"$project": {
            "_id": 0, "concert": "$concert.name", "ticketsSold": 1,
            "capacity": "$concert.capacity",
            "occupancyPercent": {"$multiply": [{"$divide": ["$ticketsSold", "$concert.capacity"]}, 100]},
        }},
        {"$match": {"occupancyPercent": {"$gt": 80}}},
        {"$sort": {"occupancyPercent": -1, "concert": 1}},
    ],
    "Order value bands": [
        {"$match": {"status": "paid"}},
        {"$unwind": "$tickets"},
        {"$group": {
            "_id": "$_id",
            "orderTotal": {"$sum": {"$multiply": ["$tickets.quantity", "$tickets.unitPrice"]}},
        }},
        {"$bucket": {
            "groupBy": "$orderTotal", "boundaries": [0, 100, 200, 400],
            "default": "400+", "output": {"orderCount": {"$sum": 1}},
        }},
        {"$project": {"_id": 0, "orderValueBandRON": "$_id", "orderCount": 1}},
    ],
}

VALUE_BANDS = {
    0: "Under 100", 100: "100 to under 200", 200: "200 to under 400", "400+": "400 and above",
}


def shell_value(value, indent=4):
    # This only controls how the MongoDB code looks on screen.
    if isinstance(value, list):
        return "[" + ", ".join(shell_value(item, indent) for item in value) + "]"
    if isinstance(value, dict):
        fields = []
        for key, item in value.items():
            name = key if key.removeprefix("$").isidentifier() else json.dumps(key)
            fields.append(f"{name}: {shell_value(item, indent + 4)}")
        inline = "{ " + ", ".join(fields) + " }"
        if len(inline) + indent <= 85:
            return inline
        padding = " " * (indent + 4)
        return "{\n" + padding + (",\n" + padding).join(fields) + "\n" + " " * indent + "}"
    return json.dumps(value, ensure_ascii=False)


def show_results(report, rows):
    st.caption("Paid orders only · Amounts in RON")
    if not rows:
        st.info("No paid orders match this report.")
        return
    if report == "Order value bands":
        rows = [{**row, "orderValueBandRON": VALUE_BANDS[row["orderValueBandRON"]]} for row in rows]
    show_chart(report, rows)

    columns = {
        "month": "Month", "category": "Category", "concert": "Concert",
        "ticketsSold": "Tickets sold", "capacity": "Capacity",
        "occupancyPercent": st.column_config.NumberColumn("Occupancy", format="%.1f%%"),
        "revenue": st.column_config.NumberColumn("Revenue (RON)", format="%.2f"),
        "orderValueBandRON": "Order value (RON)", "orderCount": "Paid orders",
    }
    st.dataframe(rows, hide_index=True, column_config=columns,
                 column_order=[key for key in columns if key in rows[0]])


def show_chart(report, rows):
    """Visualize the selected aggregation using its existing result rows."""
    bar = {"type": "bar", "color": "#28745e", "cornerRadiusEnd": 4}
    if report == "Monthly revenue":
        title = "Revenue by month"
        x = {"field": "month", "type": "ordinal", "title": "Month", "sort": "ascending"}
        y = {"field": "revenue", "type": "quantitative", "title": "Revenue (RON)"}
        extra = []
    elif report == "Sales by ticket category":
        title = "Tickets sold by category"
        x = {"field": "ticketsSold", "type": "quantitative", "title": "Tickets sold",
             "axis": {"tickMinStep": 1}}
        y = {"field": "category", "type": "nominal", "title": "Category", "sort": "-x"}
        extra = [{"field": "revenue", "type": "quantitative", "title": "Revenue (RON)", "format": ",.2f"}]
    elif report == "Concerts above 80% occupancy":
        title = "Share of capacity sold"
        x = {"field": "occupancyPercent", "type": "quantitative", "title": "Occupancy (%)",
             "scale": {"domain": [0, max(100, max(row["occupancyPercent"] for row in rows))]}}
        y = {"field": "concert", "type": "nominal", "title": "Concert", "sort": "-x",
             "axis": {"labelLimit": 160}}
        extra = [{"field": "ticketsSold", "type": "quantitative", "title": "Tickets sold"},
                 {"field": "capacity", "type": "quantitative", "title": "Capacity"}]
    else:  # Order value bands
        title = "Paid orders by basket value"
        x = {"field": "orderValueBandRON", "type": "ordinal", "title": "Order value (RON)",
             "sort": list(VALUE_BANDS.values())}
        y = {"field": "orderCount", "type": "quantitative", "title": "Paid orders",
             "axis": {"tickMinStep": 1}}
        extra = []

    # The chart and its tooltips use the same fields and units as the table.
    tips = [{key: axis[key] for key in ("field", "type", "title")} for axis in (x, y)]
    for tip in tips:
        if tip["field"] in ("revenue", "occupancyPercent"):
            tip["format"] = ",.2f" if tip["field"] == "revenue" else ".1f"
    bar["height" if y["type"] == "nominal" else "width"] = {"band": 0.58}
    spec = {"mark": bar, "encoding": {"x": x, "y": y, "tooltip": tips + extra}}
    if report == "Concerts above 80% occupancy":
        spec = {"layer": [spec, {"data": {"values": [{}]},
                                 "mark": {"type": "rule", "color": "#a26130", "strokeDash": [5, 4]},
                                 "encoding": {"x": {"datum": 80, "type": "quantitative"}}}]}
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.vega_lite_chart(rows, spec, width="stretch",
                           height=max(185, len(rows) * 35) if y["type"] == "nominal" else 215,
                           alt=title)
        if report == "Concerts above 80% occupancy":
            st.caption("Dashed line: 80% of venue capacity.")


def render_reports(db):
    st.subheader("Sales reports")
    report = st.selectbox("Report", list(REPORTS))
    pipeline = REPORTS[report]
    # Run the selected report in MongoDB.
    rows = list(db.orders.aggregate(pipeline))
    show_results(report, rows)

    with st.expander("MongoDB pipeline"):
        # Show each stage as a NoSQLBooster call, e.g. $sort becomes .sort(...).
        lines = ["db.orders.aggregate()"]
        for stage in pipeline:
            operator, argument = next(iter(stage.items()))
            lines.append(f"    .{operator.removeprefix('$')}({shell_value(argument)})")
        st.code("\n".join(lines), language="javascript", line_numbers=False)
