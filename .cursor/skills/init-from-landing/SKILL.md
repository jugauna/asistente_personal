---
name: init-from-landing
description: >-
  Bootstraps an empty (or target) directory with the Remasa corporate project
  scaffold from remasa-landing: template, AGENTS.md, CLAUDE.md, .ai/rules,
  Cursor rules/skills, docs/specs. Use when the user asks to initialize,
  scaffold, or create base structure using remasa-landing, the GitHub URL
  https://github.com/remasa-ar/remasa-landing, or bootstrap Remasa in an empty folder.
---

# Init from remasa-landing

## Goal

Materialize the Remasa base structure in the **current working directory** (typically empty) using the official landing kit — not inventing folders by hand.

## Procedure

1. Confirm target cwd. If it has non-`.git` files, ask before using `--force` (or stop).
2. Prefer the local landing if present:
   - `/d/dev/remasa/assets/remasa-landing`
   - else clone/cache via the bootstrap script and `--landing=https://github.com/remasa-ar/remasa-landing`
3. Run **Git Bash** (Windows) from the project directory:

```bash
# Landing local (workstation Remasa)
/d/dev/remasa/assets/remasa-landing/scripts/bootstrap-proyecto.sh --name=<nombre-dominio>

# URL / otra máquina
bash /d/dev/remasa/assets/remasa-landing/scripts/bootstrap-proyecto.sh \
  --landing https://github.com/remasa-ar/remasa-landing \
  --name <nombre-dominio>
```

If the landing is not on disk, either clone it or pass `--landing https://github.com/remasa-ar/remasa-landing` (the script shallow-clones to cache).

4. Do **not** call `nuevo_proyecto.sh` unless the user wants the full Remasa path + private GitHub repo under `D:\dev\remasa\...`.
5. After bootstrap, remind:
   - `cp .env.example .env` && `docker compose up --build`
   - SDD: first spec under `docs/specs/`
   - Naming: no `proto`/`demo`/`prod`/`reusable` in code (taxonomy paths are separate)

## Flags

| Flag | Meaning |
|------|---------|
| `--landing=PATH\|URL` | Source kit |
| `--name=...` | README title (domain name, not category words) |
| `--force` | Allow non-empty directory |
| `--no-git` | Skip `git init` / initial commit |

## Prompt example (user)

> Inicializá este directorio vacío con la estructura base Remasa usando https://github.com/remasa-ar/remasa-landing (skill init-from-landing / bootstrap-proyecto.sh). Sin crear repo en GitHub.
