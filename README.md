# Real-Time Micro-Transaction Fraud Detection System

A high-performance backend system designed for real-time evaluation of micro-transactions to detect anomalies and fraudulent activities using a hybrid approach of Rule-Based checking and Machine Learning.

## Architecture & System Design

This project achieves sub-10ms logic execution (excluding network latency) by utilizing in-memory state management, streamlined rule evaluations, and an isolated machine learning inference engine.

- **FastAPI Layer**: Exposes `/v1/verify` endpoint. Orchestrates validation, delegates checks to engines, aggregates risk scores, and standardizes the response.
- **State Management (Redis)**: Stores the user's latest transaction sequence. Redis `LPUSH` and `LTRIM` guarantee that only the recent history needed for evaluation is kept in hot storage, enabling sub-millisecond retrieval.
- **Rule Engine**: 
  - **Velocity Check**: Flags >3 transactions in the last 1 minute based on Redis history.
  - **Geospatial Impossible Travel**: Leverages Haversine distance. Flags if the current transaction is >500km away from the last known location within 1 hour.
- **ML Engine**: Uses `Scikit-Learn`'s Isolation Forest model. For demonstration, a baseline model is generated in-memory to catch structural anomalies (e.g., extremely high amounts compared to norm). In production, this can seamlessly load a serialized model (`.joblib` or `.pkl`) pre-trained on the Kaggle Credit Card Fraud dataset.
- **Simulator**: Generates chaotic synthetic transaction data with injected anomalies (velocity bursts, extreme distances, high amounts) passing 10 events/sec to the API to simulate load.

## Project Structure

```text
fraud_detector/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI Entrypoint & API Layer
│   ├── models.py          # Pydantic Schemas (Input/Output)
│   ├── ml_engine.py       # Scikit-Learn Isolation Forest wrapper
│   ├── redis_client.py    # Redis state management & fallback logic
│   └── rule_engine.py     # Velocity & Spatial rule definitions
├── simulator.py           # Synthetic Test Data Generator (10 events/sec)
├── requirements.txt       # Dependencies
└── README.md              # Documentation
```

## Setup Instructions

1. **Install Prerequisites**:
   Ensure you have Python 3.9+ and Redis installed locally (or running via Docker).
   ```bash
   # Navigate to the fraud_detector directory
   cd fraud_detector
   pip install -r requirements.txt
   ```

2. **Start the API Server**:
   Run the FastAPI application via uvicorn. Note: if Redis is not running locally, the application gracefully degrades to using an in-memory dictionary mock.
   ```bash
   uvicorn app.main:app --reload
   ```

3. **Run the Simulator**:
   In a separate terminal, execute the simulator. It will rapidly fire 10 POST requests per second with random variations:
   ```bash
   python simulator.py
   ```
   You will see output in the terminal detailing whether transactions were `APPROVE`, `FLAG`, or `BLOCK`ed based on the combined risk scores and engine violations.

## Risk Scoring System
- **Risk Score Base**: `0.0`
- **Velocity Violation**: `+0.4`
- **Geospatial Violation**: `+0.5` (Also directly triggers `BLOCK` state)
- **ML Anomaly**: Up to `+0.4` (Based on Isolation Forest anomaly score mapping)
- **Decision Matrix**:
  - Score `>= 0.8` or Spatial Violation -> `BLOCK`
  - Score `>= 0.4` or Velocity/ML Violation -> `FLAG`
  - Otherwise -> `APPROVE`
