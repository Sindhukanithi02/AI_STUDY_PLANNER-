import streamlit as st
from datetime import date
import importlib

import planner

# Streamlit can retain imported helper modules during a hot reload. Reloading this
# small local module keeps app.py and planner.py in sync after future edits.
planner = importlib.reload(planner)

st.set_page_config(page_title="AI Study Planner Agent", page_icon="📚", layout="wide")

st.markdown("""
<style>
.main { background: #f5f7fb; }
.hero { font-size: 2.4rem; font-weight: 800; color: #1e3a8a; }
.sub { font-size: 1.05rem; color: #4b5563; margin-bottom: 1rem; }
.resource-card, .topic-card { background: white; border: 1px solid #dbeafe; border-radius: 14px; padding: 16px; margin: 10px 0; box-shadow: 0 2px 8px rgba(30,58,138,.08); }
.resource-card h3 { color: #1e3a8a; margin: 0 0 6px; }
.resource-card p { color: #64748b; margin: 0 0 12px; }
.resource-link { display: inline-block; color: white !important; text-decoration: none !important; padding: 8px 12px; border-radius: 8px; margin-right: 8px; font-weight: 600; }
.google-link { background: #2563eb; }
.youtube-link { background: #dc2626; }
</style>
""", unsafe_allow_html=True)

if "plan" not in st.session_state:
    st.session_state.plan = None
if "completed" not in st.session_state:
    st.session_state.completed = set()


def update_completion(session_id):
    """Keep progress metrics in sync as soon as a checkbox is changed."""
    if st.session_state.get(f"complete-{session_id}"):
        st.session_state.completed.add(session_id)
    else:
        st.session_state.completed.discard(session_id)


st.sidebar.title("📚 Study Planner")
st.sidebar.info("Build a topic-by-topic plan, then mark sessions complete as you study.")
st.sidebar.success("💡 Tip: Work in focused blocks and take short breaks.")

st.markdown("<div class='hero'>📚 AI-Powered Personal Study Planner</div>", unsafe_allow_html=True)
st.markdown("<div class='sub'>Enter your subjects and topics. Your plan is generated through your exam date and updates as you make progress.</div>", unsafe_allow_html=True)

with st.form("planner_form"):
    left, right = st.columns([1.2, 1])
    with left:
        name = st.text_input("Student name")
        subjects_raw = st.text_area(
            "Subjects and topics",
            placeholder="APIs\nPython\nDBMS: SQL joins, Normalization",
            help="Use one subject per line. The planner expands common subjects into an important-topic syllabus. You can also add your own topics after a colon, separated by commas.",
            height=180,
        )
        goal = st.selectbox("Study goal", ["Semester Exams", "Mid Exams", "Placement", "Certification", "Daily Study"])
    with right:
        exam_date = st.date_input("Exam date", min_value=date.today())
        study_hours = st.slider("Study hours per day", 1, 12, 4)
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    generate = st.form_submit_button("🚀 Generate / refresh study plan", use_container_width=True)

if generate:
    subject_topics = planner.parse_subjects(subjects_raw)
    if not name.strip():
        st.error("Please enter your name.")
    elif not subject_topics:
        st.error("Please add at least one subject.")
    else:
        try:
            subject_topics = planner.expand_subject_topics(subject_topics)
            st.session_state.plan = planner.study_planner_agent(
                name.strip(), subject_topics, goal, exam_date, study_hours, difficulty
            )
            st.session_state.completed = set()
            st.success("Your personalised study plan is ready.")
        except (TypeError, ValueError) as error:
            st.session_state.plan = None
            st.error(f"Unable to create the plan: {error}")

plan = st.session_state.plan
if plan:
    all_sessions = [session for day in plan["dated_plan"] for session in day["sessions"]]
    done = len(st.session_state.completed)
    progress = done / len(all_sessions) if all_sessions else 0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("📖 Subjects", len(plan["subject_topics"]))
    m2.metric("⏰ Hours per day", plan["daily_hours"])
    m3.metric("📅 Days left", plan["days_left"])
    m4.metric("🎯 Progress", f"{progress:.0%}")
    st.progress(progress, text=f"{done} of {len(all_sessions)} planned sessions complete")

    schedule_tab, priorities_tab, revision_tab, tips_tab, resources_tab, download_tab = st.tabs([
        "📅 Schedule", "⭐ Important Topics", "📖 Revision", "💡 Tips", "🔎 Resources", "📥 Download"
    ])
    with schedule_tab:
        for day in plan["dated_plan"]:
            with st.expander(day["date"].strftime("%A, %d %B %Y"), expanded=day["date"] == date.today()):
                for session in day["sessions"]:
                    key = f"complete-{session['id']}"
                    checked = st.checkbox(
                        f"{session['start']}–{session['end']} · {session['type']}: {session['subject']} — {session['topic']}",
                        value=session["id"] in st.session_state.completed,
                        key=key,
                        on_change=update_completion,
                        args=(session["id"],),
                    )
    with priorities_tab:
        st.subheader("Important topics and focus time")
        st.caption("Topics are expanded from a practical subject syllabus and ranked using the selected difficulty and exam-focused concept patterns.")
        for item in plan.get("topic_guidance", []):
            priority_icon = "🔴" if item["priority"] == "Critical" else "🟠" if item["priority"] == "High" else "🔵"
            st.markdown(
                f"<div class='topic-card'><b>{priority_icon} {item['priority']} · {item['subject']} — {item['topic']}</b><br>"
                f"Recommended focus: <b>{item['recommended_minutes']} minutes</b><br>"
                f"{item['focus']}</div>",
                unsafe_allow_html=True,
            )
            if item.get("prerequisites"):
                st.caption(f"Prerequisites: {', '.join(item['prerequisites'])}")
    with revision_tab:
        st.subheader("Topic-by-topic revision timeline")
        for item in plan.get("topic_guidance", []):
            timeline = item.get("timeline", {})
            st.markdown(
                f"**{item['subject']} — {item['topic']}**  \n"
                f"Learn: `{timeline.get('learn', '—')}` → Practice: `{timeline.get('practice', '—')}` → Revise: `{timeline.get('revise', '—')}`  \n"
                f"_{item['revision_tip']}_"
            )
        st.divider()
        st.subheader("Revision routine")
        for item in plan["revision"]:
            st.write("•", item)
        st.info(plan["quote"])
    with tips_tab:
        st.subheader("Topic-specific study tips")
        for item in plan.get("topic_guidance", []):
            st.write(f"**{item['subject']} — {item['topic']}:** {item.get('study_tip', item['focus'])}")
        st.divider()
        st.subheader("Study and wellbeing")
        for item in plan["tips"] + plan["wellness"]:
            st.write("•", item)
    with resources_tab:
        st.subheader("Your personalised learning hub")
        st.caption("Each search uses the exact subjects and topics from your plan. Use Google for notes and practice questions; use YouTube for full visual explanations.")
        for subject, links in plan["resources"].items():
            # Supports plans generated before YouTube links were added.
            if isinstance(links, str):
                links = {"google": links, "youtube": f"https://www.youtube.com/results?search_query={subject}+tutorial"}
            google_link = links.get("google", links.get("web", "https://www.google.com"))
            topics = ", ".join(plan["subject_topics"].get(subject, []))
            st.markdown(
                f"<div class='resource-card'>"
                f"<h3>📘 {subject}</h3>"
                f"<p>Topics: {topics}</p>"
                f"<a class='resource-link google-link' href='{google_link}' target='_blank'>🔎 Google notes & practice</a>"
                f"<a class='resource-link youtube-link' href='{links['youtube']}' target='_blank'>▶ YouTube tutorials</a>"
                f"</div>",
                unsafe_allow_html=True,
            )
    with download_tab:
        lines = [f"Study plan for {plan['name']}", f"Goal: {plan['goal']}", ""]
        for day in plan["dated_plan"]:
            lines.append(day["date"].strftime("%A, %d %B %Y"))
            lines.extend(f"  {s['start']}-{s['end']} | {s['type']} | {s['subject']}: {s['topic']}" for s in day["sessions"])
            lines.append("")
        st.download_button("📥 Download study plan", "\n".join(lines), "study-plan.txt", "text/plain", use_container_width=True)
else:
    st.info("Add your subjects and topics above, then generate your first study plan.")
