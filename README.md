[![Campaign Lab — Bank Marketing Prediction](assets/campaign-lab.jpg)](https://shreyashkaushal42111-beep.github.io/Bank-Marketing_Campaign_Prediction/app/)

<p align="center">
  <a href="https://shreyashkaushal42111-beep.github.io/Bank-Marketing_Campaign_Prediction/app/"><img alt="Open live demo" src="https://img.shields.io/badge/Live_Demo-008578?style=flat-square&amp;logo=streamlit&amp;logoColor=white"></a>
  <a href="https://github.com/shreyashkaushal42111-beep/Bank-Marketing_Campaign_Prediction/actions/workflows/container.yml"><img alt="Container and JavaScript tests" src="https://img.shields.io/github/actions/workflow/status/shreyashkaushal42111-beep/Bank-Marketing_Campaign_Prediction/container.yml?branch=main&amp;style=flat-square&amp;label=CI&amp;logo=githubactions&amp;logoColor=white"></a>
  <a href="#run-locally"><img alt="Python 3.13" src="https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white"></a>
  <a href="lab.py"><img alt="Streamlit app" src="https://img.shields.io/badge/Streamlit-C83E49?style=flat-square&amp;logo=streamlit&amp;logoColor=white"></a>
  <a href="#model-performance"><img alt="scikit-learn 1.9.0" src="https://img.shields.io/badge/scikit--learn-1.9.0-096883?style=flat-square&amp;logo=scikitlearn&amp;logoColor=white"></a>
  <a href="Dockerfile"><img alt="Docker" src="https://img.shields.io/badge/Docker-1965B3?style=flat-square&amp;logo=docker&amp;logoColor=white"></a>
</p>

# Campaign Lab | Bank Marketing Campaign Prediction

Which customers are most likely to subscribe to a term deposit? Campaign Lab ranks customers **before the first call**, explains individual scores, and turns an uploaded CSV into an interactive dashboard.

**[Open the live dashboard](https://shreyashkaushal42111-beep.github.io/Bank-Marketing_Campaign_Prediction/app/)** · [Score one customer](https://shreyashkaushal42111-beep.github.io/Bank-Marketing_Campaign_Prediction/) · [Download sample CSV](https://raw.githubusercontent.com/shreyashkaushal42111-beep/Bank-Marketing_Campaign_Prediction/main/new_customers.csv)

**Project presentation** · [Download PowerPoint (.pptx)](https://github.com/shreyashkaushal42111-beep/Bank-Marketing_Campaign_Prediction/raw/refs/heads/main/assets/Campaign-Lab.pptx) · [Download PDF](https://github.com/shreyashkaushal42111-beep/Bank-Marketing_Campaign_Prediction/raw/refs/heads/main/assets/Campaign-Lab.pdf)

The 11 slides cover the campaign objective, interactive dashboard, AI assistant, system architecture and model results on unseen customers.

**[Download the detailed project report (PDF, 13 pages)](https://github.com/shreyashkaushal42111-beep/Bank-Marketing_Campaign_Prediction/raw/refs/heads/main/assets/Campaign-Lab-Project-Report.pdf)**

The report explains the training data, model selection and test results. It compares seven outreach budgets, checks predicted scores against actual subscription rates and walks through a customer ranking.

## Watch the demo

Upload [bank.csv](bank.csv), select **student** on the job chart, then ask the assistant for the average balance by education. The dashboard and chat both use the same 360 selected rows.

[![Campaign Lab demo showing CSV upload, automatic dashboard creation, chart filtering and an AI chat response with a bar chart](assets/campaign-demo.gif)](https://shreyashkaushal42111-beep.github.io/Bank-Marketing_Campaign_Prediction/app/)

<details>
<summary>View full-dataset screenshots</summary>

![Performance overview showing 11,162 rows, a 47.4% mean model score and no missing cells or repeated rows](assets/screenshots/metrics.jpg)
![Average predicted subscription score by job alongside the distribution of customer scores](assets/screenshots/scores.jpg)

*Both screenshots show the full historical [bank.csv](bank.csv). The [held-out benchmark](#model-performance) below measures performance on unseen rows.*

</details>

## Try it with new customers

1. Open **CSV dashboard** and select **Try the sample CSV** or upload [new_customers.csv](new_customers.csv). The file contains three synthetic customers and no subscription outcomes.
2. Open **Ranked leads** and select a rank to see which features contributed to the score.
3. Upload the historical file for a larger example. Select a job bar and watch the KPIs, related charts and findings update together.
4. Ask **Which education groups have the highest average balance? Show the group sizes too.** Download the filtered CSV or a PDF with charts and findings.

The hosted app downloads a Python runtime on first use. For a faster first look, use the single-customer calculator above.

## Features

| Workflow | What you can do |
| --- | --- |
| Automatic CSV analysis | Inspect missing values, duplicate rows, outliers, correlations and exploratory clusters where supported. |
| Interactive dashboard | Combine chart selections with category, numeric range and date filters. Reset the selection to return to all rows. |
| CSV assistant | Ask questions in English, Hindi or Hinglish. Get English answers and charts based on the selected rows. |
| Campaign scoring | Rank new customers without retraining, inspect approximate Shapley contributions and export a shortlist. |
| Campaign planning | Explore historical results at different outreach budgets and review global permutation importance in the model report. |

### CSV requirements

General analysis works without bank-specific fields. For subscription scores, provide all 11 features using the [example format](new_customers.csv).

| Field group | Columns |
| --- | --- |
| Customer profile | `age`, `job`, `marital`, `education` |
| Account and loans | `balance`, `default`, `housing`, `loan` |
| Previous campaigns | `pdays` (−1 if never contacted), `previous`, `poutcome` |
| Optional | Anonymous `customer_id` and observed `deposit` (`yes`/`no` or `1`/`0`) for evaluation |

Use anonymized records. Only include information available when planning outreach.

## Project architecture

```mermaid
flowchart TD
    A[Historical bank.csv] --> B[Train and validate with scikit-learn]
    B --> C[Export scoring model and evaluation report]
    C --> D[Browser app with Stlite and Pyodide]
    C --> E[Single-customer calculator]
    F[Uploaded CSV] --> D
    D --> G[Profile data and score compatible rows]
    G --> H[Apply filters and chart selections]
    H --> I[KPIs, charts and findings]
    H --> J[CSV assistant]
    H --> K[PDF and CSV downloads]
    J --> L[Direct analysis or Qwen-assisted SQL]
    L --> M[Read-only SQLite query]
```

| Component | Source |
| --- | --- |
| Training, evaluation and explanations | [campaign.py](campaign.py) · [intelligence.py](intelligence.py) |
| Streamlit interface and analytics | [lab.py](lab.py) · [dashboard.py](dashboard.py) · [analysis_engine.py](analysis_engine.py) |
| PDF reports | [report.py](report.py) |
| Browser assistant and charts | [analyst.js](docs/app/analyst.js) · [query.js](docs/app/query.js) · [charts.js](docs/app/charts.js) |
| Model export and browser build | [export_web.py](export_web.py) · [build_browser.py](build_browser.py) |

The browser assistant handles common questions directly. More complex requests can use Qwen2.5 0.5B Instruct through Transformers.js in a web worker. The first model download can take several hundred megabytes. Check generated queries and group counts before relying on an answer.

## Model performance

**371 of the 447 highest-ranked customers subscribed** in the held-out test set. That is an 83.0% subscription rate against 47.4% overall, or **1.75× lift**. This measures historical ranking quality. It cannot establish how many subscriptions a call caused.

| Test rows | ROC AUC | Average precision | Brier loss |
| ---: | ---: | ---: | ---: |
| 2,233 | 0.727 | 0.739 | 0.206 |

A stratified 60/20/20 split with seed 42 separates training, validation and testing. Each pipeline fits scaling and one-hot encoding on training rows only. Histogram gradient boosting achieved 0.716 validation average precision and logistic regression achieved 0.703.

The pre-call model excludes call duration, current campaign contact count, contact channel and call date. Before operational use, validate on a later campaign, check calibration and review differences across demographic groups. Age and marital status are among the inputs.

For background, see [UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing). The [original notebook](PredictionModel.ipynb) and [legacy app](bank_marketing_app.py) use call duration, so their results address a different prediction task.

## Run locally

Use Python 3.13 in a fresh virtual environment.

```bash
git clone https://github.com/shreyashkaushal42111-beep/Bank-Marketing_Campaign_Prediction.git
cd Bank-Marketing_Campaign_Prediction
python -m pip install -r requirements.txt
python -m streamlit run lab.py
```

Open [localhost:8501](http://localhost:8501). Keep `bank.csv` in the project for initial model fitting.

<details>
<summary>Optional local AI, Docker and experiment tracking</summary>

For generative chat, start Ollama and run `ollama pull qwen2.5:1.5b`. Choose **Generative chat** under **Ask AI**. Configure `OLLAMA_MODEL` and `OLLAMA_URL` as needed. Use a trusted endpoint because prompts may contain data examples and conversation history.

```bash
docker build -t campaign .
docker run --rm -p 127.0.0.1:8501:8501 --add-host=host.docker.internal:host-gateway -e OLLAMA_URL=http://host.docker.internal:11434 campaign
```

To compare training runs, launch [MLflow](http://localhost:5000) from the repository root.

```bash
python -m pip install -r requirements-tracking.txt
python track.py
mlflow ui --backend-store-uri sqlite:///campaign.db
```

</details>

<details>
<summary>Tests and browser build</summary>

Use Node.js 24 for the JavaScript checks. The parity test compares browser scores with Python predictions across the entire historical CSV.

```bash
python -m unittest
python check_streamlit.py
node test_language.cjs
node test_analytics.cjs
python export_web.py --check
node check_web.cjs
```

After changing the model, regenerate the export with `python export_web.py` and rebuild the hosted app with `python build_browser.py`. Repeat the checks before publishing.

</details>
