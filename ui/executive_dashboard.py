import logging
from typing import Optional

import customtkinter as ctk

from executive.notification_manager import NotificationLevel

logger = logging.getLogger(__name__)

REFRESH_INTERVAL_MS = 30000


class ExecutiveDashboard(ctk.CTkFrame):
    def __init__(self, master, executive_agent=None, **kwargs):
        super().__init__(master, **kwargs)
        self._executive = executive_agent
        self._refresh_job: Optional[str] = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkLabel(self, text="Dashboard", font=("Segoe UI", 18, "bold"))
        header.grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")

        self._tab_view = ctk.CTkTabview(self)
        self._tab_view.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")

        tab_names = ["Home", "Learning", "Projects", "System"]
        self._tabs = {}
        for name in tab_names:
            tab = self._tab_view.add(name)
            tab.grid_columnconfigure(0, weight=1)
            tab.grid_rowconfigure(0, weight=1)
            textbox = ctk.CTkTextbox(tab, wrap="word", font=("Consolas", 12))
            textbox.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
            self._tabs[name] = textbox

    def set_executive(self, executive_agent):
        self._executive = executive_agent

    def refresh(self):
        if not self._executive:
            for name, tb in self._tabs.items():
                tb.delete("0.0", "end")
                tb.insert("0.0", "Executive Agent not available.")
            return
        try:
            data = self._executive.get_dashboard_data()
        except Exception as e:
            for name, tb in self._tabs.items():
                tb.delete("0.0", "end")
                tb.insert("0.0", f"Error: {e}")
            return

        self._update_home_tab(data)
        self._update_learning_tab(data)
        self._update_projects_tab(data)
        self._update_system_tab(data)

    def _update_home_tab(self, data: dict):
        tb = self._tabs["Home"]
        tb.delete("0.0", "end")

        mode_info = data.get("operating_mode", {})
        mode = mode_info.get("current_mode", "jarvis")

        lines = [
            f"Good day, Commander.",
            f"Operating Mode: {mode.upper()}",
            "",
            "=== CURRENT FOCUS ===",
        ]

        focus = data.get("focus", {})
        today_min = focus.get("today_minutes", 0)
        streak = focus.get("streak_days", 0)
        lines.append(f"  Focus today: {today_min} min  |  Streak: {streak} days")

        goals = data.get("goals", [])
        if goals:
            top = goals[0]
            lines.append(f"  Top priority: {top['title']} ({top.get('progress_pct', 0)}%)")
        else:
            lines.append("  Top priority: None set")

        lines.append("")
        lines.append("=== UPCOMING DEADLINES ===")

        courses = data.get("courses", {})
        due_today = courses.get("due_today", [])
        if due_today:
            for d in due_today:
                lines.append(f"  ! {d['name']} ({d['course']}) — DUE TODAY")

        upcoming = courses.get("upcoming_assignments", [])
        for a in upcoming[:5]:
            lines.append(f"  - {a['name']} ({a['course']}) — {a['days_left']} day(s)")

        if not due_today and not upcoming:
            lines.append("  No upcoming deadlines")

        lines.append("")
        lines.append("=== ACTIVE PROJECT ===")
        eng = data.get("engineering", {})
        if eng.get("latest_project"):
            lines.append(f"  {eng['latest_project']}")
        else:
            lines.append("  No active project detected")

        lines.append("")
        lines.append("=== SYSTEM STATUS ===")
        lines.append(f"  Recommendations pending: {data.get('recommendations', [])[:3]}")

        observations = data.get("observations", {})
        lines.append(f"  Observations: {observations.get('pending', 0)} pending")

        notifications = data.get("notifications", {})
        lines.append(f"  Notifications: {notifications.get('pending', 0)} pending")

        tb.insert("0.0", "\n".join(lines))

    def _update_learning_tab(self, data: dict):
        tb = self._tabs["Learning"]
        tb.delete("0.0", "end")

        lines = ["=== LEARNING ===", ""]

        courses = data.get("courses", {})
        all_courses = courses.get("all_courses", [])
        if all_courses:
            lines.append("Courses:")
            for c in all_courses[:10]:
                name = c.get("name", c) if isinstance(c, dict) else c
                lines.append(f"  - {name}")
            lines.append("")

        upcoming_exams = courses.get("upcoming_exams", [])
        if upcoming_exams:
            lines.append("Upcoming Exams:")
            for e in upcoming_exams[:5]:
                lines.append(f"  ! {e['name']} ({e['course']}) — {e['days_left']} day(s)")
            lines.append("")

        study_guides = data.get("study_guides", {})
        total = study_guides.get("total_guides", 0)
        lines.append(f"Study guides: {total}")

        continuous = data.get("continuous_learning", {})
        if continuous:
            lines.append(f"Learning topics: {continuous.get('topics_generated', 0)}")

        academic = data.get("academic", {})
        if academic:
            lines.append(f"Curriculum progress: {academic.get('curriculum_progress', 'N/A')}")

        cl = data.get("continuous_learning", {})
        lines.append(f"Continuous learning cycles: {cl.get('cycle_count', 0)}")
        lines.append(f"Knowledge graph nodes: {data.get('knowledge_graph', {}).get('total_nodes', 0)}")

        tb.insert("0.0", "\n".join(lines))

    def _update_projects_tab(self, data: dict):
        tb = self._tabs["Projects"]
        tb.delete("0.0", "end")

        lines = ["=== PROJECTS ===", ""]

        goals = data.get("goals", [])
        if goals:
            lines.append("Goals:")
            for g in goals:
                pct = g.get("progress_pct", 0)
                bar = "#" * (pct // 10) + "." * (10 - pct // 10)
                deadline = f" (due: {g['deadline']})" if g.get("deadline") else ""
                icon = "!" if g.get("is_stalled") else "-"
                lines.append(f"  {icon} [{bar}] {g['title']} — {pct}%{deadline}")
        else:
            lines.append("No active goals.")
        lines.append("")

        initiatives = data.get("initiatives", {})
        lines.append(f"Pending tasks: {initiatives.get('pending_tasks', 0)}")
        lines.append(f"Recovery plans: {initiatives.get('active_recovery_plans', 0)}")
        lines.append("")

        eng = data.get("engineering", {})
        if eng.get("latest_project"):
            lines.append(f"Engineering project: {eng['latest_project']}")
            lines.append(f"Files analyzed: {eng.get('file_count', 0)}")

        workspace = data.get("workspace", {})
        lines.append(f"Workspace snapshots: {workspace.get('total_snapshots', 0)}")

        research = data.get("research", {})
        lines.append(f"Research papers: {research.get('papers', 0)}")

        tb.insert("0.0", "\n".join(lines))

    def _update_system_tab(self, data: dict):
        tb = self._tabs["System"]
        tb.delete("0.0", "end")

        lines = ["=== SYSTEM ===", ""]

        mode_info = data.get("operating_mode", {})
        behavior = mode_info.get("behavior", {})
        lines.append(f"Operating Mode: {mode_info.get('current_mode', 'unknown')}")
        lines.append(f"  Proactive: {behavior.get('proactive', False)}")
        lines.append(f"  Auto-create tasks: {behavior.get('auto_task_creation', False)}")
        lines.append(f"  Autonomous actions: {behavior.get('autonomous_actions', False)}")
        lines.append(f"  Max notification level: {behavior.get('max_notification_level', 'important')}")
        lines.append("")

        settings = data.get("settings", {})
        lines.append("Executive Settings:")
        lines.append(f"  Proactive level: {settings.get('proactive_level', 'medium')}")
        lines.append(f"  Notification level: {settings.get('notification_level', 'important')}")
        lines.append(f"  Autonomous action level: {settings.get('autonomous_action_level', 'suggest_only')}")
        lines.append("")

        runtime = data.get("runtime", {})
        mm = runtime.get("mode_manager", {})
        lines.append(f"Runtime mode: {mm.get('current_mode', 'N/A')}")
        lines.append(f"Mode changes: {mm.get('mode_changes', 0)}")

        ab = runtime.get("autonomy_budget", {})
        lines.append(f"Budget hard limit hit: {ab.get('any_hard_limit_hit', False)}")

        notifications = data.get("notifications", {})
        lines.append(f"Notifications total: {notifications.get('total', 0)}")
        lines.append(f"Notifications pending: {notifications.get('pending', 0)}")
        lines.append(f"Interrupts: {notifications.get('interrupt_count', 0)}")

        observations = data.get("observations", {})
        lines.append(f"Observations total: {observations.get('total_observations', 0)}")
        lines.append(f"Observations pending: {observations.get('pending', 0)}")
        lines.append("")

        life = data.get("life_areas", {})
        report = life.get("balance_report", {})
        neglected = report.get("neglected_areas", [])
        if neglected:
            lines.append(f"Neglected areas: {', '.join(neglected)}")

        lines.append("")
        lines.append("=== RETRIEVAL METRICS ===")
        rm = data.get("retrieval_metrics")
        if rm:
            lines.append(f"Total queries: {rm.get('total_queries', 0)}")
            lines.append(f"  Semantic: {rm.get('semantic_queries', 0)}")
            lines.append(f"  Personal: {rm.get('personal_queries', 0)}")
            lines.append(f"  Hit rate: {rm.get('hit_rate_pct', 0)}%")
            lines.append(f"  Avg relevance: {rm.get('avg_relevance', 0)}")
            lines.append(f"  Avg response time: {rm.get('avg_response_time_s', 0)}s")
            top = rm.get('top_sources', [])
            if top:
                lines.append(f"  Top sources: {', '.join(f'{s}({c})' for s, c in top)}")
        else:
            lines.append("Retrieval metrics: not available yet")

        tb.insert("0.0", "\n".join(lines))

    def start_auto_refresh(self):
        self.refresh()
        self._refresh_job = self.after(REFRESH_INTERVAL_MS, self._auto_refresh_loop)

    def _auto_refresh_loop(self):
        self.refresh()
        self._refresh_job = self.after(REFRESH_INTERVAL_MS, self._auto_refresh_loop)

    def stop_auto_refresh(self):
        if self._refresh_job:
            self.after_cancel(self._refresh_job)
            self._refresh_job = None
