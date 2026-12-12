import ctypes
import os
import platform
import shutil
import sqlite3
import subprocess
from pathlib import Path

try:
    import winreg
except ImportError:
    winreg = None


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class HostDriver:
    def __init__(self, db_path: Path, root_dir: Path):
        self.db_path = db_path
        self.root_dir = root_dir

    def _get_available_ram_mb(self) -> int:
        """Reads available physical RAM in MB using Windows kernel32.dll."""
        if os.name == "nt":
            mem = MEMORYSTATUSEX()
            mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
            return int(mem.ullAvailPhys / (1024 * 1024))
        return 0

    def _get_display_name(self, fallback_user: str) -> str:
        """Reads Windows user display name via secur32.dll."""
        if os.name == "nt":
            try:
                GetUserNameEx = ctypes.windll.secur32.GetUserNameExW
                size = ctypes.pointer(ctypes.c_ulong(0))
                GetUserNameEx(3, None, size)  # 3 = NameDisplay
                if size.contents.value > 0:
                    buf = ctypes.create_unicode_buffer(size.contents.value)
                    if GetUserNameEx(3, buf, size):
                        return buf.value
            except Exception:
                pass
        return fallback_user

    def _get_power_plan(self) -> str:
        """Detects the active Windows power scheme."""
        if os.name == "nt":
            try:
                out = subprocess.check_output(
                    ["powercfg", "/getactivescheme"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                    creationflags=0x08000000  # CREATE_NO_WINDOW
                )
                if "(" in out and ")" in out:
                    return out.split("(")[-1].split(")")[0].strip()
            except Exception:
                pass
        return "Standard"

    def _get_system_theme(self) -> str:
        """Detects Windows Dark/Light mode from Registry."""
        if os.name == "nt" and winreg is not None:
            try:
                key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                    val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                    return "Light" if val == 1 else "Dark"
            except Exception:
                pass
        return "Other"

    def discover_host(self) -> dict:
        """Discovers all machine, user and graphics policy parameters."""
        machine_name = platform.node() or "Unknown-Host"
        os_version = f"{platform.system()} {platform.release()} ({platform.version()})"
        architecture = platform.machine() or "Unknown"
        cpu_counter = os.cpu_count() or 1
        available_ram_mb = self._get_available_ram_mb()

        _, _, free_bytes = shutil.disk_usage(self.root_dir)
        available_space_gb = round(free_bytes / (1024 ** 3), 2)

        power_options = self._get_power_plan()
        user_name = os.environ.get("USERNAME") or os.environ.get("USER") or "user"
        display_name = self._get_display_name(user_name)
        system_theme = self._get_system_theme()

        # Regra: if host machine available RAM > 4GB (4096 MB) -> Glass ON
        glass_effects_enabled = available_ram_mb > 4096

        return {
            "machine_name": machine_name,
            "os_version": os_version,
            "architecture": architecture,
            "cpu_counter": cpu_counter,
            "available_ram_mb": available_ram_mb,
            "available_space_gb": available_space_gb,
            "power_options": power_options,
            "user_name": user_name,
            "display_name": display_name,
            "system_theme": system_theme,
            "glass_effects_enabled": glass_effects_enabled,
        }

    def sync_to_db(self, host_data: dict) -> tuple[int, int, int]:
        """Inserts/updates user and host_machine in core.db and returns (userID, hostID, themeID)."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()

            # 1. Sync user
            cur.execute("SELECT userID FROM users WHERE username = ?", (host_data["user_name"],))
            row = cur.fetchone()
            if row:
                user_id = int(row[0])
                cur.execute(
                    "UPDATE users SET display_name = ? WHERE userID = ?",
                    (host_data["display_name"], user_id),
                )
            else:
                cur.execute(
                    "INSERT INTO users (username, display_name) VALUES (?, ?)",
                    (host_data["user_name"], host_data["display_name"]),
                )
                user_id = cur.lastrowid or 1

            # 2. Sync host_machine
            cur.execute("SELECT hostID FROM host_machine WHERE machine_name = ?", (host_data["machine_name"],))
            h_row = cur.fetchone()
            if h_row:
                host_id = int(h_row[0])
                cur.execute(
                    """
                    UPDATE host_machine
                    SET userID = ?, os_version = ?, architecture = ?, cpu_counter = ?,
                        available_ram_mb = ?, available_space_gb = ?, power_options = ?,
                        system_theme = ?, updated_at = datetime('now', 'localtime')
                    WHERE hostID = ?
                    """,
                    (
                        user_id,
                        host_data["os_version"],
                        host_data["architecture"],
                        host_data["cpu_counter"],
                        host_data["available_ram_mb"],
                        host_data["available_space_gb"],
                        host_data["power_options"],
                        host_data["system_theme"],
                        host_id,
                    ),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO host_machine (
                        userID, machine_name, os_version, architecture, cpu_counter,
                        available_ram_mb, available_space_gb, power_options, system_theme
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        host_data["machine_name"],
                        host_data["os_version"],
                        host_data["architecture"],
                        host_data["cpu_counter"],
                        host_data["available_ram_mb"],
                        host_data["available_space_gb"],
                        host_data["power_options"],
                        host_data["system_theme"],
                    ),
                )
                host_id = cur.lastrowid or 1

            # 3. Resolve themeID based on Glass policy
            glass_flag = 1 if host_data["glass_effects_enabled"] else 0
            cur.execute("SELECT themeID FROM themes WHERE glass_effects = ? LIMIT 1", (glass_flag,))
            t_row = cur.fetchone()
            theme_id = int(t_row[0]) if t_row else 1

        return user_id, host_id, theme_id
