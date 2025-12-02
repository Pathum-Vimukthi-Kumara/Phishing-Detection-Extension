
import pandas as pd, re, joblib, json
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier

def clean_text(s):
    if not isinstance(s, str):
        return ""
    s = s.lower()
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def main(csv_path="Phishing_Email.csv", model_out="email_hash_sgd.pkl", metrics_out="email_metrics.json"):
    df = pd.read_csv(csv_path)
    # Detect columns
    text_col = [c for c in df.columns if "email" in c.lower() and "text" in c.lower()]
    label_col = [c for c in df.columns if "email" in c.lower() and ("type" in c.lower() or "label" in c.lower())]
    text_col = text_col[0] if text_col else df.columns[1]
    label_col = label_col[0] if label_col else df.columns[-1]

    df = df[[text_col, label_col]].dropna()
    df[text_col] = df[text_col].map(clean_text)

    # Map labels
    label_map = {u: (1 if isinstance(u, str) and "phish" in u.lower() else 0) for u in df[label_col].unique()}
    y = df[label_col].map(label_map).astype(int).values
    X = df[text_col].values

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    pipe = Pipeline([
        ("vec", HashingVectorizer(n_features=2**18, alternate_sign=False, ngram_range=(1,2), norm="l2")),
        ("clf", SGDClassifier(loss="log_loss", max_iter=10, tol=1e-3, class_weight="balanced", random_state=42))
    ])
    pipe.fit(X_tr, y_tr)
    proba = pipe.predict_proba(X_te)[:,1]
    pred = (proba >= 0.5).astype(int)

    metrics = {
        "accuracy": float(accuracy_score(y_te, pred)),
        "f1": float(f1_score(y_te, pred)),
        "roc_auc": float(roc_auc_score(y_te, proba)),
        "label_mapping": label_map,
        "text_column": text_col,
        "label_column": label_col
    }
    joblib.dump(pipe, model_out)
    with open(metrics_out, "w") as f:
        json.dump(metrics, f, indent=2)
    print("Saved", model_out, metrics)

if __name__ == "__main__":
    main()
