from System.Drivers import (
    PathDriver,
    ErrorDriver,
    HostDriver,
    CultureDriver,
    TemplateDriver,
    DataDriver,
    SessionManager,
)
from System.UI import JRMCoreShell


def bootstrap():
    paths = PathDriver()
    paths.init_runtime_env()
    errors = ErrorDriver(paths.db_path, paths.root_dir)
    session_id = None

    try:
        # Sincroniza eventuais bugs antigos que tenham ficado offline
        errors.sync_open_bugs()

        print("[1/6] Discovering Host Environment...")
        host = HostDriver(paths.db_path, paths.root_dir)
        host_info = host.discover_host()
        user_id, host_id, theme_id = host.sync_to_db(host_info)

        print("[2/6] Discovering Regional Culture...")
        culture = CultureDriver(paths.db_path)
        culture_info = culture.discover_culture()
        culture.sync_to_db(culture_info)

        print("[3/6] Building Templates & Exporting Markdown...")
        tpl = TemplateDriver(paths.db_path, paths.templates_dir, paths.vrom_dir, paths.root_dir)
        tpl.build_all(host_info, culture_info, theme_id, paths)

        print("[4/6] Mounting Relational Data & VRAM Driver...")
        data = DataDriver(paths.db_path, paths.vram_dir)

        print("[5/6] Initializing Session (VRAM/VROM)...")
        session = SessionManager(paths, user_id, host_id, theme_id, data_driver=data)
        session_id = session.start_session(host_info, culture_info)

        print(f"[6/6] Session #{session_id} ready! Minimizing to System Tray...")
        ui = JRMCoreShell(data, host_info, culture_info, session_id)

        session.run_tray_detached(
            on_open_ui=lambda: ui.root.after(0, ui.show_window),
            on_quit_app=lambda: ui.root.after(0, ui.shutdown),
        )
        ui.run_mainloop()

    except Exception as exc:
        bug_id = errors.log_bug("main.py", exc, severity="CRITICAL", session_id=session_id)
        print(f"[CRITICAL] Bug #{bug_id} logged to core.db and reported.")


if __name__ == "__main__":
    bootstrap()
