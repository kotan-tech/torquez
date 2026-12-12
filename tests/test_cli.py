from torquez import __version__
from torquez.cli import main


def test_version(capsys):
    for flag in ("-v", "-V", "--version", "--Version"):
        assert main([flag]) == 0
        assert __version__ in capsys.readouterr().out


def test_info_and_engine(capsys, tmp_path):
    assert main(["info", "--preset", "roadster"]) == 0
    assert "0-100" in capsys.readouterr().out
    assert main(["engine", "--preset", "hatch", "--step", "1000"]) == 0
    assert "kW" in capsys.readouterr().out
    f = tmp_path / "x.torquez"
    assert main(["new", str(f), "--preset", "boxer_awd"]) == 0
    assert main(["info", str(f), "--json"]) == 0
