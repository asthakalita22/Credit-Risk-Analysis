from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)

# MySQL connection config
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Monkey@1',
    'database': 'credit_risk_db'
}

def get_conn():
    return mysql.connector.connect(**DB_CONFIG)

# Dropdown options
LOAN_INTENTS = ["PERSONAL", "EDUCATION", "MEDICAL", "VENTURE", "DEBTCONSOLIDATION", "HOMEIMPROVEMENT", "OTHER"]
LOAN_GRADES = ["A", "B", "C", "D", "E", "F", "G"]
HOME_OWNERSHIP = ["RENT", "OWN", "MORTGAGE", "OTHER"]
DEFAULT_OPTIONS = [("N", "No"), ("Y", "Yes")]
LOAN_STATUS_OPTIONS = [("0", "Non-default"), ("1", "Default")]

# -------------------------------
# Anomaly / Risk computation logic
# -------------------------------
def compute_anomaly_score(age, income, emp_length, loan_amt, int_rate, credit_hist_len):
    try:
        age = float(age)
        income = float(income)
        emp_length = float(emp_length)
        loan_amt = float(loan_amt)
        int_rate = float(int_rate)
        credit_hist_len = float(credit_hist_len)
    except:
        return 0, "Invalid"

    f_emp = 1 if emp_length < 1 else 0
    f_loan_income = min(loan_amt / income, 2) if income > 0 else 2
    f_credit = 1 - min(credit_hist_len / 120, 1)
    f_age = 1 if age < 21 else 0
    f_intRate = min(int_rate / 30, 1)

    w1, w2, w3, w4, w5 = 0.2, 0.3, 0.2, 0.1, 0.2

    anomaly_score = (w1*f_emp + w2*f_loan_income + w3*f_credit + w4*f_age + w5*f_intRate)

    if anomaly_score > 0.7:
        risk = "High"
    elif anomaly_score > 0.4:
        risk = "Medium"
    else:
        risk = "Low"

    return round(anomaly_score, 2), risk


@app.route('/')
def index():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, person_age, person_income, person_home_ownership, person_emp_length,
               loan_amnt, loan_int_rate, cb_person_default_on_file, anomaly_score, risk_flag
        FROM credit_data
        ORDER BY id DESC
        LIMIT 25
    """)
    records = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('index.html',
                           records=records,
                           loan_intents=LOAN_INTENTS,
                           loan_grades=LOAN_GRADES,
                           home_ownership=HOME_OWNERSHIP,
                           default_opts=DEFAULT_OPTIONS,
                           loan_status_opts=LOAN_STATUS_OPTIONS)

@app.route('/submit', methods=['POST'])
def submit():
    form = request.form
    try:
        person_age = int(form.get('person_age'))
        person_income = float(form.get('person_income'))
        person_home_ownership = form.get('person_home_ownership')
        person_emp_length = float(form.get('person_emp_length', 0) or 0)
        loan_intent = form.get('loan_intent')
        loan_grade = form.get('loan_grade')
        loan_amnt = float(form.get('loan_amnt'))
        loan_int_rate = float(form.get('loan_int_rate'))
        loan_status = int(form.get('loan_status'))
        cb_default_raw = form.get('cb_person_default_on_file', 'N')
        cb_person_default_on_file = 1 if cb_default_raw.upper() in ('Y', 'YES', '1', 'TRUE') else 0
        cb_person_cred_hist_length = float(form.get('cb_person_cred_hist_length', 0) or 0)
        loan_percent_income = (loan_amnt / person_income * 100) if person_income else 0
    except Exception as e:
        flash(f"Invalid input: {e}", "error")
        return redirect(url_for('index'))

    # Compute anomaly score with the new mathematical model
    anomaly_score, risk_flag = compute_anomaly_score(
        person_age, person_income, person_emp_length,
        loan_amnt, loan_int_rate, cb_person_cred_hist_length
    )

    # Save record + computed anomaly in DB
    conn = get_conn()
    cur = conn.cursor()
    insert_sql = """
    INSERT INTO credit_data (
        person_age, person_income, person_home_ownership, person_emp_length,
        loan_intent, loan_grade, loan_amnt, loan_int_rate, loan_status,
        loan_percent_income, cb_person_default_on_file, cb_person_cred_hist_length,
        anomaly_score, risk_flag
    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    values = (
        person_age, person_income, person_home_ownership, person_emp_length,
        loan_intent, loan_grade, loan_amnt, loan_int_rate, loan_status,
        loan_percent_income, cb_person_default_on_file, cb_person_cred_hist_length,
        anomaly_score, risk_flag
    )
    try:
        cur.execute(insert_sql, values)
        conn.commit()
        flash(f"Anomaly Score: {anomaly_score} — Risk: {risk_flag}", "success")
    except Exception as e:
        conn.rollback()
        flash(f"DB Insert Error: {e}", "error")
    finally:
        cur.close()
        conn.close()

    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)
