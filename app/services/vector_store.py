from qdrant_client import QdrantClient, models
from app.core.config import get_settings

class VectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self.collection = settings.qdrant_collection
        self.client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=models.VectorParams(size=settings.embedding_dimension, distance=models.Distance.COSINE),
            )

    def upsert(self, ids: list[str], vectors: list[list[float]], payloads: list[dict]) -> None:
        points = [
            models.PointStruct(id=point_id, vector=vector, payload=payload)
            for point_id, vector, payload in zip(ids, vectors, payloads, strict=True)
        ]
        self.client.upsert(collection_name=self.collection, points=points, wait=True)

    def search(self, vector: list[float], limit: int) -> list[dict]:
        hits = self.client.search(collection_name=self.collection, query_vector=vector, limit=limit)
        return [
            {"id": str(hit.id), "score": float(hit.score), "text": hit.payload.get("text", ""),
             "document_id": hit.payload.get("document_id", ""), "filename": hit.payload.get("filename", "")}
            for hit in hits
        ]
