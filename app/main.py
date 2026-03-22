from fastapi import FastAPI, HTTPException
import uuid
import logging

from .models import TransactionRequest, VerificationResponse
from .redis_client import RedisManager
from .rule_engine import RuleEngine
from .ml_engine import MLEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Real-Time Micro-Transaction Fraud Detector",
    description="API for detecting anomalous and fraudulent micro-transactions using Velocity, Geospatial, and ML anomaly rules.",
    version="1.0.0"
)

# Initialize engines and clients
redis_manager = RedisManager()
rule_engine = RuleEngine(redis_manager)
ml_engine = MLEngine()

@app.post("/v1/verify", response_model=VerificationResponse)
async def verify_transaction(tx: TransactionRequest):
    transaction_id = str(uuid.uuid4())
    reasons = []
    action = "APPROVE"
    risk_score = 0.0

    # 1. Fetch user transaction history (sub-10ms lookup via Redis)
    history = redis_manager.get_user_transactions(tx.user_id)

    # 2. Evaluate Rule Engine Checks
    is_velocity_violation = rule_engine.evaluate_velocity(tx, history)
    is_geospatial_violation = rule_engine.evaluate_geospatial(tx, history)

    if is_velocity_violation:
        reasons.append("Velocity check failed: >3 transactions in 1 minute")
        risk_score += 0.4  # Weight penalty
    
    if is_geospatial_violation:
        reasons.append("Geospatial check failed: >500km travel in 1 hour")
        risk_score += 0.5  # Weight penalty
        
    # 3. Evaluate ML Engine Checks (Isolation Forest)
    is_anomaly, ml_risk_score = ml_engine.predict_anomaly(tx.amount)
    if is_anomaly:
        reasons.append(f"ML Anomaly detected (Amount: ${tx.amount})")
    
    # Add ML risk score normalized contribution
    risk_score += ml_risk_score * 0.4

    # Cap risk score at maximum 1.0
    risk_score = min(risk_score, 1.0)

    # 4. Final Decision Logic
    if risk_score >= 0.8 or is_geospatial_violation:
        action = "BLOCK"
    elif risk_score >= 0.4 or is_velocity_violation or is_anomaly:
        action = "FLAG"

    # 5. Save the transaction so future requests can query it
    redis_manager.add_transaction(tx.user_id, tx.model_dump())

    return VerificationResponse(
        transaction_id=transaction_id,
        risk_score=round(risk_score, 2),
        action=action,
        reasons=reasons
    )

@app.get("/health")
def health_check():
    """Health check endpoint to ensure dependencies are alive."""
    return {
        "status": "up",
        "redis_connected": redis_manager.is_connected,
        "ml_model_trained": ml_engine.is_trained
    }
