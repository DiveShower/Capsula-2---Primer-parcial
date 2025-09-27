
# import pandas as pd

# Cargar archivo .xpt
# df = pd.read_sas(r"C:\Datos e IA\2do año\Análisis y Exploración de DATOS 2025 - G Pintos\Capsula 2 - Primer parcial\HDL_J.xpt")

# Guardar como CSV para abrir en Excel
# df.to_csv("salida.csv", index=False)


import pandas as pd
from io import BytesIO

# 1. Define las rutas de tus archivos usando cadenas raw (r'...')
# Esto evita errores con los caracteres de escape de Python.
archivo_xpt_path = r'C:\Datos e IA\2do año\Análisis y Exploración de DATOS 2025 - G Pintos\Capsula 2 - Primer parcial\DEMO_J.xpt'
archivo_csv_path = r'C:\Datos e IA\2do año\Análisis y Exploración de DATOS 2025 - G Pintos\Capsula 2 - Primer parcial\DEMO_J.csv'

# 2. Lee el archivo XPT con pandas
try:
    # pd.read_sas() es la función correcta para archivos .xpt
    # Tienes que especificar el formato como 'xport'
    with open(archivo_xpt_path, 'rb') as f:
        archivo_bytes = f.read()
        df = pd.read_sas(BytesIO(archivo_bytes), format='xport')

    # 3. Guarda el DataFrame como un archivo CSV
    df.to_csv(archivo_csv_path, index=False) # index=False evita escribir el índice del DataFrame en el CSV

    print(f"Archivo {archivo_xpt_path} guardado como {archivo_csv_path} exitosamente.")

except FileNotFoundError:
    print(f"Error: El archivo '{archivo_xpt_path}' no fue encontrado. Por favor, verifica la ruta.")
except Exception as e:
    print(f"Ocurrió un error al procesar el archivo: {e}")