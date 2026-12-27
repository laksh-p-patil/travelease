"""
Automated verification script that exercises EVERY subpart (A.1-A.6, B.1-B.6,
C.1-C.6, D.1-D.5) so you can confirm everything works before presenting.
It also tries wrong inputs. All files go to a temporary folder, so your real
data/ folder is never changed.
"""

import os
import tempfile

import part_a_packages as part_a
import part_b_bookings as part_b
import part_c_analytics as part_c
import part_d_reports_data as part_d


def run_all_checks(data_dir):
    packages = {}
    customers = {}
    bookings = {}
    payments = []

    print("=== TESTING PART A: TRAVEL PACKAGE MANAGEMENT ===")
    # A.1 Add packages
    assert part_a.add_package(packages, "PKG101", "Goa", 4, 12000, 15)[0]
    assert part_a.add_package(packages, "PKG102", "Manali", 5, 15000, 10)[0]
    assert part_a.add_package(packages, "PKG103", "Kerala", 6, 18000, 4)[0]
    assert part_a.add_package(packages, "PKG104", "Jaipur", 3, 9000, 20)[0]
    assert part_a.add_package(packages, "PKG105", "Ladakh", 7, 25000, 5)[0]
    # Duplicate ID rejected
    assert not part_a.add_package(packages, "PKG101", "Goa", 4, 12000, 15)[0]

    # A.2 Display all
    part_a.display_all_packages(packages)

    # A.3 Search by ID and by destination
    assert len(part_a.search_packages(packages, "PKG102")) == 1
    assert len(part_a.search_packages(packages, "goa")) == 1

    # A.4 Update package details
    assert part_a.update_package(packages, "PKG104", price=9500, available_seats=18)[0]
    assert packages["PKG104"]["price"] == 9500.0
    assert packages["PKG104"]["available_seats"] == 18

    # A.5 Display packages within budget
    within_15k = part_a.get_packages_within_budget(packages, 15000)
    assert len(within_15k) == 3  # Goa, Manali, Jaipur

    # A.6 Limited availability
    limited = part_a.get_limited_availability_packages(packages, seat_threshold=5)
    assert {p["package_id"] for p in limited} == {"PKG103", "PKG105"}
    # Wrong inputs
    assert not part_a.add_package(packages, "  ", "Goa", 4, 12000, 15)[0]           # blank ID
    assert not part_a.add_package(packages, "PKG9", " ", 4, 12000, 15)[0]           # blank destination
    assert not part_a.add_package(packages, "PKG9", "Goa", 4, float("nan"), 15)[0]  # not a real price
    assert not part_a.update_package(packages, "PKG101", destination="Delhi", price=-1)[0]
    assert packages["PKG101"]["destination"] == "Goa"  # a failed update changes nothing
    assert part_a.search_packages(packages, " ") == []
    print("Part A (A.1 - A.6) PASSED!\n")

    print("=== TESTING PART B: BOOKING MANAGEMENT ===")
    # B.1 Register customers
    assert part_b.register_customer(customers, "CUST01", "Aarav Sharma", "9000000001")[0]
    assert part_b.register_customer(customers, "CUST02", "Diya Nair", "9000000002")[0]
    assert part_b.register_customer(customers, "CUST03", "Rohan Verma", "9000000003")[0]

    # B.3 Verify package availability
    assert part_b.verify_package_availability(packages, "PKG103", 4)[0]
    assert not part_b.verify_package_availability(packages, "PKG103", 5)[0]

    # B.4 Calculate booking cost
    assert part_b.calculate_booking_cost(packages["PKG101"], 2) == 24000.0

    # B.2 Create bookings + B.6 Seat deduction
    assert part_b.create_booking(bookings, customers, packages, payments, "BK001", "CUST01", "PKG101", 2, "2026-10-12")[0]
    assert packages["PKG101"]["available_seats"] == 13
    # Duplicate booking ID prevented
    assert not part_b.create_booking(bookings, customers, packages, payments, "BK001", "CUST01", "PKG101", 1, "2026-10-12")[0]

    assert part_b.create_booking(bookings, customers, packages, payments, "BK002", "CUST02", "PKG102", 3, "2026-10-20")[0]
    assert part_b.create_booking(bookings, customers, packages, payments, "BK003", "CUST01", "PKG105", 2, "2026-11-05")[0]
    assert part_b.create_booking(bookings, customers, packages, payments, "BK004", "CUST03", "PKG101", 4, "2026-11-18")[0]
    assert part_b.create_booking(bookings, customers, packages, payments, "BK005", "CUST02", "PKG103", 2, "2026-12-03")[0]
    assert part_b.create_booking(bookings, customers, packages, payments, "BK006", "CUST03", "PKG104", 2, "2026-12-10")[0]

    # B.5 Cancellation + B.6 Seat restoration
    seats_before = packages["PKG104"]["available_seats"]
    assert part_b.cancel_booking(bookings, packages, payments, "BK006")[0]
    assert bookings["BK006"]["status"] == "Cancelled"
    assert packages["PKG104"]["available_seats"] == seats_before + 2
    # Wrong inputs
    assert not part_b.register_customer(customers, " ", "Test", "9000000001")[0]   # blank ID
    assert not part_b.register_customer(customers, "CUST9", "Test", "abc")[0]      # not a number
    assert not part_b.register_customer(customers, "CUST9", "Test", "12345")[0]    # too short
    assert part_b.calculate_booking_cost(packages["PKG101"], -3) == 0.0
    seats_before = packages["PKG101"]["available_seats"]
    for bad_id, bad_date in [(" ", "2026-10-12"), ("BK9", "hello"), ("BK9", "2026-02-30"), ("BK9", "2999-01-01")]:
        assert not part_b.create_booking(
            bookings, customers, packages, payments, bad_id, "CUST02", "PKG101", 1, bad_date)[0]
    # Same customer, package and date as BK001, only the booking ID is different
    assert not part_b.create_booking(
        bookings, customers, packages, payments, "BK9", "CUST01", "PKG101", 1, "2026-10-12")[0]
    assert packages["PKG101"]["available_seats"] == seats_before  # failed bookings change nothing
    assert len(payments) == 7
    assert not part_b.cancel_booking(bookings, packages, payments, "BK006")[0]  # already cancelled
    print("Part B (B.1 - B.6) PASSED!\n")

    print("=== TESTING PART C: TOURISM ANALYTICS ===")
    # C.1 Top 3 popular destinations
    part_c.display_top_destinations(bookings)
    top3 = part_c.get_top_destinations(bookings, 3)
    assert top3[0][0] == "Goa"  # 2 confirmed bookings

    # C.2 Total booking revenue (excludes cancelled BK006)
    # BK001=24000, BK002=45000, BK003=50000, BK004=48000, BK005=36000 -> 203000
    total_rev = part_c.calculate_total_revenue(bookings)
    assert total_rev == 203000.0, f"Expected 203000.0, got {total_rev}"

    # C.3 Highest-revenue package -> PKG101 (Goa: 24000 + 48000 = 72000)
    best = part_c.get_highest_revenue_packages(bookings, packages)
    assert best == [("PKG101", "Goa", 72000.0)], f"Unexpected result: {best}"

    # C.4 Average booking value -> 203000 / 5 = 40600
    avg_val = part_c.calculate_average_booking_value(bookings)
    assert avg_val == 40600.0, f"Expected 40600.0, got {avg_val}"

    # C.5 Destination-wise statistics
    part_c.display_destination_statistics(bookings)

    # C.6 Frequently travelling customers (CUST01 and CUST02 have 2 confirmed bookings)
    part_c.display_frequent_customers(bookings, customers, min_bookings=2)
    freq = part_c.get_frequent_customers(bookings, customers, min_bookings=2)
    assert {c["customer_id"] for c in freq} == {"CUST01", "CUST02"}
    print("Part C (C.1 - C.6) PASSED!\n")

    print("=== TESTING PART D: REPORTS AND DATA MANAGEMENT ===")
    # D.1 Save packages CSV
    csv_path = part_d.save_packages_csv(packages, os.path.join(data_dir, "packages.csv"))
    assert os.path.exists(csv_path)

    # D.2 Save bookings & customers JSON
    bk_path = part_d.save_bookings_json(bookings, os.path.join(data_dir, "bookings.json"))
    cust_path = part_d.save_customers_json(customers, os.path.join(data_dir, "customers.json"))
    assert os.path.exists(bk_path) and os.path.exists(cust_path)

    # D.3 Payment records (6 Paid + 1 Refunded = 7)
    part_d.display_payment_records(payments)
    pay_path = part_d.save_payments_json(payments, os.path.join(data_dir, "payments.json"))
    assert os.path.exists(pay_path)
    assert len(payments) == 7

    # D.4 Load previous records back from disk
    lp, lc, lb, lpay = part_d.load_all_data(data_dir)
    assert len(lp) == 5
    assert len(lc) == 3
    assert len(lb) == 6
    assert len(lpay) == 7

    # D.5 Monthly booking & revenue report
    report_path = part_d.display_and_export_monthly_report(lb, export_csv=True, data_dir=data_dir)
    assert os.path.exists(report_path)
    # A damaged file must not stop the program
    bookings_path = os.path.join(data_dir, "bookings.json")
    with open(bookings_path, "w", encoding="utf-8") as file:
        file.write('{"BK')
    assert part_d.load_bookings_json(bookings_path) == {}
    assert os.path.exists(bookings_path + ".damaged")
    print("Part D (D.1 - D.5) PASSED!\n")

    print("ALL 23 SUBPARTS VERIFIED SUCCESSFULLY!")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp_folder:
        run_all_checks(temp_folder)
