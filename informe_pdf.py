"""PDF de un análisis DMAIC; no utiliza navegador ni claves de Supabase."""
from io import BytesIO
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from xml.sax.saxutils import escape
import json
import numpy as np
import pandas as pd
from scipy.stats import norm, linregress
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.ticker import MaxNLocator
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, KeepTogether
from estadistica import resumen, numeric

GRAPHS = ['Pareto','Histograma','Campana de Gauss','Carta de control I','Dispersión']
BLUE='#167c9c'; RED='#b6384d'; GREEN='#13806f'; ORANGE='#b86420'



try:
    HORA_PERU = ZoneInfo('America/Lima')
except ZoneInfoNotFoundError:
    # Windows sin base IANA: Perú usa UTC-5 para las fechas actuales.
    HORA_PERU = timezone(timedelta(hours=-5))


def fecha_peru(fecha=None):
    """Convierte una fecha de Supabase (UTC/ISO 8601) a hora peruana."""
    try:
        if fecha is None:
            instante = datetime.now(timezone.utc)
        elif isinstance(fecha, datetime):
            instante = fecha
        else:
            instante = datetime.fromisoformat(str(fecha).replace('Z', '+00:00'))
        if instante.tzinfo is None:
            instante = instante.replace(tzinfo=timezone.utc)
        return instante.astimezone(HORA_PERU).strftime('%d/%m/%Y %H:%M:%S')
    except (ValueError, TypeError, OverflowError):
        return 'Fecha no disponible'

def snapshot(x, defects, pairs, li, ls, unit, selected, total):
    d=defects[['Defecto','Frecuencia']].copy()
    d['Frecuencia']=pd.to_numeric(d['Frecuencia'],errors='coerce')
    d=d[d['Defecto'].notna() & np.isfinite(d['Frecuencia']) & (d['Frecuencia']>=0)]
    d['Defecto']=d['Defecto'].astype(str)
    p=pairs[['X','Y']].apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan).dropna()
    data={'version':1,'x':numeric(x).tolist(),'defects':d.to_dict('records'),'pairs':p.to_numpy(dtype=float).tolist(),
          'li':float(li),'ls':float(ls),'unit':str(unit),'selected':[g for g in GRAPHS if g in selected], 'total':int(total)}
    # Prevent unexpectedly large API requests. Do not silently sample or truncate.
    if len(json.dumps(data,allow_nan=False).encode('utf-8'))>1_500_000:
        raise ValueError('El análisis supera el tamaño máximo de exportación (1,5 MB de datos).')
    return data


def plots(data):
    x=numeric(data['x']); li=float(data['li']); ls=float(data['ls']); unit=str(data['unit'])
    valid=len(x)>=2 and li<ls
    for name in data['selected']:
        f=Figure(figsize=(7.2,3.0),dpi=150,layout='constrained'); FigureCanvasAgg(f); ax=f.subplots()
        ax.grid(axis='y',alpha=.18); ax.set_axisbelow(True)
        note=''; ax.set_title(name,loc='left',fontweight='bold',fontsize=12)
        if name=='Pareto':
            d=pd.DataFrame(data['defects'],columns=['Defecto','Frecuencia']); d=d.groupby('Defecto')['Frecuencia'].sum().sort_values(ascending=False); d=d[d>0]
            if d.empty: yield name,None,'No hay frecuencias positivas.'; continue
            k=np.arange(len(d)); ax.bar(k,d.values,color=BLUE); ax.set_xticks(k,[str(t)[:40] for t in d.index],rotation=25,ha='right',fontsize=8); ax.set_ylabel('Frecuencia')
            a=ax.twinx(); a.plot(k,100*d.cumsum()/d.sum(),color=ORANGE,marker='o'); a.axhline(80,color=RED,ls='--'); a.set_ylim(0,105); a.set_ylabel('Acumulado (%)'); note=f'Defectos registrados: {d.sum():g}. Las barras muestran frecuencias; la línea, porcentaje acumulado.'
        elif name=='Dispersión':
            p=np.asarray(data['pairs'],dtype=float)
            if p.size<4: yield name,None,'Se requieren dos pares X/Y.'; continue
            p=p.reshape(-1,2); a,b=p.T; ax.scatter(a,b,color=BLUE,s=22); ax.set(xlabel='Variable X',ylabel='Variable Y')
            if np.ptp(a)>0 and np.ptp(b)>0:
                q=linregress(a,b); t=np.array([a.min(),a.max()]); ax.plot(t,q.intercept+q.slope*t,color=ORANGE); note=f'Correlación de Pearson: {q.rvalue:.3f}. Correlación no implica causalidad.'
            else: note='Correlación no definida para variables constantes.'
        elif not valid:
            yield name,None,'Se requieren dos mediciones y límites válidos.'; continue
        elif name=='Histograma':
            ax.hist(x,bins=max(3,min(25,int(np.ceil(np.sqrt(len(x)))))),color=BLUE,edgecolor='white'); ax.set(xlabel=f'Medición ({unit})',ylabel='Frecuencia'); note='Distribución de las mediciones. Líneas rojas: límites de especificación.'
            for v in (li,ls): ax.axvline(v,color=RED,ls='--')
        elif name=='Campana de Gauss':
            m=x.mean(); s=x.std()
            if s==0: yield name,None,'No se puede ajustar una normal con desviación cero.'; continue
            t=np.linspace(min(m-4*s,li),max(m+4*s,ls),401); y=norm.pdf(t,m,s); ax.plot(t,y,color=BLUE); ax.fill_between(t,y,where=(t>=li)&(t<=ls),color=GREEN,alpha=.25); ax.set(xlabel=f'Medición ({unit})',ylabel='Densidad')
            for v in (li,ls): ax.axvline(v,color=RED,ls='--')
            note='Modelo normal teórico; no demuestra normalidad.'
        elif name=='Carta de control I':
            m=x.mean(); s=np.abs(np.diff(x)).mean()/1.128; l=m-3*s; u=m+3*s; ids=np.arange(1,len(x)+1); bad=(x<l)|(x>u)
            ax.plot(ids,x,color=BLUE,marker='o',ms=2.5,lw=1); ax.scatter(ids[bad],x[bad],color=RED,s=18,zorder=4)
            for v,c,label in [(m,GREEN,'LC'),(l,RED,'LCI'),(u,RED,'LCS')]: ax.axhline(v,color=c,ls='--',label=label)
            ax.legend(loc='best',fontsize=8,ncol=3); ax.set(xlabel='Orden de medición',ylabel=f'Valor ({unit})'); ax.xaxis.set_major_locator(MaxNLocator(integer=True)); note=f'LCI: {l:.3f}; LCS: {u:.3f}; puntos fuera: {bad.sum()}. Carta preliminar; requiere orden cronológico real.'
        else: continue
        buf=BytesIO(); f.savefig(buf,format='png',dpi=150); buf.seek(0); yield name,buf,note


def crear_pdf(texto, data=None, fecha=None):
    out=BytesIO(); styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='ReportTitle',fontName='Helvetica-Bold',fontSize=23,leading=27,textColor=colors.HexColor('#123b56'),spaceAfter=12))
    styles.add(ParagraphStyle(name='ReportBody',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=6,textColor=colors.HexColor('#24394a')))
    styles.add(ParagraphStyle(name='ReportNote',fontName='Helvetica',fontSize=9,leading=12,textColor=colors.HexColor('#465966'),spaceAfter=8))
    doc=SimpleDocTemplate(out,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=55,bottomMargin=48,title='Informe estadístico DMAIC PRO')
    def para(t,style='ReportBody'): return Paragraph(escape(str(t)),styles[style])
    story=[para('Informe estadístico DMAIC','ReportTitle'),para('Control de calidad | Universidad Nacional de Juliaca','ReportNote'),para('Fecha del informe (hora de Perú, UTC-5): '+fecha_peru(fecha),'ReportNote'),Spacer(1,6)]
    for line in str(texto).splitlines():
        if not line.strip() or line.strip()=='INFORME DMAIC PRO': continue
        a,sep,b=line.partition(':')
        story.append(Paragraph('<b>'+escape(a+sep)+'</b>'+escape(b),styles['ReportBody']) if sep else para(line))
    if data is not None:
        x=numeric(data['x']); li=data['li']; ls=data['ls']
        if len(x)>=2 and li<ls:
            s=resumen(x,li,ls); story.extend([para(f"Varianza poblacional: {s['varianza']:.4f} {data['unit']}²"),para(f"Mediana: {s['mediana']:.4f} {data['unit']}")])
        story.append(para('Los gráficos se construyen con los datos y las opciones guardados en este análisis. Los gráficos PDF son estáticos.','ReportNote'))
        if data['selected']:
            story.extend([PageBreak(),para('Gráficos estadísticos','ReportTitle')])
            for i,(name,img,note) in enumerate(plots(data)):
                if i and i%2==0: story.append(PageBreak())
                block=[para(name,'Heading2')]
                if img: block.append(Image(img,width=doc.width,height=doc.width*3/7.2))
                block.extend([para(note,'ReportNote'),Spacer(1,9)]); story.append(KeepTogether(block))
        else: story.append(para('No se seleccionaron gráficos para este análisis.','ReportNote'))
    else: story.append(para('Informe histórico anterior a la actualización: no se conservaron las mediciones ni los gráficos originales. No es posible reconstruirlos a partir del resumen.','ReportNote'))
    def frame(c,d):
        w,h=A4; c.setFillColor(colors.HexColor('#123b56')); c.rect(0,h-31,w,31,fill=1,stroke=0); c.setFillColor(colors.white); c.setFont('Helvetica-Bold',10); c.drawString(42,h-19,'DMAIC PRO  /  CONTROL ESTADÍSTICO'); c.setFillColor(colors.HexColor('#465966')); c.setFont('Helvetica',8); c.drawString(42,25,'Proyecto académico | Ingeniería Mecatrónica'); c.drawRightString(w-42,25,f'Página {d.page}')
    doc.build(story,onFirstPage=frame,onLaterPages=frame); return out.getvalue()
