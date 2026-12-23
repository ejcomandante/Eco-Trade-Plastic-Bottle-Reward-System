class Sector4Mock:
    def simulate_accepted_bottle(self):
        return {"status": "confirmed", "event_id": "DEMO-EVENT"}

    def simulate_dispensing(self):
        return {"status": "simulated", "message": "Demo dispensing completed. No hardware was activated."}

    def print_demo_receipt(self, receipt):
        # Demonstration only: no physical thermal printer is connected.
        return {"status": "printed", "receipt_id": receipt["receipt_id"], "demo": True}
