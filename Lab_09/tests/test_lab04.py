"""Набір незалежних unit tests для лабораторної №4."""
import unittest
from dataclasses import FrozenInstanceError
from datetime import date
from student_manager.lab04.analytics import BasicAnalysisStrategy, RangeAnalysisStrategy
from student_manager.lab04.dto import experiment_from_payload
from student_manager.lab04.exporters import CsvExporter
from student_manager.lab04.models import Experiment, ExperimentSeries, Measurement, Researcher
from student_manager.lab04.protocols import Exporter
from student_manager.lab04.repositories import InMemoryRepository
from student_manager.lab04.services import ExperimentService
from student_manager.lab04.value_objects import MeasurementValue, ResultRange

class FakeNotifier:
    def __init__(self): self.messages: list[str] = []
    def send(self, text: str) -> None: self.messages.append(text)

class Lab04Tests(unittest.TestCase):
    def setUp(self):
        self.r = Researcher(1, 'Дослідник')
        self.e = Experiment(10, 'Тест', self.r)
        self.m = Measurement(10, 'pH', MeasurementValue(7.2, 'pH'), date(2026, 11, 11))
        self.e.add_measurement(self.m)

    def test_value_object_frozen(self):
        with self.assertRaises(FrozenInstanceError): self.m.value.amount = 1.0
    def test_value_must_be_finite(self):
        with self.assertRaises(ValueError): MeasurementValue(float('nan'), 'V')
    def test_unit_required(self):
        with self.assertRaises(ValueError): MeasurementValue(2.1, '')
    def test_range_bounds(self):
        with self.assertRaises(ValueError): ResultRange(10, 5)
    def test_range_contains(self): self.assertTrue(7.2 in ResultRange(7.0, 7.5))
    def test_range_excludes(self): self.assertFalse(8.2 in ResultRange(7.0, 7.5))
    def test_researcher_validation(self):
        with self.assertRaises(ValueError): Researcher(0, 'none')
    def test_measurement_validation(self):
        with self.assertRaises(ValueError): Measurement(0, 'x', self.m.value, date.today())
    def test_exp_validation(self):
        with self.assertRaises(ValueError): Experiment(-1, 'x', self.r)
    def test_add_other_exp(self):
        with self.assertRaises(ValueError): self.e.add_measurement(Measurement(3,'x',self.m.value,date.today()))
    def test_rename_validation(self):
        with self.assertRaises(ValueError): self.e.rename('  ')
    def test_rename_success(self):
        self.e.rename(' new ');self.assertEqual(self.e.name,'new')
    def test_dunders(self):
        self.assertEqual(len(self.e),1); self.assertIn('pH', self.e); self.assertEqual(list(self.e),[self.m])
    def test_series_inherits(self):
        series=ExperimentSeries(11,'Test',self.r,'A1');self.assertIsInstance(series,Experiment)
    def test_series_str(self):
        self.assertIn('A1',str(ExperimentSeries(11,'Test',self.r,'A1')))
    def test_basic_statistics(self):
        result=BasicAnalysisStrategy().analyze(self.e)
        self.assertEqual((result.count,result.average,result.minimum,result.maximum),(1,7.2,7.2,7.2))
    def test_empty_statistics(self):
        result=BasicAnalysisStrategy().analyze(Experiment(11,'Empty',self.r))
        self.assertEqual(result.count,0);self.assertIsNone(result.average)
    def test_filtered_statistics(self):
        r=RangeAnalysisStrategy(ResultRange(8,10)).analyze(self.e)
        self.assertEqual(r.count,0)
    def test_repo_get_and_iter(self):
        repo: InMemoryRepository[Experiment] = InMemoryRepository()
        repo.add(self.e);self.assertIs(repo.get(10),self.e);self.assertEqual(list(repo),[self.e]);self.assertIn(10,repo)
    def test_repo_reject_duplicates(self):
        repo: InMemoryRepository[Experiment] = InMemoryRepository()
        repo.add(self.e)
        with self.assertRaises(ValueError):repo.add(self.e)
    def test_repo_remove(self):
        repo: InMemoryRepository[Experiment] = InMemoryRepository()
        repo.add(self.e);self.assertTrue(repo.remove(10));self.assertFalse(repo.remove(10))
    def test_payload(self):
        x=experiment_from_payload({'id':9,'name':'X','researcher_id':2,'researcher_name':'Y'})
        self.assertEqual(x.researcher.name,'Y')
    def test_exporter_protocol(self):self.assertIsInstance(CsvExporter(),Exporter)
    def test_export(self):
        csv=CsvExporter().export([BasicAnalysisStrategy().analyze(self.e)])
        self.assertIn('7.200',csv);self.assertIn('experiment_id',csv)
    def test_dependency_injection(self):
        repo: InMemoryRepository[Experiment] = InMemoryRepository()
        notifier=FakeNotifier()
        service=ExperimentService(repo,BasicAnalysisStrategy(),CsvExporter(),notifier)
        service.register(self.e)
        self.assertEqual(len(notifier.messages),1)
        self.assertEqual(service.by_researcher('ДОСЛІД'),[self.e])
        self.assertEqual(len(service.measurements_in_range(ResultRange(7,8))),1)
    def test_service_add_result(self):
        repo: InMemoryRepository[Experiment] = InMemoryRepository()
        service=ExperimentService(repo,BasicAnalysisStrategy(),CsvExporter(),FakeNotifier())
        service.register(self.e)
        service.add_result(10,self.m)
        self.assertEqual(len(self.e),2)
    def test_service_missing_exp(self):
        repo: InMemoryRepository[Experiment] = InMemoryRepository()
        service=ExperimentService(repo,BasicAnalysisStrategy(),CsvExporter(),FakeNotifier())
        with self.assertRaises(LookupError):service.add_result(999,self.m)
    def test_composition(self):
        self.assertEqual(self.e.researcher,self.r)
        self.assertEqual(next(iter(self.e)).value.unit,'pH')

if __name__ == '__main__': unittest.main()
