"""
================================================================================
TravelEase - Travel Booking & Tourism Management System
Main Menu-Driven CLI Application
================================================================================
Run this file to launch the interactive backend menu:
    python3 main.py
================================================================================
"""

import part_a_packages as part_a
import part_b_bookings as part_b
import part_c_analytics as part_c
import part_d_reports_data as part_d


# Largest number a user may type (100 crore)
MAX_NUMBER = 1_000_000_000


# Helper functions for safe numeric input
def input_int(prompt, allow_blank=False):
    while True:
        raw = input(prompt).strip()
        if allow_blank and raw == "":
            return None
        try:
            number = int(raw)
        except ValueError:
            print("Invalid input. Please enter a whole number.")
            continue
        if abs(number) <= MAX_NUMBER:
            return number
        print("That number is too large.")


def input_float(prompt, allow_blank=False):
    while True:
        raw = input(prompt).strip()
        if allow_blank and raw == "":
            return None
        try:
            number = float(raw)
        except ValueError:
            print("Invalid input. Please enter a valid number.")
            continue
        # This check also fails for 'nan' and 'inf'
        if abs(number) <= MAX_NUMBER:
            return number
        print("Please enter a normal number that is not too large.")


def input_min_int(prompt, minimum, allow_blank=False):
    """Keep asking until the user enters a whole number that is at least `minimum`."""
    while True:
        number = input_int(prompt, allow_blank)
        if number is None or number >= minimum:
            return number
        print(f"Please enter {minimum} or more.")


def auto_save(packages, customers, bookings, payments):
    """Save after every change, so nothing is lost if the program closes early."""
    try:
        part_d.save_all_data(packages, customers, bookings, payments)
        return True
    except OSError as error:
        print(f"Warning: could not save to the data folder ({error}).")
        return False


# ==============================================================================
# SUB-MENU A: TRAVEL PACKAGE MANAGEMENT
# ==============================================================================
def menu_part_a(packages, customers, bookings, payments):
    while True:
        print("\n--- PART A: TRAVEL PACKAGE MANAGEMENT ---")
        print("1. [A.1] Add Travel Package")
        print("2. [A.2] Display All Travel Packages")
        print("3. [A.3] Search Packages by Destination or ID")
        print("4. [A.4] Update Package Details")
        print("5. [A.5] Display Packages Within a Specified Budget")
        print("6. [A.6] Identify Packages with Limited Availability")
        print("0. Back to Main Menu")

        choice = input("Select an option: ").strip()

        if choice == "1":
            pkg_id = input("Package ID (e.g., PKG101): ")
            dest = input("Destination (e.g., Goa): ")
            duration = input_int("Duration (days): ")
            price = input_float("Price per traveller (INR): ")
            seats = input_int("Available seats: ")
            ok, msg = part_a.add_package(packages, pkg_id, dest, duration, price, seats)
            print(msg)
            if ok:
                auto_save(packages, customers, bookings, payments)

        elif choice == "2":
            part_a.display_all_packages(packages)

        elif choice == "3":
            query = input("Enter Package ID or Destination to search: ")
            matches = part_a.search_packages(packages, query)
            part_a.display_package_list(matches, f"Search Results for '{query}'")

        elif choice == "4":
            pkg_id = input("Enter Package ID to update: ")
            print("Leave a field blank to keep its current value.")
            dest = input("New Destination: ")
            duration = input_int("New Duration (days): ", allow_blank=True)
            price = input_float("New Price (INR): ", allow_blank=True)
            seats = input_int("New Available Seats: ", allow_blank=True)
            ok, msg = part_a.update_package(
                packages, pkg_id,
                destination=dest if dest.strip() else None,
                duration=duration,
                price=price,
                available_seats=seats,
            )
            print(msg)
            if ok:
                auto_save(packages, customers, bookings, payments)

        elif choice == "5":
            budget = input_float("Enter maximum budget per traveller (INR): ")
            affordable = part_a.get_packages_within_budget(packages, budget)
            part_a.display_package_list(affordable, f"Packages Within INR {budget:.2f}")

        elif choice == "6":
            threshold = input_min_int("Seat threshold (press Enter for default 5): ", 1, allow_blank=True)
            if threshold is None:
                threshold = 5
            limited = part_a.get_limited_availability_packages(packages, seat_threshold=threshold)
            part_a.display_package_list(limited, f"Limited Availability (<= {threshold} seats)")

        elif choice == "0":
            break
        else:
            print("Invalid choice. Please try again.")


# ==============================================================================
# SUB-MENU B: BOOKING MANAGEMENT
# ==============================================================================
def menu_part_b(packages, customers, bookings, payments):
    while True:
        print("\n--- PART B: BOOKING MANAGEMENT ---")
        print("1. [B.1] Register Customer")
        print("2. [B.2/B.3/B.4/B.6] Create Booking (verifies seats, calculates cost, updates seats)")
        print("3. [B.3] Verify Package Availability")
        print("4. [B.4] Calculate Total Booking Cost (Estimate)")
        print("5. [B.5/B.6] Process Booking Cancellation (restores seats)")
        print("6. View All Customers")
        print("7. View All Bookings")
        print("0. Back to Main Menu")

        choice = input("Select an option: ").strip()

        if choice == "1":
            cid = input("Customer ID (e.g., CUST01): ")
            name = input("Customer Name: ")
            contact = input("Contact Number (10 digits): ")
            ok, msg = part_b.register_customer(customers, cid, name, contact)
            print(msg)
            if ok:
                auto_save(packages, customers, bookings, payments)

        elif choice == "2":
            bid = input("Booking ID (e.g., BK001): ")
            cid = input("Customer ID: ")
            pid = input("Package ID: ")
            travellers = input_int("Number of Travellers: ")
            date_str = input("Booking Date YYYY-MM-DD (press Enter for today): ").strip()
            ok, msg = part_b.create_booking(
                bookings, customers, packages, payments,
                bid, cid, pid, travellers,
                booking_date=date_str if date_str else None,
            )
            print(msg)
            if ok:
                auto_save(packages, customers, bookings, payments)

        elif choice == "3":
            pid = input("Package ID: ")
            travellers = input_int("Number of Travellers: ")
            ok, msg = part_b.verify_package_availability(packages, pid, travellers)
            print(("Available: " if ok else "Unavailable: ") + msg)

        elif choice == "4":
            pid = input("Package ID: ").strip().upper()
            if pid not in packages:
                print(f"Package ID '{pid}' not found.")
            else:
                travellers = input_min_int("Number of Travellers: ", 1)
                cost = part_b.calculate_booking_cost(packages[pid], travellers)
                print(f"Estimated Total Cost for {travellers} traveller(s): INR {cost:.2f}")

        elif choice == "5":
            bid = input("Booking ID to cancel: ")
            ok, msg = part_b.cancel_booking(bookings, packages, payments, bid)
            print(msg)
            if ok:
                auto_save(packages, customers, bookings, payments)

        elif choice == "6":
            part_b.display_all_customers(customers)

        elif choice == "7":
            part_b.display_all_bookings(bookings)

        elif choice == "0":
            break
        else:
            print("Invalid choice. Please try again.")


# ==============================================================================
# SUB-MENU C: TOURISM ANALYTICS
# ==============================================================================
def menu_part_c(packages, customers, bookings):
    while True:
        print("\n--- PART C: TOURISM ANALYTICS ---")
        print("1. [C.1] Display Top 3 Most Popular Destinations")
        print("2. [C.2] Calculate Total Booking Revenue")
        print("3. [C.3] Identify Highest-Revenue Travel Package")
        print("4. [C.4] Calculate Average Booking Value")
        print("5. [C.5] Display Destination-Wise Booking Statistics")
        print("6. [C.6] Identify Frequently Travelling Customers")
        print("0. Back to Main Menu")

        choice = input("Select an option: ").strip()

        if choice == "1":
            part_c.display_top_destinations(bookings)

        elif choice == "2":
            revenue = part_c.calculate_total_revenue(bookings)
            print(f"\nTotal Confirmed Booking Revenue: INR {revenue:.2f}")

        elif choice == "3":
            best_packages = part_c.get_highest_revenue_packages(bookings, packages)
            if not best_packages:
                print("\nNo confirmed bookings available.")
            for pkg_id, dest, rev in best_packages:
                print(f"\nHighest-Revenue Package: {pkg_id} ({dest}) -> INR {rev:.2f}")

        elif choice == "4":
            avg = part_c.calculate_average_booking_value(bookings)
            print(f"\nAverage Booking Value: INR {avg:.2f}")

        elif choice == "5":
            part_c.display_destination_statistics(bookings)

        elif choice == "6":
            min_b = input_min_int("Minimum bookings to qualify (press Enter for default 2): ", 1, allow_blank=True)
            if min_b is None:
                min_b = 2
            part_c.display_frequent_customers(bookings, customers, min_bookings=min_b)

        elif choice == "0":
            break
        else:
            print("Invalid choice. Please try again.")


# ==============================================================================
# SUB-MENU D: REPORTS AND DATA MANAGEMENT
# ==============================================================================
def menu_part_d(packages, customers, bookings, payments):
    while True:
        print("\n--- PART D: REPORTS AND DATA MANAGEMENT ---")
        print("1. [D.1] Save Travel Packages to CSV")
        print("2. [D.2] Store Customer Bookings in JSON")
        print("3. [D.3] View & Save Payment Records")
        print("4. [D.4] Load Previous Booking Records (and all saved data)")
        print("5. [D.5] Generate Monthly Booking and Revenue Report")
        print("0. Back to Main Menu")

        choice = input("Select an option: ").strip()

        if choice == "1":
            path = part_d.save_packages_csv(packages)
            print(f"Packages saved to CSV: {path}")

        elif choice == "2":
            path_b = part_d.save_bookings_json(bookings)
            path_c = part_d.save_customers_json(customers)
            print(f"Bookings saved to JSON: {path_b}")
            print(f"Customers saved to JSON: {path_c}")

        elif choice == "3":
            part_d.display_payment_records(payments)
            path = part_d.save_payments_json(payments)
            print(f"Payment records saved to: {path}")

        elif choice == "4":
            loaded_pkgs, loaded_custs, loaded_bks, loaded_pays = part_d.load_all_data()
            packages.clear()
            packages.update(loaded_pkgs)
            customers.clear()
            customers.update(loaded_custs)
            bookings.clear()
            bookings.update(loaded_bks)
            payments.clear()
            payments.extend(loaded_pays)
            print(
                f"Loaded {len(packages)} packages, {len(customers)} customers, "
                f"{len(bookings)} bookings, {len(payments)} payment records."
            )

        elif choice == "5":
            part_d.display_and_export_monthly_report(bookings, export_csv=True)

        elif choice == "0":
            break
        else:
            print("Invalid choice. Please try again.")


# ==============================================================================
# SAMPLE DATA LOADER (Handy for quick hackathon judge demos!)
# ==============================================================================
def load_sample_demo_data(packages, customers, bookings, payments):
    """Populate realistic sample packages, customers, and bookings for demo."""
    packages.clear()
    customers.clear()
    bookings.clear()
    payments.clear()

    # Sample Packages (Part A.1)
    part_a.add_package(packages, "PKG101", "Goa", 4, 12000, 15)
    part_a.add_package(packages, "PKG102", "Manali", 5, 15000, 10)
    part_a.add_package(packages, "PKG103", "Kerala", 6, 18000, 4)   # limited seats
    part_a.add_package(packages, "PKG104", "Jaipur", 3, 9000, 20)
    part_a.add_package(packages, "PKG105", "Ladakh", 7, 25000, 5)   # limited seats

    # Sample Customers (Part B.1)
    part_b.register_customer(customers, "CUST01", "Aarav Sharma", "9000000001")
    part_b.register_customer(customers, "CUST02", "Diya Nair", "9000000002")
    part_b.register_customer(customers, "CUST03", "Rohan Verma", "9000000003")
    part_b.register_customer(customers, "CUST04", "Meera Iyer", "9000000004")

    # Sample Bookings across multiple months (Part B.2)
    part_b.create_booking(bookings, customers, packages, payments, "BK001", "CUST01", "PKG101", 2, "2026-10-12")
    part_b.create_booking(bookings, customers, packages, payments, "BK002", "CUST02", "PKG102", 3, "2026-10-20")
    part_b.create_booking(bookings, customers, packages, payments, "BK003", "CUST01", "PKG105", 2, "2026-11-05")
    part_b.create_booking(bookings, customers, packages, payments, "BK004", "CUST03", "PKG101", 4, "2026-11-18")
    part_b.create_booking(bookings, customers, packages, payments, "BK005", "CUST02", "PKG103", 2, "2026-12-03")
    part_b.create_booking(bookings, customers, packages, payments, "BK006", "CUST04", "PKG104", 3, "2026-12-10")
    part_b.create_booking(bookings, customers, packages, payments, "BK007", "CUST01", "PKG101", 1, "2026-12-15")

    # Save immediately so CSV & JSON files are ready in data/
    if auto_save(packages, customers, bookings, payments):
        print("\nSample demo data loaded and saved to data/ folder!")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
def main():
    # Automatically load any previously saved data on startup (Part D.4)
    packages, customers, bookings, payments = part_d.load_all_data()
    print("=" * 65)
    print("   Welcome to TravelEase - Travel Booking & Tourism System")
    print("=" * 65)
    print(
        f"Startup load: {len(packages)} packages, {len(customers)} customers, "
        f"{len(bookings)} bookings, {len(payments)} payments."
    )

    while True:
        print("\n================ MAIN MENU ================")
        print("A. Travel Package Management")
        print("B. Booking Management")
        print("C. Tourism Analytics")
        print("D. Reports and Data Management")
        print("S. Load Sample Demo Data (for quick testing)")
        print("Q. Save All & Exit")
        print("===========================================")

        choice = input("Choose section (A/B/C/D/S/Q): ").strip().upper()

        if choice == "A":
            menu_part_a(packages, customers, bookings, payments)
        elif choice == "B":
            menu_part_b(packages, customers, bookings, payments)
        elif choice == "C":
            menu_part_c(packages, customers, bookings)
        elif choice == "D":
            try:
                menu_part_d(packages, customers, bookings, payments)
            except OSError as error:
                print(f"File error: {error}. Close the file if it is open and try again.")
        elif choice == "S":
            answer = input("This replaces ALL current data. Type YES to continue: ")
            if answer.strip().upper() == "YES":
                load_sample_demo_data(packages, customers, bookings, payments)
            else:
                print("Cancelled. Your data was not changed.")
        elif choice == "Q":
            if auto_save(packages, customers, bookings, payments):
                print("All data saved successfully. Goodbye!")
                break
            if input("Exit without saving? Type YES to exit: ").strip().upper() == "YES":
                break
        else:
            print("Invalid option. Please enter A, B, C, D, S, or Q.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C or Ctrl+D: every change was already saved by auto_save()
        print("\nProgram closed. Your changes were already saved.")
