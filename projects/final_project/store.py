"""Data access layer for the job application tracker."""

import sqlite3
from contextlib import closing
from typing import List, Dict, Optional


class ApplicationStore:
    """Stores job applications and their follow-ups in SQLite.

    Every query uses ? placeholders, and each application ID doubles as a
    base-36 short code.
    """

    def __init__(self, db_path: str = "job_tracker.db"):
        self.db_path = db_path
        self._init_db()
        self._seed_if_empty()

    def _get_connection(self) -> sqlite3.Connection:
        """Open a connection with dict-style rows and foreign keys on (SQLite leaves them off by default)."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self) -> None:
        """Create the tables if they do not exist yet."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("""
                    CREATE TABLE IF NOT EXISTS applications (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        company TEXT NOT NULL,
                        role TEXT NOT NULL,
                        status TEXT NOT NULL,
                        date_applied TEXT NOT NULL,
                        posting_url TEXT NOT NULL
                    )
                """)

                c.execute("""
                    CREATE TABLE IF NOT EXISTS follow_ups (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        application_id INTEGER NOT NULL,
                        date TEXT NOT NULL,
                        notes TEXT NOT NULL,
                        FOREIGN KEY (application_id) REFERENCES applications (id) ON DELETE CASCADE
                    )
                """)
            conn.commit()

    @staticmethod
    def id_to_code(app_id: int) -> str:
        """Encode an ID as a base-36 short code, e.g. 10 -> "a", 36 -> "10"."""
        if app_id <= 0:
            return "0"
        chars = "0123456789abcdefghijklmnopqrstuvwxyz"
        code = ""
        temp_id = app_id
        while temp_id > 0:
            temp_id, remainder = divmod(temp_id, 36)
            code = chars[remainder] + code
        return code

    @staticmethod
    def code_to_id(code: str) -> Optional[int]:
        """Decode a short code back to an ID, or None if it is not valid base-36."""
        try:
            return int(code.strip().lower(), 36)
        except (ValueError, AttributeError):
            return None

    def _seed_if_empty(self) -> None:
        """Insert sample applications and follow-ups when the database is empty."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("SELECT COUNT(*) as count FROM applications")
                count = c.fetchone()["count"]
                if count > 0:
                    return

                seed_apps = [
                    ("Apex Logistics", "Junior Data Analyst", "Applied", "2026-11-20", "https://apexlogistics.example.com/careers/da101"),
                    ("CloudScale Tech", "Python Backend Developer", "Interviewing", "2026-11-15", "https://cloudscaletech.example.com/jobs/py-dev"),
                    ("Nexus Software", "Associate Software Engineer", "Interviewing", "2026-11-18", "https://nexussoftware.example.com/careers/ase"),
                    ("Horizon Analytics", "BI Developer Intern", "Offer", "2026-11-05", "https://horizonanalytics.example.com/jobs/bi-intern"),
                    ("Summit Healthcare Systems", "Database Administrator Assistant", "Rejected", "2026-10-30", "https://summithealth.example.com/careers/dba"),
                    ("Vanguard Cyber Solutions", "Junior Systems Analyst", "Applied", "2026-11-22", "https://vanguardcyber.example.com/careers/jsa"),
                    ("Pinnacle Financial", "FinTech Software Intern", "Applied", "2026-11-24", "https://pinnaclefin.example.com/careers/intern"),
                    ("Beacon Interactive", "Game Developer (Python Tools)", "Interviewing", "2026-11-10", "https://beaconinteractive.example.com/jobs/py-tools"),
                    ("Quantum Robotics", "Software QA Engineer", "Applied", "2026-11-25", "https://quantumrobotics.example.com/careers/qa"),
                    ("EduTech Innovations", "Full Stack Apprentice", "Applied", "2026-11-26", "https://edutechinnovations.example.com/careers/apprentice"),
                ]

                app_ids = []
                for app in seed_apps:
                    c.execute("""
                        INSERT INTO applications (company, role, status, date_applied, posting_url)
                        VALUES (?, ?, ?, ?, ?)
                    """, app)
                    app_ids.append(c.lastrowid)

                # First value is a position in seed_apps (1-based), not a database ID;
                # AUTOINCREMENT never reuses IDs, so a re-seed after deletes starts above 1.
                seed_follow_ups = [
                    (1, "2026-11-27", "Sent follow-up email to technical recruiter Jane Doe."),
                    (2, "2026-11-17", "Completed 45-min technical screening with engineering manager."),
                    (2, "2026-11-24", "Submitted code sample solution for take-home assessment."),
                    (3, "2026-11-21", "Passed initial HR phone call; scheduled virtual panel interview."),
                    (3, "2026-11-28", "Sent thank-you notes to lead software engineer and team manager."),
                    (4, "2026-11-12", "Completed final interview loop with VP of Data Science."),
                    (4, "2026-11-20", "Received formal written offer letter ($32/hr intern rate)."),
                    (5, "2026-11-08", "Received automated rejection notice; archived application."),
                    (6, "2026-11-23", "Connected with alumni contact on LinkedIn regarding team culture."),
                    (7, "2026-11-25", "Submitted official college transcript and resume via portal."),
                    (8, "2026-11-16", "Completed online technical coding assessment (Hackerrank)."),
                    (8, "2026-11-23", "Scheduled system design interview round for next week."),
                    (9, "2026-11-26", "Emailed recruiter regarding application receipt confirmation."),
                    (10, "2026-11-27", "Attended virtual university career fair chat with engineering lead.")
                ]

                for app_num, fu_date, fu_notes in seed_follow_ups:
                    c.execute("""
                        INSERT INTO follow_ups (application_id, date, notes)
                        VALUES (?, ?, ?)
                    """, (app_ids[app_num - 1], fu_date, fu_notes))

            conn.commit()

    # Applications

    def add_application(self, company: str, role: str, status: str, date_applied: str, posting_url: str) -> int:
        """Insert an application and return its new ID."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("""
                    INSERT INTO applications (company, role, status, date_applied, posting_url)
                    VALUES (?, ?, ?, ?, ?)
                """, (company, role, status, date_applied, posting_url))
                app_id = c.lastrowid
            conn.commit()
            return app_id

    def get_applications(self, status_filter: str = "All", search_query: str = "") -> List[Dict]:
        """Return matching applications, most recently added first, each with a "short_code" key.

        status_filter="All" skips the status check; search_query matches company or role.
        """
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                sql = "SELECT * FROM applications WHERE 1=1"
                params = []

                if status_filter != "All":
                    sql += " AND status = ?"
                    params.append(status_filter)

                if search_query.strip():
                    sql += " AND (company LIKE ? OR role LIKE ?)"
                    q = f"%{search_query.strip()}%"
                    params.extend([q, q])

                sql += " ORDER BY id DESC"
                c.execute(sql, params)
                rows = [dict(row) for row in c.fetchall()]

                for r in rows:
                    r["short_code"] = self.id_to_code(r["id"])
                return rows

    def get_application_by_id(self, app_id: int) -> Optional[Dict]:
        """Return one application with its short code, or None if the ID does not exist."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("SELECT * FROM applications WHERE id = ?", (app_id,))
                row = c.fetchone()
                if row:
                    res = dict(row)
                    res["short_code"] = self.id_to_code(res["id"])
                    return res
                return None

    def get_application_by_short_code(self, code: str) -> Optional[Dict]:
        """Look up an application by short code, or None if the code is invalid or unknown."""
        app_id = self.code_to_id(code)
        if app_id is not None:
            return self.get_application_by_id(app_id)
        return None

    def update_application(self, app_id: int, company: str, role: str, status: str, date_applied: str, posting_url: str) -> bool:
        """Overwrite every field of an application. Returns False if the ID does not exist."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("""
                    UPDATE applications
                    SET company = ?, role = ?, status = ?, date_applied = ?, posting_url = ?
                    WHERE id = ?
                """, (company, role, status, date_applied, posting_url, app_id))
                updated = c.rowcount > 0
            conn.commit()
            return updated

    def delete_application(self, app_id: int) -> bool:
        """Delete an application; ON DELETE CASCADE removes its follow-ups too."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("DELETE FROM applications WHERE id = ?", (app_id,))
                deleted = c.rowcount > 0
            conn.commit()
            return deleted

    # Follow-ups

    def add_follow_up(self, app_id: int, date: str, notes: str) -> int:
        """Add a follow-up to an application and return its new ID."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("""
                    INSERT INTO follow_ups (application_id, date, notes)
                    VALUES (?, ?, ?)
                """, (app_id, date, notes))
                fu_id = c.lastrowid
            conn.commit()
            return fu_id

    def get_follow_ups(self, app_id: int) -> List[Dict]:
        """Return an application's follow-ups, most recent first."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("""
                    SELECT * FROM follow_ups
                    WHERE application_id = ?
                    ORDER BY date DESC, id DESC
                """, (app_id,))
                return [dict(row) for row in c.fetchall()]

    def update_follow_up(self, fu_id: int, date: str, notes: str) -> bool:
        """Change a follow-up's date and notes. Returns False if the ID does not exist."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("""
                    UPDATE follow_ups
                    SET date = ?, notes = ?
                    WHERE id = ?
                """, (date, notes, fu_id))
                updated = c.rowcount > 0
            conn.commit()
            return updated

    def delete_follow_up(self, fu_id: int) -> bool:
        """Delete one follow-up. Returns False if the ID does not exist."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("DELETE FROM follow_ups WHERE id = ?", (fu_id,))
                deleted = c.rowcount > 0
            conn.commit()
            return deleted

    def get_summary_stats(self) -> Dict[str, int]:
        """Return the total plus a count for each status (0 when a status has no rows)."""
        with self._get_connection() as conn:
            with closing(conn.cursor()) as c:
                c.execute("SELECT status, COUNT(*) as count FROM applications GROUP BY status")
                counts = {row["status"]: row["count"] for row in c.fetchall()}
                c.execute("SELECT COUNT(*) as total FROM applications")
                total = c.fetchone()["total"]
                return {
                    "Total": total,
                    "Applied": counts.get("Applied", 0),
                    "Interviewing": counts.get("Interviewing", 0),
                    "Offer": counts.get("Offer", 0),
                    "Rejected": counts.get("Rejected", 0)
                }
