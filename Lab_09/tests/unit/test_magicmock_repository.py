"""MagicMock: перевірка контракту ізольованого repository dependency."""
from unittest.mock import MagicMock
import pytest
from student_manager.lab06.services import ExperimentService, Repository, TextReporter


def test_magicmock_repository_returns_records_and_tracks_calls(result_factory):
    """Сервіс використовує тільки метод all() репозиторію."""
    repository = MagicMock(spec=Repository)
    repository.all.return_value = [result_factory(1, 10.0), result_factory(2, 30.0)]

    service = ExperimentService(repository, TextReporter())
    summary = service.summarize()

    assert summary["count"] == 2
    assert summary["average"] == pytest.approx(20.0)
    repository.all.assert_called_once_with()
    repository.add.assert_not_called()
