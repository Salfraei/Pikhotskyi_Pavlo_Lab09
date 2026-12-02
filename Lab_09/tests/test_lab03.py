"""Тести ЛР3 (unittest без сторонніх залежностей)."""
import csv
import tempfile
import unittest
from itertools import count, islice
from pathlib import Path
from student_manager.lab03.analytics import pairwise_differences, result_expression, summarize
from student_manager.lab03.batches import batched
from student_manager.lab03.benchmark import eager_process, first_eager, first_lazy, lazy_process
from student_manager.lab03.export import export_csv
from student_manager.lab03.filters import clean_rows, filter_records, validate_records
from student_manager.lab03.generate_data import generate_csv
from student_manager.lab03.iterators import ExperimentIdIterator, ExperimentIdRange
from student_manager.lab03.models import ValidationCounts
from student_manager.lab03.pipeline import build_pipeline
from student_manager.lab03.readers import parse_csv_rows, read_lines, read_many
from student_manager.lab03.transformations import normalize_records

SAMPLE = Path(__file__).resolve().parents[1] / 'data' / 'experiments_sample.csv'


class IteratorTests(unittest.TestCase):
    def test_iterator_protocol(self):
        it=ExperimentIdIterator(1,4)
        self.assertIs(iter(it),it)
        self.assertEqual(next(it),1)
        self.assertEqual(list(it),[2,3]);self.assertEqual(list(it),[])
        with self.assertRaises(StopIteration):next(it)

    def test_reusable_iterable(self):
        obj=ExperimentIdRange(1,4)
        self.assertEqual(list(obj),[1,2,3]);self.assertEqual(list(obj),[1,2,3])

    def test_infinite_limited(self):
        self.assertEqual(list(islice(count(2),4)),[2,3,4,5])


class PipelineTests(unittest.TestCase):
    def test_read_lines(self):
        self.assertTrue(next(read_lines(SAMPLE)).startswith('experiment_id,'))

    def test_parser(self):
        self.assertEqual(next(parse_csv_rows(['experiment_id,name,researcher,parameter,result,date\n','1,A,B,P,1,2026-10-01\n']))['name'],'A')

    def test_invalid_header(self):
        with self.assertRaises(ValueError):list(parse_csv_rows(['id,wrong\n','1,2\n']))

    def test_multi_file(self):
        self.assertEqual(len(list(read_many([SAMPLE,SAMPLE]))),42)

    def test_counts(self):
        stats=ValidationCounts()
        records=list(build_pipeline([SAMPLE],counts=stats))
        self.assertEqual((stats.total,stats.valid,stats.invalid,len(records)),(21,17,4,17))

    def test_filter_researcher_and_range(self):
        rows=list(build_pipeline([SAMPLE],researcher='іваненко олена',minimum=40,maximum=90))
        self.assertEqual([r.experiment_id for r in rows],[1,3,8,10,15,21])

    def test_filter_inclusive_bounds(self):
        self.assertEqual(len(list(build_pipeline([SAMPLE],minimum=42.5,maximum=42.5))),1)

    def test_invalid_filter_range(self):
        with self.assertRaises(ValueError):build_pipeline([SAMPLE],minimum=80,maximum=30)

    def test_empty_paths(self):
        with self.assertRaises(ValueError):build_pipeline([])

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):list(build_pipeline([Path('no_such_file.csv')]))

    def test_whitespace_normalization(self):
        raw=[dict(experiment_id='1',name='One   Two',researcher='Ana    B',parameter='  voltage  ',result='42.1',date='2026-10-01')]
        norm=list(normalize_records(validate_records(clean_rows(raw))))
        self.assertEqual((norm[0].name,norm[0].researcher,norm[0].parameter),('One Two','Ana B','VOLTAGE'))

    def test_filter_empty_stream(self):
        self.assertEqual(list(filter_records([],researcher='Anna')),[])

    def test_nan_and_infinity_invalid(self):
        rows=[dict(experiment_id=str(i),name='A',researcher='B',parameter='T',result=x,date='2026-01-01') for i,x in enumerate(['NaN','inf','-inf','0.2'],start=1)]
        self.assertEqual([r.experiment_id for r in validate_records(rows)],[4])

    def test_invalid_id_and_date(self):
        rows=[dict(experiment_id=idv,name='A',researcher='B',parameter='T',result='5',date=dt) for idv,dt in [('-1','2026-01-01'),('2','2026-20-01'),('3','2026-01-01')]]
        self.assertEqual([r.experiment_id for r in validate_records(rows)],[3])

    def test_empty_fields_invalid(self):
        rows=[dict(experiment_id='1',name='',researcher='B',parameter='T',result='5',date='2026-01-01')]
        self.assertEqual(list(validate_records(rows)),[])

    def test_summary(self):
        stats=summarize(build_pipeline([SAMPLE],minimum=40,maximum=90))
        self.assertGreater(stats.count,0)
        self.assertLessEqual(stats.maximum,90)
        self.assertGreaterEqual(stats.minimum,40)
        self.assertAlmostEqual(stats.average,stats.total/stats.count)
        self.assertEqual(sum(stats.by_researcher.values()),stats.count)

    def test_empty_summary(self):
        s=summarize([])
        self.assertEqual((s.count,s.average,s.minimum,s.maximum),(0,0.0,None,None))

    def test_pairwise(self):
        rows=list(islice(build_pipeline([SAMPLE]),3))
        diffs=list(pairwise_differences(rows))
        self.assertEqual(len(diffs),2)
        self.assertAlmostEqual(diffs[0][2],rows[1].result-rows[0].result)

    def test_single_pairwise(self):
        self.assertEqual(list(pairwise_differences(islice(build_pipeline([SAMPLE]),1))),[])

    def test_generator_expression(self):
        self.assertEqual(list(islice(result_expression(build_pipeline([SAMPLE])),2)),[42.5,78.3])

    def test_batched(self):
        self.assertEqual(list(batched(range(7),3)),[[0,1,2],[3,4,5],[6]])

    def test_batch_errors(self):
        with self.assertRaises(ValueError):list(batched(range(3),0))

    def test_file_export(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'out.csv'
            n=export_csv(build_pipeline([SAMPLE],researcher='Іваненко Олена'),p)
            with p.open(encoding='utf-8-sig',newline='') as h:rows=list(csv.DictReader(h))
            self.assertEqual(n,len(rows));self.assertEqual(int(rows[0]['experiment_id']),1)

    def test_new_generated_data(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'generated.csv';generate_csv(p,12400)
            s=ValidationCounts();out=summarize(build_pipeline([p],counts=s))
            self.assertEqual((s.total,s.invalid,out.count),(12400,1,12399))

    def test_generating_zero(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):generate_csv(Path(temp)/'x.csv',0)

    def test_eager_lazy_equivalent(self):
        a=eager_process(SAMPLE,40,90);b=lazy_process(SAMPLE,40,90)
        self.assertEqual(a.count,b.count);self.assertAlmostEqual(a.average,b.average)
        self.assertEqual((a.minimum,a.maximum),(b.minimum,b.maximum))

    def test_early_search(self):
        self.assertEqual(first_lazy(SAMPLE),first_eager(SAMPLE))

    def test_reader_only_on_consumption(self):
        obj=read_lines(Path('/bad/path/file.csv'))
        with self.assertRaises(FileNotFoundError):next(obj)

    def test_double_consumption(self):
        gen=build_pipeline([SAMPLE]);first=list(gen)
        self.assertEqual(list(gen),[]);self.assertGreater(len(first),1)


if __name__=='__main__':unittest.main()
