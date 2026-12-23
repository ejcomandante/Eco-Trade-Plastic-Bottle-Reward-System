import random
class Sector7Mock:
    REWARDS = ["Pencil", "Black Ballpen", "Eraser", "Sharpener", "Correction Tape", "Glue"]
    def select_demo_reward(self):
        # Equal probability demo selection; final rule must be supplied by Sector 7.
        return {"reward": random.choice(self.REWARDS), "demo": True}
