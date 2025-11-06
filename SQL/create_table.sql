-- 1. Create database
CREATE DATABASE IF NOT EXISTS credit_risk_db;
USE credit_risk_db;

-- 2. Drop previous tables/procedures if exist
DROP TABLE IF EXISTS anomaly_log;
DROP TABLE IF EXISTS credit_data;
DROP PROCEDURE IF EXISTS calc_anomaly_score_batch;

-- 3. Create main credit_data table
CREATE TABLE IF NOT EXISTS credit_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    person_age INT,
    person_income FLOAT,
    person_home_ownership VARCHAR(50),
    person_emp_length FLOAT,
    loan_intent VARCHAR(50),
    loan_grade VARCHAR(10),
    loan_amnt FLOAT,
    loan_int_rate FLOAT,
    loan_status INT,
    loan_percent_income FLOAT,
    cb_person_default_on_file INT,
    cb_person_cred_hist_length FLOAT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    anomaly_score FLOAT DEFAULT 0,
    risk_flag VARCHAR(10) DEFAULT 'Low'
);

-- 4. Create table for logging anomalies
CREATE TABLE IF NOT EXISTS anomaly_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    credit_id INT,
    anomaly_score FLOAT,
    risk_flag VARCHAR(10),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (credit_id) REFERENCES credit_data(id)
);

-- 5. Create batch anomaly calculation procedure
DELIMITER $$

CREATE PROCEDURE calc_anomaly_score_batch()
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE cid INT;
    DECLARE emp FLOAT;
    DECLARE income FLOAT;
    DECLARE loan_amt FLOAT;
    DECLARE score FLOAT;

    DECLARE cur CURSOR FOR
        SELECT id, person_emp_length, person_income, loan_amnt
        FROM credit_data
        WHERE anomaly_score = 0;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;

    OPEN cur;

    read_loop: LOOP
        FETCH cur INTO cid, emp, income, loan_amt;
        IF done THEN
            LEAVE read_loop;
        END IF;

        SET score = 0;

        IF emp < 1 THEN
            SET score = score + 0.4;
        END IF;

        IF loan_amt > (income * 0.5) THEN
            SET score = score + 0.6;
        END IF;

        -- Update credit_data
        UPDATE credit_data
        SET anomaly_score = score,
            risk_flag = CASE 
                            WHEN score >= 0.5 THEN 'High'
                            ELSE 'Low'
                        END
        WHERE id = cid;

        -- Log high-risk anomalies
        IF score >= 0.5 THEN
            INSERT INTO anomaly_log (credit_id, anomaly_score, risk_flag)
            VALUES (cid, score, 'High');
        END IF;

    END LOOP;

    CLOSE cur;
END$$

DELIMITER ;
