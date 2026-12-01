import json

from salbpgen.cli import main


def test_nrps_creates_output_folder(tmp_path, capsys):
    out = tmp_path / "new" / "x.nrp"
    assert main(["nrps", "-n", "150", "-T", "40", "--seed", "1", "-o", str(out)]) == 0
    assert out.exists() and out.with_suffix(".json").exists()
    summary = json.loads(capsys.readouterr().out)
    assert summary["tasks"] == 150
