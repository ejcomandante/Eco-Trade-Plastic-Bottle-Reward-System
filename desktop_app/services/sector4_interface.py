"""Contract placeholder for Sector 4 embedded hardware communication."""
class Sector4Interface:
    def simulate_accepted_bottle(self):
        raise NotImplementedError

    def simulate_dispensing(self):
        raise NotImplementedError

    def print_demo_receipt(self, receipt):
        """Production adapter should send a print job to the thermal printer."""
        raise NotImplementedError
