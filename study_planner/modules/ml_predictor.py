import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from sklearn.preprocessing import LabelEncoder
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "merged_dataset.csv")

# FinalGrade mapping: 0=F, 1=C, 2=B, 3=A
GRADE_TO_RISK = {
    0: "High",    # F → High risk
    1: "High",    # C → High risk
    2: "Medium",  # B → Medium risk
    3: "Low"      # A → Low risk
}

def train_model():
    df = pd.read_csv(DATA_PATH)

    # Map FinalGrade to risk
    df["risk"] = df["FinalGrade"].map(GRADE_TO_RISK)

    # Features — best predictors from dataset
    features = [
        "StudyHours",
        "Attendance",
        "AssignmentCompletion",
        "Motivation",
        "StressLevel",
        "Extracurricular"
    ]

    X = df[features]
    y = df["risk"]

    # Split into train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Train Random Forest
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42
    )
    model.fit(X_train, y_train)

    # Print accuracy
    predictions = model.predict(X_test)
    acc = accuracy_score(y_test, predictions)
    print(f"\n✅ Model trained on {len(df)} student records")
    print(f"📊 Model Accuracy: {acc * 100:.1f}%")
    print("\nClassification Report:")
    print(classification_report(y_test, predictions))

    return model, features

def predict_risk(model, features, study_hours, attendance,
                 assignment_completion, motivation, stress_level, extracurricular):

    input_data = pd.DataFrame([{
        "StudyHours":            study_hours,
        "Attendance":            attendance,
        "AssignmentCompletion":  assignment_completion,
        "Motivation":            motivation,
        "StressLevel":           stress_level,
        "Extracurricular":       extracurricular
    }])

    risk = model.predict(input_data)[0]

    # Also get probability for each class
    proba = model.predict_proba(input_data)[0]
    classes = model.classes_
    proba_dict = {cls: round(float(p) * 100, 1) for cls, p in zip(classes, proba)}

    return risk, proba_dict