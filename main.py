from System.Drivers import (
    PathDriver,
    ErrorDriver,
    HostDriver,
    CultureDriver,
    TemplateDriver,
    SessionManager,
)

def bootstrap():
    paths = PathDriver()
    paths.init_runtime_env()
    errors = ErrorDriver(paths.db_path, paths.root_dir)
    session_id = None

    try:
        # Sincroniza eventuais bugs antigos que tenham ficado offline
        errors.sync_open_bugs()

        print("[1/5] Discovering Host Environment...")
        host = HostDriver(paths.db_path, paths.root_dir)
        host_info = host.discover_host()
        user_id, host_id, theme_id = host.sync_to_db(host_info)

        print("[2/5] Discovering Regional Culture...")
        culture = CultureDriver(paths.db_path)
        culture_info = culture.discover_culture()
        culture.sync_to_db(culture_info)

        print("[3/5] Building Templates & Exporting Markdown...")
        tpl = TemplateDriver(paths.db_path, paths.templates_dir, paths.vrom_dir, paths.root_dir)
        tpl.build_all(host_info, culture_info, theme_id, paths)

        print("[4/5] Initializing Session (VRAM/VROM)...")
        session = SessionManager(paths, user_id, host_id, theme_id)
        session_id = session.start_session(host_info, culture_info)

        print(f"[5/5] Session #{session_id} ready! Minimizing to System Tray...")
        session.run_in_tray()

    except Exception as exc:
        bug_id = errors.log_bug("main.py", exc, severity="CRITICAL", session_id=session_id)
        print(f"[CRITICAL] Bug #{bug_id} logged to core.db and reported.")

if __name__ == "__main__":
    bootstrap()

