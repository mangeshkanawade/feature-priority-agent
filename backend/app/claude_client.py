"""
Thin wrapper around the Anthropic Claude API. Every call forces a tool-use
response so we get back structured JSON instead of parsing prose, mirroring
the "Claude's Output" JSON blocks shown throughout the spec doc (Steps 3-10).

Large uploads (hundreds of raw requests) risk truncating a single big Claude
call before it covers every input item, so the consolidation, assessment, and
recommendation steps are all batched with explicit coverage validation - see
consolidate_requests()'s batch -> hierarchical merge -> gap-fill pipeline below.

Independent batch calls (different slices of the same step, with no shared
state) run concurrently via a thread pool - each is a blocking I/O-bound HTTP
call to Anthropic, so threads overlap their wait time instead of piling up
sequentially. The Anthropic client's underlying HTTP client is safe to share
across threads for concurrent requests.
"""

import json
import logging
from concurrent.futures import ThreadPoolExecutor

import anthropic

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

_client: anthropic.Anthropic | None = None

# Batch sizes are conservative estimates (a single feature/assessment/recommendation
# entry runs roughly 90-200 output tokens including JSON overhead depending on how
# much free-text reasoning it carries) rather than measured token counts - the
# stop_reason warning in _call_tool is the empirical signal to retune these if a
# real payload still runs bigger than expected.
CONSOLIDATE_BATCH_SIZE = 40
CONSOLIDATE_MAX_TOKENS = 8192
MERGE_BATCH_SIZE = 50
MERGE_MAX_TOKENS = 8192
ASSESS_BATCH_SIZE = 25
ASSESS_MAX_TOKENS = 8192
RECOMMEND_BATCH_SIZE = 40
RECOMMEND_MAX_TOKENS = 6144

# Cap on concurrent Claude calls - bounded to avoid tripping API rate limits
# when a very large upload produces many batches at once.
MAX_PARALLEL_CALLS = 5


def _parallel_map(func, items: list) -> list:
    """Runs func(item) for every item, concurrently, preserving input order."""
    if len(items) <= 1:
        return [func(item) for item in items]
    with ThreadPoolExecutor(max_workers=min(MAX_PARALLEL_CALLS, len(items))) as executor:
        return list(executor.map(func, items))


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


def check_connection() -> None:
    """Verifies the Anthropic API key/connectivity without spending on a
    completion - models.list() is a free metadata call. Raises on failure;
    callers (the /api/health endpoint) turn that into a status flag."""
    get_client().models.list(limit=1)


def _coerce_json(value):
    """Claude occasionally JSON-stringifies a nested array/object field within an
    otherwise-correct tool call instead of nesting it natively. Recursively parse
    any string value that looks like JSON so callers always get real dicts/lists."""
    if isinstance(value, str):
        stripped = value.strip()
        if stripped[:1] in "{[":
            try:
                return _coerce_json(json.loads(stripped))
            except json.JSONDecodeError:
                return value
        return value
    if isinstance(value, dict):
        return {k: _coerce_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_coerce_json(v) for v in value]
    return value


def _find(value, key: str, predicate=lambda v: True):
    """Claude occasionally misplaces a required top-level field - nesting it one
    level too deep, or dumping the *entire* payload as a JSON string under a
    single sibling property and omitting the rest (which can reuse the same key
    name at multiple depths, e.g. {"sprints": {"summary": ..., "sprints": [...]}}).
    Rather than assume one exact shape, recursively search the (already
    JSON-coerced) structure for the first occurrence of `key` whose value matches
    `predicate` (e.g. "is a list"), skipping shallower same-named matches of the
    wrong shape."""
    if isinstance(value, dict):
        if key in value and predicate(value[key]):
            return value[key]
        for v in value.values():
            found = _find(v, key, predicate)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find(item, key, predicate)
            if found is not None:
                return found
    return None


def _validate_index_coverage(groups: list[dict], total: int, index_key: str = "request_indices") -> set[int]:
    """Union of every valid index referenced across `groups` - used to detect gaps
    where Claude's response didn't account for every input item."""
    covered: set[int] = set()
    for group in groups:
        for idx in group.get(index_key, []):
            if isinstance(idx, int) and 0 <= idx < total:
                covered.add(idx)
    return covered


def _call_tool(system: str, user_content: str, tool_name: str, tool_schema: dict, max_tokens: int = 4096) -> dict:
    client = get_client()
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user_content}],
        tools=[{"name": tool_name, "description": f"Return {tool_name} as structured data.", "input_schema": tool_schema}],
        tool_choice={"type": "tool", "name": tool_name},
    )
    if getattr(response, "stop_reason", None) == "max_tokens":
        logger.warning("Claude tool call %r hit max_tokens=%d - response may be truncated", tool_name, max_tokens)
    for block in response.content:
        if block.type == "tool_use" and block.name == tool_name:
            return _coerce_json(block.input)
    raise RuntimeError(f"Claude did not return a {tool_name} tool call")


# ---------------------------------------------------------------------------
# Step 3-5: understand requests, consolidate duplicates, categorize
# ---------------------------------------------------------------------------

CONSOLIDATE_SYSTEM_PROMPT = """You are a Senior Product Manager analyzing a raw backlog of feature requests \
collected from multiple channels (email, Jira, support tickets, sales calls, UAT feedback). \
Requests that describe the same underlying feature are often worded completely differently \
(e.g. "Dark Mode", "Night Theme", "Black UI" are the same feature). \
Your job is to reason about intent and meaning, group requests into canonical features, \
and organize the backlog - not to match keywords."""

CONSOLIDATE_SCHEMA = {
    "type": "object",
    "properties": {
        "features": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "feature_name": {"type": "string", "description": "Short canonical feature name, e.g. 'Dark Mode'"},
                    "category": {
                        "type": "string",
                        "description": "One of: UI Enhancement, Reporting, Authentication, Workflow, Performance, Localization, Other",
                    },
                    "business_goal": {"type": "string", "description": "One sentence on why customers want this"},
                    "customer_intent": {"type": "string", "description": "One sentence describing the underlying need"},
                    "request_indices": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "0-based indices into the input request list that belong to this feature",
                    },
                },
                "required": ["feature_name", "category", "business_goal", "customer_intent", "request_indices"],
            },
        }
    },
    "required": ["features"],
}


def _consolidate_batch(requests_slice: list[str], offset: int) -> list[dict]:
    """One consolidation call over a bounded slice of requests. Uses global indices
    (offset + local position) so batch outputs never need remapping afterward."""
    numbered = "\n".join(f"{offset + i}: {text}" for i, text in enumerate(requests_slice))
    last_index = offset + len(requests_slice) - 1
    user_content = (
        "Analyze these feature requests. Identify the canonical feature each one describes, "
        "merge requests that mean the same thing (even if worded differently), assign a category, "
        f"and describe the business goal and customer intent.\n\nEvery index from {offset} to "
        f"{last_index} must appear in exactly one feature's request_indices.\n\nInput:\n{numbered}"
    )
    result = _call_tool(CONSOLIDATE_SYSTEM_PROMPT, user_content, "record_features", CONSOLIDATE_SCHEMA, max_tokens=CONSOLIDATE_MAX_TOKENS)
    return _find(result, "features", predicate=lambda v: isinstance(v, list)) or []


MERGE_SYSTEM_PROMPT = """You are deduplicating a list of candidate features gathered from separate \
batches of the same feature-request backlog. Some entries describe the same underlying feature under \
different names or phrasing (e.g. one batch called it "Dark Mode", another called it "Night Theme") and \
must be merged into a single entry. Only merge entries that truly describe the same feature - don't merge \
merely related but distinct features."""

MERGE_SCHEMA = {
    "type": "object",
    "properties": {
        "merged_features": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "feature_name": {"type": "string", "description": "Canonical name for the merged feature"},
                    "category": {"type": "string"},
                    "business_goal": {"type": "string"},
                    "customer_intent": {"type": "string"},
                    "source_group_ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "group_id(s) from the input list that describe this same feature",
                    },
                },
                "required": ["feature_name", "category", "business_goal", "customer_intent", "source_group_ids"],
            },
        }
    },
    "required": ["merged_features"],
}


def _merge_candidate_features(batch_features: list[dict]) -> list[dict]:
    """Cross-batch dedup pass. Sends only lightweight feature summaries - never the
    raw request text again - so this call's cost stays roughly constant regardless
    of how many raw requests the original batches covered. Any candidate Claude
    doesn't mention in its response passes through untouched: a merge miss degrades
    to "two features that could've been one," never to lost requests."""
    candidates = [
        {
            "group_id": i,
            "feature_name": f["feature_name"],
            "category": f["category"],
            "business_goal": f["business_goal"],
            "customer_intent": f["customer_intent"],
            "request_count": len(f.get("request_indices", [])),
        }
        for i, f in enumerate(batch_features)
    ]
    user_content = (
        "Merge duplicate features in this list (same underlying feature, different batches or wording). "
        f"Every group_id from 0 to {len(batch_features) - 1} must appear in exactly one merged feature's "
        f"source_group_ids.\n\nInput:\n{json.dumps(candidates, indent=2)}"
    )
    result = _call_tool(MERGE_SYSTEM_PROMPT, user_content, "record_merge", MERGE_SCHEMA, max_tokens=MERGE_MAX_TOKENS)
    merged = _find(result, "merged_features", predicate=lambda v: isinstance(v, list)) or []

    final: list[dict] = []
    covered_group_ids: set[int] = set()
    for entry in merged:
        group_ids = [
            gid for gid in entry.get("source_group_ids", []) if isinstance(gid, int) and 0 <= gid < len(batch_features)
        ]
        if not group_ids:
            continue
        covered_group_ids.update(group_ids)
        indices = sorted({idx for gid in group_ids for idx in batch_features[gid].get("request_indices", [])})
        final.append(
            {
                "feature_name": entry["feature_name"],
                "category": entry["category"],
                "business_goal": entry["business_goal"],
                "customer_intent": entry["customer_intent"],
                "request_indices": indices,
            }
        )

    for i, f in enumerate(batch_features):
        if i not in covered_group_ids:
            final.append(f)

    return final


def _hierarchical_merge(batch_features: list[dict], depth: int = 0) -> list[dict]:
    """Merge-sort-style reduction for when the candidate-feature count itself
    exceeds one merge call's batch size. Capped at 3 levels; at the cap, do one
    best-effort final call regardless of size rather than give up - the
    pass-through-on-gap safety net in _merge_candidate_features means worst case
    is leftover duplicates, never lost data."""
    if len(batch_features) <= 1:
        return batch_features
    if len(batch_features) <= MERGE_BATCH_SIZE or depth >= 3:
        return _merge_candidate_features(batch_features)
    chunks = [batch_features[i : i + MERGE_BATCH_SIZE] for i in range(0, len(batch_features), MERGE_BATCH_SIZE)]
    merged_chunk_lists = _parallel_map(_merge_candidate_features, chunks)
    merged_chunks = [f for chunk_result in merged_chunk_lists for f in chunk_result]
    return _hierarchical_merge(merged_chunks, depth + 1)


def consolidate_requests(requests: list[str]) -> list[dict]:
    """Steps 3-5: understand, categorize, and de-duplicate a batch of raw requests.

    Batches large inputs, hierarchically merges same-theme features found across
    different batches, then validates that every input index ended up covered -
    anything still missing is bundled into a visible "Unclassified" feature rather
    than silently dropped.
    """
    batch_slices = [
        (requests[offset : offset + CONSOLIDATE_BATCH_SIZE], offset)
        for offset in range(0, len(requests), CONSOLIDATE_BATCH_SIZE)
    ]
    batch_results = _parallel_map(lambda args: _consolidate_batch(*args), batch_slices)
    batch_features: list[dict] = [f for batch in batch_results for f in batch]

    merged = _hierarchical_merge(batch_features) if batch_features else []

    covered = _validate_index_coverage(merged, len(requests))
    missing = sorted(set(range(len(requests))) - covered)
    if missing:
        logger.warning("consolidate_requests: %d of %d requests unclassified after merge", len(missing), len(requests))
        merged.append(
            {
                "feature_name": "Unclassified",
                "category": "Other",
                "business_goal": "Requests Claude could not confidently map to a specific feature.",
                "customer_intent": "Unknown - needs manual triage.",
                "request_indices": missing,
            }
        )
    return merged


# ---------------------------------------------------------------------------
# Step 6-7: business impact / sentiment / development complexity
# ---------------------------------------------------------------------------

ASSESS_SYSTEM_PROMPT = """You are a Senior Product Manager and technical lead. For each feature, weigh \
business value by WHO is asking (enterprise revenue, account concentration) rather than just request \
count, and give a realistic implementation-complexity estimate. Always explain your reasoning in plain \
language a Product Manager could defend in a roadmap meeting."""

ASSESS_SCHEMA = {
    "type": "object",
    "properties": {
        "assessments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "feature_name": {"type": "string"},
                    "business_impact_score": {
                        "type": "number",
                        "description": "0-100 business impact score, weighing enterprise revenue/account concentration",
                    },
                    "business_impact_reasoning": {"type": "string"},
                    "sentiment_score": {
                        "type": "number",
                        "description": "0-100 estimate of customer urgency/sentiment from the wording of the requests",
                    },
                    "complexity": {"type": "string", "enum": ["Low", "Medium", "High", "Very High"]},
                    "complexity_reasoning": {"type": "string"},
                },
                "required": [
                    "feature_name",
                    "business_impact_score",
                    "business_impact_reasoning",
                    "sentiment_score",
                    "complexity",
                    "complexity_reasoning",
                ],
            },
        }
    },
    "required": ["assessments"],
}


def _assess_batch(features: list[dict]) -> list[dict]:
    payload = json.dumps(features, indent=2)
    user_content = (
        "Assess business impact, customer sentiment, and development complexity for each of these "
        f"consolidated features:\n\n{payload}"
    )
    result = _call_tool(ASSESS_SYSTEM_PROMPT, user_content, "record_assessments", ASSESS_SCHEMA, max_tokens=ASSESS_MAX_TOKENS)
    return _find(result, "assessments", predicate=lambda v: isinstance(v, list)) or []


def assess_features(features: list[dict]) -> list[dict]:
    """Steps 6-7: business impact, sentiment, and development complexity for each feature.

    Each item in `features` should include: feature_name, category, business_goal,
    request_count, enterprise_customer_count, total_annual_contract_value, sample_requests.
    """
    batches = [features[i : i + ASSESS_BATCH_SIZE] for i in range(0, len(features), ASSESS_BATCH_SIZE)]
    batch_results = _parallel_map(_assess_batch, batches)
    results: list[dict] = [r for batch in batch_results for r in batch]

    returned_names = {r["feature_name"] for r in results}
    for f in features:
        if f["feature_name"] not in returned_names:
            logger.warning("assess_features: no assessment returned for %r, using fallback", f["feature_name"])
            results.append(
                {
                    "feature_name": f["feature_name"],
                    "business_impact_score": 50.0,
                    "business_impact_reasoning": "Assessment unavailable - Claude did not return a result for this feature; defaulted.",
                    "sentiment_score": 50.0,
                    "complexity": "Medium",
                    "complexity_reasoning": "Assessment unavailable - defaulted to Medium.",
                }
            )
    return results


# ---------------------------------------------------------------------------
# Step 9: AI recommendation
# ---------------------------------------------------------------------------

RECOMMEND_SYSTEM_PROMPT = """You are a Senior Product Manager writing recommendations a PM could paste \
directly into a roadmap deck. Be concise, specific, and always ground the recommendation in the \
underlying evidence (demand, effort, business impact) rather than restating the score."""

RECOMMEND_SCHEMA = {
    "type": "object",
    "properties": {
        "recommendations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "feature_name": {"type": "string"},
                    "recommendation": {
                        "type": "string",
                        "description": "2-4 sentence recommendation explaining whether/when to build this and why",
                    },
                },
                "required": ["feature_name", "recommendation"],
            },
        }
    },
    "required": ["recommendations"],
}


def _recommend_batch(scored_features: list[dict]) -> list[dict]:
    payload = json.dumps(scored_features, indent=2)
    user_content = f"Write a roadmap recommendation for each of these scored features:\n\n{payload}"
    result = _call_tool(
        RECOMMEND_SYSTEM_PROMPT, user_content, "record_recommendations", RECOMMEND_SCHEMA, max_tokens=RECOMMEND_MAX_TOKENS
    )
    return _find(result, "recommendations", predicate=lambda v: isinstance(v, list)) or []


def generate_recommendations(scored_features: list[dict]) -> list[dict]:
    """Step 9: plain-language recommendation for each scored feature."""
    batches = [scored_features[i : i + RECOMMEND_BATCH_SIZE] for i in range(0, len(scored_features), RECOMMEND_BATCH_SIZE)]
    batch_results = _parallel_map(_recommend_batch, batches)
    results: list[dict] = [r for batch in batch_results for r in batch]

    returned_names = {r["feature_name"] for r in results}
    for f in scored_features:
        if f["feature_name"] not in returned_names:
            logger.warning("generate_recommendations: no recommendation returned for %r, using fallback", f["feature_name"])
            results.append(
                {
                    "feature_name": f["feature_name"],
                    "recommendation": "Recommendation unavailable - Claude did not return a result for this feature in the last pipeline run.",
                }
            )
    return results


# ---------------------------------------------------------------------------
# Step 10: roadmap generation
# ---------------------------------------------------------------------------

ROADMAP_SYSTEM_PROMPT = """You are a Senior Product Manager building a sprint-by-sprint release plan. \
Prioritize the highest-scoring, lowest-effort features first, but use judgement - e.g. avoid overloading \
a single sprint with several Very High complexity items. Assume 2-4 features per sprint."""

ROADMAP_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "1-2 sentence executive summary of the roadmap"},
        "sprints": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "sprint_number": {"type": "integer"},
                    "sprint_name": {"type": "string", "description": "e.g. 'Sprint 1'"},
                    "feature_names": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["sprint_number", "sprint_name", "feature_names"],
            },
        },
    },
    "required": ["summary", "sprints"],
}


def generate_roadmap(ranked_features: list[dict]) -> dict:
    """Step 10: propose a full sprint-by-sprint release plan for the ranked feature list.

    Callers are responsible for capping `ranked_features` to a realistic count -
    this always fits in one call since it only carries name/score/complexity/
    recommendation per feature, not raw request text.
    """
    payload = json.dumps(ranked_features, indent=2)
    user_content = (
        "Here are consolidated features ranked by priority score (highest first), with their "
        f"complexity and recommendation. Propose a sprint plan:\n\n{payload}"
    )
    result = _call_tool(ROADMAP_SYSTEM_PROMPT, user_content, "record_roadmap", ROADMAP_SCHEMA)
    return {
        "summary": _find(result, "summary", predicate=lambda v: isinstance(v, str)),
        "sprints": _find(result, "sprints", predicate=lambda v: isinstance(v, list)) or [],
    }
