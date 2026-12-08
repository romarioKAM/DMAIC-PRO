# DMAIC PRO

Aplicación académica en Python para control estadístico de procesos con cinco etapas DMAIC y cinco gráficos interactivos.

## Ejecutar en Windows

Abrir esta carpeta en Visual Studio Code y ejecutar en una terminal:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

El navegador abrirá normalmente http://localhost:8501. Para detener el programa, presionar Ctrl+C en la terminal.

## Publicar

1. Crear un repositorio público en GitHub, por ejemplo `dmaic-pro`.
2. Cargar `app.py`, `estadistica.py`, `requirements.txt` y `README.md` en la raíz del repositorio.
3. Entrar a https://share.streamlit.io/ con GitHub y crear una aplicación desde ese repositorio. Seleccionar `app.py` como archivo principal y desplegar.
4. Compartir el enlace público generado por la plataforma. No subir datos privados al repositorio.

## Datos

El caso de aceite usa los datos académicos simulados de los dos informes del usuario: frecuencias 42, 31, 24, 15 y 8; muestra de 2000 unidades; marcas de clase 982 a 1017 con frecuencias 2, 5, 12, 25, 30, 17, 7 y 2. Las 100 mediciones se reconstruyeron mediante marcas de clase con orden ficticio, por lo que la carta I solo es ilustrativa. Los pares X/Y y los restantes casos son ejemplos sintéticos adicionales. Los límites 990 a 1010 mL son hipotéticos, no especificaciones oficiales. No se atribuyen a Alicorp datos reales.

Para datos propios: importar CSV o XLSX con encabezados; seleccionar la columna numérica, o editar las tablas y guardar. Las mediciones individuales deben estar en orden cronológico si se usa la carta de control. La tabla de defectos debe representar un defecto principal por unidad para calcular porcentaje defectuoso. Los datos se mantienen en la sesión, no de forma permanente.
