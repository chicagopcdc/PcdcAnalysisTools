from unittest.mock import MagicMock

import flask
import pytest

from PcdcAnalysisTools import auth
from PcdcAnalysisTools.blueprint import create_blueprint
from PcdcAnalysisTools.utils import guppy

HEADERS = {"Authorization": "bearer token"}
USER_FILTER = {"AND": [{"IN": {"sex": ["Male"]}}]}


def subject(number, lkss, age_at_lkss):
    return {
        "subject_submitter_id": "subject_{}".format(number),
        "survival_characteristics": [{"lkss": lkss, "age_at_lkss": age_at_lkss}],
    }


SELECTED = [subject(i, "Alive", 100) for i in range(6)]
SELECTED += [subject(i, "Dead", 200) for i in range(6, 12)]
OTHERS = [subject(i, "Alive", 400) for i in range(12, 22)]


def fake_guppy(fields, filters, **kwargs):
    if fields == ["consortium"]:
        return [{"consortium": "INRG"}]
    return SELECTED if filters == USER_FILTER else SELECTED + OTHERS


@pytest.fixture()
def table_one_client(monkeypatch):
    monkeypatch.setattr(guppy, "downloadDataFromGuppy", fake_guppy)
    monkeypatch.setattr(auth, "get_current_user", MagicMock())
    app = flask.Flask(__name__)
    app.testing = True
    app.mock_data = False
    app.auth = MagicMock()
    app.config.update(
        {
            "GUPPY_API": "http://guppy",
            "TABLE_ONE": {"consortium": ["INRG"], "excluded_variables": []},
        }
    )
    app.register_blueprint(create_blueprint("tools"), url_prefix="/tools")
    return app.test_client()


def test_table_one_with_two_covariates_from_the_same_node(table_one_client):
    body = {
        "filterSets": [{"id": 1, "name": "male", "filter": USER_FILTER}],
        "covariates": {
            "Last Known Survival Status": {
                "type": "categorical",
                "label": "survival_characteristics.lkss",
                "selectedKeys": ["Alive"],
            },
            "Age at LKSS": {
                "type": "continuous",
                "label": "survival_characteristics.age_at_lkss",
            },
        },
    }

    response = table_one_client.post("/tools/tableone", json=body, headers=HEADERS)

    assert response.status_code == 200
    variables = {v["name"]: v for v in response.json["variables"]}
    assert variables["Last Known Survival Status"]["keys"] == [
        {
            "name": "Alive",
            "data": {
                "trueCount": 6,
                "truePercent": "50.0%",
                "everythingElseCount": 10,
                "everythingElsePercent": "100.0%",
            },
        }
    ]
    assert variables["Age at LKSS"]["mean"] == {
        "trueMean": "150.0",
        "everythingElseMean": "400.0",
    }
