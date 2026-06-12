# Smart Accident Risk Classification Using Traffic and Signal Data

**A Production-Grade MLOps System for Proactive Road Safety Management**

---

## Abstract

Road traffic accidents remain one of India's most critical public 
safety challenges, with over 155,000 fatalities recorded annually. 
Existing traffic management systems operate reactively — responding 
to accidents after they occur rather than preventing them. This 
project presents an end-to-end machine learning system that 
proactively classifies road zones as Safe or Dangerous by analysing 
historical accident patterns, real-time weather conditions, road 
surface characteristics, and lighting data. Deployed as a 
containerised REST API with an interactive web dashboard, the system 
enables City Traffic Departments to make data-driven patrol 
deployment decisions — targeting high-risk zones before accidents 
occur rather than after.

---

## 1. Problem Statement

| | |
|---|---|
| **Client** | City Traffic Department, India |
| **Problem** | No system exists to predict accident-prone zones in advance |
| **Objective** | Maximise accident risk prediction accuracy |
| **Constraint** | Minimise false alarms in predictions |
| **Success Criteria** | Reduce accidents at flagged zones by 20%, ML accuracy ≥ 85% |

---

## 2. System Overview

Officer enters city name

    System auto-fetches conditions

    Coordinates → Nominatim (OpenStreetMap)

    Live weather → OpenWeatherMap API

    Road locations → OpenStreetMap

Light condition → System time

    XGBoost classifier predicts each location

    🟢 Safe → Routine patrol

    🔴 Dangerous → Deploy patrol immediately

Interactive risk map rendered in browser

---

## 3. Dataset

| Attribute | Detail |
|---|---|
| **Source** | Road Accident Severity in India (Kaggle — Police Records) |
| **Size** | 12,316 accident records, 32 features |
| **Target** | Binary — Safe (Slight Injury) vs Dangerous (Serious + Fatal) |
| **Class Ratio** | 5.5:1 (Safe : Dangerous) |
| **Coverage** | Weather, road surface, junction type, light conditions, time |

---

## 4. Methodology

### 4.1 Exploratory Data Analysis

Key findings motivating feature selection and engineering:

- **Light conditions** emerged as the strongest predictor — 
  darkness with no lighting showed 2× the serious injury rate 
  compared to daylight
- **Junction type** showed moderate predictive power — 
  open roads (no junction) had the highest fatal proportion 
  due to unrestricted vehicle speed
- **Road surface** revealed a counterintuitive pattern — 
  dry roads were paradoxically more dangerous than flooded 
  surfaces, suggesting driver overconfidence at speed
- **Weather alone** proved a weak predictor — risk emerged 
  from combinations of conditions rather than single features

### 4.2 Preprocessing Pipeline
Raw CSV (12,316 × 32)

│

▼

Feature selection → 11 zone-relevant columns

│

▼

Mode imputation → missing values (<8% per column)

│

▼

Binary target → Slight → Safe (0), Serious+Fatal → Dangerous (1)

│

▼

One-hot encoding → 68 features

│

▼

Interaction features → 4 EDA-motivated combinations

│

▼

Stratified train/test split (80/20)

**Interaction Features Engineered:**

| Feature | Condition | Motivation |
|---|---|---|
| `dark_no_junction` | Darkness + No junction | Strongest EDA finding |
| `nojunction_dry_road` | No junction + Dry road | Speed overconfidence |
| `dark_dry_road` | Darkness + Dry road | Night overconfidence |
| `peak_no_junction` | Peak hours + No junction | Maximum speed conflict |

### 4.3 Model Selection

Five classifiers compared under identical conditions using 
Stratified K-Fold Cross Validation (k=5) with SMOTE applied 
inside each fold via ImbPipeline — preventing synthetic sample 
leakage into validation folds.

| Model | Recall | Precision | F1 | Accuracy |
|---|---|---|---|---|
| Logistic Regression | 0.006 | 0.183 | 0.011 | 0.843 |
| SVM | 0.036 | 0.207 | 0.060 | 0.829 |
| MLP | 0.195 | 0.233 | 0.208 | 0.777 |
| Random Forest | 0.222 | 0.221 | 0.221 | 0.759 |
| **XGBoost** | **0.600** | **0.190** | **0.289** | **0.545** |

XGBoost was selected based on superior Recall — the primary 
metric for a safety-critical system where missing a dangerous 
zone carries greater cost than a false alarm.

### 4.4 Hyperparameter Optimisation

Random Search (50 iterations) with Stratified K-Fold was 
applied exclusively to XGBoost. Three experiment versions 
were tracked in MLflow:

| Version | Scoring | Recall | Precision | F1 | Finding |
|---|---|---|---|---|---|
| V1 | Recall | 1.00 | 0.15 | 0.27 | Degenerate — predicted all Dangerous |
| V2 | F1 | 0.61 | 0.19 | 0.29 | Balanced — genuine learning |
| V3 | F-beta(0.5) | 0.38 | 0.19 | 0.26 | Higher accuracy, lower recall |
| **Final** | **F1** | **0.57** | **0.19** | **0.28** | **Selected** |

---

## 5. MLOps Architecture

Data → EDA → Preprocessing → Feature Engineering

│

┌─────────────────┘

│

▼

5-Model Comparison

SMOTE + K-Fold Pipeline

│

▼

XGBoost Selected

│

▼

Random Search Tuning

MLflow Experiment Tracking

│

▼

Model Registry

AccidentRiskClassifier v1

│

▼

FastAPI + Docker

│

▼

GitHub Actions CI/CD

│

▼

Evidently AI Drift Monitoring

---

## 6. Deployment

### Running with Docker

```bash
docker run -p 8000:8000 accident-risk-api
```

Open `http://localhost:8000/dashboard` in your browser.

### Running Locally

```bash
pip install -r requirements.txt
cd src
python -m uvicorn main:app --reload
```

### API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Health check |
| `/dashboard` | GET | Officer web interface |
| `/predict` | POST | Single zone prediction |
| `/city-risk-map` | POST | Full city risk analysis |
| `/city-risk-map/view` | POST | Interactive map |
| `/drift-check` | GET | Drift monitoring |

### Example

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "weather": "Raining",
    "light": "Darkness - no lighting",
    "junction": "No junction",
    "road_surface_conditions": "Wet or damp",
    "road_surface_type": "Asphalt roads",
    "road_alignment": "Tangent road with flat terrain",
    "lanes": "Undivided Two way",
    "area": "Other",
    "time_period": "Night",
    "day_of_week": "Friday"
  }'
```

```json
{
  "zone": "Dangerous",
  "confidence": 0.76,
  "action": "Deploy patrol immediately",
  "dangerous_probability": 0.76
}
```

---

## 7. Limitations

Despite systematic tuning across three experiment versions, 
Dangerous class Precision remained at 0.19 — indicating the 
available features provide insufficient discriminative power 
for high-precision detection. Incorporating additional data 
sources such as vehicle speed, traffic volume, and historical 
accident frequency per road segment would likely resolve this 
ceiling. Furthermore, all junctions within a city currently 
receive identical weather conditions — per-junction live 
condition fetching is deferred to Part 2.

---

## 8. Future Work

This project constitutes Part 1 of a two-part system. 
Part 2 will address current limitations through transfer 
learning — pre-training on the US Accidents dataset 
(7.7 million records, 2016–2023) and fine-tuning on 
Indian road accident data. Expected improvements include 
Dangerous class Precision > 0.40, GPS-based zone mapping, 
and per-junction real-time condition fetching.

---

## 9. Tech Stack

| Category | Technology |
|---|---|
| ML Model | XGBoost, Scikit-learn |
| Imbalance | SMOTE — imbalanced-learn |
| Experiment Tracking | MLflow 3.12 |
| API | FastAPI 0.136 |
| Containerization | Docker |
| CI/CD | GitHub Actions |
| Monitoring | Evidently AI |
| Maps | Folium |
| Weather | OpenWeatherMap API |
| Geocoding | Nominatim — OpenStreetMap |
| Frontend | HTML / CSS / JavaScript |

---

## 10. Project Structure
accident-risk-classifier/

├── src/

│   ├── main.py                 API endpoints

│   ├── predict.py              Prediction logic

│   ├── fetch_conditions.py     Weather + location

│   ├── map_generator.py        Folium map

│   ├── monitoring.py           Drift detection

│   └── static/index.html       Web dashboard

├── models/

│   └── feature_columns.json

├── notebooks/

│   ├── 01_eda.ipynb

│   ├── 02_preprocessing.ipynb

│   └── 03_model_training.ipynb

├── .github/workflows/ci.yml

├── Dockerfile

└── requirements.txt

---

**Author:** Devi Akshitha Marasu  
**GitHub:** [@deviakshitha-marasu](https://github.com/deviakshitha-marasu)  
**Status:** Part 1 Complete — Part 2 (Transfer Learning) in progress