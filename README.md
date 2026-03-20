# Rainwater Harvesting Viability Tool

A Streamlit prototype for evaluating rainwater harvesting viability in Barangay Bagong Silangan, Quezon City.

## Included features
- Monthly rainwater harvest estimation
- Monthly non-potable demand estimation
- Tank storage simulation
- Reliability and demand coverage evaluation
- Annual savings and simple payback
- Basic architectural and engineering remarks
- CSV export of results

## Folder contents
- `app.py` - main Streamlit app
- `requirements.txt` - required Python packages
- `data/rainfall_bagong_silangan_sample.csv` - editable sample rainfall data

## How to run locally
1. Extract the ZIP file.
2. Open a terminal in the project folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app:
   ```bash
   streamlit run app.py
   ```

## How to deploy to Streamlit Community Cloud
1. Upload these files to a GitHub repository.
2. In Streamlit Community Cloud, create a new app.
3. Point it to `app.py`.
4. Streamlit will install packages from `requirements.txt`.

## Notes
- The rainfall CSV included here is only a sample starter dataset.
- You can replace the monthly rainfall values with PAGASA or site-specific data later.
- This Version 1 is intentionally single-file and easy to modify.
