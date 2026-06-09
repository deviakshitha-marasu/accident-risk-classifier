import pickle
import numpy as np
import pandas as pd
import json
import os

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, '..', 'models', 'accident_risk_model.pkl')
COLUMNS_PATH = os.path.join(BASE_DIR, '..', 'models', 'feature_columns.json')

# Load model and feature columns once at startup
with open(MODEL_PATH, 'rb') as f:
    model = pickle.load(f)

with open(COLUMNS_PATH, 'r') as f:
    FEATURE_COLUMNS = json.load(f)

print(f"Model loaded successfully")
print(f"Feature columns loaded: {len(FEATURE_COLUMNS)} columns")

# Mappings
TIME_MAP = {
    'Morning': 0,
    'Afternoon': 1,
    'Evening': 2,
    'Night': 3
}

ZONE_MAP = {
    0: 'Safe',
    1: 'Dangerous'
}

ACTION_MAP = {
    'Safe': 'Routine patrol — no immediate action required',
    'Dangerous': 'Deploy patrol immediately — high risk zone detected'
}


def predict_zone(
    weather: str,
    light: str,
    junction: str,
    road_surface_conditions: str,
    road_surface_type: str,
    road_alignment: str,
    lanes: str,
    area: str,
    time_period: str,
    day_of_week: str
) -> dict:

    # Step 1 — build raw input
    raw_input = {
        'Time_period': TIME_MAP.get(time_period, 1),
        'Day_of_week': day_of_week,
        'Area_accident_occured': area,
        'Lanes_or_Medians': lanes,
        'Road_allignment': road_alignment,
        'Types_of_Junction': junction,
        'Road_surface_type': road_surface_type,
        'Road_surface_conditions': road_surface_conditions,
        'Light_conditions': light,
        'Weather_conditions': weather
    }

    # Step 2 — convert to dataframe
    input_df = pd.DataFrame([raw_input])

    # Step 3 — one-hot encode categorical columns
    categorical_cols = [
        'Day_of_week', 'Area_accident_occured', 'Lanes_or_Medians',
        'Road_allignment', 'Types_of_Junction', 'Road_surface_type',
        'Road_surface_conditions', 'Light_conditions', 'Weather_conditions'
    ]
    input_encoded = pd.get_dummies(input_df, columns=categorical_cols)

    # Step 4 — add missing columns as 0
    for col in FEATURE_COLUMNS:
        if col not in input_encoded.columns:
            input_encoded[col] = 0

    # Step 5 — add interaction features
    input_encoded['dark_no_junction'] = (
        (input_encoded.get(
            'Light_conditions_Darkness - no lighting', 0) == 1) &
        (input_encoded.get('Types_of_Junction_No junction', 0) == 1)
    ).astype(int)

    input_encoded['nojunction_dry_road'] = (
        (input_encoded.get('Types_of_Junction_No junction', 0) == 1) &
        (input_encoded.get('Road_surface_conditions_Dry', 0) == 1)
    ).astype(int)

    input_encoded['dark_dry_road'] = (
        (input_encoded.get(
            'Light_conditions_Darkness - no lighting', 0) == 1) &
        (input_encoded.get('Road_surface_conditions_Dry', 0) == 1)
    ).astype(int)

    input_encoded['peak_no_junction'] = (
        (input_encoded['Time_period'].isin([1, 2])) &
        (input_encoded.get('Types_of_Junction_No junction', 0) == 1)
    ).astype(int)

    # Step 6 — reorder to match training columns
    input_encoded = input_encoded[FEATURE_COLUMNS]

    # Step 7 — predict
    prediction = model.predict(input_encoded)[0]
    probability = model.predict_proba(input_encoded)[0]

    zone = ZONE_MAP[prediction]
    confidence = round(float(max(probability)), 2)
    dangerous_prob = round(float(probability[1]), 2)

    return {
        'zone': zone,
        'confidence': confidence,
        'action': ACTION_MAP[zone],
        'dangerous_probability': dangerous_prob
    }