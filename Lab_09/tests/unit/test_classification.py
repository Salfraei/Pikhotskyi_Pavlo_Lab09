"""Перевірка кожної гілки класифікатора, включно з boundaries."""
import pytest
from student_manager.lab06.classifier import classify_level

@pytest.mark.parametrize("value,expected", [
    (100,"high"), (90,"high"), (89.99,"medium"), (60,"medium"),
    (59.99,"low"), (0,"low"), (-5,"low"),
])
def test_level_boundaries(value,expected):
    assert classify_level(value)==expected
