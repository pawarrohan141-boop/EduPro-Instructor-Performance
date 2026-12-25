# EduPro project walkthrough

## Start in Jupyter

1. Extract the project ZIP to a folder.
2. Open a terminal in the extracted EduPro folder.
3. Install Python packages using `python -m pip install -r requirements.txt` and `python -m pip install notebook matplotlib`.
4. Start Jupyter with `python -m notebook`.
5. Open `EduPro_Analysis.ipynb` and run cells from top to bottom with Shift + Enter.
6. Save the notebook. Charts and tables are written to the `results` folder.

## Data

The CSV files are extracts of the supplied workbook, containing the fields required for this project. The Users sheet and unrelated transaction fields are excluded. To load the original workbook, edit the workbook path in the notebook. Required sheet names are Teachers, Courses and Transactions. Ratings must be on a 0–5 scale. Each transaction is counted as an enrollment proxy.

## Dashboard

From the project folder, run `python -m streamlit run app.py`. Use the sidebar filters and the four tabs. Upload a replacement workbook to refresh the dashboard. Keep the project files together.

## Interpretation

Course ratings belong to courses. A course may have multiple teachers. Pair-level summaries can therefore repeat course ratings. The dashboard and notebook describe associations, and the enrollment ratio can be unstable for small groups.
