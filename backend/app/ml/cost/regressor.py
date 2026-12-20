import numpy as np
from typing import Dict, Any, List, Tuple


def extract_features(records: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Extracts strictly pre-estimate features:
    - service_category (0: test, 1: consultation, 2: procedure, 3: package)
    - hospital_type (0: clinic/diagnostic, 1: public, 2: private)
    - room_category (0: general, 1: semi_private, 2: private)
    - emergency_capable (0 or 1)
    - sample_count
    """
    X = []
    y = []
    groups = []

    cat_map = {"test": 0, "consultation": 1, "procedure": 2, "package": 3}
    room_map = {"general": 0, "any": 0, "semi_private": 1, "private": 2, "icu": 3}
    hosp_map = {"clinic": 0, "diagnostic_center": 0, "hospital": 1}

    for r in records:
        cat_val = cat_map.get(r.get("service_category", "package"), 3)
        hosp_val = hosp_map.get(r.get("facility_type", "hospital"), 1)
        room_val = room_map.get(r.get("room_category", "general"), 0)
        emerg_val = 1 if r.get("emergency_capable") else 0
        sample_val = min(r.get("sample_count", 1), 50) / 50.0

        feat = [cat_val, hosp_val, room_val, emerg_val, sample_val]
        X.append(feat)
        y.append(r.get("typical_paise", 0) / 100.0)  # Target: typical cost in INR
        groups.append(r.get("facility_id", 0))

    return np.array(X, dtype=float), np.array(y, dtype=float), np.array(groups)


class PureNumpyLinearRegressor:
    """
    Reproducible Ridge / Linear Regressor in pure NumPy.
    Runs 100% offline without unsigned C-extensions on any OS.
    """
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.weights = None
        self.intercept = 0.0
        self.mean = None
        self.std = None

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.mean = np.mean(X, axis=0)
        self.std = np.std(X, axis=0)
        self.std[self.std == 0] = 1.0

        X_norm = (X - self.mean) / self.std
        # Add bias
        X_b = np.c_[np.ones(X_norm.shape[0]), X_norm]
        identity_mat = np.eye(X_b.shape[1])
        identity_mat[0, 0] = 0  # Do not regularize intercept

        # Normal equation with L2 penalty: (X^T X + alpha*identity_mat)^(-1) X^T y
        A = X_b.T @ X_b + self.alpha * identity_mat
        b = X_b.T @ y
        beta = np.linalg.solve(A, b)

        self.intercept = beta[0]
        self.weights = beta[1:]

    def predict(self, X: np.ndarray) -> np.ndarray:
        X_norm = (X - self.mean) / self.std
        preds = X_norm @ self.weights + self.intercept
        return np.maximum(preds, 0.0)  # clamp at >= 0


def evaluate_model_vs_median_baseline(
    X: np.ndarray, y: np.ndarray, groups: np.ndarray, n_splits: int = 3
) -> Dict[str, Any]:
    """
    Performs GroupKFold cross-validation comparing ML against simple Median Baseline.
    Reports MAE in INR, sample count, and limitations.
    """
    unique_groups = np.unique(groups)
    if len(unique_groups) < n_splits:
        n_splits = max(2, len(unique_groups))

    fold_maes_model = []
    fold_maes_baseline = []

    # Assign groups to folds
    group_folds = {g: i % n_splits for i, g in enumerate(unique_groups)}
    fold_indices = np.array([group_folds[g] for g in groups])

    for f in range(n_splits):
        test_mask = fold_indices == f
        train_mask = ~test_mask

        if not np.any(test_mask) or not np.any(train_mask):
            continue

        X_train, y_train = X[train_mask], y[train_mask]
        X_test, y_test = X[test_mask], y[test_mask]

        # Model evaluation
        reg = PureNumpyLinearRegressor(alpha=2.0)
        reg.fit(X_train, y_train)
        preds_model = reg.predict(X_test)
        mae_model = float(np.mean(np.abs(preds_model - y_test)))
        fold_maes_model.append(mae_model)

        # Baseline evaluation (median of comparable training cases)
        median_baseline = float(np.median(y_train))
        preds_baseline = np.full_like(y_test, median_baseline)
        mae_baseline = float(np.mean(np.abs(preds_baseline - y_test)))
        fold_maes_baseline.append(mae_baseline)

    avg_mae_model = float(np.mean(fold_maes_model)) if fold_maes_model else 0.0
    avg_mae_baseline = float(np.mean(fold_maes_baseline)) if fold_maes_baseline else 0.0

    return {
        "sample_count": len(y),
        "group_count": len(unique_groups),
        "model_mae_inr": round(avg_mae_model, 2),
        "baseline_mae_inr": round(avg_mae_baseline, 2),
        "baseline_beat_model": avg_mae_baseline <= avg_mae_model,
        "recommendation": "Use baseline for displayed estimates" if avg_mae_baseline <= avg_mae_model else "Use ML model for displayed estimates",
        "limitations": "Estimates are strictly indicative and based on published Bhopal tariffs and HBP rates. Actual clinical charges vary with patient comorbidities.",
    }
