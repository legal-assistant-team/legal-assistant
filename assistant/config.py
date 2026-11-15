from pathlib import Path
import yaml

REQUIRED = ['allowed_root','model','max_file_bytes',
            'max_agent_steps','audit_db']

def load_config(path: str = 'config.yaml') -> dict:
    file = Path(path)
    if not file.exists():
        raise FileNotFoundError('Нет config.yaml: скопируй config.example.yaml и поправь пути')
    with open(file, encoding='utf-8') as f:
        data = yaml.safe_load(f) or {}
    missing = [key for key in REQUIRED if key not in data]
    if missing:
        raise KeyError(f'В config.yaml не хватает: {missing}')
    return data