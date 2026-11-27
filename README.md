# GmS Stat Cloud

GmS Stat Cloud is the browser-based version of GmS Stat.

## Modules

- Analyze & Graph
- Design Wizard
- Sample Size
- Lab Calculators

## Technology

Python, FastAPI, NumPy, Pandas, SciPy, Matplotlib, Statsmodels, Scikit-learn, HTML, CSS and JavaScript.

## Upload Limit

- Maximum HTTP request size: 25 MB, including uploaded files and form data.
- Larger requests are rejected with HTTP 413.

## Privacy and Temporary Storage

- No user accounts in the initial release.
- No permanent dataset storage.
- No permanent analysis history.
- Generated charts are stored temporarily.
- Chart links expire after 15 minutes.
- Render restarts, sleeping and redeployments may remove temporary files.

Do not upload confidential, identifiable, patient or sensitive research data.

## Run Locally

From the project root:

1. Create a Python virtual environment.
2. Activate the environment.
3. Install dependencies using `pip install -r backend/requirements.txt`.
4. Start the application using `uvicorn backend.main:app --host 127.0.0.1 --port 8000`.
5. Open http://127.0.0.1:8000 in your browser.

## Render Deployment

Create a new Web Service connected to this repository.

- Runtime: Python
- Root Directory: blank
- Build Command: `pip install -r backend/requirements.txt`
- Start Command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/health`

## Important

This is the initial cloud release of GmS Stat. It is a separate project from the GmS Stat desktop application.

The desktop application and its local data are not modified by this project.
