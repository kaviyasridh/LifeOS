
import streamlit as st
import os
import sqlite3
import pandas as pd
import plotly.express as px

from pathlib import Path
from datetime import date
from dotenv import load_dotenv

from supabase_client import get_supabase_client
from auth import show_auth_page


# =====================================================
# 1. APPLICATION CONFIGURATION
# =====================================================

load_dotenv()

st.set_page_config(
    page_title="Life OS",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. SUPABASE INITIALIZATION
# =====================================================

supabase = get_supabase_client()


# =====================================================
# 3. AUTHENTICATION
# =====================================================

current_user = (
    st.session_state.get("authenticated_user")
    or st.session_state.get("user")
)

if not current_user:
    show_auth_page(supabase)
    st.stop()


def get_user_value(user, key):
    """Read a user property from either an object or dictionary."""
    if isinstance(user, dict):
        return user.get(key)

    return getattr(user, key, None)


user_id = get_user_value(current_user, "id")
user_email = get_user_value(current_user, "email")

if not user_id:
    st.error("Unable to identify the logged-in user. Please log in again.")
    st.stop()


# =====================================================
# 4. USER DATABASE CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent

LEGACY_DB_NAME = BASE_DIR / "lifeos.db"
USER_DB_DIR = BASE_DIR / "user_data"

USER_TABLES = [
    "tasks",
    "habits",
    "habit_logs",
    "goals",
    "events",
    "fitness",
    "meals",
    "journal"
]


def get_database_for_user(user_id):
    """Return only the authenticated user's individual database."""

    safe_user_id = "".join(
        char for char in str(user_id)
        if char.isalnum() or char in "-_"
    )

    if not safe_user_id:
        raise ValueError("Invalid authenticated user ID.")

    USER_DB_DIR.mkdir(parents=True, exist_ok=True)

    return USER_DB_DIR / f"user_{safe_user_id}.db"


# =====================================================
# 5. DATABASE CONNECTION
# =====================================================

DB_NAME = get_database_for_user(user_id)
st.session_state["DB_NAME"] = str(DB_NAME)


def get_connection():

    db_path = Path(DB_NAME)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.row_factory = sqlite3.Row

    return conn


def initialize_database():

    conn = get_connection()

    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT,
                priority TEXT,
                due_date TEXT,
                status TEXT DEFAULT 'Pending'
            );

            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS habit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER,
                log_date TEXT,
                UNIQUE(habit_id, log_date),
                FOREIGN KEY(habit_id) REFERENCES habits(id)
            );

            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                target TEXT,
                deadline TEXT,
                progress INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_date TEXT,
                event_time TEXT,
                description TEXT
            );

            CREATE TABLE IF NOT EXISTS fitness (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity TEXT,
                duration INTEGER,
                calories INTEGER,
                log_date TEXT
            );

            CREATE TABLE IF NOT EXISTS meals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                meal_name TEXT,
                calories INTEGER,
                protein REAL,
                log_date TEXT
            );

            CREATE TABLE IF NOT EXISTS journal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_date TEXT,
                mood TEXT,
                content TEXT
            );
        """)

        conn.commit()

    finally:
        conn.close()


initialize_database()


# =====================================================
# 6. DATABASE HELPERS
# =====================================================

def execute_query(query, params=()):

    conn = get_connection()

    try:
        conn.execute(query, params)
        conn.commit()

    finally:
        conn.close()


def fetch_data(query, params=()):

    conn = get_connection()

    try:
        return pd.read_sql_query(
            query,
            conn,
            params=params
        )

    finally:
        conn.close()


TODAY = date.today().isoformat()


# =====================================================
# 7. CUSTOM STYLING
# =====================================================

st.markdown("""
<style>

.stApp {
    background: #FBF9FF;
    color: #403654;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #F0E9FF 0%,
        #FCECF5 100%
    );
    border-right: 1px solid #E8DDF8;
}

[data-testid="stSidebar"] h1 {
    color: #594477;
    font-size: 28px;
}

[data-testid="stSidebar"] p {
    color: #827392;
}

h1, h2, h3, h4 {
    color: #493B70 !important;
    font-weight: 650;
}

h2 {
    margin-top: 1rem;
    margin-bottom: 1rem;
}

.welcome {
    background: linear-gradient(
        115deg,
        #E9DEFF 0%,
        #FCE4F1 100%
    );
    padding: 32px;
    border-radius: 24px;
    border: 1px solid #E9DDF9;
    margin-bottom: 30px;
    box-shadow: 0 5px 20px rgba(111, 83, 145, 0.06);
}

.welcome h2 {
    color: #493B70 !important;
    font-size: 29px;
    margin: 0 0 10px 0;
}

.welcome p {
    color: #756486;
    font-size: 15px;
    margin-bottom: 7px;
}

.stat-card {
    background: #FFFFFF;
    border: 1px solid #EDE4F8;
    border-radius: 19px;
    padding: 21px;
    min-height: 125px;
    box-shadow: 0 4px 15px rgba(91, 65, 120, 0.045);
    margin-bottom: 12px;
}

.stat-label {
    color: #827392;
    font-size: 14px;
    margin-bottom: 12px;
}

.stat-value {
    color: #493B70;
    font-size: 30px;
    font-weight: 700;
}

.stat-icon {
    font-size: 21px;
    margin-bottom: 9px;
}

.section-card {
    background: #FFFFFF;
    border: 1px solid #EDE4F8;
    border-radius: 20px;
    padding: 22px;
    margin-bottom: 16px;
}

div[data-testid="stMetric"] {
    background: #FFFFFF;
    padding: 18px;
    border-radius: 17px;
    border: 1px solid #EDE4F8;
    box-shadow: 0 3px 12px rgba(91, 65, 120, 0.04);
}

.stProgress > div > div > div > div {
    background: linear-gradient(
        90deg,
        #A78BFA,
        #F2A6CC
    );
    border-radius: 20px;
}

.stProgress > div > div {
    background-color: #F0EAF8;
    border-radius: 20px;
}

.stButton button,
.stFormSubmitButton button {
    border-radius: 12px;
    border: 1px solid #E5D7F7;
    background: #F1E9FF;
    color: #594477;
    font-weight: 600;
    transition: 0.2s ease;
}

.stButton button:hover,
.stFormSubmitButton button:hover {
    background: #E5D8FF;
    color: #493B70;
    border-color: #CDB9F3;
}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    border-radius: 11px;
    border-color: #E6DDF2;
    background: #FFFFFF;
}

.stSelectbox div[data-baseweb="select"] {
    border-radius: 11px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #EDE4F8;
    border-radius: 13px;
    overflow: hidden;
}

[data-testid="stExpander"] {
    border: 1px solid #EDE4F8;
    border-radius: 14px;
    background: #FFFFFF;
}

.small-note {
    color: #9388A8;
    font-size: 13px;
}

hr {
    border-color: #EDE4F8;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 10px;
    color: #756486;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# REUSABLE DASHBOARD COMPONENTS
# =====================================================

def render_stat_card(icon, label, value):

    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-icon">{icon}</div>
        <div class="stat-label">{label}</div>
        <div class="stat-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# 8. SIDEBAR NAVIGATION
# =====================================================

st.sidebar.markdown("# 🌸 Life OS")
st.sidebar.caption("Your personal life dashboard")

if user_email:
    st.sidebar.caption(f"Logged in: {user_email}")

st.sidebar.markdown("---")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "🏠 Dashboard",
        "✅ My Tasks",
        "🔁 Habit Tracker",
        "🎯 My Goals",
        "📅 Calendar",
        "💪 Fitness & Meals",
        "📔 My Journal"
    ]
)

st.sidebar.markdown("---")

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):

    try:
        supabase.auth.sign_out()

    except Exception as e:
        st.warning(f"Logout response: {e}")

    finally:
        for key in [
            "user",
            "authenticated_user",
            "authenticated",
            "DB_NAME"
        ]:
            st.session_state.pop(key, None)

        st.rerun()

st.sidebar.caption("Small steps. Big changes.")
st.sidebar.markdown("**Your day starts here ✨**")
st.sidebar.markdown("---")
st.sidebar.caption("Life OS v1.0 | Made with ❤️")


# =====================================================
# 9. REUSABLE PAGE HEADER
# =====================================================

def page_header(title, subtitle):

    st.title(title)
    st.caption(subtitle)
    st.markdown("---")


# =====================================================
# 10. DASHBOARD
# =====================================================

if page == "🏠 Dashboard":

    # WELCOME BANNER

    st.markdown(f"""
    <div class="welcome">
        <h2>Hey there! Welcome to your Life OS 🌷</h2>
        <p>Your life, your goals, your progress. One day at a time.</p>
        <p><b>📅 {date.today().strftime("%A, %d %B %Y")}</b></p>
    </div>
    """, unsafe_allow_html=True)

    # FETCH DATA

    tasks = fetch_data("SELECT * FROM tasks")

    habits = fetch_data(
        "SELECT * FROM habits"
    )

    goals = fetch_data(
        "SELECT * FROM goals"
    )

    events = fetch_data("""
        SELECT *
        FROM events
        ORDER BY event_date ASC, event_time ASC
    """)

    fitness = fetch_data("""
        SELECT *
        FROM fitness
        ORDER BY log_date DESC, id DESC
    """)

    journal = fetch_data("""
        SELECT *
        FROM journal
        ORDER BY entry_date DESC, id DESC
    """)

    # =================================================
    # PRODUCTIVITY OVERVIEW
    # =================================================

    st.markdown("## ✨ Your Productivity")

    total_tasks = len(tasks)

    completed_tasks = (
        int(
            tasks["status"].fillna("").str.lower().eq("completed").sum()
        )
        if not tasks.empty else 0
    )

    pending_tasks = (
        int(
            tasks["status"].fillna("").str.lower().eq("pending").sum()
        )
        if not tasks.empty else 0
    )

    completion_rate = (
        round(completed_tasks / total_tasks * 100)
        if total_tasks > 0 else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        render_stat_card("📌", "Total Tasks", total_tasks)

    with c2:
        render_stat_card("✅", "Completed", completed_tasks)

    with c3:
        render_stat_card("⏳", "Pending", pending_tasks)

    with c4:
        render_stat_card("📊", "Completion Rate", f"{completion_rate}%")

    st.markdown("### Your Overall Progress")

    st.progress(completion_rate / 100)

    st.caption(
        f"You have completed {completed_tasks} out of "
        f"{total_tasks} tasks. Keep going! 💜"
    )

    # =================================================
    # TASK STATUS
    # =================================================

    st.markdown("---")
    st.markdown("## 📊 Task Status")

    chart_col, summary_col = st.columns([1.3, 1])

    with chart_col:

        if total_tasks > 0:

            task_chart = pd.DataFrame({
                "Status": ["Completed", "Pending"],
                "Count": [completed_tasks, pending_tasks]
            })

            fig = px.pie(
                task_chart,
                names="Status",
                values="Count",
                hole=0.72,
                color="Status",
                color_discrete_map={
                    "Completed": "#A78BFA",
                    "Pending": "#F2A6CC"
                }
            )

            fig.update_traces(
                textinfo="percent",
                marker=dict(
                    line=dict(color="#FFFFFF", width=4)
                ),
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Tasks: %{value}<extra></extra>"
                )
            )

            fig.add_annotation(
                text=f"<b>{total_tasks}</b><br>Total Tasks",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=20, color="#493B70")
            )

            fig.update_layout(
                height=340,
                showlegend=True,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#493B70"),
                margin=dict(t=20, b=20, l=10, r=10),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.12,
                    xanchor="center",
                    x=0.5
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config={"displayModeBar": False}
            )

        else:
            st.info("Add your first task to see your progress here! 🌷")

    with summary_col:

        st.markdown("### Your Progress")

        render_stat_card(
            "🌸",
            "Completed Tasks",
            completed_tasks
        )

        render_stat_card(
            "🌷",
            "Remaining Tasks",
            pending_tasks
        )

        render_stat_card(
            "✨",
            "Completion Rate",
            f"{completion_rate}%"
        )

    # =================================================
    # GOALS AND HABITS
    # =================================================

    st.markdown("---")
    st.markdown("## 🎯 Goals & Habits")

    goal_col, habit_col = st.columns(2)

    with goal_col:

        st.markdown("### 🌟 Your Goals")

        if not goals.empty:

            for _, goal in goals.iterrows():

                progress = max(
                    0,
                    min(100, int(goal["progress"] or 0))
                )

                st.write(f"**{goal['title']}**")
                st.progress(progress / 100)
                st.caption(f"{progress}% completed")

        else:
            st.info("Your goals are waiting to be added!")

    with habit_col:

        st.markdown("### 🌱 Today's Habits")

        completed_habits = fetch_data("""
            SELECT COUNT(*) AS total
            FROM habit_logs
            WHERE log_date = ?
        """, (TODAY,)).iloc[0]["total"]

        render_stat_card(
            "🌸",
            "Habits Completed Today",
            int(completed_habits)
        )

        if not habits.empty:

            for _, habit in habits.iterrows():

                done = fetch_data("""
                    SELECT id
                    FROM habit_logs
                    WHERE habit_id = ? AND log_date = ?
                """, (int(habit["id"]), TODAY))

                if not done.empty:
                    st.write(f"✅ {habit['name']}")
                else:
                    st.write(f"◯ {habit['name']}")

        else:
            st.info("Start building your first habit! 💗")

    # =================================================
    # FITNESS SUMMARY
    # =================================================

    st.markdown("---")
    st.markdown("## 💪 Fitness Summary")

    total_workouts = len(fitness)

    total_duration = (
        fitness["duration"].fillna(0).sum()
        if not fitness.empty else 0
    )

    fitness_col1, fitness_col2 = st.columns(2)

    with fitness_col1:

        render_stat_card(
            "🏋️",
            "Total Workouts",
            total_workouts
        )

    with fitness_col2:

        render_stat_card(
            "⏱️",
            "Total Workout Time",
            f"{total_duration:.0f} min"
        )

    # =================================================
    # UPCOMING EVENTS
    # =================================================

    st.markdown("---")
    st.markdown("## 📅 Upcoming Events")

    upcoming_events = (
        events[
            events["event_date"].fillna("").ge(TODAY)
        ]
        if not events.empty else events
    )

    if not upcoming_events.empty:

        for _, event in upcoming_events.head(3).iterrows():

            with st.container(border=True):

                st.markdown(f"**📌 {event['title']}**")

                st.caption(
                    f"📅 {event['event_date']}  "
                    f"🕒 {event['event_time']}"
                )

                if pd.notna(event["description"]) and event["description"]:
                    st.write(event["description"])

    else:
        st.info("No upcoming events. Enjoy your free time! 💗")

    # =================================================
    # JOURNAL
    # =================================================

    st.markdown("---")
    st.markdown("## 📔 Your Journal")

    if not journal.empty:

        for _, entry in journal.head(3).iterrows():

            with st.expander(
                f"🌸 {entry['entry_date']} | {entry['mood']}"
            ):
                st.write(entry["content"])

    else:
        st.info(
            "Your journal is waiting for your first entry. "
            "Capture your little moments here! 💗"
        )

    # =================================================
    # DAILY REMINDER
    # =================================================

    st.markdown("---")

    st.markdown("""
    <div class="welcome">
        <h2>🌸 A Little Reminder</h2>
        <p>
            You don't have to achieve everything today.
            Just make today a little better than yesterday.
        </p>
        <p><b>Small steps. Big changes. Always remember that. ✨</b></p>
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# 11. TASK MANAGER
# =====================================================

elif page == "✅ My Tasks":

    page_header(
        "My Tasks ✅",
        "Organize your day and get things done."
    )

    with st.expander("➕ Add a New Task", expanded=True):

        with st.form("add_task_form"):

            title = st.text_input("Task Name")

            category = st.selectbox(
                "Category",
                ["Personal", "Work", "Learning", "Health", "Other"]
            )

            priority = st.selectbox(
                "Priority",
                ["Low", "Medium", "High"]
            )

            due_date = st.date_input("Due Date")

            submitted = st.form_submit_button(
                "Add Task",
                use_container_width=True
            )

            if submitted:

                if title.strip():

                    execute_query(
                        """
                        INSERT INTO tasks
                        (title, category, priority, due_date)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            title.strip(),
                            category,
                            priority,
                            due_date.isoformat()
                        )
                    )

                    st.success("Task added successfully!")
                    st.rerun()

                else:
                    st.warning("Please enter a task name.")

    st.markdown("## Your Task List")

    filter_status = st.selectbox(
        "Filter Tasks",
        ["All", "Pending", "Completed"]
    )

    if filter_status == "All":

        tasks = fetch_data(
            "SELECT * FROM tasks ORDER BY id DESC"
        )

    else:

        tasks = fetch_data(
            """
            SELECT *
            FROM tasks
            WHERE status = ?
            ORDER BY id DESC
            """,
            (filter_status,)
        )

    if not tasks.empty:

        for _, task in tasks.iterrows():

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:

                    st.markdown(f"**{task['title']}**")

                    st.caption(
                        f"{task['category']} | "
                        f"{task['priority']} priority | "
                        f"Due: {task['due_date']}"
                    )

                    st.write(f"Status: {task['status']}")

                with col2:

                    if task["status"] == "Pending":

                        if st.button(
                            "Complete ✓",
                            key=f"complete_task_{task['id']}"
                        ):

                            execute_query(
                                """
                                UPDATE tasks
                                SET status = ?
                                WHERE id = ?
                                """,
                                ("Completed", int(task["id"]))
                            )

                            st.rerun()

                    if st.button(
                        "Delete",
                        key=f"delete_task_{task['id']}"
                    ):

                        execute_query(
                            "DELETE FROM tasks WHERE id = ?",
                            (int(task["id"]),)
                        )

                        st.rerun()

    else:
        st.info("No tasks found.")


# =====================================================
# 12. HABIT TRACKER
# =====================================================

elif page == "🔁 Habit Tracker":

    page_header(
        "Habit Tracker 🔁",
        "Build consistency, one day at a time."
    )

    with st.form("habit_form"):

        habit_name = st.text_input(
            "New Habit",
            placeholder="Example: Drink 2 litres of water"
        )

        add_habit = st.form_submit_button("Add Habit")

        if add_habit:

            if habit_name.strip():

                try:

                    execute_query(
                        """
                        INSERT INTO habits (name, created_at)
                        VALUES (?, ?)
                        """,
                        (habit_name.strip(), TODAY)
                    )

                    st.success("Habit added!")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.warning("This habit already exists.")

            else:
                st.warning("Enter a habit name.")

    habits = fetch_data(
        "SELECT * FROM habits ORDER BY id DESC"
    )

    completed_today = fetch_data(
        """
        SELECT COUNT(*) AS total
        FROM habit_logs
        WHERE log_date = ?
        """,
        (TODAY,)
    ).iloc[0]["total"]

    st.metric(
        "Habits Completed Today",
        f"{completed_today}/{len(habits)}"
    )

    st.markdown("## Today's Habits")

    if not habits.empty:

        for _, habit in habits.iterrows():

            habit_id = int(habit["id"])

            done = fetch_data(
                """
                SELECT id
                FROM habit_logs
                WHERE habit_id = ? AND log_date = ?
                """,
                (habit_id, TODAY)
            )

            is_done = not done.empty

            col1, col2 = st.columns([4, 1])

            with col1:

                st.checkbox(
                    habit["name"],
                    value=is_done,
                    disabled=is_done,
                    key=f"habit_{habit_id}"
                )

            with col2:

                if not is_done:

                    if st.button(
                        "Mark Done",
                        key=f"habit_done_{habit_id}"
                    ):

                        execute_query(
                            """
                            INSERT OR IGNORE INTO habit_logs
                            (habit_id, log_date)
                            VALUES (?, ?)
                            """,
                            (habit_id, TODAY)
                        )

                        st.rerun()

                else:
                    st.success("Done!")

    else:
        st.info("Start by adding your first habit!")

    st.markdown("## Habit History")

    history = fetch_data("""
        SELECT
            habits.name,
            COUNT(habit_logs.id) AS completed_days
        FROM habits
        LEFT JOIN habit_logs
            ON habits.id = habit_logs.habit_id
        GROUP BY habits.id
    """)

    if not history.empty:

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )


# =====================================================
# 13. GOAL TRACKER
# =====================================================

elif page == "🎯 My Goals":

    page_header(
        "My Goals 🎯",
        "Dream big. Break it down. Make it happen."
    )

    with st.form("goal_form"):

        goal_title = st.text_input("Goal Name")

        target = st.text_input(
            "What does success look like?",
            placeholder="Example: Complete 30 lessons"
        )

        deadline = st.date_input("Target Deadline")

        add_goal = st.form_submit_button("Create Goal")

        if add_goal:

            if goal_title.strip():

                execute_query(
                    """
                    INSERT INTO goals
                    (title, target, deadline)
                    VALUES (?, ?, ?)
                    """,
                    (
                        goal_title.strip(),
                        target,
                        deadline.isoformat()
                    )
                )

                st.success("Goal created!")
                st.rerun()

            else:
                st.warning("Enter a goal name.")

    goals = fetch_data(
        "SELECT * FROM goals ORDER BY id DESC"
    )

    st.markdown("## Your Goals")

    if not goals.empty:

        for _, goal in goals.iterrows():

            goal_id = int(goal["id"])

            with st.container(border=True):

                st.subheader(goal["title"])
                st.write(goal["target"])

                st.caption(f"Deadline: {goal['deadline']}")

                progress = max(
                    0,
                    min(100, int(goal["progress"] or 0))
                )

                st.progress(progress / 100)
                st.write(f"Progress: {progress}%")

                new_progress = st.slider(
                    "Update Progress",
                    min_value=0,
                    max_value=100,
                    value=progress,
                    key=f"goal_progress_{goal_id}"
                )

                if st.button(
                    "Save Progress",
                    key=f"save_goal_{goal_id}"
                ):

                    execute_query(
                        """
                        UPDATE goals
                        SET progress = ?
                        WHERE id = ?
                        """,
                        (new_progress, goal_id)
                    )

                    st.success("Progress updated!")
                    st.rerun()

                if st.button(
                    "Delete Goal",
                    key=f"delete_goal_{goal_id}"
                ):

                    execute_query(
                        "DELETE FROM goals WHERE id = ?",
                        (goal_id,)
                    )

                    st.rerun()

    else:
        st.info("You haven't created any goals yet.")


# =====================================================
# 14. CALENDAR
# =====================================================

elif page == "📅 Calendar":

    page_header(
        "My Calendar 📅",
        "Keep track of important dates and events."
    )

    with st.form("event_form"):

        event_title = st.text_input("Event Name")

        event_date = st.date_input("Event Date")

        event_time = st.time_input("Event Time")

        description = st.text_area("Description")

        add_event = st.form_submit_button("Add Event")

        if add_event:

            if event_title.strip():

                execute_query(
                    """
                    INSERT INTO events
                    (title, event_date, event_time, description)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        event_title.strip(),
                        event_date.isoformat(),
                        event_time.strftime("%H:%M"),
                        description
                    )
                )

                st.success("Event added!")
                st.rerun()

            else:
                st.warning("Enter an event name.")

    st.markdown("## Upcoming Events")

    events = fetch_data("""
        SELECT *
        FROM events
        ORDER BY event_date, event_time
    """)

    if not events.empty:

        for _, event in events.iterrows():

            with st.container(border=True):

                st.markdown(f"**{event['title']}**")

                st.caption(
                    f"{event['event_date']} at {event['event_time']}"
                )

                st.write(event["description"])

                if st.button(
                    "Delete Event",
                    key=f"delete_event_{event['id']}"
                ):

                    execute_query(
                        "DELETE FROM events WHERE id = ?",
                        (int(event["id"]),)
                    )

                    st.rerun()

    else:
        st.info("Your calendar is empty.")


# =====================================================
# 15. FITNESS AND MEAL TRACKER
# =====================================================

elif page == "💪 Fitness & Meals":

    page_header(
        "Fitness & Meals 💪",
        "Track your activity, calories and nutrition."
    )

    tab1, tab2 = st.tabs(
        ["🏃 Workouts", "🥗 Meals"]
    )

    # WORKOUTS

    with tab1:

        st.subheader("Log Your Workout")

        with st.form("workout_form"):

            activity = st.selectbox(
                "Activity",
                [
                    "Strength Training",
                    "Walking",
                    "Running",
                    "Cycling",
                    "Swimming",
                    "Sports",
                    "Other"
                ]
            )

            duration = st.number_input(
                "Duration (minutes)",
                min_value=1,
                max_value=600,
                value=30
            )

            calories = st.number_input(
                "Estimated Calories Burned",
                min_value=0,
                max_value=5000,
                value=100
            )

            save_workout = st.form_submit_button("Save Workout")

            if save_workout:

                execute_query(
                    """
                    INSERT INTO fitness
                    (activity, duration, calories, log_date)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        activity,
                        duration,
                        calories,
                        TODAY
                    )
                )

                st.success("Workout saved!")
                st.rerun()

        workouts = fetch_data(
            """
            SELECT *
            FROM fitness
            WHERE log_date = ?
            """,
            (TODAY,)
        )

        total_calories = (
            int(workouts["calories"].sum())
            if not workouts.empty else 0
        )

        total_duration = (
            int(workouts["duration"].sum())
            if not workouts.empty else 0
        )

        c1, c2 = st.columns(2)

        c1.metric("Calories Burned Today", total_calories)
        c2.metric("Workout Minutes Today", total_duration)

        st.subheader("Workout History")

        all_workouts = fetch_data("""
            SELECT *
            FROM fitness
            ORDER BY id DESC
            LIMIT 20
        """)

        if not all_workouts.empty:

            st.dataframe(
                all_workouts,
                use_container_width=True,
                hide_index=True
            )

    # MEALS

    with tab2:

        st.subheader("Log Your Meal")

        with st.form("meal_form"):

            meal_name = st.text_input(
                "Meal",
                placeholder="Example: 2 idlis and sambar"
            )

            meal_calories = st.number_input(
                "Estimated Calories",
                min_value=0,
                max_value=5000,
                value=300
            )

            protein = st.number_input(
                "Protein (grams)",
                min_value=0.0,
                max_value=500.0,
                value=10.0
            )

            save_meal = st.form_submit_button("Save Meal")

            if save_meal:

                if meal_name.strip():

                    execute_query(
                        """
                        INSERT INTO meals
                        (meal_name, calories, protein, log_date)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            meal_name.strip(),
                            meal_calories,
                            protein,
                            TODAY
                        )
                    )

                    st.success("Meal saved!")
                    st.rerun()

                else:
                    st.warning("Enter a meal name.")

        meals = fetch_data(
            """
            SELECT *
            FROM meals
            WHERE log_date = ?
            """,
            (TODAY,)
        )

        daily_calories = (
            int(meals["calories"].sum())
            if not meals.empty else 0
        )

        daily_protein = (
            float(meals["protein"].sum())
            if not meals.empty else 0
        )

        c1, c2 = st.columns(2)

        c1.metric("Calories Consumed", daily_calories)
        c2.metric("Protein Consumed", f"{daily_protein:.1f} g")

        st.subheader("Today's Meals")

        if not meals.empty:

            st.dataframe(
                meals,
                use_container_width=True,
                hide_index=True
            )


# =====================================================
# 16. PERSONAL JOURNAL
# =====================================================

elif page == "📔 My Journal":

    page_header(
        "My Journal 📔",
        "A little space for your thoughts and memories."
    )

    with st.form("journal_form"):

        entry_date = st.date_input("Entry Date")

        mood = st.selectbox(
            "How are you feeling?",
            [
                "😊 Happy",
                "😌 Calm",
                "🥰 Excited",
                "😐 Okay",
                "😔 Sad",
                "😣 Stressed",
                "😴 Tired"
            ]
        )

        content = st.text_area(
            "Write about your day...",
            height=180,
            placeholder=(
                "What happened today? "
                "What are you grateful for?"
            )
        )

        save_entry = st.form_submit_button(
            "Save Journal Entry"
        )

        if save_entry:

            if content.strip():

                execute_query(
                    """
                    INSERT INTO journal
                    (entry_date, mood, content)
                    VALUES (?, ?, ?)
                    """,
                    (
                        entry_date.isoformat(),
                        mood,
                        content.strip()
                    )
                )

                st.success("Your journal entry is saved ❤️")
                st.rerun()

            else:
                st.warning("Write something before saving.")

    st.markdown("## Your Previous Entries")

    entries = fetch_data("""
        SELECT *
        FROM journal
        ORDER BY entry_date DESC, id DESC
    """)

    if not entries.empty:

        for _, entry in entries.iterrows():

            with st.expander(
                f"{entry['entry_date']} | {entry['mood']}"
            ):

                st.write(entry["content"])

                if st.button(
                    "Delete Entry",
                    key=f"delete_journal_{entry['id']}"
                ):

                    execute_query(
                        "DELETE FROM journal WHERE id = ?",
                        (int(entry["id"]),)
                    )

                    st.rerun()

    else:
        st.info(
            "Your journal is waiting for its first entry."
        )
