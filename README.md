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
