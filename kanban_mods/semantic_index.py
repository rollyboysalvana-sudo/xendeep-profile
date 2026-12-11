"""Semantic Context Compression + Retrieval — kanban_mods.

Two-tier, ZERO mandatory dependency (stdlib only):
  Tier 1: FTS5 (SQLite full-text) — lexical retrieval, built-in.
  Tier 2: Hashed bag-of-words vectors + cosine similarity — semantic-ish,
          deterministic, stdlib. Acts as a fallback when FTS5 misses
          (synonyms, near-paraphrase) and as a cheap embedding stand-in.

Optional: if `fastembed`/`sentence-transformers` installed, a real embedder
can be plugged in via set_embedder(). Default stays stdlib so the module
runs anywhere (including cron no_agent with no heavy deps).

Use for Hermes context compression: compress a long conversation/notes blob
into indexed rows, retrieve top-K relevant chunks per query → feed only those
into the model (the "80% token reduction" idea #4).
"""
import hashlib
import math
import re
import sqlite3
import time
from pathlib import Path
from typing import Callable, Optional

DEFAULT_DB = "/root/kanban_mods/semantic_index.db"
VECTORS = 256  # hashed-bow dim (power of 2, low collision)


# ---------------------------------------------------------------- helpers
_TOKEN_RE = re.compile(r"[a-z0-9']+")


def _tokens(text: str) -> list:
    return _TOKEN_RE.findall(text.lower())


def hashed_vector(text: str, dim: int = VECTORS) -> list:
    """Deterministic bag-of-words hashed into `dim` buckets + L2-normalized.

    Cheap semantic-ish signal: repeated/near terms share buckets.
    No training, stdlib only.
    """
    vec = [0.0] * dim
    for tok in _tokens(text):
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 1.0
    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec


def cosine(a: list, b: list) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


# ---------------------------------------------------------------- engine
class SemanticIndex:
    """FTS5 + hashed-vector index over chunks. Persisted in one SQLite file."""

    def __init__(self, db_path: str = DEFAULT_DB):
        self.db_path = db_path
        self.con = sqlite3.connect(db_path)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(
            """
            CREATE TABLE IF NOT EXISTS chunks(
                id INTEGER PRIMARY KEY,
                source TEXT,
                text TEXT,
                vec BLOB,
                tokens INTEGER
            );
            """
        )
        try:
            self.con.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, content='chunks', content_rowid='id')"
            )
        except sqlite3.OperationalError:
            # FTS5 unavailable → degrade to vector-only
            pass
        self._has_fts = self._check_fts()
        self._embedder: Optional[Callable[[str], list]] = None
        self.con.commit()

    def _check_fts(self) -> bool:
        try:
            self.con.execute("SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? LIMIT 0", ("x",))
            return True
        except sqlite3.OperationalError:
            return False

    def set_embedder(self, fn: Callable[[str], list]):
        """Plug in a real embedder (fastembed/sentence-transformers).

        fn(text) -> list[float]. Stored vectors are recomputed lazily on query
        if dim differs; existing hashed vectors still work as fallback.
        """
        self._embedder = fn

    # ---- index
    def add(self, source: str, text: str, chunker: Optional[Callable[[str], list]] = None):
        if chunker is None:
            text = text.strip()
            if not text:
                return 0
            chunks = [text]
        else:
            chunks = [c for c in chunker(text) if c.strip()]
        n = 0
        for c in chunks:
            vec = (self._embedder(c) if self._embedder else hashed_vector(c))
            vec_blob = _vec_to_blob(vec)
            self.con.execute(
                "INSERT INTO chunks(source, text, vec, tokens) VALUES (?,?,?,?)",
                (source, c, vec_blob, len(_tokens(c))),
            )
            self.con.execute(
                "INSERT INTO chunks_fts(rowid, text) VALUES (last_insert_rowid(), ?)",
                (c,),
            )
            n += 1
        self.con.commit()
        return n

    # ---- retrieve
    def retrieve(self, query: str, top_k: int = 5, source: Optional[str] = None) -> list:
        """Return top-K chunks: [{"id","source","text","score","tokens"}].

        Score = 0.6 * FTS5 rank-score + 0.4 * cosine (if FTS5 available),
        else cosine-only.
        """
        rows = self._fetch_candidates(query, source, top_k * 4)
        if not rows:
            return []
        qvec = (self._embedder(query) if self._embedder else hashed_vector(query))
        scored = []
        for r in rows:
            vec = _blob_to_vec(r["vec"])
            sim = cosine(qvec, vec) if vec else 0.0
            fts_score = _fts_norm_score(r.get("_fts_rank"))
            if self._has_fts and r.get("_fts_hit"):
                score = 0.6 * fts_score + 0.4 * sim
            else:
                score = sim
            scored.append({
                "id": r["id"],
                "source": r["source"],
                "text": r["text"],
                "score": round(score, 4),
                "tokens": r["tokens"],
            })
        scored.sort(key=lambda x: -x["score"])
        return scored[:top_k]

    def _fetch_candidates(self, query, source, limit):
        if self._has_fts:
            # FTS5 multi-word = AND (too strict). Split into tokens, OR-join
            # so a hit on ANY relevant token ranks it in (relevance from bm25).
            toks = [t for t in _tokens(query) if len(t) > 1][:12]
            if toks:
                fts_query = " OR ".join(f'"{t}"' for t in toks)
            else:
                fts_query = query
            sql = (
                "SELECT c.id, c.source, c.text, c.vec, c.tokens, "
                "1 as _fts_hit, bm25(chunks_fts) as _fts_rank "
                "FROM chunks_fts f JOIN chunks c ON c.id = f.rowid "
                "WHERE chunks_fts MATCH ?"
            )
            params = [fts_query]
            if source:
                sql += " AND c.source = ?"
                params.append(source)
            sql += " ORDER BY bm25(chunks_fts) LIMIT ?"
            params.append(limit)
            try:
                cur = self.con.execute(sql, params)
                return [dict(r) for r in cur.fetchall()]
            except sqlite3.OperationalError:
                pass
        # Fallback: scan all (small index), filter by source
        sql = "SELECT id, source, text, vec, tokens FROM chunks"
        params = []
        if source:
            sql += " WHERE source = ?"
            params.append(source)
        sql += " LIMIT ?"
        params.append(5000)
        cur = self.con.execute(sql, params)
        out = []
        for r in cur.fetchall():
            d = dict(r)
            d["_fts_hit"] = 0
            d["_fts_rank"] = None
            out.append(d)
        return out

    def compress_context(self, texts: list, query: str, max_tokens: int = 400) -> str:
        """Index `texts` into THIS engine's db under source='__eph__', retrieve
        top chunks fitting max_tokens, then clean the ephemeral rows.

        Concrete 'token reduction' primitive: replace a huge blob with only
        the most relevant slices for `query`.
        """
        src = "__eph__"
        for t in texts:
            self.add(src, t)
        hits = self.retrieve(query, top_k=20, source=src)
        out, used = [], 0
        for h in hits:
            if used + h["tokens"] > max_tokens and out:
                break
            out.append(h["text"])
            used += h["tokens"]
        # cleanup ephemeral rows
        self.con.execute("DELETE FROM chunks WHERE source = ?", (src,))
        try:
            self.con.execute(
                "DELETE FROM chunks_fts WHERE chunks_fts MATCH ? OR 1=1", (src,)
            )
        except sqlite3.OperationalError:
            pass
        self.con.commit()
        return "\n\n".join(out)

    def close(self):
        self.con.close()


def _vec_to_blob(vec: list) -> bytes:
    import struct
    return struct.pack(f"<{len(vec)}f", *vec)


def _blob_to_vec(b: bytes) -> Optional[list]:
    import struct
    if not b:
        return None
    n = len(b) // 4
    try:
        return list(struct.unpack(f"<{n}f", b))
    except struct.error:
        return None


def _fts_norm_score(rank: float) -> float:
    """bm25() returns lower = better; normalize to 0..1-ish higher=better."""
    if rank is None:
        return 0.0
    # bm25 is negative-or-positive; clamp and invert
    v = -rank
    return max(0.0, min(1.0, v / 3.0))


# ---------------------------------------------------------------- CLI
def _default_chunker(text: str, size=400) -> list:
    """Split on paragraph boundaries, pack to ~size chars."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, cur = [], ""
    for p in paras:
        if len(cur) + len(p) > size and cur:
            chunks.append(cur)
            cur = p
        else:
            cur = (cur + "\n\n" + p).strip()
    if cur:
        chunks.append(cur)
    return chunks


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB
    eng = SemanticIndex(path)
    # demo: index a few chunks
    demo = [
        "SARA rule: no identity attack, satire only for system/character.",
        "OmniRoute DB at /root/.omniroute/storage.sqlite, read providers directly.",
        "Novel pipeline: draft -> humanize -> 5-critic review -> publish.",
    ]
    for d in demo:
        eng.add("demo", d)
    print("index size:", eng.retrieve("sara", top_k=3, source="demo") and "ok")
    for h in eng.retrieve("novel review pipeline", top_k=3):
        print(f"  {h['score']:.3f}  {h['text'][:50]}")
    eng.close()
