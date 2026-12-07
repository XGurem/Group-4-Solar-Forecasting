import streamlit as st
from datetime import date
import modules.weather_data_extractor as wde
import modules.solar_forecasting as sf
import modules.stored_files as stf


def show_training_page():

    #======================TRAIN AI FORECAST MODEL=================================================
    st.title("Train AI Forecast Model")
    st.caption(
        "The model learns from every day in the training file and is saved to the models folder. "
        "Pick it on the Home page to use it in the forecast."
    )

    # The file is kept for the rest of the browser session (see modules/stored_files.py)
    training_file = stf.upload_and_remember(
        "Upload Training Data Excel or CSV File",
        ["xlsx", "csv"],
        "training_file"
    )

    # Kept in session_state under a "saved_" name so it is still filled in after another menu page is opened
    model_name = st.text_input(
        "Model name",
        value=st.session_state.get("saved_model_name", f"solar_forecast_model_{date.today():%Y%m%d}"),
        help="Letters, numbers, - and _ only. A model with the same name is replaced."
    )
    st.session_state["saved_model_name"] = model_name

    clean_name = sf.clean_model_name(model_name)
    if not clean_name:
        st.warning("Please enter a model name.")
    elif f"{clean_name}.joblib" in [path.name for path in sf.list_model_paths()]:
        st.warning(f"A model named {clean_name}.joblib already exists and will be replaced.")

    train_clicked = st.button("Train and save model", disabled=training_file is None or not clean_name)

    if train_clicked:
        training_data = wde.parse_weather_data(training_file)

        # parse_weather_data returns None if the file couldn't be read (it already showed the error)
        if training_data is not None:
            with st.spinner("Training the forecast model..."):
                trained = sf.train_forecast_model(training_data["Complete Weather Data"])

            if trained is None:
                st.error(f"Not enough data to train the forecast model. Upload at least {sf.MIN_DAYS_NEEDED} days of hourly data.")
            else:
                saved_name = sf.save_trained_model(trained, clean_name)

                # The Home page selects this model next time it opens
                st.session_state["saved_selected_model"] = saved_name

                st.success(
                    f"Model saved as {saved_name}. Trained on {trained['train_days']} days "
                    f"from {trained['train_start']:%d %b %Y} to {trained['train_end']:%d %b %Y}."
                )

    if training_file is None:
        st.info("Upload a training file to train a new model.")