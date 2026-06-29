from app.agent import tools


def test_calculator_basic():
    assert tools.calculator(expression="(3 + 4) * 2") == "14"


def test_calculator_division_is_clean():
    assert tools.calculator(expression="10 / 2") == "5"


def test_calculator_rejects_code_injection():
    out = tools.execute("calculator", {"expression": "__import__('os').system('ls')"})
    assert out.startswith("Error")


def test_text_stats_counts_words():
    out = tools.text_stats(text="Hello world. This is fun!")
    assert "words=5" in out
    assert "sentences=2" in out


def test_unknown_tool_returns_error():
    assert tools.execute("does_not_exist", {}).startswith("Error")


def test_tool_schemas_have_required_shape():
    schemas = tools.tool_schemas()
    assert len(schemas) >= 3
    for s in schemas:
        assert {"name", "description", "input_schema"} <= set(s)
