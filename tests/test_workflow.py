import numpy as np
import pytest

from leviathan.evidence import load_bundle, single_file
from leviathan.records import read, save
from leviathan.validation import validate_study
from leviathan.workflow import checked, run_stages, stages


def test_receipt_and_data_are_current(tmp_path):
    dst = tmp_path / "result"
    first = run_stages(["twins"], tmp_path, dst, lambda s: None)
    assert first == run_stages(["twins"], tmp_path, dst, lambda s: None)
    assert first["twins"]["files"] == checked("twins", dst)["files"]
    f = dst / "physics/twins.json"
    f.write_text("{}")
    with pytest.raises(ValueError):
        run_stages(["twins"], tmp_path, dst)
    assert f.read_text() == "{}"


def test_never_overwrite_an_unrelated_study(tmp_path):
    (tmp_path / "notes").write_text("authored")
    with pytest.raises(ValueError):
        run_stages(["bench"], tmp_path, tmp_path)
    assert (tmp_path / "notes").read_text() == "authored"
    assert stages(["followup", "primary"]) == ["tables", "primary", "followup"]
    with pytest.raises(ValueError):
        stages(["bogus"])


def test_recording_is_finite_and_failure_preserves_previous(tmp_path):
    p = tmp_path / "data.json"
    save(p, {"value": np.float64(3.4)})
    with pytest.raises(ValueError):
        save(p, {"value": np.nan})
    assert read(p) == {"value": 3.4}


def test_export_has_no_external_scripts_and_rechecks_measurements():
    app = single_file()
    assert 'src="data:image/svg+xml' in app and "data:font/ttf" in app
    assert '<link rel="stylesheet"' not in app and "<script src=" not in app
    assert "Open Font License" in app and "Copyright (c) 2020 Leo" in app
    r = load_bundle()
    assert validate_study(r)["tests"] == 15
    r["results"]["twins"]["a"]["height"] = 0
    with pytest.raises(ValueError):
        validate_study(r)
