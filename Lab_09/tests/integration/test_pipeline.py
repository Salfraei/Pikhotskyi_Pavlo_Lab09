"""Інтеграція YAML/CSV/validation/repository/JSON на реальній тимчасовій FS."""
import json
import pytest
from student_manager.lab06.config import load_config
from student_manager.lab06.storage import ImportStats,import_results,export_json
from student_manager.lab06.services import ExperimentRepository,ExperimentService,TextReporter
from student_manager.lab06.exceptions import ValidationError, ConfigurationError
from student_manager.lab06.main import main


def config_text(name, strict=False):
    return (f"input:\n  path: {name}\noutput:\n  path: result.json\nprocessing:\n"
            "  allowed_parameters: [temperature, voltage, pressure]\n"
            f"  allowed_units: [C, V, kPa]\n  strict: {str(strict).lower()}\n")

@pytest.mark.integration
def test_full_tolerant_pipeline(tmp_path,temporary_csv,valid_row,monkeypatch):
    monkeypatch.delenv("LAB06_STRICT",raising=False)
    file=temporary_csv([valid_row,dict(valid_row,experiment_id="2",value="broken"),dict(valid_row,experiment_id="3",value="15.5")])
    cfg_file=tmp_path/"config.yaml"
    cfg_file.write_text(config_text(file.name),encoding="utf-8")
    cfg=load_config(cfg_file)
    stats=ImportStats()
    repo=ExperimentRepository()
    service=ExperimentService(repo,TextReporter())
    service.add_many(import_results(cfg.input_path, allowed_parameters=cfg.allowed_parameters,
                                    allowed_units=cfg.allowed_units,strict=cfg.strict,stats=stats))
    count=export_json(repo.all(),cfg.output_path)
    assert (stats.total,stats.valid,stats.invalid,count)==(3,2,1,2)
    assert json.loads(cfg.output_path.read_text(encoding="utf-8"))[1]["value"]==15.5
    assert service.summarize()["average"]==pytest.approx(19.0)

@pytest.mark.integration
def test_strict_pipeline_stops_before_export(tmp_path,temporary_csv,valid_row,monkeypatch):
    monkeypatch.delenv("LAB06_STRICT",raising=False)
    file=temporary_csv([valid_row,dict(valid_row,value="bad")])
    cfg_file=tmp_path/"config.yaml"
    cfg_file.write_text(config_text(file.name,True),encoding="utf-8")
    cfg=load_config(cfg_file)
    stats=ImportStats()
    with pytest.raises(ValidationError):
        list(import_results(cfg.input_path,allowed_parameters=cfg.allowed_parameters,
                            allowed_units=cfg.allowed_units,strict=cfg.strict,stats=stats))
    assert (stats.total,stats.valid,stats.invalid)==(2,1,1)
    assert not cfg.output_path.exists()

@pytest.mark.integration
def test_cli_success(tmp_path,temporary_csv,valid_row,monkeypatch,capsys):
    monkeypatch.delenv("LAB06_STRICT",raising=False)
    file=temporary_csv([valid_row])
    cfg_file=tmp_path/"config.yaml"
    cfg_file.write_text(config_text(file.name),encoding="utf-8")
    monkeypatch.setattr("sys.argv",["lab06","--config",str(cfg_file)])
    assert main()==0
    output=capsys.readouterr().out
    assert "експортовано: 1" in output
    assert (tmp_path/"result.json").is_file()

@pytest.mark.integration
def test_cli_invalid_config(tmp_path,monkeypatch,capsys):
    monkeypatch.setattr("sys.argv",["lab06","--config",str(tmp_path/"missing.yaml")])
    assert main()==1
    assert "Помилка обробки:" in capsys.readouterr().out

@pytest.mark.integration
def test_cli_strict_error(tmp_path,temporary_csv,valid_row,monkeypatch):
    monkeypatch.delenv("LAB06_STRICT",raising=False)
    file=temporary_csv([dict(valid_row,value="bad")])
    cfg_file=tmp_path/"config.yaml"
    cfg_file.write_text(config_text(file.name,True),encoding="utf-8")
    monkeypatch.setattr("sys.argv",["lab06","--config",str(cfg_file)])
    assert main()==1
    assert not (tmp_path/"result.json").exists()
