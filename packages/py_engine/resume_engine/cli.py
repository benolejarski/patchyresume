from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from .anchors import AnchorSpec, build_anchor_spec, resolve_anchor
from .db import from_json, get_connection, init_db, insert_many, to_json
from .docx_utils import get_paragraph_texts, load_document, replace_paragraph_text, save_document
from .embeddings import LocalHashEmbedder, OpenAIEmbedder
from .generation import OpenAIGenerator
from .rag import build_index, load_index, retrieve
from .schemas import RunSpec
from .utils import ensure_dir, file_hash
from .validators import validate_output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="resume_engine")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init")
    init_parser.add_argument("--app-data-dir", required=True)

    ingest_parser = subparsers.add_parser("ingest")
    ingest_parser.add_argument("--app-data-dir", required=True)
    ingest_parser.add_argument("--files", nargs="*", default=[])
    ingest_parser.add_argument("--paste", default=None)

    resume_parser = subparsers.add_parser("resume_add")
    resume_parser.add_argument("--app-data-dir", required=True)
    resume_parser.add_argument("--file", required=True)

    patches_parser = subparsers.add_parser("patches_from_ui")
    patches_parser.add_argument("--app-data-dir", required=True)
    patches_parser.add_argument("--resume-id", type=int, required=True)
    patches_parser.add_argument("--ui-state", required=True)

    export_parser = subparsers.add_parser("spec_export")
    export_parser.add_argument("--app-data-dir", required=True)
    export_parser.add_argument("--resume-id", type=int, required=True)
    export_parser.add_argument("--out", required=True)

    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--app-data-dir", required=True)
    run_parser.add_argument("--spec", required=True)
    run_parser.add_argument("--job", required=True)
    run_parser.add_argument("--api-key", required=False)

    apply_parser = subparsers.add_parser("apply")
    apply_parser.add_argument("--app-data-dir", required=True)
    apply_parser.add_argument("--run-id", type=int, required=True)
    apply_parser.add_argument("--out", required=True)
    apply_parser.add_argument("--export-pdf", default="false")

    return parser.parse_args()


def command_init(app_data_dir: Path) -> dict:
    conn = get_connection(app_data_dir)
    init_db(conn)
    return {"status": "ok"}


def command_ingest(app_data_dir: Path, files: list[str], paste: str | None) -> dict:
    conn = get_connection(app_data_dir)
    init_db(conn)

    entries = []
    for file in files:
        path = Path(file)
        text = path.read_text(encoding="utf-8")
        entries.append((text, str(path), to_json({})))

    if paste:
        pasted = Path(paste).read_text(encoding="utf-8")
        entries.append((pasted, "paste", to_json({})))

    if entries:
        insert_many(
            conn,
            "INSERT INTO bullet_items (text, source_file, metadata_json) VALUES (?, ?, ?)",
            entries,
        )

    embedder = LocalHashEmbedder()
    cursor = conn.execute("SELECT text FROM bullet_items")
    texts = [row["text"] for row in cursor.fetchall()]
    build_index(app_data_dir, embedder, texts)

    return {"status": "ok", "count": len(entries)}


def convert_pdf_to_docx(pdf_path: Path, output_dir: Path) -> Path:
    ensure_dir(output_dir)
    result = subprocess.run(
        [
            "soffice",
            "--headless",
            "--convert-to",
            "docx",
            "--outdir",
            str(output_dir),
            str(pdf_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError("LibreOffice conversion failed. Ensure soffice is installed.")
    return output_dir / (pdf_path.stem + ".docx")


def command_resume_add(app_data_dir: Path, file_path: Path) -> dict:
    conn = get_connection(app_data_dir)
    init_db(conn)

    if file_path.suffix.lower() == ".pdf":
        docx_path = convert_pdf_to_docx(file_path, app_data_dir / "imports")
    else:
        docx_path = file_path

    hash_value = file_hash(docx_path)
    cursor = conn.execute(
        "INSERT INTO resumes (file_path, file_hash) VALUES (?, ?)",
        (str(docx_path), hash_value),
    )
    conn.commit()
    return {"status": "ok", "resume_id": cursor.lastrowid, "file_path": str(docx_path)}


def command_patches_from_ui(app_data_dir: Path, resume_id: int, ui_state_path: Path) -> dict:
    conn = get_connection(app_data_dir)
    init_db(conn)
    state = json.loads(ui_state_path.read_text(encoding="utf-8"))

    resume_row = conn.execute("SELECT file_path FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    if not resume_row:
        raise RuntimeError("Resume not found.")

    doc = load_document(Path(resume_row["file_path"]))
    paragraphs = get_paragraph_texts(doc)

    patches = []
    for patch in state.get("patches", []):
        paragraph_index = int(patch.get("paragraph_index", 0))
        text = paragraphs[paragraph_index] if paragraphs else ""
        anchor = build_anchor_spec(paragraph_index, text)
        constraints = patch.get("constraints", {})
        retrieval = patch.get("retrieval", {})
        prompt_template = patch.get("prompt_template", "Rewrite this section.")
        label = patch.get("label", "Patch")
        color = patch.get("color", "#ff6b6b")

        cursor = conn.execute(
            """
            INSERT INTO patches (resume_id, color, label, anchor_spec_json, prompt_template, constraints_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                resume_id,
                color,
                label,
                to_json(anchor.to_dict()),
                prompt_template,
                to_json(
                    {
                        "min_length": constraints.get("min_length", 0),
                        "max_length": constraints.get("max_length", 500),
                        "allow_numbers": constraints.get("allow_numbers", False),
                        "allowed_tools": constraints.get("allowed_tools", []),
                        "top_k": retrieval.get("top_k", 5),
                    }
                ),
            ),
        )
        patches.append({"id": cursor.lastrowid, "anchor_spec": anchor.to_dict()})

    conn.commit()
    return {"status": "ok", "patches": patches}


def command_spec_export(app_data_dir: Path, resume_id: int, out_path: Path) -> dict:
    conn = get_connection(app_data_dir)
    init_db(conn)

    patch_rows = conn.execute(
        "SELECT id, label, color, anchor_spec_json, prompt_template, constraints_json FROM patches WHERE resume_id = ?",
        (resume_id,),
    ).fetchall()

    patches = []
    for row in patch_rows:
        constraints = from_json(row["constraints_json"])
        patches.append(
            {
                "id": row["id"],
                "label": row["label"],
                "color": row["color"],
                "promptTemplate": row["prompt_template"],
                "anchorSpec": from_json(row["anchor_spec_json"]),
                "constraints": {
                    "minLength": constraints.get("min_length", 0),
                    "maxLength": constraints.get("max_length", 500),
                    "allowNumbers": constraints.get("allow_numbers", False),
                    "allowedTools": constraints.get("allowed_tools", []),
                },
                "retrieval": {"topK": constraints.get("top_k", 5)},
            }
        )

    spec = {
        "resumeId": resume_id,
        "provider": "openai",
        "models": {
            "embeddingModel": "text-embedding-3-small",
            "generationModel": "gpt-4o-mini",
            "baseUrl": "https://api.openai.com/v1",
        },
        "patches": patches,
    }

    out_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": "ok", "path": str(out_path)}

def command_run(app_data_dir: Path, spec_path: Path, job_path: Path, api_key: str | None) -> dict:
    conn = get_connection(app_data_dir)
    init_db(conn)
    run_spec = RunSpec.model_validate_json(spec_path.read_text(encoding="utf-8"))
    job_text = job_path.read_text(encoding="utf-8")

    resume_row = conn.execute("SELECT file_path FROM resumes WHERE id = ?", (run_spec.resume_id,)).fetchone()
    if not resume_row:
        raise RuntimeError("Resume not found.")

    doc = load_document(Path(resume_row["file_path"]))
    paragraphs = get_paragraph_texts(doc)

    if api_key is None:
        api_key = ""
    if not api_key:
        raise RuntimeError("API key required for generation.")

    embedder = OpenAIEmbedder(api_key, run_spec.models.embedding_model, run_spec.models.base_url)
    generator = OpenAIGenerator(api_key, run_spec.models.generation_model, run_spec.models.base_url)

    cursor = conn.execute("SELECT text FROM bullet_items")
    bullet_texts = [row["text"] for row in cursor.fetchall()]
    if bullet_texts:
        build_index(app_data_dir, embedder, bullet_texts)

    index = load_index(app_data_dir)

    outputs = []
    for patch in run_spec.patches:
        anchor = AnchorSpec(**patch.anchor_spec)
        resolved_index = resolve_anchor(paragraphs, anchor)
        if resolved_index is None:
            result = {
                "patch_id": patch.id,
                "before_text": "",
                "after_text": "",
                "validator_status": "red",
                "validator_details": {"anchor": "Anchor resolution failed."},
            }
            outputs.append(result)
            continue

        before_text = paragraphs[resolved_index]

        retrieved = []
        if index is not None:
            _, indices = retrieve(embedder, index, job_text, patch.retrieval.top_k)
            retrieved = [bullet_texts[i] for i in indices if i < len(bullet_texts)]

        prompt = "".join(
            [
                patch.prompt_template,
                "\n\nJob Description:\n",
                job_text,
                "\n\nResume Section:\n",
                before_text,
                "\n\nBullet Bank:\n",
                "\n".join(retrieved),
                "\n\nReturn replacement text only.",
            ]
        )

        after_text = generator.generate(prompt)
        validation = validate_output(
            before_text,
            after_text,
            {
                "min_length": patch.constraints.min_length,
                "max_length": patch.constraints.max_length,
                "allow_numbers": patch.constraints.allow_numbers,
                "allowed_tools": patch.constraints.allowed_tools,
            },
            job_text,
        )

        outputs.append(
            {
                "patch_id": patch.id,
                "before_text": before_text,
                "after_text": after_text,
                "validator_status": validation.status,
                "validator_details": validation.details,
            }
        )

    run_cursor = conn.execute(
        "INSERT INTO runs (resume_id, job_desc_text, run_spec_json, status) VALUES (?, ?, ?, ?)",
        (run_spec.resume_id, job_text, run_spec.model_dump_json(), "completed"),
    )
    run_id = run_cursor.lastrowid

    for output in outputs:
        conn.execute(
            """
            INSERT INTO run_outputs (run_id, patch_id, before_text, after_text, validator_status, validator_details_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                output["patch_id"],
                output["before_text"],
                output["after_text"],
                output["validator_status"],
                to_json(output["validator_details"]),
            ),
        )
    conn.commit()

    return {"status": "ok", "run_id": run_id, "outputs": outputs}


def command_apply(app_data_dir: Path, run_id: int, out_dir: Path, export_pdf: bool) -> dict:
    conn = get_connection(app_data_dir)
    init_db(conn)

    run_row = conn.execute("SELECT resume_id FROM runs WHERE id = ?", (run_id,)).fetchone()
    if not run_row:
        raise RuntimeError("Run not found.")

    resume_row = conn.execute("SELECT file_path FROM resumes WHERE id = ?", (run_row["resume_id"],)).fetchone()
    if not resume_row:
        raise RuntimeError("Resume not found.")

    doc = load_document(Path(resume_row["file_path"]))
    paragraphs = get_paragraph_texts(doc)

    outputs = conn.execute(
        "SELECT patch_id, before_text, after_text, validator_status FROM run_outputs WHERE run_id = ?",
        (run_id,),
    ).fetchall()

    for output in outputs:
        if output["validator_status"] == "red":
            continue
        for index, text in enumerate(paragraphs):
            if text == output["before_text"]:
                replace_paragraph_text(doc, index, output["after_text"])
                break

    ensure_dir(out_dir)
    out_docx = out_dir / "resume_patched.docx"
    save_document(doc, out_docx)

    pdf_path = None
    if export_pdf:
        pdf_path = out_dir / "resume_patched.pdf"
        result = subprocess.run(
            [
                "soffice",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out_dir),
                str(out_docx),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            pdf_path = None

    return {"status": "ok", "docx": str(out_docx), "pdf": str(pdf_path) if pdf_path else None}


def main() -> None:
    args = parse_args()
    app_data_dir = Path(args.app_data_dir)

    if args.command == "init":
        result = command_init(app_data_dir)
    elif args.command == "ingest":
        result = command_ingest(app_data_dir, args.files, args.paste)
    elif args.command == "resume_add":
        result = command_resume_add(app_data_dir, Path(args.file))
    elif args.command == "patches_from_ui":
        result = command_patches_from_ui(app_data_dir, args.resume_id, Path(args.ui_state))
    elif args.command == "spec_export":
        result = command_spec_export(app_data_dir, args.resume_id, Path(args.out))
    elif args.command == "run":
        result = command_run(app_data_dir, Path(args.spec), Path(args.job), args.api_key)
    elif args.command == "apply":
        export_pdf = str(args.export_pdf).lower() == "true"
        result = command_apply(app_data_dir, args.run_id, Path(args.out), export_pdf)
    else:
        raise RuntimeError("Unknown command")

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
