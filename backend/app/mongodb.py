import os
import logging
from typing import Dict, List, Optional
from datetime import datetime, timezone
import motor.motor_asyncio
from pymongo import MongoClient

logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGODB_URL") or os.getenv("MONGO_URI") or ""
DB_NAME = os.getenv("MONGO_DB_NAME", "price_tracker_db")

class MongoDBManager:
    def __init__(self):
        self.uri = MONGO_URI
        self.client = None
        self.db = None
        self.is_connected = False

        if self.uri:
            try:
                self.client = motor.motor_asyncio.AsyncIOMotorClient(self.uri)
                self.db = self.client[DB_NAME]
                self.is_connected = True
                logger.info(f"MongoDB Motor Client connected to database '{DB_NAME}'")
            except Exception as e:
                logger.error(f"Failed to initialize MongoDB connection: {e}")

    async def save_product(self, product_data: Dict) -> Optional[str]:
        if not self.is_connected or self.db is None:
            return None
        try:
            product_data["updated_at"] = datetime.now(timezone.utc).isoformat()
            res = await self.db.products.update_one(
                {"name": product_data["name"]},
                {"$set": product_data},
                upsert=True
            )
            return str(res.upserted_id) if res.upserted_id else "updated"
        except Exception as e:
            logger.error(f"MongoDB save_product error: {e}")
            return None

    async def get_all_products(self) -> List[Dict]:
        if not self.is_connected or self.db is None:
            return []
        try:
            cursor = self.db.products.find({"active": True})
            products = await cursor.to_list(length=100)
            for p in products:
                p["_id"] = str(p["_id"])
            return products
        except Exception as e:
            logger.error(f"MongoDB get_all_products error: {e}")
            return []

    async def record_price_observation(self, observation: Dict) -> bool:
        if not self.is_connected or self.db is None:
            return False
        try:
            observation["checked_at"] = datetime.now(timezone.utc).isoformat()
            await self.db.price_observations.insert_one(observation)
            return True
        except Exception as e:
            logger.error(f"MongoDB record_price_observation error: {e}")
            return False

mongo_manager = MongoDBManager()
