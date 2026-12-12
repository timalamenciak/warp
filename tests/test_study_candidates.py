from copy import deepcopy
import pytest
from report_study_candidates import candidates


def test_signals_do_not_merge_or_override_decisions():
    data = {"studies": [{"id": "study:a", "dataset_dois": ["https://doi.org/10.1234/TEST"], "place": "wplace:a"}, {"id": "study:b", "dataset_dois": ["10.1234/test"], "place": "wplace:a"}]}
    before = deepcopy(data)
    rows = candidates([data])
    assert rows[0]["priority"] == "strong"
    assert rows[0]["signals"][0]["signal"] == "shared_dataset_doi"
    assert data == before
    data["study_links"] = [{"study": "study:a", "other_study": "study:b", "relation": "different_study"}]
    assert candidates([data]) == []


def test_weak_and_overlap_signals_and_conflicts():
    a = {"id": "study:a", "place": "wplace:a", "study_period": {"start": "2020", "end": "2021"}}
    b = {"id": "study:b", "place": "wplace:a", "study_period": {"start": "2022", "end": "2023"}}
    assert candidates([{"studies": [a, b]}])[0]["priority"] == "weak"
    b["study_period"]["start"] = "2021"
    assert candidates([{"studies": [a, b]}])[0]["priority"] == "strong"
    b["id"] = a["id"]
    with pytest.raises(ValueError, match="different objects"):
        candidates([{"studies": [a, b]}])
