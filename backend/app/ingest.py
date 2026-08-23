import argparse
import json
import shutil
import subprocess
from pathlib import Path
from sqlalchemy.orm import Session
from .db import SessionLocal, init_db
from .models import SourceChunk, SourceDocument
from .retrieval import chunk_text, tokenize

REPO_URL = "https://github.com/LennysNewsletter/lennys-newsletterpodcastdata.git"


def ensure_repo(target: Path, repo_url: str = REPO_URL) -> Path:
    if target.exists() and any(target.iterdir()):
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("git"):
        subprocess.run(["git", "clone", "--depth", "1", repo_url, str(target)], check=True)
    else:
        raise RuntimeError("git is required to fetch the Lenny transcript repository.")
    return target


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            meta: dict[str, str] = {}
            for line in parts[1].splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip()] = value.strip().strip('"')
            return meta, parts[2].strip()
    return {}, text


def load_index(root: Path) -> dict[str, dict]:
    index_file = root / "index.json"
    if not index_file.exists():
        return {}
    data = json.loads(index_file.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {str(item.get("path", "")): item for item in data if isinstance(item, dict)}
    return {}


def ingest_path(db: Session, root: Path, limit: int | None = None) -> int:
    index = load_index(root)
    podcast_root = root / "podcasts"
    files = sorted(podcast_root.glob("**/*.md")) if podcast_root.exists() else sorted(root.glob("**/*.md"))
    count = 0
    for file in files[:limit]:
        rel = file.relative_to(root).as_posix()
        meta_index = index.get(rel, {})
        raw = file.read_text(encoding="utf-8", errors="ignore")
        meta, body = parse_frontmatter(raw)
        title = meta.get("title") or meta_index.get("title") or file.stem.replace("-", " ").title()
        guest = meta.get("guest") or meta_index.get("guest")
        source_id = rel
        existing = db.query(SourceDocument).filter_by(source_id=source_id).one_or_none()
        if existing:
            db.delete(existing)
            db.flush()
        doc = SourceDocument(
            source_id=source_id,
            title=title,
            guest=guest,
            url=meta.get("youtube_url") or meta_index.get("url"),
            published_at=meta.get("publish_date") or meta_index.get("date"),
            path=rel,
        )
        db.add(doc)
        db.flush()
        for idx, chunk in enumerate(chunk_text(body)):
            db.add(SourceChunk(document_id=doc.id, chunk_index=idx, content=chunk, token_count=len(chunk.split()), terms=tokenize(chunk)))
        count += 1
    db.commit()
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Lenny Podcast transcripts into Postgres.")
    parser.add_argument("--data-dir", default="backend/data/lenny", help="Local transcript repo directory")
    parser.add_argument("--limit", type=int, default=None, help="Optional episode limit for quick demos")
    parser.add_argument("--skip-fetch", action="store_true", help="Use existing data-dir only")
    args = parser.parse_args()
    root = Path(args.data_dir)
    if not args.skip_fetch:
        ensure_repo(root)
    init_db()
    with SessionLocal() as db:
        count = ingest_path(db, root, args.limit)
    print(json.dumps({"ingested_documents": count, "source": str(root)}))


if __name__ == "__main__":
    main()
