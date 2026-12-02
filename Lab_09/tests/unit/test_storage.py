"""Валідація, streaming import, аварійні шляхи та атомарний export."""
import csv
import json
import pytest
from student_manager.lab06.storage import ImportStats, read_csv, parse_row, import_results, export_json, FIELDS
from student_manager.lab06.exceptions import DataImportError, DataExportError, ValidationError


def parse(valid_row, parameter_rules):
    return parse_row(valid_row, line=2, allowed_parameters=parameter_rules[0], allowed_units=parameter_rules[1])

def test_parse_valid(valid_row, parameter_rules):
    record = parse(valid_row, parameter_rules)
    assert record.measurement.value == pytest.approx(22.5)
    assert record.experiment.experiment_id == 1

@pytest.mark.parametrize("field,replacement", [
    ("experiment_id", "abc"), ("experiment_id", "0"), ("experiment_id", "-9"),
    ("name", ""), ("researcher", " "), ("parameter", "humidity"),
    ("value", "invalid"), ("value", "NaN"), ("value", "inf"),
    ("unit", "kg"), ("date", "2026-02-30"), ("date", " "),
])
def test_invalid_fields(valid_row, parameter_rules, field, replacement):
    valid_row[field] = replacement
    with pytest.raises(ValidationError) as exc:
        parse(valid_row, parameter_rules)
    assert exc.value.field == field
    assert exc.value.line == 2

def test_extra_column(valid_row,parameter_rules):
    valid_row[None] = ["extra"]
    with pytest.raises(ValidationError, match="Зайві"):
        parse(valid_row,parameter_rules)

def test_missing_field(valid_row,parameter_rules):
    del valid_row["unit"]
    with pytest.raises(ValidationError) as error:
        parse(valid_row,parameter_rules)
    assert error.value.field == "unit"

def test_invalid_numeric_exception_chain(valid_row,parameter_rules):
    valid_row["value"] = "not_numeric"
    with pytest.raises(ValidationError) as error:
        parse(valid_row,parameter_rules)
    assert isinstance(error.value.__cause__, ValueError)

def test_read_csv_lines(temporary_csv,valid_row):
    path = temporary_csv([valid_row, dict(valid_row, experiment_id="2")])
    data = list(read_csv(path))
    assert [line for line, _ in data] == [2,3]

def test_csv_bad_header(tmp_path):
    path=tmp_path/"bad.csv"
    path.write_text("wrong,header\n1,2\n",encoding="utf-8")
    with pytest.raises(DataImportError, match="заголовок"):
        list(read_csv(path))

def test_csv_missing_file(tmp_path):
    with pytest.raises(DataImportError) as error:
        list(read_csv(tmp_path/"no.csv"))
    assert isinstance(error.value.__cause__, OSError)

def test_tolerant_import(temporary_csv,valid_row,parameter_rules):
    path=temporary_csv([valid_row,dict(valid_row,experiment_id="no"),dict(valid_row,experiment_id="3")])
    stats=ImportStats()
    records=list(import_results(path,allowed_parameters=parameter_rules[0],allowed_units=parameter_rules[1],strict=False,stats=stats))
    assert (stats.total,stats.valid,stats.invalid) == (3,2,1)
    assert [x.experiment.experiment_id for x in records]==[1,3]

def test_strict_import(temporary_csv,valid_row,parameter_rules):
    path=temporary_csv([valid_row,dict(valid_row,value="bad")])
    stats=ImportStats()
    with pytest.raises(ValidationError):
        list(import_results(path,allowed_parameters=parameter_rules[0],allowed_units=parameter_rules[1],strict=True,stats=stats))
    assert (stats.total,stats.valid,stats.invalid)==(2,1,1)

def test_json_export(tmp_path, result_factory):
    dest=tmp_path/"nested"/"export.json"
    assert export_json([result_factory()],dest)==1
    value=json.loads(dest.read_text(encoding="utf-8"))
    assert value[0]["value"]==20.0
    assert not list(dest.parent.glob("*.tmp"))

def test_json_export_empty(tmp_path):
    dest=tmp_path/"empty.json"
    assert export_json([],dest)==0
    assert json.loads(dest.read_text(encoding="utf-8"))==[]

def test_atomic_export_rolls_back(tmp_path,result_factory):
    dest=tmp_path/"export.json"
    dest.write_text('preserved',encoding="utf-8")
    def source():
        yield result_factory()
        raise ValueError("Simulated failure")
    with pytest.raises(DataExportError) as error:
        export_json(source(),dest)
    assert isinstance(error.value.__cause__,ValueError)
    assert dest.read_text(encoding="utf-8")=="preserved"
    assert not list(tmp_path.glob("*.tmp"))

def test_export_io_error(tmp_path, result_factory):
    as_dir=tmp_path/"existing_directory.json"
    as_dir.mkdir()
    with pytest.raises(DataExportError):
        export_json([result_factory()],as_dir)
