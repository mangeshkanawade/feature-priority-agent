"""Live pulls from Jira and Azure DevOps - the real counterpart to the
export-to-Jira feature on the Roadmap page. Each function either returns data
or raises ValueError with a message safe to show the user (never leaks raw
HTTP/auth internals); callers translate ValueError into a 400."""

import httpx

_TIMEOUT = 15.0


def _friendly_http_error(exc: httpx.HTTPStatusError, service: str) -> ValueError:
    status = exc.response.status_code
    if status in (401, 403):
        return ValueError(f"{service} rejected these credentials. Check the token and account email/URL.")
    if status == 404:
        return ValueError(f"{service} project not found. Check the project key/name and URL.")
    return ValueError(f"{service} returned an unexpected error (HTTP {status}).")


def test_jira_connection(base_url: str, email: str, api_token: str) -> None:
    try:
        response = httpx.get(
            f"{base_url.rstrip('/')}/rest/api/3/myself",
            auth=(email, api_token),
            timeout=_TIMEOUT,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise _friendly_http_error(exc, "Jira") from exc
    except httpx.HTTPError as exc:
        raise ValueError(f"Could not reach Jira at {base_url}: {exc}") from exc


def fetch_jira_issues(base_url: str, email: str, api_token: str, project_key: str, max_results: int = 50) -> list[dict]:
    """Returns a list of {"external_ref": "Jira:PROJ-123", "raw_text": "..."} -
    most recently created issues first."""
    try:
        response = httpx.get(
            f"{base_url.rstrip('/')}/rest/api/3/search",
            auth=(email, api_token),
            params={
                "jql": f'project="{project_key}" ORDER BY created DESC',
                "maxResults": max_results,
                "fields": "summary,description",
            },
            timeout=_TIMEOUT,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise _friendly_http_error(exc, "Jira") from exc
    except httpx.HTTPError as exc:
        raise ValueError(f"Could not reach Jira at {base_url}: {exc}") from exc

    issues = response.json().get("issues", [])
    results = []
    for issue in issues:
        key = issue.get("key")
        summary = (issue.get("fields") or {}).get("summary") or ""
        if not key or not summary:
            continue
        results.append({"external_ref": f"Jira:{key}", "raw_text": summary})
    return results


def test_ado_connection(org_url: str, project: str, personal_access_token: str) -> None:
    try:
        response = httpx.get(
            f"{org_url.rstrip('/')}/_apis/projects/{project}",
            auth=("", personal_access_token),
            params={"api-version": "7.1"},
            timeout=_TIMEOUT,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise _friendly_http_error(exc, "Azure DevOps") from exc
    except httpx.HTTPError as exc:
        raise ValueError(f"Could not reach Azure DevOps at {org_url}: {exc}") from exc


def fetch_ado_workitems(org_url: str, project: str, personal_access_token: str, max_results: int = 50) -> list[dict]:
    """Returns a list of {"external_ref": "ADO:project/45", "raw_text": "..."} -
    most recently created work items first. Two calls: WIQL for matching ids,
    then a batch fetch for their titles."""
    org_url = org_url.rstrip("/")
    auth = ("", personal_access_token)
    wiql = {
        "query": (
            f"SELECT [System.Id] FROM WorkItems "
            f"WHERE [System.TeamProject] = '{project}' "
            f"ORDER BY [System.CreatedDate] DESC"
        )
    }
    try:
        wiql_response = httpx.post(
            f"{org_url}/{project}/_apis/wit/wiql",
            auth=auth,
            params={"api-version": "7.1", "$top": max_results},
            json=wiql,
            timeout=_TIMEOUT,
        )
        wiql_response.raise_for_status()
        work_item_refs = wiql_response.json().get("workItems", [])[:max_results]
        ids = [str(item["id"]) for item in work_item_refs]
        if not ids:
            return []

        items_response = httpx.get(
            f"{org_url}/_apis/wit/workitems",
            auth=auth,
            params={"ids": ",".join(ids), "fields": "System.Title", "api-version": "7.1"},
            timeout=_TIMEOUT,
        )
        items_response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise _friendly_http_error(exc, "Azure DevOps") from exc
    except httpx.HTTPError as exc:
        raise ValueError(f"Could not reach Azure DevOps at {org_url}: {exc}") from exc

    results = []
    for item in items_response.json().get("value", []):
        item_id = item.get("id")
        title = (item.get("fields") or {}).get("System.Title") or ""
        if not item_id or not title:
            continue
        results.append({"external_ref": f"ADO:{project}/{item_id}", "raw_text": title})
    return results
