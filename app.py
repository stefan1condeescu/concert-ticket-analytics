from urllib.parse import quote_plus, urlsplit

import certifi
import streamlit as st
from pymongo import MongoClient
from pymongo.errors import ConfigurationError, OperationFailure, PyMongoError

from orders import render_orders
from reports import render_reports


st.set_page_config(page_title="Concert tickets", layout="centered")
st.title("Concert tickets")


def connect(uri):
    options = {"serverSelectionTimeoutMS": 7000, "connectTimeoutMS": 7000}
    if uri.startswith("mongodb+srv://"):
        options["tlsCAFile"] = certifi.where()
    client = MongoClient(uri, **options)
    try:
        db = client["concert_tickets"]
        if not {"concerts", "orders"}.issubset(db.list_collection_names()):
            st.error("This connection needs the concerts and orders collections in concert_tickets. Check the cluster and database user.")
            client.close()
            return
    except Exception:
        client.close()
        raise
    # Reuse this connection when Streamlit reruns the page.
    st.session_state["client"] = client
    st.session_state["local_connection"] = urlsplit(uri).hostname in {"localhost", "127.0.0.1", "::1"}


def connection_form():
    st.subheader("Connect to MongoDB")
    st.caption("Use the Atlas cluster that contains your concert_tickets database.")
    with st.form("connection"):
        uri = st.text_input("Connection string", type="password",
                            placeholder="mongodb+srv://…")
        password = st.text_input("Database password", type="password",
                                 help="Fill this in if the connection string contains <db_password> or <password>.")
        submitted = st.form_submit_button("Connect", type="primary")
    if submitted:
        uri = uri.strip()
        if not uri.startswith(("mongodb://", "mongodb+srv://")):
            st.error("Enter a MongoDB connection string starting with mongodb+srv:// or mongodb://.")
            return
        if "<db_username>" in uri or "<username>" in uri:
            st.error("Replace the username placeholder with your Atlas database user.")
            return
        if "<db_password>" in uri or "<password>" in uri:
            if not password:
                st.error("Enter the database password to replace the password placeholder.")
                return
            uri = uri.replace("<db_password>", quote_plus(password)).replace("<password>", quote_plus(password))
        elif password:
            st.error("Use the password placeholder in the connection string, or leave the separate password field empty.")
            return
        connect(uri)
        if "client" in st.session_state:
            st.rerun()


try:
    if "client" not in st.session_state:
        connection_form()
        st.stop()

    db = st.session_state["client"]["concert_tickets"]
    with st.sidebar:
        st.caption("Local MongoDB" if st.session_state["local_connection"] else "Connected database")
        st.code(db.name, language=None)
        if st.button("Disconnect"):
            st.session_state.pop("client").close()
            st.session_state.clear()
            st.rerun()

    screen = st.radio("View", ["Orders", "Reports"], horizontal=True, label_visibility="collapsed")
    if "notice" in st.session_state:
        st.success(st.session_state.pop("notice"))
    if screen == "Orders":
        render_orders(db)
    else:
        render_reports(db)
except (ConfigurationError, ValueError):
    st.error("Check the connection string. For Atlas, use Connect → Drivers and enter your database credentials.")
except OperationFailure as error:
    if error.code == 121:
        st.error("MongoDB rejected this order because it does not match the collection schema.")
    else:
        st.error("MongoDB denied the operation. Check the database user, password and read/write permissions.")
except PyMongoError:
    st.error("MongoDB is unavailable. Please try again.")
