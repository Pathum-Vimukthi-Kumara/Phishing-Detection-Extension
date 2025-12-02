import numpy as np
from sklearn.linear_model import LogisticRegression
import joblib

# Create a simple model
X = np.array([
    [1, 1, 1, 1, 1, 1, 1, 1, 1],  # Safe features
    [-1, -1, -1, -1, -1, -1, -1, -1, -1]  # Suspicious features
])
y = np.array([0, 1])  # 0=safe, 1=phishing

# Train a simple logistic regression
model = LogisticRegression(max_iter=2000)
model.fit(X, y)

# Save with protocol=2 for better compatibility
joblib.dump(model, "url_lite_logreg.pkl", protocol=2)
print("Created compatible model")
