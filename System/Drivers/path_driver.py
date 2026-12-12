import shutil
from pathlib import Path


class PathDriver:
    def __init__(self):
        # Descobre a raiz do projeto (2 níveis acima de System/Drivers/path_driver.py)
        self.root_dir = Path(__file__).resolve().parents[2]
        
        # Caminhos estáticos do sistema
        self.system_dir = self.root_dir / "System"
        self.data_dir = self.system_dir / "Data"
        self.drivers_dir = self.system_dir / "Drivers"
        self.templates_dir = self.system_dir / "Templates"
        self.db_path = self.data_dir / "core.db"
        
        # Caminhos voláteis de execução (temp/)
        self.temp_dir = self.root_dir / "temp"
        self.vram_dir = self.temp_dir / "vram"
        self.vrom_dir = self.temp_dir / "vrom"
        self.session_dir = self.temp_dir / "session"

    def init_runtime_env(self):
        """Cria a estrutura temp/ (vram, vrom, session) ao iniciar."""
        for folder in [self.temp_dir, self.vram_dir, self.vrom_dir, self.session_dir]:
            folder.mkdir(parents=True, exist_ok=True)

    def cleanup_runtime_env(self):
        """Apaga a pasta temp/ ao encerrar (após guardar no SQLite)."""
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def validate_core_structure(self) -> dict:
        """Verifica se os diretórios essenciais e o core.db existem."""
        return {
            "root_exists": self.root_dir.exists(),
            "db_exists": self.db_path.exists(),
            "templates_exists": self.templates_dir.exists(),
            "temp_ready": self.temp_dir.exists()
        }
