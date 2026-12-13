import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


class DataDriver:
    """
    Agnostic relational data and VRAM state driver for JRM-Core.
    Bridges volatile runtime state (temp/vram/state.json) with SQLite (core.db).
    """

    def __init__(self, db_path: Path, vram_dir: Path, app_id: int = 1):
        self.db_path = db_path
        self.vram_state_path = vram_dir / "state.json"
        self.app_id = app_id

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    # ------------------------------------------------------------------
    # VRAM Volatile Queue (Staging changes before SQLite flush)
    # ------------------------------------------------------------------

    def _load_vram(self) -> dict:
        if not self.vram_state_path.exists():
            return {"pending_entries": [], "pending_events": [], "last_updated": None}
        try:
            return json.loads(self.vram_state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {"pending_entries": [], "pending_events": [], "last_updated": None}

    def _save_vram(self, state: dict) -> None:
        state["last_updated"] = datetime.now().isoformat(timespec="seconds")
        self.vram_state_path.parent.mkdir(parents=True, exist_ok=True)
        self.vram_state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

    def stage_entry_to_vram(
        self,
        name: str,
        code_id: Optional[int] = None,
        index_id: Optional[int] = None,
        description: str = "",
        root_directory: str = "",
    ) -> dict:
        """Queues a new journal entry in volatile VRAM to be flushed on session exit."""
        state = self._load_vram()
        pending = state.setdefault("pending_entries", [])
        item = {
            "appID": self.app_id,
            "codeID": code_id,
            "indexID": index_id,
            "name": name,
            "description": description,
            "root_directory": root_directory,
            "staged_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        pending.append(item)
        self._save_vram(state)
        return item

    def flush_vram_to_db(self) -> int:
        """Commits all staged VRAM entries and calendar events into core.db atomically."""
        state = self._load_vram()
        entries = state.get("pending_entries", [])
        events = state.get("pending_events", [])

        if not entries and not events:
            return 0

        committed_count = 0
        with self._connect() as conn:
            cur = conn.cursor()
            for item in entries:
                cur.execute(
                    """
                    INSERT INTO entry (appID, codeID, indexID, name, description, root_directory)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item.get("appID", self.app_id),
                        item.get("codeID"),
                        item.get("indexID"),
                        item["name"],
                        item.get("description"),
                        item.get("root_directory"),
                    ),
                )
                committed_count += 1

            for ev in events:
                cur.execute(
                    """
                    INSERT INTO calendar (userID, title, event_date, notes)
                    VALUES (?, ?, ?, ?)
                    """,
                    (ev["userID"], ev["title"], ev["event_date"], ev.get("notes")),
                )
                committed_count += 1

            conn.commit()

        state["pending_entries"] = []
        state["pending_events"] = []
        self._save_vram(state)
        return committed_count

    # ------------------------------------------------------------------
    # Diary & Journal Entries (entry + vw_diary)
    # ------------------------------------------------------------------

    def get_diary(self, limit: int = 50) -> list[dict[str, Any]]:
        """Reads formatted journal entries directly from vw_diary."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM vw_diary ORDER BY ID DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def create_entry(
        self,
        name: str,
        code_id: Optional[int] = None,
        index_id: Optional[int] = None,
        description: str = "",
        root_directory: str = "",
    ) -> int:
        """
        Inserts an entry directly into SQLite.
        Note: trg_entry_insert_acronym automatically populates `acronym` from `codes`.
        """
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO entry (appID, codeID, indexID, name, description, root_directory)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (self.app_id, code_id, index_id, name, description, root_directory),
            )
            conn.commit()
            return int(cur.lastrowid or 0)


    # ------------------------------------------------------------------
    # Codes & Indexes Lookups
    # ------------------------------------------------------------------

    def get_codes(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT codeID, acronym, designation FROM codes ORDER BY acronym ASC").fetchall()
            return [dict(r) for r in rows]

    def add_code(self, acronym: str, designation: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO codes (acronym, designation) VALUES (?, ?)",
                (acronym.strip().upper(), designation.strip()),
            )
            conn.commit()
            return int(cur.lastrowid or 0)


    def get_indexes(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT indexID, index_code, title FROM indexes ORDER BY index_code ASC").fetchall()
            return [dict(r) for r in rows]

    def add_index(self, index_code: str, title: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO indexes (index_code, title) VALUES (?, ?)",
                (index_code.strip(), title.strip()),
            )
            conn.commit()
            return int(cur.lastrowid or 0)


    # ------------------------------------------------------------------
    # Directory Tree Mapping (3-Level Hierarchy Tracking)
    # ------------------------------------------------------------------

    def register_tree_item(
        self,
        entry_id: int,
        item_name: str,
        item_type: str,
        relative_path: str,
        parent_id: Optional[int] = None,
        description: str = "",
    ) -> int:
        """Registers a FOLDER or FILE node linked to a journal entry."""
        normalized_type = item_type.strip().upper()
        if normalized_type not in ("FOLDER", "FILE"):
            raise ValueError("item_type must be 'FOLDER' or 'FILE'")

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO directory_tree (entryID, parentID, item_name, item_type, relative_path, description)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (entry_id, parent_id, item_name, normalized_type, relative_path, description),
            )
            conn.commit()
            return int(cur.lastrowid or 0)


    def get_tree_by_entry(self, entry_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM directory_tree WHERE entryID = ? ORDER BY itemID ASC",
                (entry_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Calendar Events
    # ------------------------------------------------------------------

    def add_calendar_event(self, user_id: int, title: str, event_date: str, notes: str = "") -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO calendar (userID, title, event_date, notes) VALUES (?, ?, ?, ?)",
                (user_id, title, event_date, notes),
            )
        conn.commit()
        return int(cur.lastrowid or 0)


    def get_upcoming_events(self, user_id: int, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT eventID, title, event_date, notes, created_at
                FROM calendar
                WHERE userID = ?
                ORDER BY event_date ASC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]
