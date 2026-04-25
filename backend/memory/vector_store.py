from sqlalchemy import text
from ..db.session import SessionLocal

def upsert_embedding(person_id, embedding):
    with SessionLocal() as db:
        db.execute(text("UPDATE people SET embedding = :emb WHERE id = :pid"), {'emb': embedding, 'pid': person_id})
        db.commit()

def search_similar_profiles(embedding, limit=10):
    with SessionLocal() as db:
        result = db.execute(text("SELECT id, name, 1 - (embedding <=> :emb) as similarity FROM people ORDER BY similarity DESC LIMIT :lim"), {'emb': embedding, 'lim': limit})
        return result.fetchall()