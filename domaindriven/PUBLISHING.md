# domaindriven auf PyPI veröffentlichen

Zwei Wege. Der Tag-Weg (automatisch, ohne Token) ist der empfohlene.

## A) Automatisch per Tag (Trusted Publishing — empfohlen, kein Token)

Einmalige Einrichtung auf PyPI (nur beim ersten Mal):

1. https://pypi.org → **Your projects → Publishing → Add a pending publisher**
2. Werte eintragen:
   - **PyPI Project Name:** `domaindriven`
   - **Owner:** `tobiasoberrauch`
   - **Repository name:** `dde`
   - **Workflow name:** `publish-domaindriven.yml`
   - **Environment name:** `pypi`
3. In GitHub: Repo **dde → Settings → Environments → New environment → `pypi`** (kann leer bleiben).

Danach genügt ein Tag:

```bash
git tag domaindriven-v0.1.0
git push origin domaindriven-v0.1.0
```

Der Workflow [`.github/workflows/publish-domaindriven.yml`](../.github/workflows/publish-domaindriven.yml)
baut, testet und published — Version aus `pyproject.toml`. Für jede Release-Version zuerst
`version` in `pyproject.toml` bumpen, dann den passenden Tag pushen.

## B) Manuell per twine (braucht ein API-Token, das du danach rotierst)

```bash
cd domaindriven
python -m build                       # dist/domaindriven-<v>-py3-none-any.whl + .tar.gz
python -m pip install --upgrade twine
twine upload dist/*                    # fragt nach __token__ / dem PyPI-Token
```

## Vor jedem Release

- [ ] `version` in `pyproject.toml` erhöht (SemVer)
- [ ] `python -m pytest tests/ -q` grün
- [ ] `python -m build` baut wheel + sdist
- [ ] Name `domaindriven` ist frei/dir zugeordnet (geprüft: frei)
