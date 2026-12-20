from pathlib import Path

from zsort.main import main

_base = """
X = {  # zsort
    "b": 1,
    "a": 2,
}"""

_expected = """
X = {  # zsort
    "a": 2,
    "b": 1,
}"""


def test_main_modifies_marked_dict_in_file(tmp_path: Path, capsys) -> None:
    source = tmp_path / "example.py"
    source.write_text(_base, encoding="utf-8")

    assert main([str(source)]) == 0

    assert source.read_text(encoding="utf-8") == _expected
    assert capsys.readouterr().out == f"Sorted {source}\n"
