import pandas as pd
from sqlalchemy import create_engine, text  # <-- import text

ENGINE_STR = "mysql+mysqlconnector://root:Monkey%401@localhost/credit_risk_db"
CSV_FILE = "data/credit_risk_dataset.csv"

def main():
    print("Reading CSV...")
    df = pd.read_csv(CSV_FILE)
    print(f"Rows in CSV: {len(df)}")

    # Convert Y/N to 1/0 for cb_person_default_on_file
    df['cb_person_default_on_file'] = df['cb_person_default_on_file'].map({'Y': 1, 'N': 0})

    # Add placeholder columns if not present
    if 'created_at' not in df.columns:
        df['created_at'] = pd.Timestamp.now()
    if 'anomaly_score' not in df.columns:
        df['anomaly_score'] = 0
    if 'risk_flag' not in df.columns:
        df['risk_flag'] = 'Low'

    print("Connecting to MySQL...")
    engine = create_engine(ENGINE_STR)

    print("Inserting data into credit_data...")
    df.to_sql('credit_data', engine, if_exists='append', index=False, method='multi', chunksize=1000)
    print(f"Insert complete. Rows inserted: {len(df)}")

    print("Calculating anomaly scores...")
    with engine.begin() as conn:  # use a connection context
        conn.execute(text("CALL calc_anomaly_score_batch();"))  # wrap in text()
    print("Anomaly calculation complete.")

if __name__ == "__main__":
    main()
