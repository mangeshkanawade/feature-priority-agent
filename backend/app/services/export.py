"""Export/stub only - no live Jira/ADO API integration. Produces a Jira-standard
bulk-import CSV (and a JSON superset), so a PM can hand it to Jira's own CSV
importer - either the latest roadmap's scheduled features (with their sprint),
or the full Backlog (unscheduled, sprint left blank for Jira's Backlog)."""

import csv
import io

from app.models import Complexity, Feature, RoadmapItem


def _priority_label(score: float | None) -> str:
    """Jira's default Priority field is a closed picklist - a raw 0-100 float
    would fail import validation, so bucket it into Jira's own scheme."""
    if score is None:
        return "Medium"
    if score >= 80:
        return "Highest"
    if score >= 60:
        return "High"
    if score >= 40:
        return "Medium"
    return "Low"


# Fibonacci-like estimation scale - there's no numeric effort field on Feature
# today, so this is derived deterministically from Complexity.
_COMPLEXITY_TO_STORY_POINTS = {
    Complexity.LOW: 2,
    Complexity.MEDIUM: 5,
    Complexity.HIGH: 8,
    Complexity.VERY_HIGH: 13,
}

JIRA_CSV_FIELDS = ["Summary", "Description", "Issue Type", "Priority", "Labels", "Sprint", "Story Points"]


def _row_dict(feature: Feature, sprint_name: str) -> dict:
    return {
        "Summary": feature.name,
        "Description": (feature.recommendation or feature.business_goal or "")[:32000],
        "Issue Type": "Story",
        "Priority": _priority_label(feature.priority_score),
        "Labels": (feature.category or "").replace(" ", "-") or "uncategorized",
        "Sprint": sprint_name,
        "Story Points": _COMPLEXITY_TO_STORY_POINTS.get(feature.complexity, 5),
    }


def build_jira_csv(roadmap_items: list[RoadmapItem]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=JIRA_CSV_FIELDS)
    writer.writeheader()
    for item in roadmap_items:
        writer.writerow(_row_dict(item.feature, item.sprint_name))
    return buf.getvalue()


def build_export_json(roadmap_items: list[RoadmapItem]) -> list[dict]:
    return [
        {
            "summary": item.feature.name,
            "description": item.feature.recommendation or item.feature.business_goal,
            "issue_type": "Story",
            "priority": _priority_label(item.feature.priority_score),
            "labels": [item.feature.category] if item.feature.category else [],
            "sprint": item.sprint_name,
            "sprint_number": item.sprint_number,
            "story_points": _COMPLEXITY_TO_STORY_POINTS.get(item.feature.complexity, 5),
            "priority_score": item.feature.priority_score,
        }
        for item in roadmap_items
    ]


def build_jira_csv_from_features(features: list[Feature]) -> str:
    """Same Jira-import CSV shape, but for the full Backlog rather than only
    the current roadmap's scheduled slice - features not yet scheduled into a
    sprint get "Backlog" as their Sprint value, which Jira's importer leaves
    unscheduled rather than rejecting."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=JIRA_CSV_FIELDS)
    writer.writeheader()
    for feature in features:
        writer.writerow(_row_dict(feature, "Backlog"))
    return buf.getvalue()


def build_export_json_from_features(features: list[Feature]) -> list[dict]:
    return [
        {
            "summary": feature.name,
            "description": feature.recommendation or feature.business_goal,
            "issue_type": "Story",
            "priority": _priority_label(feature.priority_score),
            "labels": [feature.category] if feature.category else [],
            "sprint": None,
            "sprint_number": None,
            "story_points": _COMPLEXITY_TO_STORY_POINTS.get(feature.complexity, 5),
            "priority_score": feature.priority_score,
        }
        for feature in features
    ]
