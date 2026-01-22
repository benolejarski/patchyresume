# Resume Patcher RAG

Resume Patcher RAG is a **local-first** desktop app that lets you draw visual patch regions on a resume and use Retrieval-Augmented Generation (RAG) to rewrite those sections with your own BYOK LLM credentials. Nothing leaves your machine other than calls to your configured LLM/embeddings endpoint.

## Repository structure

```
/apps/desktop   # Tauri + Next.js UI
/packages/py_engine  # Poetry package: resume_engine
/packages/shared     # Shared schemas + TS types
/docs
```

## Prerequisites

- Node.js 18+
- Python 3.10+
- Poetry
- LibreOffice (optional, for PDF export + PDF import)

## Install

```bash
npm install
```

```bash
cd packages/py_engine
poetry install
```

## Run the desktop UI (dev)

```bash
npm run dev
```

The Next.js UI runs at `http://localhost:3000`. For a Tauri build, run the UI and use Tauri tooling as needed.

## Python engine CLI

Initialize storage:

```bash
poetry run resume-engine init --app-data-dir ~/.resume_patcher
```

Ingest bullet bank files (1–5 files):

```bash
poetry run resume-engine ingest --app-data-dir ~/.resume_patcher --files bullets1.txt bullets2.txt
```

Add a resume (DOCX or PDF):

```bash
poetry run resume-engine resume_add --app-data-dir ~/.resume_patcher --file /path/to/resume.docx
```

Generate a run from a `run_spec.json` and job description:

```bash
poetry run resume-engine run \
  --app-data-dir ~/.resume_patcher \
  --spec ./run_spec.json \
  --job ./job.txt \
  --api-key $OPENAI_API_KEY
```

Export a portable `run_spec.json` after configuring patches:

```bash
poetry run resume-engine spec_export --app-data-dir ~/.resume_patcher --resume-id 1 --out ./run_spec.json
```

Apply the run and export:

```bash
poetry run resume-engine apply \
  --app-data-dir ~/.resume_patcher \
  --run-id 1 \
  --out ./exports \
  --export-pdf true
```

## BYOK + privacy

- The app is local-first; only your LLM/embeddings provider receives requests.
- The UI requires an API key before any other screens are shown.
- The key is encrypted locally (AES-GCM) and never displayed after save.

## LibreOffice PDF caveats

- **Export**: PDF export uses LibreOffice headless if installed. If LibreOffice is missing, DOCX export still succeeds.
- **Import**: PDF import attempts a LibreOffice conversion to DOCX. If conversion fails, the engine returns an error.

## Docs

- [User guide](docs/user.md)
- [Developer guide](docs/dev.md)
