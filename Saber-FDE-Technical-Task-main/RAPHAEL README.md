# Forward Deployed Engineer Technical Task

## Overview

This repository contains my completed solution for the Bespoke Engineering Technical Task.
The goal was to query a local SQLite database, enrich customer data using the provided Social Profile API, push the enriched data back to the client system, and generate a final CSV report.

---

## Task Summary

The script performs the following steps:

1. **Query the database**

   * Selects all customers located in **Manchester** who placed an order since **1 September 2024**
   * Aggregates each customer's total spend

2. **Enrich data using the API**

   * Calls `GET http://localhost:5000/enrichment?email={email}` with header `X-API-KEY: SECRET_KEY_123`
   * Handles errors including rate limiting (429), random server errors (503), and missing profiles (404)
   * Implements exponential backoff retries

3. **Push enriched data to the submission API**

   * Posts to `POST http://localhost:5000/submission`
   * Handles transient failures with retries

4. **Generate output CSV**

   * Saves results to `enriched_customers.csv`
   * Columns:

     ```
     customer_id,name,email,total_spend,social_handle,success,reason
     ```

---

## Running the Solution

### 1. Setup Environment

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
./setup.sh                  # or setup.bat
```

This will install dependencies and start the API using Docker on `http://localhost:5000`.

### 2. Run Script

```bash
python enrich_customers.py
```

### 3. Output

A CSV file named `enriched_customers.csv` will be created in the project root containing all enriched data and submission results.

---

## Files

| File                      | Description                      |
| ------------------------- | -------------------------------- |
| `enrich_customers.py`     | Main solution script             |
| `enriched_customers.csv`  | Final output file                |
| `database/client_data.db` | Provided customer and order data |
| `api/`                    | Simulated Social Profile API     |
| `docker-compose.yml`      | Starts the API server            |
| `database.md`             | Database schema reference        |

---

## Notes

* The solution includes detailed logging for debugging and traceability.
* API rate limits, random errors, and missing profiles are handled gracefully.
* No changes were made to the provided API or database files.
