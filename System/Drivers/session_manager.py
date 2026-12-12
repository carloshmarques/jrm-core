import ctypes
import json
import sqlite3
from datetime import datetime
from typing import Optional

import pystray
from PIL import Image, ImageDraw

class SessionManager:
    def __init__(self, paths, user_id: int, host_id: int, theme_id: int):
        self.paths = paths
        self.user_id = user_id
        self.host_id = host_id
        self.theme_id = theme_id
        self.session_id: Optional[int] = None
        self.vram_file = self.paths.vram_dir / "state.json"
        self.session_file = self.paths.session_dir / "active.json"

    def start_session(self, host_data: dict, culture_data: dict) -> int:
        """Opens a new session in core.db and initializes vram/session files in temp/."""
        with sqlite3.connect(self.paths.db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO sessions (userID, hostID, themeID, started_at)
                VALUES (?, ?, ?, datetime('now', 'localtime'))
                """,
                (self.user_id, self.host_id, self.theme_id),
            )
            self.session_id = cur.lastrowid or 1

        # Initialize volatile VRAM state
        vram_state = {
            "session_id": self.session_id,
            "status": "RUNNING_IN_TRAY",
            "glass_effects": host_data["glass_effects_enabled"],
            "system_theme": host_data["system_theme"],
            "events_processed": 0,
            "last_ping": datetime.now().isoformat(),
        }
        self.vram_file.write_text(json.dumps(vram_state, indent=2), encoding="utf-8")

        # Initialize active session metadata
        session_meta = {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "host_id": self.host_id,
            "theme_id": self.theme_id,
            "locale": culture_data["culture_code"],
            "started_at": datetime.now().isoformat(),
        }
        self.session_file.write_text(json.dumps(session_meta, indent=2), encoding="utf-8")
        return self.session_id

    def _toggle_console_window(self, show: bool):
        """Uses Windows user32.dll via ctypes to hide or restore the console window."""
        try:
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd:
                # 5 = SW_SHOW, 0 = SW_HIDE
                ctypes.windll.user32.ShowWindow(hwnd, 5 if show else 0)
        except Exception:
            pass

    def _create_tray_icon_image(self) -> Image.Image:
        """Generates a clean 64x64 icon in memory without external image files."""
        img = Image.new("RGB", (64, 64), color=(24, 24, 27))
        draw = ImageDraw.Draw(img)
        draw.rectangle([12, 12, 52, 52], outline=(56, 189, 248), width=4)
        draw.ellipse([24, 24, 40, 40], fill=(56, 189, 248))
        return img

    def close_session(self):
        """Flushes vram & vrom snapshots to core.db and cleans up temp/."""
        vram_snapshot = self.vram_file.read_text(encoding="utf-8") if self.vram_file.exists() else "{}"

        vrom_data = {}
        if self.paths.vrom_dir.exists():
            for f in self.paths.vrom_dir.iterdir():
                if f.is_file():
                    vrom_data[f.name] = f.read_text(encoding="utf-8")
        vrom_snapshot = json.dumps(vrom_data)

        if self.session_id is not None:
            with sqlite3.connect(self.paths.db_path) as conn:
                conn.execute(
                    """
                    UPDATE sessions
                    SET ended_at = datetime('now', 'localtime'),
                        vram_snapshot = ?,
                        vrom_snapshot = ?
                    WHERE sessionID = ?
                    """,
                    (vram_snapshot, vrom_snapshot, self.session_id),
                )

        self.paths.cleanup_runtime_env()

    def run_in_tray(self):
        """Minimizes to Windows System Tray and blocks until user triggers Exit."""
        self._toggle_console_window(show=False)

        def on_status(icon, item):
            self._toggle_console_window(show=True)
            print(f"[JRM-CORE] Session #{self.session_id} active in System Tray.")

        def on_exit(icon, item):
            self._toggle_console_window(show=True)
            print(f"[JRM-CORE] Closing Session #{self.session_id} and flushing to SQLite...")
            self.close_session()
            print("[JRM-CORE] Database synced and temp/ cleaned. Goodbye!")
            icon.stop()

        menu = pystray.Menu(
            pystray.MenuItem(f"JRM-Core (Session #{self.session_id})", on_status),
            pystray.MenuItem("Exit & Sync to SQL", on_exit),
        )

        icon = pystray.Icon("jrm-core", self._create_tray_icon_image(), "JRM-Core Engine", menu)
        icon.run()
