import json
import os
import tempfile

import pytest

from satview.config import load_config


def _write_config(tmp_path, data):
    path = os.path.join(tmp_path, "config.json")
    with open(path, "w") as f:
        json.dump(data, f)
    return path


def test_load_valid_config(tmp_path):
    cfg = {
        "paths": {"cache": "c", "downloads": "d", "locations": "l"},
        "ingestors": {},
    }
    path = _write_config(str(tmp_path), cfg)
    result = load_config(path)
    assert result["paths"]["cache"] == "c"


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        load_config("/nonexistent/config.json")


def test_missing_section(tmp_path):
    cfg = {"paths": {"cache": "c", "downloads": "d", "locations": "l"}}
    path = _write_config(str(tmp_path), cfg)
    with pytest.raises(ValueError, match="ingestors"):
        load_config(path)


def test_missing_nested_key(tmp_path):
    cfg = {"paths": {"cache": "c"}, "ingestors": {}}
    path = _write_config(str(tmp_path), cfg)
    with pytest.raises(ValueError, match="downloads"):
        load_config(path)
