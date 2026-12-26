"""Design system: palette, global CSS and inline SVG icons."""
from __future__ import annotations

import html

import streamlit as st

C = {
    "bg": "#0B1020", "bg2": "#11182A", "card": "#161F33", "elev": "#1D2940",
    "primary": "#8B5CF6", "secondary": "#22D3A6", "highlight": "#F4B860",
    "text": "#F5F7FB", "muted": "#9AA8BC", "border": "#283650", "danger": "#F16C78",
}

POSITION_COLORS = {"SUPPORT": C["secondary"], "OPPOSE": C["danger"], "CAUTION": C["highlight"]}

# Lucide-style stroke icons (MIT-licensed shapes, simplified).
_ICONS = {
    "layout": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/>',
    "building": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4M12 17h.01"/>',
    "presentation": '<path d="M2 3h20M21 3v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V3M7 21l5-5 5 5"/>',
    "file-text": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4M10 9H8M16 13H8M16 17H8"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    "landmark": '<path d="M3 22h18M6 18v-7M10 18v-7M14 18v-7M18 18v-7M12 2l8 5H4z"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2"/>',
    "megaphone": '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
    "briefcase": '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
    "trending-up": '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
    "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "flag": '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><path d="M4 22v-7"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M15.48 12.89 17 22l-5-3-5 3 1.52-9.11"/>',
    "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "crown": '<path d="m2 4 3 12h14l3-12-6 7-4-7-4 7-6-7zM5 20h14"/>',
}


def icon(name: str, size: int = 18, color: str = "currentColor", stroke: float = 1.8) -> str:
    path = _ICONS.get(name, _ICONS["activity"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" '
            f'style="vertical-align:middle;flex-shrink:0">{path}</svg>')


def esc(text) -> str:
    """Escape any user- or AI-provided text before placing it inside HTML."""
    return html.escape(str(text if text is not None else ""))


def html_block(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

:root {{
  --bg:{C['bg']}; --bg2:{C['bg2']}; --card:{C['card']}; --elev:{C['elev']};
  --primary:{C['primary']}; --secondary:{C['secondary']}; --hl:{C['highlight']};
  --text:{C['text']}; --muted:{C['muted']}; --border:{C['border']}; --danger:{C['danger']};
}}
html, body, [class*="css"], .stApp, .stMarkdown, button, input, textarea, select {{
  font-family: 'Inter', system-ui, sans-serif !important;
}}
.stApp {{
  background: radial-gradient(1200px 600px at 85% -10%, rgba(139,92,246,.10), transparent 60%),
              radial-gradient(900px 500px at -10% 110%, rgba(34,211,166,.06), transparent 60%), var(--bg);
  color: var(--text);
}}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility: hidden; height: 0; }}
[data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display:none; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1320px; }}
h1, h2, h3, h4 {{ color: var(--text); letter-spacing: -.02em; font-weight: 700; }}
p, li, label, .stMarkdown {{ color: var(--text); }}
a {{ color: var(--primary); }}
hr {{ border-color: var(--border); }}

/* Sidebar */
section[data-testid="stSidebar"] {{ background: var(--bg2); border-right: 1px solid var(--border); }}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1rem; }}
section[data-testid="stSidebar"] .stButton > button {{
  width: 100%; justify-content: flex-start; text-align: left; background: transparent; border: 1px solid transparent;
  color: var(--muted); font-weight: 500; padding: .5rem .75rem; border-radius: 8px; min-height: 0;
}}
section[data-testid="stSidebar"] .stButton > button:hover {{ background: var(--card); color: var(--text); border-color: var(--border); }}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
  background: linear-gradient(90deg, rgba(139,92,246,.22), rgba(139,92,246,.06)); color: var(--text);
  border: 1px solid rgba(139,92,246,.45); box-shadow: inset 3px 0 0 var(--primary);
}}

/* Buttons */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {{
  border-radius: 8px; font-weight: 600; border: 1px solid var(--border); background: var(--elev); color: var(--text);
  transition: border-color .15s ease, transform .15s ease, background .15s ease;
}}
.stButton > button:hover, .stFormSubmitButton > button:hover {{ border-color: var(--primary); color: var(--text); }}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
  background: linear-gradient(135deg, #8B5CF6, #6D3FE0); border: 1px solid #9D74F8; color: white;
  box-shadow: 0 6px 22px -8px rgba(139,92,246,.7);
}}
.stButton > button[kind="primary"]:hover {{ transform: translateY(-1px); }}
.stButton > button:disabled {{ opacity: .45; }}

/* Inputs */
.stTextInput input, .stTextArea textarea, .stNumberInput input, div[data-baseweb="select"] > div {{
  background: var(--bg2) !important; color: var(--text) !important; border: 1px solid var(--border) !important;
  border-radius: 8px !important;
}}
.stTextInput input:focus, .stTextArea textarea:focus {{ border-color: var(--primary) !important; box-shadow: 0 0 0 1px var(--primary) !important; }}
div[data-testid="stForm"] {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.4rem; }}
.stSlider [data-baseweb="slider"] div[role="slider"] {{ background: var(--primary); border-color: var(--primary); }}
div[data-testid="stExpander"] {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid var(--border); }}
.stTabs [data-baseweb="tab"] {{ color: var(--muted); font-weight: 600; }}
.stTabs [aria-selected="true"] {{ color: var(--text) !important; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: var(--primary); }}
div[data-testid="stAlert"] {{ border-radius: 10px; border: 1px solid var(--border); }}
.stRadio label p {{ color: var(--text); }}

/* Custom components */
.cm-eyebrow {{ font-size: .72rem; letter-spacing: .16em; text-transform: uppercase; color: var(--muted); font-weight: 600; }}
.cm-title {{ font-size: 1.85rem; font-weight: 800; letter-spacing: -.03em; margin: .15rem 0 .2rem; }}
.cm-sub {{ color: var(--muted); font-size: .95rem; margin: 0; }}
.cm-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.1rem 1.2rem; height: 100%; }}
.cm-card.elev {{ background: var(--elev); }}
.cm-card h4 {{ margin: 0 0 .5rem; font-size: 1rem; }}
.cm-section {{ display:flex; align-items:center; gap:.55rem; margin: 1.6rem 0 .75rem; font-weight: 700; font-size: .82rem;
  letter-spacing: .14em; text-transform: uppercase; color: var(--muted); }}
.cm-section::after {{ content:""; flex:1; height:1px; background: var(--border); }}
.cm-metric {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: .95rem 1.05rem;
  position: relative; overflow: hidden; }}
.cm-metric::before {{ content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background: var(--accent, var(--primary)); }}
.cm-metric .lbl {{ color: var(--muted); font-size: .74rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
  display:flex; gap:.4rem; align-items:center; }}
.cm-metric .val {{ font-family: 'JetBrains Mono', monospace; font-size: 1.45rem; font-weight: 600; margin-top: .35rem; letter-spacing: -.02em; }}
.cm-metric .delta {{ font-size: .78rem; margin-top: .2rem; font-weight: 600; }}
.up {{ color: var(--secondary); }} .down {{ color: var(--danger); }} .flat {{ color: var(--muted); }}
.cm-pill {{ display:inline-flex; align-items:center; gap:.35rem; padding: .18rem .6rem; border-radius: 999px; font-size: .7rem;
  font-weight: 700; letter-spacing: .08em; border: 1px solid; white-space: nowrap; }}
.cm-agent {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1rem 1.05rem; height: 100%;
  border-top: 3px solid var(--ac); }}
.cm-agent .head {{ display:flex; align-items:center; gap:.65rem; }}
.cm-agent .avatar {{ width: 38px; height: 38px; border-radius: 10px; display:flex; align-items:center; justify-content:center;
  background: color-mix(in srgb, var(--ac) 16%, transparent); border: 1px solid color-mix(in srgb, var(--ac) 40%, transparent); }}
.cm-agent .name {{ font-weight: 700; font-size: .95rem; line-height: 1.1; }}
.cm-agent .role {{ color: var(--muted); font-size: .74rem; }}
.cm-agent .persona {{ color: var(--muted); font-size: .76rem; font-style: italic; margin: .55rem 0 .6rem; }}
.cm-agent .body {{ font-size: .86rem; line-height: 1.5; }}
.cm-agent .k {{ color: var(--muted); font-size: .68rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 700; margin-top: .7rem; }}
.cm-bar {{ height: 6px; background: var(--bg2); border-radius: 99px; overflow: hidden; margin-top: .3rem; }}
.cm-bar > span {{ display:block; height: 100%; border-radius: 99px; }}
.cm-list {{ margin: 0; padding: 0; list-style: none; }}
.cm-list li {{ padding: .55rem 0; border-bottom: 1px solid var(--border); font-size: .88rem; display:flex; gap:.6rem; }}
.cm-list li:last-child {{ border-bottom: none; }}
.cm-muted {{ color: var(--muted); }}
.cm-mono {{ font-family: 'JetBrains Mono', monospace; }}
.cm-banner {{ border-radius: 14px; padding: 1.3rem 1.5rem; border: 1px solid rgba(139,92,246,.35);
  background: linear-gradient(120deg, rgba(139,92,246,.18), rgba(22,31,51,.9) 55%, rgba(34,211,166,.10)); }}
.cm-empty {{ text-align:center; padding: 2rem 1rem; border: 1px dashed var(--border); border-radius: 12px; color: var(--muted); }}
.cm-table {{ width:100%; border-collapse: collapse; font-size: .9rem; }}
.cm-table th {{ text-align:left; color: var(--muted); font-size: .72rem; letter-spacing:.1em; text-transform: uppercase;
  padding: .55rem .6rem; border-bottom: 1px solid var(--border); }}
.cm-table td {{ padding: .6rem; border-bottom: 1px solid var(--border); }}
.cm-table td.num {{ font-family: 'JetBrains Mono', monospace; text-align: right; }}
.cm-disclaimer {{ color: var(--muted); font-size: .74rem; margin-top: 2rem; padding-top: .8rem; border-top: 1px solid var(--border); }}

/* Landing */
.lp-hero {{ padding: 4.2rem 0 2.6rem; text-align: center; }}
.lp-hero h1 {{ font-size: clamp(2.3rem, 5.2vw, 4.3rem); line-height: 1.02; font-weight: 800; letter-spacing: -.045em; margin: 1rem auto .8rem; max-width: 980px; }}
.lp-hero h1 span {{ background: linear-gradient(92deg, #A78BFA, #22D3A6); -webkit-background-clip: text; background-clip: text; color: transparent; }}
.lp-hero p {{ color: var(--muted); font-size: 1.15rem; max-width: 640px; margin: 0 auto; }}
.lp-tag {{ display:inline-block; font-size: .72rem; letter-spacing: .22em; font-weight: 700; color: var(--hl);
  border: 1px solid rgba(244,184,96,.35); padding: .35rem .8rem; border-radius: 999px; background: rgba(244,184,96,.06); }}
.lp-step {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.2rem; height: 100%; }}
.lp-step .n {{ font-family: 'JetBrains Mono', monospace; color: var(--primary); font-weight: 600; font-size: .8rem; }}
.lp-step h4 {{ margin: .4rem 0 .35rem; font-size: 1.02rem; }}
.lp-step p {{ color: var(--muted); font-size: .88rem; margin: 0; }}
.lp-terminal {{ background: #0A0F1D; border: 1px solid var(--border); border-radius: 14px; padding: 1.1rem 1.3rem; font-family:'JetBrains Mono',monospace; font-size:.84rem; }}
.lp-footer {{ text-align:center; color: var(--muted); font-size: .8rem; padding: 2.5rem 0 1rem; border-top: 1px solid var(--border); margin-top: 3rem; }}
</style>
"""


def inject_css() -> None:
    html_block(CSS)


def section(title: str, icon_name: str | None = None) -> None:
    ic = icon(icon_name, 15, C["muted"]) if icon_name else ""
    html_block(f'<div class="cm-section">{ic}{esc(title)}</div>')


def page_header(eyebrow: str, title: str, sub: str = "", right_html: str = "") -> None:
    html_block(f"""<div style="display:flex;justify-content:space-between;align-items:flex-end;gap:1rem;flex-wrap:wrap;margin-bottom:.4rem">
      <div><div class="cm-eyebrow">{esc(eyebrow)}</div><div class="cm-title">{esc(title)}</div>
      {f'<p class="cm-sub">{esc(sub)}</p>' if sub else ''}</div><div>{right_html}</div></div>""")


def pill(text: str, color: str) -> str:
    return (f'<span class="cm-pill" style="color:{color};border-color:{color}55;background:{color}14">'
            f'{esc(text)}</span>')


def disclaimer() -> None:
    html_block('<div class="cm-disclaimer">All companies, figures and outcomes in CEO MODE are fictional simulation '
               'results based on simplified assumptions. They are not predictions or advice about real businesses.</div>')
