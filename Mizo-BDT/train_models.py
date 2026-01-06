# train_models.py

import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import mean_squared_error, roc_auc_score

DATA_PATH = "misophonia_synthetic.csv"

def load_data(path: str):
    df = pd.read_csv(path)
    # Güvenlik için eksik değerleri temizleyelim (sentetikte olmamalı ama robust olsun)
    df = df.dropna(subset=["ai_risk_score", "followup_needed"])
    return df

def build_preprocessor(df: pd.DataFrame):
    # Kullanacağımız feature'lar
    cat_features = [
        "trigger_type",
        "context",
        "primary_emotion",
        "secondary_emotion",
        "phys_response",
        "behavior_reaction",
        "cbt_stage",
        "coping_strategy",
        "app_feature_used",
        "gender"
    ]

    num_features = [
        "age",
        "anticipation_level",
        "intensity",
        "avoidance_level"
    ]

    # Sadece ilgili kolonları varsa kullan
    cat_features = [c for c in cat_features if c in df.columns]
    num_features = [c for c in num_features if c in df.columns]

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_features),
            ("num", "passthrough", num_features),
        ]
    )

    return preprocessor, cat_features, num_features

def train_risk_model(df: pd.DataFrame, preprocessor):
    X = df
    y = df["ai_risk_score"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42
    )

    model = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("rf", RandomForestRegressor(
                n_estimators=200,
                random_state=42
            )),
        ]
    )

    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    print(f"[risk_model] Test MSE: {mse:.4f}")

    joblib.dump(model, "risk_model.pkl")
    print("[risk_model] risk_model.pkl kaydedildi.")

def train_followup_model(df: pd.DataFrame, preprocessor):
    X = df
    y = df["followup_needed"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    model = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("rf", RandomForestClassifier(
                n_estimators=200,
                class_weight="balanced",
                random_state=42
            )),
        ]
    )

    model.fit(X_train, y_train)
    y_proba = model.predict_proba(X_test)[:, 1]
    try:
        auc = roc_auc_score(y_test, y_proba)
        print(f"[followup_model] Test ROC-AUC: {auc:.4f}")
    except ValueError:
        print("[followup_model] ROC-AUC hesaplanamadı (etiket çeşitliliği yetersiz).")

    joblib.dump(model, "followup_model.pkl")
    print("[followup_model] followup_model.pkl kaydedildi.")

if __name__ == "__main__":
    df = load_data(DATA_PATH)
    preprocessor, cat_features, num_features = build_preprocessor(df)

    # Preprocessor'ı da ayrıca saklayabilirsin istersen:
    joblib.dump(preprocessor, "preprocessor.pkl")
    print("[info] preprocessor.pkl kaydedildi.")

    train_risk_model(df, preprocessor)
    train_followup_model(df, preprocessor)
