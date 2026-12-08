"""Loads the context registry and question templates, and turns them into prompt text."""
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import yaml

HERE = Path(__file__).parent


@lru_cache(maxsize=1)
def registry() -> dict:
    return yaml.safe_load((HERE / "context_registry.yaml").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def templates() -> list[dict]:
    return yaml.safe_load((HERE / "question_templates.yaml").read_text(encoding="utf-8"))


def allowed_tables() -> set[str]:
    return set(registry()["tables"])


def forbidden_columns() -> set[str]:
    return {c.lower() for c in registry()["forbidden_columns"]}


@lru_cache(maxsize=1)
def schema_prompt() -> str:
    """Compact, LLM-friendly description of the warehouse: rules, glossary, tables."""
    reg = registry()
    out = [f"Database `{reg['database']}` on {reg['dialect']}.", "", "RULES:"]
    out += [f"- {r.strip()}" for r in reg["rules"]]
    out += ["", "GLOSSARY (business term -> SQL meaning):"]
    out += [f"- {g['term']}: {g['sql']}" for g in reg["glossary"]]
    out += ["", "TABLES:"]
    for name, t in reg["tables"].items():
        out.append(f"{name} -- {t['description']}")
        for col, meta in t["columns"].items():
            out.append(f"  {col} {meta['type']}  -- {meta['desc']}")
    return "\n".join(out)


def _normalize(text: str) -> set[str]:
    """Lowercase, strip Vietnamese diacritics, split into words (so 'Doanh thu' ~ 'doanh thu')."""
    text = text.lower().replace("đ", "d")
    text = "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")
    return {w for w in re.findall(r"[a-z0-9]+", text) if len(w) > 1}


def similar_templates(question: str, k: int = 4, exclude_id: str | None = None) -> list[dict]:
    """Pick the k templates whose vi/en wording overlaps the question most (cheap, no embeddings)."""
    q = _normalize(question)
    scored = []
    for i, t in enumerate(templates()):
        if t["id"] == exclude_id:
            continue
        words = _normalize(t["question_vi"]) | _normalize(t["question_en"])
        overlap = len(q & words) / (len(q | words) or 1)
        scored.append((overlap, -i, t))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [t for _, _, t in scored[:k]]


def _plain(text: str) -> str:
    text = text.lower().replace("đ", "d")
    text = "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")
    return " " + " ".join(re.findall(r"[a-z0-9]+", text)) + " "


def in_domain(question: str) -> bool:
    """Cheap scope gate: does the question mention anything from the LMS domain at all?"""
    q = _plain(question)
    kws = registry()["domain_keywords"]
    # English plurals count too: student(s), course(s), categor(y|ies) is listed explicitly.
    return any(re.search(" " + re.escape(_plain(k).strip()) + r"(s|es)? ", q) for k in kws["vi"] + kws["en"])


def suggestions(lang: str) -> list[dict]:
    key = "question_en" if lang == "en" else "question_vi"
    return [{"id": t["id"], "question": t[key]} for t in templates()]
