<!-- markdownlint-disable MD032 MD033-->
# 🔥 **carloshmarques/jrm-core**

<div align="center">
  <!-- Change your logo -->
  <a href="https://github.com/carloshmarques/jrm-core">
   <img src="assets/img/banner.svg" alt="JRM-Core Banner" width="100%" />
  </a>
  <br>
  <a href="https://github.com/carloshmarques/jrm-core/issues">
    <img src="https://img.shields.io/github/issues/carloshmarques/jrm-core?color=0088ff&style=for-the-badge&logo=github" alt="carloshmarques/jrm-core's issues"/>
  </a>
  <a href="https://github.com/carloshmarques/jrm-core/pulls">
    <img src="https://img.shields.io/github/issues-pr/carloshmarques/jrm-core?color=0088ff&style=for-the-badge&logo=github"  alt="carloshmarques/jrm-core's pull requests"/>
  </a>
</div>

---

## 🤔 **About the project**

* **JRM-Core** (*Journal Resource Manager / JSON-Repository-Markdown*) is a 100% agnostic, lightweight engine designed to bridge structured data (**SQLite & JSON**) with static publishing formats (**Markdown** for Jekyll, Pug, and documentation workflows).
* Built without hardcoded assumptions: modular Python drivers automatically discover the host environment, hardware capabilities, regional culture, and directory paths at runtime.
* Runs silently in the Windows System Tray via native Win32 API calls (`user32.dll` / `ctypes`), managing volatile `vram`/`vrom` states in `temp/` and flushing session snapshots to SQLite on exit.

---

## ⚡ **Installation**

1. **Clone the repository:**
   ```bash
   git clone https://github.com/carloshmarques/jrm-core.git
   cd jrm-core
   ```

2. **Install runtime dependencies:**
   ```bash
   pip install pystray pillow
   ```

3. *(Optional)* **Configure automated GitHub Issues reporting:**
   Create a `.env` file in the root directory:
   ```env
   GITHUB_REPO=carloshmarques/jrm-core
   GITHUB_TOKEN=your_fine_grained_token_here
   ```

---

## 🚀 **Usage**

Run the main orchestrator from the project root:

```bash
python main.py
```

* **Startup:** Discovers host hardware/locale, renders `.tpl` templates into `temp/vrom/`, exports YAML-frontmatter Markdown to `docs/host.md`, and minimizes to the Windows System Tray.
* **Shutdown:** Right-click the **JRM-Core Engine** tray icon and select **Exit & Sync to SQL** to flush `vram`/`vrom` snapshots into `System/Data/core.db` and clean up `temp/`.

---

## 🌲 **Project tree**

```text
jrm-core/
├── .github/                    # Issue templates & CI workflows
├── assets/
│   └── img/
│       └── banner.svg          # Repository SVG header
├── docs/
│   ├── host.md                 # Auto-generated Markdown environment profile
│   └── ROADMAP.md              # Architecture & development milestones
├── System/
│   ├── Data/
│   │   └── core.db             # Agnostic SQLite relational journal database
│   ├── Drivers/                # Modular Python class library
│   │   ├── __init__.py
│   │   ├── culture_driver.py
│   │   ├── error_driver.py
│   │   ├── host_driver.py
│   │   ├── path_driver.py
│   │   ├── session_manager.py
│   │   └── template_driver.py
│   └── Templates/              # Dynamic .tpl blueprints
│       ├── application.json.tpl
│       ├── application_info.tpl
│       ├── defaults.cfg.tpl
│       └── host.json.tpl
├── temp/                       # Volatile runtime workspace (git-ignored)
│   ├── session/                # Session metadata
│   ├── vram/                   # Active session state
│   └── vrom/                   # Rendered .json and .cfg configs
├── CHANGELOG.md                # Release history
├── LICENSE                     # Project license
├── main.py                     # Main application orchestrator
└── README.md                   # Project documentation
```

---

## 📝 **Additional notes**

* Strictly adheres to a 3-level maximum directory depth rule across the entire architecture.
* Includes an automated error_driver that logs exceptions locally to SQLite and opens formatted bug reports directly in GitHub Issues.


---

## 📸 **Screenshots**

* *Coming soon — System Tray runtime & SQLite diary views.*

---

## 🍰 **Supporters and donators**

<a href="https://github.com/carloshmarques/jrm-core">
  <img alt="@carloshmarques/jrm-core's brand logo without text" align="right" src="assets/img/carlo.jpg" width="8%" />
</a>

We are currently looking for new donators to help and maintain this project! ❤️

By donating, you will help the development of this project, and *you will be featured in this jrm-core's README.md*, so everyone can see your kindness and visit your content ⭐.

---

If you find **JRM-Core** useful, consider giving the repository a **Star** ⭐ or following the project for updates!

---

jrm-core was generated from *[Josee9988/project-template](https://github.com/Josee9988/project-template)* 📚

---

## 🕵️ Extra recommendations

* Use **DB Browser for SQLite** or the **SQLite Viewer** VS Code extension to inspect `System/Data/core.db` and its `vw_diary` view.

---

## 🎉 Was the CLI tool helpful? Help us raise these numbers up

[![GitHub followers](https://img.shields.io/github/followers/carloshmarques.svg?style=social)](https://github.com/carloshmarques)
[![GitHub stars](https://img.shields.io/github/stars/carloshmarques/jrm-core.svg?style=social)](https://github.com/carloshmarques/jrm-core/stargazers)
[![GitHub watchers](https://img.shields.io/github/watchers/carloshmarques/jrm-core.svg?style=social)](https://github.com/carloshmarques/jrm-core/watchers)
[![GitHub forks](https://img.shields.io/github/forks/carloshmarques/jrm-core.svg?style=social)](https://github.com/carloshmarques/jrm-core/network/members)


Enjoy! 😃

---

## ⚖️📝 **License and Changelog**

See the license in the '**[LICENSE](LICENSE)**' file.

Watch the changes in the '**[CHANGELOG.md](CHANGELOG.md)**' file.

---

_Made with a lot of ❤️❤️ by **[@carloshmarques](https://github.com/carloshmarques)**_
