import pandas as pd
import numpy as np

# === 1. Lectura de bases ===
ruta_demo = "DEMO_J.xpt"
ruta_bpx  = "BPX_J.xpt"
ruta_glu  = "GLU_J.xpt"
ruta_bmx  = "BMX_J.xpt"
ruta_mcq  = "MCQ_J.xpt"
ruta_smq  = "SMQ_J.xpt"   # <-- fumar
ruta_ocq  = "OCQ_J.xpt"   # <-- ocupación

demo = pd.read_sas(ruta_demo, format="xport")
bpx  = pd.read_sas(ruta_bpx,  format="xport")
glu  = pd.read_sas(ruta_glu,  format="xport")
bmx  = pd.read_sas(ruta_bmx,  format="xport")
mcq  = pd.read_sas(ruta_mcq,  format="xport")
smq  = pd.read_sas(ruta_smq,  format="xport")
ocq  = pd.read_sas(ruta_ocq,  format="xport")

# === 2. Selección de columnas relevantes ===
demo_sel = demo[["SEQN", "RIDAGEYR", "RIAGENDR", "INDHHIN2", "RIDRETH3"]]
bpx_sel  = bpx[["SEQN", "BPXSY1", "BPXDI1"]]
glu_sel  = glu[["SEQN", "LBXGLU"]]
bmx_sel  = bmx[["SEQN", "BMXHT", "BMXWT", "BMXBMI"]]

mcq_sel = mcq[[
    "SEQN", "MCQ010", "MCQ160B", "MCQ160C", "MCQ160D", "MCQ160E", "MCQ160F",
    "MCQ160G", "MCQ160K", "MCQ160O", "MCQ160L", "MCQ220"
]]

smq_sel = smq[["SEQN", "SMQ020", "SMQ040", "SMQ900"]]  # 100 cigarrillos, fuma ahora, usa e-cig
ocq_sel = ocq[["SEQN", "OCD150", "OCQ210", "OCD390G"]] # tipo de trabajo, horas, trabajo más largo

# === 3. Limpieza y codificación ===
# --- a) Binarizar respuestas médicas
for col in mcq_sel.columns:
    if col != "SEQN":
        mcq_sel.loc[:, col] = mcq_sel[col].replace({1: 1, 2: 0})

# --- b) Calcular RISK_SCORE
risk_map = {
    "MCQ010": 3, "MCQ160B": 7, "MCQ160C": 6, "MCQ160D": 6, "MCQ160E": 7,
    "MCQ160F": 8, "MCQ160G": 6, "MCQ160K": 5, "MCQ160O": 6, "MCQ160L": 5, "MCQ220": 8
}
def calcular_riesgo(row):
    riesgos = [peso for col, peso in risk_map.items() if row.get(col, 0) == 1]
    if not riesgos:
        return 1
    log_riesgo = np.log1p(sum(np.array(riesgos)))
    low, high = np.log1p(1), np.log1p(sum(risk_map.values()))
    scaled = 1 + (log_riesgo - low) * (8 - 1) / (high - low)
    return int(round(scaled))

mcq_sel["RISK_SCORE"] = mcq_sel.apply(calcular_riesgo, axis=1)

# --- c) Fumar (SMQ)
def map_smoker(row):
    if row["SMQ040"] == 1:
        return 2  # fumador actual
    elif row["SMQ020"] == 1:
        return 1  # exfumador
    else:
        return 0  # nunca fumó


smq_sel["SMOKER"] = smq_sel.apply(map_smoker, axis=1)

# --- d) Riesgo laboral
def map_occ_risk(val):
    if pd.isna(val):
        return 0
    val = str(val).lower()
    if any(word in val for word in ["construction", "mining", "machine", "factory", "manual"]):
        return 2  # alto
    elif any(word in val for word in ["driver", "mechanic", "technician", "delivery"]):
        return 1  # medio
    else:
        return 0  # bajo

# Intentar mapear por descripción del trabajo (OCD150 o OCD390G)
ocq_sel["OCC_DESC"] = ocq_sel["OCD150"].fillna(ocq_sel["OCD390G"])
ocq_sel["OCC_RISK"] = ocq_sel["OCC_DESC"].apply(map_occ_risk)

# === 4. Merge general ===
df_merged = (
    demo_sel.merge(bpx_sel, on="SEQN", how="left")
    .merge(glu_sel, on="SEQN", how="left")
    .merge(bmx_sel, on="SEQN", how="left")
    .merge(mcq_sel, on="SEQN", how="left")
    .merge(smq_sel[["SEQN", "SMOKER"]], on="SEQN", how="left")
    .merge(ocq_sel[["SEQN", "OCC_RISK"]], on="SEQN", how="left")
)

# === 5. Limpieza final ===
if "INDHHIN2" in df_merged.columns:
    df_merged["INDHHIN2_missing"] = df_merged["INDHHIN2"].isna().astype(int)
    mediana_income = df_merged["INDHHIN2"].median(skipna=True)
    df_merged["INDHHIN2"] = df_merged["INDHHIN2"].fillna(mediana_income)

required = ["RIDAGEYR", "RIAGENDR", "BMXBMI", "BPXSY1", "BPXDI1", "LBXGLU"]
df_final = df_merged.dropna(subset=required)

# === 6. Export final ===
print("Shape final:", df_final.shape)
print(df_final[["RISK_SCORE", "SMOKER", "OCC_RISK"]].describe())
df_final.to_csv("dataset_seguro_vida.csv", index=False)
print("✅ CSV guardado con SMOKER y OCC_RISK.")
