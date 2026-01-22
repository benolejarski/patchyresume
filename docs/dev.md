# Developer Guide

## Architecture overview

- **Desktop wrapper**: Tauri.
- **Frontend**: Next.js + React + TypeScript.
- **Engine**: `resume_engine` Python package invoked as a CLI.
- **Shared**: JSON schemas and TypeScript types in `/packages/shared`.

The UI spawns Python commands and exchanges JSON via stdout or temp files. There is no long-running server in the MVP.

## Storage layout

All engine artifacts live under `--app-data-dir`:

- `app.db` (SQLite)
- `faiss.index` (derived embedding index)
- `runs/` (optional run artifacts)
- `specs/` (portable run specs)

## Anchor strategy

- UI patch boxes are **not** stored as pixel coordinates.
- The engine stores an `AnchorSpec` with:
  - paragraph index
  - prefix/suffix token fingerprint
  - optional heading context
  - optional tag marker (`[[PATCH:<id>]]`)
- `resolve_anchor` uses fuzzy matching (RapidFuzz) to handle small edits.

## CLI usage

```bash
poetry run resume-engine init --app-data-dir ~/.resume_patcher
poetry run resume-engine ingest --app-data-dir ~/.resume_patcher --files bullets.txt
poetry run resume-engine resume_add --app-data-dir ~/.resume_patcher --file resume.docx
poetry run resume-engine patches_from_ui --app-data-dir ~/.resume_patcher --resume-id 1 --ui-state ui_state.json
poetry run resume-engine spec_export --app-data-dir ~/.resume_patcher --resume-id 1 --out run_spec.json
poetry run resume-engine run --app-data-dir ~/.resume_patcher --spec run_spec.json --job job.txt --api-key $OPENAI_API_KEY
poetry run resume-engine apply --app-data-dir ~/.resume_patcher --run-id 1 --out ./exports --export-pdf false
```

## Adding providers

- Implement a new generator class similar to `OpenAIGenerator`.
- Implement a new embedder class similar to `OpenAIEmbedder`.
- Add provider routing in the CLI `command_run` function based on `RunSpec.provider`.
