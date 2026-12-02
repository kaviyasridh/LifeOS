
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

# Support either session-state convention.
current_user = (
    st.session_state.get("authenticated_user")
    or st.session_state.get("user")
)

if not current_user:
    show_auth_page(supabase)

    # Stop until the user successfully logs in.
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

    user_db = USER_DB_DIR / f"user_{safe_user_id}.db"

    return user_db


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

        result = pd.read_sql_query(
            query,
            conn,
            params=params
        )

        return result

    finally:
        conn.close()


TODAY = date.today().isoformat()


# =====================================================
# 7. CUSTOM STYLING
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #FCFAFF;
}

[data-testid="stSidebar"] {
    background-color: #F2EDFF;
    border-right: 1px solid #E5DAFF;
}

h1, h2, h3 {
    color: #493B70;
}

div[data-testid="stMetric"] {
    background: #F4EEFF;
    padding: 18px;
    border-radius: 15px;
    border: 1px solid #E6DCFF;
}

.welcome {
    background: linear-gradient(
        120deg, #E9DFFF, #FCE8F4
    );
    padding: 28px;
    border-radius: 18px;
    margin-bottom: 20px;
}

.welcome h2 {
    color: #493B70;
    margin-bottom: 5px;
}

.welcome p {
    color: #695B80;
}

.stButton button {
    border-radius: 10px;
    border: none;
}

.small-note {
    color: #9388A8;
    font-size: 13px;
}

</style>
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

    st.markdown(f"""
    <div class="welcome">
        <h2>Hey there! Welcome to your Life OS 🌷</h2>
        <p>Your life, your goals, your progress. One day at a time.</p>
        <p><b>{date.today().strftime("%A, %d %B %Y")}</b></p>
    </div>
    """, unsafe_allow_html=True)

    tasks = fetch_data("SELECT * FROM tasks")
    habits = fetch_data("SELECT * FROM habits")
    goals = fetch_data("SELECT * FROM goals")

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

    meals = fetch_data("""
        SELECT *
        FROM meals
        ORDER BY log_date DESC, id DESC
    """)

    journal = fetch_data("""
        SELECT *
        FROM journal
        ORDER BY entry_date DESC, id DESC
    """)

    # PRODUCTIVITY OVERVIEW

    st.markdown("## ✨ Productivity Overview")

    total_tasks = len(tasks)

    completed_tasks = (
        int((tasks["status"] == "Completed").sum())
        if not tasks.empty else 0
    )

    pending_tasks = (
        int((tasks["status"] == "Pending").sum())
        if not tasks.empty else 0
    )

    completion_rate = (
        round(completed_tasks / total_tasks * 100)
        if total_tasks else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("📌 Total Tasks", total_tasks)
    c2.metric("✅ Completed", completed_tasks)
    c3.metric("⏳ Pending", pending_tasks)
    c4.metric("📊 Completion", f"{completion_rate}%")

    st.progress(completion_rate / 100)

    # TASK STATUS CHART

    st.markdown("### 📊 Task Status Distribution")

    if not tasks.empty:

        task_status = (
            tasks["status"]
            .fillna("Pending")
            .astype(str)
            .str.strip()
            .str.lower()
        )

        completed_count = int(
            (task_status == "completed").sum()
        )

        pending_count = int(
            (task_status == "pending").sum()
        )

        chart_col, summary_col = st.columns([1.4, 1])

        with chart_col:

            task_chart = pd.DataFrame({
                "Status": ["Completed", "Pending"],
                "Count": [completed_count, pending_count]
            })

            fig = px.pie(
                task_chart,
                names="Status",
                values="Count",
                hole=0.68,
                color="Status",
                color_discrete_map={
                    "Completed": "#A78BFA",
                    "Pending": "#F4A6C8"
                }
            )

            fig.update_traces(
                textinfo="percent",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Tasks: %{value}"
                    "<extra></extra>"
                )
            )

            fig.add_annotation(
                text=f"<b>{len(tasks)}</b><br>Total Tasks",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=18, color="#493B70")
            )

            fig.update_layout(
                height=320,
                showlegend=True,
                paper_bgcolor="#FCFAFF",
                plot_bgcolor="#FCFAFF",
                font=dict(color="#493B70"),
                margin=dict(t=20, b=20, l=10, r=10)
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with summary_col:

            st.markdown("#### Your Progress")

            st.metric("Completed Tasks", completed_count)
            st.metric("Pending Tasks", pending_count)

            st.metric(
                "Completion Rate",
                f"{round(completed_count / len(tasks) * 100)}%"
            )

            st.progress(completed_count / len(tasks))

    else:
        st.info("Add tasks to see your task status chart.")

    # GOALS AND HABITS

    st.markdown("---")
    st.markdown("## 🎯 Goals & Habits")

    goal_col, habit_col = st.columns(2)

    with goal_col:

        st.subheader("Your Goals")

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
            st.info("No goals added yet.")

    with habit_col:

        st.subheader("Today's Habits")

        completed_habits = fetch_data("""
            SELECT COUNT(*) AS total
            FROM habit_logs
            WHERE log_date = ?
        """, (TODAY,)).iloc[0]["total"]

        total_habits = len(habits)

        st.metric(
            "Habits completed today",
            f"{completed_habits}/{total_habits}"
        )

        if total_habits > 0:

            st.progress(
                min(completed_habits / total_habits, 1.0)
            )

            for _, habit in habits.iterrows():

                done = fetch_data("""
                    SELECT id
                    FROM habit_logs
                    WHERE habit_id = ? AND log_date = ?
                """, (int(habit["id"]), TODAY))

                if not done.empty:
                    st.write(f"✅ {habit['name']}")
                else:
                    st.write(f"⬜ {habit['name']}")

        else:
            st.info("Add your first habit!")

    # HEALTH AND WELLNESS

    st.markdown("---")
    st.markdown("## 💪 Health & Wellness")

    fitness_col, meals_col = st.columns(2)

    with fitness_col:

        st.subheader("🏋️ Fitness Summary")

        total_workouts = len(fitness)

        total_duration = (
            fitness["duration"].fillna(0).sum()
            if not fitness.empty else 0
        )

        total_burned = (
            fitness["calories"].fillna(0).sum()
            if not fitness.empty else 0
        )

        st.metric("Total Workouts", total_workouts)
        st.metric("Total Workout Time", f"{total_duration:.0f} min")
        st.metric("Estimated Calories Burned", f"{total_burned:.0f} kcal")

        if not fitness.empty:

            st.caption("Recent workouts")

            st.dataframe(
                fitness[["activity", "duration", "log_date"]].head(5),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("Start logging your workouts!")

    with meals_col:

        st.subheader("🥗 Nutrition Summary")

        total_meals = len(meals)

        total_food_calories = (
            meals["calories"].fillna(0).sum()
            if not meals.empty else 0
        )

        total_protein = (
            meals["protein"].fillna(0).sum()
            if not meals.empty else 0
        )

        st.metric("Meals Logged", total_meals)
        st.metric("Total Calories Logged", f"{total_food_calories:.0f} kcal")
        st.metric("Total Protein Logged", f"{total_protein:.1f} g")

        if not meals.empty:

            st.caption("Recent meals")

            st.dataframe(
                meals[["meal_name", "calories", "protein", "log_date"]].head(5),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("Start tracking your meals!")

    # CALENDAR AND EVENTS

    st.markdown("---")
    st.markdown("## 📅 Your Calendar")

    upcoming_events = (
        events[events["event_date"].fillna("") >= TODAY]
        if not events.empty else events
    )

    past_events = (
        events[events["event_date"].fillna("") < TODAY]
        if not events.empty else events
    )

    event_col1, event_col2 = st.columns(2)

    with event_col1:

        st.subheader("Upcoming Events")

        if not upcoming_events.empty:

            st.dataframe(
                upcoming_events[
                    ["title", "event_date", "event_time"]
                ].head(5),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No upcoming events.")

    with event_col2:

        st.subheader("Past Events")

        if not past_events.empty:

            st.dataframe(
                past_events[
                    ["title", "event_date", "event_time"]
                ].head(5),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No past events.")

    # JOURNAL

    st.markdown("---")
    st.markdown("## 📔 Your Journal")

    if not journal.empty:

        for _, entry in journal.head(3).iterrows():

            with st.expander(
                f"{entry['entry_date']} | {entry['mood']}"
            ):
                st.write(entry["content"])

    else:
        st.info("Your journal is waiting for your first entry. 💗")

    # DAILY REMINDER

    st.markdown("---")
    st.markdown("## 🌸 A Little Reminder")

    st.info(
        "You don't have to achieve everything today. "
        "Just make today a little better than yesterday."
    )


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
