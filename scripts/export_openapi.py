import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402

docs_dir = ROOT / "docs"
docs_dir.mkdir(exist_ok=True)

spec = app.openapi()
(docs_dir / "openapi.json").write_text(
    json.dumps(spec, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("OpenAPI specification exported to docs/openapi.json")
