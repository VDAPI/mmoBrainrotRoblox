# Strona odbioru rund

- Artefakt: „Vaelthorn: odbiór rund”, slug: f1a2a474-fc38-4f13-8480-64491628d395 (https://claude.ai/artifact/Wqca1rZTtrngRWewqjmrYk)
- Folder strony (stały, rośnie z rundami): `/mnt/project-files/zespol/strona/`
- Oceny: baza strony, kolekcja `oceny`, dokument `<runda>__<rzecz>` = `{ runda, rzecz, wersja, ocena (0–100), notatka, czas }`.
- Publikacja kolejnej rundy: `build.py` → `publish_files` (slug wyżej, `base_version` z `get_artifact`, tryb patch,
  pliki: `index.html`, `rundy.json`, `rundy/<id>.json`, nowe `img/<id>/*`).
