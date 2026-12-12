"""Translate a prompt into reviewable rules. Only the prompt goes to the chosen local model."""

import json
import re

import httpx
from pydantic import ValidationError

from djlib.domain.contracts import Contract
from djlib.domain.errors import AppError
from djlib.domain.playlist_rules import PlaylistPrompt, PlaylistRules


class Interpretation(Contract):
    rules: PlaylistRules | None
    clarification: str | None


def interpret(request: PlaylistPrompt) -> PlaylistRules:
    if request.model is None:
        try:
            return simple_prompt(request.prompt)
        except ValidationError as exc:
            raise AppError(
                "PLAYLIST_RULE_INVALID",
                "Use 1–1000 songs and a rising BPM range between 20 and 400.",
            ) from exc

    schema = Interpretation.model_json_schema()
    instruction = (
        "Translate the DJ's request into catalog filters. Return rules and a null clarification. "
        "For unsupported requests return null rules and a short clarification. "
        "Never silently discard a constraint. Use only requested filters. Genre, tag, key and "
        "set_role are exact metadata labels. Energy is a saved rating from 1 to 10. "
        "Use a BPM range only when requested. Ascending BPM is the default. "
        "Only use the following JSON schema: " + json.dumps(schema)
    )
    try:
        with httpx.Client(trust_env=False, timeout=90) as client:
            response = client.post(
                "http://127.0.0.1:11434/api/chat",
                json={
                    "model": request.model,
                    "stream": False,
                    "format": schema,
                    "options": {"temperature": 0},
                    "messages": [
                        {"role": "system", "content": instruction},
                        {"role": "user", "content": request.prompt},
                    ],
                },
            )
            response.raise_for_status()
        reply = Interpretation.model_validate_json(response.json()["message"]["content"])
    except httpx.HTTPError as exc:
        raise AppError(
            "PLAYLIST_MODEL_UNAVAILABLE",
            "Check that Ollama is running locally and the chosen model is installed.",
        ) from exc
    except (KeyError, TypeError, ValueError, ValidationError) as exc:
        raise AppError(
            "PLAYLIST_MODEL_INVALID",
            "The model returned invalid rules. Rephrase the request and preview again.",
        ) from exc
    if reply.clarification or reply.rules is None:
        raise AppError("PLAYLIST_CLARIFICATION", reply.clarification or "Specify playlist filters.")
    return reply.rules


def simple_prompt(prompt: str) -> PlaylistRules:
    """A deliberately small offline grammar. Never silently drop unknown qualifiers."""
    text = " ".join(prompt.casefold().rstrip(".").split())
    if not text:
        raise AppError("PLAYLIST_PROMPT_UNSUPPORTED", "Describe a playlist or a sort order.")
    text = re.sub(
        r"^(?:make|build|create|give)(?: me)? (?:a |an )?(?:playlist|crate)"
        r"(?: (?:of|with))?(?: +|$)",
        "",
        text,
    )
    # "Sort my house tracks by BPM" and "house tracks sorted by BPM"
    # should resolve to the same filters.
    text = re.sub(
        r"^(?:sort|order) (?:my )?(.+? (?:tracks|songs)|tracks|songs) by "
        r"(?=(?:bpm|energy|artist|title|key)\b)",
        r"\1 sorted by ",
        text,
    )
    rules = {}
    sort = re.search(
        r"(?:^|[ ,]+)(?:sort(?:ed)?|order(?:ed)?) by (bpm|energy|artist|title|key)"
        r"(?: (?:from )?(ascending|descending|low to high|high to low|lowest to highest|"
        r"highest to lowest|fastest first|slowest first))?$",
        text,
    )
    if sort:
        rules.update(
            sort_by=sort[1],
            descending=sort[2]
            in {"descending", "high to low", "highest to lowest", "fastest first"},
        )
        text = text[: sort.start()].strip(" ,")
    tempo = re.search(
        r"(?:^|[ ,]+)(?:(?:from|between|at) )?(\d+(?:\.\d+)?)"
        r"(?:\s*(?:-|–|to|and)\s*(\d+(?:\.\d+)?))?\s*bpm$",
        text,
    )
    if tempo:
        rules.update(bpm_min=float(tempo[1]), bpm_max=float(tempo[2] or tempo[1]))
        text = text[: tempo.start()].strip(" ,")
    if text:
        selection = re.fullmatch(
            r"(?:(?:make|give|build|create)(?: me)? )?(?:(\d+) )?"
            r"(?:(?!all (?:tracks|songs))([\w][\w &'-]*?) )?(?:tracks|songs)"
            r"(?: by (.+))?",
            text,
        )
        if text in {"all tracks", "all songs"}:
            rules["limit"] = 1000
        elif text in {"my tracks", "my songs"}:
            return PlaylistRules(**rules)
        elif selection:
            if selection[1]:
                rules["limit"] = int(selection[1])
            if selection[2]:
                rules["genre"] = selection[2]
            if selection[3]:
                rules["artist"] = selection[3]
        else:
            raise AppError(
                "PLAYLIST_PROMPT_UNSUPPORTED",
                "Try “20 house tracks from 118 to 126 BPM, sorted by BPM”, "
                "choose an installed Ollama model, or ask your connected assistant.",
            )
    return PlaylistRules(**rules)
