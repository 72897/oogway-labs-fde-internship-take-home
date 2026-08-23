from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.ingest import ingest_path
from app.models import Base
from app.retrieval import retrieve


def test_ingest_and_retrieve_sample():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        count = ingest_path(db, Path("data/sample"))
        assert count == 1
        results = retrieve(db, "How should growth teams think about retention and experiments?", limit=3)
        assert results
        assert "retention" in results[0].content.lower()
        assert results[0].title == "Growth loops and retention"
