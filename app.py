from pathlib import Path
import streamlit as st
from plant_expert.kb_loader import load_domain
from plant_expert.storage import init_db

ROOT = Path(__file__).parent
st.set_page_config(page_title="PlantCare AI | Plant Disease Expert System", page_icon="🌿", layout="wide", initial_sidebar_state="expanded")
css = ROOT / "assets" / "style.css"
st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

@st.cache_resource
def get_domain():
    return load_domain()

domain = get_domain()
init_db()
pages = [
    st.Page("pages/dashboard.py", title="Dashboard", icon="🏡", default=True),
    st.Page("pages/diagnosis.py", title="New diagnosis", icon="🩺"),
    st.Page("pages/results.py", title="Latest results", icon="📋"),
    st.Page("pages/history.py", title="Diagnosis history", icon="🕘"),
    st.Page("pages/knowledge_base.py", title="Knowledge base", icon="📚"),
    st.Page("pages/how_it_works.py", title="How it works", icon="🧠"),
]
pg = st.navigation(pages, position="hidden")

with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-mark">🌿</div><div><div class="brand-name">PlantCare <span>AI</span></div><div class="brand-sub">DIAGNOSTIC EXPERT SYSTEM</div></div></div>', unsafe_allow_html=True)
    st.markdown("<div class='sidebar-label'>WORKSPACE</div>", unsafe_allow_html=True)
    st.markdown("<div class='sidebar-note'>A transparent, rule-based plant health assistant. Explore symptoms, evidence and the rules behind each result.</div>", unsafe_allow_html=True)
    st.divider()
    for page, label, icon in zip(pages, ["Dashboard", "New diagnosis", "Latest results", "Diagnosis history", "Knowledge base", "How it works"], ["🏡", "🩺", "📋", "🕘", "📚", "🧠"]):
        if st.button(f"{icon}  {label}", key=f"nav_{label}", use_container_width=True, type="primary" if page == pg else "secondary"):
            st.switch_page(page)
    st.markdown("<div class='sidebar-foot'>39 RULES · 7 CONDITIONS<br/>EDUCATIONAL PROTOTYPE<br/>Not a laboratory diagnosis</div>", unsafe_allow_html=True)

pg.run()
