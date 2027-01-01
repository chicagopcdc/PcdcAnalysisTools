from unittest.mock import MagicMock

import flask
import pytest

from PcdcAnalysisTools.blueprint import create_blueprint
from PcdcAnalysisTools.utils import guppy

HEADERS = {"Authorization": "bearer token"}


@pytest.fixture()
def counts_client():
    app = flask.Flask(__name__)
    app.testing = True
    app.mock_data = False
    app.auth = MagicMock()
    app.config.update({"GUPPY_API": "http://guppy", "cache": {}})
    app.register_blueprint(create_blueprint("tools"), url_prefix="/tools")
    return app.test_client()


def test_counts_with_molecular_analysis_without_result(counts_client, monkeypatch):
    """molecular_abnormality_result is optional and can be missing"""
    subjects = [
        {
            "consortium": "INRG",
            "molecular_analysis": [{}, {"molecular_abnormality_result": "Present"}],
        },
        {"consortium": "INRG", "molecular_analysis": [{}]},
    ]
    monkeypatch.setattr(guppy, "downloadDataFromGuppy", lambda **kwargs: subjects)

    response = counts_client.post(
        "/tools/counts", json={"consortiumList": ["INRG"]}, headers=HEADERS
    )

    assert response.status_code == 200
    assert response.json == [
        {"consortium": "total", "molecular_analysis": 1, "study": 0, "subject": 2},
        {"consortium": "INRG", "molecular_analysis": 1, "study": 0, "subject": 2},
        {"consortium": "missing", "molecular_analysis": 0, "study": 0, "subject": 0},
    ]
