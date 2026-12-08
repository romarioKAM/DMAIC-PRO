import base64
from html import escape
from conexion import Supabase, APIError, ROLES
from io import StringIO
from informe_pdf import snapshot, crear_pdf, fecha_peru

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
    return u['rol'] if u else None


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
        st.info('Acceso mediante cuentas autorizadas de Supabase. Solicita tu cuenta al administrador.')
    with c2:
        st.subheader('🔐 Iniciar sesión')
        with st.form('login_form', clear_on_submit=True):
            correo = st.text_input('Correo electrónico')
            password = st.text_input('Contraseña', type='password')
            submitted = st.form_submit_button('Ingresar', use_container_width=True, type='primary')
            if submitted:
                try:
                    session = api.login(correo.strip(), password)
                    u = api.active_user(session['access_token'])
                    # No se conservan datos de otra cuenta ni contraseñas.
                    st.session_state.clear()
                    st.session_state.tokens = {'access_token':session['access_token'], 'refresh_token':session['refresh_token']}
                    set_user(u)
                    st.rerun()
                except APIError as e:
                    st.error('Cuenta, contraseña o permiso incorrecto.' if e.status in (400,401,403,422) else 'No se pudo conectar con Supabase. Código: '+str(e.status))


def set_user(u):
    st.session_state.authenticated = True
    st.session_state.current_user = {'id':u['id'], 'usuario':u.get('email',''), 'nombre':(u.get('user_metadata') or {}).get('nombre') or u.get('email',''), 'rol':u['app_metadata']['dmaic_role']}


def logout():
    tokens = st.session_state.get('tokens',{})
    try:
        if tokens.get('access_token'): api.logout(tokens['access_token'])
    except APIError: pass
    st.session_state.clear()


def verify_session():
    tokens = st.session_state.get('tokens')
    if not tokens:
        st.session_state.authenticated = False
        return
    try:
        try:
            u = api.active_user(tokens['access_token'])
        except APIError as e:
            if e.status != 401: raise
            new = api.refresh(tokens['refresh_token'])
            st.session_state.tokens = {'access_token':new['access_token'],'refresh_token':new['refresh_token']}
            u = api.active_user(new['access_token'])
        set_user(u)
    except APIError:
        logout()
        st.warning('Sesión vencida, cuenta sin permiso o conexión no disponible. Vuelve a iniciar sesión.')


def render_topbar():
    u = st.session_state.current_user
    st.sidebar.title('DMAIC PRO')
    st.sidebar.caption('Control estadístico · Ingeniería Mecatrónica')
    st.sidebar.markdown(f"**Usuario:** {u['nombre']}")
    st.sidebar.markdown(f"<span class='role-badge'>{u['rol']}</span>", unsafe_allow_html=True)
    st.sidebar.button('Cerrar sesión', use_container_width=True, on_click=logout)
    st.sidebar.divider()
    st.sidebar.radio('Etapas del proyecto', STAGES + (['Usuarios'] if can('admin') else []) + ['Historial'], key='stage')
    st.sidebar.divider()
    st.sidebar.info('Proyecto académico. Los datos simulados no representan indicadores reales de Alicorp.')

    show_banner('DMAIC PRO', 'Software estadístico con visualización interactiva y acceso por roles')
    h1, h2, h3 = st.columns([1.2, 1.1, 0.9])
    with h1:
        st.markdown(f"<div class='info-card'><h4>👤 Sesión activa</h4><div class='muted'>{escape(str(u['nombre']))} · {u['rol']}</div></div>", unsafe_allow_html=True)
    with h2:
        st.markdown(f"<div class='info-card'><h4>🏭 Caso actual</h4><div class='muted'>{st.session_state.case}</div></div>", unsafe_allow_html=True)
    with h3:
        st.markdown(f"<div class='info-card'><h4>🧭 Etapa</h4><div class='muted'>{st.session_state.stage}</div></div>", unsafe_allow_html=True)


def show_error(e):
    st.error('Operación no completada. Verifica permisos, datos y conexión. Código: '+str(getattr(e,'status','datos inválidos')))


def render_admin_panel():
    if not can('admin'): return
    st.header('🔐 Administración de usuarios')
    st.caption('Los usuarios se guardan en Supabase y pueden ingresar desde cualquier dispositivo.')
    token = st.session_state.tokens['access_token']
    try:
        users = api.list_users(token)
    except APIError as e:
        show_error(e); return
    rows = []
    for u in users:
        meta = u.get('app_metadata') or {}
        rows.append({'Correo':u.get('email'), 'Rol':meta.get('dmaic_role','Sin permiso'), 'Estado':'Desactivado' if meta.get('dmaic_disabled') else 'Sin rol' if not meta.get('dmaic_role') else 'Habilitado'})
    st.metric('Cuentas registradas',len(rows))
    st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    t1,t2 = st.tabs(['Crear cuenta','Modificar / desactivar'])
    with t1:
        with st.form('new_user_form',clear_on_submit=True):
            nombre=st.text_input('Nombre completo')
            correo=st.text_input('Correo electrónico del usuario')
            clave=st.text_input('Contraseña inicial (mínimo 10 caracteres)',type='password')
            rol=st.selectbox('Rol',ROLES,index=2)
            confirmed=st.checkbox('He comprobado que el correo pertenece al usuario y le entregaré sus credenciales por un canal privado.')
            if st.form_submit_button('Crear usuario',type='primary'):
                if not confirmed: st.error('Confirma primero el correo.')
                else:
                    try:
                        api.create_user(token,correo,nombre,clave,rol)
                        st.session_state.notice='Cuenta creada en Supabase. Ya puede ingresar desde otro dispositivo.'
                        st.rerun()
                    except (APIError,ValueError) as e: show_error(e)
    with t2:
        options={u['id']:u for u in users if u['id'] != st.session_state.current_user['id']}
        if not options: st.info('No hay otras cuentas para modificar.')
        else:
            uid=st.selectbox('Cuenta',list(options),format_func=lambda k:options[k].get('email') or k)
            meta=options[uid].get('app_metadata') or {}
            with st.form('edit_'+uid):
                role=st.selectbox('Rol autorizado',ROLES,index=ROLES.index(meta['dmaic_role']) if meta.get('dmaic_role') in ROLES else 3)
                disabled=st.checkbox('Desactivar acceso',value=bool(meta.get('dmaic_disabled')))
                if st.form_submit_button('Guardar cambios'):
                    try:
                        api.modify_user(token,uid,role,disabled)
                        st.session_state.notice='Cuenta actualizada.'
                        st.rerun()
                    except APIError as e: show_error(e)


def render_history():
    st.header('📚 Historial de informes')
    st.caption('Últimos 100 informes guardados. El administrador ve todos; los demás, únicamente los propios.')
    try:
        rows=api.reports(st.session_state.tokens['access_token'])
        if not rows: st.info('Todavía no hay informes guardados.'); return
        historial = pd.DataFrame(rows)[['creado','proceso','usuario_id']].copy()
        historial['creado'] = historial['creado'].map(fecha_peru)
        historial = historial.rename(columns={'creado':'Fecha y hora (Perú)','proceso':'Proceso','usuario_id':'Usuario ID'})
        st.dataframe(historial,hide_index=True,use_container_width=True)
        index=st.selectbox('Consultar informe',range(len(rows)),format_func=lambda i:fecha_peru(rows[i]['creado'])+' · '+rows[i]['proceso'])
        st.text(rows[index]['informe'])
        if can('mejorar'):
            row=rows[index]
            datos=api.report_data(st.session_state.tokens['access_token'],row['id'])
            if datos is None: st.info('Este informe antiguo solo contiene texto. No se guardaron sus gráficos originales.')
            if st.button('Preparar PDF del informe guardado'):
                try:
                    st.session_state.pdf_history=(row['id'],crear_pdf(row['informe'],datos,row['creado']))
                except Exception:
                    st.error('No se pudo generar el PDF de este informe.')
            pdf=st.session_state.get('pdf_history')
            if pdf and pdf[0]==row['id']:
                st.download_button('Descargar informe guardado (PDF)',pdf[1],'informe_DMAIC.pdf','application/pdf')
    except APIError as e:
        st.info('Si aún no configuraste el historial, ejecuta historial.sql en Supabase. Los usuarios funcionan independientemente.')
        show_error(e)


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

    if stage == 'Usuarios' and not can('admin'):
        st.session_state.stage='Definir'
        st.rerun()
    render_topbar()
    if st.session_state.get('notice'): st.success(st.session_state.pop('notice'))
    if stage == 'Usuarios':
        render_admin_panel(); return
    if stage == 'Historial':
        render_history(); return
    render_stage_buttons()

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
        if can('mejorar'): st.download_button('Descargar mediciones CSV', st.session_state.med.to_csv(index=False), 'mediciones.csv', 'text/csv')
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
        if can('editar') and valid:
            if st.button('Guardar informe en la nube',type='primary'):
                try:
                    datos=snapshot(x,st.session_state.defects,st.session_state.pairs,li,ls,unit,st.session_state.selected,st.session_state.total)
                    api.save_report(st.session_state.tokens['access_token'],case,'\n'.join(lines),datos)
                    st.success('Informe guardado en Supabase.')
                except APIError as e: show_error(e)
                except ValueError as e: st.error(str(e))
        if can('mejorar') and valid:
            st.caption('El PDF incluye los gráficos seleccionados en Analizar. Si cambias los datos, vuelve a prepararlo.')
            try:
                datos=snapshot(x,st.session_state.defects,st.session_state.pairs,li,ls,unit,st.session_state.selected,st.session_state.total)
                import hashlib, json
                texto='\n'.join(lines)
                firma=hashlib.sha256(json.dumps([texto,datos],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                if st.button('Preparar informe PDF con gráficos'):
                    try:
                        st.session_state.pdf_actual=(firma,crear_pdf(texto,datos))
                    except Exception:
                        st.error('No se pudo generar el PDF. Verifica los datos y vuelve a intentarlo.')
                pdf=st.session_state.get('pdf_actual')
                if pdf and pdf[0]==firma:
                    st.download_button('Descargar informe PDF',pdf[1],'informe_DMAIC.pdf','application/pdf')
            except ValueError as e: st.error(str(e))
        st.button('Volver a Definir', on_click=navigate, args=('Definir',))

    st.divider()
    st.caption('DMAIC PRO · Proyecto académico · Cuentas e informes guardados en Supabase. Las mediciones de trabajo se conservan en la sesión hasta guardar el informe.')


# No se usa caché global para sesiones ni credenciales de usuarios.
try:
    api = Supabase(st.secrets['supabase'])
except Exception:
    st.error('Configura la sección [supabase] en los Secretos de Streamlit. No incluyas las claves en GitHub.')
    st.stop()

inject_css()
verify_session()
ensure_state()
if not st.session_state.authenticated:
    login_view()
else:
    # Evita que Streamlit elimine valores al cambiar entre páginas.
    for key in ['problem','goal','li','ls','target','unit','total','selected','actions','follow','owner']:
        st.session_state[key] = st.session_state[key]
    app_body()
