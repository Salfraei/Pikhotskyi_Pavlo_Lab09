"""Порівняння двох моделей розширення поведінки."""
import unittest
from student_manager.lab04.design_experiments import (
    ComposedProcessor, LowercaseFormatter, LowercaseProcessor, TrimParser,
)


class DesignTests(unittest.TestCase):
    def test_both_designs_same_result(self) -> None:
        inherited = LowercaseProcessor()
        composed = ComposedProcessor(TrimParser(), LowercaseFormatter())
        self.assertEqual(inherited.process('  EXPERIMENT  '), 'experiment')
        self.assertEqual(composed.process('  EXPERIMENT  '), 'experiment')

    def test_composition_can_replace_formatter(self) -> None:
        class UppercaseFormatter:
            def format(self, text: str) -> str:
                return text.upper()
        composed = ComposedProcessor(TrimParser(), UppercaseFormatter())
        self.assertEqual(composed.process('  Test  '), 'TEST')
