"""Regenerate the same public signboards from the editable exhibition JSON files."""
import json
from pathlib import Path
from portfolio_exhibit_system import render_signboards_for_manifest

root = Path(__file__).resolve().parents[1]
for kind, filename in [('real', 'exhibits.json'), ('mock', 'mock.json')]:
    manifest = json.loads((root / 'data' / filename).read_text(encoding='utf-8'))
    render_signboards_for_manifest(manifest, root / 'assets' / 'boards' / kind)
print('Generated 8 boards from the two public manifests.')
