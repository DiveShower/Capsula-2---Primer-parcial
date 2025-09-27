import streamlit as st
import pandas as pd
import pdfplumber
import re
import joblib

# Cargar modelo entrenado
modelo = joblib.load("modelo_seguro_vida.pkl")

# --- Función para extraer valores del PDF con regex alternativos ---
def extraer_valores(pdf_file):
    valores = {}
    with pdfplumber.open(pdf_file) as pdf:
        texto = ""
        for pagina in pdf.pages:
            texto += pagina.extract_text() + "\n"

        # Diccionario de patrones principales y alternativos
        patrones = {
            "BPXSY1": [r"Presión sistólica[:\s]+(\d+)", r"Systolic[:\s]+(\d+)"],
            "BPXDI1": [r"Presión diastólica[:\s]+(\d+)", r"Diastolic[:\s]+(\d+)"],
            "LBXGLU": [r"Glucosa[:\s]+(\d+)", r"Glucose[:\s]+(\d+)"],
            "BMXHT":  [r"Altura[:\s]+(\d+)", r"Height[:\s]+(\d+)"],
            "BMXWT":  [r"Peso[:\s]+(\d+)", r"Weight[:\s]+(\d+)"],
            "BMXBMI": [r"IMC[:\s]+(\d+\.?\d*)", r"BMI[:\s]+(\d+\.?\d*)"]
        }

        for campo, lista_patrones in patrones.items():
            valor = None
            for patron in lista_patrones:
                match = re.search(patron, texto, re.IGNORECASE)
                if match:
                    valor = float(match.group(1))
                    break
            valores[campo] = valor if valor is not None else None

    return valores


# --- Interfaz Streamlit ---
st.title("🩺 Evaluación de Seguro de Vida")

# Subir PDF
pdf_file = st.file_uploader("Subí tu estudio médico en PDF", type=["pdf"])

valores_pdf = {}
if pdf_file:
    valores_pdf = extraer_valores(pdf_file)
    st.success(f"Valores extraídos: {valores_pdf}")

    # Actualizar session_state para cada campo si se encontró un valor
    if valores_pdf.get("BPXSY1") is not None:
        st.session_state["systolic"] = int(valores_pdf["BPXSY1"])
    if valores_pdf.get("BPXDI1") is not None:
        st.session_state["diastolic"] = int(valores_pdf["BPXDI1"])
    if valores_pdf.get("LBXGLU") is not None:
        st.session_state["glucosa"] = int(valores_pdf["LBXGLU"])
    if valores_pdf.get("BMXHT") is not None:
        st.session_state["altura"] = int(valores_pdf["BMXHT"])
    if valores_pdf.get("BMXWT") is not None:
        st.session_state["peso"] = int(valores_pdf["BMXWT"])
    if valores_pdf.get("BMXBMI") is not None:
        st.session_state["imc"] = float(valores_pdf["BMXBMI"])

categorias_ingreso = {
    1: "US$0 a US$4,999 (1)",
    2: "US$5,000 a US$9,999 (2)",
    3: "US$10,000 a US$14,999 (3)",
    4: "US$15,000 a US$19,999 (4)",
    5: "US$20,000 a US$24,999 (5)",
    6: "US$25,000 a US$34,999 (6)",
    7: "US$35,000 a US$44,999 (7)",
    8: "US$45,000 a US$54,999 (8)",
    9: "US$55,000 a US$64,999 (9)",
    10: "US$65,000 a US$74,999 (10)",
    11: "US$75,000 a US$99,999 (11)",
    12: "US$100,000 a US$149,999 (12)",
    13: "US$150,000 a US$199,999 (13)",
    14: "US$200,000 a US$249,999 (14)",
    15: "US$250,000 o más (15)"
}
categorias_raza = {
    1:	"Mexican American",	
    2:	"Other Hispanic",
    3:	"Non-Hispanic White",
    4:	"Non-Hispanic Black",
    6:	"Non-Hispanic Asian",	
    7:	"Other Race - Including Multi-Racial",
}

mcq_inputs = {}

# Definición de preguntas MCQ
mcq_questions = {
    "MCQ010":  "Le han dicho que tiene asma?",
    "MCQ160B": "¿Le han dicho que tiene insuficiencia cardíaca?",
    "MCQ160C": "¿Le han dicho que tiene enfermedad coronaria?",
    "MCQ160D": "¿Le han dicho que tiene angina de pecho?",
    "MCQ160E": "¿Le han dicho que tuvo un infarto?",
    "MCQ160F": "¿Le han dicho que tuvo un accidente cerebrovascular (ACV)?",
    "MCQ160G": "¿Le han dicho que tiene enfisema?",
    "MCQ160K": "¿Le han dicho que tiene bronquitis crónica?",
    "MCQ160O": "¿Le han dicho que tiene EPOC?",
    "MCQ160L": "¿Le han dicho que tiene enfermedad hepática?",
    "MCQ220":  "¿Le han dicho que tuvo algún tipo de cáncer?"
}


# Formulario manual
with st.form("formulario"):
    edad = st.number_input("Edad", min_value=0, max_value=120, value=30)
    sexo = st.selectbox("Sexo", [1, 2], format_func=lambda x: "Masculino" if x==1 else "Femenino")

    ingreso_label = st.selectbox(
        "Ingreso (categoría, INDHHIN2)",
        options=list(categorias_ingreso.keys()),
        format_func=lambda x: categorias_ingreso[x],
        index=4  # default → categoría 5 ($20k–$24,999)
        )
    raza_label = st.selectbox(
        "Raza (RIDRETH3)",
        options=list(categorias_raza.keys()),
        format_func=lambda x: categorias_raza[x],
        index=0  # default → primera opción
        )

    # Parámetros clínicos (usar PDF si existe, sino permitir manual)
    systolic = st.number_input(
    "Presión Sistólica (BPXSY1)",
    value=st.session_state.get("systolic", 120),
    key="systolic"
    )
    diastolic = st.number_input(
        "Presión Diastólica (BPXDI1)",
        value=st.session_state.get("diastolic", 80),
        key="diastolic"
    )
    glucosa = st.number_input(
        "Glucosa en ayunas (LBXGLU)",
        value=st.session_state.get("glucosa", 90),
        key="glucosa"
    )
    altura = st.number_input(
        "Altura (BMXHT, cm)",
        value=st.session_state.get("altura", 170),
        key="altura"
    )
    peso = st.number_input(
        "Peso (BMXWT, kg)",
        value=st.session_state.get("peso", 70),
        key="peso"
    )
    imc = st.number_input(
        "IMC (BMXBMI)",
        value=st.session_state.get("imc", 24.0),
        key="imc"
    )

    st.header("Cuestionario Médico (MCQ)")
    # Opciones de respuesta (map al código original NHANES)
    opciones = {
        "Sí": 1,
        "No": 0,
        "No sabe": 9,
        "Prefiere no responder": 7
    }

    # Crear radios dinámicamente
    for col, pregunta in mcq_questions.items():
        resp = st.radio(
            pregunta,
            list(opciones.keys()),
            key=col,
            horizontal=True
        )
        mcq_inputs[col] = opciones[resp]

    st.header("Hábitos y actividades")

    # Pregunta: Fuma actualmente
    fumador = st.radio(
        "¿Fuma actualmente?",
        ["No", "Ex fumador", "Fumador actual"],
        horizontal=True
    )
    smoker_map = {"No": 0, "Ex fumador": 1, "Fumador actual": 2}
    SMOKER = smoker_map[fumador]

    # Pregunta: Aficiones de alto riesgo
    riesgo_hobby = st.radio(
        "¿Tiene alguna afición de alto riesgo (parapente, kayak, montañismo, etc.)?",
        ["No", "Sí, ocasionalmente", "Sí, con frecuencia"],
        horizontal=True
    )
    occ_risk_map = {"No": 0, "Sí, ocasionalmente": 1, "Sí, con frecuencia": 2}
    OCC_RISK = occ_risk_map[riesgo_hobby]



    submitted = st.form_submit_button("Calcular riesgo")

    # mcq_inputs ahora es un diccionario { "MCQ160B": 0/1/7/9, ... }
    st.write("Respuestas seleccionadas:", mcq_inputs)

if pdf_file or submitted:
    # Datos demográficos, biométricos, etc.
    base_inputs = {
        "RIDAGEYR": edad,
        "RIAGENDR": sexo,
        "INDHHIN2": ingreso_label,
        "RIDRETH3": raza_label,
        "BPXSY1": systolic,
        "BPXDI1": diastolic,
        "LBXGLU": glucosa,
        "BMXHT": altura,
        "BMXWT": peso,
        "BMXBMI": imc,
        "SMOKER": SMOKER,
        "OCC_RISK": OCC_RISK
    }

    # Combinar base_inputs + cuestionario MCQ
    all_inputs = {**base_inputs, **mcq_inputs}
    X_nuevo = pd.DataFrame([all_inputs])

    # Predicción y probabilidad para la clase positiva (1 = Asegurable)
    clf = modelo.named_steps['logreg']
    pos_idx = list(clf.classes_).index(1)
    probs = modelo.predict_proba(X_nuevo)[0]
    prob_asegurable = probs[pos_idx] * 100.0
    prob_riesgo = 100.0 - prob_asegurable  # invertimos para reflejar riesgo real

    # Clasificación cualitativa según riesgo
    if prob_riesgo < 20:
        riesgo_cat = "Muy Bajo"
    elif prob_riesgo < 40:
        riesgo_cat = "Bajo"
    elif prob_riesgo < 60:
        riesgo_cat = "Moderado"
    elif prob_riesgo < 80:
        riesgo_cat = "Alto"
    else:
        riesgo_cat = "Muy Alto"

    # Calcular años de actividad hasta jubilación
    edad_jubilacion = 65
    años_actividad = max(edad_jubilacion - edad, 0)

    # Valor asegurado: ingreso anual * años de actividad restante
    ingreso_anual = ingreso_label * 5000  # cada categoría = 5k aprox.
    valor_asegurado = ingreso_anual * años_actividad

    # Prima base: porcentaje del valor asegurado según riesgo
    prima_base = valor_asegurado * (prob_riesgo / 100)

    # Factores de hábito y ocupación
    f_fumador = {0: 1.0, 1: 1.2, 2: 1.5}[SMOKER]
    f_ocupacion = {0: 1.0, 1: 1.1, 2: 1.3}[OCC_RISK]

    # Prima anual final ajustada por factores
    prima_anual = prima_base * f_fumador * f_ocupacion

    # Decisión final
    pred = modelo.predict(X_nuevo)[0]
    decision = "Asegurable ✅" if pred == 1 else "No asegurable ❌"

    # Mostrar resultados
    st.subheader("📊 Resultados")
    st.write("**Decisión:**", decision)
    st.write("**Porcentaje de riesgo:**", f"{prob_riesgo:.2f}%")
    st.write("**Nivel de riesgo:**", riesgo_cat)
    st.write("**Valor asegurado (en caso de fallecimiento):** $", f"{valor_asegurado:,.2f}")
    st.write("**Prima anual estimada:** $", f"{prima_anual:,.2f}")





