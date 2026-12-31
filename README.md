# API Task Publishing – Springer Capital

## Project Overview

This project implements an automated API documentation validation and publishing-gate workflow using Apache Airflow.

The workflow validates API specifications, technical documentation, user guides, and reviewer information before confirming publishing readiness.

## Technologies Used

- Python
- Apache Airflow 3.4.1
- Docker & Docker Compose
- PostgreSQL
- Redis
- OpenAPI 3.0.3
- YAML

## Project Structure


API_Task_Publishing/
├── dags/
│   └── api_task_publishing.py
├── docs/
│   ├── openapi.yml
│   ├── technical_documentation.html
│   └── user_guide.html
├── logs/
│   └── api_task_results.json
├── proofs/
├── docker-compose.yaml
├── requirements.txt
└── README.md


## Workflow

The Airflow DAG executes three tasks:

1. fetch_pending – Retrieves pending API documentation records.
2. validate_documents – Validates API specifications and supporting documentation.
3. write_results – Saves validation results.

## Validation Results

Latest recorded publishing-gate result:

| Validation | Status |
|---|---|
| OpenAPI Specification | PASS |
| Technical Documentation | PASS |
| User Guide | PASS |
| Reviewer Validation | PASS |
| Overall Publishing Gate | PASSED |

The Airflow DAG test completed successfully, with all three tasks succeeding.

## Execution

Start the Docker services:

docker compose up -d


Run the DAG test:

docker compose exec airflow-apiserver airflow dags test api_task_publishing 2026-12-26


Check the validation results:

Get-Content logs/api_task_results.json


## Project Outcome

The automated publishing-gate workflow successfully validated the API documentation and supporting materials. The latest recorded result confirms that all required validation checks passed.

## Repository

[Springer Capital – API Task Publishing]
(https://github.com/Hema123549/Springer-Capital-API-Task-Publishing)
