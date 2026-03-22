import json
import redis
import logging

logger = logging.getLogger(__name__)

class RedisManager:
    def __init__(self, host='localhost', port=6379, db=0):
        self.host = host
        self.port = port
        self.db = db
        self.client = redis.Redis(host=self.host, port=self.port, db=self.db, decode_responses=True)
        self.is_connected = False
        self._mock_store = {}
        self._check_connection()

    def _check_connection(self):
        try:
            self.client.ping()
            self.is_connected = True
            logger.info("Connected to Redis successfully.")
        except redis.ConnectionError:
            self.is_connected = False
            logger.warning("Could not connect to Redis. Falling back to in-memory mock store.")

    def get_user_transactions(self, user_id: str) -> list:
        """Fetch recent transaction history for a user for velocity and spatial checks."""
        key = f"history:{user_id}"
        if not self.is_connected:
            return self._mock_store.get(key, [])

        try:
            txs = self.client.lrange(key, 0, -1)
            return [json.loads(tx) for tx in txs] if txs else []
        except Exception as e:
            logger.error(f"Redis get error: {e}")
            return []

    def add_transaction(self, user_id: str, transaction_data: dict, ttl_seconds: int = 3600):
        """
        Store the transaction for the user, keeping only the most recent ones.
        Transactions expire after `ttl_seconds` (default 1 hour).
        """
        key = f"history:{user_id}"
        # Ensure timestamp is string for JSON serialization
        if hasattr(transaction_data.get('timestamp'), 'isoformat'):
             transaction_data['timestamp'] = transaction_data['timestamp'].isoformat()
             
        val = json.dumps(transaction_data)

        if not self.is_connected:
            if key not in self._mock_store:
                self._mock_store[key] = []
            self._mock_store[key].insert(0, transaction_data)
            self._mock_store[key] = self._mock_store[key][:50]
            return

        try:
            # LPUSH and trim to keep only latest 50 items
            pipeline = self.client.pipeline()
            pipeline.lpush(key, val)
            pipeline.ltrim(key, 0, 49)
            pipeline.expire(key, ttl_seconds)
            pipeline.execute()
        except Exception as e:
            logger.error(f"Redis add error: {e}")
