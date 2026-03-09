"""
Seed script — populates knowledge_base table from product-docs.md.

Run inside the api container:
  docker compose exec api python database/seed_knowledge_base.py

Auto-seeding: call auto_seed_if_empty() from worker startup to seed
if the knowledge_base table is empty (non-interactive, safe to call on every start).
"""

import asyncio
import re
import sys
from pathlib import Path
import structlog

_seed_logger = structlog.get_logger(__name__)

DOCS_PATH = Path("/app/context/product-docs.md")

# Internal sections — never expose to customers
INTERNAL_MARKERS = ["strict agent rules", "guardrails", "do not", "must follow"]


def parse_sections(path: Path) -> list[dict]:
    """Split product-docs.md into title + content sections."""
    text = path.read_text(encoding="utf-8")
    raw_sections = re.split(r'\n(?=#{1,3} )', text)

    sections = []
    for raw in raw_sections:
        lines = raw.strip().splitlines()
        if not lines:
            continue
        title = lines[0].lstrip("#").strip()
        content = "\n".join(lines[1:]).strip()

        # Skip internal/instruction sections
        if any(marker in title.lower() for marker in INTERNAL_MARKERS):
            continue

        # Skip very short sections (less than 30 chars of content)
        if len(content) < 30:
            continue

        # Derive category from title
        category = "general"
        t = title.lower()
        if any(w in t for w in ["integration", "slack", "github", "google", "zapier"]):
            category = "integrations"
        elif any(w in t for w in ["issue", "task", "assign", "label", "link"]):
            category = "issues"
        elif any(w in t for w in ["view", "board", "calendar", "timeline", "table"]):
            category = "views"
        elif any(w in t for w in ["automation", "custom field", "formula"]):
            category = "automations"
        elif any(w in t for w in ["mobile", "desktop", "app"]):
            category = "apps"
        elif any(w in t for w in ["question", "how", "reset", "export", "delete", "bulk"]):
            category = "faq"
        elif any(w in t for w in ["overview", "workspace", "project", "core"]):
            category = "core"

        sections.append({"title": title, "content": content, "category": category})

    return sections


async def seed():
    from database.connection import init_pool, close_pool
    from embeddings.bge_embeddings import embed

    if not DOCS_PATH.exists():
        print(f"ERROR: {DOCS_PATH} not found. Is context/ folder mounted?")
        sys.exit(1)

    sections = parse_sections(DOCS_PATH)
    print(f"Parsed {len(sections)} sections from product-docs.md")

    pool = await init_pool(min_size=1, max_size=3)

    async with pool.acquire() as conn:
        # Check existing count
        existing = await conn.fetchval("SELECT COUNT(*) FROM knowledge_base")
        if existing > 0:
            print(f"knowledge_base already has {existing} rows.")
            answer = input("Re-seed? This will delete existing data. (y/n): ").strip().lower()
            if answer != "y":
                print("Aborted.")
                return
            await conn.execute("DELETE FROM knowledge_base")
            print("Cleared existing data.")

    inserted = 0
    for i, section in enumerate(sections, 1):
        text_to_embed = f"{section['title']}\n\n{section['content']}"
        print(f"[{i}/{len(sections)}] Embedding: {section['title'][:60]}...")

        embedding = embed(text_to_embed, normalize=True)

        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO knowledge_base (title, content, category, embedding)
                VALUES ($1, $2, $3, $4)
                """,
                section["title"],
                section["content"],
                section["category"],
                embedding,
            )
        inserted += 1

    await close_pool()
    print(f"\nDone! Inserted {inserted} knowledge base entries.")


async def auto_seed_if_empty() -> None:
    """
    Seed the knowledge base if it is empty — non-interactive, safe to call on every worker start.
    No-op if already seeded. Skips silently if product-docs.md is not mounted.
    """
    from database.connection import get_pool

    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            count = await conn.fetchval("SELECT COUNT(*) FROM knowledge_base")

        if count and count > 0:
            _seed_logger.info("kb_auto_seed_skipped", existing_entries=count)
            return

        if not DOCS_PATH.exists():
            _seed_logger.warning("kb_auto_seed_skipped_no_docs", path=str(DOCS_PATH))
            return

        _seed_logger.info("kb_auto_seeding", docs_path=str(DOCS_PATH))
        sections = parse_sections(DOCS_PATH)
        _seed_logger.info("kb_sections_parsed", count=len(sections))

        from embeddings.bge_embeddings import embed

        async with pool.acquire() as conn:
            for section in sections:
                text_to_embed = f"{section['title']}\n\n{section['content']}"
                embedding = embed(text_to_embed, normalize=True)
                await conn.execute(
                    """
                    INSERT INTO knowledge_base (title, content, category, embedding)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT DO NOTHING
                    """,
                    section["title"],
                    section["content"],
                    section["category"],
                    embedding,
                )

        _seed_logger.info("kb_auto_seed_complete", sections=len(sections))

    except Exception as exc:
        _seed_logger.error("kb_auto_seed_failed", error=str(exc))
        # Do not raise — KB seed failure should not crash the worker


if __name__ == "__main__":
    asyncio.run(seed())
