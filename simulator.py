import time
import random
import requests
from datetime import datetime, timezone
import json
import csv
import os

API_URL = "http://127.0.0.1:8000/v1/verify"
EVENTS_PER_SEC = 10
SLEEP_TIME = 1.0 / EVENTS_PER_SEC

USER_IDS = [f"usr_{i}" for i in range(1, 20)]

def generate_transaction():
    """Generates synthetic JSON transaction data with realistic and anomalous cases."""
    user_id = random.choice(USER_IDS)
    
    # Introduce random anomalies (~10% chance)
    anomaly_scenario = random.random()
    
    if anomaly_scenario < 0.05:
        # Amount Anomaly Exception
        amount = round(random.uniform(500, 5000), 2)
        lat = 40.7128 + random.uniform(-0.1, 0.1)
        lon = -74.0060 + random.uniform(-0.1, 0.1)
    elif anomaly_scenario < 0.10:
        # Geographic Anomaly Exception - jump to Europe/Asia randomly affecting distance check
        amount = round(random.uniform(5, 150), 2)
        lat = random.uniform(48.0, 55.0)  # EU latitude roughly
        lon = random.uniform(2.0, 15.0)   # EU longitude roughly
    else:
        # Normal transaction behavior
        amount = round(random.uniform(5, 150), 2)
        # Default roughly around New York
        lat = 40.7128 + random.uniform(-0.05, 0.05)
        lon = -74.0060 + random.uniform(-0.05, 0.05)

    return {
        "user_id": user_id,
        "amount": amount,
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "lat": lat,
        "lon": lon,
        "device_id": f"dev_{random.randint(100, 999)}"
    }

def run_simulator():
    print(f"Starting transaction simulator ({EVENTS_PER_SEC} events/sec)...")
    print(f"Sending POST requests to {API_URL}")
    print("Logging real-time results to fraud_trends.csv")
    print("-" * 75)
    
    file_exists = os.path.isfile("fraud_trends.csv")
    with open("fraud_trends.csv", mode='a', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['timestamp', 'user_id', 'amount', 'lat', 'lon', 'action', 'risk_score', 'reasons']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
            
        stats = {"APPROVE": 0, "FLAG": 0, "BLOCK": 0}
        try:
            while True:
                tx = generate_transaction()
                try:
                    response = requests.post(API_URL, json=tx, timeout=1.0)
                    if response.status_code == 200:
                        result = response.json()
                        action = result.get('action')
                        score = result.get('risk_score')
                        reasons = result.get('reasons')
                        stats[action] = stats.get(action, 0) + 1
                        
                        # Write to CSV
                        writer.writerow({
                            'timestamp': tx['timestamp'],
                            'user_id': tx['user_id'],
                            'amount': tx['amount'],
                            'lat': tx['lat'],
                            'lon': tx['lon'],
                            'action': action,
                            'risk_score': score,
                            'reasons': " | ".join(reasons) if reasons else ""
                        })
                        csvfile.flush() # Ensure it writes to disk immediately for real-time viewing
                        
                        if action != "APPROVE":
                            print(f"[{action}] User: {tx['user_id']} | Amount: ${tx['amount']} | Score: {score} | Reasons: {reasons}")
                        else:
                            print(f"[{action}] User: {tx['user_id']} | Amount: ${tx['amount']:<6} | Score: {score}")

                    else:
                        print(f"API Error: {response.status_code} - {response.text}")
                        
                except requests.exceptions.ConnectionError:
                    print("Connection refused. Make sure uvicorn is running: uvicorn app.main:app --reload")
                    time.sleep(2)
                except Exception as e:
                    print(f"Error: {e}")
                    
                time.sleep(SLEEP_TIME)
        except KeyboardInterrupt:
            print("\n\nSimulator stopped by user.")
            print("Test Run Final Stats:")
            print(json.dumps(stats, indent=2))

if __name__ == "__main__":
    run_simulator()
