import csv
import streamlit as st
from streamlit.runtime.uploaded_file_manager import UploadedFile
from openpyxl import load_workbook


def extract_weather_data(rows):
    clearsky_ghi = []
    ghi = []
    temperature = []
    wind_speed = []
    forecasted_ghi = []
    forecasted_temperature = []
    complete_weather_data = []

    for row in rows:
        base = {
            "Year": row["Year"],
            "Month": row["Month"],
            "Day": row["Day"],
            "Hour": row["Hour"],
            "Minute": row["Minute"],
        }

        clearsky_ghi.append({
            **base,
            "Clearsky GHI": row["Clearsky GHI"]
        })

        ghi.append({
            **base,
            "GHI": row["GHI"]
        })

        temperature.append({
            **base,
            "Temperature": row["Temperature"]
        })

        wind_speed.append({
            **base,
            "Wind Speed": row["Wind Speed"]
        })

        forecasted_ghi.append({
            **base,
            "Forecasted GHI": row["Forecasted GHI"]
        })

        forecasted_temperature.append({
            **base,
            "Forecasted Temperature": row["Forecasted Temperature"]
        })

        complete_weather_data.append({
            **base,
            "Clearsky GHI": row["Clearsky GHI"],
            "GHI": row["GHI"],
            "Temperature": row["Temperature"],
            "Wind Speed": row["Wind Speed"],
            "Forecasted GHI": row["Forecasted GHI"],
            "Forecasted Temperature": row["Forecasted Temperature"]
        })

    return {
        "Clearsky GHI": clearsky_ghi,
        "GHI": ghi,
        "Temperature": temperature,
        "Wind Speed": wind_speed,
        "Forecasted GHI": forecasted_ghi,
        "Forecasted Temperature": forecasted_temperature,
        "Complete Weather Data": complete_weather_data
    }


def parse_weather_data(uploaded_file : UploadedFile):

    if uploaded_file is not None:
        try:
            # Read every row into a list of dictionaries called rows (one dictionary per row).
            # Skip empty rows. Use the header row as the dictionary keys.

            # Checks the file type so both csv and excel files can be read
            if uploaded_file.name.lower().endswith(".csv"):

                #Read csv file
                text = uploaded_file.getvalue().decode("utf-8-sig").splitlines()
                csv_rows = list(csv.reader(text))

                #Read column headings
                if len(csv_rows) >= 3:
                    headers = csv_rows[2]
                else:
                    headers = []

                # csv values are all text, so convert them to numbers where possible
                data_rows = []
                for values in csv_rows[3:]:
                    converted = []

                    for value in values:
                        if value.strip() == "":
                            converted.append(None)
                        else:
                            try:
                                number = float(value)
                                converted.append(int(number) if number.is_integer() else number)
                            except ValueError:
                                # Left as text so the row is flagged as bad data
                                converted.append(value)

                    data_rows.append(converted)

            else:

                #Read excel file      
                workbook = load_workbook(
                    uploaded_file,
                    data_only=True,
                )
                sheet = workbook.active

                #Read column headings
                headers = []  
                for cell in sheet[3]:
                    headers.append(cell.value)

                data_rows = list(sheet.iter_rows(min_row=4, values_only=True))

            # Removes empty headings at the end of the header row (the csv has blank columns after "Forecasted Temperature")
            while headers and (headers[-1] is None or str(headers[-1]).strip() == ""):
                headers.pop()

            # Columns that every row must have a valid number in
            required_columns = [
                "Year", "Month", "Day", "Hour", "Minute",
                "Clearsky GHI", "GHI", "Temperature", "Wind Speed",
                "Forecasted GHI", "Forecasted Temperature"
            ]

            #Read data rows (data starts on row 4), keeping the file row number for error messages
            rows = []
            for row_number, values in enumerate(data_rows, start=4):
                # Skips empty rows
                if all(value is None for value in values):
                    continue

                row = dict(zip(headers, values))
                row["Row"] = row_number
                rows.append(row)

            # Checking that there is a header variable that has data
            if not headers or all(header is None or str(header).strip() == "" for header in headers):
                st.warning(
                    "The file does not contain column headings."
                )


            # Ensures there are no empty headers
            elif any(
                header is None or str(header).strip() == ""
                for header in headers
            ):
                st.error(
                    "Please provide a heading for every column."
                )

            # Ensures every column needed for the weather data exists
            elif any(column not in headers for column in required_columns):
                st.error(
                    "The file is missing one or more required columns."
                )

            # Warns if there are no weather records
            elif not rows:
                st.warning(
                    "The file contains no weather records."
                )

            else:
        
                bad_rows_count = 0
                valid_rows = []
    
                for row in rows:
                    bad_columns = []

                    for column in required_columns:
                        value = row[column]

                        # Checks the value is indeed a number and not a bool or any other data type (boolean check necessary as bools are saved as integers)
                        if not isinstance(value, (int, float)) or isinstance(value, bool):
                            bad_columns.append(column)

                    if bad_columns:
                        # Sends an error for the bad row and omits it from the valid rows
                        st.error(
                            f"Row {row['Row']} omitted. Missing or incorrect data in: "
                            f"{', '.join(bad_columns)}"
                        )
                        bad_rows_count += 1
                    else:
                        # Adds perfect rows to a seperate list for calculation purposes
                        valid_rows.append(row)
                        
                # Display the row count with a missing value/incorrect format
                if(bad_rows_count > 0):
                    st.warning(
                        f"{bad_rows_count} bad row(s) detected."
                        " Ensure the column data type is correct(numbers)."
                        " Bad row(s) WON'T be used in any count/calculations"
                    )

                if valid_rows:
                    return extract_weather_data(valid_rows)
                else:
                    st.warning(
                        "The file contains no valid weather records."
                    )
            
        except Exception as error:
            st.error(
                f"Unable to read the file: {error}"
            )
    else:
        st.info(
            "Please upload an Excel or CSV file to continue."
        )