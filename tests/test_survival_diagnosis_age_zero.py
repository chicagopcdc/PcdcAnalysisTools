from types import SimpleNamespace
from unittest.mock import MagicMock

import flask
import pytest

from PcdcAnalysisTools import auth
from PcdcAnalysisTools.blueprint import create_blueprint
from PcdcAnalysisTools.utils import guppy

HEADERS = {"Authorization": "bearer token"}
BODY = {"efsFlag": False, "filterSets": [{"id": 1, "name": "cohort", "filters": {}}]}


@pytest.fixture()
def survival_client(monkeypatch):
    monkeypatch.setattr(auth, "get_current_user", lambda: SimpleNamespace(id=1))
    app = flask.Flask(__name__)
    app.testing = True
    app.mock_data = False
    app.auth = MagicMock()
    app.config.update(
        {
            "GUPPY_API": "http://guppy",
            "SURVIVAL": {
                "consortium": ["INRG"],
                "excluded_variables": [],
                "result": {"risktable": True, "survival": True},
            },
        }
    )
    app.register_blueprint(create_blueprint("tools"), url_prefix="/tools")
    return app.test_client()


def subject(lkss, age_at_lkss, age_at_diagnosis):
    return {
        "consortium": "INRG",
        "survival_characteristics": [{"lkss": lkss, "age_at_lkss": age_at_lkss}],
        "timings": [
            {
                "disease_phase": "Initial Diagnosis",
                "age_at_disease_phase": age_at_diagnosis,
            }
        ],
    }


def test_survival_includes_subject_diagnosed_at_birth(survival_client, monkeypatch):
    monkeypatch.setattr(
        guppy,
        "downloadDataFromGuppy",
        lambda **kwargs: [
            subject("Dead", 365.25, 0),
            subject("Alive", 830.5, 100),
            subject("Dead", 1471, 10),
        ],
    )

    response = survival_client.post("/tools/survival", json=BODY, headers=HEADERS)

    assert response.status_code == 200
    result = response.json["1"]
    assert result["count"] == {"fitted": 3, "total": 3}
    # one death out of the three subjects at one year, then the last one at four years
    assert result["survival"] == [
        {"time": 0.0, "prob": 1.0},
        {"time": 1.0, "prob": pytest.approx(2 / 3)},
        {"time": 2.0, "prob": pytest.approx(2 / 3)},
        {"time": 4.0, "prob": 0.0},
    ]
