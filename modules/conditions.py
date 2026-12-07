import streamlit as st


def show_conditions():

    # ===================================
    # CONDITIONS OF USE PAGE
    # ===================================
    st.title("Conditions of Use")
    st.caption("Please read these conditions before using the Solar Energy Forecasting app.")

    st.subheader("1. Acceptance")
    st.write(
        "By using this app you agree to these conditions. If you do not agree, please do not use it."
    )

    st.subheader("2. Purpose")
    st.write(
        "The app is an educational and planning tool that estimates solar panel output and forecasts "
        "solar irradiance. It was developed by Group 4 as a project."
    )

    st.subheader("3. Estimates only")
    st.write(
        "All outputs (power, energy, simulations and AI forecasts) are estimates based on the values you enter, "
        "the files you upload and simplified models. Actual output can differ because of shading, panel tilt and "
        "orientation, temperature, equipment condition, local weather and other factors. "
        "Do not rely on this app as the only basis for financial, engineering, purchasing or "
        "safety decisions. Have a qualified solar professional check anything important."
    )

    st.subheader("4. Your data and files")
    st.markdown(
        """
- You must have the right to use any file you upload.
- Uploaded files must follow the expected format (column headings on row 3, data from row 4, with all required columns).
- Rows with missing or non-numeric values are left out of the calculations.
- You are responsible for the accuracy of the values you enter.
        """
    )

    st.subheader("5. Acceptable use")
    st.markdown(
        """
You agree not to:
- upload files that contain malware or anything unlawful,
- try to disrupt, overload or gain unauthorised access to the app or the system it runs on,
- misrepresent the app's estimates as guaranteed results or as the work of a certified engineer.
        """
    )

    st.subheader("6. Trained models")
    st.write(
        "Models you train are saved to the app's models folder and may be visible to other people who use the same "
        "installation. A model saved with the same name as an existing one replaces it. Do not train models on "
        "data you are not allowed to share."
    )

    st.subheader("7. Third-party data and software")
    st.write(
        "The app uses NSRDB and Open-Meteo data (as supplied in your files) and open-source software "
        "including pvlib, scikit-learn, Streamlit and pandas. These remain subject to their own "
        "licences and terms."
    )

    st.subheader("8. No warranty and limitation of liability")
    st.write(
        "The app is provided \"as is\" and \"as available\", without warranties of any kind, express or implied, "
        "including accuracy, reliability or fitness for a particular purpose. To the fullest extent permitted "
        "by law, the developers are not liable for any loss or damage arising from the use of, or inability to use, the app."
    )

    st.subheader("9. Changes")
    st.write(
        "These conditions may be updated from time to time. Continued use of the app after a change means "
        "you accept the updated conditions."
    )

    st.caption("Last updated: December 2026")
