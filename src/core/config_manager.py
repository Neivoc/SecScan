import json
from pathlib import Path

class ConfigManager:
    def __init__(self, config_file=None):
        if config_file is None:
            self.config_path = Path(__file__).parent.parent.parent / "config.json"
        else:
            self.config_path = Path(config_file)
        self._config = None

    def load(self):
        """Carga y retorna la configuración, cacheandola en memoria."""
        if self._config is not None:
            return self._config
            
        if self.config_path.exists():
            try:
                with self.config_path.open("r", encoding="utf-8") as f:
                    self._config = json.load(f)
            except json.JSONDecodeError:
                self._config = {}
        else:
            self._config = {}
            
        return self._config

    def get(self, key, default=None):
        """Obtiene un valor de configuracion."""
        cfg = self.load()
        return cfg.get(key, default)

    def set(self, key, value):
        """Establece un valor y guarda inmediatamente."""
        self.load() # Asegurar que tenemos la config cargada
        self._config[key] = value
        self.save()

    def save(self):
        """Guarda la configuración actual en el archivo."""
        if self._config is None:
            return
            
        # Ensure directory exists before saving
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with self.config_path.open("w", encoding="utf-8") as f:
            json.dump(self._config, f, indent=4, ensure_ascii=False)
