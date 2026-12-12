import ctypes
import locale
import os
import sqlite3
from datetime import datetime
from pathlib import Path


class CultureDriver:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    def _get_windows_locale(self) -> str:
        """Discovers the active Windows locale code (e.g., pt-PT) via kernel32.dll."""
        if os.name == "nt":
            try:
                buf = ctypes.create_unicode_buffer(85)
                if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
                    return buf.value
            except Exception:
                pass
        loc, _ = locale.getlocale()
        return loc.replace("_", "-") if loc else "en-US"

    def _get_locale_info_win(self, lctype: int, fallback: str) -> str:
        """Queries specific Windows regional info (currency, date format) via GetLocaleInfoEx."""
        if os.name == "nt":
            try:
                GetLocaleInfoEx = ctypes.windll.kernel32.GetLocaleInfoEx
                size = GetLocaleInfoEx(None, lctype, None, 0)
                if size > 0:
                    buf = ctypes.create_unicode_buffer(size)
                    if GetLocaleInfoEx(None, lctype, buf, size):
                        return buf.value
            except Exception:
                pass
        return fallback

    def discover_culture(self) -> dict:
        """Discovers system culture, currency, date, phone and zip code formats agnostically."""
        culture_code = self._get_windows_locale()

        # Windows LCTYPE constants: 0x00000014 = SCURRENCY, 0x0000001F = SSHORTDATE, 0x00000002 = SLANGUAGE
        currency_symbol = self._get_locale_info_win(0x00000014, "€")
        date_format = self._get_locale_info_win(0x0000001F, "yyyy-MM-dd")
        language_name = self._get_locale_info_win(0x00000002, culture_code)

        # Regional masks mapped dynamically from discovered culture_code
        masks = {
            "pt-PT": ("+351 ### ### ###", "####-###"),
            "pt-BR": ("+55 (##) #####-####", "#####-###"),
            "en-US": ("+1 (###) ###-####", "#####"),
            "en-GB": ("+44 #### ######", "AA## #AA"),
            "es-ES": ("+34 ### ### ###", "#####"),
            "fr-FR": ("+33 # ## ## ## ##", "#####"),
            "de-DE": ("+49 ### #######", "#####"),
        }
        phone_format, zip_code_format = masks.get(culture_code, ("+## ### ### ###", "#####"))

        return {
            "culture_code": culture_code,
            "language_name": language_name,
            "currency_symbol": currency_symbol,
            "date_format": date_format,
            "phone_format": phone_format,
            "zip_code_format": zip_code_format,
        }

    def sync_to_db(self, culture_data: dict) -> int:
        """Inserts or updates culture_defaults in core.db and returns cultureID."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT cultureID FROM culture_defaults WHERE culture_code = ?", (culture_data["culture_code"],))
            row = cur.fetchone()
            if row:
                culture_id = int(row[0])
                cur.execute(
                    """
                    UPDATE culture_defaults
                    SET phone_format = ?, currency_symbol = ?, zip_code_format = ?
                    WHERE cultureID = ?
                    """,
                    (
                        culture_data["phone_format"],
                        culture_data["currency_symbol"],
                        culture_data["zip_code_format"],
                        culture_id,
                    ),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO culture_defaults (culture_code, phone_format, currency_symbol, zip_code_format)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        culture_data["culture_code"],
                        culture_data["phone_format"],
                        culture_data["currency_symbol"],
                        culture_data["zip_code_format"],
                    ),
                )
                culture_id = cur.lastrowid or 1

        return culture_id
