"""YAML config + monkeypatch: відсутні ключі, типи, env overrides."""
import pytest
from student_manager.lab06.config import load_config
from student_manager.lab06.exceptions import ConfigurationError


def write_config(tmp_path, text):
    file=tmp_path/"config.yaml"
    file.write_text(text,encoding="utf-8")
    return file

BASE = """input:
  path: measurements.csv
output:
  path: export.json
processing:
  allowed_parameters: [temperature, voltage]
  allowed_units: [C, V]
  strict: false
"""

@pytest.fixture
def config_file(tmp_path):
    (tmp_path/"measurements.csv").write_text("demo",encoding="utf-8")
    return write_config(tmp_path,BASE)

def test_config_default(config_file,monkeypatch):
    monkeypatch.delenv("LAB06_STRICT",raising=False)
    cfg=load_config(config_file)
    assert cfg.strict is False
    assert cfg.input_path.is_file()
    assert cfg.output_path.suffix==".json"

def test_config_env_override_on(config_file,monkeypatch):
    monkeypatch.setenv("LAB06_STRICT","1")
    assert load_config(config_file).strict is True

def test_config_env_override_off(config_file,monkeypatch):
    monkeypatch.setenv("LAB06_STRICT","false")
    assert load_config(config_file).strict is False

def test_config_invalid_env(config_file,monkeypatch):
    monkeypatch.setenv("LAB06_STRICT","maybe")
    with pytest.raises(ConfigurationError,match="LAB06_STRICT"):
        load_config(config_file)

def test_config_file_missing(tmp_path):
    with pytest.raises(ConfigurationError):
        load_config(tmp_path/"absent.yaml")

@pytest.mark.parametrize("replacement", ["nonsense: [", "input: []", "input: {}"])
def test_config_malformed_yaml(tmp_path,replacement):
    with pytest.raises(ConfigurationError):
        load_config(write_config(tmp_path,replacement))

@pytest.mark.parametrize("replacement", [
    "  allowed_parameters: []", "  allowed_parameters: 123",
    "  allowed_units: []", "  allowed_units: [C, null]", "  strict: banana",
])
def test_config_invalid_rules(config_file,replacement,monkeypatch):
    monkeypatch.delenv("LAB06_STRICT",raising=False)
    content=config_file.read_text(encoding="utf-8")
    key=replacement.strip().split(":")[0]
    lines=content.splitlines()
    lines=[replacement if line.strip().startswith(key+":") else line for line in lines]
    config_file.write_text("\n".join(lines),encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(config_file)

def test_config_missing_input(config_file):
    config_file.write_text(BASE.replace("  path: measurements.csv", "  path: absent.csv"),encoding="utf-8")
    with pytest.raises(ConfigurationError,match="CSV"):
        load_config(config_file)

def test_config_bad_output_extension(config_file):
    config_file.write_text(BASE.replace("export.json","export.txt"),encoding="utf-8")
    with pytest.raises(ConfigurationError,match="JSON"):
        load_config(config_file)

def test_config_same_input_output(config_file):
    config_file.write_text(BASE.replace("export.json","measurements.csv"),encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(config_file)

def test_config_missing_key(config_file):
    config_file.write_text(BASE.replace("  strict: false", ""),encoding="utf-8")
    with pytest.raises(ConfigurationError,match="ключ"):
        load_config(config_file)


def test_config_bad_input_path_type(config_file):
    config_file.write_text(BASE.replace("path: measurements.csv", "path: null"),encoding="utf-8")
    with pytest.raises(ConfigurationError,match="шлях"):
        load_config(config_file)
