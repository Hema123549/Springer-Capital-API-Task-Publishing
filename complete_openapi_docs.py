from copy import deepcopy
from pathlib import Path
from ruamel.yaml import YAML

BASE = Path(__file__).parent
API_FILE = BASE / "openapi.yml"

yaml = YAML()
yaml.preserve_quotes = True
yaml.width = 120

with API_FILE.open("r", encoding="utf-8") as f:
    data = yaml.load(f)


# --------------------------------------------------
# 1. FIELD DESCRIPTIONS
# --------------------------------------------------

descriptions = {
    "LinkedRow": {
        "order": "Baserow row-ordering decimal represented as a string."
    },

    "SelectOption": {
        "id": "Unique numeric identifier of the select option.",
        "value": "Display value assigned to the select option.",
        "color": "Color associated with the select option."
    },

    "ChannelBinding": {
        "id": "Unique Baserow row identifier for this channel binding.",
        "created_at": "Date when the channel binding was created."
    },

    "PaginatedChannelBindings": {
        "count": "Total number of channel binding records matching the query.",
        "next": "URL of the next page, or null when no next page exists.",
        "previous": "URL of the previous page, or null when no previous page exists.",
        "results": "List of channel binding records returned for this page."
    },

    "SubmissionHistory": {
        "id": "Unique Baserow row identifier for this submission record.",
        "order": "Baserow row-ordering decimal represented as a string.",
        "submission_id": "Unique external UUID identifying the submission.",
        "subject": "Subject or title of the submitted Redmine task.",
        "redmine_project_id": "Redmine project identifier stored as a string."
    },

    "PaginatedSubmissionHistory": {
        "count": "Total number of submission history records matching the query.",
        "next": "URL of the next page, or null when no next page exists.",
        "previous": "URL of the previous page, or null when no previous page exists.",
        "results": "List of submission history records returned for this page."
    },

    "User": {
        "id": "Unique Baserow row identifier for this user.",
        "order": "Baserow row-ordering decimal represented as a string.",
        "email": "Email address associated with the user account.",
        "name": "Display name of the user.",
        "department": "Department select option assigned to the user; null when unset.",
        "role": "Role select option assigned to the user; null when unset."
    },

        "UserWrite": {
        "email": "Email address for the user being created or updated.",
        "mm_user_id": "Mattermost user identifier associated with this account.",
        "name": "Display name of the user.",
        "redmine_api_key": (
            "Sensitive personal Redmine API key used for authorized "
            "issue creation. Never expose the actual key in examples or logs."
        )
    },

    "PaginatedUsers": {
        "count": "Total number of user records matching the query.",
        "next": "URL of the next page, or null when no next page exists.",
        "previous": "URL of the previous page, or null when no previous page exists.",
        "results": "List of user records returned for this page."
    
    }
}

for schema_name, fields in descriptions.items():
    properties = (
        data["components"]["schemas"][schema_name]["properties"]
    )

    for field_name, description in fields.items():
        properties[field_name]["description"] = description


# --------------------------------------------------
# 2. OPERATION DESCRIPTIONS
# --------------------------------------------------

operation_descriptions = {
    ("post", "/api/database/rows/table/2351/"):
        "Creates a new channel binding record in the Baserow ChannelBindings table.",

    ("patch", "/api/database/rows/table/2351/{row_id}/"):
        "Updates the specified channel binding record using the supplied fields.",

    ("delete", "/api/database/rows/table/2351/{row_id}/"):
        "Deletes the specified channel binding record from the Baserow table.",

    ("get", "/api/database/rows/table/2352/"):
        "Retrieves a paginated list of Redmine task submission history records.",

    ("patch", "/api/database/rows/table/2352/{row_id}/"):
        "Updates the specified submission history record.",

    ("delete", "/api/database/rows/table/2352/{row_id}/"):
        "Deletes the specified submission history record.",

    ("get", "/api/database/rows/table/2354/"):
        "Retrieves a paginated list of users registered with the bridge.",

    ("post", "/api/database/rows/table/2354/"):
        "Creates a user record containing the Mattermost identity and associated details.",

    ("patch", "/api/database/rows/table/2354/{row_id}/"):
        "Updates the specified user's profile and configuration fields.",

    ("delete", "/api/database/rows/table/2354/{row_id}/"):
        "Deletes the specified user record from the Baserow table."
}

for (method, route), description in operation_descriptions.items():
    data["paths"][route][method]["description"] = description


# --------------------------------------------------
# 3. POST AND PATCH RESPONSE EXAMPLES
# --------------------------------------------------

example_sources = {
    "/api/database/rows/table/2351/":
        "/api/database/rows/table/2351/",

    "/api/database/rows/table/2352/":
        "/api/database/rows/table/2352/",

    "/api/database/rows/table/2354/":
        "/api/database/rows/table/2354/"
}

for route, source_route in example_sources.items():

    source_example = (
        data["paths"][source_route]["get"]
        ["responses"]["200"]["content"]
        ["application/json"]["example"]
    )

    sample_record = deepcopy(source_example["results"][0])

    # Never expose a real Redmine API key.
    if "redmine_api_key" in sample_record:
        sample_record["redmine_api_key"] = "[REDACTED]"

    for method in ("post",):
        response = (
            data["paths"][route][method]
            ["responses"]["200"]["content"]["application/json"]
        )
        response["example"] = deepcopy(sample_record)

    row_route = route + "{row_id}/"

    patch_response = (
        data["paths"][row_route]["patch"]
        ["responses"]["200"]["content"]["application/json"]
    )

    patch_response["example"] = deepcopy(sample_record)


# --------------------------------------------------
# 4. SAVE UPDATED OPENAPI DOCUMENT
# --------------------------------------------------

with API_FILE.open("w", encoding="utf-8", newline="\n") as f:
    yaml.dump(data, f)


# --------------------------------------------------
# 5. BASIC VERIFICATION
# --------------------------------------------------

print("=" * 60)
print("SMART API DOCUMENTATION UPDATE")
print("=" * 60)

print("Field descriptions added:", sum(
    len(fields) for fields in descriptions.values()
))

print("Operation descriptions added:", len(operation_descriptions))

print("POST/PATCH response examples added:", 6)

print("DELETE 204 responses: intentionally unchanged")

print("\nUpdated file:", API_FILE)
print("Backup remains: openapi_backup.yml")
print("\nDocumentation update completed.")