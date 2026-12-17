import streamlit as st
from plant_expert.ui import domain, header, metric
from plant_expert.storage import list_consultations

d = domain()
header("YOUR PLANT HEALTH WORKSPACE", "A clearer view of plant health.", "Explore symptoms, investigate likely conditions and see exactly how the expert system reaches its conclusions.")
st.markdown('<div class="hero"><div class="hero-copy"><div class="hero-kicker">EXPLAINABLE · RULE-BASED · EDUCATIONAL</div><h2>Healthy plants start<br/>with better observations.</h2><p>Begin a guided consultation and let the system connect reported symptoms to its documented diagnostic rules.</p></div><div class="hero-art">🌱</div></div>', unsafe_allow_html=True)
rows = list_consultations(1000)
count = len(rows)
likely = sum(1 for r in rows if r["outcome"] == "diagnosis")
c1,c2,c3,c4 = st.columns(4)
with c1: metric("Knowledge rules", len(d.kb.rules), "Explicit IF–THEN rules", "⚙️")
with c2: metric("Conditions covered", len(d.diseases), "Tomato and potato scope", "🍃")
with c3: metric("Consultations saved", count, "Stored in local SQLite", "🗂️")
with c4: metric("Reasoning methods", "02", "Forward + backward chaining", "🧠")
st.markdown("<div class='section-title'>Start here</div>", unsafe_allow_html=True)
a,b=st.columns([1.15,1])
with a:
    st.markdown('<div class="feature-card feature-primary"><div class="feature-icon">🩺</div><h3>Start a new diagnosis</h3><p>Answer focused questions about leaf, stem, fruit and growing-condition symptoms. Unknown is kept separate from No.</p></div>', unsafe_allow_html=True)
    if st.button("Begin consultation  →", type="primary", use_container_width=True): st.switch_page("pages/diagnosis.py")
with b:
    st.markdown('<div class="feature-card"><div class="feature-icon">🧠</div><h3>Explore the reasoning</h3><p>Understand how facts activate rules, how conclusions are derived and how forward and backward chaining differ.</p></div>', unsafe_allow_html=True)
    if st.button("Explore the expert system  →", use_container_width=True): st.switch_page("pages/how_it_works.py")
st.markdown("<div class='section-title'>Recent consultations</div>", unsafe_allow_html=True)
if rows:
    for row in rows[:5]:
        dt = row["created_at"].replace("T", " ").replace("+00:00", " UTC")
        st.markdown(f'<div class="history-row"><div><strong>#{row["id"]} · {row["mode"].title()} chaining</strong><div class="muted">{dt}</div></div><div class="status-pill">{row["outcome"].replace("_", " ").title()}</div></div>', unsafe_allow_html=True)
    if st.button("View all history →"): st.switch_page("pages/history.py")
else:
    st.markdown('<div class="empty-state">🌿 <b>No consultations yet</b><br/>Your completed diagnostic sessions will appear here.</div>', unsafe_allow_html=True)
st.markdown(f'<div class="disclaimer">ℹ️ {d.disclaimer}</div>', unsafe_allow_html=True)
st.caption(f"Knowledge base v{d.rule_meta.get('rule_base_version','—')} · {d.rule_meta.get('review_status','Draft')}")
