"""Typed writer output. One schema for the prompt, Gemini, and reply validation."""

from __future__ import annotations

CITATION_SCHEMA = {
    "type": "object",
    "required": ["claim_id", "source_file", "quote"],
    "properties": {
        "claim_id": {"type": "string"},
        "source_file": {"type": "string"},
        "locator": {"type": "string"},
        "quote": {"type": "string"},
    },
}

CRITERION_SCHEMA = {
    "type": "object",
    "required": ["given", "when", "then"],
    "properties": {
        "given": {"type": "string"},
        "when": {"type": "string"},
        "then": {"type": "string"},
    },
}

REQUIREMENT_SCHEMA = {
    "type": "object",
    "required": [
        "id",
        "title",
        "statement",
        "acceptance_criteria",
        "source_claim_ids",
        "citations",
    ],
    "properties": {
        "id": {"type": "string"},
        "title": {"type": "string"},
        "statement": {"type": "string"},
        "acceptance_criteria": {"type": "array", "items": CRITERION_SCHEMA},
        "source_claim_ids": {"type": "array", "items": {"type": "string"}},
        "citations": {"type": "array", "items": CITATION_SCHEMA},
    },
}

OPEN_QUESTION_SCHEMA = {
    "type": "object",
    "required": ["id", "text"],
    "properties": {
        "id": {"type": "string"},
        "text": {"type": "string"},
    },
}

WRITER_OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["requirements", "citations", "open_questions"],
    "properties": {
        "requirements": {"type": "array", "items": REQUIREMENT_SCHEMA},
        "citations": {"type": "array", "items": CITATION_SCHEMA},
        "open_questions": {"type": "array", "items": OPEN_QUESTION_SCHEMA},
    },
}


def gemini_schema(schema: dict | None = None) -> dict:
    raw = schema or WRITER_OUTPUT_SCHEMA
    converted = {}
    if "type" in raw:
        converted["type"] = str(raw["type"]).upper()
    if "required" in raw:
        converted["required"] = list(raw["required"])
    if "properties" in raw:
        converted["properties"] = {
            key: gemini_schema(value) for key, value in raw["properties"].items()
        }
    if "items" in raw:
        converted["items"] = gemini_schema(raw["items"])
    return converted


def _is_str(value) -> bool:
    return isinstance(value, str)


def _nonempty_str(value) -> bool:
    return _is_str(value) and bool(value.strip())


def _citation_errors(value, path: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{path} must be an object"]
    errors = []
    for key in ("claim_id", "source_file", "quote"):
        if key not in value:
            errors.append(f"{path}.{key} is missing")
        elif not _is_str(value[key]):
            errors.append(f"{path}.{key} must be a string")
    if "locator" in value and not _is_str(value["locator"]):
        errors.append(f"{path}.locator must be a string")
    return errors


def _criterion_errors(value, path: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{path} must be an object with given, when, and then"]
    errors = []
    for key in ("given", "when", "then"):
        if key not in value:
            errors.append(f"{path}.{key} is missing")
        elif not _nonempty_str(value[key]):
            errors.append(f"{path}.{key} must be a non-empty string")
    return errors


def criterion_sentence(item) -> str:
    given = str(item.get("given") or "").strip()
    when = str(item.get("when") or "").strip()
    then = str(item.get("then") or "").strip()
    return f"Given {given}, when {when}, then {then}."


def scored_writer_spec(payload: dict) -> dict:
    requirements = []
    for req in payload.get("requirements") or []:
        row = dict(req)
        row["acceptance_criteria"] = [
            criterion_sentence(item) for item in (req.get("acceptance_criteria") or [])
        ]
        requirements.append(row)
    return {
        "feature_name": payload.get("feature_name") or "",
        "summary": payload.get("summary") or "",
        "out_of_scope": list(payload.get("out_of_scope") or []),
        "requirements": requirements,
        "citations": list(payload.get("citations") or []),
        "open_questions": list(payload.get("open_questions") or []),
    }


def validate_writer_output(payload, required_ids: list[str] | None = None) -> list[str]:
    if not isinstance(payload, dict):
        return ["writer output must be an object"]
    errors = []
    for key in WRITER_OUTPUT_SCHEMA["required"]:
        if key not in payload:
            errors.append(f"{key} is missing")
    requirements = payload.get("requirements")
    present_ids = set()
    if "requirements" in payload:
        if not isinstance(requirements, list) or not requirements:
            errors.append("requirements must be a non-empty list of objects")
        else:
            for index, req in enumerate(requirements):
                path = f"requirements[{index}]"
                if not isinstance(req, dict):
                    errors.append(f"{path} must be an object")
                    continue
                for key in REQUIREMENT_SCHEMA["required"]:
                    if key not in req:
                        errors.append(f"{path}.{key} is missing")
                for key in ("id", "title", "statement"):
                    if key in req and not _is_str(req[key]):
                        errors.append(f"{path}.{key} must be a string")
                if _is_str(req.get("id")) and req.get("id"):
                    present_ids.add(req["id"])
                if "source_claim_ids" in req and (
                    not isinstance(req["source_claim_ids"], list)
                    or not all(_is_str(item) for item in req["source_claim_ids"])
                ):
                    errors.append(f"{path}.source_claim_ids must be a list of strings")
                if "acceptance_criteria" in req:
                    criteria = req["acceptance_criteria"]
                    if not isinstance(criteria, list) or not criteria:
                        errors.append(
                            f"{path}.acceptance_criteria must be a non-empty list of given, when, and then objects"
                        )
                    else:
                        for criterion_index, criterion in enumerate(criteria):
                            errors.extend(
                                _criterion_errors(
                                    criterion,
                                    f"{path}.acceptance_criteria[{criterion_index}]",
                                )
                            )
                if "citations" in req:
                    if not isinstance(req["citations"], list):
                        errors.append(f"{path}.citations must be a list of objects")
                    else:
                        for cite_index, citation in enumerate(req["citations"]):
                            errors.extend(_citation_errors(citation, f"{path}.citations[{cite_index}]"))
    if required_ids:
        for req_id in required_ids:
            if req_id not in present_ids:
                errors.append(f"requirement id {req_id} is missing")
    citations = payload.get("citations")
    if "citations" in payload:
        if not isinstance(citations, list):
            errors.append("citations must be a list of objects")
        else:
            for index, citation in enumerate(citations):
                errors.extend(_citation_errors(citation, f"citations[{index}]"))
    questions = payload.get("open_questions")
    if "open_questions" in payload:
        if not isinstance(questions, list):
            errors.append("open_questions must be a list of objects")
        else:
            for index, question in enumerate(questions):
                path = f"open_questions[{index}]"
                if not isinstance(question, dict):
                    errors.append(f"{path} must be an object")
                    continue
                for key in ("id", "text"):
                    if key not in question:
                        errors.append(f"{path}.{key} is missing")
                    elif not _is_str(question[key]):
                        errors.append(f"{path}.{key} must be a string")
    return errors
