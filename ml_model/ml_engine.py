"""
AQMPS Machine Learning Engine
Random Forest Regressor for AQI Prediction
Ayushi Prajapati | 245810694042 | MCA Sem IV | GTU
"""
import numpy as np
import pandas as pd
import pickle
import os
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent.parent / 'ml_model' / 'aqi_model.pkl'


def generate_training_data():
    """Generate synthetic but realistic AQI training data"""
    np.random.seed(42)
    n = 5000

    pm25 = np.random.exponential(scale=40, size=n).clip(5, 500)
    pm10 = pm25 * np.random.uniform(1.5, 2.5, n) + np.random.normal(0, 10, n)
    pm10 = pm10.clip(10, 600)
    no2 = np.random.exponential(scale=30, size=n).clip(5, 200)
    so2 = np.random.exponential(scale=15, size=n).clip(2, 100)
    co = np.random.exponential(scale=1.5, size=n).clip(0.1, 20)

    # AQI formula based on dominant pollutant
    aqi = (
        0.40 * (pm25 / 500) * 500 +
        0.25 * (pm10 / 600) * 500 +
        0.15 * (no2 / 200) * 200 +
        0.10 * (so2 / 100) * 100 +
        0.10 * (co / 20) * 100 +
        np.random.normal(0, 8, n)
    ).clip(0, 500)

    return pd.DataFrame({
        'pm25': pm25,
        'pm10': pm10,
        'no2': no2,
        'so2': so2,
        'co': co,
        'aqi': aqi
    })


def train_model():
    """Train Random Forest Regressor and save model"""
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
    import math

    print("Generating training data...")
    df = generate_training_data()

    X = df[['pm25', 'pm10', 'no2', 'so2', 'co']]
    y = df['aqi']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    print("Training Random Forest Regressor...")
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    rmse = math.sqrt(mean_squared_error(y_test, y_pred))
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    print(f"Model Performance:")
    print(f"  RMSE : {rmse:.2f}")
    print(f"  MAE  : {mae:.2f}")
    print(f"  R²   : {r2:.4f}")

    os.makedirs(MODEL_PATH.parent, exist_ok=True)
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump({'model': model, 'version': 'v1.0', 'rmse': rmse, 'mae': mae, 'r2': r2}, f)

    print(f"Model saved to {MODEL_PATH}")
    return model, rmse, mae, r2


_model_cache = None


def load_model():
    """Load model from disk (cached)"""
    global _model_cache
    if _model_cache is not None:
        return _model_cache

    if MODEL_PATH.exists():
        with open(MODEL_PATH, 'rb') as f:
            data = pickle.load(f)
        _model_cache = data
        return _model_cache
    else:
        print("Model not found, training now...")
        model, rmse, mae, r2 = train_model()
        _model_cache = {'model': model, 'version': 'v1.0', 'rmse': rmse, 'mae': mae, 'r2': r2}
        return _model_cache


def predict_aqi(pm25, pm10, no2=0, so2=0, co=0):
    """Predict AQI from pollutant values"""
    data = load_model()
    model = data['model']

    features = np.array([[
        float(pm25), float(pm10),
        float(no2), float(so2), float(co)
    ]])

    prediction = model.predict(features)[0]
    prediction = max(0, min(500, prediction))

    return round(prediction, 1)
