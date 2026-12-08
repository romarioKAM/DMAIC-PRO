"""Ilustraciones vectoriales originales y estilos accesibles. Sin servicios externos."""
import base64
from html import escape
import streamlit as st

CSS = '''<style>
[data-testid="stMainBlockContainer"]{max-width:1440px;padding-top:2rem;}
[data-testid="stSidebar"]{border-right:1px solid #7896a62b;}
.stButton>button,.stDownloadButton>button{border-radius:12px;font-weight:650;transition:transform .18s ease,box-shadow .18s ease;}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-2px);box-shadow:0 5px 14px #168e9133;}
.dmaic-hero{display:grid;grid-template-columns:1.15fr 1fr;align-items:center;gap:1rem;overflow:hidden;position:relative;border:1px solid #297d8b;border-radius:24px;background:linear-gradient(115deg,#102438,#123a51 60%,#0c655f);color:#f1f8ff;padding:1.7rem 2rem;margin-bottom:1rem;min-height:200px;}
.dmaic-hero h1{font-size:clamp(1.9rem,4vw,3.2rem);line-height:1.1;letter-spacing:-.04em;margin:.4rem 0;color:#fff!important;padding:0;}
.dmaic-hero p{color:#d9ebf5!important;margin:.4rem 0;line-height:1.5;}
.dmaic-eyebrow{font-size:.72rem;font-weight:750;letter-spacing:.14em;color:#a1efe1;text-transform:uppercase;}
.dmaic-chip{display:inline-block;border:1px solid #a1efe158;background:#ffffff0c;border-radius:999px;padding:.28rem .65rem;color:#d7faf2;font-size:.76rem;margin:.5rem .3rem 0 0;}
.dmaic-hero img{width:100%;max-height:220px;object-fit:contain;}
.hero-card,.info-card,.mini-card,.login-card{background:linear-gradient(135deg,#168e9110,#7896a609);border:1px solid #7896a64d;border-radius:16px;padding:1rem 1.1rem;box-shadow:0 4px 16px #1024380b;}
.info-card,.mini-card{transition:transform .2s ease,border-color .2s ease;min-height:95px;}
.info-card:hover,.mini-card:hover{transform:translateY(-3px);border-color:#21a89b;}
.hero-card h2,.mini-card h4,.info-card h4,.login-card h4{margin:0 0 .35rem;padding:0;}
.muted{opacity:.83;font-size:.91rem;}
.tag{display:inline-block;padding:.35rem .65rem;margin:.15rem;border:1px solid #168e9166;background:#168e9112;border-radius:999px;font-size:.85rem;font-weight:600;}
.role-badge{display:inline-block;padding:.35rem .7rem;border-radius:999px;background:#d9f8ed;color:#11634e;font-weight:700;}
[data-testid="stMetric"]{border:1px solid #7896a64d;border-radius:15px;padding:1rem;background:linear-gradient(135deg,#168e910d,transparent);}
.dmaic-stage{display:flex;align-items:center;gap:1rem;border:1px solid #7896a644;border-left:4px solid #159d91;border-radius:16px;padding:.55rem 1.15rem;margin:.25rem 0 1rem;background:linear-gradient(120deg,#159d9111,transparent);animation:dmaic-enter .35s ease-out both;}
.dmaic-stage img{width:108px;height:83px;object-fit:contain;flex:none;}
.dmaic-stage strong{font-size:1.05rem;display:block;margin-bottom:.2rem;}
.dmaic-stage p{margin:0;opacity:.83;font-size:.9rem;}
.dmaic-route{display:grid;grid-template-columns:repeat(5,1fr);gap:7px;margin:.6rem 0;}
.dmaic-step{border:1px solid #7896a64d;border-radius:12px;padding:.7rem .5rem;text-align:center;font-size:.77rem;}
.dmaic-step b{display:block;font-size:1.15rem;}
.dmaic-step.active{background:#168e911b;border:2px solid #159d91;font-weight:700;}
@keyframes dmaic-enter{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:650px){.dmaic-hero{grid-template-columns:1fr;padding:1.2rem;gap:.4rem}.dmaic-hero img{max-height:140px}.dmaic-stage img{width:72px;height:64px}.dmaic-step{font-size:.65rem;padding:.5rem .1rem}}
@media(prefers-reduced-motion:reduce){.dmaic-stage,.stButton>button,.stDownloadButton>button,.info-card,.mini-card{animation:none!important;transition:none!important;transform:none!important}}
</style>'''


def inject_css():
    st.markdown(CSS,unsafe_allow_html=True)


def svg_url(body, width=420, height=250):
    # CSS animation within SVG works without JavaScript. Reduced motion supported.
    css='''<style>.float{animation:float 3.8s ease-in-out 2}.scan{animation:scan 2.5s ease-in-out 3}.bar{transform-box:fill-box;transform-origin:center bottom;animation:rise 1.2s ease-out both}.blink{animation:pulse 2s ease-in-out 3}.dash{stroke-dasharray:260;animation:draw 2s ease-out both}@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}@keyframes scan{0%,100%{transform:translateY(0)}50%{transform:translateY(24px)}}@keyframes rise{from{transform:scaleY(.12)}to{transform:scaleY(1)}}@keyframes pulse{50%{opacity:.4}}@keyframes draw{from{stroke-dashoffset:260}to{stroke-dashoffset:0}}@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>'''
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{css}{body}</svg>'
    return 'data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()


def industry_svg():
    body='''<rect x="16" y="17" width="386" height="216" rx="22" fill="#132a40" stroke="#55c9c766"/>
    <g stroke="#6296a9" opacity=".25"><path d="M38 59H380M38 100H380M38 141H380M38 182H380"/><path d="M85 35V210M150 35V210M215 35V210M280 35V210M345 35V210"/></g>
    <g class="float"><rect x="212" y="32" width="164" height="100" rx="11" fill="#20485c" stroke="#58c4c1"/><path d="M229 111H359M229 51V111" stroke="#91b6c6" fill="none"/>
    <g fill="#56d9c5"><rect class="bar" x="242" y="80" width="17" height="30" rx="3"/><rect class="bar" x="267" y="64" width="17" height="46" rx="3"/><rect class="bar" x="292" y="73" width="17" height="37" rx="3"/><rect class="bar" x="317" y="47" width="17" height="63" rx="3"/><rect class="bar" x="342" y="60" width="14" height="50" rx="3"/></g><path class="dash" d="M238 82L262 73 286 59 310 63 337 42 356 36" stroke="#f5cf87" stroke-width="2.5" fill="none"/></g>
    <path d="M59 172H364" stroke="#a5cad9" stroke-width="11" stroke-linecap="round"/><path d="M59 190H364" stroke="#59788a" stroke-width="5" stroke-linecap="round"/>
    <g fill="#20485c" stroke="#77b6c8" stroke-width="2"><rect x="40" y="175" width="340" height="22" rx="10"/><circle cx="55" cy="186" r="6"/><circle cx="365" cy="186" r="6"/><path d="M70 197V213M350 197V213" stroke-width="5"/></g>
    <g fill="#b7efe5" stroke="#61bfb6" stroke-width="1.5">'''
    for x in [80,135,190,245,300]:
        body+=f'<path d="M{x} 136v-8h12v8q9 6 9 16v20h-30v-20q0-10 9-16Z"/><rect x="{x-8}" y="151" width="28" height="12" rx="2" fill="#e5bc69" stroke="none"/>'
    body+='''</g><g stroke="#88c1d1" stroke-width="7" fill="none" stroke-linecap="round"><path d="M102 119V47H167V73"/><path d="M167 73V114"/></g><rect x="150" y="75" width="34" height="20" rx="5" fill="#67d3c4"/><path d="M167 95V126" stroke="#67d3c4" stroke-dasharray="3 4" stroke-width="2"/><circle class="blink" cx="102" cy="47" r="5" fill="#a4ffcf"/><path class="scan" d="M124 137H181" stroke="#72f8db" stroke-width="2" opacity=".9"/>
    <g fill="#cde7f2" font-family="Arial,sans-serif" font-size="10" letter-spacing="1"><text x="42" y="32">PROCESO / MONITOREO</text><text x="44" y="226">ILUSTRACIÓN · CONTROL DE CALIDAD</text></g>'''
    return svg_url(body)


def show_banner(title,subtitle):
    st.markdown(f'''<div class="dmaic-hero"><div><div class="dmaic-eyebrow">Ingeniería mecatrónica · UNAJ</div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p><span class="dmaic-chip">V3.3 · 4 gráficos</span><span class="dmaic-chip">Supabase · acceso por roles</span><span class="dmaic-chip">Hora Perú</span></div><img src="{industry_svg()}" alt="Ilustración animada de una línea de producción y panel de estadísticas"/></div>''',unsafe_allow_html=True)

STAGE_INFO={
'Definir':('01 · Identifica el problema','Selecciona el proceso, el problema y el objetivo.','<circle cx="60" cy="48" r="31" fill="none" stroke="#41bcb1" stroke-width="8"/><circle cx="60" cy="48" r="15" fill="none" stroke="#41bcb1" stroke-width="5"/><path class="dash" d="M60 48L97 12" stroke="#eabf75" stroke-width="5" stroke-linecap="round"/><path d="M85 12H97V24" fill="none" stroke="#eabf75" stroke-width="4"/>'),
'Medir':('02 · Recopila las mediciones','Importa datos o edita las frecuencias de defectos.','<rect x="22" y="20" width="76" height="54" rx="8" fill="#1d5366" stroke="#41bcb1" stroke-width="3"/><path d="M33 34V47M45 34V41M57 34V47M69 34V41M81 34V47" stroke="#b9e5de" stroke-width="3"/><path class="scan" d="M30 51H90" stroke="#eabf75" stroke-width="3"/>'),
'Analizar':('03 · Interpreta los resultados','Consulta cuatro gráficos interactivos y los indicadores.','<path d="M19 15V78H106" fill="none" stroke="#82a6b5" stroke-width="3"/><g fill="#41bcb1"><rect class="bar" x="28" y="48" width="15" height="30" rx="3"/><rect class="bar" x="49" y="27" width="15" height="51" rx="3"/><rect class="bar" x="70" y="37" width="15" height="41" rx="3"/><rect class="bar" x="91" y="18" width="14" height="60" rx="3"/></g><path class="dash" d="M28 48L56 24 77 34 103 11" fill="none" stroke="#eabf75" stroke-width="3"/>'),
'Mejorar':('04 · Reduce la variabilidad','Selecciona acciones y contrasta las mediciones antes y después.','<path d="M20 75L50 48 68 59 102 20" fill="none" stroke="#41bcb1" stroke-width="7" stroke-linecap="round" class="dash"/><path d="M80 20H102V42" stroke="#eabf75" stroke-width="5" fill="none"/>'),
'Controlar':('05 · Mantén el proceso bajo seguimiento','Define el plan de control y guarda el informe.','<rect x="15" y="15" width="92" height="64" rx="9" fill="#1d5366" stroke="#41bcb1" stroke-width="2"/><path d="M23 31H98M23 64H98" stroke="#eabf75" stroke-dasharray="5 4"/><path class="dash" d="M23 49L35 39 48 53 61 42 73 55 86 44 98 47" stroke="#7be4d3" stroke-width="3" fill="none"/>'),
}

def stage_panel(stage):
    if stage not in STAGE_INFO:return
    title,desc,body=STAGE_INFO[stage]
    src=svg_url('<rect x="5" y="5" width="112" height="86" rx="15" fill="#168e9118"/>'+body,122,96)
    st.markdown(f'<div class="dmaic-stage"><img src="{src}" alt=""/><div><strong>{escape(title)}</strong><p>{escape(desc)}</p></div></div>',unsafe_allow_html=True)
