"""Laboratorio de preparación, ingeniería de características y comparación de modelos.

Se usa la fuente de riesgo crediticio (32 mil solicitudes, etiqueta binaria
``loan_status``) porque es tabular, pequeña y con desbalance moderado: permite
demostrar cada técnica pedida en las secciones 11, 12, 14 y 15 de la propuesta
sin muestrear. La regresión complementaria usa D1 (PaySim).

Reglas: partición estratificada fija (train 75% / test 25%), toda
transformación se ajusta solo en train y las métricas se informan en test.
"""

import time
import warnings

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis, QuadraticDiscriminantAnalysis
from sklearn.exceptions import ConvergenceWarning
from sklearn.ensemble import (GradientBoostingClassifier, HistGradientBoostingClassifier,
                              HistGradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor)
from sklearn.feature_selection import mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (accuracy_score, average_precision_score, f1_score, mean_absolute_error,
                             mean_squared_error, precision_score, r2_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, OrdinalEncoder, StandardScaler
from sklearn.svm import SVC

TARGET = "loan_status"
NUMERIC = ["person_age", "person_income", "person_emp_length", "loan_amnt", "loan_int_rate",
           "loan_percent_income", "cb_person_cred_hist_length"]
CATEGORICAL = ["person_home_ownership", "loan_intent", "loan_grade", "cb_person_default_on_file"]
ENGINEERED = ["log_income", "log_loan_amnt", "emp_to_age", "history_to_age", "rate_x_percent_income"]


# ---------------------------------------------------------------------------
# Calidad de datos sobre el Bronze original
# ---------------------------------------------------------------------------

def data_quality(raw):
    numeric = [c for c in NUMERIC if c in raw.columns]
    missing = raw.isna().sum()
    duplicates = int(raw.duplicated().sum())
    inconsistent = {
        "age_over_100": int((raw.person_age > 100).sum()),
        "emp_length_over_age_minus_14": int((raw.person_emp_length > raw.person_age - 14).sum()),
        "credit_history_over_age": int((raw.cb_person_cred_hist_length > raw.person_age - 13).sum()),
        "loan_percent_income_mismatch": int(((raw.loan_amnt / raw.person_income - raw.loan_percent_income).abs() > 0.011).sum()),
    }
    outliers = {}
    for column in numeric:
        values = raw[column].dropna()
        q1, q3 = values.quantile([0.25, 0.75])
        iqr = q3 - q1
        z = (values - values.mean()) / values.std(ddof=0)
        outliers[column] = {"iqr_low": float(q1 - 1.5 * iqr), "iqr_high": float(q3 + 1.5 * iqr),
                            "iqr_outliers": int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum()),
                            "zscore_outliers": int((z.abs() > 3).sum()), "max": float(values.max())}
    return {"rows": int(len(raw)), "missing": {k: int(v) for k, v in missing.items() if v},
            "missing_share": {k: float(v / len(raw)) for k, v in missing.items() if v},
            "duplicates": duplicates, "inconsistent": inconsistent, "outliers": outliers,
            "treatment": {"missing": "Imputación por mediana ajustada en train (+ indicador de ausencia en Silver).",
                          "duplicates": "Se eliminan registros idénticos en Silver.",
                          "inconsistent": "Filas imposibles (edad > 100, antigüedad laboral > edad - 14) se excluyen en Silver.",
                          "outliers": "Se comparan sin tratar vs recorte a los límites IQR de train (winsorización)."}}


# ---------------------------------------------------------------------------
# Construcción de variables y partición
# ---------------------------------------------------------------------------

def add_features(frame):
    out = frame.copy()
    out["log_income"] = np.log1p(out.person_income)
    out["log_loan_amnt"] = np.log1p(out.loan_amnt)
    out["emp_to_age"] = out.person_emp_length / out.person_age
    out["history_to_age"] = out.cb_person_cred_hist_length / out.person_age
    out["rate_x_percent_income"] = out.loan_int_rate * out.loan_percent_income
    return out


def split(frame, seed=42):
    train, test = train_test_split(frame, test_size=0.25, stratify=frame[TARGET], random_state=seed)
    return train.reset_index(drop=True), test.reset_index(drop=True)


def preprocessor(numeric, categorical, scaler="standard", encoder="onehot"):
    scalers = {"standard": StandardScaler(), "minmax": MinMaxScaler(), "none": "passthrough"}
    encoders = {"onehot": OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                "label": OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)}
    return ColumnTransformer([
        ("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", scalers[scaler])]), list(numeric)),
        ("cat", encoders[encoder], list(categorical))])


def classification_metrics(y, score, threshold=0.5):
    predicted = (score >= threshold).astype(int)
    return {"roc_auc": float(roc_auc_score(y, score)), "pr_auc": float(average_precision_score(y, score)),
            "f1": float(f1_score(y, predicted, zero_division=0)), "recall": float(recall_score(y, predicted, zero_division=0)),
            "precision": float(precision_score(y, predicted, zero_division=0)),
            "accuracy": float(accuracy_score(y, predicted))}


def _fit_score(model, X_train, y_train, X_test, y_test):
    started = time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)  # p. ej. regresión logística sin escalar
        model.fit(X_train, y_train)
    seconds = time.perf_counter() - started
    score = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(X_test)
    if not hasattr(model, "predict_proba"):
        score = 1 / (1 + np.exp(-score))
    return {**classification_metrics(y_test, score), "fit_seconds": seconds}


def _logistic(numeric, categorical, **kwargs):
    return Pipeline([("prep", preprocessor(numeric, categorical, **kwargs)),
                     ("model", LogisticRegression(max_iter=2000))])


# ---------------------------------------------------------------------------
# Colinealidad, selección y reducción de dimensionalidad
# ---------------------------------------------------------------------------

def vif(frame):
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    values = frame.fillna(frame.median()).to_numpy(dtype=float)
    values = (values - values.mean(axis=0)) / values.std(axis=0)
    values = np.column_stack([np.ones(len(values)), values])
    return {name: float(variance_inflation_factor(values, i + 1)) for i, name in enumerate(frame.columns)}


def collinearity(train, numeric, threshold=0.80):
    corr = train[numeric].corr()
    pairs = []
    for i, left in enumerate(numeric):
        for right in numeric[i + 1:]:
            value = corr.loc[left, right]
            if abs(value) >= threshold:
                pairs.append({"left": left, "right": right, "pearson": float(value)})
    target_corr = train[numeric].corrwith(train[TARGET]).abs()
    dropped = []
    for pair in sorted(pairs, key=lambda p: -abs(p["pearson"])):
        if pair["left"] in dropped or pair["right"] in dropped:
            continue
        dropped.append(pair["left"] if target_corr[pair["left"]] < target_corr[pair["right"]] else pair["right"])
    return {"threshold": threshold, "pairs": pairs, "dropped": dropped,
            "vif_before": vif(train[numeric]), "vif_after": vif(train[[c for c in numeric if c not in dropped]]),
            "correlation": {k: {kk: float(vv) for kk, vv in v.items()} for k, v in corr.round(4).to_dict().items()}}


def importance_selection(train, test, numeric, categorical, seed=42, keep=8):
    prep = preprocessor(numeric, categorical)
    X_train = prep.fit_transform(train)
    X_test = prep.transform(test)
    names = list(prep.get_feature_names_out())
    mi = mutual_info_classif(X_train, train[TARGET], random_state=seed)
    forest = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, n_jobs=-1, random_state=seed).fit(X_train, train[TARGET])
    ranking = pd.DataFrame({"feature": names, "mutual_information": mi, "rf_importance": forest.feature_importances_})
    ranking["rank_mean"] = ranking.mutual_information.rank(ascending=False) + ranking.rf_importance.rank(ascending=False)
    ranking = ranking.sort_values("rank_mean").reset_index(drop=True)
    selected = ranking.feature.head(keep).tolist()
    idx = [names.index(f) for f in selected]
    base = LogisticRegression(max_iter=2000)
    all_features = _fit_score(clone(base), X_train, train[TARGET], X_test, test[TARGET])
    subset = _fit_score(clone(base), X_train[:, idx], train[TARGET], X_test[:, idx], test[TARGET])
    return {"ranking": ranking.round(5).to_dict(orient="records"), "selected": selected,
            "logistic_all_features": all_features, "logistic_selected": subset,
            "rule": f"Promedio de rangos de información mutua e importancia de Random Forest en train; se conservan {keep}."}


def dimensionality(train, test, numeric, categorical):
    prep = preprocessor(numeric, categorical)
    X_train, X_test = prep.fit_transform(train), prep.transform(test)
    y_train, y_test = train[TARGET], test[TARGET]
    pca_full = PCA().fit(X_train)
    cumulative = np.cumsum(pca_full.explained_variance_ratio_)
    n90 = int(np.searchsorted(cumulative, 0.90) + 1)
    results = {"input_dimensions": int(X_train.shape[1]),
               "pca_explained_variance": [float(v) for v in pca_full.explained_variance_ratio_[:15]],
               "pca_cumulative": [float(v) for v in cumulative[:15]], "pca_components_90": n90}
    pca = PCA(n_components=n90).fit(X_train)
    results["logistic_on_pca"] = _fit_score(LogisticRegression(max_iter=2000), pca.transform(X_train), y_train,
                                            pca.transform(X_test), y_test)
    results["logistic_full"] = _fit_score(LogisticRegression(max_iter=2000), X_train, y_train, X_test, y_test)
    lda = LinearDiscriminantAnalysis()
    results["lda"] = _fit_score(lda, X_train, y_train, X_test, y_test)
    projected = lda.transform(X_test).ravel()
    results["lda_projection"] = {"components": 1, "class_means": {
        str(int(c)): float(projected[y_test.to_numpy() == c].mean()) for c in (0, 1)}}
    numeric_only = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    Xn_train, Xn_test = numeric_only.fit_transform(train[numeric]), numeric_only.transform(test[numeric])
    results["qda_numeric"] = _fit_score(QuadraticDiscriminantAnalysis(reg_param=0.05), Xn_train, y_train, Xn_test, y_test)
    results["lda_numeric"] = _fit_score(LinearDiscriminantAnalysis(), Xn_train, y_train, Xn_test, y_test)
    return results


# ---------------------------------------------------------------------------
# Escalamiento, codificación, outliers y balanceo
# ---------------------------------------------------------------------------

def scaling_and_encoding(train, test, numeric, categorical):
    y_train, y_test = train[TARGET], test[TARGET]
    out = {"scaling": {}, "encoding": {}}
    for scaler in ("none", "standard", "minmax"):
        out["scaling"][scaler] = _fit_score(_logistic(numeric, categorical, scaler=scaler), train, y_train, test, y_test)
    for encoder in ("onehot", "label"):
        out["encoding"][f"logistic_{encoder}"] = _fit_score(_logistic(numeric, categorical, encoder=encoder),
                                                            train, y_train, test, y_test)
        forest = Pipeline([("prep", preprocessor(numeric, categorical, scaler="none", encoder=encoder)),
                           ("model", RandomForestClassifier(n_estimators=200, min_samples_leaf=5, n_jobs=-1, random_state=42))])
        out["encoding"][f"random_forest_{encoder}"] = _fit_score(forest, train, y_train, test, y_test)
    return out


def winsorize(train, test, numeric):
    bounds = {}
    for column in numeric:
        q1, q3 = train[column].quantile([0.25, 0.75])
        bounds[column] = (q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1))
    clip = lambda frame: frame.assign(**{c: frame[c].clip(*bounds[c]) for c in numeric})
    return clip(train), clip(test), bounds


def outlier_treatment(train, test, numeric, categorical):
    clipped_train, clipped_test, bounds = winsorize(train, test, numeric)
    return {"bounds_iqr_train": {k: [float(a), float(b)] for k, (a, b) in bounds.items()},
            "logistic_raw": _fit_score(_logistic(numeric, categorical), train, train[TARGET], test, test[TARGET]),
            "logistic_winsorized": _fit_score(_logistic(numeric, categorical), clipped_train, train[TARGET],
                                              clipped_test, test[TARGET])}


def smote(X, y, seed=42, k=5, adaptive=False):
    """SMOTE (y ADASYN si ``adaptive``) para la clase minoritaria, sin dependencias externas."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y)
    minority = X[y == 1]
    needed = int((y == 0).sum() - (y == 1).sum())
    if needed <= 0 or len(minority) <= k:
        return X, y
    neighbors = NearestNeighbors(n_neighbors=k + 1).fit(minority)
    _, idx = neighbors.kneighbors(minority)
    if adaptive:
        all_nn = NearestNeighbors(n_neighbors=k + 1).fit(X)
        _, around = all_nn.kneighbors(minority)
        hardness = (y[around[:, 1:]] == 0).mean(axis=1) + 1e-9
        weights = hardness / hardness.sum()
    else:
        weights = np.full(len(minority), 1 / len(minority))
    base = rng.choice(len(minority), size=needed, p=weights)
    partner = idx[base, rng.integers(1, k + 1, size=needed)]
    gap = rng.random((needed, 1))
    synthetic = minority[base] + gap * (minority[partner] - minority[base])
    return np.vstack([X, synthetic]), np.concatenate([y, np.ones(needed, dtype=y.dtype)])


def balancing(train, test, numeric, categorical, seed=42):
    prep = preprocessor(numeric, categorical)
    X_train, X_test = prep.fit_transform(train), prep.transform(test)
    y_train, y_test = train[TARGET].to_numpy(), test[TARGET].to_numpy()
    rng = np.random.default_rng(seed)
    pos, neg = np.flatnonzero(y_train == 1), np.flatnonzero(y_train == 0)
    under = np.concatenate([pos, rng.choice(neg, size=len(pos), replace=False)])
    over = np.concatenate([neg, pos, rng.choice(pos, size=len(neg) - len(pos), replace=True)])
    strategies = {
        "sin_balanceo": (X_train, y_train, {}),
        "class_weight": (X_train, y_train, {"class_weight": "balanced"}),
        "undersampling": (X_train[under], y_train[under], {}),
        "oversampling": (X_train[over], y_train[over], {}),
        "smote": (*smote(X_train, y_train, seed), {}),
        "adasyn": (*smote(X_train, y_train, seed, adaptive=True), {}),
    }
    results = {}
    for name, (X, y, kwargs) in strategies.items():
        model = LogisticRegression(max_iter=2000, **kwargs)
        results[name] = {**_fit_score(model, X, y, X_test, y_test), "train_rows": int(len(y)),
                         "train_positive_rate": float(np.mean(y))}
    return {"train_positive_rate": float(y_train.mean()), "strategies": results,
            "note": "El balanceo se aplica solo a train; test conserva la prevalencia real."}


# ---------------------------------------------------------------------------
# Comparación de modelos
# ---------------------------------------------------------------------------

def classifiers(seed=42):
    models = {
        "logistic_regression": LogisticRegression(max_iter=2000),
        "naive_bayes": GaussianNB(),
        "random_forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=3, n_jobs=-1, random_state=seed),
        "gradient_boosting": GradientBoostingClassifier(random_state=seed),
        "hist_gradient_boosting": HistGradientBoostingClassifier(random_state=seed),
        "svm_rbf": SVC(kernel="rbf", C=1.0, gamma="scale", random_state=seed),
    }
    try:
        from xgboost import XGBClassifier
        models["xgboost"] = XGBClassifier(n_estimators=300, max_depth=5, learning_rate=0.1, subsample=0.9,
                                          eval_metric="logloss", random_state=seed, n_jobs=2)
    except ImportError:
        pass
    return models


def compare_classifiers(train, test, numeric, categorical, seed=42, svm_rows=8000):
    results = {}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    for name, model in classifiers(seed).items():
        pipe = Pipeline([("prep", preprocessor(numeric, categorical)), ("model", model)])
        fit_train = train.sample(n=min(svm_rows, len(train)), random_state=seed) if name == "svm_rbf" else train
        cv_auc = cross_val_score(pipe, fit_train, fit_train[TARGET], cv=cv, scoring="roc_auc", n_jobs=1)
        results[name] = {**_fit_score(pipe, fit_train, fit_train[TARGET], test, test[TARGET]),
                         "cv_roc_auc_mean": float(cv_auc.mean()), "cv_roc_auc_std": float(cv_auc.std()),
                         "train_rows": int(len(fit_train))}
    best = max(results, key=lambda name: results[name]["cv_roc_auc_mean"])
    return {"models": results, "selected_by_cv": best,
            "selection_rule": "Mayor ROC-AUC media en validación cruzada estratificada (5 folds) dentro de train.",
            "note": "SVM RBF se entrena con una muestra de train por costo cuadrático."}


def compare_regressors(frame, seed=42, train_rows=150_000, test_rows=60_000):
    """Regresión del monto (log) en D1 con los modelos de la sección 11."""
    train = frame[frame.partition == "train"].sample(n=train_rows, random_state=seed)
    test = frame[frame.partition == "test"].sample(n=test_rows, random_state=seed)
    prep = ColumnTransformer([("num", Pipeline([("log", "passthrough"), ("scale", StandardScaler())]), ["log_balance", "zero_balance", "step_hour"]),
                              ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["type"])])

    def features(part):
        return pd.DataFrame({"log_balance": np.log1p(part.oldbalanceOrg.to_numpy()),
                             "zero_balance": (part.oldbalanceOrg.to_numpy() == 0).astype(float),
                             "step_hour": (part.step.to_numpy() - 1) % 24, "type": part.type.astype(str).to_numpy()})

    X_train, X_test = features(train), features(test)
    y_train, y_test = np.log1p(train.amount.to_numpy()), test.amount.to_numpy()
    models = {"linear_regression": LinearRegression(), "ridge": Ridge(alpha=1.0), "lasso": Lasso(alpha=0.001, max_iter=5000),
              "elastic_net": ElasticNet(alpha=0.001, l1_ratio=0.5, max_iter=5000),
              "random_forest": RandomForestRegressor(n_estimators=100, min_samples_leaf=20, n_jobs=-1, random_state=seed),
              "gradient_boosting": HistGradientBoostingRegressor(random_state=seed)}
    try:
        from xgboost import XGBRegressor
        models["xgboost"] = XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=seed, n_jobs=2)
    except ImportError:
        pass
    baseline = pd.Series(y_train).groupby(X_train.type.to_numpy()).median()
    base_pred = np.expm1(X_test.type.map(baseline).to_numpy())
    results = {"reference_median_by_type": _regression_metrics(y_test, base_pred, 0.0)}
    for name, model in models.items():
        pipe = Pipeline([("prep", prep), ("model", model)])
        started = time.perf_counter()
        pipe.fit(X_train, y_train)
        seconds = time.perf_counter() - started
        results[name] = _regression_metrics(y_test, np.expm1(pipe.predict(X_test)), seconds)
    best = min(results, key=lambda name: results[name]["mae"])
    return {"train_rows": train_rows, "test_rows": test_rows, "target": "amount (modelo en log1p, métricas en escala original)",
            "features": ["log1p(oldbalanceOrg)", "saldo cero", "hora del día (step mod 24)", "type"],
            "models": results, "best_by_mae": best,
            "note": "Complementa la regresión oficial (docs/regresion): misma partición D1, muestra aleatoria de train/test."}


def _regression_metrics(y_true, y_pred, seconds):
    y_pred = np.clip(y_pred, 0, None)
    return {"mae": float(mean_absolute_error(y_true, y_pred)), "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "r2": float(r2_score(y_true, y_pred)), "median_ae": float(np.median(np.abs(y_true - y_pred))),
            "fit_seconds": seconds}


def global_importance(pipe, test, seed=42, repeats=5):
    result = permutation_importance(pipe, test.drop(columns=[TARGET]), test[TARGET], scoring="roc_auc",
                                    n_repeats=repeats, random_state=seed, n_jobs=1)
    names = list(test.drop(columns=[TARGET]).columns)
    order = np.argsort(result.importances_mean)[::-1]
    return [{"feature": names[i], "importance": float(result.importances_mean[i]), "std": float(result.importances_std[i])}
            for i in order]
