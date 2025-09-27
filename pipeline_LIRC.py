# pipeline_LIRC_retrain.py
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import pickle

# 1) Cargar dataset (el que generaste)
df = pd.read_csv("dataset_seguro_vida.csv")

# 2) Columnas MCQ que queremos usar como features
mcq_cols = [
    "MCQ010",
    "MCQ160B","MCQ160C","MCQ160D","MCQ160E","MCQ160F",
    "MCQ160G","MCQ160K","MCQ160O","MCQ160L","MCQ220",
    "SMOKER","OCC_RISK"
]

# 3) Filtrado: eliminar filas que no tengan respuestas MCQ (si preferís imputar, adaptá)
df = df.dropna(subset=mcq_cols)

# 4) Crear target binario: Asegurable (1) / No Asegurable (0)
# Ajustá el umbral si querés (ej: <=4 = asegurable)
df["ASEGURABLE"] = df["RISK_SCORE"].apply(lambda x: 1 if x <= 4 else 0)

# 5) Definir X e y
X = df.drop(columns=["RISK_SCORE", "SEQN", "ASEGURABLE"])
y = df["ASEGURABLE"]

# 6) Elegir columnas numéricas (excluyendo MCQ) y categóricas (MCQ)
# Tomamos explícitamente las numéricas que usamos
num_cols = [c for c in ["RIDAGEYR","INDHHIN2","RIDRETH3","BPXSY1","BPXDI1","LBXGLU","BMXHT","BMXWT","BMXBMI"] if c in X.columns]
cat_mcq_cols = [c for c in mcq_cols if c in X.columns]

# 7) Preprocesador:
preprocessor = ColumnTransformer(transformers=[
    ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num_cols),
    ("mcq", Pipeline([("imputer", SimpleImputer(strategy="most_frequent"))]), cat_mcq_cols)
    ], remainder="drop")   # muy importante: drop las demás columnas que no queremos

# 8) Pipeline final
pipeline = Pipeline([
    ("preprocessor", preprocessor),
    ("logreg", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))
])

#Asegurarse que esten las columnas en X
X = df.drop(columns=["RISK_SCORE", "SEQN"])


# 9) Train/test split con stratify
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)

# 10) Fit
pipeline.fit(X_train, y_train)

# 11) Evaluación
y_pred = pipeline.predict(X_test)
print("Accuracy: {:.2f}%".format(accuracy_score(y_test, y_pred)*100))
print("Classification report:\n", classification_report(y_test, y_pred, zero_division=0))
print("Confusion matrix:\n", confusion_matrix(y_test, y_pred))

# 12) Guardar pipeline
with open("modelo_seguro_vida.pkl", "wb") as f:
    pickle.dump(pipeline, f)

print("Modelo reentrenado y guardado en modelo_seguro_vida.pkl")
