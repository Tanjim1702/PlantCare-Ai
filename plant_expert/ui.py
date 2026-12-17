import streamlit as st
from plant_expert.kb_loader import load_domain

@st.cache_resource
def domain():
    return load_domain()

def header(eyebrow, title, subtitle):
    st.markdown(f'<div class="page-heading"><div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def metric(label, value, note, icon):
    st.markdown(f'<div class="metric-card"><div class="metric-top"><span>{icon}</span><span class="metric-label">{label}</span></div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)

def status_badge(status):
    return {"supported":"Likely match", "possible":"Possible match", "unsupported":"Not supported", "not_indicated":"Not indicated"}.get(status, status.replace("_", " ").title())
