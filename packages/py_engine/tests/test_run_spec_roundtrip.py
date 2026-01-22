import json

from resume_engine.schemas import RunSpec


def test_run_spec_roundtrip():
    spec = RunSpec(
        resume_id=1,
        provider="openai",
        models={
            "embedding_model": "text-embedding-3-small",
            "generation_model": "gpt-4o-mini",
            "base_url": "https://api.openai.com/v1",
        },
        patches=[
            {
                "id": 99,
                "label": "Summary",
                "color": "#ff0000",
                "prompt_template": "Rewrite summary.",
                "anchor_spec": {"paragraph_index": 0, "prefix": "", "suffix": "", "fingerprint": "abc123"},
                "constraints": {
                    "min_length": 10,
                    "max_length": 200,
                    "allow_numbers": False,
                    "allowed_tools": [],
                },
                "retrieval": {"top_k": 5},
            }
        ],
    )

    payload = spec.model_dump_json()
    parsed = RunSpec.model_validate_json(payload)

    assert parsed.resume_id == 1
    assert parsed.patches[0].label == "Summary"
    assert json.loads(payload)["provider"] == "openai"
