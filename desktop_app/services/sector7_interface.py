"""Sector 7 uniform reward-selection adapter.

The Sector 7 archive's weighted Prize selection is intentionally replaced by
a uniform draw over the instructor-approved six-item catalog. Inventory and
point rules come from Sector 6; this module does not touch points or hardware.
"""
from __future__ import annotations
import secrets


class Sector7Interface:
    REWARDS = (
        {"id": "pencil", "reward": "Pencil"},
        {"id": "black_ballpen", "reward": "Black Ballpen"},
        {"id": "eraser", "reward": "Eraser"},
        {"id": "sharpener", "reward": "Sharpener"},
        {"id": "correction_tape", "reward": "Correction Tape"},
        {"id": "glue", "reward": "Glue"},
    )

    def select_reward(self, catalog):
        """Uniformly select one of six only when Sector 6 confirms all are stocked."""
        by_id = {item.get("id"): item for item in catalog}
        if set(by_id) != {item["id"] for item in self.REWARDS}:
            raise ValueError("Sector 6 catalog does not contain exactly the six approved rewards.")
        if any(int(by_id[item["id"]].get("stock", 0)) < 1 for item in self.REWARDS):
            raise RuntimeError("Reward draw paused: all six approved rewards must be in stock.")
        selected = secrets.choice(self.REWARDS)
        return {"reward": selected["reward"], "reward_id": selected["id"], "demo": False}
