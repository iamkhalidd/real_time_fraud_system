# train_model.py
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import joblib
import os

# Simple sample dataset - replace with your real dataset later
data = {
    "amount": [500, 12000, 80000, 450000, 200, 1000, 700000, 15000, 300000, 2500, 40000, 900000],
    "old_balance": [5000, 50000, 90000, 800000, 300, 800, 900000, 20000, 400000, 4000, 60000, 1000000],
    "new_balance": [4500, 38000, 10000, 0, 100, 0, 200000, 5000, 100000, 1500, 20000, 50000],
    "receiver_balance": [20000, 40000, 100000, 2000000, 1000, 2000, 8000000, 50000, 300000, 10000, 50000, 800000],
    "is_fraud": [0, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1],
}

df = pd.DataFrame(data)

X = df[["amount", "old_balance", "new_balance", "receiver_balance"]]
y = df["is_fraud"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

os.makedirs("models", exist_ok=True)
joblib.dump(model, os.path.join("models", "fraud_model.pkl"))
print("✅ Model saved as models/fraud_model.pkl")
