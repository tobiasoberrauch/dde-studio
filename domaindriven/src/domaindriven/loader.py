"""domaindriven.loader — Auto-Loader für ein Funktions- oder Prozess-Paket.

Importiert jedes Modul unter <package>/<...>/<name>.py. Dateien/Ordner mit führendem '_'
und __init__.py werden übersprungen (Infrastruktur). Jedes importierte Modul registriert
seine Funktion(en) selbst via register() bzw. register_process().
"""
from __future__ import annotations

import importlib
from pathlib import Path


def load_package(package: str) -> int:
    """Importiert alle öffentlichen Module des Pakets und liefert die Anzahl geladener Module.

    `package` ist der importierbare Paketname (z. B. "functions" oder "processes").
    """
    pkg = importlib.import_module(package)
    if not pkg.__file__:
        raise ValueError(f"{package} ist kein reguläres Paket (kein __init__.py)")
    pkg_dir = Path(pkg.__file__).resolve().parent
    count = 0
    for py in sorted(pkg_dir.rglob("*.py")):
        rel = py.relative_to(pkg_dir)
        if rel.name == "__init__.py":
            continue
        if any(part.startswith("_") for part in rel.parts):
            continue
        importlib.import_module(package + "." + ".".join(rel.with_suffix("").parts))
        count += 1
    return count
