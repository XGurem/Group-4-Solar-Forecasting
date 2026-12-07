import streamlit as st
from modules.dashboard import show_dashboard
from modules.training import show_training_page
from modules.about import show_about
from modules.conditions import show_conditions
from modules.privacy import show_privacy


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
st.sidebar.title("Solar Energy Forecasting")
st.sidebar.caption(
    "Reliable Solar Management"
)
st.sidebar.divider()

menu = st.sidebar.radio(
    "Main Menu",
    [
        "Home",
        "Training",
        "About",
        "Conditions of Use",
        "Privacy Notice"
    ]
)

# -----------------------------------
# SCREEN ROUTING
# -----------------------------------
if menu == "Home":
    show_dashboard()
elif menu == "Training":
    show_training_page()
elif menu == "About":
    show_about()
elif menu == "Conditions of Use":
    show_conditions()
elif menu == "Privacy Notice":
    show_privacy()