# AGSE — AI-Powered Grid Stability and Response-Planning Engine

Can short-term electrical grid stress be predicted by integrating heterogeneous public energy data?
This project pipelines four independent sources — OPSD (demand, renewable generation, prices), PJM
(regional load), NREL (EV-charging profiles) and Pecan Street (prosumer smart meters) — through an
eight-stage automated pipeline into PostgreSQL, then layers prediction, risk scoring, anomaly detection
and reinforcement-learning-based response planning on top.

Datathon entry: **Special Mention Award** (first among ten competing teams).

## What's inside

- **`pipelines/`** — automated ingestion and cleaning; each source is independently cleaned and
  temporally aligned; feature sets, trained models and evaluation metrics are persisted in PostgreSQL
  so comparisons are reproducible
- **`models/`** — XGBoost and Random Forest stress predictors, risk scoring, anomaly detection,
  and a PPO agent (`ppo_agent.py`, custom grid environment in `rl_environment.py`) trained to explore
  response-planning policies; training statistics and the trained policy are saved for analysis
- **`dashboard/`** — Streamlit monitoring frontend; Tableau workbook with a data dictionary so
  results stay interpretable beyond training metrics
- **`backend/`** — API layer

## Results (held-out evaluation)

| Component | Result |
|---|---|
| XGBoost stress classifier | 99.94% accuracy |
| Random Forest | 100% accuracy on the same split |
| Risk scoring | 0–100 layered over model output |
| PPO agent | response policies trained in a custom grid environment |

See `AGSE_COMPLETE_SUMMARY.md` for full metrics, `MODEL_TRAINING_ANALYSIS.md` for training analysis,
and `DATA_SOURCES_DOCUMENTATION.md` for source documentation and alignment decisions.

## Stack

Python, Pandas, scikit-learn, XGBoost, PyTorch (PPO), PostgreSQL, Streamlit, Tableau.

```bash
pip install -r requirements.txt
python models/train_models.py       # retrain and persist models + metrics
streamlit run dashboard/app.py
```
