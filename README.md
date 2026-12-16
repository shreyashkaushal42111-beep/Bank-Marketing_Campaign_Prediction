# Campaign Lab | Bank marketing

CSV dashboard before a call and explore how many historical subscribers appear in a limited outreach list.

[Launch the full Streamlit app](https://shreyashkaushal42111-beep.github.io/Bank-Marketing_Campaign_Prediction/app/) · [Quick predictor](https://shreyashkaushal42111-beep.github.io/Bank-Marketing_Campaign_Prediction/)

The hosted app runs Streamlit in your browser using Stlite. The first visit downloads the Python runtime. For a quick demo, choose **CSV dashboard** and **Try the sample CSV** or upload [these three example customers](new_customers.csv). Select a rank to inspect its score and download the results. Use anonymous data.

## Interactive dashboard and PDF reports

Click a category bar, histogram bin, line point or scatter point to narrow the CSV dashboard. The selected chart retains its comparison context. Click another chart to intersect selections, click a selected mark to release it or use Clear chart filters. Manual filter changes reset chart selections. The PDF uses only the final selection, including on the chart you clicked.

Use the category and numeric selectors to add filters. Date controls appear for recognized dates. Filters combine with AND across fields and OR within one category. Reset filters returns to the original file. The overview, charts, lead list, and CSV assistant use the selected rows. Outreach budget and Model report remain historical benchmarks. Download PDF report exports the active filters, metrics, insights and charts. Download filtered CSV exports the matching records.

## Automatic dashboard

Upload a file in the first tab. The app checks every column, reports missing cells and duplicate rows, selects charts based on the available dates, categories and numeric measures, and offers a findings download. No prompt is required. Bank-format files also get lead scores. On larger datasets, the dashboard explores two clusters using K-means and reports numeric associations. These are exploratory patterns. Date summaries include partial periods and duplicate rows remain in the calculations.

**Upload a CSV in CSV dashboard and choose Ask AI → Open CSV assistant.** Ask in English, Hindi or Hinglish. The hosted chat handles supported calculations directly in SQLite. It uses Qwen2.5 0.5B Instruct for more complex wording. Each answer shows timing and an expandable calculation. Previous calculations are used only when selected. The interface and result labels are in English. Original data values retain their spelling. Inspect the calculation for interpretation errors. Up to 50 output rows are shown. This works with other tables too, while scoring still requires the bank features.

The first model-assisted question downloads several hundred MB. Direct calculations skip that download. Rows stay on the device in the hosted app. Replacing or removing the upload resets the conversation. Without a file the assistant uses historical benchmark context. Use anonymized data.

### Fast analysis and charts

Try “Compare average balance by job where age > 30 and loan = no”, “Top 5 cities by total revenue with at least 10 customers”, “Monthly revenue growth” or “Correlation between age and balance”. Monthly trends require ISO dates in a date or timestamp column. Growth compares consecutive months and is unavailable for a zero baseline. Conversion uses valid yes/no or 1/0 deposit outcomes.

The hosted assistant plots group comparisons as bars, time series as lines and numeric relationships as scatter plots. It plots up to 50 result rows and three metrics. Pearson correlation uses all complete numeric pairs returned by the query. Ask for “table only” to skip charts. Verify the generated calculation before relying on an answer.

To update the browser app after training, run the web export and parity checks below, then run `py build_browser.py` and commit the regenerated docs/app files.

## Local generative AI with Ollama

Install Ollama, start it and run `ollama pull qwen2.5:1.5b`. In the Streamlit Ask AI tab choose Generative chat. Set OLLAMA_MODEL to change the model or OLLAMA_URL to choose a trusted server. The assistant sends recent chat and aggregate test statistics, never the uploaded CSV. Verify generated answers against the report. Quick lookup works without a model server.

## Docker

Run `docker build -t campaign .` then `docker run --rm -p 127.0.0.1:8501:8501 --add-host=host.docker.internal:host-gateway -e OLLAMA_URL=http://host.docker.internal:11434 campaign`. Open http://localhost:8501. Chat requires a reachable host Ollama server.

## MLflow experiments

Install `py -m pip install -r requirements-tracking.txt`, run `py track.py` and start `mlflow ui --backend-store-uri sqlite:///campaign.db` in the same directory. Open http://localhost:5000. Runs record the split, winning model, validation scores, test metrics and lift. Set MLFLOW_TRACKING_URI to use an alternate store.

## Verify the web model

Run `py export_web.py --check` followed by `node check_web.cjs` before publishing a changed model. The exporter reads scikit-learn 1.9 histogram tree internals. The parity test checks every bank.csv row against Python predictions.


## Run locally

From the extracted project folder with Python 3.13, run

```powershell
py -m pip install -r requirements.txt
py -m streamlit run lab.py
```

Use CSV dashboard to download an example input and upload a CSV with the same fields. Keep pdays = -1 for never contacted. Use anonymous data. Run `py campaign.py` and `py -m unittest` to reproduce the benchmark and run tests.

## New customers and AI explanations

Use New customer for manual entry or CSV dashboard for a separate CSV. Try new_customers.csv with three synthetic customers absent from bank.csv. No deposit label is required. Uploads are scored without retraining. Keep bank.csv in the project for initial model fitting.

Required columns are age, balance, pdays, previous, job, marital, education, default, housing, loan and poutcome. Use whole numbers for the first four and the historical category names for the rest. Unseen categories are encoded as zeros in their feature group and flagged. Check warnings before interpreting rankings.

Select a rank to see approximate Shapley contributions from 64 randomized feature orderings with historical background rows. Correlated fields may produce unrealistic combinations. Ask AI uses local TF-IDF retrieval over four supported topics and reports historical test metrics only.

## Shortlists and evaluation

Choose a shortlist size in CSV dashboard and export the highest-scoring rows. The app flags repeated profiles and missing or repeated IDs when customer_id is supplied. It keeps all rows, so review warnings before using the export.

For an independent completed campaign, include deposit (yes/no or 1/0) to compare shortlist and overall conversion and measure Brier loss and ROC AUC. Labels never enter prediction. Incomplete labels disable evaluation only. ROC AUC requires both outcomes.

## Benchmark

A stratified 60/20/20 random split (seed 42) separates training, model selection and testing. Each pipeline fits scaling and one-hot encoding on training rows. The model excludes call duration, current campaign count, channel and call date. Previous campaign history must already be known.

| Candidate | Validation average precision |
|---|---:|
| Logistic regression | 0.703 |
| Histogram gradient boosting | 0.716 |

Gradient boosting scored 0.727 ROC AUC, 0.739 average precision and 0.206 Brier loss on 2,233 held-out customers. Of the 447 highest ranked customers, 371 subscribed (83.0% vs 47.4% overall, 1.75x lift).

## Limits

This sample has a high subscription rate. Treat scores as relative rankings. Validate against later campaigns and check calibration before estimating returns. Age and marital status may introduce bias. Audit group outcomes and feature suitability before operational use. A randomized control group would be needed to measure incremental impact.

---

## Original experiment (includes call duration)
# Bank Marketing Campaign Prediction

An educational machine-learning project that uses a Random Forest classifier to predict whether a customer subscribed to a term deposit during a phone campaign.

[View the notebook](PredictionModel.ipynb) · [Browse the dataset](bank.csv) · [Run the Streamlit app](#run-the-streamlit-app)

## Run the Streamlit app

Keep the bundled `bank.csv` alongside `bank_marketing_app.py` and run these commands from the repository directory.

```sh
python -m pip install streamlit pandas numpy matplotlib seaborn scikit-learn
python -m streamlit run bank_marketing_app.py
```

Open [localhost:8501](http://localhost:8501/). The app has three tabs.

- **Prediction** uses the customer and campaign inputs from the sidebar to show an example prediction.
- **Model Performance** shows the held-out results, including the confusion matrix and feature importances.
- **Data Explorer** lets you inspect the campaign dataset.

## Reproduce the notebook

Install JupyterLab with `python -m pip install jupyterlab`, open [`PredictionModel.ipynb`](PredictionModel.ipynb), and run its cells from top to bottom. It uses the dependencies installed above and reads the bundled CSV.

The CSV contains 11,162 records and 17 columns, including the `deposit` target. The notebook one-hot encodes the categorical features and uses a stratified 80/20 split with random seed 42. Its saved output records 86.07% accuracy, 0.83 precision and 0.89 recall for the positive class, and 0.86 positive-class F1 on 2,233 held-out records.

The dataset includes `duration`, the length of the current call. That value is available only after the call. To evaluate an outreach-prioritization model, exclude `duration` and use features available before the call.

## Repository files

| File | Purpose |
| --- | --- |
| [`PredictionModel.ipynb`](PredictionModel.ipynb) | Walkthrough of data inspection, encoding, training, and evaluation. |
| [`bank_marketing_app.py`](bank_marketing_app.py) | Streamlit demo for predictions and inspecting results. |
| [`bank.csv`](bank.csv) | Campaign records used by both entry points. |

Dataset reference: [UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing).
