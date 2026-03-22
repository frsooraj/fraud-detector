from datetime import datetime, timezone
from haversine import haversine, Unit
from .models import TransactionRequest
import logging

logger = logging.getLogger(__name__)

class RuleEngine:
    def __init__(self, redis_manager):
        self.redis_manager = redis_manager

    def evaluate_velocity(self, tx: TransactionRequest, history: list) -> bool:
        """
        Velocity Check: Returns True if there are more than 3 transactions 
        in the last 1 minute (60 seconds) prior to the current transaction.
        """
        if not history:
            return False

        current_time = tx.timestamp
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)

        count = 0
        for old_tx in history:
            old_time_str = old_tx.get('timestamp')
            
            # Safely parse the timestamp whether it's an ISO string or object
            if isinstance(old_time_str, str):
                try:
                    old_time = datetime.fromisoformat(old_time_str.replace("Z", "+00:00"))
                except ValueError:
                    logger.warning(f"Failed to parse timestamp: {old_time_str}")
                    continue
            else:
                old_time = old_time_str
                
            if old_time.tzinfo is None:
                old_time = old_time.replace(tzinfo=timezone.utc)

            time_diff_seconds = (current_time - old_time).total_seconds()
            
            # Check if within the last 60 seconds
            if 0 <= time_diff_seconds <= 60:
                count += 1
                if count >= 3:
                    return True  # Rule violated
                    
        return False

    def evaluate_geospatial(self, tx: TransactionRequest, history: list) -> bool:
        """
        Geospatial Impossible Travel Check: Returns True if the current 
        transaction is >500km from the last transaction within 1 hour.
        """
        if not history:
            return False

        # History is ordered latest first (LPUSHed)
        last_tx = history[0]
        
        old_time_str = last_tx.get('timestamp')
        if isinstance(old_time_str, str):
            try:
                old_time = datetime.fromisoformat(old_time_str.replace("Z", "+00:00"))
            except ValueError:
                return False
        else:
            old_time = old_time_str

        current_time = tx.timestamp
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)
        if old_time.tzinfo is None:
            old_time = old_time.replace(tzinfo=timezone.utc)

        time_diff_seconds = (current_time - old_time).total_seconds()

        # Check if within 1 hour (3600 seconds)
        if 0 <= time_diff_seconds <= 3600:
            old_lat = last_tx.get('lat')
            old_lon = last_tx.get('lon')
            if old_lat is None or old_lon is None:
                return False
                
            distance_km = haversine((tx.lat, tx.lon), (old_lat, old_lon), unit=Unit.KILOMETERS)
            if distance_km > 500:
                return True  # Rule violated
                
        return False
