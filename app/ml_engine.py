import numpy as np
from sklearn.ensemble import IsolationForest
import logging

logger = logging.getLogger(__name__)

class MLEngine:
    def __init__(self):
        # We configure the Isolation Forest to flag approx top 1% as anomalies
        self.model = IsolationForest(contamination=0.01, random_state=42)
        self.is_trained = False
        self._train_dummy_model()

    def _train_dummy_model(self):
        """
        Trains the model with synthetic dummy data representing normal transactions
        so that extreme outliers can be caught without needing the real dataset during initial testing.
        For production, you would load a pre-trained model (.pkl) trained
        on the Kaggle Credit Card Fraud dataset.
        """
        logger.info("Training dummy Isolation Forest model on synthetic baseline data...")
        # Features: [amount]
        # In a real system, features would include: [amount, time_diff, distance, category_encoded, etc.]
        np.random.seed(42)
        
        # Generate "normal" transaction distributions: amounts clustered around $50
        normal_data = np.random.normal(loc=[50.0], scale=[20.0], size=(1000, 1))
        normal_data = np.abs(normal_data)  # Ensure positive amounts
        
        self.model.fit(normal_data)
        self.is_trained = True
        logger.info("ML Engine Model trained successfully.")

    def predict_anomaly(self, amount: float) -> tuple[bool, float]:
        """
        Returns (is_anomaly, risk_score)
        A risk score closer to 1.0 means highly anomalous.
        """
        if not self.is_trained:
            logger.warning("Model not trained properly. Returning safe prediction.")
            return False, 0.0

        features = np.array([[amount]])
        
        # predict returns 1 for inliers, -1 for outliers
        prediction = self.model.predict(features)[0]
        
        # decision_function returns lower values (often negative) for anomalies, 
        # higher positive values for normal points.
        score = self.model.decision_function(features)[0]
        
        # Rough heuristic to map decision score (-0.5 to 0.5 typically) to a 0.0 - 1.0 risk score
        risk_score = 1.0 / (1.0 + np.exp(score * 5))
        
        is_anomaly = (prediction == -1)
        
        # Format the risk score correctly as float (preventing numpy types from crashing JSON serialization)
        return bool(is_anomaly), float(risk_score)
