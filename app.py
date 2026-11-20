import streamlit as st
import sklearn as sk
import pandas as p
from modules.dashboard import show_dashboard


# ===================================
# MAIN STREAMLIT APPLICATION
# ===================================

st.set_page_config(
    page_title="Energy Forecast",
    layout="wide"
)


# -----------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------
st.sidebar.title("Solar Enery Forecasting")
st.sidebar.caption(
    "Reliable Solar Management"
)
st.sidebar.divider()

menu = st.sidebar.radio(
    "Main Menu",
    [
        "Home",
        "Generation and Usage",
        "Documents",
        "Knowledge Base",
        "Ask SolarBudget"
    ]
)

# -----------------------------------
# SCREEN ROUTING
# -----------------------------------
if menu == "Home":
    show_dashboard()
elif menu == "Income & Expenses":
    pass #show_finances()
elif menu == "Documents":
    pass #show_documents()
elif menu == "Knowledge Base":
    pass #show_knowledge_base()
elif menu == "Ask SolarBudget":
    pass #show_ask_smartbudget()