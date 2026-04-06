import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.schemas.prediction import PredictionInput

NUMERIC_FEATURES = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]

CATEGORICAL_FEATURES = [
    "gender",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

_PYDANTIC_TO_DATASET_MAP = {
    "gender": "gender",
    "senior_citizen": "SeniorCitizen",
    "partner": "Partner",
    "dependents": "Dependents",
    "tenure": "tenure",
    "phone_service": "PhoneService",
    "multiple_lines": "MultipleLines",
    "internet_service": "InternetService",
    "online_security": "OnlineSecurity",
    "online_backup": "OnlineBackup",
    "device_protection": "DeviceProtection",
    "tech_support": "TechSupport",
    "streaming_tv": "StreamingTV",
    "streaming_movies": "StreamingMovies",
    "contract": "Contract",
    "paperless_billing": "PaperlessBilling",
    "payment_method": "PaymentMethod",
    "monthly_charges": "MonthlyCharges",
    "total_charges": "TotalCharges",
}

# Training data / column_stats use dataset column names; prediction logs store API (snake_case) keys.
DATASET_COLUMN_TO_API_FIELD = {ds: py for py, ds in _PYDANTIC_TO_DATASET_MAP.items()}


def _clean_total_charges(df: pd.DataFrame) -> pd.DataFrame:
    """Handle TotalCharges spaces → NaN → 0."""
    df = df.copy()
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)
    return df


def _build_column_transformer() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(
                    drop="first", handle_unknown="ignore", sparse_output=False
                ),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )


def preprocess_dataframe(
    df: pd.DataFrame, target_col: str = "Churn"
) -> tuple[pd.DataFrame, pd.Series]:
    df = df.drop(columns=["customerID"], errors="ignore")
    df = _clean_total_charges(df)

    y = df[target_col].map({"Yes": 1, "No": 0}).astype(int)
    X_raw = df.drop(columns=[target_col])

    ct = _build_column_transformer()
    X_transformed = ct.fit_transform(X_raw)

    feature_names = ct.get_feature_names_out().tolist()
    X_out = pd.DataFrame(X_transformed, columns=feature_names, index=X_raw.index)

    return X_out, y


def build_preprocessing_pipeline(df: pd.DataFrame) -> ColumnTransformer:
    """Return a fitted ColumnTransformer for use inside a sklearn Pipeline."""
    df = df.drop(columns=["customerID", "Churn"], errors="ignore")
    df = _clean_total_charges(df)

    ct = _build_column_transformer()
    ct.fit(df)
    return ct


def preprocess_single_input(input_data: PredictionInput) -> pd.DataFrame:
    """Convert a PredictionInput pydantic model to a raw DataFrame.

    The returned DataFrame has column names matching the original Telco dataset
    so it can be passed directly to a fitted sklearn pipeline.
    """
    raw = input_data.model_dump()
    row = {dataset_col: raw[pydantic_field] for pydantic_field, dataset_col in _PYDANTIC_TO_DATASET_MAP.items()}
    return pd.DataFrame([row])


def get_feature_names() -> list[str]:
    return list(ALL_FEATURES)
