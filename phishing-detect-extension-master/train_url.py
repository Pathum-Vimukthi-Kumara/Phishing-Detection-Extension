
import pandas as pd, json, joblib
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

def main(csv_path="dataset.csv", model_out="url_logreg.pkl", metrics_out="url_metrics.json"):
    df = pd.read_csv(csv_path)
    if "index" in df.columns:
        df = df.drop(columns=["index"])
    label_col = "Result" if "Result" in df.columns else df.columns[-1]
    y = (df[label_col].astype(int) == -1).astype(int).values  # phishing=1
    X = df.drop(columns=[label_col])
    num_cols = X.columns.tolist()
    pre = ColumnTransformer([("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols)])
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    pipe = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))])
    pipe.fit(X_tr, y_tr)
    proba = pipe.predict_proba(X_te)[:,1]
    pred = (proba >= 0.5).astype(int)
    metrics = {
        "accuracy": float(accuracy_score(y_te, pred)),
        "f1": float(f1_score(y_te, pred)),
        "roc_auc": float(roc_auc_score(y_te, proba))
    }
    # Save with protocol=2 for better compatibility
    joblib.dump(pipe, model_out, protocol=2)
    with open(metrics_out, "w") as f:
        json.dump(metrics, f, indent=2)
    print("Saved", model_out, metrics)

    # Also save a lite version with protocol 2
    lite_pipe = Pipeline([
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))
    ])
    # Train on basic features directly
    lite_X = np.array([
        [1, 1, 1, 1, 1, 1, 1, 1, 1],  # All safe features
        [-1, -1, -1, -1, -1, -1, -1, -1, -1]  # All suspicious features
    ])
    lite_y = np.array([0, 1])  # 0=safe, 1=phishing
    lite_pipe.fit(lite_X, lite_y)
    joblib.dump(lite_pipe, "url_lite_logreg.pkl", protocol=2)

if __name__ == "__main__":
    main()
