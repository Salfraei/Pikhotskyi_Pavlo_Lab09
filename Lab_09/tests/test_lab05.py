"""Автоматичні тести лабораторної №5 (варіант 15)."""
from __future__ import annotations
import csv
import json
import logging
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import yaml
from student_manager.lab05.benchmark import generate_csv, eager_count, streaming_count, run_benchmark
from student_manager.lab05.config import load_config
from student_manager.lab05.exceptions import (ConfigurationError, DataExportError,
                                              DataImportError, RecordValidationError)
from student_manager.lab05.exporters import export_records
from student_manager.lab05.logging_config import configure_logging
from student_manager.lab05.models import ExperimentRecord
from student_manager.lab05.readers import read_csv_rows
from student_manager.lab05.services import ImportStatistics, iter_valid_records, run_pipeline
from student_manager.lab05.utils import logged_operation
from student_manager.lab05.validators import parse_record

HEADER = ('experiment_id','name','researcher','parameter','result','date')
VALID = ('1','Exp','Researcher','temperature','22.5','2026-11-20')
ALLOWED = frozenset(('temperature', 'voltage'))

class Lab05Test(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.csv = self.root / 'data.csv'
        self.result = self.root / 'out.json'
        self.log = self.root / 'log.txt'
        self.logger = logging.getLogger(f'test_lab05.{id(self)}')
        self.logger.addHandler(logging.NullHandler())
        self.logger.setLevel(logging.CRITICAL)

    def csv_rows(self, rows):
        with self.csv.open('w', encoding='utf8', newline='') as f:
            w = csv.writer(f);w.writerow(HEADER);w.writerows(rows)

    def config(self, skip=True, data=None):
        self.csv_rows([VALID])
        raw = {
            'input': {'path':'data.csv'},
            'output':{'path':'out.json'},
            'processing': {'allowed_parameters':['temperature','voltage'], 'skip_invalid':skip},
            'logging':{'level':'INFO','path':'log.txt'}
        }
        if data is not None:
            raw = data
        path = self.root / 'config.yaml'
        path.write_text(yaml.safe_dump(raw),encoding='utf8')
        return path

    def parse(self, row=VALID, line=2):
        return parse_record(dict(zip(HEADER,row)),line_number=line,allowed_parameters=ALLOWED)

    def test_parse_valid(self):
        record=self.parse();self.assertEqual(record.experiment_id,1)
        self.assertEqual(record.recorded_on,date(2026,11,20))
    def test_serialization_schema(self):
        self.assertEqual(tuple(self.parse().to_dict()),HEADER)
    def test_frozen_dataclass(self):
        from dataclasses import FrozenInstanceError
        with self.assertRaises(FrozenInstanceError):
            self.parse().result=3.0
    def test_id_zero(self):
        with self.assertRaises(RecordValidationError):self.parse(('0',*VALID[1:]))
    def test_id_non_numeric_chains(self):
        with self.assertRaises(RecordValidationError) as cm:self.parse(('abc',*VALID[1:]))
        self.assertIsInstance(cm.exception.__cause__,ValueError)
        self.assertEqual(cm.exception.field,'experiment_id')
    def test_empty_name(self):
        with self.assertRaises(RecordValidationError):self.parse(('1','','R','temperature','4','2026-11-20'))
    def test_empty_researcher(self):
        with self.assertRaises(RecordValidationError):self.parse(('1','A','','temperature','4','2026-11-20'))
    def test_empty_parameter(self):
        with self.assertRaises(RecordValidationError):self.parse(('1','A','R','','4','2026-11-20'))
    def test_not_allowed_parameter(self):
        with self.assertRaises(RecordValidationError):self.parse(('1','A','R','humidity','4','2026-11-20'))
    def test_nonnumeric_result_chain(self):
        with self.assertRaises(RecordValidationError) as cm:self.parse(('1','A','R','temperature','bad','2026-11-20'))
        self.assertIsInstance(cm.exception.__cause__,ValueError)
        self.assertEqual(cm.exception.line_number,2)
    def test_nan(self):
        with self.assertRaises(RecordValidationError):self.parse(('1','A','R','temperature','nan','2026-11-20'))
    def test_inf(self):
        with self.assertRaises(RecordValidationError):self.parse(('1','A','R','temperature','inf','2026-11-20'))
    def test_invalid_date_chains(self):
        with self.assertRaises(RecordValidationError) as cm:self.parse(('1','A','R','temperature','4','2026-44-44'))
        self.assertIsInstance(cm.exception.__cause__,ValueError)
    def test_missing_field(self):
        row=dict(zip(HEADER,VALID));row.pop('researcher')
        with self.assertRaises(RecordValidationError):
            parse_record(row,line_number=2,allowed_parameters=ALLOWED)
    def test_extra_columns(self):
        row=dict(zip(HEADER,VALID));row[None]=['unexpected']
        with self.assertRaises(RecordValidationError):
            parse_record(row,line_number=2,allowed_parameters=ALLOWED)
    def test_whitespace_trim(self):
        self.assertEqual(self.parse(('1','  Exp  ',' R ','temperature','22.5','2026-11-20')).name,'Exp')
    def test_streaming_reader(self):
        self.csv_rows([VALID, VALID]);rows=read_csv_rows(self.csv)
        self.assertEqual(next(rows)[0],2)
        self.assertEqual(next(rows)[0],3)
        with self.assertRaises(StopIteration):next(rows)
    def test_bad_csv_header(self):
        self.csv.write_text('a,b\n1,2\n',encoding='utf8')
        with self.assertRaises(DataImportError):list(read_csv_rows(self.csv))
    def test_missing_csv(self):
        with self.assertRaises(DataImportError):list(read_csv_rows(self.csv))
    def test_tolerant_statistics(self):
        self.csv_rows([VALID,('2','Bad','R','temperature','bad','2026-11-20'),VALID])
        stat=ImportStatistics();records=list(iter_valid_records(self.csv,allowed_parameters=ALLOWED,
                              skip_invalid=True,statistics=stat,logger=self.logger))
        self.assertEqual((stat.total,stat.valid,stat.invalid,len(records)),(3,2,1,2))
    def test_strict_stops(self):
        self.csv_rows([VALID,('2','Bad','R','temperature','bad','2026-11-20'),VALID])
        stat=ImportStatistics()
        with self.assertRaises(RecordValidationError):
            list(iter_valid_records(self.csv,allowed_parameters=ALLOWED,
                      skip_invalid=False,statistics=stat,logger=self.logger))
        self.assertEqual((stat.total,stat.valid,stat.invalid),(2,1,1))
    def test_export_json(self):
        self.assertEqual(export_records([self.parse()],self.result),1)
        self.assertEqual(json.loads(self.result.read_text(encoding='utf8'))[0]['date'],'2026-11-20')
    def test_export_empty(self):
        self.assertEqual(export_records([],self.result),0)
        self.assertEqual(json.loads(self.result.read_text(encoding='utf8')),[])
    def test_export_jsonl(self):
        path=self.root/'output.jsonl'
        self.assertEqual(export_records([self.parse(),self.parse()],path),2)
        self.assertEqual(len(path.read_text(encoding='utf8').splitlines()),2)
    def test_atomic_success_replaces_file(self):
        self.result.write_text('OLD',encoding='utf8')
        export_records([self.parse()],self.result)
        self.assertNotIn('OLD',self.result.read_text(encoding='utf8'))
    def test_atomic_failure_does_not_destroy_old(self):
        self.result.write_text('OLD',encoding='utf8')
        def broken():
            yield self.parse()
            raise RuntimeError('crash during stream')
        with self.assertRaises(RuntimeError):export_records(broken(),self.result)
        self.assertEqual(self.result.read_text(encoding='utf8'),'OLD')
        self.assertEqual(list(self.root.glob('*.tmp')),[])
    def test_atomic_strict_failure_preserves_output(self):
        self.csv_rows([VALID,('2','Bad','R','temperature','bad','2026-11-20')])
        self.result.write_text('PREVIOUS VALID OUTPUT',encoding='utf8')
        stat=ImportStatistics()
        records=iter_valid_records(self.csv,allowed_parameters=ALLOWED,skip_invalid=False,
                                  statistics=stat,logger=self.logger)
        with self.assertRaises(RecordValidationError):export_records(records,self.result)
        self.assertEqual(self.result.read_text(encoding='utf8'),'PREVIOUS VALID OUTPUT')
    def test_config_valid(self):
        config=load_config(self.config())
        self.assertEqual(config.allowed_parameters,ALLOWED)
        self.assertTrue(config.skip_invalid)
        self.assertTrue(config.input_path.is_absolute())
    def test_config_missing(self):
        with self.assertRaises(ConfigurationError):load_config(self.root/'missing.yaml')
    def test_config_invalid_yaml(self):
        p=self.config();p.write_text('input: [a, b\n',encoding='utf8')
        with self.assertRaises(ConfigurationError) as cm:load_config(p)
        self.assertIsNotNone(cm.exception.__cause__)
    def test_config_missing_input(self):
        p=self.config();data=yaml.safe_load(p.read_text(encoding='utf8'));data.pop('input')
        p.write_text(yaml.safe_dump(data),encoding='utf8')
        with self.assertRaises(ConfigurationError):load_config(p)
    def test_config_bad_allowed(self):
        p=self.config();data=yaml.safe_load(p.read_text(encoding='utf8'))
        data['processing']['allowed_parameters']=[]
        p.write_text(yaml.safe_dump(data),encoding='utf8')
        with self.assertRaises(ConfigurationError):load_config(p)
    def test_config_bad_skip_type(self):
        p=self.config();data=yaml.safe_load(p.read_text(encoding='utf8'))
        data['processing']['skip_invalid']='false'
        p.write_text(yaml.safe_dump(data),encoding='utf8')
        with self.assertRaises(ConfigurationError):load_config(p)
    def test_config_nonexistent_csv(self):
        p=self.config();self.csv.unlink()
        with self.assertRaises(ConfigurationError):load_config(p)
    def test_config_bad_extension(self):
        p=self.config();data=yaml.safe_load(p.read_text(encoding='utf8'))
        data['output']['path']='data.txt';p.write_text(yaml.safe_dump(data),encoding='utf8')
        with self.assertRaises(ConfigurationError):load_config(p)
    def test_config_bad_level(self):
        p=self.config();data=yaml.safe_load(p.read_text(encoding='utf8'))
        data['logging']['level']='DEBUGGG';p.write_text(yaml.safe_dump(data),encoding='utf8')
        with self.assertRaises(ConfigurationError):load_config(p)
    def test_config_prevent_overwrite_source(self):
        p=self.config();data=yaml.safe_load(p.read_text(encoding='utf8'))
        data['output']['path']='data.csv';p.write_text(yaml.safe_dump(data),encoding='utf8')
        with self.assertRaises(ConfigurationError):load_config(p)
    def test_pipeline_sample(self):
        self.csv_rows([VALID,('2','Bad','R','temperature','bad','2026-11-20')])
        config=load_config(self.config());self.csv_rows([VALID,('2','Bad','R','temperature','bad','2026-11-20')])
        stats=run_pipeline(config,self.logger)
        self.assertEqual((stats.total,stats.valid,stats.invalid,stats.exported),(2,1,1,1))
        self.assertEqual(len(json.loads(self.result.read_text(encoding='utf8'))),1)
    def test_logger_file(self):
        logger=configure_logging('INFO',self.log)
        logger.info('test message')
        for handler in logger.handlers:handler.flush()
        self.assertIn('test message',self.log.read_text(encoding='utf8'))
        # закриваємо handlers щоб не утримувати файли у Windows
        for handler in logger.handlers[:]:handler.close();logger.removeHandler(handler)
    def test_context_manager_success(self):
        with logged_operation('Demo',self.logger):value=10
        self.assertEqual(value,10)
    def test_context_manager_error(self):
        with self.assertRaises(ZeroDivisionError):
            with logged_operation('Bad',self.logger):1/0
    def test_generate_and_count(self):
        generate_csv(self.csv,100,invalid_count=2)
        self.assertEqual(eager_count(self.csv),102)
        self.assertEqual(streaming_count(self.csv),102)
    def test_benchmark_small(self):
        rows=run_benchmark(self.root,(50,100))
        self.assertEqual([r.records for r in rows],[50,100])
        self.assertTrue(all(r.eager_peak_mb>r.lazy_peak_mb for r in rows))

if __name__=='__main__':unittest.main()
