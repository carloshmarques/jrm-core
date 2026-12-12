# 🗺️ JRM-Core Architecture & Roadmap

## 🎯 Core Philosophy & Rules
- **100% Agnostic Engine:** Zero hardcoded paths, user names, or regional defaults. Drivers discover the environment at runtime.
- **3-Level Max Directory Depth:** Strict hierarchy limit (`jrm-core/Level1/Level2/Level3`).
- **Volatile Runtime (`temp/`):** Uses `vram/` (active state), `vrom/` (rendered `.json`/`.cfg`), and `session/` during execution, flushing snapshots to SQLite (`core.db`) on exit.
- **Native Win32 & System Tray:** Uses `ctypes` (`user32.dll`, `kernel32.dll`, `secur32.dll`) and `pystray` to run silently in the background.

---

## ✅ Completed (v0.1.0)
- [x] **SQLite Core (`System/Data/core.db`):** 12 relational tables (`application`, `codes`, `indexes`, `entry`, `directory_tree`, `users`, `calendar`, `host_machine`, `culture_defaults`, `themes`, `sessions`, `bugs`), 2 acronym triggers, and `vw_diary` view.
- [x] **Templates (`System/Templates/*.tpl`):** Dynamic blueprints for `host.json`, `application.json`, `defaults.cfg`, and `application_info.txt`.
- [x] **Modular Python Drivers (`System/Drivers/`):**
  - `PathDriver`: Dynamic root discovery and `temp/` lifecycle.
  - `ErrorDriver`: Offline SQLite bug logging + automated GitHub Issues creation via `.github/ISSUE_TEMPLATE/1-bug-report.md`.
  - `HostDriver`: Hardware, OS, user, Dark/Light theme discovery, and automatic Glass Effects policy (`RAM > 4096 MB`).
  - `CultureDriver`: Regional locale, currency, date, phone, and zip-code format discovery.
  - `TemplateDriver`: Renders `.tpl` files to `temp/vrom/` and exports YAML-frontmatter Markdown (`docs/host.md`).
  - `SessionManager`: Windows System Tray integration and SQLite flush on exit.

---

## 🚧 Next Steps (v0.2.0)

### 1. Repository & Assets Cleanup
- [ ] Fix broken URLs/badges in root `README.md` (lines 28 & 117).
- [ ] Separate assets properly (respecting the 3-level depth rule):
  - `./assets/` → Repository-only visuals (`README.md` banners/logos).
  - `./System/assets/` → Application-specific icons and UI resources (register in `core.db`).
- [ ] Register `docs/ROADMAP.md` and `System/assets/` in `core.db` (`entry` & `directory_tree`).

### 2. Bidirectional JSON ↔ Markdown Engine (`jrm_driver.py`)
- [ ] **SQLite/JSON → Markdown:** Export `entry` and `calendar` records into YAML-frontmatter `.md` files ready for **Jekyll** or **Pug**.
- [ ] **Markdown → JSON/SQLite:** Parse edited `.md` files back into structured JSON and sync changes into `core.db`.

### 3. Session & Tray Enhancements
- [ ] Add live `vram` ping/heartbeat updates while running in the System Tray.
- [ ] Add quick-action menu items in System Tray (e.g., *Export Journal Now*, *Open Docs Folder*, *Sync Open Bugs*).
