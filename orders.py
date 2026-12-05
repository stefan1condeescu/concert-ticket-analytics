from datetime import datetime, time, timezone

import streamlit as st
from pymongo.errors import DuplicateKeyError


def finish_change(message, selected_id):
    st.session_state["notice"] = message
    st.session_state["next_order"] = selected_id
    st.rerun()


def create_order(db, concert_names):
    if not concert_names:
        st.info("Add a concert to the database before creating an order.")
        return

    with st.form("new_order"):
        left, right = st.columns(2)
        order_id = left.text_input("Order ID", placeholder="DEMO01").strip()
        concert_id = right.selectbox(
            "Concert", list(concert_names),
            format_func=lambda key: f"{concert_names[key]} ({key})",
        )
        order_date = left.date_input("Order date")
        status = right.selectbox("Payment status", ["paid", "cancelled"])

        st.write("Set a quantity for each ticket category in the order.")
        tickets = []
        for category in ("Standard", "VIP"):
            left, right = st.columns(2)
            quantity = left.number_input(f"{category} quantity", min_value=0,
                                         value=1 if category == "Standard" else 0, step=1)
            price = right.number_input(f"{category} unit price (RON)", min_value=0.0,
                                       value=0.0, step=1.0)
            if quantity:
                tickets.append({"category": category, "quantity": quantity, "unitPrice": price})

        if not st.form_submit_button("Create order", type="primary"):
            return

    if not order_id or not tickets:
        st.error("Enter an order ID and add at least one ticket.")
        return
    try:
        # ===== CREATE =====
        # Save the form as one document in orders.
        db.orders.insert_one({
            "_id": order_id,
            "concertId": concert_id,
            "orderDate": datetime.combine(order_date, time.min, tzinfo=timezone.utc),
            "status": status,
            "tickets": tickets,
        })
    except DuplicateKeyError:
        st.error("That order ID already exists. Choose a different ID.")
        return
    finish_change(f"Created order {order_id}.", order_id)


def show_order(db, order):
    order_id = order["_id"]
    st.subheader(f"Order {order_id}")
    st.dataframe([
        {"Category": line["category"], "Quantity": line["quantity"],
         "Unit price (RON)": line["unitPrice"],
         "Line total (RON)": round(line["quantity"] * line["unitPrice"], 2)}
        for line in order["tickets"]
    ], hide_index=True)

    # If a different version is loaded, give its form and confirmation fresh controls.
    if st.session_state.get("order_snapshot") != order:
        st.session_state["order_snapshot"] = order
        st.session_state["order_revision"] = st.session_state.get("order_revision", 0) + 1
    revision = st.session_state["order_revision"]
    expected = {field: order[field] for field in ("_id", "status", "tickets", "concertId", "orderDate")}

    with st.expander("Edit order"):
        with st.form(f"edit_order_{revision}"):
            statuses = ["paid", "cancelled"]
            status = st.selectbox("Payment status", statuses, index=statuses.index(order["status"]))
            changes = {}
            if status != order["status"]:
                changes["status"] = status
            for i, line in enumerate(order["tickets"]):
                quantity = st.number_input(f"{line['category']} quantity (line {i + 1})",
                                           min_value=1, value=int(line["quantity"]), step=1)
                if quantity != line["quantity"]:
                    # For the first ticket line, this becomes tickets.0.quantity.
                    changes[f"tickets.{i}.quantity"] = quantity
            save = st.form_submit_button("Save changes")
        # ===== UPDATE =====
        if save:
            if not changes:
                st.info("The order already has these values.")
            elif db.orders.update_one(expected, {"$set": changes}).matched_count:
                finish_change(f"Updated order {order_id}.", order_id)
            else:
                st.warning("This order changed. Reload it before editing.")

    with st.expander("Delete order"):
        with st.form(f"delete_order_{revision}"):
            confirmed = st.checkbox(f"Confirm deletion of order {order_id}")
            delete = st.form_submit_button("Delete this order")
        # ===== DELETE =====
        if delete:
            if not confirmed:
                st.warning("Select the confirmation above to delete this order.")
            elif db.orders.delete_one(expected).deleted_count:
                finish_change(f"Deleted order {order_id}.", None)
            else:
                st.warning("This order changed. Reload it before deleting.")


def render_orders(db):
    # The concert dropdown shows names and stores the selected ID.
    concert_names = {c["_id"]: c["name"] for c in db.concerts.find({}, {"name": 1}).sort("_id", 1)}
    # ===== READ =====
    orders = {o["_id"]: o for o in db.orders.find().sort("_id", 1)}
    st.header("Orders")
    with st.expander("New order"):
        create_order(db, concert_names)
    if not orders:
        st.info("No orders yet.")
        return

    rows = []
    for order in orders.values():
        lines = order["tickets"]
        rows.append({
            "Order": order["_id"],
            "Concert": concert_names.get(order["concertId"], order["concertId"]),
            "Date": order["orderDate"].date(),
            "Status": order["status"],
            "Tickets": sum(line["quantity"] for line in lines),
            "Order total (RON)": round(sum(line["quantity"] * line["unitPrice"] for line in lines), 2),
        })
    st.dataframe(rows, hide_index=True)

    if "next_order" in st.session_state:
        st.session_state["selected_order"] = st.session_state.pop("next_order")
    selected = st.selectbox("View or edit an order", list(orders), index=None,
                            placeholder="Choose an order", key="selected_order")
    if selected in orders:
        show_order(db, orders[selected])
