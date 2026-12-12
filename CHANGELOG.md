<!-- markdownlint-disable MD024-->
# **Change Log** 📜📝

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [**0.1.0**] - 2026-12-12

### Added

* Relational SQLite core database (`System/Data/core.db`) with 12 tables, automatic acronym triggers, and the `vw_diary` view.
* Agnostic template system (`System/Templates/*.tpl`) for dynamic generation of `.json`, `.cfg`, and YAML-frontmatter Markdown (`docs/host.md`).
* Modular Python driver library (`System/Drivers/`):
  * `PathDriver`: Dynamic root discovery and volatile `temp/` (`vram`, `vrom`, `session`) management.
  * `ErrorDriver`: Offline SQLite bug logging with automated GitHub Issues reporting via `.github/ISSUE_TEMPLATE/1-bug-report.md`.
  * `HostDriver`: Native Windows hardware, user, Dark/Light theme discovery, and automatic Glass Effects policy (`RAM > 4096 MB`).
  * `CultureDriver`: Regional locale, currency, date, phone, and zip-code format discovery.
  * `TemplateDriver`: Template rendering engine and Markdown exporter.
  * `SessionManager`: Windows System Tray integration via `user32.dll` (`ctypes`) and `pystray`, with state flush to SQLite on exit.
* Main orchestrator (`main.py`) and repository configuration (`.gitignore`, `.gitattributes`, `LICENSE`).

---

## [**0.0.1**] - 2026-12-12

### Added

* The basic project structure from **[josee9988/project-template](https://github.com/Josee9988/project-template)**.
