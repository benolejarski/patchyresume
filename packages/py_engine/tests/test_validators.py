from resume_engine.validators import validate_output


def test_numeric_validator_blocks_new_numbers():
    result = validate_output(
        "Managed 5 services.",
        "Managed 6 services.",
        {"min_length": 0, "max_length": 200, "allow_numbers": False, "allowed_tools": []},
        "backend job",
    )
    assert result.status == "red"
    assert "numbers" in result.details


def test_tool_validator_blocks_new_tools():
    result = validate_output(
        "Built APIs.",
        "Built APIs using Kubernetes.",
        {"min_length": 0, "max_length": 200, "allow_numbers": True, "allowed_tools": []},
        "cloud job",
    )
    assert result.status == "red"
    assert "tools" in result.details
