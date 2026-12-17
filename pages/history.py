import json
import streamlit as st
from datetime import datetime
from plant_expert.ui import header
from plant_expert.storage import list_consultations,get_consultation,delete_consultation,clear_history

header("LOCAL RECORDS", "Diagnosis history", "Completed consultations are stored locally in a SQLite database on this computer.")
rows=list_consultations(250)
if not rows:
    st.markdown('<div class="empty-state">🗂️ <b>No saved consultations</b><br/>Complete a diagnosis and its report will be stored here.</div>',unsafe_allow_html=True)
    if st.button("Start a diagnosis",type="primary"): st.switch_page("pages/diagnosis.py")
    st.stop()
q=st.text_input("Search history",placeholder="Search by result, reasoning mode or consultation number")
filtered=[r for r in rows if q.lower() in (str(r["id"])+r["summary"]+r["mode"]+r["outcome"]).lower()]
st.caption(f"Showing {len(filtered)} of {len(rows)} saved consultations")
for row in filtered:
    dt=row["created_at"].replace("T"," ").replace("+00:00"," UTC")
    with st.expander(f"#{row['id']} · {row['outcome'].replace('_',' ').title()} · {dt}"):
        st.write(f"**Reasoning:** {row['mode'].title()} chaining")
        st.write(row["summary"])
        payload=json.loads(get_consultation(row["id"])["report_json"])
        for finding in payload["findings"]:
            if finding["status"]!="not_indicated":
                st.markdown(f"**{finding['name']}** — {finding['status'].replace('_',' ').title()}")
                if finding["evidence_for"]: st.write("Supporting: "+"; ".join(finding["evidence_for"]))
                if finding["evidence_against"]: st.write("Against: "+"; ".join(finding["evidence_against"]))
        st.caption("Rules fired: " + (", ".join(x["rule_id"] for x in payload["fired"]) or "none"))
        if st.button("Delete this record",key=f"delete_{row['id']}"):
            delete_consultation(row["id"]); st.rerun()
col1,col2=st.columns(2)
with col1:
    if st.button("Export history as JSON"):
        export=[]
        for row in rows:
            full=get_consultation(row["id"])
            export.append({"id":row["id"],"created_at":row["created_at"],"report":json.loads(full["report_json"]),"answers":json.loads(full["answers_json"])})
        st.download_button("Download JSON file",json.dumps(export,indent=2),file_name="plantcare_history.json",mime="application/json")
with col2:
    if st.button("Clear all history",type="secondary"):
        st.session_state.confirm_clear=True
if st.session_state.get("confirm_clear"):
    st.warning("This permanently deletes all locally saved consultation records.")
    x,y=st.columns(2)
    with x:
        if st.button("Confirm delete all",type="primary"):
            clear_history(); st.session_state.confirm_clear=False; st.rerun()
    with y:
        if st.button("Cancel"):
            st.session_state.confirm_clear=False; st.rerun()
