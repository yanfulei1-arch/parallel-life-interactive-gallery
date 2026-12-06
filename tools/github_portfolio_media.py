"""Fetch only the published, hash-checked portfolio assets; no Drive or API keys."""
from __future__ import annotations

import hashlib
from pathlib import Path
from urllib.request import urlopen

BASE_URL = 'https://raw.githubusercontent.com/yanfulei1-arch/parallel-life-interactive-gallery/main/assets/portfolio/'


def ensure_github_media(dest_dir, manifest, *, fetch=urlopen):
    dest_dir = Path(dest_dir).resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)
    result = {'ready': [], 'downloaded': [], 'failed': []}
    for item in manifest:
        name = item['name']
        if Path(name).name != name or '/' in name or '\\' in name:
            raise ValueError('Invalid portfolio filename')
        target = dest_dir / name
        expected_size, expected_hash = item['bytes'], item['sha256']
        if target.is_file() and target.stat().st_size == expected_size:
            if hashlib.sha256(target.read_bytes()).hexdigest() == expected_hash:
                result['ready'].append(name)
                continue
        partial = target.with_name(name + '.part')
        try:
            with fetch(BASE_URL + name, timeout=40) as response:
                payload = response.read(expected_size + 1)
            if len(payload) != expected_size or hashlib.sha256(payload).hexdigest() != expected_hash:
                raise ValueError('Portfolio asset size/hash mismatch')
            partial.write_bytes(payload)
            partial.replace(target)
            result['ready'].append(name)
            result['downloaded'].append(name)
        except (OSError, ValueError):
            partial.unlink(missing_ok=True)
            result['failed'].append(name)
    return result
