import streamlit as st
from plant_expert.ui import domain, header
from plant_expert.consultation import step_backward, run_forward
from plant_expert.explain import explain_why
from plant_expert.storage import save_consultation

d = domain()
header("GUIDED CONSULTATION", "Let's investigate the symptoms.", "The expert system asks only for observations needed by its current diagnostic reasoning path.")
st.markdown('<div class="notice">This prototype covers selected tomato and potato conditions. Choose <b>Unknown / not sure</b> whenever you cannot confidently assess a symptom. Unknown is not the same as No.</div>', unsafe_allow_html=True)
mode = st.radio("Choose reasoning method", ["Guided questions · Backward chaining", "Symptom checklist · Forward chaining"], horizontal=True, key="diagnosis_mode")
if mode.startswith("Guided"):
    names = {x["name"]: x["key"] for x in d.diseases}
    chosen = st.multiselect("Optional: focus on specific conditions", list(names), help="Leave blank to investigate every condition in the current knowledge base.")
    targets = [names[n] for n in chosen] or None
    if st.session_state.get("plant_targets") != targets:
        st.session_state.plant_targets = targets
        st.session_state.plant_answers = {}
        st.session_state.pop("plant_report", None)
    answers = st.session_state.setdefault("plant_answers", {})
    need, report = step_backward(d, answers, targets)
    if need:
        total = len(d.kb.reachable_leaves(d.disease(targets[0])["diagnosis"])) if targets and len(targets)==1 else len(d.observations)
        progress = min(len(answers) / max(total, 1), 0.96)
        st.progress(progress, text=f"Observation {len(answers)+1} · {len(answers)} answered so far")
        meta = d.observations[need.fact]
        st.markdown(f'<div class="question-card"><div class="question-meta">{meta["category"].upper()} · QUESTION {len(answers)+1}</div><h2>{meta["question"]}</h2><p>Choose the answer that best matches what you can observe on the plant.</p></div>', unsafe_allow_html=True)
        st.markdown("**Select your observation**")
        choice = st.radio("Answer", ["Unknown / not sure", "Yes", "No"], horizontal=True, key=f"answer_{need.fact}", label_visibility="collapsed")
        with st.expander("Why is the system asking this question?"):
            st.info(explain_why(need.why, d.vocab))
            st.caption("The question manager asks this because the fact is needed by a rule that may establish one of the selected diagnostic targets.")
        col1,col2=st.columns([1,4])
        with col1:
            if st.button("Save answer & continue", type="primary", use_container_width=True):
                answers[need.fact] = {"Yes": True, "No": False, "Unknown / not sure": None}[choice]
                st.session_state.plant_answers = answers
                st.rerun()
        with col2:
            if st.button("Start over", use_container_width=True):
                st.session_state.plant_answers = {}
                st.session_state.pop("plant_report", None)
                st.rerun()
        with st.expander("Review answers already provided"):
            for fact,value in answers.items():
                st.write(f"**{d.vocab.label(fact)}:** {('Yes' if value is True else 'No' if value is False else 'Unknown')}")
    else:
        st.session_state.plant_report = report
        st.success("Consultation complete. Your diagnostic findings are ready.")
        st.write(report.message)
        if st.button("View diagnostic report →", type="primary"):
            record_id = save_consultation(report, d, answers, st.session_state.get("plant_name", ""))
            st.session_state.latest_record_id = record_id
            st.session_state.latest_report = report
            st.session_state.latest_answers = answers.copy()
            st.switch_page("pages/results.py")
        if st.button("Run another consultation"):
            st.session_state.plant_answers = {}
            st.session_state.pop("plant_report", None)
            st.rerun()
else:
    st.markdown("#### Record symptoms by category")
    st.caption("Forward chaining evaluates all rules against the facts you provide. Unanswered items remain unknown.")
    plant_name = st.text_input("Plant / crop label (optional)", placeholder="e.g. Tomato plant 1")
    st.session_state.plant_name = plant_name
    choice_map = {"Unknown / not sure": None, "Yes": True, "No": False}
    answers = {}
    for category, facts in d.categories().items():
        with st.expander(category, expanded=(category == list(d.categories())[0])):
            for fact in facts:
                meta=d.observations[fact]
                icon = "🍃" if "Leaf" in category else "🌿" if "Wilting" in category else "🌦️" if "Environment" in category else "🍅"
                st.markdown(f'<div class="symptom-item">{icon} <b>{meta["label"].capitalize()}</b><div class="muted">{meta["question"]}</div></div>', unsafe_allow_html=True)
                pick=st.radio(meta["question"], list(choice_map), horizontal=True, key=f"forward_{fact}", label_visibility="collapsed")
                answers[fact]=choice_map[pick]
    if st.button("Run forward-chaining diagnosis →", type="primary", use_container_width=True):
        report=run_forward(d, answers)
        record_id=save_consultation(report,d,answers,plant_name)
        st.session_state.latest_report=report
        st.session_state.latest_answers=answers.copy()
        st.session_state.latest_record_id=record_id
        st.switch_page("pages/results.py")
