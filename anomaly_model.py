import pandas as pd
from sqlalchemy import create_engine
from sklearn.ensemble import IsolationForest
import joblib

# MySQL connection
ENGINE_STR = "mysql+mysqlconnector://root:Monkey%401@localhost/credit_risk_db"
engine = create_engine(ENGINE_STR)

# Load data from MySQL
df = pd.read_sql("SELECT * FROM credit_data", engine)

# Select numeric columns for anomaly detection
features = ['person_age', 'person_income', 'person_emp_length', 
            'loan_amnt', 'loan_int_rate', 'loan_percent_income', 
            'cb_person_cred_hist_length']
X = df[features]

# Train IsolationForest
clf = IsolationForest(contamination=0.05, random_state=42)
clf.fit(X)

# Compute anomaly scores
df['anomaly_score'] = clf.decision_function(X)
df['risk_flag'] = ['High' if s < 0 else 'Low' for s in df['anomaly_score']]

# Save model
joblib.dump(clf, "anomaly_model.pkl")
print("Anomaly detection model trained and saved as anomaly_model.pkl")

# Update MySQL with anomaly scores and risk flags
df_update = df[['id', 'anomaly_score', 'risk_flag']]
for _, row in df_update.iterrows():
    engine.execute(
        "UPDATE credit_data SET anomaly_score=%s, risk_flag=%s WHERE id=%s",
        (row['anomaly_score'], row['risk_flag'], row['id'])
    )
print("MySQL updated with anomaly scores and risk flags.")
