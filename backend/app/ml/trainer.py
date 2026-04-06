import logging
import time
import uuid
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from app.config import BACKEND_ROOT, resolve_dataset_file_path, settings
from app.ml.evaluator import evaluate_model
from app.ml.preprocessing import (
    build_preprocessing_pipeline,
    get_feature_names,
    preprocess_dataframe,
)

logger = logging.getLogger(__name__)

def _coerce_xgb_hyperparameters(hyperparameters: dict) -> dict:
    """JSON may send numbers as strings; XGBoost expects numeric types."""
    out = dict(hyperparameters)
    int_keys = {"n_estimators", "max_depth", "random_state"}
    float_keys = {
        "learning_rate",
        "subsample",
        "colsample_bytree",
        "colsample_bylevel",
        "reg_alpha",
        "reg_lambda",
        "gamma",
        "min_child_weight",
        "scale_pos_weight",
    }
    for k in int_keys:
        if k in out and isinstance(out[k], str):
            out[k] = int(float(out[k]))
    for k in float_keys:
        if k in out and isinstance(out[k], str):
            out[k] = float(out[k])
    return out


DEFAULT_HYPERPARAMS = {
    "n_estimators": 200,
    "max_depth": 6,
    "learning_rate": 0.1,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "eval_metric": "logloss",
    "random_state": 42,
}


def run_training(dataset_version, hyperparameters: dict, model_type: str = "xgboost") -> dict:
    start_time = time.time()
    run_uuid = uuid.uuid4().hex[:12]

    # --- Load data (path may be relative to backend/ in DB) ---
    csv_path = resolve_dataset_file_path(dataset_version.file_path)
    df = pd.read_csv(csv_path)
    target_col = dataset_version.target_column or "Churn"

    X, y = preprocess_dataframe(df, target_col=target_col)

    # --- Train / test split ---
    X_train, X_test, y_train, y_test = train_test_split(
        df.drop(columns=["customerID", target_col], errors="ignore"),
        y,
        test_size=0.2,
        stratify=y,
        random_state=42,
    )

    # --- Merge hyperparams with defaults ---
    params = {**DEFAULT_HYPERPARAMS, **_coerce_xgb_hyperparameters(hyperparameters)}

    # Auto-compute scale_pos_weight from class imbalance if not explicitly set
    if "scale_pos_weight" not in params:
        neg, pos = np.bincount(y)
        params["scale_pos_weight"] = float(neg / pos)

    # --- Build sklearn pipeline ---
    preprocessor = build_preprocessing_pipeline(
        pd.concat([X_train, pd.DataFrame(y_train, columns=[target_col])], axis=1)
    )
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", XGBClassifier(**params)),
    ])

    # Clean TotalCharges on the raw splits before fitting
    X_train = X_train.copy()
    X_test = X_test.copy()
    X_train["TotalCharges"] = pd.to_numeric(X_train["TotalCharges"], errors="coerce").fillna(0.0)
    X_test["TotalCharges"] = pd.to_numeric(X_test["TotalCharges"], errors="coerce").fillna(0.0)

    pipeline.fit(X_train, y_train)

    # --- Evaluate ---
    metrics = evaluate_model(pipeline, X_test, y_test)

    # --- Feature importance ---
    classifier = pipeline.named_steps["classifier"]
    importance_values = classifier.feature_importances_
    transformed_names = preprocessor.get_feature_names_out().tolist()
    feature_importance = dict(zip(transformed_names, [round(float(v), 6) for v in importance_values]))

    # --- Save artifact ---
    artifact_dir = Path(settings.MODEL_ARTIFACT_DIR)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_filename = f"{dataset_version.id}_{run_uuid}.joblib"
    artifact_path = str(artifact_dir / artifact_filename)
    joblib.dump(pipeline, artifact_path)

    training_duration = round(time.time() - start_time, 2)

    # --- MLflow logging (remote server optional; fall back to local file store) ---
    mlflow_run_id = None
    mlflow_experiment_id = None
    primary_uri = settings.MLFLOW_TRACKING_URI.strip()
    local_dir = BACKEND_ROOT / "data" / "mlruns"
    local_dir.mkdir(parents=True, exist_ok=True)
    uris_to_try = [primary_uri]
    if primary_uri.startswith("http://") or primary_uri.startswith("https://"):
        uris_to_try.append(str(local_dir))

    last_error: Exception | None = None
    for idx, uri in enumerate(uris_to_try):
        try:
            mlflow.set_tracking_uri(uri)
            experiment_name = f"churn-{dataset_version.name}"
            mlflow.set_experiment(experiment_name)

            with mlflow.start_run() as run:
                mlflow.log_params(params)
                mlflow.log_metrics({k: v for k, v in metrics.items() if isinstance(v, (int, float))})
                mlflow.log_artifact(artifact_path)

                importance_df = pd.DataFrame(
                    list(feature_importance.items()), columns=["feature", "importance"]
                ).sort_values("importance", ascending=False)
                importance_path = artifact_dir / f"{run_uuid}_feature_importance.csv"
                importance_df.to_csv(importance_path, index=False)
                mlflow.log_artifact(str(importance_path))

                mlflow_run_id = run.info.run_id
                mlflow_experiment_id = run.info.experiment_id

            if idx > 0:
                logger.info(
                    "MLflow run logged to local store %s (run_id=%s); start a server on %s for the UI",
                    uri,
                    mlflow_run_id,
                    primary_uri,
                )
            else:
                logger.info("MLflow run logged: %s", mlflow_run_id)
            break
        except Exception as exc:
            last_error = exc
            if idx == 0 and len(uris_to_try) > 1:
                logger.info(
                    "MLflow server at %s not reachable — using local file store under %s",
                    primary_uri,
                    local_dir,
                )
            elif idx == len(uris_to_try) - 1:
                logger.warning(
                    "MLflow logging failed — training results are still valid. Last error: %s",
                    last_error,
                )

    return {
        "metrics": metrics,
        "feature_importance": feature_importance,
        "artifact_path": artifact_path,
        "mlflow_run_id": mlflow_run_id,
        "mlflow_experiment_id": mlflow_experiment_id,
        "training_duration_seconds": training_duration,
    }


def run_training_with_search(
    dataset_version,
    search_type: str,
    search_space: dict,
    search_iterations: int,
    model_type: str = "xgboost",
) -> dict:
    df = pd.read_csv(resolve_dataset_file_path(dataset_version.file_path))
    target_col = dataset_version.target_column or "Churn"

    X, y = preprocess_dataframe(df, target_col=target_col)

    X_train, X_test, y_train, y_test = train_test_split(
        df.drop(columns=["customerID", target_col], errors="ignore"),
        y,
        test_size=0.2,
        stratify=y,
        random_state=42,
    )

    X_train = X_train.copy()
    X_test = X_test.copy()
    X_train["TotalCharges"] = pd.to_numeric(X_train["TotalCharges"], errors="coerce").fillna(0.0)
    X_test["TotalCharges"] = pd.to_numeric(X_test["TotalCharges"], errors="coerce").fillna(0.0)

    preprocessor = build_preprocessing_pipeline(
        pd.concat([X_train, pd.DataFrame(y_train, columns=[target_col])], axis=1)
    )

    base_params = {**DEFAULT_HYPERPARAMS}
    if "scale_pos_weight" not in base_params:
        neg, pos = np.bincount(y)
        base_params["scale_pos_weight"] = float(neg / pos)

    for key in search_space:
        base_params.pop(key, None)

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", XGBClassifier(**base_params)),
    ])

    param_grid = {f"classifier__{k}": v for k, v in search_space.items()}

    if search_type == "grid":
        searcher = GridSearchCV(
            pipeline, param_grid, cv=3, scoring="roc_auc", n_jobs=-1, refit=False,
        )
    else:
        searcher = RandomizedSearchCV(
            pipeline, param_grid, cv=3, scoring="roc_auc",
            n_iter=search_iterations, n_jobs=-1, refit=False, random_state=42,
        )

    logger.info("Starting %s search over %s", search_type, search_space)
    searcher.fit(X_train, y_train)

    cv_results = pd.DataFrame(searcher.cv_results_)
    cv_results = cv_results.sort_values("rank_test_score")
    top_results = []
    for _, row in cv_results.head(5).iterrows():
        params = {k.replace("classifier__", ""): v for k, v in row["params"].items()}
        top_results.append({"params": params, "mean_score": round(float(row["mean_test_score"]), 6)})

    best_params = {
        k.replace("classifier__", ""): v
        for k, v in searcher.best_params_.items()
    }
    logger.info("Best params from %s search: %s (score=%.4f)", search_type, best_params, searcher.best_score_)

    result = run_training(
        dataset_version=dataset_version,
        hyperparameters=best_params,
        model_type=model_type,
    )
    result["best_params"] = best_params
    result["search_results"] = top_results
    return result
