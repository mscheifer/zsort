from pathlib import Path

from zsort.main import main


def test_main_modifies_marked_dict_in_file(tmp_path: Path, capsys) -> None:
    source = tmp_path / "example.py"
    source.write_text(
        'X = {  # zsort\n'
        '    "b": 1,\n'
        '    "a": 2,\n'
        '}\n',
        encoding="utf-8",
    )

    assert main([str(source)]) == 0

    assert source.read_text(encoding="utf-8") == (
        'X = {  # zsort\n'
        '    "a": 2,\n'
        '    "b": 1,\n'
        '}\n'
    )
    assert capsys.readouterr().out == f"Sorted {source}\n"
