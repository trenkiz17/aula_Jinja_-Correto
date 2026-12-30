import json
from pathlib import Path
from tempfile import NamedTemporaryFile


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def save(path, books):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as temp:
        json.dump(books, temp, ensure_ascii=False, indent=2)
    Path(temp.name).replace(path)
