# Wrike Procurement Data Quality Automation

A Python-based procurement data quality solution that integrates with the Wrike REST API to retrieve procurement requests, validate data integrity, identify exceptions and generate structured reports.

## 1. Project Overview

The solution automates the identification of common procurement data-quality issues across procurement requests.

It retrieves task information from Wrike, extracts procurement fields, applies validation rules and generates exception reports for human review.

The integration uses read-only API access. It identifies issues without modifying procurement records in Wrike.

## 2. Core Capabilities

- **Wrike API integration:** Secure OAuth 2.0 authentication and read-only task retrieval.
- **Data extraction:** Extract procurement request IDs, purchase order numbers, suppliers and other relevant fields.
- **Duplicate detection:** Identify duplicate purchase order numbers and procurement request IDs.
- **Data validation:** Detect missing required fields and invalid purchase order formats.
- **Exception classification:** Categorise data-quality issues and assign severity.
- **Exception reporting:** Generate CSV reports for investigation.
- **Execution logging:** Maintain a record of automation runs and outcomes.
- **Automated testing:** Validate application behaviour through unit and integration-component tests.

## 3. Validation Rules

| Validation rule | Expected behaviour |
|---|---|
| Duplicate PO number | Flag all records sharing the same PO number |
| Duplicate request ID | Flag all records sharing the same request ID |
| Missing PO number | Raise a high-severity exception |
| Invalid PO format | Flag references that do not follow the expected format |
| Valid procurement record | Pass validation without exceptions |

Expected PO format: `PO-YYYY-NNNN`

Example: `PO-2027-0001`

## 4. Technology Stack

- Python
- Wrike REST API
- OAuth 2.0
- Requests
- python-dotenv
- CSV
- pytest
- Git and GitHub
- Postman

## 5. Solution Architecture

The automation follows this processing flow:

1. Authenticate with Wrike using OAuth 2.0.
2. Retrieve procurement tasks through the Wrike REST API.
3. Extract structured procurement information from task descriptions.
4. Apply data-quality validation rules.
5. Identify and classify exceptions.
6. Generate CSV exception reports.
7. Record execution details.

## 6. Project Structure

```text
Wrike_Procurement_Automation/
│
├── scripts/
│   ├── execution_logger.py
│   ├── fetch_procurement_tasks.py
│   ├── test_wrike_connection.py
│   ├── validate_procurement.py
│   ├── validate_wrike_tasks.py
│   ├── wrike_auth.py
│   ├── wrike_exchange_token.py
│   └── wrike_client.py
│
├── tests/
│   ├── test_execution_logger.py
│   ├── test_validation.py
│   ├── test_wrike_validation.py
│   └── test_wrike_client.py
│
├── data/
│   └── procurement_requests.csv
│
├── reports/
│   ├── execution_log.csv
│   ├── procurement_exceptions.csv
│   └── wrike_procurement_exceptions.csv
│
├── .env
├── .gitignore
└── README.md
```

## 7. Test Results

The current automated test suite contains **31 passing tests**.

The live Wrike validation run retrieved six procurement tasks and identified six data-quality exceptions:

| Exception type | Records flagged |
|---|---:|
| Duplicate PO number | 2 |
| Duplicate request ID | 2 |
| Missing PO number | 1 |
| Invalid PO format | 1 |
| **Total** | **6** |

The generated exception report is saved in the `reports/` directory.

## 8. Security and Controls

- OAuth 2.0 authentication.
- Read-only Wrike API permissions.
- Environment variables for credentials and tokens.
- `.env` excluded from Git tracking.
- Temporary OAuth security state stored locally.
- No automatic correction or modification of source procurement records.
- Exceptions are identified for human investigation.

## 9. Setup

### Prerequisites

- Python 3.10 or later.
- Access to a Wrike account and API application.
- Git.

### Install dependencies

```bash
pip install requests python-dotenv pytest
```

### Configure environment variables

Create a local `.env` file containing:

```text
WRIKE_CLIENT_ID=
WRIKE_CLIENT_SECRET=
WRIKE_REDIRECT_URI=
WRIKE_ACCESS_TOKEN=
WRIKE_REFRESH_TOKEN=
WRIKE_API_HOST=
FOLDER_ID=
```

Populate the values using your Wrike application configuration. Never commit credentials or tokens.

### Authenticate with Wrike

```bash
python scripts/wrike_auth.py
```

Complete the authorization in your browser, then exchange the authorization code:

```bash
python scripts/wrike_exchange_token.py
```

### Test the API connection

```bash
python scripts/test_wrike_connection.py
```

### Retrieve procurement tasks

```bash
python scripts/fetch_procurement_tasks.py
```

### Run procurement validation

```bash
python scripts/validate_wrike_tasks.py
```

### Run automated tests

```bash
python -m pytest -v
```

## 10. Project Status

**Current milestone: Wrike API integration and procurement validation successfully verified.**

The solution demonstrates API integration, Python automation, data-quality controls, exception management, testing and controlled delivery.

Future enhancements may include workflow orchestration, automated notifications, dashboard reporting and human approval workflows.