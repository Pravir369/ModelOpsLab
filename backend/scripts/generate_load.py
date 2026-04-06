"""Generate synthetic prediction traffic against the Model Ops Lab API.

Usage (from the backend/ directory):
    python -m scripts.generate_load
"""

import random
import time

import httpx

API_BASE = "http://localhost:8000/api"
TOTAL_REQUESTS = 200
SEED = 42

random.seed(SEED)


def _weighted_choice(options: list, weights: list):
    return random.choices(options, weights=weights, k=1)[0]


def _generate_customer() -> dict:
    """Build a single realistic customer record for churn prediction."""

    contract = _weighted_choice(
        ["Month-to-month", "One year", "Two year"],
        [0.55, 0.25, 0.20],
    )

    # Tenure correlates with contract length
    if contract == "Month-to-month":
        tenure = max(1, int(random.gauss(14, 12)))
    elif contract == "One year":
        tenure = max(1, int(random.gauss(30, 14)))
    else:
        tenure = max(1, int(random.gauss(50, 14)))
    tenure = min(tenure, 72)

    internet_service = _weighted_choice(
        ["Fiber optic", "DSL", "No"],
        [0.44, 0.34, 0.22],
    )
    has_internet = internet_service != "No"

    phone_service = _weighted_choice(["Yes", "No"], [0.90, 0.10])
    has_phone = phone_service == "Yes"

    # Monthly charges depend on services
    base_charge = 20.0
    if has_internet:
        base_charge += 30.0 if internet_service == "DSL" else 50.0
    if has_phone:
        base_charge += 5.0

    def _internet_addon():
        if not has_internet:
            return "No internet service"
        return _weighted_choice(["Yes", "No"], [0.40, 0.60])

    online_security = _internet_addon()
    online_backup = _internet_addon()
    device_protection = _internet_addon()
    tech_support = _internet_addon()
    streaming_tv = _internet_addon()
    streaming_movies = _internet_addon()

    addon_count = sum(
        1
        for s in [
            online_security, online_backup, device_protection,
            tech_support, streaming_tv, streaming_movies,
        ]
        if s == "Yes"
    )
    base_charge += addon_count * 8.0

    monthly_charges = round(base_charge + random.uniform(-3, 5), 2)
    monthly_charges = max(18.0, min(monthly_charges, 120.0))

    total_charges = round(monthly_charges * tenure + random.uniform(-50, 50), 2)
    total_charges = max(monthly_charges, total_charges)

    senior = _weighted_choice([0, 1], [0.84, 0.16])
    gender = _weighted_choice(["Male", "Female"], [0.50, 0.50])
    partner = _weighted_choice(["Yes", "No"], [0.48, 0.52])
    dependents = _weighted_choice(["Yes", "No"], [0.30, 0.70])

    paperless = _weighted_choice(["Yes", "No"], [0.60, 0.40])
    payment_method = _weighted_choice(
        [
            "Electronic check",
            "Mailed check",
            "Bank transfer (automatic)",
            "Credit card (automatic)",
        ],
        [0.34, 0.23, 0.22, 0.21],
    )

    multiple_lines = "No phone service" if not has_phone else _weighted_choice(["Yes", "No"], [0.42, 0.58])

    return {
        "gender": gender,
        "senior_citizen": senior,
        "partner": partner,
        "dependents": dependents,
        "tenure": tenure,
        "phone_service": phone_service,
        "multiple_lines": multiple_lines,
        "internet_service": internet_service,
        "online_security": online_security,
        "online_backup": online_backup,
        "device_protection": device_protection,
        "tech_support": tech_support,
        "streaming_tv": streaming_tv,
        "streaming_movies": streaming_movies,
        "contract": contract,
        "paperless_billing": paperless,
        "payment_method": payment_method,
        "monthly_charges": monthly_charges,
        "total_charges": total_charges,
    }


def main() -> None:
    print("\nModel Ops Lab — Synthetic Load Generator\n")

    with httpx.Client(timeout=30) as client:
        # Verify production model exists
        print("Checking for production model...")
        resp = client.get(f"{API_BASE}/registry/production/churn-model")
        if resp.status_code != 200:
            print(f"ERROR: No production model found (status {resp.status_code}).")
            print("Run the seed script first: python -m seed.seed_data")
            return
        model_info = resp.json()
        print(f"  Production model found: version={model_info.get('version', '?')}\n")

        latencies: list[float] = []
        churn_count = 0

        for i in range(1, TOTAL_REQUESTS + 1):
            customer = _generate_customer()

            start = time.perf_counter()
            resp = client.post(f"{API_BASE}/predict/", json=customer)
            elapsed_ms = (time.perf_counter() - start) * 1000
            latencies.append(elapsed_ms)

            if resp.status_code == 200:
                prediction = resp.json()
                if prediction.get("prediction") == 1:
                    churn_count += 1
            else:
                print(f"  [!] Request {i} failed: {resp.status_code}")

            if i % 20 == 0:
                avg_lat = sum(latencies[-20:]) / 20
                print(f"  Progress: {i}/{TOTAL_REQUESTS} requests sent  (batch avg latency: {avg_lat:.1f}ms)")

            time.sleep(random.uniform(0.05, 0.2))

    # Summary
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    churn_rate = churn_count / TOTAL_REQUESTS * 100

    print(f"\n{'='*50}")
    print(f"  Total predictions:  {TOTAL_REQUESTS}")
    print(f"  Avg latency:        {avg_latency:.1f}ms")
    print(f"  Churn predictions:  {churn_count} ({churn_rate:.1f}%)")
    print(f"  Stay predictions:   {TOTAL_REQUESTS - churn_count} ({100 - churn_rate:.1f}%)")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
