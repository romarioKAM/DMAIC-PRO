import base64
import hashlib
from io import StringIO

import numpy as np
import pandas as pd
import streamlit as st

from estadistica import resumen, pareto, histograma, gauss, control, dispersion, numeric

st.set_page_config(page_title='DMAIC PRO', page_icon='🧪', layout='wide')

STAGES = ['Definir', 'Medir', 'Analizar', 'Mejorar', 'Controlar']
GRAPHS = ['Pareto', 'Histograma', 'Campana de Gauss', 'Carta de control I', 'Dispersión']
CASES = {
    'Envasado de aceite (caso académico)': (990.0, 1010.0, 1000.0, 'mL'),
    'Control dimensional de piezas': (49.5, 50.5, 50.0, 'mm'),
    'Tiempo de ensamblaje': (55.0, 65.0, 60.0, 's'),
    'Otro proceso': (0.0, 100.0, 50.0, 'unidades'),
}
ROLE_PERMISSIONS = {
    'Administrador': {'ver', 'editar', 'mejorar', 'controlar', 'admin'},
    'Supervisor': {'ver', 'editar', 'mejorar', 'controlar'},
    'Técnico': {'ver', 'editar', 'controlar'},
    'Visitante': {'ver'},
}
DEFAULT_USERS = [
    {'usuario': 'admin', 'nombre': 'Administrador General', 'rol': 'Administrador', 'password': 'admin123'},
    {'usuario': 'supervisor', 'nombre': 'Supervisor de Calidad', 'rol': 'Supervisor', 'password': 'super123'},
    {'usuario': 'tecnico', 'nombre': 'Técnico de Planta', 'rol': 'Técnico', 'password': 'tec123'},
    {'usuario': 'visitante', 'nombre': 'Usuario Invitado', 'rol': 'Visitante', 'password': 'visit123'},
]


def make_banner_svg(title='DMAIC PRO', subtitle='Control estadístico con acceso por roles'):
    svg = f"""
    <svg xmlns='http://www.w3.org/2000/svg' width='1200' height='280' viewBox='0 0 1200 280'>
      <defs>
        <linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'>
          <stop offset='0%' stop-color='#0f172a'/>
          <stop offset='50%' stop-color='#0c4a6e'/>
          <stop offset='100%' stop-color='#0f766e'/>
        </linearGradient>
      </defs>
      <rect width='1200' height='280' rx='28' fill='url(#bg)'/>
      <circle cx='1005' cy='65' r='45' fill='#ffffff22'/>
      <circle cx='1090' cy='120' r='28' fill='#ffffff1c'/>
      <circle cx='930' cy='155' r='22' fill='#ffffff24'/>
      <g fill='#ffffff18'>
        <rect x='760' y='50' width='300' height='165' rx='18'/>
        <rect x='790' y='90' width='42' height='95' rx='8'/>
        <rect x='855' y='68' width='42' height='117' rx='8'/>
        <rect x='920' y='112' width='42' height='73' rx='8'/>
        <rect x='985' y='83' width='42' height='102' rx='8'/>
      </g>
      <g>
        <text x='75' y='95' font-size='54' font-family='Arial, Helvetica, sans-serif' fill='white' font-weight='700'>{title}</text>
        <text x='75' y='138' font-size='23' font-family='Arial, Helvetica, sans-serif' fill='#dbeafe'>{subtitle}</text>
        <text x='75' y='182' font-size='19' font-family='Arial, Helvetica, sans-serif' fill='#cbd5e1'>Software estadístico DMAIC · Gráficos interactivos · Login por roles</text>
        <text x='75' y='220' font-size='18' font-family='Arial, Helvetica, sans-serif' fill='#a7f3d0'>Administrador · Supervisor · Técnico · Visitante</text>
      </g>
    </svg>
    """
    return base64.b64encode(svg.encode('utf-8')).decode('utf-8')


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def prepare_users(default_users):
    users = []
    for u in default_users:
        users.append(
            {
                'usuario': u['usuario'],
                'nombre': u['nombre'],
                'rol': u['rol'],
                'password_hash': hash_password(u['password']),
            }
        )
    return users


def demo(case):
    li, ls, target, _ = CASES[case]
    rng = np.random.default_rng(42)
    x = np.repeat([982, 987, 992, 997, 1002, 1007, 1012, 1017], [2, 5, 12, 25, 30, 17, 7, 2]).astype(float)
    rng.shuffle(x)
    names = ['Llenado insuficiente', 'Tapado incorrecto', 'Etiquetado defectuoso', 'Envase deformado', 'Fugas']
    if case != 'Envasado de aceite (caso académico)':
        x = np.round(rng.normal(target, (ls - li) / 3, 100), 3)
        names = ['Fuera de tolerancia', 'Ajuste incorrecto', 'Daño superficial', 'Falla de inspección', 'Otros']
    return (
        pd.DataFrame({'Medición': x}),
        pd.DataFrame({'Defecto': names, 'Frecuencia': [42, 31, 24, 15, 8]}),
        pd.DataFrame(
            {
                'X': np.arange(20, 80, 5),
                'Y': np.round(target + (np.arange(20, 80, 5) - 47.5) * (ls - li) / 60 + rng.normal(0, (ls - li) / 12, 12), 3),
            }
        ),
    )


def reset_case(case):
    x, d, p = demo(case)
    li, ls, t, u = CASES[case]
    st.session_state.update(
        case=case,
        med=x,
        defects=d,
        pairs=p,
        li=li,
        ls=ls,
        target=t,
        unit=u,
        total=2000,
        source_note='Ejemplo simulado. Para aceite, las mediciones se reconstruyen con marcas de clase y orden ficticio; los pares X/Y son un ejemplo independiente.',
        revision=st.session_state.get('revision', 0) + 1,
    )


def ensure_state():
    if 'users' not in st.session_state:
        st.session_state.users = prepare_users(DEFAULT_USERS)
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'current_user' not in st.session_state:
        st.session_state.current_user = None
    if 'case' not in st.session_state:
        reset_case(next(iter(CASES)))
    if 'stage' not in st.session_state:
        st.session_state.stage = 'Definir'
    if 'problem' not in st.session_state:
        st.session_state.problem = 'Variabilidad de las mediciones'
    if 'goal' not in st.session_state:
        st.session_state.goal = 'Reducir la variabilidad'
    if 'selected' not in st.session_state:
        st.session_state.selected = GRAPHS.copy()
    if 'actions' not in st.session_state:
        st.session_state.actions = []
    if 'follow' not in st.session_state:
        st.session_state.follow = 'Cada turno'
    if 'owner' not in st.session_state:
        st.session_state.owner = 'Responsable de calidad'
    if 'theme_card' not in st.session_state:
        st.session_state.theme_card = '#f8fafc'


def user_role():
    u = st.session_state.current_user
    return u['rol'] if u else 'Visitante'


def can(permission: str) -> bool:
    role = user_role()
    return permission in ROLE_PERMISSIONS.get(role, set())


def navigate(stage):
    st.session_state.stage = stage


def read_table(file):
    if file.name.lower().endswith('.csv'):
        return pd.read_csv(file, sep=None, engine='python')
    return pd.read_excel(file)


def fmt(v):
    return 'No definido' if v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v))) else f'{v:.2f}'


def show_banner(title, subtitle):
    encoded = make_banner_svg(title, subtitle)
    st.markdown(
        f"""
        <div style='margin-bottom:1rem;'>
            <img src='data:image/svg+xml;base64,{encoded}' style='width:100%; border-radius:22px;' />
        </div>
        """,
        unsafe_allow_html=True,
    )


def inject_css():
    st.markdown(
        """
        <style>
        .main > div {padding-top: 1.2rem;}
        .stButton>button {border-radius: 12px; font-weight: 600;}
        .hero-card, .info-card, .mini-card, .login-card {
            border-radius: 20px;
            padding: 1rem 1.2rem;
            background: linear-gradient(180deg, #ffffff, #f8fafc);
            border: 1px solid rgba(15, 23, 42, .08);
            box-shadow: 0 10px 25px rgba(15, 23, 42, .06);
        }
        .mini-card h4, .info-card h4, .login-card h4 {margin: 0 0 .35rem 0;}
        .muted {color:#475569; font-size:0.95rem;}
        .tag {
            display:inline-block; padding:.35rem .65rem; margin:.15rem;
            background:#e0f2fe; color:#075985; border-radius:999px; font-size:.85rem; font-weight:600;
        }
        .role-badge {
            display:inline-block; padding:.35rem .7rem; border-radius:999px; background:#dcfce7; color:#166534; font-weight:700;
        }
        .warn-note {
            background:#fff7ed; border-left: 5px solid #f97316; padding:.9rem 1rem; border-radius:10px; color:#7c2d12;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def login_view():
    show_banner('DMAIC PRO', 'Plataforma estadística DMAIC con acceso por roles')
    c1, c2 = st.columns([1.2, 0.95], gap='large')
    with c1:
        st.markdown("""
        <div class='hero-card'>
            <h2>Bienvenido al sistema</h2>
            <p class='muted'>Analiza datos, genera gráficos y organiza tu proyecto DMAIC con una interfaz más profesional para tu presentación final.</p>
            <div>
                <span class='tag'>📊 Pareto</span>
                <span class='tag'>📈 Histograma</span>
                <span class='tag'>🧮 Campana de Gauss</span>
                <span class='tag'>🛠 Carta de control</span>
                <span class='tag'>🔐 Roles de usuario</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        col_a, col_b, col_c = st.columns(3)
        for col, title, desc in [
            (col_a, 'Administrador', 'Configura usuarios, permisos y el sistema.'),
            (col_b, 'Supervisor', 'Gestiona el análisis y las acciones de mejora.'),
            (col_c, 'Técnico', 'Carga datos y ejecuta análisis operativos.'),
        ]:
            with col:
                st.markdown(f"<div class='mini-card'><h4>{title}</h4><div class='muted'>{desc}</div></div>", unsafe_allow_html=True)
        st.markdown("<div class='warn-note'><strong>Nota:</strong> esta versión usa usuarios demo y cambios guardados solo en la sesión. Para persistencia real en línea conviene usar una base de datos externa como Supabase o Firebase.</div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='login-card'><h4>🔐 Iniciar sesión</h4><div class='muted'>Ingresa con uno de los usuarios de prueba.</div></div>", unsafe_allow_html=True)
        with st.form('login_form', clear_on_submit=False):
            usuario = st.text_input('Usuario')
            password = st.text_input('Contraseña', type='password')
            submitted = st.form_submit_button('Ingresar', use_container_width=True, type='primary')
            if submitted:
                user = next((u for u in st.session_state.users if u['usuario'] == usuario.strip()), None)
                if user and user['password_hash'] == hash_password(password):
                    st.session_state.authenticated = True
                    st.session_state.current_user = {'usuario': user['usuario'], 'nombre': user['nombre'], 'rol': user['rol']}
                    st.success(f"Bienvenido, {user['nombre']}.")
                    st.rerun()
                else:
                    st.error('Usuario o contraseña incorrectos.')
        with st.expander('Ver usuarios de prueba'):
            st.table(pd.DataFrame([
                {'Usuario': 'admin', 'Contraseña': 'admin123', 'Rol': 'Administrador'},
                {'Usuario': 'supervisor', 'Contraseña': 'super123', 'Rol': 'Supervisor'},
                {'Usuario': 'tecnico', 'Contraseña': 'tec123', 'Rol': 'Técnico'},
                {'Usuario': 'visitante', 'Contraseña': 'visit123', 'Rol': 'Visitante'},
            ]))


def logout():
    st.session_state.authenticated = False
    st.session_state.current_user = None


def render_topbar():
    u = st.session_state.current_user
    st.sidebar.title('DMAIC PRO')
    st.sidebar.caption('Control estadístico · Ingeniería Mecatrónica')
    st.sidebar.markdown(f"**Usuario:** {u['nombre']}")
    st.sidebar.markdown(f"<span class='role-badge'>{u['rol']}</span>", unsafe_allow_html=True)
    st.sidebar.button('Cerrar sesión', use_container_width=True, on_click=logout)
    st.sidebar.divider()
    st.sidebar.radio('Etapas del proyecto', STAGES, key='stage')
    st.sidebar.divider()
    st.sidebar.info('Proyecto académico. Los datos simulados no representan indicadores reales de Alicorp.')

    show_banner('DMAIC PRO', 'Software estadístico con visualización interactiva y acceso por roles')
    h1, h2, h3 = st.columns([1.2, 1.1, 0.9])
    with h1:
        st.markdown(f"<div class='info-card'><h4>👤 Sesión activa</h4><div class='muted'>{u['nombre']} · {u['rol']}</div></div>", unsafe_allow_html=True)
    with h2:
        st.markdown(f"<div class='info-card'><h4>🏭 Caso actual</h4><div class='muted'>{st.session_state.case}</div></div>", unsafe_allow_html=True)
    with h3:
        st.markdown(f"<div class='info-card'><h4>🧭 Etapa</h4><div class='muted'>{st.session_state.stage}</div></div>", unsafe_allow_html=True)


def render_admin_panel():
    if not can('admin'):
        return
    st.subheader('🔐 Panel administrativo')
    st.caption('Los usuarios agregados aquí se guardan solo durante la sesión actual.')
    tab1, tab2 = st.tabs(['Usuarios registrados', 'Agregar usuario'])
    with tab1:
        users_df = pd.DataFrame([{ 'usuario': u['usuario'], 'nombre': u['nombre'], 'rol': u['rol']} for u in st.session_state.users])
        st.dataframe(users_df, use_container_width=True, hide_index=True)
    with tab2:
        with st.form('new_user_form'):
            nombre = st.text_input('Nombre del usuario')
            usuario = st.text_input('Usuario nuevo')
            clave = st.text_input('Contraseña temporal', type='password')
            rol = st.selectbox('Rol', ['Administrador', 'Supervisor', 'Técnico', 'Visitante'])
            save_user = st.form_submit_button('Crear usuario')
            if save_user:
                if not nombre or not usuario or not clave:
                    st.error('Completa todos los campos.')
                elif any(u['usuario'] == usuario for u in st.session_state.users):
                    st.error('Ese nombre de usuario ya existe.')
                else:
                    st.session_state.users.append({'usuario': usuario, 'nombre': nombre, 'rol': rol, 'password_hash': hash_password(clave)})
                    st.success('Usuario agregado en la sesión.')
                    st.rerun()


def render_stage_buttons():
    for i, col in enumerate(st.columns(5)):
        with col:
            st.button(
                f'{STAGES[i][0]} · {STAGES[i]}',
                key=f'nav{i}',
                use_container_width=True,
                type='primary' if st.session_state.stage == STAGES[i] else 'secondary',
                on_click=navigate,
                args=(STAGES[i],),
            )
    st.progress((STAGES.index(st.session_state.stage) + 1) / 5)
    st.divider()


def app_body():
    case = st.session_state.case
    unit = st.session_state.unit
    rev = st.session_state.revision
    stage = st.session_state.stage
    x = numeric(st.session_state.med['Medición'])
    li = st.session_state.li
    ls = st.session_state.ls
    valid = len(x) >= 2 and li < ls

    render_topbar()
    render_stage_buttons()
    render_admin_panel()

    if stage == 'Definir':
        st.header('01 / Definir el proyecto')
        st.write('Selecciona el proceso, el problema y el objetivo del proyecto.')
        choice = st.selectbox('Proceso industrial', list(CASES), index=list(CASES).index(case), disabled=not can('editar'))
        if choice != case and can('editar'):
            st.warning('Cambiar de caso sustituye los datos actuales por un ejemplo simulado.')
            st.button('Aplicar caso seleccionado', on_click=reset_case, args=(choice,))
        st.radio('Problema principal', ['Variabilidad de las mediciones', 'Defectos de producción', 'Incumplimiento de especificaciones', 'Fallas de maquinaria'], key='problem', disabled=not can('editar'))
        st.radio('Objetivo del proyecto', ['Reducir la variabilidad', 'Reducir unidades defectuosas', 'Aumentar la conformidad', 'Mejorar la estabilidad'], key='goal', disabled=not can('editar'))
        if can('editar'):
            st.button('Continuar a Medir →', type='primary', on_click=navigate, args=('Medir',))

    elif stage == 'Medir':
        st.header('02 / Medir el proceso')
        editable = can('editar')
        st.write('Carga un ejemplo, edita las tablas o importa tus propios datos.')
        if editable:
            st.button('Restablecer datos de ejemplo', on_click=reset_case, args=(case,))
        st.caption(st.session_state.source_note)
        c1, c2, c3, c4 = st.columns(4)
        c1.number_input('Límite inferior (LIE)', key='li', disabled=not editable)
        c2.number_input('Objetivo nominal', key='target', disabled=not editable)
        c3.number_input('Límite superior (LSE)', key='ls', disabled=not editable)
        c4.selectbox('Unidad', ['mL', 'mm', 's', 'unidades', 'kg', 'V', 'A'], key='unit', disabled=not editable)
        if not st.session_state.li < st.session_state.ls:
            st.error('El límite inferior debe ser menor que el superior.')

        t1, t2, t3 = st.tabs(['Mediciones individuales', 'Frecuencia de defectos', 'Pares X / Y'])
        with t1:
            f = st.file_uploader('Importar CSV o Excel', type=['csv', 'xlsx'], key='med_file', disabled=not editable)
            if f and editable:
                try:
                    tab = read_table(f)
                    col = st.selectbox('Columna con mediciones', list(tab.columns))
                    if st.button('Usar mediciones importadas'):
                        a = numeric(tab[col])
                        st.session_state.med = pd.DataFrame({'Medición': a})
                        st.session_state.source_note = f'Archivo importado: {len(a)} valores numéricos; {len(tab) - len(a)} filas omitidas. Conservar orden real para la carta de control.'
                        st.session_state.revision += 1
                        st.rerun()
                except Exception as e:
                    st.error(f'No se pudo leer el archivo: {e}')
            edited = st.data_editor(
                st.session_state.med,
                key=f'med{rev}',
                num_rows='dynamic',
                use_container_width=True,
                disabled=not editable,
                column_config={'Medición': st.column_config.NumberColumn('Medición', required=True)},
            )
            if editable and st.button('Guardar mediciones'):
                st.session_state.med = pd.DataFrame({'Medición': numeric(edited['Medición'])})
                st.session_state.source_note = 'Mediciones editadas manualmente. Verifica que el orden corresponda al proceso real.'
                st.session_state.revision += 1
                st.rerun()
            st.caption('Puedes pegar columnas de Excel en la tabla.')
        with t2:
            st.number_input('Unidades inspeccionadas', min_value=1, step=1, key='total', disabled=not editable)
            st.caption('Registra un solo defecto principal por unidad para calcular el porcentaje de unidades defectuosas.')
            f = st.file_uploader('Importar frecuencias CSV o Excel', type=['csv', 'xlsx'], key='def_file', disabled=not editable)
            if f and editable:
                try:
                    tab = read_table(f)
                    a = st.selectbox('Columna de categorías', list(tab.columns), key='def_a')
                    b = st.selectbox('Columna de frecuencias', list(tab.columns), key='def_b')
                    if st.button('Usar frecuencias importadas'):
                        vals = pd.to_numeric(tab[b], errors='coerce')
                        good = vals.notna() & np.isfinite(vals) & (vals >= 0) & (vals % 1 == 0) & tab[a].notna()
                        if not good.all() or a == b:
                            st.error('Selecciona columnas distintas, con nombres y frecuencias enteras no negativas.')
                        else:
                            st.session_state.defects = pd.DataFrame({'Defecto': tab[a].astype(str), 'Frecuencia': vals.astype(int)})
                            st.session_state.revision += 1
                            st.rerun()
                except Exception as e:
                    st.error(f'No se pudo leer el archivo: {e}')
            edited = st.data_editor(
                st.session_state.defects,
                key=f'def{rev}',
                num_rows='dynamic',
                use_container_width=True,
                disabled=not editable,
                column_config={
                    'Frecuencia': st.column_config.NumberColumn('Frecuencia', min_value=0, step=1, required=True),
                    'Defecto': st.column_config.TextColumn('Defecto', required=True),
                },
            )
            if editable and st.button('Guardar defectos'):
                d = edited.dropna(subset=['Defecto', 'Frecuencia']).copy()
                d['Frecuencia'] = pd.to_numeric(d.Frecuencia, errors='coerce')
                if d.Frecuencia.isna().any() or (d.Frecuencia < 0).any() or (d.Frecuencia % 1 != 0).any():
                    st.error('Usa frecuencias enteras no negativas.')
                else:
                    st.session_state.defects = d
                    st.session_state.revision += 1
                    st.rerun()
        with t3:
            st.caption('Datos emparejados, por ejemplo velocidad y volumen. Independientes de la tabla de mediciones individuales.')
            edited = st.data_editor(
                st.session_state.pairs,
                key=f'pairs{rev}',
                num_rows='dynamic',
                use_container_width=True,
                disabled=not editable,
                column_config={k: st.column_config.NumberColumn(k, required=True) for k in ['X', 'Y']},
            )
            if editable and st.button('Guardar pares X/Y'):
                st.session_state.pairs = edited.apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
                st.session_state.revision += 1
                st.rerun()
        if editable:
            st.button('Continuar a Analizar →', type='primary', on_click=navigate, args=('Analizar',))

    elif stage == 'Analizar':
        st.header('03 / Analizar los datos')
        if valid:
            s = resumen(x, li, ls)
            metrics = [
                ('Mediciones', s['n']),
                ('Media', f"{s['media']:.2f} {unit}"),
                ('Desv. poblacional', f"{s['sigma']:.2f} {unit}"),
                ('Conformidad observada', f"{s['porcentaje']:.1f}%"),
            ]
            for col, (name, value) in zip(st.columns(4), metrics):
                col.metric(name, value)
            st.caption(f"Varianza poblacional: {s['varianza']:.4f} {unit}² · Mediana: {s['mediana']:.2f} {unit} · Probabilidad normal estimada: {fmt(s['normal'])}%")
            st.caption('Pp/Ppk descriptivos con desviación muestral global: ' + fmt(s['cp']) + ' / ' + fmt(s['cpk']) + '. Interpretar capacidad solo si el proceso es estable y el modelo apropiado.')
        else:
            st.warning('Para los gráficos de medición necesitas dos o más valores y LIE < LSE.')

        d = st.session_state.defects
        total = int(d.Frecuencia.sum()) if len(d) else 0
        inspected = st.session_state.total
        if total <= inspected:
            st.write(f'Inspección por atributos: **{total} / {inspected}** unidades defectuosas ({100 * total / inspected:.2f}%).')
        else:
            st.warning('La suma de defectos no debe superar las unidades inspeccionadas si cada unidad tiene un solo defecto principal.')

        st.multiselect('Selecciona los gráficos a mostrar', GRAPHS, key='selected')
        for i, g in enumerate(st.session_state.selected):
            st.subheader(g)
            if g == 'Pareto':
                if total > 0:
                    fig, table = pareto(d)
                    st.plotly_chart(fig, use_container_width=True, key=f'g{i}')
                    st.dataframe(table, use_container_width=True, hide_index=True)
                else:
                    st.warning('Registra frecuencias positivas para construir Pareto.')
            elif g == 'Dispersión':
                p = st.session_state.pairs
                if len(p) >= 2:
                    fig, r = dispersion(p.X.to_numpy(), p.Y.to_numpy())
                    st.plotly_chart(fig, use_container_width=True, key=f'g{i}')
                    st.caption('Correlación de Pearson: ' + fmt(r) + '. Correlación no implica causalidad.')
                else:
                    st.warning('Ingresa al menos dos pares X/Y.')
            elif valid:
                if g == 'Histograma':
                    st.plotly_chart(histograma(x, li, ls), use_container_width=True, key=f'g{i}')
                elif g == 'Campana de Gauss':
                    fig = gauss(x, li, ls)
                    if fig is None:
                        st.warning('La desviación es cero; no se puede ajustar una densidad normal.')
                    else:
                        st.plotly_chart(fig, use_container_width=True, key=f'g{i}')
                        st.caption('Modelo teórico; no demuestra normalidad.')
                else:
                    fig, l, u, bad = control(x)
                    st.plotly_chart(fig, use_container_width=True, key=f'g{i}')
                    st.caption(f'LCI: {l:.2f} · LCS: {u:.2f} · Puntos fuera: {bad}. El orden debe ser cronológico; el ejemplo tiene orden ficticio.')
        st.download_button('Descargar mediciones CSV', st.session_state.med.to_csv(index=False), 'mediciones.csv', 'text/csv')
        if can('mejorar'):
            st.button('Continuar a Mejorar →', type='primary', on_click=navigate, args=('Mejorar',))

    elif stage == 'Mejorar':
        st.header('04 / Mejorar el proceso')
        if not can('mejorar'):
            st.info('Tu rol puede visualizar, pero no registrar acciones de mejora.')
        st.multiselect(
            'Selecciona las acciones propuestas',
            ['Calibración de sensores', 'Mantenimiento preventivo', 'Ajuste de parámetros de máquina', 'Capacitación del personal', 'Estandarización de métodos', 'Inspección automatizada'],
            key='actions',
            disabled=not can('mejorar'),
        )
        st.caption('Las acciones son hipótesis de mejora; deben verificarse mediante nuevas mediciones.')
        f = st.file_uploader('Cargar mediciones posteriores a la mejora', type=['csv', 'xlsx'], key='after_file', disabled=not can('mejorar'))
        if f and valid and can('mejorar'):
            try:
                tab = read_table(f)
                a = st.selectbox('Columna de mediciones posteriores', list(tab.columns), key='after_col')
                y = numeric(tab[a])
                if len(y) >= 2:
                    before = resumen(x, li, ls)
                    after = resumen(y, li, ls)
                    st.dataframe(
                        pd.DataFrame(
                            {
                                'Indicador': ['N', 'Media', 'Desviación poblacional', 'Conformidad (%)'],
                                'Antes': [before['n'], before['media'], before['sigma'], before['porcentaje']],
                                'Después': [after['n'], after['media'], after['sigma'], after['porcentaje']],
                            }
                        ),
                        hide_index=True,
                        use_container_width=True,
                    )
                    st.metric('Cambio de conformidad', f"{after['porcentaje'] - before['porcentaje']:+.2f} puntos porcentuales")
                else:
                    st.warning('Se necesitan al menos dos mediciones posteriores.')
            except Exception as e:
                st.error(f'No se pudo leer el archivo: {e}')
        if can('controlar'):
            st.button('Continuar a Controlar →', type='primary', on_click=navigate, args=('Controlar',))

    else:
        st.header('05 / Controlar el proceso')
        st.radio('Frecuencia de seguimiento', ['Cada turno', 'Diario', 'Semanal', 'Mensual'], key='follow', disabled=not can('controlar'))
        st.selectbox('Responsable', ['Responsable de calidad', 'Supervisor de producción', 'Técnico de mantenimiento', 'Operador'], key='owner', disabled=not can('controlar'))
        st.write('**Plan de control**')
        st.write(f"{st.session_state.follow} · {st.session_state.owner}")
        if valid:
            fig, l, u, bad = control(x)
            st.plotly_chart(fig, use_container_width=True)
            st.caption('Carta I preliminar: para monitoreo futuro, validar una línea base cronológica y mantener sus límites fijos. El ejemplo usa orden ficticio.')
        lines = [
            'INFORME DMAIC PRO',
            f'Proceso: {case}',
            f'Problema: {st.session_state.problem}',
            f'Objetivo: {st.session_state.goal}',
            f'Usuario: {st.session_state.current_user["nombre"]} ({st.session_state.current_user["rol"]})',
            f'Fuente: {st.session_state.source_note}',
            f'Especificaciones: {li} a {ls} {unit}',
            f'Acciones: {", ".join(st.session_state.actions) or "No seleccionadas"}',
            f'Control: {st.session_state.follow}',
            f'Responsable: {st.session_state.owner}',
        ]
        if valid:
            s = resumen(x, li, ls)
            lines += [
                f'Mediciones: {s["n"]}',
                f'Media: {s["media"]:.4f}',
                f'Desviación poblacional: {s["sigma"]:.4f}',
                f'Conformidad observada: {s["porcentaje"]:.2f}%',
            ]
        st.download_button('Descargar informe de resultados', '\n'.join(lines), 'informe_DMAIC.txt', 'text/plain')
        st.button('Volver a Definir', on_click=navigate, args=('Definir',))

    st.divider()
    st.caption('DMAIC PRO · Proyecto académico · Los datos y usuarios agregados se conservan solo durante la sesión actual.')


ensure_state()
inject_css()

if not st.session_state.authenticated:
    login_view()
else:
    app_body()
