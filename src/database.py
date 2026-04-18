from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from typing import Optional, List, Dict, Any
from loguru import logger
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    from src.config import CONFIG
except ModuleNotFoundError:
    from config import CONFIG


class Database:
    _mock_data = {
        "customers": [],
        "products": [],
        "orders": []
    }
    _id_counter = {"customers": 0, "products": 0, "orders": 0}
    
    def __init__(self):
        self.client: Optional[MongoClient] = None
        self.db = None
        self._mock_mode = False
        self._connect()

    def _connect(self):
        try:
            mongo_config = CONFIG["mongodb"]
            connection_string = self._build_connection_string(mongo_config)
            
            if mongo_config["username"] and mongo_config["password"]:
                self.client = MongoClient(
                    connection_string,
                    serverSelectionTimeoutMS=5000
                )
            else:
                self.client = MongoClient(
                    host=mongo_config["host"],
                    port=mongo_config["port"],
                    serverSelectionTimeoutMS=5000
                )
            
            self.db = self.client[mongo_config["database"]]
            self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
            
        except Exception as e:
            logger.warning(f"MongoDB not available: {e}. Using mock mode.")
            self.client = None
            self.db = None
            self._mock_mode = True

    def _build_connection_string(self, config: Dict) -> str:
        if config["username"] and config["password"]:
            return f"mongodb://{config['username']}:{config['password']}@{config['host']}:{config['port']}"
        return f"mongodb://{config['host']}:{config['port']}"

    def insert_one(self, collection: str, document: Dict[str, Any]) -> str:
        if self._mock_mode:
            self._id_counter[collection] += 1
            doc_id = f"mock_{collection}_{self._id_counter[collection]}"
            document["_id"] = doc_id
            self._mock_data[collection].append(document)
            logger.info(f"Mock insert into {collection}: {doc_id}")
            return doc_id
        try:
            result = self.db[collection].insert_one(document)
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Insert error in {collection}: {e}")
            raise

    def insert_many(self, collection: str, documents: List[Dict[str, Any]]) -> List[str]:
        if self._mock_mode:
            inserted_ids = []
            for doc in documents:
                self._id_counter[collection] += 1
                doc_id = f"mock_{collection}_{self._id_counter[collection]}"
                doc["_id"] = doc_id
                self._mock_data[collection].append(doc)
                inserted_ids.append(doc_id)
            logger.info(f"Mock inserted {len(inserted_ids)} documents into {collection}")
            return inserted_ids
        try:
            batch_size = CONFIG["pipeline"]["batch_size"]
            inserted_ids = []
            
            for i in range(0, len(documents), batch_size):
                batch = documents[i:i + batch_size]
                result = self.db[collection].insert_many(batch)
                inserted_ids.extend([str(id) for id in result.inserted_ids])
                
            logger.info(f"Inserted {len(inserted_ids)} documents into {collection}")
            return inserted_ids
            
        except Exception as e:
            logger.error(f"Batch insert error in {collection}: {e}")
            raise

    def find(self, collection: str, query: Dict[str, Any] = None, 
             limit: int = 0, sort: List[tuple] = None) -> List[Dict]:
        if self._mock_mode:
            query = query or {}
            results = self._mock_data.get(collection, [])
            filtered = [doc for doc in results if all(doc.get(k) == v for k, v in query.items())]
            if sort:
                reverse = sort[0][1] == -1
                filtered = sorted(filtered, key=lambda x: x.get(sort[0][0], ""), reverse=reverse)
            return filtered[:limit] if limit else filtered
        try:
            query = query or {}
            cursor = self.db[collection].find(query)
            
            if sort:
                cursor = cursor.sort(sort)
            if limit:
                cursor = cursor.limit(limit)
                
            return list(cursor)
            
        except Exception as e:
            logger.error(f"Find error in {collection}: {e}")
            raise

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict]:
        if self._mock_mode:
            for doc in self._mock_data.get(collection, []):
                if all(doc.get(k) == v for k, v in query.items()):
                    return doc
            return None
        try:
            return self.db[collection].find_one(query)
        except Exception as e:
            logger.error(f"Find one error in {collection}: {e}")
            raise

    def update_one(self, collection: str, query: Dict[str, Any], 
                   update: Dict[str, Any], upsert: bool = False) -> int:
        if self._mock_mode:
            for doc in self._mock_data.get(collection, []):
                if all(doc.get(k) == v for k, v in query.items()):
                    doc.update(update)
                    return 1
            if upsert:
                self._id_counter[collection] += 1
                doc_id = f"mock_{collection}_{self._id_counter[collection]}"
                new_doc = {**query, **update, "_id": doc_id}
                self._mock_data[collection].append(new_doc)
                return 1
            return 0
        try:
            result = self.db[collection].update_one(query, {"$set": update}, upsert=upsert)
            return result.modified_count
        except Exception as e:
            logger.error(f"Update error in {collection}: {e}")
            raise

    def update_many(self, collection: str, query: Dict[str, Any], 
                    update: Dict[str, Any]) -> int:
        if self._mock_mode:
            count = 0
            for doc in self._mock_data.get(collection, []):
                if all(doc.get(k) == v for k, v in query.items()):
                    doc.update(update)
                    count += 1
            return count
        try:
            result = self.db[collection].update_many(query, {"$set": update})
            return result.modified_count
        except Exception as e:
            logger.error(f"Update many error in {collection}: {e}")
            raise

    def delete_one(self, collection: str, query: Dict[str, Any]) -> int:
        if self._mock_mode:
            for i, doc in enumerate(self._mock_data.get(collection, [])):
                if all(doc.get(k) == v for k, v in query.items()):
                    self._mock_data[collection].pop(i)
                    return 1
            return 0
        try:
            result = self.db[collection].delete_one(query)
            return result.deleted_count
        except Exception as e:
            logger.error(f"Delete error in {collection}: {e}")
            raise

    def create_indexes(self, collection: str, indexes: List[tuple]):
        if self._mock_mode:
            logger.info(f"Mock: Created indexes for {collection}")
            return
        try:
            for index in indexes:
                self.db[collection].create_index(index)
            logger.info(f"Created indexes for {collection}")
        except Exception as e:
            logger.error(f"Index creation error in {collection}: {e}")

    def aggregate(self, collection: str, pipeline: List[Dict]) -> List[Dict]:
        if self._mock_mode:
            logger.info(f"Mock: Aggregate on {collection}")
            return []
        try:
            return list(self.db[collection].aggregate(pipeline))
        except Exception as e:
            logger.error(f"Aggregation error in {collection}: {e}")
            raise

    def get_collection_stats(self, collection: str) -> Dict:
        if self._mock_mode:
            return {
                "count": len(self._mock_data.get(collection, [])),
                "storageSize": 0,
                "mock_mode": True
            }
        try:
            return self.db.command("collstats", collection)
        except Exception as e:
            logger.error(f"Stats error for {collection}: {e}")
            return {}

    def close(self):
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")


db = Database()