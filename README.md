# DMAIC PRO V2

Aplicación académica en Python para control estadístico de procesos con cinco etapas DMAIC, cinco gráficos interactivos y acceso por roles.

## Novedades de la versión 2

- Pantalla de inicio de sesión.
- Roles: Administrador, Supervisor, Técnico y Visitante.
- Interfaz más visual con tarjetas, banner y diseño más atractivo.
- Panel administrativo para crear usuarios **solo durante la sesión actual**.
- Conserva los análisis, gráficos y flujo DMAIC del proyecto anterior.

## Usuarios demo

| Usuario | Contraseña | Rol |
|---|---|---|
| admin | admin123 | Administrador |
| supervisor | super123 | Supervisor |
| tecnico | tec123 | Técnico |
| visitante | visit123 | Visitante |

## Ejecutar en Windows

Abrir esta carpeta en Visual Studio Code y ejecutar en una terminal:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

El navegador abrirá normalmente http://localhost:8501. Para detener el programa, presionar Ctrl+C en la terminal.

## Publicar o actualizar en Streamlit Cloud

1. Subir `app.py`, `estadistica.py`, `requirements.txt` y `README.md` al repositorio de GitHub.
2. Si la app ya está publicada en Streamlit Cloud, bastará con actualizar los archivos del repositorio y usar **Reboot app** o esperar a que la plataforma recargue automáticamente.
3. Compartir el mismo enlace público generado por Streamlit.

## Importante

- Esta versión usa usuarios demo y usuarios creados en memoria. **No hay base de datos permanente**.
- Si se cierra la sesión o se reinicia la app, los usuarios nuevos creados por el administrador se perderán.
- Para un sistema real con persistencia, recuperación de contraseña y registros permanentes, conviene usar una base de datos externa como Supabase, Firebase o PostgreSQL.
- Los datos del caso de aceite siguen siendo académicos y simulados, no datos reales de Alicorp.
