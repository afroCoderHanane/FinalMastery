from locust import HttpUser, task, between
import random

class OnlineStoreUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def place_order(self):
        product_id = random.randint(1, 100)
        payload = {
            "product_id": str(product_id),
            "quantity": random.randint(1, 5),
            "user_id": "user_" + str(random.randint(1, 1000))
        }
        with self.client.post("/order", json=payload, catch_response=True) as response:
            if response.status_code == 200:
                order_id = response.json().get("order_id")
                # Optionally check status immediately, but better to do it as a separate task
                # self.order_ids.append(order_id) # If we wanted to track state
            else:
                response.failure(f"Failed to place order: {response.status_code}")

    @task(1)
    def check_order(self):
        # In a real test we'd check specific IDs, but for load gen we can just hit a random endpoint
        # or a known existing one if we tracked it.
        # For simplicity, we'll just hit a dummy ID to test the 404 path or a successful one if we had it.
        # Let's just simulate the "read" load.
        order_id = "dummy_id" 
        self.client.get(f"/order/{order_id}")
