import json
import streamlit as st
from plant_expert.ui import domain, header, status_badge
from plant_expert.storage import get_consultation, save_consultation
from plant_expert.consultation import SUPPORTED, POSSIBLE, UNSUPPORTED, NOT_INDICATED
from plant_expert.explain import explain_how, explain_why_not

d=domain()
header("CONSULTATION OUTPUT", "Diagnostic findings", "Review the possible matches, evidence, unanswered observations and the exact rules activated during this consultation.")
report=st.session_state.get("latest_report")
record_id=st.session_state.get("latest_record_id")
if report is None and record_id:
    saved=get_consultation(record_id)
    if saved:
        payload=json.loads(saved["report_json"])
        st.info("Showing the saved summary for this consultation. Detailed interactive provenance is available immediately after a live consultation.")
        st.markdown(f"### {payload['message']}")
        for f in payload["findings"]:
            if f["status"] != NOT_INDICATED:
                with st.container(border=True):
                    st.subheader(f["name"])
                    st.caption(status_badge(f["status"]))
                    if f["evidence_for"]: st.write("**Supporting evidence:** " + "; ".join(f["evidence_for"]))
                    if f["evidence_against"]: st.write("**Evidence against:** " + "; ".join(f["evidence_against"]))
                    if f["still_needed"]: st.write("**Still needed:** " + "; ".join(f["still_needed"]))
        st.write("**Rules fired:** " + (", ".join(x["rule_id"] for x in payload["fired"]) or "None"))
        st.caption(payload["disclaimer"])
        st.stop()
if report is None:
    st.markdown('<div class="empty-state">No current report is available. Complete a consultation to see its findings here.</div>',unsafe_allow_html=True)
    if st.button("Start a diagnosis",type="primary"): st.switch_page("pages/diagnosis.py")
    st.stop()

outcome_label={"diagnosis":"One likely match", "ambiguous":"Multiple supported matches", "no_diagnosis":"No supported diagnosis yet"}.get(report.outcome,"Consultation result")
st.markdown(f'<div class="result-banner"><div class="result-icon">{ "✓" if report.outcome=="diagnosis" else "?" if report.outcome=="ambiguous" else "i" }</div><div><div class="eyebrow">{outcome_label.upper()}</div><h2>{report.message}</h2><p>These are rule-supported possibilities within a limited educational knowledge base, not confirmed diagnoses.</p></div></div>',unsafe_allow_html=True)

shown=[f for f in report.findings if f.status != NOT_INDICATED]
if not shown:
    st.info("No covered disease pattern was indicated by the observations. This does not mean the plant is healthy; the issue may be outside this prototype's scope.")
for finding in sorted(shown,key=lambda x:{SUPPORTED:0,POSSIBLE:1,UNSUPPORTED:2}.get(x.status,3)):
    with st.container(border=True):
        left,right=st.columns([3,1])
        with left:
            st.subheader(finding.name)
            st.caption(f"{finding.status.replace('_',' ').title()} · {next(x['type'] for x in d.diseases if x['key']==finding.key)}")
        with right:
            st.markdown(f'<div class="finding-status status-{finding.status}">{status_badge(finding.status)}</div>',unsafe_allow_html=True)
        if finding.evidence_for:
            st.markdown("**Supporting evidence**")
            for item in finding.evidence_for: st.markdown(f"- <span class='evidence-good'>●</span> {item}",unsafe_allow_html=True)
        if finding.evidence_against:
            st.markdown("**Evidence against**")
            for item in finding.evidence_against: st.markdown(f"- <span class='evidence-bad'>●</span> {item}",unsafe_allow_html=True)
        if finding.answered_unknown:
            st.markdown("**Could not determine**")
            st.write(", ".join(finding.answered_unknown))
        if finding.still_needed:
            st.markdown("**Additional observations that could help**")
            for item in finding.still_needed: st.write("• " + item)
        if finding.distinguish: st.caption("Distinguishing features: " + finding.distinguish)
        if finding.recommendation:
            st.info(finding.recommendation)
        if finding.status == SUPPORTED:
            diag=next(x["diagnosis"] for x in d.diseases if x["key"]==finding.key)
            with st.expander("How did the system reach this finding?"):
                st.code(explain_how(report.memory,diag,d.vocab),language="text")
        elif finding.status == UNSUPPORTED:
            diag=next(x["diagnosis"] for x in d.diseases if x["key"]==finding.key)
            with st.expander("Why was this not concluded?"):
                st.code(explain_why_not(d.kb,diag,report.memory,d.vocab),language="text")

st.markdown("## Reasoning trace")
st.caption("The visualization reflects the rules that actually fired during this consultation.")
if report.fired:
    nodes=['digraph G { rankdir=LR; graph [bgcolor="transparent", pad="0.25", nodesep="0.28", ranksep="0.45"]; node [fontname="Arial", fontsize=9, color="#c8ddce", fontcolor="#173f35"]; edge [color="#6b9b7d", arrowsize=0.65];']
    seen_facts=set()
    for i,item in enumerate(report.fired):
        rule=next(r for r in d.kb.rules if r.id==item.rule_id)
        rid=f'rule_{i}'
        nodes.append(f'{rid} [shape=box, style="rounded,filled", fillcolor="#e2f1e6", label="{item.rule_id}\\n{d.vocab.label(item.conclusion)}"];')
        for j,lit in enumerate(rule.premises):
            fid=f'fact_{i}_{j}'
            fact_label=d.vocab.label(lit.fact) + (" (absent)" if not lit.positive else "")
            nodes.append(f'{fid} [shape=ellipse, style="filled", fillcolor="#f5f8f4", label="{fact_label}"];')
            nodes.append(f'{fid} -> {rid};')
        outid=f'out_{i}'
        nodes.append(f'{outid} [shape=ellipse, style="filled", fillcolor="#d4ead9", label="{d.vocab.label(item.conclusion)}"];')
        nodes.append(f'{rid} -> {outid};')
    nodes.append('}')
    st.graphviz_chart("\n".join(nodes),use_container_width=True)
else:
    st.info("No rule reached a firing condition. The answers may have been incomplete or contradicted required premises.")

fired_ids={x.rule_id for x in report.fired}
with st.expander(f"Rule activation details · {len(fired_ids)} rules fired"):
    if fired_ids:
        for item in report.fired:
            rule=next(r for r in d.kb.rules if r.id==item.rule_id)
            st.markdown(f"**{item.step}. {rule.id}** — {d.vocab.label(rule.conclusion)}")
            st.code(d.vocab.rule(rule),language="text")
            st.caption(rule.note or "No additional rule note.")
    else: st.write("No rules fired.")

with st.expander("Working memory · user facts vs inferred facts"):
    facts=report.memory.records()
    if facts:
        for rec in facts:
            value="Yes" if rec.value is True else "No" if rec.value is False else "Unknown"
            origin="USER REPORTED" if rec.origin=="user" else "INFERRED"
            st.markdown(f'<div class="fact-row"><div><b>{d.vocab.label(rec.name)}</b><div class="muted">{origin}{(" · via "+rec.rule_id) if rec.rule_id else ""}</div></div><span class="fact-value">{value}</span></div>',unsafe_allow_html=True)
    else: st.write("No facts recorded.")

with st.expander("Consultation statistics"):
    a,b,c=st.columns(3)
    a.metric("Questions asked",len(report.questions))
    b.metric("Rules fired",len(report.fired))
    c.metric("Rules considered",report.rules_considered)
    st.write(f"Reasoning mode: **{report.mode.title()} chaining**")
    st.write(f"Known user observations: **{report.user_facts_given}**")

st.markdown(f'<div class="disclaimer">ℹ️ {d.disclaimer}</div>',unsafe_allow_html=True)
a,b=st.columns(2)
with a:
    if st.button("Start another diagnosis",type="primary",use_container_width=True):
        st.session_state.plant_answers={}; st.session_state.pop("plant_report",None); st.switch_page("pages/diagnosis.py")
with b:
    if st.button("View consultation history",use_container_width=True): st.switch_page("pages/history.py")
