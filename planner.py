from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from itertools import cycle
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
import json
import random


HIGH_VALUE_KEYWORDS = (
    "algorithm", "data structure", "problem", "sql", "join", "normalization",
    "deadlock", "scheduling", "network", "security", "api", "oop", "recursion",
    "calculus", "numerical", "derivative", "integration",
)

SUBJECT_TOPIC_CATALOG = {
    "python": ["Python syntax and variables", "Data types and type conversion", "Control flow", "Functions and scope", "Lists, tuples, sets, and dictionaries", "Strings and comprehensions", "Object-oriented programming", "Exception handling", "File handling", "Modules and packages", "Virtual environments and dependency management", "Iterators and generators", "Decorators", "Testing and debugging", "Working with APIs and JSON"],
    "java": ["Java syntax and variables", "Data types and operators", "Control flow", "Methods and scope", "Arrays and strings", "Object-oriented programming", "Inheritance and polymorphism", "Interfaces and abstract classes", "Exception handling", "Collections framework", "Generics", "File handling", "Multithreading", "JDBC and database connectivity", "Testing and debugging"],
    "dbms": ["Database fundamentals", "ER modelling", "Relational model", "SQL basics", "SQL joins", "Aggregate functions and subqueries", "Functional dependencies", "Normalization", "Transactions and ACID properties", "Concurrency control", "Indexing and hashing", "Query processing and optimization", "Recovery and backup", "Database security", "Distributed databases"],
    "operating systems": ["Operating system fundamentals", "Processes and process states", "Threads and multithreading", "CPU scheduling", "Process synchronization", "Semaphores and monitors", "Deadlocks", "Memory management", "Virtual memory and paging", "File systems", "Disk scheduling", "I/O systems", "Protection and security", "Linux commands and shell basics", "System calls"],
    "computer networks": ["Network fundamentals", "OSI and TCP/IP models", "Physical and data-link layers", "Ethernet and switching", "IP addressing and subnetting", "Routing", "TCP and UDP", "Flow and congestion control", "DNS and DHCP", "HTTP and HTTPS", "Network security", "Firewalls and VPNs", "Wireless networks", "Socket programming", "Network troubleshooting"],
    "api": ["API fundamentals", "HTTP methods and status codes", "REST architecture", "Request parameters and headers", "JSON data format", "Authentication and authorization", "API keys, JWT, and OAuth", "Error handling", "Pagination, filtering, and sorting", "Rate limiting", "API versioning", "API documentation", "API testing with Postman", "API security", "Building a REST API"],
    "data structures": ["Algorithm analysis and Big-O", "Arrays", "Strings", "Linked lists", "Stacks", "Queues", "Hash tables", "Recursion", "Trees", "Binary search trees", "Heaps and priority queues", "Graphs", "Graph traversal", "Sorting algorithms", "Searching algorithms", "Dynamic programming basics"],
    "web development": ["How the web works", "HTML structure", "CSS layout and responsive design", "JavaScript fundamentals", "DOM manipulation", "Asynchronous JavaScript", "Frontend frameworks", "Backend fundamentals", "REST APIs", "Databases", "Authentication", "Web security", "Testing", "Deployment", "Git and GitHub"],
    "machine learning": ["Machine learning workflow", "Python data tools", "Data cleaning", "Exploratory data analysis", "Feature engineering", "Train-test split", "Linear regression", "Logistic regression", "Decision trees", "Ensemble methods", "Clustering", "Model evaluation", "Overfitting and regularization", "Neural network basics", "Model deployment"],
}


def expand_subject_topics(subject_topics: dict[str, list[str]]) -> dict[str, list[str]]:
    """Expand a broad subject into a local, practical syllabus without API keys."""
    expanded = {}
    aliases = {"apis": "api", "dsa": "data structures", "os": "operating systems", "cn": "computer networks", "ml": "machine learning"}
    for subject, topics in subject_topics.items():
        normalized = " ".join("".join(char if char.isalnum() else " " for char in subject.lower()).split())
        normalized = aliases.get(normalized, normalized)
        catalog_topics = next((items for key, items in SUBJECT_TOPIC_CATALOG.items() if key == normalized or key in normalized or normalized in key), [])
        learner_topics = [topic for topic in topics if not topic.lower().startswith("core concepts of")]
        if catalog_topics:
            combined = catalog_topics + learner_topics
        elif learner_topics:
            combined = learner_topics
        else:
            combined = [
                f"Introduction to {subject}", f"Core terminology in {subject}", f"Fundamental concepts", f"Key principles", f"Common methods", f"Worked examples", f"Problem solving", f"Practical applications", f"Common mistakes", f"Advanced concepts", f"Revision questions", f"Mock practice",
            ]
        expanded[subject] = list(dict.fromkeys(combined))
    return expanded


def parse_subjects(raw_subjects: str) -> dict[str, list[str]]:
    """Parse lines such as `Python: OOP, Pandas` into subject/topic pairs."""
    subjects: dict[str, list[str]] = {}
    for line in raw_subjects.splitlines():
        line = line.strip()
        if not line:
            continue
        subject, separator, topics = line.partition(":")
        subject = subject.strip()
        if not subject:
            continue
        parsed_topics = [topic.strip() for topic in topics.split(",") if topic.strip()]
        subjects[subject] = parsed_topics or [f"Core concepts of {subject}"]
    return subjects


def _response_text(response_data):
    """Read text from a Responses API payload without relying on an SDK."""
    if response_data.get("output_text"):
        return response_data["output_text"]
    parts = []
    for output in response_data.get("output", []):
        for content in output.get("content", []):
            if content.get("type") in ("output_text", "text") and content.get("text"):
                parts.append(content["text"])
    return "".join(parts)


def generate_ai_roadmap(subject_topics, goal, difficulty, exam_date, study_hours, api_key, model="gpt-5.6-luna"):
    """Use an AI model to turn broad subjects into an exam-ready, structured syllabus."""
    subject_input = [
        {"subject": subject, "student_topics": topics if not (len(topics) == 1 and topics[0].startswith("Core concepts")) else []}
        for subject, topics in subject_topics.items()
    ]
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "subjects": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "subject": {"type": "string"},
                        "topics": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "properties": {
                                    "name": {"type": "string"},
                                    "priority": {"type": "string", "enum": ["Critical", "High", "Medium"]},
                                    "why": {"type": "string"},
                                    "estimated_minutes": {"type": "integer"},
                                    "prerequisites": {"type": "array", "items": {"type": "string"}},
                                    "study_tip": {"type": "string"},
                                },
                                "required": ["name", "priority", "why", "estimated_minutes", "prerequisites", "study_tip"],
                            },
                        },
                    },
                    "required": ["subject", "topics"],
                },
            },
        },
        "required": ["subjects"],
    }
    prompt = f"""Create a practical, accurate study syllabus for the supplied subjects.
Student goal: {goal}. Difficulty: {difficulty}. Exam date: {exam_date.isoformat()}.
Available study time: {study_hours} hours per day.
Subjects and any learner-supplied topics: {json.dumps(subject_input)}

For each subject, return 5-10 specific topics in dependency order. If the learner supplied topics,
include and expand them. Do not invent a curriculum for a different subject. Prioritize topics by
exam importance and conceptual difficulty. Explain each priority in one short sentence, give a
realistic focus-time estimate, prerequisites, and one actionable study tip. Return only the schema."""
    payload = json.dumps({
        "model": model,
        "input": prompt,
        "reasoning": {"effort": "medium"},
        "text": {"format": {"type": "json_schema", "name": "study_roadmap", "strict": True, "schema": schema}},
    }).encode("utf-8")
    request = Request(
        "https://api.openai.com/v1/responses",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            roadmap = json.loads(_response_text(json.loads(response.read().decode("utf-8"))))
    except Exception as error:
        return None, f"AI syllabus generation was unavailable: {error}"

    generated_subjects, details = {}, {}
    for item in roadmap.get("subjects", []):
        subject = item.get("subject", "").strip()
        topics = item.get("topics", [])
        if not subject or not topics:
            continue
        generated_subjects[subject] = [topic["name"].strip() for topic in topics if topic.get("name", "").strip()]
        for topic in topics:
            if topic.get("name", "").strip():
                details[(subject, topic["name"].strip())] = topic
    if not generated_subjects:
        return None, "AI returned no usable topics. Please try again."
    return {"subjects": generated_subjects, "details": details}, None


def _time_label(hour: float) -> str:
    whole_hour = int(hour)
    minutes = round((hour - whole_hour) * 60)
    if minutes == 60:
        whole_hour += 1
        minutes = 0
    return f"{whole_hour:02d}:{minutes:02d}"


def _web_research_topic(subject, topic, api_key):
    """Return lightweight, source-backed priority signals from Tavily search."""
    if not api_key:
        return [], "Offline priority"
    payload = json.dumps({
        "query": f"{subject} {topic} important exam topic commonly tested concepts",
        "search_depth": "basic",
        "max_results": 3,
    }).encode("utf-8")
    request = Request(
        "https://api.tavily.com/search",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=12) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return [], "Live search unavailable — offline priority used"

    sources = [
        {"title": item.get("title", "Research source"), "url": item.get("url", "")}
        for item in data.get("results", [])
        if item.get("url")
    ]
    evidence = " ".join(item.get("content", "").lower() for item in data.get("results", []))
    cues = ("important", "essential", "core", "fundamental", "frequently", "commonly asked", "high weight")
    if any(cue in evidence for cue in cues):
        return sources, "Web evidence found"
    return sources, "Web sources found; no strong priority cue"


def _topic_guidance(subject_topics, difficulty, research_api_key=None, ai_topic_details=None):
    """Create explainable priorities and actions for every learner-entered topic."""
    base_minutes = {"Easy": 60, "Medium": 90, "Hard": 120}[difficulty]
    guidance = []
    for subject, topics in subject_topics.items():
        for topic in topics:
            is_high_value = any(keyword in topic.lower() for keyword in HIGH_VALUE_KEYWORDS)
            if difficulty == "Hard":
                priority = "Critical" if is_high_value else "High"
                focus = "Learn the theory, solve timed problems, and record every mistake."
                minutes = base_minutes + (30 if is_high_value else 0)
            elif difficulty == "Medium":
                priority = "High" if is_high_value else "Medium"
                focus = "Understand the concept, work through examples, then solve practice questions."
                minutes = base_minutes + (20 if is_high_value else 0)
            else:
                priority = "High" if is_high_value else "Core"
                focus = "Build the basics with notes, one worked example, and a short recall quiz."
                minutes = base_minutes + (15 if is_high_value else 0)
            sources, research_status = _web_research_topic(subject, topic, research_api_key)
            ai_detail = (ai_topic_details or {}).get((subject, topic), {})
            if ai_detail:
                priority = ai_detail.get("priority", priority)
                minutes = ai_detail.get("estimated_minutes", minutes)
                focus = ai_detail.get("why", focus)
            # Promote only when the returned source snippets contain a clear importance cue.
            if research_status == "Web evidence found":
                if priority == "Core":
                    priority = "Medium"
                elif priority == "Medium":
                    priority = "High"
                minutes += 15
            guidance.append({
                "subject": subject,
                "topic": topic,
                "priority": priority,
                "focus": focus,
                "recommended_minutes": minutes,
                "revision_tip": f"Revisit {topic} after practice; explain it in your own words and retry mistakes without notes.",
                "prerequisites": ai_detail.get("prerequisites", []),
                "study_tip": ai_detail.get("study_tip", "Write a short summary, then test yourself without notes."),
                "research_status": research_status,
                "sources": sources,
            })
    return guidance


def study_planner_agent(name, subjects, goal, exam_date, study_hours, difficulty, research_api_key=None, ai_topic_details=None):
    """Create a practical topic-by-topic plan without requiring an external API."""
    today = date.today()
    days_left = max((exam_date - today).days, 1)
    subject_topics = subjects if isinstance(subjects, dict) else {
        subject: [f"Core concepts of {subject}"] for subject in subjects
    }
    normalized_subjects = {}
    for subject, topics in subject_topics.items():
        subject_name = str(subject).strip()
        if not subject_name:
            continue
        if isinstance(topics, str):
            topics = [topics]
        clean_topics = [str(topic).strip() for topic in (topics or []) if str(topic).strip()]
        normalized_subjects[subject_name] = clean_topics or [f"Core concepts of {subject_name}"]
    subject_topics = normalized_subjects
    if not subject_topics:
        raise ValueError("Add at least one subject.")

    # Each topic gets learn, practice and revise work. Hard plans get extra practice.
    tasks = []
    for subject, topics in subject_topics.items():
        for topic in topics:
            tasks.extend([
                {"subject": subject, "topic": topic, "type": "Learn"},
                {"subject": subject, "topic": topic, "type": "Practice"},
                {"subject": subject, "topic": topic, "type": "Revise"},
            ])
            if difficulty == "Hard":
                tasks.append({"subject": subject, "topic": topic, "type": "Practice"})

    if not tasks:
        raise ValueError("Each subject needs at least one valid topic.")

    guidance = _topic_guidance(subject_topics, difficulty, research_api_key, ai_topic_details)

    sessions_per_day = min(4, max(1, int(study_hours // 1.5)))
    session_length = study_hours / sessions_per_day
    dated_plan = []
    task_cycle = cycle(tasks)

    for offset in range(days_left):
        plan_date = today + timedelta(days=offset)
        is_final_day = days_left > 1 and offset == days_left - 1
        day_sessions = []
        session_total = sessions_per_day
        for session_index in range(session_total):
            if is_final_day:
                subject = list(subject_topics)[session_index % len(subject_topics)]
                task = {"subject": subject, "topic": "Full revision and mock questions", "type": "Final revision"}
            else:
                task = next(task_cycle)
            start = 8 + session_index * session_length
            day_sessions.append({
                **task,
                "start": _time_label(start),
                "end": _time_label(start + session_length),
                "id": f"{plan_date.isoformat()}-{session_index}-{task['subject']}-{task['topic']}",
            })
        dated_plan.append({"date": plan_date, "sessions": day_sessions})

    # Attach dates from the actual generated schedule to each topic's learning path.
    for item in guidance:
        matching_sessions = [
            (day["date"], session)
            for day in dated_plan
            for session in day["sessions"]
            if session["subject"] == item["subject"] and session["topic"] == item["topic"]
        ]
        timeline = {}
        for stage in ("Learn", "Practice", "Revise"):
            stage_date = next((day_date for day_date, session in matching_sessions if session["type"] == stage), None)
            timeline[stage.lower()] = stage_date.strftime("%d %b") if stage_date else "Add another study day"
        item["timeline"] = timeline

    revision = [
        "After each session: spend 10 minutes recalling key ideas without notes.",
        "Every 3rd day: review completed topics and retry missed questions.",
        "Final day: complete a timed mock test, then revise your error list.",
    ]
    tips_by_difficulty = {
        "Easy": ["Use 30-minute focus blocks.", "Explain each topic aloud.", "Review notes before sleep."],
        "Medium": ["Use 45-minute focus blocks with 10-minute breaks.", "Solve previous questions weekly.", "Track mistakes in one notebook."],
        "Hard": ["Start each day with the hardest topic.", "Practice problems daily.", "Take a timed mock test every week."],
    }
    resources = {
        subject: {
            "google": f"https://www.google.com/search?q={quote_plus(subject + ' ' + ' '.join(topics) + ' tutorial notes practice questions')}",
            "youtube": f"https://www.youtube.com/results?search_query={quote_plus(subject + ' ' + ' '.join(topics) + ' complete tutorial')}",
        }
        for subject, topics in subject_topics.items()
    }
    quotes = [
        "Consistency beats talent when talent does not practice.",
        "Small study sessions add up to big results.",
        "Focus on progress, not perfection.",
    ]
    return {
        "days_left": days_left,
        "subject_topics": subject_topics,
        "dated_plan": dated_plan,
        "topic_guidance": guidance,
        "revision": revision,
        "tips": tips_by_difficulty[difficulty],
        "quote": random.choice(quotes),
        "wellness": ["💧 Drink water.", "😴 Sleep at least 7 hours.", "🚶 Take a short walk between long sessions."],
        "resources": resources,
        "hours": round(session_length, 1),
        "daily_hours": study_hours,
        "goal": goal,
        "name": name,
    }
