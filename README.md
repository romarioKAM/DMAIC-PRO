# DMAIC PRO V3 — Supabase

## Actualizar el proyecto existente

1. Verificar en el editor SQL de Supabase que el administrador tenga `raw_app_meta_data->>'dmaic_role' = 'Administrador'`.
2. En Streamlit Cloud, Configuración → Secretos, guardar la sección siguiente con los valores reales (no compartir las claves):

```toml
[supabase]
url = "https://TU_PROYECTO.supabase.co"
publishable_key = "sb_publishable_..."
secret_key = "sb_secret_..."
```

3. Subir los seis archivos de esta carpeta a la raíz del repositorio GitHub existente, confirmar directamente en main. `app.py` sigue siendo el punto de entrada. Si es necesario, reiniciar la aplicación en Streamlit Cloud.
4. Ingresar con el correo y contraseña de la cuenta creada en Supabase. Las cuentas demo de V2 ya no funcionan. No se migra la información temporal de V2.
5. En la barra lateral, entrar a Usuarios. Crear una cuenta con correo previamente verificado por el administrador, nombre, contraseña inicial de al menos 10 caracteres y rol. Entregar las credenciales por un canal privado. Probar el acceso en otro dispositivo o ventana privada.
6. En Supabase, Autenticación → Iniciar sesión/Proveedores, deshabilitar el registro público de nuevos usuarios si no lo necesitas. El panel administrativo crea las cuentas directamente; los usuarios sin rol autorizado no tienen acceso al software.

## Historial opcional

En Supabase, Editor SQL → Nueva consulta: copiar y ejecutar el contenido de `historial.sql`. Después, en DMAIC PRO → Controlar, pulsar Guardar informe en la nube. En Historial se ven los últimos 100 informes autorizados. Administradores pueden consultar todos; otros roles solo los propios. No se guardan las tablas de mediciones originales ni se sincroniza la edición en directo. Se guardan informes de texto con el resumen, fecha de base de datos y UID del autor. No usar datos privados innecesarios.

## Seguridad y límites

- Supabase Auth almacena y verifica contraseñas. El rol está en `app_metadata`; no se acepta un rol seleccionado durante el inicio de sesión. Las operaciones administrativas verifican nuevamente el rol antes de usar la clave privilegiada. El administrador no puede desactivar o cambiar su propia cuenta desde el panel.
- Las claves nuevas de Supabase viajan solo en el encabezado apikey del servidor; los tokens de usuario se mantienen separados por sesión. No subir secretos a GitHub. No hay caché global de autenticación.
- Los usuarios son permanentes; se requiere volver a iniciar sesión al abrir una sesión de navegador nueva. No se implementa recuperación de contraseña en la app, eliminación de cuentas, ni auditoría de cada operación. Usar el panel de Supabase para recuperación y administración avanzada.
- Para correr localmente, instalar requirements.txt y configurar `.streamlit/secrets.toml` fuera del repositorio público. Ejecutar `python -m streamlit run app.py`.
- Datos académicos simulados: el caso de aceite se reconstruye de las marcas de clase; el orden y los pares X/Y son ficticios. No son datos reales de Alicorp. Los límites de especificación son hipotéticos.

## Actualización V3.1: informes PDF con gráficos

1. Antes de actualizar GitHub, ejecutar `actualizar_pdf.sql` en el Editor SQL de Supabase (una sola vez). Conserva las cuentas, los informes existentes y sus políticas RLS. Requiere haber creado previamente `dmaic_historial`.
2. Cargar los archivos del ZIP en la raíz del repositorio, reemplazando los homónimos. No modificar los Secrets.
3. En Analizar, seleccionar los gráficos deseados. En Controlar, el administrador o supervisor puede pulsar Preparar informe PDF con gráficos y luego Descargar informe PDF.
4. Guardar informe en la nube conserva una copia de los datos del análisis (mediciones, defectos, pares, límites y selección de gráficos) junto al resumen. En Historial, seleccionar un informe, preparar y descargar su PDF. Se mantienen las restricciones de acceso existentes.
5. Informes antiguos: solo existe su texto original; su PDF indicará que no se conservaron los gráficos. No se inventan mediciones ni se usan los datos de otro análisis.

Los gráficos del PDF son estáticos y se recalculan con Matplotlib. Los intervalos del histograma pueden diferir de los elegidos automáticamente por Plotly en pantalla. Las tablas de mediciones, defectos y pares X/Y son independientes; comprobar si contienen datos simulados o propios. El tamaño máximo de datos por informe es 1,5 MB. La exportación conserva la política de descarga de V3: administrador y supervisor. Los técnicos pueden guardar informes en la nube.
