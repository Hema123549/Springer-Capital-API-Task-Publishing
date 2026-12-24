"""
Springer Capital - API Task Publishing Gate

Environment variables:
    STRAPI_BASE_URL
    STRAPI_API_TOKEN
    STRAPI_PENDING_PATH
    STRAPI_RESULTS_PATH
    DOCS_DIR
    PUBLISHING_MODE (local or strapi)
"""

import os
import re
import json
import logging
from pathlib import Path
from datetime import datetime, timezone

import pendulum

from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator

logger = logging.getLogger(__name__)

DOCS_DIR = Path(os.getenv("DOCS_DIR", "/opt/airflow/docs"))
RESULTS_FILE = Path("/opt/airflow/logs/api_task_results.json")

DOCUMENTS = {
    "api": "openapi.yml",
    "technical": "technical_documentation.html",
    "user": "user_guide.html",
}

LOCAL_RECORDS = [
    {
        "id": "local-001",
        "builder": "builder_user",
        "reviewer": "reviewer_user",
        "user_required": True,
        "api_required": True,
        "gate_status": "pending",
    }
]


def fetch_pending(**context):
    """Fetch pending records from local fixtures or Strapi."""

    mode = os.getenv("PUBLISHING_MODE", "local").lower()

    if mode == "local":
        records = LOCAL_RECORDS

    elif mode == "strapi":
        import requests

        base_url = os.getenv("STRAPI_BASE_URL")
        token = os.getenv("STRAPI_API_TOKEN")
        pending_path = os.getenv("STRAPI_PENDING_PATH")
        
        if not all([base_url, token, pending_path]):
            raise RuntimeError(
                "STRAPI_BASE_URL, STRAPI_API_TOKEN and "
                "STRAPI_PENDING_PATH are required."
            )

        response = requests.get(
            base_url.rstrip("/") + "/" + pending_path.lstrip("/"),
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()

        records = payload.get("data", [])

    else:
        raise ValueError("PUBLISHING_MODE must be local or strapi.")

    context["ti"].xcom_push(key="pending_records", value=records)
    logger.info("Fetched %s pending records.", len(records))


def read_document(filename):
    """Read a document safely."""

    path = DOCS_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(f"Document missing: {filename}")

    return path.read_text(encoding="utf-8")


def scan_for_secrets(content):
    """Detect possible exposed credential values."""

    patterns = [
        r"(?i)(?:api[_-]?key|password|secret|access[_-]?token)"
        r"\s*[:=]\s*['\"]?([A-Za-z0-9._\-+/=]{12,})",

        r"(?i)bearer\s+[A-Za-z0-9._\-]{15,}",
    ]

    for pattern in patterns:
        if re.search(pattern, content):
            return True

    return False


def validate_openapi():
    """Validate YAML and OpenAPI specification."""

    import yaml
    from openapi_spec_validator import validate

    content = read_document(DOCUMENTS["api"])

    if scan_for_secrets(content):
        return "fail", "Possible exposed credential detected."

    try:
        data = yaml.safe_load(content)
        validate(data)
    except Exception as exc:
        return "fail", f"OpenAPI validation failed: {type(exc).__name__}"

    required = ["openapi", "info", "servers", "paths", "components"]

    missing = [key for key in required if key not in data]

    if missing:
        return "fail", f"Missing OpenAPI sections: {missing}"

    if not data["info"].get("description"):
        return "fail", "API information description is missing."

    missing_descriptions = []

    for name, schema in data["components"].get("schemas", {}).items():
        for field, details in schema.get("properties", {}).items():
            if not isinstance(details, dict) or not details.get("description"):
                missing_descriptions.append(f"{name}.{field}")

    missing_operations = []
    missing_examples = []

    methods = {
        "get", "post", "put", "patch",
        "delete", "options", "head", "trace"
    }

    for route, operations in data["paths"].items():
        for method, operation in operations.items():

            if method.lower() not in methods:
                continue

            if not operation.get("summary") or not operation.get("description"):
                missing_operations.append(f"{method.upper()} {route}")

                response_examples_required = [
                response
                for status_code, response in operation.get("responses", {}).items()
                if status_code != "204" and response.get("content")
            ]

            has_example = (
                not response_examples_required
                or any(
                    "example" in media or "examples" in media
                    for response in response_examples_required
                    for media in response.get("content", {}).values()
                )
            )

            if not has_example:
                missing_examples.append(f"{method.upper()} {route}")

    if missing_descriptions or missing_operations or missing_examples:
        return "fail", (
            f"Missing field descriptions: {len(missing_descriptions)}; "
            f"missing operation descriptions: {len(missing_operations)}; "
            f"missing endpoint examples: {len(missing_examples)}."
        )

    return "pass", "OpenAPI specification validated successfully."


def validate_technical_documentation():
    """Validate technical documentation structure."""

    from bs4 import BeautifulSoup

    content = read_document(DOCUMENTS["technical"])

    if scan_for_secrets(content):
        return "fail", "Possible exposed credential detected."

    soup = BeautifulSoup(content, "html.parser")
    text = soup.get_text(" ", strip=True)

    required = [
        "Owner",
        "Status",
        "Go-live date",
        "Where it runs",
        "API documentation",
        "User guide",
        "Reviewed by",
    ]

    missing = [
        field for field in required
        if field.lower() not in text.lower()
    ]

    if missing:
        return "fail", f"Missing header fields: {missing}"

    for label in ["Owner", "Status", "Go-live date", "Reviewed by"]:
        match = re.search(
            rf"{re.escape(label)}\s*:?\s*(.{{0,150}})",
            text,
            re.I,
        )

        if not match or re.search(r"\[[^\]]+\]", match.group(1)):
            return "fail", f"{label} is incomplete or contains a placeholder."

    headings = [
        h.get_text(" ", strip=True)
        for h in soup.find_all(["h1", "h2", "h3"])
    ]

    sections = [
        h for h in headings
        if re.match(r"^\d+\.\s", h)
    ]

    if len(sections) < 12:
        return "fail", "Technical documentation needs 12 numbered sections."

    if not any("12." in h and "change log" in h.lower() for h in headings):
        return "fail", "Section 12 Change Log is missing."

    return "pass", "Technical documentation structure validated."


def validate_user_guide():
    """Validate user guide structure."""

    from bs4 import BeautifulSoup

    content = read_document(DOCUMENTS["user"])

    if scan_for_secrets(content):
        return "fail", "Possible exposed credential detected."

    soup = BeautifulSoup(content, "html.parser")
    text = soup.get_text(" ", strip=True).lower()

    required = [
        "for",
        "who to ask",
        "technical documentation",
        "matches version",
    ]

    missing = [field for field in required if field not in text]

    if missing:
        return "fail", f"Missing user guide fields: {missing}"

    if not soup.find("ol"):
        return "fail", "Numbered instructions are missing."

    if not re.search(r"\bresult\s*:", text):
        return "fail", "Result line is missing."

    return "pass", "User guide validated successfully."


def validate_documents(**context):
    """Validate documents and reviewer assignment."""

    records = context["ti"].xcom_pull(
        task_ids="fetch_pending",
        key="pending_records",
    )

    results = []

    for record in records:

        builder = record.get("builder")
        reviewer = record.get("reviewer")

        reviewer_ok = (
            bool(builder)
            and bool(reviewer)
            and builder != reviewer
        )

        api_required = record.get("api_required", True)
        user_required = record.get("user_required", True)

        api_status, api_notes = (
            validate_openapi()
            if api_required
            else ("not_required", "API documentation not required.")
        )

        tech_status, tech_notes = validate_technical_documentation()

        user_status, user_notes = (
            validate_user_guide()
            if user_required
            else ("not_required", "User guide not required.")
        )

        passed = (
            reviewer_ok
            and tech_status == "pass"
            and api_status in ("pass", "not_required")
            and user_status in ("pass", "not_required")
        )

        results.append({
            "id": record.get("id"),
            "tech_status": tech_status,
            "tech_notes": tech_notes,
            "user_status": user_status,
            "user_notes": user_notes,
            "api_status": api_status,
            "api_notes": api_notes,
            "reviewer_status": "pass" if reviewer_ok else "fail",
            "gate_status": "passed" if passed else "failed",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        })

    context["ti"].xcom_push(
        key="validation_results",
        value=results,
    )

    logger.info("Validated %s records.", len(results))


def write_results(**context):
    """Save results locally or update Strapi."""

    results = context["ti"].xcom_pull(
        task_ids="validate_documents",
        key="validation_results",
    )

    mode = os.getenv("PUBLISHING_MODE", "local").lower()

    if mode == "local":

        RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

        temp = RESULTS_FILE.with_suffix(".tmp")
        temp.write_text(
            json.dumps(results, indent=4),
            encoding="utf-8",
        )
        temp.replace(RESULTS_FILE)

    elif mode == "strapi":

        import requests

        base_url = os.getenv("STRAPI_BASE_URL")
        token = os.getenv("STRAPI_API_TOKEN")
        results_path = os.getenv("STRAPI_RESULTS_PATH")

        if not all([base_url, token, results_path]):
            raise RuntimeError(
                "Strapi result configuration is incomplete."
            )

        for result in results:
            url = (
                base_url.rstrip("/")
                + "/"
                + results_path.lstrip("/")
                + "/"
                + str(result["id"])
            )

            response = requests.put(
                url,
                headers={"Authorization": f"Bearer {token}"},
                json={"data": result},
                timeout=30,
            )
            response.raise_for_status()

    logger.info("Publishing gate results saved.")


with DAG(
    dag_id="api_task_publishing",
    description="Automated API documentation publishing gate.",
    doc_md=__doc__,
    start_date=pendulum.datetime(2026, 12, 22, tz="Asia/Kolkata"),
    schedule="0 0 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "springer-capital",
        "retries": 2,
        "retry_delay": pendulum.duration(minutes=5),
    },
    tags=["springer-capital", "api", "documentation"],
) as dag:

    fetch_pending_task = PythonOperator(
        task_id="fetch_pending",
        python_callable=fetch_pending,
    )

    validate_documents_task = PythonOperator(
        task_id="validate_documents",
        python_callable=validate_documents,
    )

    write_results_task = PythonOperator(
        task_id="write_results",
        python_callable=write_results,
    )

    fetch_pending_task >> validate_documents_task >> write_results_task