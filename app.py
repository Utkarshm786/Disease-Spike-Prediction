from flask import Flask, request, jsonify, send_from_directory, send_file
import pandas as pd

app = Flask(__name__)

# -------------------------
# SERVE FRONTEND
# -------------------------
@app.route('/')
def home():
    return send_file('index.html')

# -------------------------
# SERVE GRAPH IMAGES (CRISP)
# -------------------------
@app.route('/images/<filename>')
def images(filename):
    return send_from_directory('.', filename)

# -------------------------
# LOAD DATA
# -------------------------
df = pd.read_csv('featured_data.csv')

# -------------------------
# DISEASE COLUMNS (NO COVID)
# -------------------------
disease_cols = [
    'septicemia_a40a41',
    'malignant_neoplasms_c00c97',
    'diabetes_mellitus_e10e14',
    'alzheimer_disease_g30',
    'influenza_and_pneumonia_j09j18',
    'chronic_lower_respiratory_diseases_j40j47',
    'diseases_of_heart_i00i09i11i13i20i51',
    'cerebrovascular_diseases_i60i69'
]

# -------------------------
# CLEAN NAMES (PROPER MEDICAL)
# -------------------------
def format_name(col):
    mapping = {
        'septicemia_a40a41': 'Septicemia',
        'malignant_neoplasms_c00c97': 'Cancer',
        'diabetes_mellitus_e10e14': 'Diabetes',
        'alzheimer_disease_g30': 'Alzheimer Disease',
        'influenza_and_pneumonia_j09j18': 'Influenza & Pneumonia',
        'chronic_lower_respiratory_diseases_j40j47': 'Chronic Respiratory Disease',
        'diseases_of_heart_i00i09i11i13i20i51': 'Heart Disease',
        'cerebrovascular_diseases_i60i69': 'Stroke'
    }
    return mapping.get(col, col)

# -------------------------
# NORMALIZE DATA (0–1 SCALE)
# -------------------------
for col in disease_cols:
    if df[col].max() > 0:
        df[col] = df[col] / df[col].max()

# -------------------------
# MONTHLY AGGREGATION
# -------------------------
monthly_risk = df.groupby('month')[disease_cols].mean()

# -------------------------
# TOP 3 API
# -------------------------
@app.route('/top3')
def top3():
    month = request.args.get('month')

    if not month or not month.isdigit():
        return jsonify({"error": "Invalid month"})

    month = int(month)

    if month not in monthly_risk.index:
        return jsonify({"error": "Invalid month"})

    risks = monthly_risk.loc[month].sort_values(ascending=False)

    result = []

    for disease_col, score in risks.head(3).items():
        disease = format_name(disease_col)

        if score > 0.6:
            level = "HIGH"
        elif score > 0.3:
            level = "MEDIUM"
        else:
            level = "LOW"

        result.append({
            "disease": disease,
            "risk": level,
            "score": round(score, 2)
        })

    return jsonify(result)

# -------------------------
# MONTHLY TREND API
# -------------------------
@app.route('/monthly_trend')
def monthly_trend():
    data = {}

    for col in disease_cols:
        disease = format_name(col)
        data[disease] = monthly_risk[col].round(3).tolist()

    return jsonify({
        "months": monthly_risk.index.tolist(),
        "data": data
    })

# -------------------------
# DISTRIBUTION API
# -------------------------
@app.route('/distribution')
def distribution():
    avg = monthly_risk.mean().sort_values(ascending=False)

    return jsonify({
        "labels": [format_name(c) for c in avg.index],
        "values": avg.values.round(3).tolist()
    })

# -------------------------
# RUN SERVER
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)