"""Additional Lab 05 failure/atomicity and configuration tests."""
import csv
import json
import logging
from pathlib import Path

import pytest
import yaml

from student_manager.lab05.config import load_config
from student_manager.lab05.exceptions import ConfigurationError, RecordValidationError
from student_manager.lab05.services import run_pipeline

HEADER = ["experiment_id", "name", "researcher", "parameter", "result", "date"]


def setup_files(root: Path, *, tolerant: bool = True, errors_csv: bool = True):
    source = root / "data.csv"
    with source.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        writer.writerow([1, "Температура", "Іваненко", "temperature", "22.5", "2026-12-01"])
        writer.writerow([2, "Помилка", "Іваненко", "temperature", "bad", "2026-12-01"])
        writer.writerow([3, "Напруга", "Коваль", "voltage", "3.5", "2026-12-01"])
    conf = {
        "input": {"path": "data.csv"},
        "output": {"path": "valid.json"},
        "processing": {"allowed_parameters": ["temperature", "voltage"], "skip_invalid": tolerant},
        "logging": {"level": "WARNING", "path": "run.log"},
    }
    if errors_csv:
        conf["output"]["errors_csv"] = "rejected.csv"
    configfile = root / "config.yaml"
    configfile.write_text(yaml.safe_dump(conf, allow_unicode=True), encoding="utf-8")
    return configfile


def test_tolerant_error_report_and_valid_export(tmp_path):
    config = load_config(setup_files(tmp_path))
    stats = run_pipeline(config, logging.getLogger("test.lab05.errorreport"))
    assert (stats.total, stats.valid, stats.invalid, stats.exported) == (3, 2, 1, 2)
    assert [row["experiment_id"] for row in json.loads(config.output_path.read_text(encoding="utf-8"))] == [1, 3]
    with config.error_report_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1 and rows[0]["line_number"] == "3" and rows[0]["field"] == "result"


def test_strict_failure_preserves_previous_output(tmp_path):
    config = load_config(setup_files(tmp_path, tolerant=False))
    config.output_path.write_text("PREVIOUS OUTPUT", encoding="utf-8")
    with pytest.raises(RecordValidationError):
        run_pipeline(config, logging.getLogger("test.lab05.strict"))
    assert config.output_path.read_text(encoding="utf-8") == "PREVIOUS OUTPUT"
    assert not config.error_report_path.exists()
    assert not list(tmp_path.glob("*.tmp"))


def test_duplicate_output_and_reject_path_not_allowed(tmp_path):
    configfile = setup_files(tmp_path)
    config = yaml.safe_load(configfile.read_text(encoding="utf-8"))
    config["output"]["errors_csv"] = "valid.json"
    configfile.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(configfile)


def test_jsonl_streaming_output(tmp_path):
    configfile = setup_files(tmp_path)
    raw = yaml.safe_load(configfile.read_text(encoding="utf-8"))
    raw["output"]["path"] = "valid.jsonl"
    configfile.write_text(yaml.safe_dump(raw), encoding="utf-8")
    config = load_config(configfile)
    stats = run_pipeline(config, logging.getLogger("test.lab05.jsonl"))
    rows = [json.loads(line) for line in config.output_path.read_text(encoding="utf-8").splitlines()]
    assert stats.exported == 2 and len(rows) == 2


def test_repeated_run_replaces_error_report_atomically(tmp_path):
    config = load_config(setup_files(tmp_path))
    run_pipeline(config, logging.getLogger("test.lab05.repeated"))
    run_pipeline(config, logging.getLogger("test.lab05.repeated"))
    with config.error_report_path.open(encoding="utf-8", newline="") as f:
        assert len(list(csv.DictReader(f))) == 1


def test_no_error_rows_writes_valid_csv_header(tmp_path):
    config = load_config(setup_files(tmp_path))
    text = config.input_path.read_text(encoding="utf-8").splitlines()
    config.input_path.write_text("\n".join([text[0], text[1], text[3]]) + "\n", encoding="utf-8")
    stats = run_pipeline(config, logging.getLogger("test.lab05.noerrors"))
    assert stats.invalid == 0
    assert config.error_report_path.read_text(encoding="utf-8").strip() == "line_number,field,reason"
