from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any


def sanitize_fts_query(raw_query: str) -> str:
    """Convert arbitrary user search input into a safe SQLite FTS5 prefix query."""
    tokens = re.findall(r"\w+", raw_query, flags=re.UNICODE)
    if not tokens:
        return ""
    return " AND ".join(f'"{tok}"*' for tok in tokens)


def _row_to_region(row: sqlite3.Row) -> dict[str, Any]:
    crop_rel = row["crop_rel_path"]
    return {
        "id": row["id"],
        "doc_id": row["doc_id"],
        "page_number": row["page_number"],
        "reading_order": row["reading_order"],
        "label_raw": row["label_raw"],
        "category": row["category"],
        "confidence": float(row["confidence"]),
        "bbox_px": json.loads(row["bbox_px_json"]),
        "bbox_norm": json.loads(row["bbox_norm_json"]),
        "text_content": row["text_content"],
        "crop_rel_path": crop_rel,
        "crop_url": f"/static/{crop_rel}",
        "ocr_used": bool(row["ocr_used"]),
    }


class IndexDatabase:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    title TEXT NOT NULL,
                    page_count INTEGER NOT NULL,
                    processing_ms REAL NOT NULL,
                    ms_per_page REAL NOT NULL,
                    device TEXT NOT NULL,
                    engine_used TEXT NOT NULL DEFAULT 'yolov8m',
                    pdf_path TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pages (
                    doc_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    page_number INTEGER NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    image_rel_path TEXT NOT NULL,
                    PRIMARY KEY (doc_id, page_number)
                );

                CREATE TABLE IF NOT EXISTS regions (
                    rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                    id TEXT NOT NULL UNIQUE,
                    doc_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    page_number INTEGER NOT NULL,
                    reading_order INTEGER NOT NULL,
                    label_raw TEXT NOT NULL,
                    category TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    bbox_px_json TEXT NOT NULL,
                    bbox_norm_json TEXT NOT NULL,
                    text_content TEXT NOT NULL DEFAULT '',
                    crop_rel_path TEXT NOT NULL,
                    ocr_used INTEGER NOT NULL DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_regions_doc_page
                    ON regions(doc_id, page_number, reading_order);
                CREATE INDEX IF NOT EXISTS idx_regions_category
                    ON regions(doc_id, category, confidence);

                CREATE VIRTUAL TABLE IF NOT EXISTS regions_fts USING fts5(
                    text_content,
                    label_raw,
                    category,
                    content='regions',
                    content_rowid='rowid',
                    tokenize='unicode61'
                );

                CREATE TRIGGER IF NOT EXISTS regions_ai AFTER INSERT ON regions BEGIN
                    INSERT INTO regions_fts(rowid, text_content, label_raw, category)
                    VALUES (new.rowid, new.text_content, new.label_raw, new.category);
                END;

                CREATE TRIGGER IF NOT EXISTS regions_ad AFTER DELETE ON regions BEGIN
                    INSERT INTO regions_fts(regions_fts, rowid, text_content, label_raw, category)
                    VALUES ('delete', old.rowid, old.text_content, old.label_raw, old.category);
                END;

                CREATE TRIGGER IF NOT EXISTS regions_au AFTER UPDATE ON regions BEGIN
                    INSERT INTO regions_fts(regions_fts, rowid, text_content, label_raw, category)
                    VALUES ('delete', old.rowid, old.text_content, old.label_raw, old.category);
                    INSERT INTO regions_fts(rowid, text_content, label_raw, category)
                    VALUES (new.rowid, new.text_content, new.label_raw, new.category);
                END;
                """
            )

            existing_cols = {
                r["name"]
                for r in conn.execute("PRAGMA table_info(documents)").fetchall()
            }
            if "engine_used" not in existing_cols:
                conn.execute(
                    "ALTER TABLE documents ADD COLUMN engine_used TEXT NOT NULL DEFAULT 'yolov8m'"
                )
            if "pdf_path" not in existing_cols:
                conn.execute(
                    "ALTER TABLE documents ADD COLUMN pdf_path TEXT NOT NULL DEFAULT ''"
                )

    @staticmethod
    def sanitize_fts_query(raw_query: str) -> str:
        return sanitize_fts_query(raw_query)

    def insert_document_bundle(
        self,
        doc_meta: dict[str, Any],
        pages: list[dict[str, Any]],
        regions: list[dict[str, Any]],
        replace: bool = False,
    ) -> str:
        doc_id = doc_meta["id"]
        with self._connect() as conn:
            if replace:
                conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            conn.execute(
                """
                INSERT INTO documents (
                    id, filename, title, page_count, processing_ms, ms_per_page,
                    device, engine_used, pdf_path, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc_id,
                    doc_meta["filename"],
                    doc_meta["title"],
                    int(doc_meta["page_count"]),
                    float(doc_meta["processing_ms"]),
                    float(doc_meta["ms_per_page"]),
                    doc_meta["device"],
                    doc_meta.get("engine_used", "yolov8m"),
                    doc_meta.get("pdf_path", ""),
                    doc_meta["created_at"],
                ),
            )
            conn.executemany(
                """
                INSERT INTO pages (doc_id, page_number, width, height, image_rel_path)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        p["doc_id"],
                        int(p["page_number"]),
                        int(p["width"]),
                        int(p["height"]),
                        p["image_rel_path"],
                    )
                    for p in pages
                ],
            )
            conn.executemany(
                """
                INSERT INTO regions (
                    id, doc_id, page_number, reading_order, label_raw, category,
                    confidence, bbox_px_json, bbox_norm_json, text_content, crop_rel_path, ocr_used
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        r["id"],
                        r["doc_id"],
                        int(r["page_number"]),
                        int(r["reading_order"]),
                        r["label_raw"],
                        r["category"],
                        float(r["confidence"]),
                        json.dumps(r["bbox_px"]),
                        json.dumps(r["bbox_norm"]),
                        r.get("text_content", "") or "",
                        r["crop_rel_path"],
                        1 if r.get("ocr_used") else 0,
                    )
                    for r in regions
                ],
            )
        return doc_id

    def _build_doc_summary(self, conn: sqlite3.Connection, doc_row: sqlite3.Row, min_conf: float = 0.0) -> dict[str, Any]:
        doc_id = doc_row["id"]
        cat_rows = conn.execute(
            """
            SELECT category, COUNT(*) AS cnt
            FROM regions
            WHERE doc_id = ? AND confidence >= ?
            GROUP BY category
            """,
            (doc_id, min_conf),
        ).fetchall()
        cat_counts = {r["category"]: int(r["cnt"]) for r in cat_rows}
        total_regions = sum(cat_counts.values())

        first_page = conn.execute(
            "SELECT image_rel_path FROM pages WHERE doc_id = ? ORDER BY page_number ASC LIMIT 1",
            (doc_id,),
        ).fetchone()
        thumb_url = f"/static/{first_page['image_rel_path']}" if first_page else None

        return {
            "id": doc_id,
            "filename": doc_row["filename"],
            "title": doc_row["title"],
            "page_count": int(doc_row["page_count"]),
            "processing_ms": float(doc_row["processing_ms"]),
            "ms_per_page": float(doc_row["ms_per_page"]),
            "device": doc_row["device"],
            "engine_used": doc_row["engine_used"] if "engine_used" in doc_row.keys() else "yolov8m",
            "created_at": doc_row["created_at"],
            "region_count": total_regions,
            "category_counts": cat_counts,
            "thumbnail_url": thumb_url,
        }

    def get_document_source_info(self, doc_id: str) -> tuple[str, str] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT filename, pdf_path FROM documents WHERE id = ?", (doc_id,)
            ).fetchone()
            if row is None:
                return None
            return str(row["filename"]), str(row["pdf_path"])

    def get_region(self, doc_id: str, region_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT r.*, d.engine_used AS doc_engine_used
                FROM regions r
                JOIN documents d ON d.id = r.doc_id
                WHERE r.doc_id = ? AND r.id = ?
                """,
                (doc_id, region_id),
            ).fetchone()
            if row is None:
                return None
            reg = _row_to_region(row)
            reg["doc_engine_used"] = str(row["doc_engine_used"] or "yolov8m")
            return reg

    def list_documents(self, min_conf: float = 0.0) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM documents ORDER BY created_at DESC, id ASC"
            ).fetchall()
            return [self._build_doc_summary(conn, row, min_conf=min_conf) for row in rows]

    def get_document(self, doc_id: str, min_conf: float = 0.0) -> dict[str, Any] | None:
        with self._connect() as conn:
            doc_row = conn.execute(
                "SELECT * FROM documents WHERE id = ?", (doc_id,)
            ).fetchone()
            if doc_row is None:
                return None

            summary = self._build_doc_summary(conn, doc_row, min_conf=min_conf)

            page_rows = conn.execute(
                """
                SELECT p.page_number, p.width, p.height, p.image_rel_path,
                       COUNT(r.id) AS region_count
                FROM pages p
                LEFT JOIN regions r
                  ON r.doc_id = p.doc_id
                 AND r.page_number = p.page_number
                 AND r.confidence >= ?
                WHERE p.doc_id = ?
                GROUP BY p.page_number, p.width, p.height, p.image_rel_path
                ORDER BY p.page_number ASC
                """,
                (min_conf, doc_id),
            ).fetchall()

            pages = [
                {
                    "page_number": int(p["page_number"]),
                    "width": int(p["width"]),
                    "height": int(p["height"]),
                    "image_url": f"/static/{p['image_rel_path']}",
                    "region_count": int(p["region_count"]),
                }
                for p in page_rows
            ]

            outline_rows = conn.execute(
                """
                SELECT id, page_number, label_raw, confidence, text_content, bbox_norm_json
                FROM regions
                WHERE doc_id = ?
                  AND category = 'Title'
                  AND confidence >= ?
                ORDER BY page_number ASC, reading_order ASC
                """,
                (doc_id, max(min_conf, 0.25)),
            ).fetchall()

            outline = [
                {
                    "region_id": r["id"],
                    "page_number": int(r["page_number"]),
                    "label_raw": r["label_raw"],
                    "confidence": float(r["confidence"]),
                    "text": (r["text_content"] or "").strip() or f"{r['label_raw']} (Page {r['page_number']})",
                    "bbox_norm": json.loads(r["bbox_norm_json"]),
                }
                for r in outline_rows
            ]

            raw_rows = conn.execute(
                """
                SELECT label_raw, COUNT(*) AS cnt
                FROM regions
                WHERE doc_id = ? AND confidence >= ?
                GROUP BY label_raw
                """,
                (doc_id, min_conf),
            ).fetchall()
            raw_label_counts = {r["label_raw"]: int(r["cnt"]) for r in raw_rows}

            return {
                **summary,
                "pages": pages,
                "outline": outline,
                "raw_label_counts": raw_label_counts,
            }

    def get_page(self, doc_id: str, page_number: int, min_conf: float = 0.20) -> dict[str, Any] | None:
        with self._connect() as conn:
            page_row = conn.execute(
                "SELECT * FROM pages WHERE doc_id = ? AND page_number = ?",
                (doc_id, page_number),
            ).fetchone()
            if page_row is None:
                return None

            region_rows = conn.execute(
                """
                SELECT * FROM regions
                WHERE doc_id = ? AND page_number = ? AND confidence >= ?
                ORDER BY reading_order ASC
                """,
                (doc_id, page_number, min_conf),
            ).fetchall()

            return {
                "doc_id": doc_id,
                "page_number": int(page_row["page_number"]),
                "width": int(page_row["width"]),
                "height": int(page_row["height"]),
                "image_url": f"/static/{page_row['image_rel_path']}",
                "regions": [_row_to_region(r) for r in region_rows],
            }

    def search_regions(
        self,
        doc_id: str | None = None,
        category: str | None = None,
        query: str | None = None,
        min_conf: float = 0.35,
        page_number: int | None = None,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        clauses = ["r.confidence >= ?"]
        params: list[Any] = [min_conf]

        if doc_id:
            clauses.append("r.doc_id = ?")
            params.append(doc_id)
        if category and category != "All":
            clauses.append("r.category = ?")
            params.append(category)
        if page_number is not None:
            clauses.append("r.page_number = ?")
            params.append(int(page_number))

        fts_expr = sanitize_fts_query(query or "") if query and query.strip() else ""
        if query and query.strip() and not fts_expr:
            return []

        with self._connect() as conn:
            if fts_expr:
                sql = f"""
                    SELECT r.*
                    FROM regions r
                    JOIN regions_fts f ON f.rowid = r.rowid
                    WHERE regions_fts MATCH ?
                      AND {' AND '.join(clauses)}
                    ORDER BY bm25(regions_fts), r.page_number ASC, r.reading_order ASC
                    LIMIT ?
                """
                rows = conn.execute(sql, [fts_expr, *params, limit]).fetchall()
            else:
                sql = f"""
                    SELECT r.*
                    FROM regions r
                    WHERE {' AND '.join(clauses)}
                    ORDER BY r.page_number ASC, r.reading_order ASC
                    LIMIT ?
                """
                rows = conn.execute(sql, [*params, limit]).fetchall()

            return [_row_to_region(r) for r in rows]

    def delete_document(self, doc_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            return cur.rowcount > 0
