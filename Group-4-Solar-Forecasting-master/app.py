import streamlit as st
import sklearn as sk
import pandas as p
from modules.dashboard import show_dashboard


# ---------------------------------------------------------
# PAGE SETTINGS
# This must be the first Streamlit command in the application.
# ---------------------------------------------------------
st.set_page_config(
    page_title="SolarCast AI | Solar Energy Forecasting",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# CUSTOM DESIGN
# CSS changes the appearance only; it does not change
# the calculations or the AI model.
# ---------------------------------------------------------
st.markdown(
    """
    <style>
        .stApp {
            background-color: #F5F8F7;
        }
        [data-testid="stSidebar"] {
            background-color: #102A27;
        }
        [data-testid="stSidebar"] * {
            color: #FFFFFF;
        }
        .brand {
            font-size: 1.65rem;
            font-weight: 800;
            color: #FFFFFF;
            letter-spacing: 0.3px;
        }
        .brand-subtitle {
            color: #C5D8D2;
            font-size: 0.85rem;
        }
        .hero {
            padding: 1.6rem 1.8rem;
            border-radius: 16px;
            background: linear-gradient(120deg, #123D35, #23765B);
            color: white;
            margin-bottom: 1.2rem;
        }
        .hero h1 {
            color: white;
            margin-bottom: 0.35rem;
        }
        .hero p {
            color: #E5F2ED;
            font-size: 1.05rem;
        }
        .info-card {
            background: white;
            border: 1px solid #E1EAE6;
            border-radius: 12px;
            padding: 1rem 1.1rem;
            min-height: 145px;
        }
        .info-card h3 {
            color: #174B3D;
            margin-top: 0;
        }
        .muted {
            color: #52645E;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# SIDEBAR: BRANDING AND PAGE NAVIGATION
# ---------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="brand">☀️ SolarCast AI</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="brand-subtitle">Solar energy forecasting and decision support</div>',
        unsafe_allow_html=True,
    )
    st.divider()

    page = st.radio(
        "MAIN MENU",
        ["Overview", "Solar Forecast", "User Guide", "About"],
        label_visibility="visible",
    )

    st.divider()
    st.caption("Group 4 | Solar Forecasting Project")

# ---------------------------------------------------------
# PAGE 1: OVERVIEW
# ---------------------------------------------------------
if page == "Overview":
    st.markdown(
        """
        <div class="hero">
            <h1>Solar energy insights, made clearer.</h1>
            <p>
                SolarCast AI helps users explore solar energy production,
                compare output estimates and evaluate next-day forecasts.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Welcome to SolarCast AI")
    st.write(
        "Use the navigation menu to open the forecasting workspace, "
        "upload solar weather records, train the Random Forest model and "
        "review the results."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="info-card">
                <h3>☀️ Solar calculations</h3>
                <p class="muted">Estimate power output and daily energy using panel capacity and irradiance.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="info-card">
                <h3>📊 Performance comparisons</h3>
                <p class="muted">Compare calculated and simulated output using clear-sky and measured irradiance.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="info-card">
                <h3>🤖 AI forecasting</h3>
                <p class="muted">Train and evaluate a Random Forest model for next-day solar forecasting.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Getting started")
    st.markdown(
        """
        1. Select **Solar Forecast** from the sidebar.
        2. Enter the total panel wattage.
        3. Upload a supported weather-data Excel or CSV file.
        4. If you want to use the AI forecast, upload training data and select **Train model**.
        5. Review the charts, daily energy estimates and model accuracy.
        """
    )
    st.info(
        "The forecasting workspace uses the existing project modules. "
        "The overview page does not generate forecast results by itself."
    )

# ---------------------------------------------------------
# PAGE 2: EXISTING FORECASTING WORKSPACE
# ---------------------------------------------------------
elif page == "Solar Forecast":
    st.title("Solar Forecasting Workspace")
    st.caption(
        "Enter system details and upload weather records to calculate, "
        "simulate and forecast solar energy production."
    )
    show_dashboard()

# ---------------------------------------------------------
# PAGE 3: USER GUIDE
# ---------------------------------------------------------
elif page == "User Guide":
    st.title("User Guide")
    st.write("Follow these steps when using the SolarCast AI forecasting workspace.")

    with st.expander("1. Enter solar panel information", expanded=True):
        st.write(
            "Enter the total rated wattage of the solar panel array. "
            "This is the combined peak capacity of the panels, measured in watts (W)."
        )

    with st.expander("2. Upload a solar record"):
        st.write(
            "Upload an Excel (.xlsx) or CSV (.csv) file containing the weather "
            "columns required by the project. The data extractor checks the "
            "column headings and validates numeric values."
        )
        st.write(
            "Required fields include Year, Month, Day, Hour, Minute, Clearsky GHI, "
            "GHI, Temperature, Wind Speed, Forecasted GHI and Forecasted Temperature."
        )

    with st.expander("3. Train the AI model"):
        st.write(
            "Upload the training dataset and select Train model. The application "
            "uses the project's Random Forest forecasting functions. Training "
            "requires enough valid hourly records and days."
        )

    with st.expander("4. Understand the results"):
        st.write(
            "- W (watts): instantaneous power output.\n"
            "- kW (kilowatts): power expressed in thousands of watts.\n"
            "- kWh (kilowatt-hours): energy produced over time.\n"
            "- MAE: mean absolute error; lower values indicate predictions closer to actual values."
        )

    st.warning(
        "Forecasts are estimates based on the uploaded data and model assumptions. "
        "They should support analysis, not replace operational checks by a qualified grid operator."
    )

# ---------------------------------------------------------
# PAGE 4: ABOUT
# ---------------------------------------------------------
elif page == "About":
    st.title("About SolarCast AI")
    st.write(
        "SolarCast AI is a Group 4 project focused on solar energy production "
        "estimation and forecasting. It brings together a Streamlit interface, "
        "weather-data processing, solar calculations, PV simulations and "
        "machine-learning forecasts."
    )
    st.subheader("Project technology")
    st.markdown(
        """
        - **Python** — application programming language
        - **Streamlit** — interactive web interface
        - **Pandas** — tabular data handling
        - **Scikit-learn** — machine-learning tools
        - **pvlib** — photovoltaic system simulation
        - **OpenPyXL** — Excel file reading
        """
    )
