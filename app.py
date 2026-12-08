import streamlit as st
import pandas as pd
import numpy as np
from estadistica import resumen, pareto, histograma, gauss, control, dispersion, numeric

st.set_page_config(page_title='DMAIC PRO',page_icon='📊',layout='wide')
STAGES=['Definir','Medir','Analizar','Mejorar','Controlar']
GRAPHS=['Pareto','Histograma','Campana de Gauss','Carta de control I','Dispersión']
CASES={'Envasado de aceite (caso académico)':(990.,1010.,1000.,'mL'),'Control dimensional de piezas':(49.5,50.5,50.,'mm'),'Tiempo de ensamblaje':(55.,65.,60.,'s'),'Otro proceso':(0.,100.,50.,'unidades')}

def demo(case):
    li,ls,target,_=CASES[case]; rng=np.random.default_rng(42)
    x=np.repeat([982,987,992,997,1002,1007,1012,1017],[2,5,12,25,30,17,7,2]).astype(float)
    rng.shuffle(x)
    names=['Llenado insuficiente','Tapado incorrecto','Etiquetado defectuoso','Envase deformado','Fugas']
    if case!='Envasado de aceite (caso académico)':
        x=np.round(rng.normal(target,(ls-li)/3,100),3); names=['Fuera de tolerancia','Ajuste incorrecto','Daño superficial','Falla de inspección','Otros']
    return pd.DataFrame({'Medición':x}),pd.DataFrame({'Defecto':names,'Frecuencia':[42,31,24,15,8]}),pd.DataFrame({'X':np.arange(20,80,5),'Y':np.round(target+(np.arange(20,80,5)-47.5)*(ls-li)/60+rng.normal(0,(ls-li)/12,12),3)})

def reset(case):
    x,d,p=demo(case); li,ls,t,u=CASES[case]
    st.session_state.update(case=case,med=x,defects=d,pairs=p,li=li,ls=ls,target=t,unit=u,total=2000,source_note='Ejemplo simulado. Para aceite, las mediciones se reconstruyen con marcas de clase y orden ficticio; los pares X/Y son un ejemplo independiente.',revision=st.session_state.get('revision',0)+1)

if 'case' not in st.session_state: reset(next(iter(CASES)))
if 'stage' not in st.session_state: st.session_state.stage='Definir'
if 'problem' not in st.session_state: st.session_state.problem='Variabilidad de las mediciones'
if 'goal' not in st.session_state: st.session_state.goal='Reducir la variabilidad'
if 'selected' not in st.session_state: st.session_state.selected=GRAPHS.copy()
if 'actions' not in st.session_state: st.session_state.actions=[]
if 'follow' not in st.session_state: st.session_state.follow='Cada turno'
if 'owner' not in st.session_state: st.session_state.owner='Responsable de calidad'

# Conservar valores de widgets cuando se navega a otra etapa.
for k in ['problem','goal','li','ls','target','unit','total','selected','actions','follow','owner']:
    st.session_state[k]=st.session_state[k]

def navigate(stage): st.session_state.stage=stage

def read_table(file):
    if file.name.lower().endswith('.csv'): return pd.read_csv(file,sep=None,engine='python')
    return pd.read_excel(file)

def fmt(v): return 'No definido' if v is None else f'{v:.2f}'

st.sidebar.title('DMAIC PRO')
st.sidebar.caption('Control estadístico · Ingeniería Mecatrónica')
st.sidebar.radio('Etapas del proyecto',STAGES,key='stage')
st.sidebar.divider()
st.sidebar.info('Datos de ejemplo académicos y simulados; no representan indicadores reales de Alicorp.')
st.title('DMAIC PRO')
st.caption('Laboratorio estadístico interactivo · Selecciona opciones, ingresa datos y analiza resultados.')
for i,col in enumerate(st.columns(5)):
    with col:
        st.button(f'{STAGES[i][0]} · {STAGES[i]}',key=f'nav{i}',use_container_width=True,type='primary' if st.session_state.stage==STAGES[i] else 'secondary',on_click=navigate,args=(STAGES[i],))
st.progress((STAGES.index(st.session_state.stage)+1)/5)
st.divider()
case=st.session_state.case; unit=st.session_state.unit; rev=st.session_state.revision
stage=st.session_state.stage
x=numeric(st.session_state.med['Medición']); li=st.session_state.li; ls=st.session_state.ls
valid=len(x)>=2 and li<ls

if stage=='Definir':
    st.header('01 / Definir el proyecto')
    st.write('Selecciona un caso de estudio y el objetivo de calidad.')
    choice=st.selectbox('Proceso industrial',list(CASES),index=list(CASES).index(case))
    if choice!=case: st.warning('Cambiar de caso sustituye los datos actuales por un ejemplo simulado.'); st.button('Aplicar caso seleccionado',on_click=reset,args=(choice,))
    st.radio('Problema principal',['Variabilidad de las mediciones','Defectos de producción','Incumplimiento de especificaciones','Fallas de maquinaria'],key='problem')
    st.radio('Objetivo del proyecto',['Reducir la variabilidad','Reducir unidades defectuosas','Aumentar la conformidad','Mejorar la estabilidad'],key='goal')
    st.button('Continuar a Medir →',type='primary',on_click=navigate,args=('Medir',))

elif stage=='Medir':
    st.header('02 / Medir el proceso')
    st.write('Carga un ejemplo, edita las tablas o importa tus propios datos.')
    st.button('Restablecer datos de ejemplo',on_click=reset,args=(case,))
    st.caption(st.session_state.source_note)
    c1,c2,c3,c4=st.columns(4)
    c1.number_input('Límite inferior (LIE)',key='li'); c2.number_input('Objetivo nominal',key='target'); c3.number_input('Límite superior (LSE)',key='ls'); c4.selectbox('Unidad',['mL','mm','s','unidades','kg','V','A'],key='unit')
    if not st.session_state.li<st.session_state.ls: st.error('El límite inferior debe ser menor que el superior.')
    t1,t2,t3=st.tabs(['Mediciones individuales','Frecuencia de defectos','Pares X / Y'])
    with t1:
        f=st.file_uploader('Importar CSV o Excel',type=['csv','xlsx'],key='med_file')
        if f:
            try:
                tab=read_table(f); col=st.selectbox('Columna con mediciones',list(tab.columns))
                if st.button('Usar mediciones importadas'):
                    a=numeric(tab[col]); st.session_state.med=pd.DataFrame({'Medición':a}); st.session_state.source_note=f'Archivo importado: {len(a)} valores numéricos; {len(tab)-len(a)} filas omitidas. Conservar orden real para la carta de control.'; st.session_state.revision+=1; st.rerun()
            except Exception as e: st.error(f'No se pudo leer el archivo: {e}')
        edited=st.data_editor(st.session_state.med,key=f'med{rev}',num_rows='dynamic',use_container_width=True,column_config={'Medición':st.column_config.NumberColumn('Medición',required=True)})
        if st.button('Guardar mediciones'):
            st.session_state.med=pd.DataFrame({'Medición':numeric(edited['Medición'])}); st.session_state.source_note='Mediciones editadas manualmente. Verifica que el orden corresponda al proceso real.'; st.session_state.revision+=1; st.rerun()
        st.caption('Pulsa Guardar mediciones antes de continuar. Puedes pegar columnas de Excel en la tabla.')
    with t2:
        st.number_input('Unidades inspeccionadas',min_value=1,step=1,key='total')
        st.caption('Registra un solo defecto principal por unidad para calcular el porcentaje de unidades defectuosas.')
        f=st.file_uploader('Importar frecuencias CSV o Excel',type=['csv','xlsx'],key='def_file')
        if f:
            try:
                tab=read_table(f); a=st.selectbox('Columna de categorías',list(tab.columns),key='def_a'); b=st.selectbox('Columna de frecuencias',list(tab.columns),key='def_b')
                if st.button('Usar frecuencias importadas'):
                    vals=pd.to_numeric(tab[b],errors='coerce'); good=vals.notna() & np.isfinite(vals) & (vals>=0) & (vals%1==0) & tab[a].notna()
                    if not good.all() or a==b: st.error('Selecciona columnas distintas, con nombres y frecuencias enteras no negativas.')
                    else: st.session_state.defects=pd.DataFrame({'Defecto':tab[a].astype(str),'Frecuencia':vals.astype(int)}); st.session_state.revision+=1; st.rerun()
            except Exception as e: st.error(f'No se pudo leer el archivo: {e}')
        edited=st.data_editor(st.session_state.defects,key=f'def{rev}',num_rows='dynamic',use_container_width=True,column_config={'Frecuencia':st.column_config.NumberColumn('Frecuencia',min_value=0,step=1,required=True),'Defecto':st.column_config.TextColumn('Defecto',required=True)})
        if st.button('Guardar defectos'):
            d=edited.dropna(subset=['Defecto','Frecuencia']).copy(); d['Frecuencia']=pd.to_numeric(d.Frecuencia,errors='coerce')
            if d.Frecuencia.isna().any() or (d.Frecuencia<0).any() or (d.Frecuencia%1!=0).any(): st.error('Usa frecuencias enteras no negativas.')
            else: st.session_state.defects=d; st.session_state.revision+=1; st.rerun()
    with t3:
        st.caption('Datos emparejados, por ejemplo velocidad y volumen. Independientes de la tabla de mediciones individuales.')
        edited=st.data_editor(st.session_state.pairs,key=f'pairs{rev}',num_rows='dynamic',use_container_width=True,column_config={k:st.column_config.NumberColumn(k,required=True) for k in ['X','Y']})
        if st.button('Guardar pares X/Y'):
            st.session_state.pairs=edited.apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan).dropna(); st.session_state.revision+=1; st.rerun()
    st.button('Continuar a Analizar →',type='primary',on_click=navigate,args=('Analizar',))

elif stage=='Analizar':
    st.header('03 / Analizar los datos')
    if valid:
        s=resumen(x,li,ls)
        for col,(name,value) in zip(st.columns(4),[('Mediciones',s['n']),('Media',f"{s['media']:.2f} {unit}"),('Desv. poblacional',f"{s['sigma']:.2f} {unit}"),('Conformidad observada',f"{s['porcentaje']:.1f}%")]): col.metric(name,value)
        st.caption(f"Varianza poblacional: {s['varianza']:.4f} {unit}² · Mediana: {s['mediana']:.2f} {unit} · Probabilidad normal estimada: {fmt(s['normal'])}%")
        st.caption('Pp/Ppk descriptivos con desviación muestral global: '+fmt(s['cp'])+' / '+fmt(s['cpk'])+'. Interpretar capacidad solo si el proceso es estable y el modelo apropiado.')
    else: st.warning('Para los gráficos de medición necesitas dos o más valores y LIE < LSE.')
    d=st.session_state.defects; total=int(d.Frecuencia.sum()); inspected=st.session_state.total
    if total<=inspected: st.write(f'Inspección por atributos: **{total} / {inspected}** unidades defectuosas ({100*total/inspected:.2f}%).')
    else: st.warning('La suma de defectos supera las unidades inspeccionadas; no se calcula el porcentaje de unidades defectuosas.')
    st.multiselect('Selecciona los gráficos (mínimo 3)',GRAPHS,key='selected')
    if len(st.session_state.selected)<3: st.warning('Selecciona al menos tres gráficos para el trabajo final.')
    for i,g in enumerate(st.session_state.selected):
        st.subheader(g)
        if g=='Pareto':
            if total>0:
                fig,dd=pareto(d); st.plotly_chart(fig,use_container_width=True,key=f'g{i}'); k=int(np.searchsorted(dd.Acumulado.to_numpy(),80))+1; st.info(f'Prioriza: {", ".join(dd.Defecto.iloc[:k])}. Acumulan {dd.Acumulado.iloc[k-1]:.2f}% de los defectos.')
            else: st.warning('Registra frecuencias positivas para construir Pareto.')
        elif g=='Dispersión':
            p=st.session_state.pairs
            if len(p)>=2:
                fig,r=dispersion(p.X.to_numpy(),p.Y.to_numpy()); st.plotly_chart(fig,use_container_width=True,key=f'g{i}'); st.caption('Correlación de Pearson: '+fmt(r)+'. Correlación no implica causalidad.')
            else: st.warning('Ingresa al menos dos pares X/Y.')
        elif valid:
            if g=='Histograma': st.plotly_chart(histograma(x,li,ls),use_container_width=True,key=f'g{i}')
            elif g=='Campana de Gauss':
                fig=gauss(x,li,ls)
                if fig is None: st.warning('La desviación es cero; no se puede ajustar una densidad normal.')
                else: st.plotly_chart(fig,use_container_width=True,key=f'g{i}'); st.caption('Modelo teórico; no demuestra normalidad.')
            else:
                fig,l,u,bad=control(x); st.plotly_chart(fig,use_container_width=True,key=f'g{i}'); st.caption(f'LCI: {l:.2f} · LCS: {u:.2f} · Puntos fuera: {bad}. Límites por rango móvil medio, distintos de especificaciones. El orden debe ser cronológico; el ejemplo tiene orden ficticio.')
    st.download_button('Descargar mediciones CSV',st.session_state.med.to_csv(index=False),'mediciones.csv','text/csv')
    st.button('Continuar a Mejorar →',type='primary',on_click=navigate,args=('Mejorar',))

elif stage=='Mejorar':
    st.header('04 / Mejorar el proceso')
    st.multiselect('Selecciona las acciones propuestas',['Calibración de sensores','Mantenimiento preventivo','Ajuste de parámetros de máquina','Capacitación del personal','Estandarización de métodos','Inspección automatizada'],key='actions')
    st.caption('Las acciones son hipótesis de mejora; deben verificarse mediante nuevas mediciones.')
    f=st.file_uploader('Cargar mediciones posteriores a la mejora',type=['csv','xlsx'],key='after_file')
    if f and valid:
        try:
            tab=read_table(f); a=st.selectbox('Columna de mediciones posteriores',list(tab.columns),key='after_col'); y=numeric(tab[a])
            if len(y)>=2:
                before=resumen(x,li,ls); after=resumen(y,li,ls)
                st.dataframe(pd.DataFrame({'Indicador':['N','Media','Desviación poblacional','Conformidad (%)'],'Antes':[before['n'],before['media'],before['sigma'],before['porcentaje']],'Después':[after['n'],after['media'],after['sigma'],after['porcentaje']]}),hide_index=True,use_container_width=True)
                st.metric('Cambio de conformidad',f"{after['porcentaje']-before['porcentaje']:+.2f} puntos porcentuales")
            else: st.warning('Se necesitan al menos dos mediciones posteriores.')
        except Exception as e: st.error(f'No se pudo leer el archivo: {e}')
    st.button('Continuar a Controlar →',type='primary',on_click=navigate,args=('Controlar',))

else:
    st.header('05 / Controlar el proceso')
    st.radio('Frecuencia de seguimiento',['Cada turno','Diario','Semanal','Mensual'],key='follow')
    st.selectbox('Responsable',['Responsable de calidad','Supervisor de producción','Técnico de mantenimiento','Operador'],key='owner')
    st.write('**Plan de control**'); st.write(f"{st.session_state.follow} · {st.session_state.owner}")
    if valid:
        fig,l,u,bad=control(x); st.plotly_chart(fig,use_container_width=True); st.caption('Carta I preliminar: para monitoreo futuro, validar una línea base cronológica y mantener sus límites fijos. El ejemplo usa orden ficticio.')
    lines=['INFORME DMAIC PRO',f'Proceso: {case}',f'Problema: {st.session_state.problem}',f'Objetivo: {st.session_state.goal}',f'Fuente: {st.session_state.source_note}',f'Especificaciones: {li} a {ls} {unit}',f'Acciones: {", ".join(st.session_state.actions) or "No seleccionadas"}',f'Control: {st.session_state.follow}',f'Responsable: {st.session_state.owner}']
    if valid:
        s=resumen(x,li,ls); lines+= [f'Mediciones: {s["n"]}',f'Media: {s["media"]:.4f}',f'Desviación poblacional: {s["sigma"]:.4f}',f'Conformidad observada: {s["porcentaje"]:.2f}%']
    st.download_button('Descargar informe de resultados','\n'.join(lines),'informe_DMAIC.txt','text/plain')
    st.button('Volver a Definir',on_click=navigate,args=('Definir',))
st.divider(); st.caption('DMAIC PRO · Proyecto académico · Los datos y cambios se conservan durante la sesión, no en una base de datos.')
