import ctypes
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

class JRMCoreShell:
    """
    Native Win32 + Tkinter UI Shell for JRM-Core.
    Applies Windows 11 DWM Dark Mode and Acrylic/Mica backdrop via dwmapi.dll
    when RAM > 4096 MB, and binds journal forms directly to DataDriver (VRAM/SQLite).
    """

    def __init__(self, data_driver, host_info: dict, culture_info: dict, session_id: int):
        self.data_driver = data_driver
        self.host_info = host_info
        self.culture_info = culture_info
        self.session_id = session_id

        self.is_dark = str(host_info.get("system_theme", "Dark")).lower() == "dark"
        self.glass_enabled = bool(host_info.get("glass_effects_enabled", False))

        self.root = tk.Tk()
        self.root.title(f"JRM-Core Engine — Session #{session_id}")
        self.root.geometry("860x540")
        self.root.minsize(760, 480)

        # Hide window on startup (minimized to System Tray); closing hides instead of killing process
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)

        self._setup_palette()
        self._configure_styles()
        self._build_layout()
        self.root.update_idletasks()
        self._apply_win32_dwm_effects()

        self.refresh_diary()
        self.hide_window()

    # ------------------------------------------------------------------
    # Win32 Native DWM (Dark Titlebar & Glass/Mica Effects)
    # ------------------------------------------------------------------

    def _apply_win32_dwm_effects(self) -> None:
        """Uses ctypes + dwmapi.dll to enable immersive dark titlebar and Mica/Acrylic backdrop."""
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            if not hwnd:
                hwnd = self.root.winfo_id()

            # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            dark_val = ctypes.c_int(1 if self.is_dark else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 20, ctypes.byref(dark_val), ctypes.sizeof(dark_val)
            )

            # DWMWA_SYSTEMBACKDROP_TYPE = 38 (2 = Mica, 3 = Acrylic, 1 = None)
            if self.glass_enabled:
                backdrop = ctypes.c_int(2)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, 38, ctypes.byref(backdrop), ctypes.sizeof(backdrop)
                )
        except Exception:
            # Graceful fallback on older Windows builds
            pass

    def _setup_palette(self) -> None:
        if self.is_dark:
            self.bg = "#0d1117"
            self.surface = "#161b22"
            self.border = "#30363d"
            self.fg = "#f0f6fc"
            self.muted = "#8b949e"
            self.accent = "#38bdf8"
            self.accent_fg = "#090d16"
        else:
            self.bg = "#f6f8fa"
            self.surface = "#ffffff"
            self.border = "#d0d7de"
            self.fg = "#1f2328"
            self.muted = "#656d76"
            self.accent = "#0969da"
            self.accent_fg = "#ffffff"

        self.root.configure(bg=self.bg)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("TFrame", background=self.bg)
        style.configure("Card.TFrame", background=self.surface)
        style.configure("TLabel", background=self.bg, foreground=self.fg, font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=self.surface, foreground=self.fg, font=("Segoe UI", 10))
        style.configure("Header.TLabel", background=self.bg, foreground=self.fg, font=("Segoe UI", 15, "bold"))
        style.configure("Sub.TLabel", background=self.bg, foreground=self.muted, font=("Segoe UI", 9))

        style.configure(
            "Accent.TButton",
            background=self.accent,
            foreground=self.accent_fg,
            font=("Segoe UI", 10, "bold"),
            borderwidth=0,
            padding=(12, 6),
        )
        style.map("Accent.TButton", background=[("active", "#7dd3fc" if self.is_dark else "#0550ae")])

        style.configure(
            "Secondary.TButton",
            background=self.surface,
            foreground=self.fg,
            font=("Segoe UI", 10),
            borderwidth=1,
            padding=(10, 6),
        )

        style.configure(
            "Treeview",
            background=self.surface,
            foreground=self.fg,
            fieldbackground=self.surface,
            borderwidth=0,
            rowheight=26,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=self.bg,
            foreground=self.accent,
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
        )
        style.map("Treeview", background=[("selected", self.accent)], foreground=[("selected", self.accent_fg)])

    # ------------------------------------------------------------------
    # UI Layout & Journal Form
    # ------------------------------------------------------------------

    def _build_layout(self) -> None:
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill=tk.BOTH, expand=True)

        # Top Header
        header_frame = ttk.Frame(container)
        header_frame.pack(fill=tk.X, pady=(0, 12))

        ttk.Label(header_frame, text="JRM-Core • Journal & Runtime Shell", style="Header.TLabel").pack(side=tk.LEFT)

        glass_tag = "Glass ON" if self.glass_enabled else "Lite Mode"
        meta_text = f"{self.host_info.get('machine_name')} | {self.culture_info.get('culture_code')} | {glass_tag}"
        ttk.Label(header_frame, text=meta_text, style="Sub.TLabel").pack(side=tk.RIGHT, pady=(6, 0))

        # Entry Form Card
        form_card = ttk.Frame(container, style="Card.TFrame", padding=12)
        form_card.pack(fill=tk.X, pady=(0, 14))

        # Load lookup maps from SQLite
        self.codes_map = {f"{c['acronym']} - {c['designation']}": c["codeID"] for c in self.data_driver.get_codes()}
        self.indexes_map = {f"{i['index_code']} - {i['title']}": i["indexID"] for i in self.data_driver.get_indexes()}

        # Row 1: Category (Code) & Topic (Index)
        row1 = ttk.Frame(form_card, style="Card.TFrame")
        row1.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(row1, text="Category:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.code_var = tk.StringVar()
        self.code_combo = ttk.Combobox(
            row1, textvariable=self.code_var, values=list(self.codes_map.keys()), state="readonly", width=28
        )
        self.code_combo.pack(side=tk.LEFT, padx=(0, 16))
        if self.codes_map:
            self.code_combo.current(0)

        ttk.Label(row1, text="Topic Index:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.index_var = tk.StringVar()
        self.index_combo = ttk.Combobox(
            row1, textvariable=self.index_var, values=list(self.indexes_map.keys()), state="readonly", width=36
        )
        self.index_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        if self.indexes_map:
            self.index_combo.current(0)

        # Row 2: Entry Name & Root Directory
        row2 = ttk.Frame(form_card, style="Card.TFrame")
        row2.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(row2, text="Title:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.name_var = tk.StringVar()
        tk.Entry(
            row2,
            textvariable=self.name_var,
            bg=self.bg,
            fg=self.fg,
            insertbackground=self.fg,
            relief=tk.FLAT,
            font=("Segoe UI", 10),
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4, padx=(0, 12))

        ttk.Label(row2, text="Path:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.dir_var = tk.StringVar(value="System/UI")
        tk.Entry(
            row2,
            textvariable=self.dir_var,
            width=22,
            bg=self.bg,
            fg=self.fg,
            insertbackground=self.fg,
            relief=tk.FLAT,
            font=("Segoe UI", 10),
        ).pack(side=tk.LEFT, ipady=4)

        # Row 3: Description & Action Buttons
        row3 = ttk.Frame(form_card, style="Card.TFrame")
        row3.pack(fill=tk.X)

        ttk.Label(row3, text="Notes:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.desc_var = tk.StringVar()
        tk.Entry(
            row3,
            textvariable=self.desc_var,
            bg=self.bg,
            fg=self.fg,
            insertbackground=self.fg,
            relief=tk.FLAT,
            font=("Segoe UI", 10),
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4, padx=(0, 10))

        ttk.Button(row3, text="Stage to VRAM", style="Secondary.TButton", command=self._on_stage_vram).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(row3, text="Save to SQLite", style="Accent.TButton", command=self._on_save_sql).pack(side=tk.LEFT)

        # Diary Table (vw_diary)
        cols = ("ID", "Category", "Index_Topic", "Entry_Name", "Directory", "Date")
        self.tree = ttk.Treeview(container, columns=cols, show="headings", selectmode="browse")
        widths = {"ID": 45, "Category": 150, "Index_Topic": 180, "Entry_Name": 200, "Directory": 110, "Date": 130}
        for col in cols:
            self.tree.heading(col, text=col.replace("_", " "))
            self.tree.column(col, width=widths[col], anchor=tk.W)

        self.tree.pack(fill=tk.BOTH, expand=True)

        # Status Bar
        self.status_var = tk.StringVar(value="Ready • Connected to core.db & temp/vram")
        ttk.Label(container, textvariable=self.status_var, style="Sub.TLabel").pack(fill=tk.X, pady=(8, 0))

    # ------------------------------------------------------------------
    # Actions & Tray Window Controls
    # ------------------------------------------------------------------
    def _collect_form(self) -> Optional[dict]:
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("JRM-Core", "Please enter a title for the journal entry.")
        return None
        return {
        "name": name,
        "code_id": self.codes_map.get(self.code_var.get()),
        "index_id": self.indexes_map.get(self.index_var.get()),
        "description": self.desc_var.get().strip(),
        "root_directory": self.dir_var.get().strip(),
        }
    def _clear_form(self) -> None:
        self.name_var.set("")
        self.desc_var.set("")
    def _on_stage_vram(self) -> None:
        payload = self._collect_form()
        if not payload:
            return
            self.data_driver.stage_entry_to_vram(**payload)
            self._clear_form()
            self.status_var.set(f"Staged '{payload['name']}' to VRAM (will flush to SQLite on exit).")
    def _on_save_sql(self) -> None:
        payload = self._collect_form()
        if not payload:
            return
        new_id = self.data_driver.create_entry(**payload)
        self._clear_form()
        self.refresh_diary()
        self.status_var.set(f"Saved Entry #{new_id} directly to SQLite (core.db).")
    def refresh_diary(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
            for row in self.data_driver.get_diary(limit=50):
                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                    row.get("ID"),
                    row.get("Category"),
                    row.get("Index_Topic"),
                    row.get("Entry_Name"),
                    row.get("Directory"),
                    row.get("Date"),
                    ),
                )
    def show_window(self) -> None:
        self.refresh_diary()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
    def hide_window(self) -> None:
        self.root.withdraw()
    def run_mainloop(self) -> None:
        self.root.mainloop()
    def shutdown(self) -> None:
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
         pass