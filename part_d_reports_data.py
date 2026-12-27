"""
================================================================================
PART D: REPORTS AND DATA MANAGEMENT
================================================================================
Covers:
  D.1 - Save travel packages in CSV (and load them back)
  D.2 - Store customer bookings in JSON (plus customers JSON)
  D.3 - Maintain payment records (record, save, load, display)
  D.4 - Load previous booking records (along with packages, customers, payments)
  D.5 - Generate monthly booking and revenue reports
================================================================================
"""

import csv
import json
import os
from datetime import datetime

# Default folder for all stored data files
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PACKAGES_CSV = os.path.join(DATA_DIR, "packages.csv")
BOOKINGS_JSON = os.path.join(DATA_DIR, "bookings.json")
CUSTOMERS_JSON = os.path.join(DATA_DIR, "customers.json")
PAYMENTS_JSON = os.path.join(DATA_DIR, "payments.json")


def _ensure_folder(filepath):
    """Create the folder that will hold this file if it does not exist yet."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)


def _set_aside_damaged_file(filepath):
    """Rename an unreadable file so the program can start and the file is not lost."""
    os.replace(filepath, filepath + ".damaged")
    print(f"Warning: {os.path.basename(filepath)} could not be read. It was renamed to "
          f"{os.path.basename(filepath)}.damaged and this data starts empty.")


def _load_json(filepath, empty, required_fields):
    """Load a JSON file. Return `empty` if the file is missing or damaged."""
    if not os.path.exists(filepath):
        return empty

    try:
        with open(filepath, mode="r", encoding="utf-8") as file:
            data = json.load(file)

        # The file must hold the expected type ({} or []) and complete records
        if type(data) is not type(empty):
            raise ValueError("wrong type of data")
        records = data.values() if isinstance(data, dict) else data
        for record in records:
            for field in required_fields:
                record[field]
        return data
    except (ValueError, KeyError, TypeError):
        _set_aside_damaged_file(filepath)
        return empty


# ------------------------------------------------------------------------------
# D.1 - Save Travel Packages in CSV (and Load from CSV)
# ------------------------------------------------------------------------------
def save_packages_csv(packages, filepath=PACKAGES_CSV):
    """Save all travel packages to a CSV file."""
    _ensure_folder(filepath)
    fieldnames = ["package_id", "destination", "duration", "price", "available_seats"]

    with open(filepath, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for pkg in packages.values():
            writer.writerow(pkg)

    return filepath


def load_packages_csv(filepath=PACKAGES_CSV):
    """Load travel packages from a CSV file into a dictionary keyed by package_id."""
    packages = {}
    if not os.path.exists(filepath):
        return packages

    try:
        # utf-8-sig also reads files that were saved again from Excel
        with open(filepath, mode="r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            for row in reader:
                pkg_id = row["package_id"]
                packages[pkg_id] = {
                    "package_id": pkg_id,
                    "destination": row["destination"],
                    "duration": int(row["duration"]),
                    "price": float(row["price"]),
                    "available_seats": int(row["available_seats"]),
                }
    except (ValueError, KeyError, TypeError):
        # CSV values are text, so int()/float() fail if a cell was damaged
        _set_aside_damaged_file(filepath)
        return {}

    return packages


# ------------------------------------------------------------------------------
# D.2 - Store Customer Bookings in JSON (and Customers JSON)
# ------------------------------------------------------------------------------
def save_bookings_json(bookings, filepath=BOOKINGS_JSON):
    """Save all customer bookings to a JSON file."""
    _ensure_folder(filepath)
    with open(filepath, mode="w", encoding="utf-8") as file:
        json.dump(bookings, file, indent=4)
    return filepath


def save_customers_json(customers, filepath=CUSTOMERS_JSON):
    """Save all registered customers to a JSON file."""
    _ensure_folder(filepath)
    with open(filepath, mode="w", encoding="utf-8") as file:
        json.dump(customers, file, indent=4)
    return filepath


def load_customers_json(filepath=CUSTOMERS_JSON):
    """Load registered customers from JSON."""
    return _load_json(filepath, {}, ["customer_id", "name", "contact"])


# ------------------------------------------------------------------------------
# D.3 - Maintain Payment Records
# ------------------------------------------------------------------------------
def record_payment(payments, booking_id, customer_id, amount, status="Paid", payment_date=None):
    """Add a new payment (or refund) entry to the payments list."""
    if payment_date is None:
        payment_date = datetime.now().strftime("%Y-%m-%d")

    payment_id = f"PAY{len(payments) + 1:04d}"
    entry = {
        "payment_id": payment_id,
        "booking_id": booking_id,
        "customer_id": customer_id,
        "amount": round(float(amount), 2),
        "status": status,          # "Paid" or "Refunded"
        "payment_date": payment_date,
    }
    payments.append(entry)
    return entry


def save_payments_json(payments, filepath=PAYMENTS_JSON):
    """Save all payment records to a JSON file."""
    _ensure_folder(filepath)
    with open(filepath, mode="w", encoding="utf-8") as file:
        json.dump(payments, file, indent=4)
    return filepath


def load_payments_json(filepath=PAYMENTS_JSON):
    """Load payment records from JSON."""
    return _load_json(
        filepath, [], ["payment_id", "booking_id", "customer_id", "amount", "status", "payment_date"]
    )


def display_payment_records(payments):
    """Print all payment records in a clean table."""
    if not payments:
        print("\nNo payment records found.")
        return

    print("\n--- Payment Records ---")
    print("=" * 82)
    print(
        f"{'Payment ID':<12} {'Booking ID':<12} {'Customer ID':<13} "
        f"{'Amount (INR)':<15} {'Status':<12} {'Date':<12}"
    )
    print("-" * 82)
    for p in payments:
        print(
            f"{p['payment_id']:<12} {p['booking_id']:<12} {p['customer_id']:<13} "
            f"{p['amount']:<15.2f} {p['status']:<12} {p['payment_date']:<12}"
        )
    print("=" * 82)


# ------------------------------------------------------------------------------
# D.4 - Load Previous Booking Records
# ------------------------------------------------------------------------------
def load_bookings_json(filepath=BOOKINGS_JSON):
    """Load previous customer booking records from JSON."""
    return _load_json(
        filepath, {},
        ["booking_id", "customer_id", "package_id", "destination",
         "num_travellers", "total_cost", "status", "booking_date"],
    )


def load_all_data(data_dir=DATA_DIR):
    """Convenience function to load packages, customers, bookings, and payments."""
    packages = load_packages_csv(os.path.join(data_dir, "packages.csv"))
    customers = load_customers_json(os.path.join(data_dir, "customers.json"))
    bookings = load_bookings_json(os.path.join(data_dir, "bookings.json"))
    payments = load_payments_json(os.path.join(data_dir, "payments.json"))
    return packages, customers, bookings, payments


def save_all_data(packages, customers, bookings, payments, data_dir=DATA_DIR):
    """Convenience function to persist all 4 datasets at once."""
    save_packages_csv(packages, os.path.join(data_dir, "packages.csv"))
    save_customers_json(customers, os.path.join(data_dir, "customers.json"))
    save_bookings_json(bookings, os.path.join(data_dir, "bookings.json"))
    save_payments_json(payments, os.path.join(data_dir, "payments.json"))


# ------------------------------------------------------------------------------
# D.5 - Generate Monthly Booking and Revenue Reports
# ------------------------------------------------------------------------------
def generate_monthly_report(bookings):
    """
    Group confirmed bookings by month (YYYY-MM) and calculate:
      - number of confirmed bookings
      - total travellers
      - total revenue
    Also counts cancelled bookings per month for completeness.
    """
    monthly = {}

    for b in bookings.values():
        # Extract 'YYYY-MM' from 'YYYY-MM-DD'
        month_key = b["booking_date"][:7]

        if month_key not in monthly:
            monthly[month_key] = {
                "confirmed_bookings": 0,
                "cancelled_bookings": 0,
                "travellers": 0,
                "revenue": 0.0,
            }

        if b["status"] == "Confirmed":
            monthly[month_key]["confirmed_bookings"] += 1
            monthly[month_key]["travellers"] += b["num_travellers"]
            monthly[month_key]["revenue"] += b["total_cost"]
        else:
            monthly[month_key]["cancelled_bookings"] += 1

    # Round revenue values cleanly
    for month_key in monthly:
        monthly[month_key]["revenue"] = round(monthly[month_key]["revenue"], 2)

    return dict(sorted(monthly.items()))


def display_and_export_monthly_report(bookings, export_csv=True, data_dir=DATA_DIR):
    """Display the monthly booking & revenue report and optionally export it to CSV."""
    report = generate_monthly_report(bookings)
    if not report:
        print("\nNo booking records available to generate a monthly report.")
        return None

    print("\n--- Monthly Booking and Revenue Report ---")
    print("=" * 80)
    print(
        f"{'Month':<10} {'Confirmed':<12} {'Cancelled':<12} "
        f"{'Travellers':<14} {'Revenue (INR)':<18}"
    )
    print("-" * 80)

    grand_total_revenue = 0.0
    for month, stats in report.items():
        grand_total_revenue += stats["revenue"]
        print(
            f"{month:<10} {stats['confirmed_bookings']:<12} "
            f"{stats['cancelled_bookings']:<12} {stats['travellers']:<14} "
            f"{stats['revenue']:<18.2f}"
        )
    print("-" * 80)
    print(f"{'TOTAL':<48} INR {grand_total_revenue:.2f}")
    print("=" * 80)

    if export_csv:
        report_path = os.path.join(data_dir, "monthly_report.csv")
        _ensure_folder(report_path)
        with open(report_path, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["Month", "Confirmed Bookings", "Cancelled Bookings", "Travellers", "Revenue (INR)"])
            for month, stats in report.items():
                writer.writerow([
                    month,
                    stats["confirmed_bookings"],
                    stats["cancelled_bookings"],
                    stats["travellers"],
                    stats["revenue"],
                ])
        print(f"Report exported to: {report_path}")
        return report_path

    return None
