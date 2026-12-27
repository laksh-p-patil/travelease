"""
================================================================================
PART B: BOOKING MANAGEMENT
================================================================================
Covers:
  B.1 - Register customers (Customer ID, Name, Contact Number)
  B.2 - Create bookings (Booking ID, Customer ID, Package ID, Travellers)
  B.3 - Verify package availability
  B.4 - Calculate total booking cost
  B.5 - Process booking cancellation
  B.6 - Update available seats after successful booking (and on cancellation)
================================================================================
"""

from datetime import datetime
from part_d_reports_data import record_payment


# ------------------------------------------------------------------------------
# B.1 - Register Customer
# ------------------------------------------------------------------------------
def register_customer(customers, customer_id, name, contact_number):
    """Register a new customer if the Customer ID is not already taken."""
    customer_id = customer_id.strip().upper()
    name = name.strip()
    contact_number = contact_number.strip()

    # isalnum() is False for a blank ID and for IDs with spaces or symbols
    if not customer_id.isalnum():
        return False, "Customer ID must contain only letters and numbers."

    if customer_id in customers:
        return False, f"Customer ID '{customer_id}' is already registered."

    if not name:
        return False, "Customer name cannot be empty."

    # isascii() makes sure only the digits 0-9 are allowed
    if not (contact_number.isascii() and contact_number.isdigit() and len(contact_number) == 10):
        return False, "Contact number must be exactly 10 digits."

    customers[customer_id] = {
        "customer_id": customer_id,
        "name": name,
        "contact": contact_number,
    }
    return True, f"Customer '{name}' ({customer_id}) registered successfully."


# ------------------------------------------------------------------------------
# B.3 - Verify Package Availability
# ------------------------------------------------------------------------------
def verify_package_availability(packages, package_id, num_travellers):
    """Check if the package exists and has enough seats for num_travellers."""
    package_id = package_id.strip().upper()

    if package_id not in packages:
        return False, f"Package ID '{package_id}' does not exist."

    if num_travellers <= 0:
        return False, "Number of travellers must be at least 1."

    available = packages[package_id]["available_seats"]
    if available < num_travellers:
        return False, f"Only {available} seat(s) left in package '{package_id}'."

    return True, f"{available} seat(s) available."


# ------------------------------------------------------------------------------
# B.4 - Calculate Total Booking Cost
# ------------------------------------------------------------------------------
def calculate_booking_cost(package, num_travellers):
    """Calculate total cost = package price per person * number of travellers."""
    if num_travellers <= 0:
        return 0.0
    return round(package["price"] * num_travellers, 2)


# ------------------------------------------------------------------------------
# B.6 - Update Available Seats
# ------------------------------------------------------------------------------
def update_available_seats(packages, package_id, seat_change):
    """
    Adjust available seats for a package.
    Pass a negative number when booking seats, or a positive number when cancelling.
    """
    package_id = package_id.strip().upper()
    packages[package_id]["available_seats"] += seat_change


# ------------------------------------------------------------------------------
# Helpers for B.2 - check the booking date and look for a repeated booking
# ------------------------------------------------------------------------------
def check_booking_date(booking_date):
    """Return (True, date) if the date is valid, otherwise (False, error message)."""
    today = datetime.now()

    # No date given: use today's date
    if booking_date is None:
        return True, today.strftime("%Y-%m-%d")

    try:
        date = datetime.strptime(booking_date.strip(), "%Y-%m-%d")
    except ValueError:
        return False, "Booking date must be a real date in YYYY-MM-DD format."

    if date > today:
        return False, "Booking date cannot be in the future."

    # Rewrite the date so 2026-1-5 is stored as 2026-01-05
    return True, date.strftime("%Y-%m-%d")


def find_repeated_booking(bookings, customer_id, package_id, booking_date):
    """Return the ID of a confirmed booking with the same customer, package and date."""
    for booking in bookings.values():
        if (
            booking["status"] == "Confirmed"
            and booking["customer_id"] == customer_id
            and booking["package_id"] == package_id
            and booking["booking_date"] == booking_date
        ):
            return booking["booking_id"]
    return None


# ------------------------------------------------------------------------------
# B.2 - Create Booking (uses B.3, B.4, B.6, and D.3 for payment record)
# ------------------------------------------------------------------------------
def create_booking(
    bookings,
    customers,
    packages,
    payments,
    booking_id,
    customer_id,
    package_id,
    num_travellers,
    booking_date=None,
):
    """Create a confirmed booking after validating customer, ID, and seat availability."""
    booking_id = booking_id.strip().upper()
    customer_id = customer_id.strip().upper()
    package_id = package_id.strip().upper()

    # Booking ID must not be blank or contain spaces/symbols
    if not booking_id.isalnum():
        return False, "Booking ID must contain only letters and numbers."

    # Prevent duplicate booking IDs
    if booking_id in bookings:
        return False, f"Booking ID '{booking_id}' already exists (duplicate prevented)."

    # Ensure customer is registered
    if customer_id not in customers:
        return False, f"Customer ID '{customer_id}' is not registered."

    # B.3: Verify package availability
    is_available, msg = verify_package_availability(packages, package_id, num_travellers)
    if not is_available:
        return False, msg

    # Check the date (today is used if no date is given)
    date_ok, date_result = check_booking_date(booking_date)
    if not date_ok:
        return False, date_result
    booking_date = date_result

    # Prevent the same reservation being made twice under a different booking ID
    repeated_id = find_repeated_booking(bookings, customer_id, package_id, booking_date)
    if repeated_id is not None:
        return False, f"This customer already booked this package on {booking_date} (booking '{repeated_id}')."

    # B.4: Calculate total cost
    pkg = packages[package_id]
    total_cost = calculate_booking_cost(pkg, num_travellers)

    # Save the booking record
    bookings[booking_id] = {
        "booking_id": booking_id,
        "customer_id": customer_id,
        "package_id": package_id,
        "destination": pkg["destination"],
        "num_travellers": int(num_travellers),
        "total_cost": total_cost,
        "status": "Confirmed",
        "booking_date": booking_date,
    }

    # B.6: Deduct booked seats from the package
    update_available_seats(packages, package_id, -int(num_travellers))

    # D.3: Record payment entry
    record_payment(payments, booking_id, customer_id, total_cost, status="Paid", payment_date=booking_date)

    return True, f"Booking '{booking_id}' confirmed! Total cost: INR {total_cost:.2f}"


# ------------------------------------------------------------------------------
# B.5 - Process Booking Cancellation (also restores seats via B.6)
# ------------------------------------------------------------------------------
def cancel_booking(bookings, packages, payments, booking_id):
    """Cancel an active booking, restore seats, and log a refund payment record."""
    booking_id = booking_id.strip().upper()

    if booking_id not in bookings:
        return False, f"Booking ID '{booking_id}' not found."

    booking = bookings[booking_id]

    if booking["status"] == "Cancelled":
        return False, f"Booking '{booking_id}' is already cancelled."

    # Mark booking as cancelled
    booking["status"] = "Cancelled"

    # B.6: Restore seats to the package (if package still exists)
    pkg_id = booking["package_id"]
    if pkg_id in packages:
        update_available_seats(packages, pkg_id, booking["num_travellers"])

    # D.3: Log refund in payment records
    refund_date = datetime.now().strftime("%Y-%m-%d")
    record_payment(
        payments,
        booking_id,
        booking["customer_id"],
        booking["total_cost"],
        status="Refunded",
        payment_date=refund_date,
    )

    return True, f"Booking '{booking_id}' cancelled. {booking['num_travellers']} seat(s) restored."


# Helpers for displaying customers and bookings
def display_all_customers(customers):
    """Print all registered customers."""
    if not customers:
        print("\nNo registered customers.")
        return

    print("\n" + "=" * 60)
    print(f"{'Customer ID':<14} {'Name':<25} {'Contact':<18}")
    print("-" * 60)
    for cust in customers.values():
        print(f"{cust['customer_id']:<14} {cust['name']:<25} {cust['contact']:<18}")
    print("=" * 60)


def display_all_bookings(bookings):
    """Print all bookings."""
    if not bookings:
        print("\nNo bookings found.")
        return

    print("\n" + "=" * 100)
    print(
        f"{'Booking ID':<12} {'Cust ID':<10} {'Pkg ID':<10} {'Destination':<16} "
        f"{'Travellers':<11} {'Total (INR)':<13} {'Date':<12} {'Status':<10}"
    )
    print("-" * 100)
    for b in bookings.values():
        print(
            f"{b['booking_id']:<12} {b['customer_id']:<10} {b['package_id']:<10} "
            f"{b['destination']:<16} {b['num_travellers']:<11} "
            f"{b['total_cost']:<13.2f} {b['booking_date']:<12} {b['status']:<10}"
        )
    print("=" * 100)
