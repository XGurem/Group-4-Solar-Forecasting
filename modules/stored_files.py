import io
import streamlit as st


class StoredFile(io.BytesIO):
    """
    A saved copy of an uploaded file. It has the .name and .getvalue() that
    parse_weather_data() reads, so it can be used in place of an UploadedFile.
    """

    def __init__(self, name, data):
        super().__init__(data)
        self.name = name


def upload_and_remember(label, file_types, key):
    """
    An upload box that keeps its file for the rest of the browser session.

    Streamlit forgets an upload box's file when another menu page is opened, so the
    file's name and bytes are copied to st.session_state. While a file is stored, its
    name is shown with a Remove button instead of the upload box. Closing or refreshing
    the browser starts a new session, so nothing is kept after that.

    label      = text above the upload box
    file_types = allowed file endings, e.g. ["xlsx", "csv"]
    key        = a name that is different for every upload box (e.g. "record_file")

    Returns a StoredFile, or None if nothing has been uploaded yet.
    """
    saved_key = f"saved_{key}"

    # Nothing stored yet: show the upload box and store the file as soon as one is chosen
    if saved_key not in st.session_state:
        uploaded_file = st.file_uploader(label, type=file_types, key=key)

        if uploaded_file is not None:
            st.session_state[saved_key] = {
                "name": uploaded_file.name,
                "data": uploaded_file.getvalue(),
            }
            st.rerun()

        return None

    # A file is stored: show its name instead of the upload box
    saved = st.session_state[saved_key]

    st.caption(label)
    st.success(f"Using {saved['name']} for this session.")

    if st.button("Remove file", key=f"remove_{key}"):
        del st.session_state[saved_key]
        st.rerun()

    return StoredFile(saved["name"], saved["data"])
