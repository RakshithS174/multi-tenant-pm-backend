"""Data access layer for activity/audit logs."""
from app.extensions import get_db
from app.models.activity_log import ActivityLog


class ActivityLogRepository:

    def __init__(self):
        self.collection = get_db()[ActivityLog.COLLECTION]

    def create(self, user_id, entity_type, entity_id, action, organization_id,
               old_value=None, new_value=None) -> dict:
        doc = ActivityLog.new(user_id, entity_type, entity_id, action, organization_id,
                               old_value, new_value)
        result = self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    def list_by_org(self, organization_id, entity_type=None, entity_id=None,
                     skip=0, limit=20):
        query = {"organization_id": organization_id}
        if entity_type:
            query["entity_type"] = entity_type
        if entity_id:
            query["entity_id"] = str(entity_id)
        cursor = self.collection.find(query).sort("timestamp", -1).skip(skip).limit(limit)
        total = self.collection.count_documents(query)
        return list(cursor), total

    def ensure_indexes(self):
        self.collection.create_index([("organization_id", 1), ("entity_type", 1), ("entity_id", 1)])
        self.collection.create_index([("organization_id", 1), ("timestamp", -1)])
