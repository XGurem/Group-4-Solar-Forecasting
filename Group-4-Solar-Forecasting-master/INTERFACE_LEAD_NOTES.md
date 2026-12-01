# Interface Lead Notes — SolarCast AI

## What changed
- Replaced the incomplete sidebar routing in `app.py` with four working pages:
  Overview, Solar Forecast, User Guide and About.
- Connected the Solar Forecast page to the existing `show_dashboard()` function.
- Added a consistent visual theme using Streamlit Markdown and CSS.
- Added user-facing guidance for file uploads, model training and result interpretation.
- Kept the existing forecasting, simulation, calculation and data-extraction modules intact.

## Run the application
Open a terminal in the project folder and run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Interface code concepts
- `st.set_page_config(...)`: sets the browser tab title, icon and page layout. It must be called before other Streamlit elements.
- `st.markdown(...)`: displays Markdown or HTML. The CSS inside the style block controls visual appearance.
- `with st.sidebar:`: places navigation and branding in the left sidebar.
- `st.radio(...)`: creates the page selector. The selected text is stored in `page`.
- `if / elif`: checks which page the user selected and decides what content to display.
- `st.columns(3)`: divides a row into three columns.
- `with c1:`: places the following content inside the first column.
- `st.expander(...)`: creates a section that can be opened and closed.
- `show_dashboard()`: calls the dashboard function already written in `modules/dashboard.py`. This is how the main app connects to the team's existing interface and project logic.

## Important integration note
The existing `modules/dashboard.py` contains its own inputs, file uploaders, charts and results. This update does not rewrite those calculations. It makes the main application navigation clearer and provides an Overview, User Guide and About page around the existing forecasting workspace.

Some menu items from the old `app.py` were placeholders and did not have corresponding page functions. The new navigation only advertises pages that are implemented in this entry point.
