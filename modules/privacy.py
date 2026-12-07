import streamlit as st


def show_privacy():

    # ===================================
    # PRIVACY NOTICE PAGE
    # ===================================
    st.title("Privacy Notice")
    st.caption("How the Solar Energy Forecasting app handles your information.")

    st.subheader("Summary")
    st.info(
        "The app has no accounts, no login and no advertising or tracking code of its own. "
        "It only uses what you type in or upload, to produce results on screen."
    )

    st.subheader("What the app collects")
    st.markdown(
        """
- **Values you enter**, such as panel wattage, irradiance, performance ratio, peak sun hours, selected dates and the selected model.
- **Files you upload**: solar record or training files (Excel or CSV) containing weather and irradiance data.
  These contain weather measurements and timestamps, not personal details such as names or contact information.
- **Model names** you type on the Training page.

The app does not ask for your name, email address, phone number, location or payment details.
        """
    )

    st.subheader("How your information is used")
    st.markdown(
        """
- To calculate and display power and energy estimates, simulations and charts.
- To train, save and run the AI forecast model.
- To keep your inputs filled in while you move between pages during the same visit.
        """
    )

    st.subheader("Where it is stored and for how long")
    st.markdown(
        """
- **Session data.** Your inputs and uploaded files are held in memory for your browser session only.
  Use the **Remove file** button to clear an uploaded file, or close or refresh the browser, to
  end the session and discard it.
- **Trained models.** When you click *Train and save model*, the model (a `.joblib` file) and a small `.json` file
  with its training dates and number of days are saved in the app's models folder. They are kept until
  someone deletes or replaces them. The training data itself is not saved.
        """
    )

    st.subheader("Sharing")
    st.write(
        "The app does not sell your information or send your uploaded files to third parties. "
        "Saved models may be visible to other users of the same installation (see the Conditions of Use). "
        "If the app is hosted on a service such as Streamlit Community Cloud or another server, that host may keep its own "
        "technical logs, which are governed by the host's own privacy policy."
    )

    st.subheader("Security")
    st.write(
        "Reasonable care is taken, but no system is completely secure. Please avoid uploading files that "
        "contain confidential or personal information."
    )

    st.subheader("Your choices")
    st.markdown(
        """
- Remove an uploaded file at any time with **Remove file**.
- Close the browser tab to end your session.
- Ask the app administrator to delete any saved model you no longer want kept.
        """
    )

    st.subheader("Changes and contact")
    st.write(
        "This notice may be updated as the app changes. Questions can be directed to the project team (Group 4)."
    )

    st.caption("Last updated: December 2026")
