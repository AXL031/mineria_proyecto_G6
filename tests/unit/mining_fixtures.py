"""Datos sintéticos pequeños para probar los análisis de cierre sin los CSV completos."""

import numpy as np
import pandas as pd

TYPES = ("PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN")


def transactions_frame(accounts=120, per_account=14, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for account in range(accounts):
        value = rng.choice([50, 500, 5000])
        last = rng.integers(200, 744)
        steps = np.sort(rng.integers(1, last + 1, size=per_account + int(rng.integers(0, 10))))
        for position, step in enumerate(steps):
            rows.append({"step": int(step), "nameOrig": f"C{account}_{position}", "nameDest": f"D{account}",
                         "type": TYPES[int(rng.integers(0, 5))], "amount": float(rng.gamma(2.0, value)),
                         "oldbalanceOrg": float(rng.gamma(2.0, 1000)), "isFraud": int(rng.random() < 0.02)})
    return pd.DataFrame(rows).sort_values("step").reset_index(drop=True)


def complaints_frame(rows=600, seed=0):
    rng = np.random.default_rng(seed)
    topics = {
        "Mortgage": ("Loan modification", "mortgage escrow payment modification foreclosure servicer loan"),
        "Debt collection": ("Attempts to collect debt", "debt collector collection calls harass owed account"),
        "Credit reporting": ("Incorrect information", "credit report bureau equifax experian dispute inquiry"),
        "Credit card": ("Billing dispute", "card charge fee interest billing statement unauthorized"),
    }
    companies = ["Bank A", "Bank B", "Servicer C", "Bureau D"]
    data = []
    for i in range(rows):
        product = list(topics)[i % 4]
        issue, words = topics[product]
        vocabulary = words.split()
        text = " ".join(rng.choice(vocabulary, size=30)) + " customer service representative xxxx"
        data.append({"complaint_id": i, "date_received": pd.Timestamp("2015-01-01") + pd.Timedelta(days=i % 365),
                     "product": product, "sub_product": None if i % 3 else f"{product} sub",
                     "issue": issue, "company": companies[(i + (i % 4)) % 4], "narrative_clean": text,
                     "redaction_count": int(rng.integers(0, 4)), "clean_word_count": 30, "has_narrative": True,
                     "narrative_is_repeated": False, "company_response_to_consumer": "Closed with explanation",
                     "timely_response": bool(rng.random() < 0.9)})
    return pd.DataFrame(data)


def credit_frame(rows=1200, seed=0):
    rng = np.random.default_rng(seed)
    age = rng.integers(20, 60, rows)
    income = rng.gamma(3, 20000, rows) + 5000
    amount = rng.gamma(2, 4000, rows) + 500
    grade = rng.choice(list("ABCDEFG"), rows, p=[.3, .3, .2, .1, .05, .03, .02])
    rate = 7 + (np.array([ord(g) - 65 for g in grade]) * 2.2) + rng.normal(0, 1, rows)
    percent = amount / income
    logit = -2.5 + 4 * percent + 0.25 * (rate - 11) + rng.normal(0, 0.5, rows)
    status = (rng.random(rows) < 1 / (1 + np.exp(-logit))).astype(int)
    emp = np.minimum(rng.integers(0, 15, rows).astype(float), age - 15)
    emp[rng.random(rows) < 0.03] = np.nan
    rate[rng.random(rows) < 0.05] = np.nan
    return pd.DataFrame({
        "person_age": age, "person_income": income, "person_home_ownership": rng.choice(["RENT", "OWN", "MORTGAGE", "OTHER"], rows),
        "person_emp_length": emp, "loan_intent": rng.choice(["EDUCATION", "MEDICAL", "VENTURE", "PERSONAL", "DEBTCONSOLIDATION", "HOMEIMPROVEMENT"], rows),
        "loan_grade": grade, "loan_amnt": amount, "loan_int_rate": rate, "loan_status": status,
        "loan_percent_income": np.round(percent, 2), "cb_person_default_on_file": rng.choice(["N", "Y"], rows, p=[.8, .2]),
        "cb_person_cred_hist_length": np.maximum(2, age - 20 - rng.integers(0, 3, rows))})
