"""
================================================================================
PART A: TRAVEL PACKAGE MANAGEMENT
================================================================================
Covers:
  A.1 - Add packages (Package ID, Destination, Duration, Price, Available Seats)
  A.2 - Display all travel packages
  A.3 - Search packages by destination or ID
  A.4 - Update package details
  A.5 - Display packages within a specified budget
  A.6 - Identify packages with limited availability
================================================================================
"""

import math


# ------------------------------------------------------------------------------
# A.1 - Add Travel Package
# ------------------------------------------------------------------------------
def add_package(packages, package_id, destination, duration, price, available_seats):
    """Add a new travel package to the packages dictionary."""
    package_id = package_id.strip().upper()

    # isalnum() is False for a blank ID and for IDs with spaces or symbols
    if not package_id.isalnum():
        return False, "Package ID must contain only letters and numbers."

    if package_id in packages:
        return False, f"Package ID '{package_id}' already exists."

    if not destination.strip():
        return False, "Destination cannot be empty."

    # isfinite() rejects 'nan' and 'inf', which float() accepts as numbers
    if not math.isfinite(price):
        return False, "Price must be a normal number."

    if price < 0 or available_seats < 0 or duration <= 0:
        return False, "Duration must be > 0, and price/seats cannot be negative."

    packages[package_id] = {
        "package_id": package_id,
        "destination": destination.strip(),
        "duration": int(duration),          # duration in days
        "price": float(price),              # price per traveller
        "available_seats": int(available_seats),
    }
    return True, f"Package '{package_id}' ({destination.strip()}) added successfully."


# ------------------------------------------------------------------------------
# A.2 - Display All Travel Packages
# ------------------------------------------------------------------------------
def display_all_packages(packages):
    """Print all travel packages in a clean table format."""
    if not packages:
        print("\nNo travel packages available.")
        return

    print("\n" + "=" * 78)
    print(f"{'ID':<10} {'Destination':<22} {'Duration':<12} {'Price (INR)':<15} {'Seats Left':<10}")
    print("-" * 78)
    for pkg in packages.values():
        duration_str = f"{pkg['duration']} days"
        print(
            f"{pkg['package_id']:<10} "
            f"{pkg['destination']:<22} "
            f"{duration_str:<12} "
            f"{pkg['price']:<15.2f} "
            f"{pkg['available_seats']:<10}"
        )
    print("=" * 78)


# ------------------------------------------------------------------------------
# A.3 - Search Packages by Destination or ID
# ------------------------------------------------------------------------------
def search_packages(packages, query):
    """Search packages matching an exact Package ID or partial Destination name."""
    query_clean = query.strip().lower()
    results = []

    # An empty search would match every destination, so return nothing
    if query_clean == "":
        return results

    for pkg in packages.values():
        id_match = pkg["package_id"].lower() == query_clean
        dest_match = query_clean in pkg["destination"].lower()
        if id_match or dest_match:
            results.append(pkg)

    return results


# ------------------------------------------------------------------------------
# A.4 - Update Package Details
# ------------------------------------------------------------------------------
def update_package(packages, package_id, destination=None, duration=None, price=None, available_seats=None):
    """Update one or more fields of an existing travel package."""
    package_id = package_id.strip().upper()

    if package_id not in packages:
        return False, f"Package ID '{package_id}' not found."

    # Step 1: check every new value first, so a failed update changes nothing
    if duration is not None and duration <= 0:
        return False, "Duration must be greater than 0."
    if price is not None and (not math.isfinite(price) or price < 0):
        return False, "Price must be a normal number and cannot be negative."
    if available_seats is not None and available_seats < 0:
        return False, "Available seats cannot be negative."

    # Step 2: all values are valid, so save them
    pkg = packages[package_id]
    if destination is not None and destination.strip() != "":
        pkg["destination"] = destination.strip()
    if duration is not None:
        pkg["duration"] = int(duration)
    if price is not None:
        pkg["price"] = float(price)
    if available_seats is not None:
        pkg["available_seats"] = int(available_seats)

    return True, f"Package '{package_id}' updated successfully."


# ------------------------------------------------------------------------------
# A.5 - Display Packages Within a Specified Budget
# ------------------------------------------------------------------------------
def get_packages_within_budget(packages, max_budget):
    """Return all packages whose price per traveller is <= max_budget."""
    matching = []
    for pkg in packages.values():
        if pkg["price"] <= max_budget:
            matching.append(pkg)
    return matching


# ------------------------------------------------------------------------------
# A.6 - Identify Packages with Limited Availability
# ------------------------------------------------------------------------------
def get_limited_availability_packages(packages, seat_threshold=5):
    """Return packages that still have seats, but only seat_threshold or fewer."""
    limited = []
    for pkg in packages.values():
        if 0 < pkg["available_seats"] <= seat_threshold:
            limited.append(pkg)
    return limited


# Helper to display any filtered list of packages nicely
def display_package_list(pkg_list, title="Travel Packages"):
    """Print a list of package dictionaries in table format."""
    if not pkg_list:
        print(f"\nNo packages found for: {title}")
        return

    print(f"\n--- {title} ---")
    print("=" * 78)
    print(f"{'ID':<10} {'Destination':<22} {'Duration':<12} {'Price (INR)':<15} {'Seats Left':<10}")
    print("-" * 78)
    for pkg in pkg_list:
        duration_str = f"{pkg['duration']} days"
        print(
            f"{pkg['package_id']:<10} "
            f"{pkg['destination']:<22} "
            f"{duration_str:<12} "
            f"{pkg['price']:<15.2f} "
            f"{pkg['available_seats']:<10}"
        )
    print("=" * 78)
