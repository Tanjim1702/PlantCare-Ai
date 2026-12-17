import streamlit as st
from plant_expert.ui import domain,header

d=domain()
header("TRANSPARENT REASONING", "How the expert system works", "The system uses explicit IF–THEN rules and records how user observations support each conclusion.")
st.markdown('<div class="process-grid"><div><span>01</span><h3>Observe</h3><p>The user reports symptoms and growing conditions. Yes, No and Unknown are kept distinct.</p></div><div><span>02</span><h3>Reason</h3><p>The inference engine matches known facts against reusable rules in the knowledge base.</p></div><div><span>03</span><h3>Explain</h3><p>The system records which rules fired, what facts they used and what remains unresolved.</p></div><div><span>04</span><h3>Review</h3><p>Findings are presented as possible matches with supporting and contradicting evidence.</p></div></div>',unsafe_allow_html=True)
st.markdown("## Compare the two reasoning methods")
left,right=st.columns(2)
with left:
    st.markdown("### Forward chaining")
    st.markdown("Starts with known observations and works toward any conclusions those facts support.")
    st.graphviz_chart("""digraph F { rankdir=TB; node [shape=box,style="rounded,filled",fontname="Arial",color="#c8ddce",fillcolor="#eff7f0"]; edge [color="#6b9b7d"]; A [label="User observations"]; B [label="Match applicable rules"]; C [label="Add inferred facts"]; D [label="More rules?"]; E [label="Supported conclusions"]; A->B->C->D; D->B [label="yes"]; D->E [label="no"]; }""", use_container_width=True)
with right:
    st.markdown("### Backward chaining")
    st.markdown("Starts with a target diagnosis and asks only for missing observations needed to test it.")
    st.graphviz_chart("""digraph B { rankdir=TB; node [shape=box,style="rounded,filled",fontname="Arial",color="#c8ddce",fillcolor="#eff7f0"]; edge [color="#6b9b7d"]; A [label="Target diagnosis"]; B [label="Find rules for target"]; C [label="Check premises"]; D [label="Ask missing observations"]; E [label="Supported / unresolved"]; A->B->C->D->E; }""", use_container_width=True)
st.markdown("## Three-valued facts")
a,b,c=st.columns(3)
a.metric("Yes", "True", "Feature reported present")
b.metric("No", "False", "Feature reported absent")
c.metric("Unknown", "None", "Cannot determine / not established")
st.markdown("## Rule base overview")
st.write(f"The current knowledge base contains **{len(d.kb.rules)} rules**, **{len(d.observations)} observable facts**, and **{len(d.diseases)} disease or disorder entries**.")
with st.expander("View all rules"):
    for rule in d.kb.rules:
        st.code(d.vocab.rule(rule),language="text")
st.markdown("## Important limitations")
st.warning(d.disclaimer)
