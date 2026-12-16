import json
from pathlib import Path

from app.cmd.main import app


def main() -> None:
    path = Path("docs/openapi.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
