"""Slice 1 checks and sample helpers. Pure code, no model calls."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
from copy import deepcopy
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ANDIGI_DIR = DATA_DIR / "andigi"
SUPPORT_DIR = DATA_DIR / "support"
RUNS_DIR = DATA_DIR / "runs"

BUNDLED_RUNS = (
    ("northwind", RUNS_DIR / "northwind-sample.json", "Driver risk enforcement"),
    ("rebalance", RUNS_DIR / "northwind-rebalance.json", "Zone rebalance actions"),
    ("graduation", RUNS_DIR / "northwind-graduation.json", "Automation graduation"),
    ("insurance", RUNS_DIR / "real-andigi-deepseek.json", "Insurance sample"),
    ("insurance-scripted", RUNS_DIR / "demo-andigi.json", "Insurance scripted sample"),
    ("support", RUNS_DIR / "support-sample.json", "Support sample"),
)

SOURCE_DIRS = {
    "support": SUPPORT_DIR,
    "payments": DATA_DIR / "payments",
    "operations": DATA_DIR / "operations",
    "northwind": DATA_DIR / "northwind",
    "northwind-rebalance": DATA_DIR / "northwind-rebalance",
    "northwind-graduation": DATA_DIR / "northwind-graduation",
}

MAX_UPLOAD_CHARS = 100_000
MAX_DESCRIPTION_CHARS = 1_000
ALLOWED_SUFFIXES = (".md", ".txt", ".sql", ".py", ".json")

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "is",
    "are", "be", "by", "that", "this", "from", "as", "at", "it", "its", "any",
    "must", "then", "when", "given", "claim", "claims", "customer", "customers",
}


def normalize_ws(text: str) -> str:
    cleaned = []
    for line in (text or "").splitlines():
        line = re.sub(r"^\s{0,3}(?:>\s?|#+\s?|[-*]\s+|\d+\.\s+)", "", line)
        line = line.replace("|", " ")
        cleaned.append(line)
    return re.sub(r"\s+", " ", " ".join(cleaned)).strip()


def content_words(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def bundled_run_list() -> list[dict]:
    rows = []
    for run_id, path, label in BUNDLED_RUNS:
        if path.exists():
            rows.append({"id": run_id, "path": path, "label": label})
    return rows


def load_bundled_run(run_id: str) -> dict:
    for item in bundled_run_list():
        if item["id"] == run_id:
            return json.loads(item["path"].read_text(encoding="utf-8"))
    raise KeyError(run_id)


def source_dir_for(run: dict) -> Path:
    pack = (run.get("meta") or {}).get("evidence_pack") or "andigi"
    return SOURCE_DIRS.get(pack, ANDIGI_DIR)


def load_sources(run: dict) -> dict[str, str]:
    folder = source_dir_for(run)
    sources: dict[str, str] = {}
    if not folder.exists():
        return sources
    for path in sorted(folder.iterdir()):
        if path.name.startswith(".") or path.suffix == ".json":
            continue
        sources[path.name] = path.read_text(encoding="utf-8")
    return sources


def source_kind(name: str) -> str:
    if name.startswith("transcript"):
        return "Meeting transcript"
    if name.endswith(".sql"):
        return "Database schema"
    if name.endswith(".py.txt") or name.endswith(".py"):
        return "Code"
    return "Source document"


def sample_sources(run: dict) -> list[dict]:
    rows = []
    for name in load_sources(run):
        rows.append({"file": name, "kind": source_kind(name)})
    return rows


def artifact_comparisons(run: dict) -> list[str]:
    """Compare the intended spec with current code and the database schema."""
    sources = load_sources(run)
    rows: list[str] = []
    claims = claims_by_id(run)
    for conflict in ((run.get("stages") or {}).get("conflicts") or {}).get("conflicts") or []:
        if conflict.get("kind") != "artifact-state-gap":
            continue
        ids = conflict.get("claim_ids") or []
        files = []
        for cid in ids:
            claim = claims.get(cid) or {}
            source = (claim.get("sources") or [{}])[0]
            if source.get("source_file"):
                files.append(source["source_file"])
        detail = conflict.get("description") or conflict.get("summary") or ""
        if detail:
            rows.append(detail)
        elif files:
            rows.append(" compared with ".join(files))
    code = sources.get("code-claims-sla.py.txt", "")
    schema = sources.get("db-claims-schema.sql", "")
    if "PAYOUT_SLA_HOURS = 120" in code and not any("PAYOUT_SLA_HOURS" in row for row in rows):
        rows.append("Code sets PAYOUT_SLA_HOURS to 120. The policy says 48 hours.")
    if "payout_due_days" in schema and "DEFAULT 5" in schema:
        rows.append("The database sets payout_due_days default to 5. The policy says 48 hours.")
    return rows


def claims_by_id(run: dict) -> dict[str, dict]:
    wiki = (run.get("stages") or {}).get("wiki") or {}
    return {c["id"]: c for c in wiki.get("claims") or []}


def _locator_tokens(locator: str) -> list[str]:
    text = (locator or "").strip()
    if not text:
        return []
    tokens = [text]
    if text.lower().startswith("section "):
        tokens.append(text.split(" ", 1)[1].strip())
    if "." in text:
        tokens.append(text.rsplit(".", 1)[-1].strip())
    return [token for token in tokens if token]


def _section_number(text: str) -> str | None:
    raw = (text or "").strip()
    if not raw:
        return None
    match = re.fullmatch(r"(?i)(?:section\s+)?(\d+(?:\.\d+)*)", raw)
    if match:
        return match.group(1)
    match = re.search(r"(?i)\bsection\s+(\d+(?:\.\d+)*)\b", raw)
    if match:
        return match.group(1)
    return None


def _utterances(source_text: str) -> list[dict]:
    utterances: list[dict] = []
    current: dict | None = None
    section = ""
    for line in (source_text or "").splitlines():
        stripped = line.strip()
        if not stripped:
            if current and current["parts"]:
                utterances.append(current)
            current = None
            continue
        plain = re.sub(r"^>\s?", "", stripped)
        if re.match(r"(?i)^section\s+\d+", plain):
            section = plain
        speaker_match = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", plain)
        number_match = re.match(r"^(\d+(?:\.\d+)*)\b", plain)
        if speaker_match:
            if current and current["parts"]:
                utterances.append(current)
            name = speaker_match.group(1).rstrip(":").strip()
            current = {"speaker": name, "locator": name, "parts": [speaker_match.group(2)]}
            continue
        if current and current["parts"] and not number_match and not plain.startswith("#"):
            current["parts"].append(plain)
            continue
        if current and current["parts"]:
            utterances.append(current)
        locator = number_match.group(1) if number_match else section
        current = {"speaker": "", "locator": locator, "parts": [plain]}
    if current and current["parts"]:
        utterances.append(current)
    # Code and schema lines are their own clauses. Joined wraps stay available for transcripts.
    for line in (source_text or "").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        plain = re.sub(r"^>\s?", "", stripped)
        speaker_match = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", plain)
        if speaker_match:
            name = speaker_match.group(1).rstrip(":").strip()
            utterances.append({"speaker": name, "locator": name, "parts": [speaker_match.group(2)]})
        else:
            number_match = re.match(r"^(\d+(?:\.\d+)*)\b", plain)
            utterances.append({
                "speaker": "",
                "locator": number_match.group(1) if number_match else "",
                "parts": [plain],
            })
    return utterances


def _sentence_spans(text: str) -> list[str]:
    body = normalize_ws(text)
    body = re.sub(r"^\d+(?:\.\d+)*\s+", "", body).strip()
    code = re.split(r"\s+(?:--|//|#)\s*", body, maxsplit=1)[0].rstrip(" ,;")
    sentences = [normalize_ws(part) for part in re.split(r"(?<=[.!?])\s+", body) if normalize_ws(part)]
    spans = [body, normalize_ws(code)]
    for start in range(len(sentences)):
        for end in range(start + 1, len(sentences) + 1):
            spans.append(normalize_ws(" ".join(sentences[start:end])))
    return [item for item in spans if item]


def quote_in_source(
    quote: str,
    source_text: str,
    speaker: str = "",
    locator: str = "",
) -> bool:
    """True when the quote is a whole source clause at the named speaker and location."""
    q = normalize_ws(quote)
    if not q:
        return False
    speaker_name = (speaker or "").strip()
    locator_tokens = _locator_tokens(locator)
    loc_speaker_match = re.search(r"^([A-Za-z][A-Za-z0-9 ./-]*?),\s*line\s+\d+", locator or "", re.I)
    loc_speaker = (loc_speaker_match.group(1).strip() if loc_speaker_match else "")
    if speaker_name and loc_speaker and speaker_name.casefold() != loc_speaker.casefold():
        return False
    line_match = re.search(r"\bline\s+(\d+)\b", locator or "", re.I)
    if line_match:
        span = quote_line_span(quote, source_text)
        claimed_line = int(line_match.group(1))
        if span is None or claimed_line < span[0] or claimed_line > span[1]:
            return False
        check_speaker = speaker_name or loc_speaker
        if check_speaker:
            lines = (source_text or "").splitlines()
            window = "\n".join(lines[max(0, claimed_line - 3) : min(len(lines), claimed_line + 1)])
            if check_speaker not in window:
                return False
        return True
    claimed_section = _section_number(locator)
    for utterance in _utterances(source_text):
        joined = " ".join(part for part in utterance["parts"] if part)
        if q not in _sentence_spans(joined):
            continue
        if speaker_name and speaker_name != utterance["speaker"] and speaker_name not in joined:
            continue
        if claimed_section:
            if _section_number(utterance["locator"]) != claimed_section:
                continue
            return True
        if locator_tokens:
            haystack = f"{utterance['locator']} {utterance['speaker']} {joined} {source_text or ''}"
            filename_like = "." in (locator or "") and not (locator or "").lower().startswith("section ")
            local = f"{utterance['locator']} {utterance['speaker']} {joined}"
            target = haystack if filename_like else local
            words = [word for word in re.split(r"\W+", locator or "") if len(word) >= 4]
            if not any(token in target for token in locator_tokens) and not any(word in target for word in words):
                continue
        return True
    if not speaker_name and not locator_tokens:
        return q in normalize_ws(source_text)
    return False


def parse_line_cite(cite: str) -> tuple[int, int] | None:
    text = str(cite or "").strip()
    if re.fullmatch(r"\d+", text):
        line = int(text)
        return line, line
    match = re.fullmatch(r"(\d+)-(\d+)", text)
    if not match:
        return None
    start, end = int(match.group(1)), int(match.group(2))
    if start < 1 or end < start:
        return None
    return start, end


def quote_line_span(quote: str, source_text: str) -> tuple[int, int] | None:
    """Return the shortest line span that contains the quote."""
    lines = (source_text or "").splitlines()
    needle = normalize_ws(quote)
    best = None
    for start in range(len(lines)):
        joined = ""
        for end in range(start, len(lines)):
            joined = normalize_ws(f"{joined} {lines[end]}")
            if needle not in joined:
                continue
            span = (start + 1, end + 1)
            if best is None or (span[1] - span[0]) < (best[1] - best[0]):
                best = span
            break
    return best


def quote_cite_ok(quote: str, source_text: str, cite: str) -> bool:
    """True when the cite starts on the quote's first line. A wrap may name only that line."""
    claimed = parse_line_cite(cite)
    actual = quote_line_span(quote, source_text)
    if claimed is None or actual is None:
        return False
    if claimed[0] < actual[0] or claimed[0] > actual[1]:
        return False
    if claimed[1] not in {claimed[0], actual[1]} and claimed[1] > actual[1]:
        return False
    lines = (source_text or "").splitlines()
    start = claimed[0]
    end = actual[1] if claimed[1] == claimed[0] else claimed[1]
    if end > len(lines):
        return False
    quote_words = set(re.findall(r"[a-z0-9]+", normalize_ws(quote).lower()))
    cited = lines[start - 1 : end]
    for line in cited:
        line_words = set(re.findall(r"[a-z0-9]+", normalize_ws(line).lower()))
        if not (line_words & quote_words):
            return False
    return normalize_ws(quote) in normalize_ws(" ".join(cited))


def numbered_units(text: str) -> set[str]:
    return {item for item in numbers_in(text) if " " in item}


def topic_matches_subject(requirement: dict, claim: dict) -> bool:
    """True when the claim topic matches the requirement subject, or both use the same number and unit."""
    topic_terms = content_words(claim.get("topic") or "")
    if not topic_terms:
        return True
    subject = f"{requirement.get('title') or ''} {requirement.get('statement') or ''}"
    if topic_terms & content_words(subject):
        return True
    claim_text = " ".join(
        [claim.get("claim") or ""]
        + [source.get("quote") or "" for source in claim.get("sources") or []]
    )
    return bool(numbered_units(subject) & numbered_units(claim_text))


def citation_supports(requirement: dict, claim: dict, conflicts: list[dict]) -> tuple[bool, str]:
    cited = set(requirement.get("source_claim_ids") or [])
    is_migration = str(requirement.get("id", "")).startswith("MR")
    req_text = " ".join(
        [requirement.get("title", ""), requirement.get("statement", "")]
        + list(requirement.get("acceptance_criteria") or [])
    )
    claim_text = " ".join(
        [
            claim.get("topic", ""),
            claim.get("claim", ""),
            " ".join(s.get("quote", "") for s in claim.get("sources") or []),
        ]
    )
    overlap = content_words(req_text) & content_words(claim_text)
    if not overlap:
        return False, "Cited claim is about another topic."
    if not topic_matches_subject(requirement, claim):
        return False, "Cited claim is about another topic."

    req_words = content_words(req_text)
    for conflict in conflicts:
        ids = conflict.get("claim_ids") or []
        winners = set(conflict.get("winning_claim_ids") or [])
        if conflict.get("winning_claim_id"):
            winners.add(conflict["winning_claim_id"])
        if claim.get("id") not in ids or not winners or claim.get("id") in winners:
            continue
        if is_migration or (winners & cited and claim.get("id") in cited):
            continue
        losers = set(conflict.get("losing_claim_ids") or [])
        if claim.get("id") in losers and not (winners & cited):
            return False, "Cited claim is the losing side of a conflict. The requirement follows the winning source."
        winner_claim_text = conflict.get("_winner_text", "")
        winner_nums = numbers_in(winner_claim_text)
        loser_nums = numbers_in(claim_text)
        req_nums = numbers_in(req_text)
        winner_only = (req_nums & winner_nums) - loser_nums
        loser_only = loser_nums - winner_nums
        if winner_only and loser_only:
            return False, "Cited claim is the losing side of a conflict. The requirement follows the winning source."
        winner_words = content_words(winner_claim_text)
        loser_words = content_words(claim_text)
        if winner_words & loser_words:
            continue
        loser_score = len(req_words & loser_words)
        winner_score = len(req_words & winner_words)
        if winner_score > loser_score:
            return False, "Cited claim is the losing side of a conflict. The requirement follows the winning source."
    return True, "Cited claim supports the requirement."


def check_citations(run: dict, spec: dict | None = None) -> list[dict]:
    spec = spec or run["stages"]["corrected_spec"]
    sources = load_sources(run)
    claims = claims_by_id(run)
    conflicts = deepcopy(((run.get("stages") or {}).get("conflicts") or {}).get("conflicts") or [])
    for conflict in conflicts:
        winners = list(conflict.get("winning_claim_ids") or [])
        if conflict.get("winning_claim_id") and conflict["winning_claim_id"] not in winners:
            winners.append(conflict["winning_claim_id"])
        winner_bits = []
        for winner_id in winners:
            winner = claims.get(winner_id)
            if winner:
                winner_bits.extend(
                    [winner.get("topic", ""), winner.get("claim", "")]
                    + [s.get("quote", "") for s in winner.get("sources") or []]
                )
        if winner_bits:
            conflict["_winner_text"] = " ".join(winner_bits)
    findings: list[dict] = []
    for req in spec.get("requirements") or []:
        ids = req.get("source_claim_ids") or []
        tagged = "[needs-" in (req.get("statement") or "")
        if not ids and not tagged and not (req.get("citations") or []):
            findings.append({
                "id": f"cite-missing-{req['id']}",
                "requirement_id": req["id"],
                "claim_id": "",
                "severity": "critical",
                "kind": "missing-citation",
                "message": f"{req['id']} has no citation and is not labelled as an assumption.",
            })
            continue
        for cid in ids:
            claim = claims.get(cid)
            if claim is None:
                findings.append({
                    "id": f"cite-unknown-{req['id']}-{cid}",
                    "requirement_id": req["id"],
                    "claim_id": cid,
                    "severity": "critical",
                    "kind": "unknown-claim",
                    "message": f"{req['id']} cites {cid}, which is not in this run.",
                })
                continue
            source_rows = claim.get("sources") or [{}]
            source = source_rows[0]
            for src in source_rows:
                quote = src.get("quote", "")
                source_file = src.get("source_file", "")
                if not quote_in_source(
                    quote,
                    sources.get(source_file, ""),
                    speaker=src.get("speaker") or "",
                    locator=src.get("locator") or "",
                ):
                    findings.append({
                        "id": f"quote-missing-{req['id']}-{cid}-{source_file}",
                        "requirement_id": req["id"],
                        "claim_id": cid,
                        "severity": "critical",
                        "kind": "quote-missing",
                        "message": f"{req['id']} cites {cid}, but the quote is not in {source_file}.",
                        "quote": quote,
                        "source_file": source_file,
                    })
            ok, reason = citation_supports(req, claim, conflicts)
            if not ok:
                findings.append({
                    "id": f"cite-support-{req['id']}-{cid}",
                    "requirement_id": req["id"],
                    "claim_id": cid,
                    "severity": "critical",
                    "kind": "citation-support",
                    "message": f"{req['id']} cites {cid}. {reason}",
                    "quote": source.get("quote", ""),
                    "speaker": source.get("speaker", ""),
                    "source_file": source.get("source_file", ""),
                    "locator": source.get("locator", ""),
                })
        for extra in req.get("citations") or []:
            extra_id = extra.get("claim_id") or ""
            extra_quote = extra.get("quote") or ""
            extra_file = extra.get("source_file") or ""
            extra_text = sources.get(extra_file, "")
            if extra_quote and not quote_in_source(extra_quote, extra_text):
                findings.append({
                    "id": f"cite-invented-{req['id']}-{extra_id or extra_file}",
                    "requirement_id": req["id"],
                    "claim_id": extra_id,
                    "severity": "critical",
                    "kind": "citation-support",
                    "message": f"{req['id']} has an invented secondary citation.",
                    "quote": extra_quote,
                    "source_file": extra_file,
                })
                continue
            if extra_id and extra_id in ids:
                continue
            if extra_id and extra_id not in claims:
                findings.append({
                    "id": f"cite-invented-{req['id']}-{extra_id}",
                    "requirement_id": req["id"],
                    "claim_id": extra_id,
                    "severity": "critical",
                    "kind": "citation-support",
                    "message": f"{req['id']} has an invented secondary citation {extra_id}.",
                    "quote": extra_quote,
                    "source_file": extra_file,
                })
    return findings


NUMBER_RE = re.compile(
    r"(\d[\d,]*)\s*(days?|hours?|minutes?|seconds?|months?|vnd|%|business days?|dollars?|euros?)?",
    re.I,
)
WORD_NUMBERS = {
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "ten": "10",
}


def numbers_in(text: str) -> set[str]:
    found = set()
    raw = text or ""
    for match in NUMBER_RE.finditer(raw):
        num = match.group(1).replace(",", "")
        unit = (match.group(2) or "").lower()
        found.add(f"{num} {unit}".strip())
        found.add(num)
    lowered = raw.lower()
    for word, num in WORD_NUMBERS.items():
        if re.search(rf"\b{word}\b", lowered):
            found.add(num)
            if "day" in lowered:
                found.add(f"{num} days")
    return found


def check_requirement_criteria(spec: dict) -> list[dict]:
    findings = []
    for req in spec.get("requirements") or []:
        stmt_nums = numbers_in(req.get("statement") or "")
        for i, ac in enumerate(req.get("acceptance_criteria") or []):
            ac_nums = numbers_in(ac)
            extra = {n for n in ac_nums if n.split()[0] not in {s.split()[0] for s in stmt_nums} and n.split()[0] not in {"1", "2", "3"}}
            # Flag a period that remains in the AC after the statement dropped it.
            stmt = (req.get("statement") or "").lower()
            if "90" in ac and "90" not in stmt:
                findings.append({
                    "id": f"ac-mismatch-{req['id']}-{i}",
                    "requirement_id": req["id"],
                    "severity": "critical",
                    "kind": "criteria-mismatch",
                    "message": f"{req['id']} acceptance criterion still uses 90 days after the requirement dropped that period.",
                })
            elif extra and any(tok in ac.lower() for tok in ("day", "hour", "vnd")):
                leftover = [n for n in extra if n.split()[0] not in stmt]
                if leftover and "needs-" not in stmt:
                    pass
    return findings


def current_spec(state: dict) -> dict:
    if state.get("spec"):
        return state["spec"]
    return state["run"]["stages"]["corrected_spec"]


DEFER_OPTION = "Defer. This blocks approval until the question is answered."

DISPLAY_QUESTIONS = {
    "Q1": ("When should approved claims be paid?", ["W1", "W2"]),
    "Q2": ("Which rule applies to small claims?", ["W4", "W5"]),
    "Q-R3": ("How should the spec describe e-KYC re-verification?", ["W6", "W7"]),
}

INSURANCE_OPTIONS = {
    "Q1": ["Keep the 48-hour policy", DEFER_OPTION],
    "Q2": ["Keep human review", "Use recorded auto-approval", DEFER_OPTION],
    "Q-R3": [
        "Drop the 90-day period and keep re-verification as an assumption",
        DEFER_OPTION,
    ],
}

SUPPORT_OPTIONS = {
    "Q1": ["Keep the 4-hour policy", "Use the one-business-day practice", DEFER_OPTION],
}

RECORDED_RESULTS = {
    "Q1": {
        "Keep the 48-hour policy": "Recorded result: approved claims stay on the 48-hour policy.",
        "Keep the written policy": "Recorded result: approved claims stay on the 48-hour policy.",
    },
    "Q2": {
        "Keep human review": "Recorded result: every claim needs a human adjuster before payout.",
        "Keep the written policy": "Recorded result: every claim needs a human adjuster before payout.",
        "Use recorded auto-approval": "Recorded result: small claims that pass triage are auto-approved.",
    },
    "Q-R3": {
        "Drop the 90-day period and keep re-verification as an assumption": (
            "Recorded result: the 90-day period is dropped. Re-verification stays an assumption."
        ),
    },
    "support-Q1": {
        "Keep the 4-hour policy": "Recorded result: the first reply stays within 4 hours.",
        "Use the one-business-day practice": "Recorded result: the first reply follows the one-business-day practice.",
    },
}


NONE_BECAUSE_PREFIX = "None, because"


def is_none_because(choice: str | None) -> bool:
    text = (choice or "").strip()
    return text.lower().startswith("none, because") and len(text) > len(NONE_BECAUSE_PREFIX)


def _question_covers_requirement(question: dict, requirement_id: str) -> bool:
    qid = question.get("id") or ""
    if requirement_id and qid in {requirement_id, f"Q-{requirement_id}"}:
        return True
    blob = " ".join(str(question.get(key) or "") for key in ("id", "text", "source_text"))
    return bool(requirement_id) and re.search(
        rf"(^|[^A-Za-z0-9]){re.escape(requirement_id)}([^A-Za-z0-9]|$)",
        blob,
    ) is not None


def unsourced_requirement_questions(spec: dict, existing: list[dict] | None = None) -> list[dict]:
    existing = existing or []
    questions = []
    for req in spec.get("requirements") or []:
        requirement_id = req.get("id") or ""
        if not requirement_id or req.get("source_claim_ids"):
            continue
        if any(_question_covers_requirement(question, requirement_id) for question in existing):
            continue
        title = req.get("title") or requirement_id
        questions.append({
            "id": f"Q-{requirement_id}",
            "text": f"{requirement_id} {title} has no source claim.",
            "source_text": req.get("statement") or "",
            "quote_ids": [],
            "options": ["Keep this requirement as an assumption", DEFER_OPTION],
            "none_because": True,
            "requirement_id": requirement_id,
        })
    return questions


def open_questions(run: dict, spec: dict | None = None) -> list[dict]:
    decisions = (
        ((run.get("stages") or {}).get("debate") or {}).get("arbiter") or {}
    ).get("unresolved_human_decisions") or []
    pack = (run.get("meta") or {}).get("evidence_pack") or "andigi"
    questions = []
    for i, text in enumerate(decisions):
        qid = f"Q{i+1}"
        if pack == "support":
            title = "Which reply time should the spec use?"
            options = list(SUPPORT_OPTIONS["Q1"])
            quote_ids = ["W3", "W4"]
        elif pack in {"andigi", "insurance"} or not pack:
            title, quote_ids = DISPLAY_QUESTIONS.get(qid, (text, []))
            options = list(INSURANCE_OPTIONS.get(qid, [DEFER_OPTION]))
        else:
            clarify = ((run.get("stages") or {}).get("clarify") or [])
            recorded = next((item for item in clarify if item.get("question") == text), None)
            if recorded:
                title = recorded.get("question") or text
                quote_ids = []
                options = list(recorded.get("options") or [DEFER_OPTION])
                qid = recorded.get("id") or qid
            else:
                title, quote_ids, options = text, [], [DEFER_OPTION]
        questions.append({
            "id": qid,
            "text": title,
            "source_text": text,
            "quote_ids": quote_ids,
            "options": options,
        })
    if pack in {"andigi", "insurance"} or not pack:
        title, quote_ids = DISPLAY_QUESTIONS["Q-R3"]
        questions.append({
            "id": "Q-R3",
            "text": title,
            "source_text": "The sources do not state a 90-day e-KYC period.",
            "quote_ids": quote_ids,
            "options": list(INSURANCE_OPTIONS["Q-R3"]),
        })
    scored = spec if spec is not None else ((run.get("stages") or {}).get("corrected_spec") or {})
    questions.extend(unsourced_requirement_questions(scored, questions))
    return questions


def recorded_result(question_id: str, choice: str, pack: str = "") -> str:
    if pack == "support" and question_id == "Q1":
        return (RECORDED_RESULTS.get("support-Q1") or {}).get(choice, "")
    sample_id = {
        "northwind": "northwind",
        "northwind-rebalance": "rebalance",
        "northwind-graduation": "graduation",
    }.get(pack)
    if sample_id:
        run = load_bundled_run(sample_id)
        for item in (run.get("stages") or {}).get("clarify") or []:
            if item.get("id") == question_id and item.get("answer") == choice:
                return item.get("recorded_result") or ""
        return ""
    return (RECORDED_RESULTS.get(question_id) or {}).get(choice, "")


def answer_matches_spec(spec: dict, question_id: str, choice: str, pack: str = "") -> bool:
    """True when the current spec text agrees with the chosen clarify answer."""
    if is_defer_choice(choice) or not choice:
        return False
    reqs = {req["id"]: req for req in spec.get("requirements") or []}
    if pack == "support" and question_id == "Q1":
        text = (reqs.get("R3") or {}).get("statement", "").lower()
        if choice == "Keep the 4-hour policy":
            return "4 hours" in text
        if choice == "Use the one-business-day practice":
            return "one business day" in text
        return False
    insurance_pack = pack in {"", "andigi", "insurance"}
    if insurance_pack and question_id == "Q1" and choice in {"Keep the 48-hour policy", "Keep the written policy"}:
        blob = json.dumps(spec, ensure_ascii=False).lower()
        return "48 hours" in blob or "48-hour" in blob
    if insurance_pack and question_id == "Q2" and choice in {"Keep human review", "Keep the written policy"}:
        text = (reqs.get("R2") or {}).get("statement", "").lower()
        return "human adjuster" in text and "auto-approved" not in text
    if insurance_pack and question_id == "Q2" and choice == "Use recorded auto-approval":
        text = (reqs.get("R2") or {}).get("statement", "").lower()
        return "auto-approved instantly" in text
    if insurance_pack and question_id == "Q-R3" and choice == "Drop the 90-day period and keep re-verification as an assumption":
        statement = (reqs.get("R3") or {}).get("statement", "")
        return "90" not in statement and "[needs-compliance-input]" in statement
    if pack == "northwind":
        if question_id == "Q1" and choice == "Keep the reviewer approval rule and list the backup approver as an open owner decision":
            blob = json.dumps(spec, ensure_ascii=False).lower()
            return "backup approver" in blob and "reviewer approves every suspension" in blob
        if question_id == "Q2" and choice == "Keep the written runbook":
            text = (reqs.get("R2") or {}).get("statement", "").lower()
            return "reviewer approves every suspension" in text and "suspended automatically" not in text
        if question_id == "Q3" and choice == "Drop the 12-hour deadline and keep the decision record as an assumption":
            statement = (reqs.get("R5") or {}).get("statement", "")
            return "12" not in statement and "[needs-owner-input]" in statement
        return False
    if pack == "northwind-rebalance":
        if question_id == "Q1" and choice == "Keep the written runbook":
            text = (reqs.get("R2") or {}).get("statement", "").lower()
            return "marketplace operator approves" in text and "automatically" not in text
        return False
    if pack == "northwind-graduation":
        if question_id == "Q1" and choice == "Leave the limit as an open owner decision":
            blob = json.dumps(spec, ensure_ascii=False).lower()
            return "negative operator feedback" in blob
        if question_id == "Q2" and choice == "Keep the written policy":
            text = (reqs.get("R2") or {}).get("statement", "").lower()
            return "ops sponsor" in text and "product lead" not in text
        return False
    return False


def is_defer_choice(choice: str | None) -> bool:
    return bool(choice) and str(choice).startswith("Defer")


def question_status(question: dict, answers: dict, deferred: dict) -> str:
    qid = question.get("id") or ""
    if qid in deferred:
        return "deferred"
    choice = answers.get(qid)
    if is_defer_choice(choice):
        return "deferred"
    if not choice:
        return "unanswered"
    options = question.get("options") or []
    if options and choice not in options:
        return "invalid"
    return "answered"


def approval_blockers(state: dict) -> list[str]:
    run = state["run"]
    spec = current_spec(state)
    blockers: list[str] = []
    grade = ((run.get("stages") or {}).get("grade_round2") or {})
    findings = grade.get("findings") or []
    resolved = set(state.get("resolved_findings") or [])
    for finding in findings:
        if finding.get("priority") == "P0" and finding.get("id") not in resolved:
            blockers.append(f"Critical finding {finding['id']}: {finding.get('description', '')}")
    try:
        from engine.gates import run_gates

        for hit in run_gates(run, spec):
            blockers.append(hit.message)
    except ImportError:
        pass
    try:
        from engine.trust import layer2_blockers

        blockers.extend(layer2_blockers(run, spec))
    except ImportError:
        pass
    confirmed = state.get("confirmed_assumptions") or {}
    for req in spec.get("requirements") or []:
        if "[needs-" in (req.get("statement") or "") and req["id"] not in confirmed:
            blockers.append(f"{req['id']} assumption is not confirmed.")
    answers = state.get("answers") or {}
    deferred = state.get("deferred") or {}
    for question in open_questions(run, spec):
        qid = question["id"]
        if qid in deferred:
            info = deferred[qid]
            if not info.get("owner") or not info.get("due"):
                blockers.append(f"{qid} is deferred and needs an owner and a due date.")
            else:
                blockers.append(f"{qid} is deferred.")
        elif is_none_because(answers.get(qid)):
            continue
        elif not answers.get(qid):
            blockers.append(f"{qid} is unanswered: {question['text']}")
        elif is_defer_choice(answers.get(qid)):
            blockers.append(f"{qid} is deferred.")
        elif answers.get(qid) not in question["options"]:
            blockers.append(f"{question['text']} Choose an available answer.")
    card = state.get("model_card") or {}
    if card.get("blocks_approval"):
        blockers.append("Writer and judge are the same family. Approval stays blocked.")
    # Unique, stable order
    seen = set()
    ordered = []
    for item in blockers:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def content_hash(spec: dict) -> str:
    payload = json.dumps(spec, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def _requirement(spec: dict, requirement_id: str) -> dict | None:
    for req in spec.get("requirements") or []:
        if req.get("id") == requirement_id:
            return req
    return None


def apply_recorded_answer(state: dict, question_id: str, choice: str) -> dict:
    """Apply the recorded sample result for one clarify option. No model call."""
    if is_defer_choice(choice) or not choice:
        return state
    spec = deepcopy(current_spec(state))
    pack = ((state.get("run") or {}).get("meta") or {}).get("evidence_pack") or "andigi"
    changed = False
    insurance_pack = pack in {"andigi", "insurance"}

    if pack == "support" and question_id == "Q1":
        req = _requirement(spec, "R3")
        if req is None:
            return state
        if choice == "Keep the 4-hour policy":
            req["statement"] = "Every new ticket receives a first reply within 4 hours."
            req["acceptance_criteria"] = [
                "Given a new ticket, when 4 hours pass, then a first reply has been sent."
            ]
            req["source_claim_ids"] = ["W3"]
            changed = True
        elif choice == "Use the one-business-day practice":
            req["statement"] = "Every new ticket receives a first reply within one business day."
            req["acceptance_criteria"] = [
                "Given a new ticket, when one business day passes, then a first reply has been sent."
            ]
            req["source_claim_ids"] = ["W4"]
            changed = True

    if insurance_pack and question_id == "Q1" and choice in {"Keep the 48-hour policy", "Keep the written policy"}:
        req = _requirement(spec, "R2")
        if req is not None and "48 hours" not in (req.get("statement") or ""):
            req["statement"] = (req.get("statement") or "").rstrip(".") + " Approved claims are paid within 48 hours of approval."
            changed = True
        migration = _requirement(spec, "MR1")
        if migration is not None:
            migration["statement"] = (
                "Update PAYOUT_SLA_HOURS in code to 48 to align with policy, "
                "ensuring migration to handle existing claims."
            )
            changed = True

    if insurance_pack and question_id == "Q2" and choice in {"Keep human review", "Keep the written policy"}:
        req = _requirement(spec, "R2")
        if req is not None:
            req["title"] = "Human review for every claim"
            req["statement"] = (
                "Every claim is reviewed by a licensed human adjuster before any payout decision is issued. "
                "Approved claims are paid within 48 hours of approval."
            )
            req["acceptance_criteria"] = [
                "Given any claim, when a payout decision is issued, then a licensed human adjuster has recorded that decision.",
                "Given an approved claim, when disbursement runs, then the payout is paid within 48 hours of approval.",
            ]
            req["source_claim_ids"] = ["W4", "W1"]
            changed = True

    if insurance_pack and question_id == "Q2" and choice == "Use recorded auto-approval":
        req = _requirement(spec, "R2")
        if req is not None:
            req["title"] = "Instant auto-approval for low-value claims"
            req["statement"] = (
                "Claims under 5,000,000 VND with a passing triage score and no fraud flag "
                "are auto-approved instantly, and the system must disburse the payout within 48 hours of approval."
            )
            req["acceptance_criteria"] = [
                "Given a claim under 5,000,000 VND with triage score above the threshold and no fraud flag, "
                "when triage completes, then the claim is approved without human review.",
                "Given an approved claim, when disbursement runs, then the payout must be processed within 48 hours.",
            ]
            req["source_claim_ids"] = ["W5", "W1"]
            changed = True

    if insurance_pack and question_id == "Q-R3" and choice == "Drop the 90-day period and keep re-verification as an assumption":
        req = _requirement(spec, "R3")
        if req is not None:
            req["statement"] = (
                "[needs-compliance-input] Customer e-KYC data must be re-verified "
                "when a risk indicator triggers it, and claims from customers with "
                "expired verification are held until re-verification completes."
            )
            req["acceptance_criteria"] = [
                "Given a customer whose e-KYC verification is expired after a risk indicator, "
                "when they file a claim, then the claim is held in status review until re-verification completes."
            ]
            changed = True
        resolved = set(state.get("resolved_findings") or [])
        resolved.add("F3")
        state["resolved_findings"] = sorted(resolved)

    if changed:
        state["spec"] = spec
        state["spec_approval"] = None
        state["plan_approval"] = None
        state["task_approval"] = None
        confirmed = dict(state.get("confirmed_assumptions") or {})
        for req in spec.get("requirements") or []:
            if req["id"] in confirmed and "[needs-" not in (req.get("statement") or ""):
                confirmed.pop(req["id"], None)
        state["confirmed_assumptions"] = confirmed
    return state


def assumption_requirements(spec: dict) -> list[dict]:
    return [
        req for req in spec.get("requirements") or []
        if "[needs-" in (req.get("statement") or "")
    ]


def resolve_assumption(state: dict, requirement_id: str, action: str, claim_id: str = "") -> dict:
    """Confirm, source, or remove one assumption. No model call. No default action."""
    spec = deepcopy(current_spec(state))
    req = _requirement(spec, requirement_id)
    if req is None:
        return state
    confirmed = dict(state.get("confirmed_assumptions") or {})
    if action == "confirm":
        confirmed[requirement_id] = {"action": "confirm"}
    elif action == "source":
        claims = claims_by_id(state["run"])
        claim = claims.get(claim_id)
        if not claim:
            return state
        source = (claim.get("sources") or [{}])[0]
        sources = load_sources(state["run"])
        if not quote_in_source(
            source.get("quote", ""),
            sources.get(source.get("source_file", ""), ""),
            speaker=source.get("speaker") or "",
            locator=source.get("locator") or "",
        ):
            return state
        req["source_claim_ids"] = [claim_id]
        req["statement"] = (req.get("statement") or "").replace("[needs-compliance-input]", "").replace("[needs-dev-input]", "").strip()
        confirmed.pop(requirement_id, None)
    elif action == "remove":
        spec["requirements"] = [item for item in spec.get("requirements") or [] if item.get("id") != requirement_id]
        confirmed.pop(requirement_id, None)
    else:
        return state
    state["spec"] = spec
    state["confirmed_assumptions"] = confirmed
    state["spec_approval"] = None
    state["plan_approval"] = None
    state["task_approval"] = None
    return state


def apply_insurance_corrections(state: dict) -> dict:
    spec = deepcopy(current_spec(state))
    mapping = {
        "R1": ["W14"],
        "R2": ["W1", "W5"],
        "R3": [],
        "R4": ["W9", "W10", "W11"],
        "R5": [],
        "R6": ["W4", "W12"],
        "MR1": ["W1", "W3"],
    }
    for req in spec["requirements"]:
        if req["id"] == "R2" and "human adjuster" in (req.get("statement") or "").lower() and "auto-approved" not in (req.get("statement") or "").lower():
            req["source_claim_ids"] = ["W4", "W1"]
        elif req["id"] in mapping:
            req["source_claim_ids"] = mapping[req["id"]]
        if req["id"] == "R3":
            req["statement"] = (
                "[needs-compliance-input] Customer e-KYC data must be re-verified "
                "when a risk indicator triggers it, and claims from customers with "
                "expired verification are held until re-verification completes."
            )
            req["acceptance_criteria"] = [
                "Given a customer whose e-KYC verification is expired after a risk indicator, "
                "when they file a claim, then the claim is held in status review until re-verification completes."
            ]
        if req["id"] == "R5":
            req["statement"] = (
                "[needs-dev-input] Triage session tokens are stored in a session store "
                "with a 30-minute TTL to keep the FNOL flow stateless across app restarts."
            )
    state["spec"] = spec
    resolved = set(state.get("resolved_findings") or [])
    resolved.add("F3")
    state["resolved_findings"] = sorted(resolved)
    return state


def apply_support_corrections(state: dict) -> dict:
    spec = deepcopy(current_spec(state))
    for req in spec["requirements"]:
        if req["id"] == "R1":
            req["source_claim_ids"] = ["W1"]
        if req["id"] == "R2":
            req["source_claim_ids"] = ["W2"]
    state["spec"] = spec
    return state


def generate_plan(spec: dict) -> list[dict]:
    items = []
    for i, req in enumerate(spec.get("requirements") or [], start=1):
        items.append({
            "id": f"P{i}",
            "title": f"Build {req['title']}",
            "requirement_ids": [req["id"]],
            "detail": req["statement"],
            "risk": "Wrong source or missed acceptance criterion.",
        })
    items.append({
        "id": f"P{len(items)+1}",
        "title": "Roll out behind a flag and keep a rollback",
        "requirement_ids": [r["id"] for r in spec.get("requirements") or []],
        "detail": "Ship the approved requirements, watch the acceptance tests, and roll back if a check fails.",
        "risk": "A partial rollout hides a failed requirement.",
    })
    return items


def plan_coverage(spec: dict, plan: list[dict]) -> list[str]:
    req_ids = {r["id"] for r in spec.get("requirements") or []}
    covered = set()
    problems = []
    for item in plan:
        links = item.get("requirement_ids") or []
        if not links:
            problems.append(f"{item['id']} supports no requirement.")
        for rid in links:
            if rid not in req_ids:
                problems.append(f"{item['id']} links unknown requirement {rid}.")
            covered.add(rid)
    missing = sorted(req_ids - covered)
    for rid in missing:
        problems.append(f"{rid} is missing from the plan.")
    return problems


def generate_tasks(spec: dict, plan: list[dict]) -> list[dict]:
    tasks = []
    prev = None
    n = 1
    for req in spec.get("requirements") or []:
        plan_item = next((p for p in plan if req["id"] in (p.get("requirement_ids") or [])), None)
        for j, ac in enumerate(req.get("acceptance_criteria") or [], start=1):
            task_id = f"T{n}"
            tasks.append({
                "id": task_id,
                "title": f"{req['id']} criterion {j}",
                "requirement_id": req["id"],
                "plan_id": (plan_item or {}).get("id", ""),
                "acceptance_criterion": ac,
                "test": f"Test {req['id']}-{j}: {ac}",
                "depends_on": [prev] if prev else [],
                "owner_role": "engineer",
                "size": "S",
            })
            prev = task_id
            n += 1
    return tasks


def task_coverage(spec: dict, tasks: list[dict]) -> list[str]:
    problems = []
    expected = []
    for req in spec.get("requirements") or []:
        for ac in req.get("acceptance_criteria") or []:
            expected.append((req["id"], ac))
    have = {(t.get("requirement_id"), t.get("acceptance_criterion")) for t in tasks}
    for pair in expected:
        if pair not in have:
            problems.append(f"No task for {pair[0]}: {pair[1]}")
        else:
            match = next(t for t in tasks if (t.get("requirement_id"), t.get("acceptance_criterion")) == pair)
            if not match.get("test"):
                problems.append(f"{match['id']} has no test.")
    ids = [t["id"] for t in tasks]
    graph = {t["id"]: list(t.get("depends_on") or []) for t in tasks}
    visiting, seen = set(), set()

    def walk(node: str) -> bool:
        if node in visiting:
            return True
        if node in seen:
            return False
        visiting.add(node)
        for dep in graph.get(node, []):
            if dep not in graph or walk(dep):
                return True
        visiting.remove(node)
        seen.add(node)
        return False

    if any(walk(i) for i in ids):
        problems.append("Task dependencies contain a cycle.")
    return problems


def spec_markdown(spec: dict, run: dict, approval: dict | None) -> str:
    claims = claims_by_id(run)
    status = "Approved" if approval else "Draft"
    lines = [
        f"# {spec.get('feature_name', 'Spec')}",
        "",
        f"Status: {status}",
    ]
    if approval:
        lines += [
            f"Reviewer: {approval.get('reviewer', '')}",
            f"Version: {approval.get('version_id', '')}",
            f"Content hash: {approval.get('content_hash', '')}",
        ]
    lines += ["", spec.get("summary", ""), "", "## Requirements"]
    for req in spec.get("requirements") or []:
        lines += ["", f"### {req['id']} {req['title']}", "", req["statement"], ""]
        for ac in req.get("acceptance_criteria") or []:
            lines.append(f"- {ac}")
        ids = req.get("source_claim_ids") or []
        if not ids:
            lines.append("- Source: assumption")
        for cid in ids:
            claim = claims.get(cid) or {}
            source = (claim.get("sources") or [{}])[0]
            quote = source.get("quote", "")
            lines.append(
                f"- Source {cid}: \"{quote}\" ({source.get('speaker') or 'document'}, "
                f"{source.get('source_file', '')} {source.get('locator', '')})".rstrip()
            )
    lines += ["", "## Out of scope"]
    for item in spec.get("out_of_scope") or []:
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def plan_markdown(plan: list[dict], approval: dict | None) -> str:
    status = "Approved" if approval else "Draft"
    lines = ["# Plan", "", f"Status: {status}", ""]
    for item in plan:
        lines += [
            f"## {item['id']} {item['title']}",
            "",
            item.get("detail", ""),
            f"Requirements: {', '.join(item.get('requirement_ids') or [])}",
            f"Risk: {item.get('risk', '')}",
            "",
        ]
    return "\n".join(lines)


def tasks_markdown(tasks: list[dict], approval: dict | None) -> str:
    status = "Approved" if approval else "Draft"
    lines = ["# Tasks", "", f"Status: {status}", ""]
    for task in tasks:
        deps = ", ".join(task.get("depends_on") or []) or "none"
        lines += [
            f"## {task['id']} {task['title']}",
            "",
            f"Requirement: {task.get('requirement_id')}",
            f"Depends on: {deps}",
            f"Acceptance criterion: {task.get('acceptance_criterion')}",
            f"Test: {task.get('test')}",
            "",
        ]
    return "\n".join(lines)


def _suffix_allowed(name: str) -> bool:
    lowered = name.lower()
    return any(lowered.endswith(suffix) for suffix in ALLOWED_SUFFIXES)


def validate_upload(name: str, raw: bytes) -> str | None:
    if not _suffix_allowed(name):
        return f"{name} is not an allowed file type. Use md, txt, sql, py, or json."
    if raw is None or len(raw) == 0:
        return "This file is empty. Upload a transcript with at least one speaker turn."
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return f"Save {name} as UTF-8 and upload it again."
    if not text.strip():
        return "This file is empty. Upload a transcript with at least one speaker turn."
    if len(text) > MAX_UPLOAD_CHARS:
        return f"{name} is over 100,000 characters. Split the file and upload it again."
    return None


def validate_uploads(files: list[tuple[str, bytes]], paste: str = "") -> str | None:
    total = len(paste or "")
    for name, raw in files:
        if not _suffix_allowed(name):
            return f"{name} is not an allowed file type. Use md, txt, sql, py, or json."
        if raw is None:
            return f"{name} is empty. Upload a transcript with at least one speaker turn."
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return f"Save {name} as UTF-8 and upload it again."
        if not text.strip():
            return "This file is empty. Upload a transcript with at least one speaker turn."
        total += len(text)
    if total > MAX_UPLOAD_CHARS:
        return "These files and the pasted text are over 100,000 characters together. Remove some text and try again."
    if not files and not (paste or "").strip():
        return "Add a file or paste text."
    return None


def validate_claim(amount, description: str) -> dict[str, str]:
    errors: dict[str, str] = {}
    try:
        value = float(amount)
    except (TypeError, ValueError):
        value = 0
    if value < 1:
        errors["amount"] = "Enter an amount of at least 1 VND."
    text = description or ""
    if not text.strip():
        errors["description"] = "Enter a description."
    elif len(text) > MAX_DESCRIPTION_CHARS:
        errors["description"] = "Keep the description to 1,000 characters or fewer."
    return errors


def save_uploads_temporarily(files: list[tuple[str, bytes]]) -> tuple[Path | None, str | None]:
    folder = Path(tempfile.mkdtemp(prefix="ke-upload-"))
    try:
        err = validate_uploads(files)
        if err:
            shutil.rmtree(folder, ignore_errors=True)
            return None, err
        for name, raw in files:
            (folder / Path(name).name).write_bytes(raw)
        return folder, None
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def cleanup_folder(folder: Path | None) -> None:
    if folder is not None:
        shutil.rmtree(folder, ignore_errors=True)


PRESETS = {
    "Clean claim under 5M": {
        "amount": 3_800_000,
        "description": "rear fender dent from parking incident",
        "photo": True,
        "policy": "active",
        "precondition": True,
    },
    "Fraud keyword": {
        "amount": 4_200_000,
        "description": "staged collision with witness statement",
        "photo": True,
        "policy": "active",
        "precondition": True,
    },
    "Lapsed policy": {
        "amount": 2_000_000,
        "description": "water damage from roof leak",
        "photo": True,
        "policy": "lapsed",
        "precondition": True,
    },
    "High-value 8M": {
        "amount": 8_000_000,
        "description": "engine damage after flood",
        "photo": True,
        "policy": "active",
        "precondition": True,
    },
}
