import os
import time
import redis
import json
import random

# Connect to Redis
redis_addr = os.getenv("REDIS_ADDR", "localhost:6379")
host, port = redis_addr.split(":")
r = redis.Redis(host=host, port=int(port), db=0)

print(f"Worker started, connecting to Redis at {redis_addr}")

def process_order(order_id):
    print(f"Processing order: {order_id}")
    
    # Simulate processing time (payment check, inventory, etc.)
    # Random delay between 0.5s and 2s
    time.sleep(random.uniform(0.5, 2.0))
    
    # Simulate success/failure
    # 90% success rate
    if random.random() < 0.9:
        status = "COMPLETED"
    else:
        status = "FAILED_PAYMENT"
        
    r.hset(f"order:{order_id}", "status", status)
    print(f"Order {order_id} status updated to {status}")

def main():
    while True:
        # Blocking pop from queue
        # Returns (queue_name, data)
        item = r.blpop("order_queue", timeout=0)
        if item:
            order_id = item[1].decode("utf-8")
            try:
                process_order(order_id)
            except Exception as e:
                print(f"Error processing order {order_id}: {e}")

if __name__ == "__main__":
    main()
