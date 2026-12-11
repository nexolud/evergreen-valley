# AGENTS.md — evergreen-valley

Stardew Valley modpack (SMAPI) for the nexolud org. Git-flow: `main` (prod) + `develop` (integration); feature branches from `develop`.

## Setup

- Clone with submodules: `git clone --recurse-submodules`.
- Requires: `task` (go-task), `git`, `python3`, `curl`, `unzip`/`7z`, `jq`. Tests also need `bats`.
- Env: copy `.env.example` → `.env` (`task env:init`), set `NEXUS_API_KEY` for mod downloads. `.env` is gitignored.

## Key commands

- `task` / `task --list` — list available tasks.
- `task mods:download` — download mods from `mods.json` (Nexus IDs) into `download/`, extract into `mods/`.
- `task mods:download:force` — re-download everything.
- `task mods:download:manual` — same, with a manual pause (Enter) between each mod.
- `task mods:extract` — extract all archives in `download/` into `mods/`.
- `task mods:add MOD_ID=123` — append a Nexus mod to `mods.json` (fetches name via API; dedup).
- `task mods:list` — print the mod list as Markdown (for README updates).
- `task env:init` | `task env:validate` | `task env:show`.
- `task lint:all` — YAML/Markdown/shell/action/docker lint (root delegates to `taskfiles/`).
- `task lint:shell` — shellcheck embedded Taskfile scripts.
- `npm run release` — release via release-it (requires `main` branch; creates GitHub release).
- Tests (hermetic, no network/Docker): `cd taskfiles && task test` or `bats taskfiles/test/`.

## Structure

- `mods/` — extracted mod folders (shipped in the pack).
- `download/` — downloaded archives (gitignored).
- `mods.json` — list of mods to fetch: `[{"id": 169, "name": "TimeSpeed"}, ...]` (legacy bare IDs still supported).
- `scripts/download_mods.py` — downloader (stdlib only; `--self-test` for a quick check).
- `taskfiles/` — **git submodule** (`koromerzhin/taskfiles`). External collection; don't edit casually. Own CI (`lint:all`, `test`, `lint:shell`).
- `config/` — not yet present ("à venir").

## Gotchas

- Root `Taskfile.yml` does **not** include the `download` namespace (removed); mod download tasks are defined locally. Don't re-add `download: ./taskfiles/download/Taskfile.yml` expecting mod tasks.
- `taskfiles/` is a submodule: changes there belong to the upstream repo, not this one.
- `.gitignore` ignores `*.zip`, `*.7z`, `download/`, `.env`, `Saves/`, logs.
- Commit messages in this repo are conventional-commit style (`chore:`, `feat:`), English.