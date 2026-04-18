import os
import json
from typing import Optional, List, Dict, Any
from loguru import logger
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    import firebase_admin
    from firebase_admin import credentials, firestore
    FIREBASE_AVAILABLE = True
except ImportError:
    FIREBASE_AVAILABLE = False


firebase_config = {
    "apiKey": "AIzaSyBXu_WIHRJ2l0HHJNLxcyzuNyq299KoLLc",
    "authDomain": "manaal-3c5ee.firebaseapp.com",
    "projectId": "manaal-3c5ee",
    "storageBucket": "manaal-3c5ee.firebasestorage.app",
    "messagingSenderId": "726134276091",
    "appId": "1:726134276091:web:5470fffe71c5ac3eeb555e",
    "measurementId": "G-SVBMEDL2HK"
}


class FirebaseDB:
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not FirebaseDB._initialized:
            self.client = None
            self._connect()
            FirebaseDB._initialized = True
    
    def _connect(self):
        if not FIREBASE_AVAILABLE:
            logger.error("Firebase Admin SDK not installed")
            return
        
        try:
            service_account_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "serviceAccountKey.json"
            )
            
            if os.path.exists(service_account_path):
                cred = credentials.Certificate(service_account_path)
                firebase_admin.initialize_app(cred)
                self.client = firestore.client()
                logger.info("Connected to Firebase Firestore")
            else:
                logger.warning("serviceAccountKey.json not found. Please download from Firebase Console.")
                logger.info("Go to: Project Settings > Service Accounts > Generate New Private Key")
                self.client = None
        except Exception as e:
            logger.error(f"Firebase connection failed: {e}")
            self.client = None
    
    def insert_one(self, collection: str, document: Dict[str, Any]) -> str:
        if not self.client:
            return "firebase_not_connected"
        
        try:
            doc_ref = self.client.collection(collection).document()
            doc_ref.set(document)
            logger.info(f"Inserted document into {collection}: {doc_ref.id}")
            return doc_ref.id
        except Exception as e:
            logger.error(f"Insert error in {collection}: {e}")
            raise
    
    def insert_many(self, collection: str, documents: List[Dict[str, Any]]) -> List[str]:
        if not self.client:
            return []
        
        try:
            inserted_ids = []
            batch = self.client.batch()
            
            for doc in documents:
                doc_ref = self.client.collection(collection).document()
                batch.set(doc_ref, doc)
                inserted_ids.append(doc_ref.id)
            
            batch.commit()
            logger.info(f"Inserted {len(inserted_ids)} documents into {collection}")
            return inserted_ids
        except Exception as e:
            logger.error(f"Batch insert error in {collection}: {e}")
            raise
    
    def find(self, collection: str, query: Dict[str, Any] = None, 
             limit: int = 0, sort: List[tuple] = None) -> List[Dict]:
        if not self.client:
            return []
        
        try:
            query = query or {}
            docs = self.client.collection(collection).get()
            
            results = []
            for doc in docs:
                data = doc.to_dict()
                data["_id"] = doc.id
                if all(data.get(k) == v for k, v in query.items()):
                    results.append(data)
            
            if sort:
                reverse = sort[0][1] == -1
                results = sorted(results, key=lambda x: x.get(sort[0][0], ""), reverse=reverse)
            
            return results[:limit] if limit else results
        except Exception as e:
            logger.error(f"Find error in {collection}: {e}")
            return []
    
    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict]:
        if not self.client:
            return None
        
        try:
            docs = self.client.collection(collection).where(
                u"__name__", u"==", query.get("_id") or query.get("id", "")
            ).get()
            
            for doc in docs:
                data = doc.to_dict()
                data["_id"] = doc.id
                return data
            return None
        except Exception as e:
            logger.error(f"Find one error in {collection}: {e}")
            return None
    
    def update_one(self, collection: str, query: Dict[str, Any], 
                   update: Dict[str, Any], upsert: bool = False) -> int:
        if not self.client:
            return 0
        
        try:
            doc_id = query.get("_id") or query.get("id")
            if not doc_id:
                return 0
            
            doc_ref = self.client.collection(collection).document(doc_id)
            doc_ref.update(update)
            logger.info(f"Updated document in {collection}")
            return 1
        except Exception as e:
            logger.error(f"Update error in {collection}: {e}")
            return 0
    
    def get_collection_stats(self, collection: str) -> Dict:
        if not self.client:
            return {"count": 0}
        
        try:
            count = len(self.client.collection(collection).get())
            return {"count": count, "storageSize": 0}
        except Exception as e:
            logger.error(f"Stats error for {collection}: {e}")
            return {"count": 0}


firebase_db = FirebaseDB()