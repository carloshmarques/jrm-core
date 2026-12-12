import sqlite3
from pathlib import Path


class TemplateDriver:
    def __init__(self, db_path: Path, templates_dir: Path, vrom_dir: Path, root_dir: Path):
        self.db_path = db_path
        self.templates_dir = templates_dir
        self.vrom_dir = vrom_dir
        self.docs_dir = root_dir / "docs"
        self.docs_dir.mkdir(parents=True, exist_ok=True)

    def _get_app_metadata(self) -> dict:
        """Reads application metadata and active theme from core.db."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT name, version, stage, developed_by, under_license_of, created_at FROM application WHERE appID = 1"
            )
            row = cur.fetchone()
            if row:
                return {
                    "APP_NAME": row[0] or "jrm-core",
                    "APP_VERSION": row[1] or "0.1.0",
                    "APP_STAGE": row[2] or "Foundation",
                    "DEVELOPED_BY": row[3] or "Unknown",
                    "UNDER_LICENSE_OF": row[4] or "MIT",
                    "CREATED_AT": row[5] or "",
                }
        return {}

    def _render_template(self, template_name: str, replacements: dict) -> str:
        """Reads a .tpl file and replaces all {{KEY}} placeholders."""
        tpl_path = self.templates_dir / template_name
        if not tpl_path.exists():
            raise FileNotFoundError(f"Template not found: {tpl_path}")

        content = tpl_path.read_text(encoding="utf-8")
        for key, val in replacements.items():
            placeholder = f"{{{{{key}}}}}"
            if isinstance(val, bool):
                str_val = "true" if val else "false"
            else:
                str_val = str(val)
            content = content.replace(placeholder, str_val)
        return content

    def build_all(self, host_data: dict, culture_data: dict, theme_id: int, paths) -> dict:
        """Generates .json/.cfg files in temp/vrom and exports host.md to docs/."""
        app_meta = self._get_app_metadata()
        theme_name = "Modern Glass (RAM > 4GB)" if host_data["glass_effects_enabled"] else "Lite Solid (RAM <= 4GB)"

        replacements = {
            **app_meta,
            "MACHINE_NAME": host_data["machine_name"],
            "OS_VERSION": host_data["os_version"],
            "ARCHITECTURE": host_data["architecture"],
            "CPU_COUNTER": host_data["cpu_counter"],
            "AVAILABLE_RAM_MB": host_data["available_ram_mb"],
            "AVAILABLE_SPACE_GB": host_data["available_space_gb"],
            "POWER_OPTIONS": host_data["power_options"],
            "USER_NAME": host_data["user_name"],
            "DISPLAY_NAME": host_data["display_name"],
            "SYSTEM_THEME": host_data["system_theme"],
            "GLASS_EFFECTS_BOOL": host_data["glass_effects_enabled"],
            "CULTURE_CODE": culture_data["culture_code"],
            "LANGUAGE_NAME": culture_data["language_name"],
            "PHONE_FORMAT": culture_data["phone_format"],
            "CURRENCY_SYMBOL": culture_data["currency_symbol"],
            "ZIP_CODE_FORMAT": culture_data["zip_code_format"],
            "DATE_FORMAT": culture_data["date_format"],
            "DISCOVERED_ROOT_PATH": str(paths.root_dir).replace("\\", "/"),
            "DISCOVERED_DB_PATH": str(paths.db_path).replace("\\", "/"),
            "DISCOVERED_TEMP_PATH": str(paths.temp_dir).replace("\\", "/"),
            "ACTIVE_THEME_ID": theme_id,
            "ACTIVE_THEME_NAME": theme_name,
        }

        # Note: checks both spellings in case apllication_info.tpl wasn't renamed yet
        info_tpl = "application_info.tpl" if (self.templates_dir / "application_info.tpl").exists() else "apllication_info.tpl"

        outputs = {
            "host_json": self.vrom_dir / "host.json",
            "app_json": self.vrom_dir / "application.json",
            "defaults_cfg": self.vrom_dir / "defaults.cfg",
            "app_info": self.vrom_dir / "application_info.txt",
        }

        outputs["host_json"].write_text(self._render_template("host.json.tpl", replacements), encoding="utf-8")
        outputs["app_json"].write_text(self._render_template("application.json.tpl", replacements), encoding="utf-8")
        outputs["defaults_cfg"].write_text(self._render_template("defaults.cfg.tpl", replacements), encoding="utf-8")
        outputs["app_info"].write_text(self._render_template(info_tpl, replacements), encoding="utf-8")

        # Export Markdown report (host.md) for Jekyll/Pug or Journal docs
        host_md_path = self.docs_dir / "host.md"
        self._export_host_markdown(host_md_path, host_data, culture_data, theme_name)
        outputs["host_md"] = host_md_path

        return outputs

    def _export_host_markdown(self, md_path: Path, host_data: dict, culture_data: dict, theme_name: str):
        """Exports discovered host and culture specs to clean YAML-frontmatter Markdown."""
        md_content = (
            f"---\n"
            f"title: Host Environment Report\n"
            f"machine: {host_data['machine_name']}\n"
            f"os: {host_data['os_version']}\n"
            f"theme: {host_data['system_theme']}\n"
            f"glass_effects: {str(host_data['glass_effects_enabled']).lower()}\n"
            f"culture: {culture_data['culture_code']}\n"
            f"---\n\n"
            f"# Host Machine Profile (`{host_data['machine_name']}`)\n\n"
            f"## Hardware & System\n"
            f"- **OS:** {host_data['os_version']} ({host_data['architecture']})\n"
            f"- **CPU Cores:** {host_data['cpu_counter']}\n"
            f"- **Available RAM:** {host_data['available_ram_mb']} MB\n"
            f"- **Available Disk Space:** {host_data['available_space_gb']} GB\n"
            f"- **Power Plan:** {host_data['power_options']}\n\n"
            f"## Session & Graphics Policy\n"
            f"- **User:** {host_data['display_name']} (`{host_data['user_name']}`)\n"
            f"- **System Theme:** {host_data['system_theme']}\n"
            f"- **Active UI Theme:** {theme_name}\n"
            f"- **Glass Effects:** {'Enabled' if host_data['glass_effects_enabled'] else 'Disabled'}\n\n"
            f"## Regional & Culture Defaults\n"
            f"- **Locale:** {culture_data['language_name']} (`{culture_data['culture_code']}`)\n"
            f"- **Currency:** `{culture_data['currency_symbol']}`\n"
            f"- **Date Format:** `{culture_data['date_format']}`\n"
            f"- **Phone Mask:** `{culture_data['phone_format']}`\n"
            f"- **Zip Code Mask:** `{culture_data['zip_code_format']}`\n"
        )
        md_path.write_text(md_content, encoding="utf-8")
