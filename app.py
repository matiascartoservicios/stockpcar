import base64
import json
import re

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# CONFIGURACIÓN — lo único que normalmente hace falta tocar
# ---------------------------------------------------------------------------
SHEET_ID = "1TnIRP4doFAJk5u2lB6qGwqNJHPY4LNXWdx8KQaHWrSc"
NUMERO_WA = "5491164977257"  # sin "+" ni espacios
URL_MAPS = "https://maps.app.goo.gl/QbNXhUTyTyd793Zq8"
URL_LOGO = "https://i.postimg.cc/Cx1wcv1f/PCARA-Mesa-de-trabajo-1.png"
ZONA = "V. Tedin"

st.set_page_config(page_title="PCAR Autos · Stock disponible", layout="wide", page_icon="🚗")


# ---------------------------------------------------------------------------
# DATOS: se leen de la hoja de Google y se ordenan/limpian acá
# ---------------------------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def cargar_hoja():
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"
    return pd.read_csv(url, dtype=str)


def texto(v):
    return "" if pd.isna(v) else str(v).strip()


def lindo(s):
    """'VENTO HIGHLINE 1.4' -> 'Vento Highline 1.4' (respeta siglas como XLS, AT9, 4X4)."""
    chicas = {"AL", "DE", "DEL", "LA", "EL", "Y", "CON", "EN"}
    return " ".join(
        p.lower() if p in chicas and i else p.capitalize() if p.isalpha() and len(p) > 3 else p
        for i, p in enumerate(s.split())
    )


def estado_de(v):
    e = texto(v).lower()
    if e.startswith("disponible"):
        return "disponible"
    if e.startswith("oportunidad"):
        return "oportunidad"
    if e.startswith("señad") or e.startswith("senad") or e.startswith("reservad") or e == "se va":
        return "reservado"
    return None  # vendido / se fue / vacío -> no se muestra


def tipo_de(v):
    """Columna 'unidad' de la hoja: Auto / Moto / Utilitario."""
    u = texto(v).lower()
    if u.startswith("moto"):
        return "moto"
    if u.startswith("util"):
        return "utilitario"
    return "auto"


def numero(v):
    d = re.sub(r"\D", "", texto(v))
    return int(d) if d else None


def preparar(df):
    cols_fotos = ["Foto_URL"] + [c for c in df.columns if re.fullmatch(r"Foto\d+", str(c))]
    unidades = []
    for _, r in df.iterrows():
        est = estado_de(r.get("Estado"))
        if not est or not texto(r.get("Marca")):
            continue

        modelo = texto(r.get("Modelo"))
        modelo = re.sub(r"\s*OPORTUNIDAD!*", "", modelo, flags=re.I).strip()

        precio_txt = texto(r.get("Precio"))
        m = re.match(r"(ARS|USD|U\$S|\$)\s*([\d.,]+)", precio_txt, re.I)
        moneda, monto = None, None
        if m:
            moneda = "USD" if m.group(1).upper() in ("USD", "U$S") else "ARS"
            monto = numero(m.group(2))

        extra = texto(r.get("Motor"))
        if re.search(r"liquidaci|oportunidad", extra, re.I):
            extra = ""  # ya lo dice la etiqueta de oportunidad

        fotos = []
        for c in cols_fotos:
            f = texto(r.get(c))
            if f.startswith("http") and f not in fotos:
                fotos.append(f)

        unidades.append(
            {
                "tipo": tipo_de(r.get("unidad")),
                "marca": lindo(texto(r.get("Marca"))) if len(texto(r.get("Marca"))) > 3 else texto(r.get("Marca")),
                "modelo": lindo(modelo),
                "anio": numero(r.get("Año")),
                "km": numero(r.get("KM")),
                "moneda": moneda,
                "precio": monto,
                "precio_txt": precio_txt,
                "extra": lindo(extra),
                "ubicacion": texto(r.get("UBICACION")) or ZONA,
                "estado": est,
                "fotos": fotos,
            }
        )
    return unidades


try:
    STOCK = preparar(cargar_hoja())
except Exception as e:  # noqa: BLE001
    st.error("No pudimos cargar el stock en este momento. Probá recargar la página en unos segundos.")
    st.caption(f"Detalle técnico: {e}")
    st.stop()


# ---------------------------------------------------------------------------
# DISEÑO: todo el catálogo se dibuja con HTML/CSS/JS propio
# ---------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* Ocultar la barra de Streamlit y quitar márgenes */
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
#MainMenu, footer, .stDeployButton { display:none !important; }
.stApp { background:#f4f6f9; }
[data-testid="stMainBlockContainer"], .block-container { padding:0 !important; max-width:100% !important; }
[data-testid="stMain"] { padding:0 !important; }
[data-testid="stVerticalBlock"] { gap:0 !important; }

#pcar{ --navy:#123d68; --ink:#0d1b2a; --muted:#5b6b7f; --bg:#f4f6f9; --card:#fff; --line:#e3e8ef;
  --accent:#ff5a1f; --wa:#22c55e; --radius:16px;
  font-family:Inter,system-ui,sans-serif; color:var(--ink); -webkit-font-smoothing:antialiased; }
#pcar *{box-sizing:border-box;margin:0;padding:0}
#pcar a{color:inherit;text-decoration:none}
#pcar button{font:inherit;cursor:pointer;border:0;background:none;color:inherit}
#pcar .wrap{max-width:1200px;margin:0 auto;padding:0 20px}

#pcar .top{position:sticky;top:0;z-index:40;background:var(--navy);color:#fff;box-shadow:0 1px 0 rgba(255,255,255,.08)}
#pcar .nav{display:flex;align-items:center;justify-content:space-between;height:92px;gap:16px}
/* El PNG del logo trae un recuadro azul con mucho margen: se recorta para mostrar solo las letras */
#pcar .logo{--lh:112px;display:block;overflow:hidden;flex:none;
  width:calc(var(--lh)*640/480);height:calc(var(--lh)*268/480)}
#pcar .logo img{display:block;height:var(--lh);width:auto;max-width:none;
  margin-left:calc(var(--lh)*-320/480);margin-top:calc(var(--lh)*-100/480)}
#pcar .nav-links{display:flex;gap:8px;align-items:center}
#pcar .btn{display:inline-flex;align-items:center;gap:8px;padding:10px 16px;border-radius:999px;font-weight:600;font-size:14px;transition:.2s}
#pcar .btn-ghost{border:1px solid rgba(255,255,255,.25)}
#pcar .btn-ghost:hover{background:rgba(255,255,255,.1)}
#pcar .btn-wa{background:var(--wa);color:#fff}
#pcar .btn svg{width:18px;height:18px;flex:none}

#pcar .hero{background:linear-gradient(160deg,#123d68 0%,#163d6e 60%,#1d4f8c 100%);color:#fff;padding:56px 0 96px;position:relative;overflow:hidden}
#pcar .hero::after{content:"";position:absolute;right:-120px;top:-120px;width:420px;height:420px;border-radius:50%;background:radial-gradient(circle,rgba(255,90,31,.35),transparent 70%)}
#pcar .hero h1{font-size:clamp(32px,5vw,52px);font-weight:800;letter-spacing:-.03em;line-height:1.05;max-width:640px;color:#fff}
#pcar .hero h1 span{color:#ffb38f}
#pcar .hero p{margin-top:16px;color:#c9d6e8;font-size:18px;max-width:520px}
#pcar .garantia{margin-top:28px}
#pcar .garantia small{display:block;color:#a9bbd3;font-size:13px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;margin-bottom:10px}
#pcar .sellos{display:flex;gap:10px;flex-wrap:wrap}
#pcar .sellos span{display:inline-flex;align-items:center;gap:8px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);
  color:#fff;font-weight:700;font-size:15px;padding:9px 16px 9px 12px;border-radius:999px;text-transform:uppercase;letter-spacing:.03em}
#pcar .sellos svg{width:20px;height:20px;color:#4ade80;flex:none}
#pcar .stats{display:flex;gap:32px;margin-top:32px;flex-wrap:wrap}
#pcar .stats b{display:block;font-size:28px;font-weight:800}
#pcar .stats small{color:#a9bbd3;font-size:13px}

#pcar .toolbar{margin-top:-56px;position:relative;z-index:5;background:var(--card);border-radius:var(--radius);box-shadow:0 12px 40px rgba(13,27,42,.12);padding:16px;display:grid;grid-template-columns:1fr auto auto;gap:12px}
#pcar .toolbar>*{min-width:0}
#pcar .search{display:flex;align-items:center;gap:10px;background:var(--bg);border-radius:12px;padding:0 14px}
#pcar .search input{border:0;background:none;outline:none;font:inherit;font-size:15px;padding:13px 0;width:100%;color:var(--ink)}
#pcar .search svg{width:18px;color:var(--muted);flex:none}
#pcar select{width:100%;min-width:0;font:inherit;font-size:14px;border:1px solid var(--line);border-radius:12px;padding:0 14px;background:#fff;height:46px;color:var(--ink)}
#pcar .tabs{display:flex;gap:8px;margin:28px 0 8px;flex-wrap:wrap;align-items:center}
#pcar .tab{padding:9px 18px;border-radius:999px;background:#fff;border:1px solid var(--line);font-weight:600;font-size:14px}
#pcar .tab.on{background:var(--ink);color:#fff;border-color:var(--ink)}
#pcar .tab.deal.on{background:var(--accent);border-color:var(--accent)}
#pcar .tab .n{opacity:.55;margin-left:4px;font-weight:500}
#pcar .count{margin-left:auto;color:var(--muted);font-size:14px}

#pcar .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:22px;padding:16px 0 64px}
#pcar .card{background:var(--card);border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);display:flex;flex-direction:column;transition:transform .25s,box-shadow .25s}
#pcar .card:hover{transform:translateY(-4px);box-shadow:0 18px 40px rgba(13,27,42,.12)}
#pcar .media{position:relative;aspect-ratio:4/3;background:#dfe5ec;overflow:hidden;cursor:zoom-in}
#pcar .track{display:flex;height:100%;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}
#pcar .track::-webkit-scrollbar{display:none}
#pcar .track img{flex:0 0 100%;width:100%;height:100%;object-fit:cover;scroll-snap-align:start}
#pcar .nofoto{display:grid;place-items:center;height:100%;color:var(--muted);font-size:14px}
#pcar .arrow{position:absolute;top:50%;transform:translateY(-50%);width:34px;height:34px;border-radius:50%;background:rgba(255,255,255,.92);display:grid;place-items:center;opacity:0;transition:.2s;box-shadow:0 2px 8px rgba(0,0,0,.2);color:var(--ink)}
#pcar .media:hover .arrow{opacity:1}
#pcar .arrow.l{left:10px} #pcar .arrow.r{right:10px}
#pcar .arrow svg{width:16px}
#pcar .badge{position:absolute;top:12px;left:12px;color:#fff;font-size:12px;font-weight:700;padding:5px 10px;border-radius:999px;letter-spacing:.02em;background:var(--accent)}
#pcar .badge.res{background:#334155}
#pcar .photos{position:absolute;bottom:10px;right:10px;background:rgba(13,27,42,.7);color:#fff;font-size:12px;font-weight:600;padding:4px 9px;border-radius:999px}
#pcar .dots{position:absolute;bottom:12px;left:50%;transform:translateX(-50%);display:flex;gap:5px}
#pcar .dots i{width:6px;height:6px;border-radius:50%;background:rgba(255,255,255,.55)}
#pcar .dots i.on{background:#fff;width:16px;border-radius:4px}
#pcar .body{padding:18px 18px 20px;display:flex;flex-direction:column;gap:12px;flex:1}
#pcar .brand{font-size:12px;font-weight:700;letter-spacing:.08em;color:var(--muted);text-transform:uppercase}
#pcar .model{font-size:19px;font-weight:700;letter-spacing:-.01em;line-height:1.25;margin-top:2px}
#pcar .chips{display:flex;gap:8px;flex-wrap:wrap}
#pcar .chip{display:inline-flex;align-items:center;gap:6px;background:var(--bg);border-radius:8px;padding:6px 10px;font-size:13px;font-weight:500;color:#33445a}
#pcar .chip.hl{background:#fff1ea;color:#b4380b}
#pcar .chip svg{width:14px;color:var(--muted)}
#pcar .foot{display:flex;flex-wrap:wrap;align-items:end;justify-content:space-between;gap:12px;margin-top:auto;padding-top:14px;border-top:1px solid var(--line)}
#pcar .price small{display:block;font-size:11px;color:var(--muted);font-weight:600;letter-spacing:.06em}
#pcar .price b{white-space:nowrap;font-size:20px;font-weight:800;letter-spacing:-.02em;color:var(--navy)}
#pcar .price .usd{color:#0a7a3d}
#pcar .ask{background:var(--wa);color:#fff;border-radius:12px;padding:11px 14px;font-weight:600;font-size:14px;display:inline-flex;gap:7px;align-items:center;white-space:nowrap}
#pcar .ask svg{width:17px}
#pcar .empty{grid-column:1/-1;text-align:center;padding:60px 0;color:var(--muted)}

#pcar .lb{position:fixed;inset:0;background:rgba(5,12,22,.96);z-index:1000;display:none;flex-direction:column}
#pcar .lb.open{display:flex}
#pcar .lb-top{display:flex;justify-content:space-between;align-items:center;padding:16px 20px;color:#fff}
#pcar .lb-top b{font-size:17px}
#pcar .lb-main{flex:1;display:flex;align-items:center;justify-content:center;position:relative;min-height:0;padding:0 60px}
#pcar .lb-main img{max-width:100%;max-height:100%;object-fit:contain;border-radius:8px}
#pcar .lb .arrow{opacity:1;width:44px;height:44px}
#pcar .lb-thumbs{display:flex;gap:8px;padding:16px 20px;overflow-x:auto}
#pcar .lb-thumbs img{width:72px;height:54px;object-fit:cover;border-radius:6px;opacity:.45;cursor:pointer;flex:none}
#pcar .lb-thumbs img.on{opacity:1;outline:2px solid #fff}
#pcar .x{width:40px;height:40px;border-radius:50%;background:rgba(255,255,255,.12);display:grid;place-items:center;color:#fff}

#pcar .pie{background:var(--ink);color:#c5d0dd;padding:48px 0}
#pcar .fgrid{display:flex;justify-content:space-between;gap:32px;flex-wrap:wrap;align-items:center}
#pcar .pie h3{color:#fff;font-size:22px;margin-bottom:6px}
#pcar .fab{position:fixed;right:20px;bottom:20px;width:58px;height:58px;border-radius:50%;background:var(--wa);display:grid;place-items:center;box-shadow:0 10px 25px rgba(34,197,94,.45);z-index:50}
#pcar .fab svg{width:30px;color:#fff}

@media (max-width:720px){
  #pcar .nav-links .btn span{display:none}
  #pcar .nav{height:76px}
  #pcar .logo{--lh:84px}
  #pcar .toolbar{grid-template-columns:1fr 1fr}
  #pcar .search{grid-column:1/-1}
  #pcar .hero{padding:36px 0 84px}
  #pcar .stats{gap:22px}
  #pcar .card .arrow{display:none}
  #pcar .lb-main{padding:0 8px}
  #pcar .wrap{padding:0 16px}
}
"""

ICONO_WA = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .1-3.3-.8-2.8-1.1-4.5-3.9-4.7-4.1-.1-.2-1.1-1.5-1.1-2.8s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.3 0 .5l-.3.5-.4.4c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.3z"/></svg>'
ICONO_OK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22c5.5 0 10-4.5 10-10S17.5 2 12 2 2 6.5 2 12s4.5 10 10 10z"/><path d="m8 12 3 3 5-6"/></svg>'
ICONO_PIN ='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/></svg>'

HTML = f"""
  <div class="top"><div class="wrap nav">
    <a href="#" class="logo"><img src="{URL_LOGO}" alt="PCAR Autos"></a>
    <div class="nav-links">
      <a class="btn btn-ghost" href="{URL_MAPS}" target="_blank" rel="noopener">{ICONO_PIN}<span>Cómo llegar</span></a>
      <a class="btn btn-wa" href="https://wa.me/{NUMERO_WA}" target="_blank" rel="noopener">{ICONO_WA}<span>WhatsApp</span></a>
    </div>
  </div></div>

  <section class="hero"><div class="wrap">
    <h1>Tu próximo auto, <span>revisado y listo</span> para manejar.</h1>
    <p>Usados seleccionados. Mirá cada unidad en detalle y consultanos directo por WhatsApp.</p>
    <div class="garantia">
      <small>Todas nuestras unidades se entregan</small>
      <div class="sellos">
        <span>{ICONO_OK}Transferidas</span>
        <span>{ICONO_OK}Con VTV vigente</span>
        <span>{ICONO_OK}Libre deuda</span>
      </div>
    </div>
  </div></section>

  <main class="wrap">
    <div class="toolbar">
      <label class="search">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
        <input id="q" placeholder="Buscá por marca o modelo… ej: Toyota, Vento, diesel">
      </label>
      <select id="brand"><option value="">Todas las marcas</option></select>
      <select id="sort">
        <option value="">Ordenar: destacados</option>
        <option value="year-desc">Más nuevos</option>
        <option value="km-asc">Menos km</option>
        <option value="price-asc">Menor precio</option>
        <option value="price-desc">Mayor precio</option>
      </select>
    </div>
    <div class="tabs" id="tabs"></div>
    <div class="grid" id="grid"></div>
  </main>

  <div class="pie"><div class="wrap fgrid">
    <div><h3>¿Te interesa alguno?</h3><p>Escribinos y coordinamos una visita o una prueba de manejo.</p></div>
    <div style="display:flex;gap:10px;flex-wrap:wrap">
      <a class="btn btn-ghost" href="{URL_MAPS}" target="_blank" rel="noopener">Ver ubicación</a>
      <a class="btn btn-wa" href="https://wa.me/{NUMERO_WA}" target="_blank" rel="noopener">Escribir por WhatsApp</a>
    </div>
  </div></div>

  <a class="fab" href="https://wa.me/{NUMERO_WA}" target="_blank" rel="noopener" aria-label="WhatsApp">{ICONO_WA}</a>

  <div class="lb" id="lb">
    <div class="lb-top"><b id="lbTitle"></b><button class="x" id="lbClose" aria-label="Cerrar">✕</button></div>
    <div class="lb-main">
      <button class="arrow l" id="lbPrev" aria-label="Anterior"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="m15 18-6-6 6-6"/></svg></button>
      <img id="lbImg" alt="">
      <button class="arrow r" id="lbNext" aria-label="Siguiente"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="m9 18 6-6-6-6"/></svg></button>
    </div>
    <div class="lb-thumbs" id="lbThumbs"></div>
  </div>
"""

# Streamlit limpia los <svg> del HTML, por eso la página se arma desde JavaScript
JS = """
(function init(){
const root=document.getElementById("pcar");
if(!root){ return setTimeout(init,50); }
if(root.dataset.listo) return;
root.dataset.listo="1";
root.innerHTML=window.__PCAR_HTML__;
const $=s=>root.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=n=>n.toLocaleString("es-AR");
const STOCK=window.__PCAR_STOCK__.map((c,i)=>({...c,id:i}));
const WA=window.__PCAR_WA__;
const ico={
 cal:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
 km:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 14l4-4"/><path d="M3.3 17a9 9 0 1 1 17.4 0"/></svg>',
 pin:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z"/></svg>',
 star:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/></svg>',
 wa:'<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2z"/></svg>',
 l:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="m15 18-6-6 6-6"/></svg>',
 r:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="m9 18 6-6-6-6"/></svg>'
};

let tipo="auto";
[...new Set(STOCK.map(c=>c.marca))].sort().forEach(b=>$("#brand").insertAdjacentHTML("beforeend",`<option>${esc(b)}</option>`));

function tabs(){
  const n=f=>STOCK.filter(f).length;
  const defs=[["auto","Autos",c=>c.tipo==="auto",""],["utilitario","Utilitarios",c=>c.tipo==="utilitario",""],["moto","Motos",c=>c.tipo==="moto",""]];
  $("#tabs").innerHTML=defs.filter(d=>n(d[2])>0||d[0]==="auto").map(([k,l,f,cls])=>`<button class="tab ${cls} ${tipo===k?"on":""}" data-t="${k}">${l}<span class="n">${n(f)}</span></button>`).join("")+`<span class="count" id="count"></span>`;
  root.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{tipo=b.dataset.t;tabs();render()});
}

function render(){
  const q=$("#q").value.toLowerCase().trim(), br=$("#brand").value, s=$("#sort").value;
  let list=STOCK.filter(c=>(tipo==="oportunidad"?c.estado==="oportunidad":c.tipo===tipo)&&(!br||c.marca===br)&&(!q||`${c.marca} ${c.modelo} ${c.anio??""} ${c.extra}`.toLowerCase().includes(q)));
  const val=c=>c.precio?(c.moneda==="USD"?c.precio*1200:c.precio):Infinity; // solo para ordenar
  if(s==="year-desc")list.sort((a,b)=>(b.anio??0)-(a.anio??0));
  if(s==="km-asc")list.sort((a,b)=>(a.km??1e9)-(b.km??1e9));
  if(s==="price-asc")list.sort((a,b)=>val(a)-val(b));
  if(s==="price-desc")list.sort((a,b)=>(b.precio?val(b):-1)-(a.precio?val(a):-1));
  $("#count").textContent=list.length+(list.length===1?" resultado":" resultados");
  $("#grid").innerHTML=list.length?list.map(card).join(""):`<div class="empty">No encontramos unidades con esa búsqueda.</div>`;
  root.querySelectorAll(".card").forEach(wire);
}

function card(c){
  const titulo=`${c.marca} ${c.modelo}`;
  const msg=encodeURIComponent(`Hola! Me interesa el ${titulo}${c.anio?" "+c.anio:""} que vi en el catálogo. ¿Sigue disponible?`);
  const dots=c.fotos.slice(0,6).map((_,i)=>`<i class="${i?"":"on"}"></i>`).join("");
  const precio=c.precio?(c.moneda==="USD"?"US$ ":"$ ")+fmt(c.precio):(c.precio_txt||"Consultar");
  const badge=c.estado==="oportunidad"?'<span class="badge">🔥 Precio de liquidación</span>':c.estado==="reservado"?'<span class="badge res">Reservado</span>':"";
  const media=c.fotos.length
    ?`<div class="track">${c.fotos.map((u,i)=>`<img src="${esc(u)}" loading="lazy" alt="${esc(titulo)} foto ${i+1}">`).join("")}</div>
      ${c.fotos.length>1?`<button class="arrow l" aria-label="Anterior">${ico.l}</button><button class="arrow r" aria-label="Siguiente">${ico.r}</button><div class="dots">${dots}</div>`:""}
      <span class="photos">${c.fotos.length} foto${c.fotos.length>1?"s":""}</span>`
    :`<div class="nofoto">Fotos próximamente</div>`;
  return `<article class="card" data-id="${c.id}">
    <div class="media">${media}${badge}</div>
    <div class="body">
      <div><div class="brand">${esc(c.marca)}</div><div class="model">${esc(c.modelo)}</div></div>
      <div class="chips">
        ${c.anio?`<span class="chip">${ico.cal}${c.anio}</span>`:""}
        ${c.km!=null?`<span class="chip">${ico.km}${c.km===0?"0 km":fmt(c.km)+" km"}</span>`:""}
        <span class="chip">${ico.pin}${esc(c.ubicacion)}</span>
        ${c.extra?`<span class="chip hl">${ico.star}${esc(c.extra)}</span>`:""}
      </div>
      <div class="foot">
        <div class="price"><small>${c.precio?"PRECIO "+c.moneda:"PRECIO"}</small><b class="${c.moneda==="USD"?"usd":""}">${esc(precio)}</b></div>
        <a class="ask" target="_blank" rel="noopener" href="https://wa.me/${WA}?text=${msg}">${ico.wa}Consultar</a>
      </div>
    </div>
  </article>`;
}

function wire(el){
  const tr=el.querySelector(".track"); if(!tr) return;
  const dots=[...el.querySelectorAll(".dots i")], c=STOCK[el.dataset.id];
  const idx=()=>Math.round(tr.scrollLeft/tr.clientWidth);
  const go=d=>tr.scrollTo({left:(idx()+d)*tr.clientWidth,behavior:"smooth"});
  const l=el.querySelector(".arrow.l"), r=el.querySelector(".arrow.r");
  if(l) l.onclick=e=>{e.stopPropagation();go(-1)};
  if(r) r.onclick=e=>{e.stopPropagation();go(1)};
  tr.addEventListener("scroll",()=>{const i=Math.min(idx(),dots.length-1);dots.forEach((d,k)=>d.classList.toggle("on",k===i))},{passive:true});
  tr.onclick=()=>openLb(c,idx());
}

let lbC=null,lbI=0;
function openLb(c,i){lbC=c;$("#lbTitle").textContent=`${c.marca} ${c.modelo}${c.anio?" · "+c.anio:""}`;
  $("#lbThumbs").innerHTML=c.fotos.map((u,k)=>`<img src="${esc(u)}" data-k="${k}" alt="">`).join("");
  root.querySelectorAll("#lbThumbs img").forEach(t=>t.onclick=()=>show(+t.dataset.k));
  show(i);$("#lb").classList.add("open");}
function show(i){lbI=(i+lbC.fotos.length)%lbC.fotos.length;$("#lbImg").src=lbC.fotos[lbI];
  root.querySelectorAll("#lbThumbs img").forEach((t,k)=>t.classList.toggle("on",k===lbI));
  const t=$("#lbThumbs").children[lbI]; if(t) t.scrollIntoView({inline:"center",block:"nearest"});}
function closeLb(){$("#lb").classList.remove("open")}
$("#lbClose").onclick=closeLb;$("#lbPrev").onclick=()=>show(lbI-1);$("#lbNext").onclick=()=>show(lbI+1);
document.addEventListener("keydown",e=>{if(!$("#lb").classList.contains("open"))return;if(e.key==="Escape")closeLb();if(e.key==="ArrowLeft")show(lbI-1);if(e.key==="ArrowRight")show(lbI+1)});

["#q","#brand","#sort"].forEach(s=>$(s).addEventListener("input",render));
tabs();render();
})();
"""


def a_js(valor):
    return json.dumps(valor, ensure_ascii=False)


# El filtro de Streamlit borra los <script> que contienen etiquetas HTML,
# así que el código viaja codificado en base64 y se decodifica en el navegador.
codigo = (
    f"window.__PCAR_HTML__={a_js(HTML)};window.__PCAR_STOCK__={a_js(STOCK)};"
    f"window.__PCAR_WA__={a_js(NUMERO_WA)};{JS}"
)
b64 = base64.b64encode(codigo.encode("utf-8")).decode("ascii")

st.html(
    f"<style>{CSS}</style><div id='pcar'></div>"
    f"<script>Function(new TextDecoder().decode(Uint8Array.from(atob('{b64}'),c=>c.charCodeAt(0))))();</script>",
    unsafe_allow_javascript=True,
)
