import streamlit as st
from plant_expert.ui import domain,header

d=domain()
header("DOMAIN KNOWLEDGE", "Disease knowledge base", "Browse the conditions, symptom patterns, inference rules and source pointers currently encoded in the prototype.")
search=st.text_input("Search diseases or symptoms",placeholder="Try: leaf spots, wilt, late blight…")
types=sorted({x["type"] for x in d.diseases})
selected=st.selectbox("Filter by condition type",["All types"]+types)
for disease in d.diseases:
    related=[r for r in d.kb.rules if disease["key"].replace("_"," ").split()[0] in (r.conclusion+" "+" ".join(x.fact for x in r.premises)).lower()]
    hay=(disease["name"]+" "+disease["type"]+" "+disease["distinguish"]+" "+" ".join(d.vocab.label(x.fact) for r in related for x in r.premises)).lower()
    if selected!="All types" and disease["type"]!=selected: continue
    if search and search.lower() not in hay: continue
    with st.expander(f"{disease['name']} · {disease['type']}"):
        st.markdown(f"**Distinguishing features**\n\n{disease['distinguish']}")
        st.markdown("**Diagnostic stages**")
        st.write(f"Symptom suspicion: `{disease['suspect']}`")
        st.write(f"Additional support: `{disease['support']}`")
        st.write(f"Likely-match conclusion: `{disease['diagnosis']}`")
        relevant=[r for r in d.kb.rules if r.conclusion in {disease['suspect'],disease['support'],disease['diagnosis']}]
        if relevant:
            st.markdown("**Associated rules**")
            for rule in relevant:
                st.code(d.vocab.rule(rule),language="text")
                if rule.note: st.caption(rule.note)
                if rule.sources: st.caption("Source pointers: "+", ".join(rule.sources))
        else: st.caption("No direct rules found for this disease entry.")
st.markdown("## Source register")
st.warning(d.sources and "These are publisher-level source pointers from the supplied knowledge base, not complete citations. Individual rule-to-source verification is still required." or "No source register is available.")
for key,value in d.sources.items(): st.markdown(f"**{key}** — {value}")
st.markdown(f'<div class="disclaimer">ℹ️ {d.disclaimer}</div>',unsafe_allow_html=True)
