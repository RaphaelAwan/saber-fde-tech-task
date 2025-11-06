import sqlite3
import requests
import time
import logging
import csv


# Configuration
DB_PATH = "database/client_data.db"
SINCE_DATE = "2024-09-01 00:00:00"
ENRICH_API_URL = "http://localhost:5000/enrichment"
SUBMIT_API_URL = "http://localhost:5000/submission"
API_KEY = "SECRET_KEY_123"
MAX_RETRIES = 5
OUTPUT_CSV = "enriched_customers.csv"


# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()],
)


# Database
def get_recent_manchester_customers():
    """Query the database for Manchester customers with orders since SINCE_DATE."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    query = """
        SELECT 
            c.customer_id,
            c.name,
            c.email,
            SUM(o.order_total) AS total_spend
        FROM customers c
        JOIN orders o ON c.customer_id = o.customer_id
        WHERE c.city = 'Manchester'
          AND o.order_date >= ?
        GROUP BY c.customer_id, c.name, c.email
    """

    cursor.execute(query, (SINCE_DATE,))
    rows = cursor.fetchall()
    conn.close()

    customers = [
        {"customer_id": r[0], "name": r[1], "email": r[2], "total_spend": r[3]}
        for r in rows
    ]
    return customers


# Enrichment API
def enrich_customer(email, max_retries=MAX_RETRIES):
    """Call the enrichment API to get social handle."""
    headers = {"X-API-KEY": API_KEY}
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(ENRICH_API_URL, params={"email": email}, headers=headers, timeout=5)

            if response.status_code == 200:
                return response.json().get("social_handle"), "success"
            elif response.status_code == 404:
                return None, "profile_not_found"
            elif response.status_code == 429:
                wait_time = 2 ** attempt
                logging.warning(f"Rate limited for {email}. Waiting {wait_time}s before retry...")
                time.sleep(wait_time)
            elif 500 <= response.status_code < 600:
                wait_time = 2 ** attempt
                logging.warning(f"Server error for {email} ({response.status_code}). Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                return None, f"unexpected_status_{response.status_code}"

        except requests.RequestException as e:
            wait_time = 2 ** attempt
            logging.warning(f"Request failed for {email} ({e}). Retrying in {wait_time}s...")
            time.sleep(wait_time)

    return None, "failed_after_retries"


# Submission API
def submit_customer(customer_data, max_retries=MAX_RETRIES):
    """Submit enriched customer to submission API."""
    headers = {"X-API-KEY": API_KEY, "Content-Type": "application/json"}
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(SUBMIT_API_URL, json=customer_data, headers=headers, timeout=5)
            if response.status_code == 200:
                resp_json = response.json()
                if resp_json.get("status") == "success":
                    return True, "success"
                else:
                    wait_time = 2 ** attempt
                    logging.warning(f"Submission failed for {customer_data['email']}. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
            elif response.status_code == 429:
                wait_time = 2 ** attempt
                logging.warning(f"Submission rate limited for {customer_data['email']}. Waiting {wait_time}s...")
                time.sleep(wait_time)
            elif 500 <= response.status_code < 600:
                wait_time = 2 ** attempt
                logging.warning(f"Server error on submission for {customer_data['email']}. Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                return False, f"unexpected_status_{response.status_code}"
        except requests.RequestException as e:
            wait_time = 2 ** attempt
            logging.warning(f"Submission request failed for {customer_data['email']} ({e}). Retrying in {wait_time}s...")
            time.sleep(wait_time)

    return False, "failed_after_retries"


# Main Processing
def main():
    customers = get_recent_manchester_customers()
    logging.info(f"Retrieved {len(customers)} Manchester customers with recent orders.")

    results = []

    for customer in customers:
        email = customer["email"]
        social_handle, enrich_reason = enrich_customer(email)
        customer_record = customer.copy()
        customer_record["social_handle"] = social_handle

        # Only attempt submission if enrichment succeeded
        if social_handle:
            success, submit_reason = submit_customer(customer_record)
        else:
            success, submit_reason = False, enrich_reason

        customer_record["success"] = success
        customer_record["reason"] = submit_reason

        results.append(customer_record)

        logging.info(f"{email} -> social_handle: {social_handle}, success: {success}, reason: {submit_reason}")

    # Write results to CSV
    with open(OUTPUT_CSV, mode="w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "customer_id", "name", "email", "total_spend", "social_handle", "success", "reason"
        ])
        writer.writeheader()
        for row in results:
            writer.writerow(row)

    logging.info(f"CSV file written to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
