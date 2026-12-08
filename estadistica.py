"""Cálculos y gráficos para DMAIC PRO."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy.stats import norm, linregress

BLUE='#167c9c'; ORANGE='#e38b38'; RED='#d65359'; GREEN='#149378'

def numeric(values):
    a=pd.to_numeric(pd.Series(values),errors='coerce').to_numpy(dtype=float)
    return a[np.isfinite(a)]

def resumen(x, li, ls):
    x=numeric(x)
    if len(x)<2 or not li<ls: raise ValueError('Se necesitan al menos dos mediciones y límites válidos.')
    m=float(np.mean(x)); s=float(np.std(x,ddof=1)); v=float(np.var(x)); sd=float(np.sqrt(v))
    ok=int(np.sum((x>=li)&(x<=ls)))
    return dict(n=len(x),media=m,mediana=float(np.median(x)),varianza=v,sigma=sd,s=s,conformes=ok,porcentaje=100*ok/len(x),cp=(ls-li)/(6*s) if s else None,cpk=min(ls-m,m-li)/(3*s) if s else None,normal=100*(norm.cdf(ls,m,sd)-norm.cdf(li,m,sd)) if sd else None)

def base(fig,x,y):
    fig.update_layout(template='plotly_white',height=370,margin=dict(l=45,r=40,t=25,b=45),xaxis_title=x,yaxis_title=y,hovermode='closest',legend=dict(orientation='h',y=1.13))
    return fig

def pareto(df):
    d=df.groupby('Defecto',as_index=False)['Frecuencia'].sum().sort_values('Frecuencia',ascending=False)
    d=d[d.Frecuencia>0].copy(); d['Acumulado']=100*d.Frecuencia.cumsum()/d.Frecuencia.sum()
    f=make_subplots(specs=[[{'secondary_y':True}]])
    f.add_trace(go.Bar(x=d.Defecto,y=d.Frecuencia,name='Frecuencia',marker_color=BLUE),secondary_y=False)
    f.add_trace(go.Scatter(x=d.Defecto,y=d.Acumulado,mode='lines+markers',name='% acumulado',line=dict(color=ORANGE,width=3)),secondary_y=True)
    f.add_trace(go.Scatter(x=d.Defecto,y=[80]*len(d),mode='lines',name='80 %',line=dict(color=RED,dash='dash')),secondary_y=True)
    base(f,'Tipo de defecto','Frecuencia'); f.update_yaxes(title_text='Acumulado (%)',range=[0,105],secondary_y=True)
    return f,d

def histograma(x,li,ls):
    f=go.Figure(go.Histogram(x=x,marker_color=BLUE,nbinsx=max(3,min(25,int(np.ceil(np.sqrt(len(x))))))))
    for v,c in [(li,'LIE'),(ls,'LSE')]: f.add_vline(x=v,line_dash='dash',line_color=RED,annotation_text=c)
    return base(f,'Medición','Frecuencia')

def gauss(x,li,ls):
    m=np.mean(x); s=np.std(x)
    if s==0: return None
    z=np.linspace(min(m-4*s,li),max(m+4*s,ls),401)
    z2=np.linspace(li,ls,200)
    f=go.Figure(); f.add_trace(go.Scatter(x=z2,y=norm.pdf(z2,m,s),fill='tozeroy',name='Dentro de especificación',line=dict(color=GREEN)))
    f.add_trace(go.Scatter(x=z,y=norm.pdf(z,m,s),name='Normal ajustada',line=dict(color=BLUE,width=3)))
    for v,c in [(li,'LIE'),(ls,'LSE')]: f.add_vline(x=v,line_dash='dash',line_color=RED,annotation_text=c)
    return base(f,'Medición','Densidad de probabilidad')

def control(x):
    m=float(np.mean(x)); mr=float(np.mean(np.abs(np.diff(x)))); s=mr/1.128; l=m-3*s; u=m+3*s
    bad=(x<l)|(x>u); ids=np.arange(1,len(x)+1)
    f=go.Figure(go.Scatter(x=ids,y=x,mode='lines+markers',name='Mediciones',line=dict(color=BLUE),marker=dict(color=np.where(bad,RED,BLUE),size=7)))
    for v,c,col in [(m,'LC',GREEN),(l,'LCI',RED),(u,'LCS',RED)]: f.add_hline(y=v,line_color=col,line_dash='dash',annotation_text=c)
    return base(f,'Orden de medición','Valor'),l,u,int(bad.sum())

def dispersion(x,y):
    f=go.Figure(go.Scatter(x=x,y=y,mode='markers',name='Observaciones',marker=dict(color=BLUE,size=9)))
    r=None
    if len(x)>1 and np.ptp(x)>0 and np.ptp(y)>0:
        q=linregress(x,y); r=q.rvalue; a=np.array([min(x),max(x)])
        f.add_trace(go.Scatter(x=a,y=q.intercept+q.slope*a,mode='lines',name='Regresión',line=dict(color=ORANGE)))
    return base(f,'Variable X','Variable Y'),r
