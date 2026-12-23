from services.sector7_interface import Sector7Interface
import pytest


def full_catalog():
    return [{"id": item["id"], "stock": 10} for item in Sector7Interface.REWARDS]


def test_sector7_returns_only_approved_reward():
    result = Sector7Interface().select_reward(full_catalog())
    assert result["reward"] in {item["reward"] for item in Sector7Interface.REWARDS}


def test_sector7_requires_exact_six_reward_catalog():
    with pytest.raises(ValueError):
        Sector7Interface().select_reward(full_catalog()[:-1])


def test_sector7_pauses_if_any_reward_out_of_stock():
    catalog = full_catalog()
    catalog[-1]["stock"] = 0
    with pytest.raises(RuntimeError, match="all six"):
        Sector7Interface().select_reward(catalog)
