"""Coaching Pathway Tracker: Streamlit UI. Renders src/views.py output; no business logic here."""
import os
from collections import Counter

import altair as alt
import pandas as pd
import streamlit as st

from src import ai, metrics, store, views
from src.ingest import AS_OF, load_dataset

st.set_page_config(page_title="Coaching Pathway Tracker", layout="wide")


@st.cache_resource
def get_dataset():
    return load_dataset()


ds = get_dataset()

# ---------- Sidebar: role switch (no login, per the brief) and the AI switch ----------
st.sidebar.title("Coaching Pathway Tracker")
st.sidebar.caption(f"Data as of {AS_OF}. Synthetic data.")
role = st.sidebar.selectbox("View as", views.ROLES)

coach_id = None
if role == "Coach":
    coach_id = st.sidebar.selectbox("Coach", list(ds.coaches),
                                    format_func=lambda c: f"{ds.coaches[c]['coach_name']} ({c})")
    my_coachees = [c for c, r in ds.coachees.items() if r["coach_id"] == coach_id]
else:
    my_coachees = list(ds.coachees)
label = {"Coachee": "I am", "Sponsor": "Coachee I sponsor"}.get(role, "Coachee")
coachee_id = st.sidebar.selectbox(label, my_coachees,
                                  format_func=lambda c: f"{ds.coachees[c]['display_name']} ({c})")

# The admin switch is AI_ENABLED in .env; this toggle can only turn AI off for the session.
# shortcut: sets a process-wide env var, fine for one local user; per-user settings would need sessions.
allowed = st.session_state.setdefault("ai_allowed", ai.is_enabled())
if allowed:
    on = st.sidebar.toggle("AI on", value=True)
    os.environ["AI_ENABLED"] = "true" if on else "false"
st.sidebar.markdown(
    f"**AI:** on ({' → '.join(ai.active_provider_names())})" if ai.is_enabled()
    else "**AI:** off. Everything except AI drafts still works.")


# ---------- Renderers ----------
SESSION_HEADERS = {"session_date": "Date", "gas_rating": "Rating", "commitments_made": "Commitments made",
                   "commitments_kept": "Kept", "sponsor_checkin": "Sponsor check-in", "private_note": "Private note"}


def ts(iso: str | None) -> str:
    return "" if not iso else iso[:16].replace("T", " ") + " UTC"


def render_pathway(cid: str):
    p = views.pathway_view(ds, cid, role)
    st.subheader(f"{p['name']} ({p['coachee_id']})")
    st.caption(f"{p['function']} · {p['role_type']} · {p['bank']} · {p['location']} · "
               f"Track: {p['track']} · Coach: {p['coach']}")
    for alert in p["alerts"]:
        st.error(f"⚠ {alert}. Visible to the coach only; never sent to the AI.")
    st.metric("GAS score (mean of latest goal ratings)", "—" if p["gas"] is None else f"{p['gas']:+.2f}")
    for g in p["goals"]:
        st.markdown(f"#### {g['goal_id']} · {g['competency']}")
        st.write(g["statement"])
        marks = {k: [] for k in views.LEVEL_KEYS}
        if g["baseline"] is not None:
            marks[f"{g['baseline']:+d}".replace("+0", "0")].append("baseline")
        if g["latest"] is not None:
            marks[f"{g['latest']:+d}".replace("+0", "0")].append("latest")
        st.dataframe(pd.DataFrame([{"Level": k, "Description": t, "": ", ".join(marks[k])}
                                   for k, t in g["levels"].items()]), hide_index=True)
        cols = st.columns(2)
        cols[0].write(f"Baseline: {'not recorded' if g['baseline'] is None else g['baseline']} · "
                      f"Latest: {'not rated yet' if g['latest'] is None else g['latest']}")
        if g["trend"]:
            trend = pd.DataFrame(g["trend"], columns=["Date", "GAS rating"])
            cols[0].altair_chart(alt.Chart(trend).mark_line(point=True).encode(
                x="Date:T", y=alt.Y("GAS rating:Q", scale=alt.Scale(domain=[-2, 2]), axis=alt.Axis(tickCount=5))))
        cols[1].dataframe(pd.DataFrame(g["sessions"]).rename(columns=SESSION_HEADERS), hide_index=True)


def render_caseload():
    rows = views.caseload_view(ds, role, coach_id)
    if role == "Coach":
        for cid in (r["coachee_id"] for r in rows):
            if reason := metrics.flag_escalation(ds, cid):
                st.error(f"{ds.coachees[cid]['display_name']} ({cid}): {reason}")
    st.markdown(f"**Flags:** {', '.join(f.label for f in metrics.FLAGS if role == 'Coach' or not f.coach_only)}")
    st.dataframe(pd.DataFrame([{"ID": r["coachee_id"], "Coachee": r["name"], "Coach": r["coach"],
                                "GAS": "—" if r["gas"] is None else f"{r['gas']:+.2f}", "Flags": r["flags"]}
                               for r in rows]), hide_index=True)
    st.markdown("**Coach capacity** (active coachees vs maximum)")
    cap = [r for r in metrics.coach_caseload(ds) if role == "Partner" or r["coach_id"] == coach_id]
    st.dataframe(pd.DataFrame([{"Coach": r["name"], "Active": r["active"], "Max": r["max"],
                                "Over max": "YES" if r["over_max"] else ""} for r in cap]), hide_index=True)


def render_outcomes():
    s = metrics.cohort_summary(ds)
    c1, c2 = st.columns(2)
    c1.metric("Cohort GAS score", f"{s['mean']:+.2f}", help=f"n = {s['n']} coachees")
    c2.metric("Coachees at 0 or above", f"{s['share']:.0%}", help=f"{s['at_or_above_0']} of {s['n']}")
    st.info(f"**Formula.** {metrics.GAS_FORMULA}")
    for field, title in (("role_type", "Finance vs non-finance role"),
                         ("nationalisation_track", "Nationalisation track")):
        st.markdown(f"**{title}**")
        st.dataframe(pd.DataFrame([{"Group": k, "n": v["n"], "Mean GAS": f"{v['mean']:+.2f}"}
                                   for k, v in metrics.split_summary(ds, field).items()]), hide_index=True)
    st.caption("Groups of 4 to 11 people: treat differences as signals to look into, not proof.")


def render_issues():
    counts = Counter(i.action for i in ds.issues)
    st.markdown(f"**{len(ds.issues)} data issues found:** {counts['block']} blocked (left out), "
                f"{counts['flag']} flagged (kept, shown with a warning), {counts['correct']} corrected (in code, never in the file).")
    st.dataframe(pd.DataFrame([i.__dict__ for i in ds.issues]), hide_index=True,
                 height=35 * (len(ds.issues) + 1) + 3)  # show every issue without scrolling


def render_ai_draft():
    coach_name = ds.coaches[coach_id]["coach_name"]
    st.markdown("Draft the 5 GAS levels for a new goal. The AI sees **only** the goal text and the "
                "competency, never notes or escalations. You edit and approve; nothing counts until approved.")
    target = st.selectbox("For coachee", my_coachees, key="ai_coachee",
                          format_func=lambda c: f"{ds.coachees[c]['display_name']} ({c})")
    goal = st.text_input("Goal statement", placeholder="Improve delegation so that: …")
    competency = st.text_input("Competency", placeholder="Delegation")
    if not ai.is_enabled():
        st.caption("AI is off: drafting is disabled. Write the levels by hand in the coaching session.")
    if st.button("Draft with AI", disabled=not ai.is_enabled() or not goal.strip()):
        try:
            with st.spinner("Drafting…"):
                levels, provider = ai.draft_gas_levels(goal, competency)
            store.save_draft("gas_levels", target, {"goal": goal, "competency": competency, **levels}, provider)
        except ai.AIUnavailable as e:
            st.error(f"AI unavailable: {e}")

    records = store.list_records(target)
    pending = [r for r in records if r["status"] == "draft"]
    if pending:
        rec = pending[-1]
        st.markdown(f"##### Draft · from {rec['provider']} · {ts(rec['created_at'])} · not yet approved")
        for w in ai.level_warnings({k: rec["payload"][k] for k in views.LEVEL_KEYS}, rec["payload"]["goal"]):
            st.warning(w)
        with st.form(f"approve_{rec['id']}"):
            edited = {k: st.text_input(f"Level {k}", rec["payload"][k]) for k in views.LEVEL_KEYS}
            if st.form_submit_button(f"Approve as {coach_name}"):
                store.approve(rec["id"], coach_name,
                              {"goal": rec["payload"]["goal"], "competency": rec["payload"]["competency"], **edited})
                st.rerun()
    if records:
        st.markdown("**History**")
        st.dataframe(pd.DataFrame([{"Label": r["label"], "Goal": r["payload"]["goal"], "Provider": r["provider"],
                                    "Created": ts(r["created_at"]), "Approved by": r["approved_by"],
                                    "Approved at": ts(r["approved_at"])} for r in records]), hide_index=True)
        for r in (r for r in records if r["status"] == "approved"):
            with st.expander(f"Approved levels: {r['payload']['goal']} ({r['approved_by']}, {ts(r['approved_at'])})"):
                for k in views.LEVEL_KEYS:
                    changed = " *(edited by coach)*" if r["final_payload"][k] != r["payload"][k] else ""
                    st.markdown(f"**{k}** {r['final_payload'][k]}{changed}")


# ---------- Tabs per role ----------
TABS = {
    "Partner": [("Outcomes", render_outcomes), ("Caseload", render_caseload),
                ("Pathway", lambda: render_pathway(coachee_id)), ("Data issues", render_issues)],
    "Coach": [("Caseload", render_caseload), ("Pathway", lambda: render_pathway(coachee_id)),
              ("AI draft", render_ai_draft), ("Data issues", render_issues)],
    "Sponsor": [("Pathway", lambda: render_pathway(coachee_id))],
    "Coachee": [("My pathway", lambda: render_pathway(coachee_id))],
}
for tab, render in zip(st.tabs([name for name, _ in TABS[role]]), [r for _, r in TABS[role]]):
    with tab:
        render()
