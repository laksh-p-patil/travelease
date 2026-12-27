"""
================================================================================
PART C: TOURISM ANALYTICS
================================================================================
Covers:
  C.1 - Display the top 3 most popular destinations
  C.2 - Calculate total booking revenue
  C.3 - Identify the highest-revenue travel package
  C.4 - Calculate average booking value
  C.5 - Display destination-wise booking statistics
  C.6 - Identify frequently travelling customers

Note: All analytics consider only 'Confirmed' bookings (cancelled bookings are
excluded so revenue and popularity counts stay accurate).
================================================================================
"""


def _get_confirmed_bookings(bookings):
    """Helper function to return only confirmed (non-cancelled) bookings."""
    confirmed = []
    for booking in bookings.values():
        if booking["status"] == "Confirmed":
            confirmed.append(booking)
    return confirmed


# ------------------------------------------------------------------------------
# C.1 - Display Top 3 Most Popular Destinations
# ------------------------------------------------------------------------------
def get_top_destinations(bookings, top_n=3):
    """
    Find the top N most popular destinations ranked by number of bookings
    (and total travellers as a tie-breaker).
    """
    destination_counts = get_destination_statistics(bookings)

    # Sort destinations by booking count descending, then travellers descending
    def sort_key(item):
        stats = item[1]
        return (stats["bookings"], stats["travellers"])

    ranked = sorted(destination_counts.items(), key=sort_key, reverse=True)
    return ranked[:top_n]


def display_top_destinations(bookings):
    """Print the top 3 most popular destinations."""
    top_3 = get_top_destinations(bookings, top_n=3)
    if not top_3:
        print("\nNo confirmed bookings available to rank destinations.")
        return

    print("\n--- Top 3 Most Popular Destinations ---")
    print("=" * 55)
    print(f"{'Rank':<6} {'Destination':<22} {'Bookings':<12} {'Travellers':<12}")
    print("-" * 55)
    rank = 1
    for dest, stats in top_3:
        print(f"{rank:<6} {dest:<22} {stats['bookings']:<12} {stats['travellers']:<12}")
        rank += 1
    print("=" * 55)


# ------------------------------------------------------------------------------
# C.2 - Calculate Total Booking Revenue
# ------------------------------------------------------------------------------
def calculate_total_revenue(bookings):
    """Sum total_cost across all confirmed bookings."""
    confirmed = _get_confirmed_bookings(bookings)
    total = 0.0
    for b in confirmed:
        total += b["total_cost"]
    return round(total, 2)


# ------------------------------------------------------------------------------
# C.3 - Identify the Highest-Revenue Travel Package
# ------------------------------------------------------------------------------
def get_highest_revenue_packages(bookings, packages):
    """
    Return a list of (package_id, destination, revenue) for the highest-earning
    package. The list has more than one entry only when packages tie for first.
    """
    package_revenue = {}
    for b in _get_confirmed_bookings(bookings):
        pkg_id = b["package_id"]
        package_revenue[pkg_id] = round(package_revenue.get(pkg_id, 0.0) + b["total_cost"], 2)

    if not package_revenue:
        return []

    best_revenue = max(package_revenue.values())
    best_packages = []
    for pkg_id, revenue in package_revenue.items():
        if revenue == best_revenue:
            destination = packages[pkg_id]["destination"] if pkg_id in packages else "Unknown"
            best_packages.append((pkg_id, destination, revenue))
    return best_packages


# ------------------------------------------------------------------------------
# C.4 - Calculate Average Booking Value
# ------------------------------------------------------------------------------
def calculate_average_booking_value(bookings):
    """Calculate mean revenue per confirmed booking."""
    confirmed = _get_confirmed_bookings(bookings)
    if not confirmed:
        return 0.0
    total = calculate_total_revenue(bookings)
    return round(total / len(confirmed), 2)


# ------------------------------------------------------------------------------
# C.5 - Display Destination-Wise Booking Statistics
# ------------------------------------------------------------------------------
def get_destination_statistics(bookings):
    """Compute booking count, total travellers, and total revenue per destination."""
    confirmed = _get_confirmed_bookings(bookings)
    stats = {}
    spelling = {}  # lowercase name -> first spelling used, so 'Goa' and 'goa' count together

    for b in confirmed:
        lower_name = b["destination"].lower()
        if lower_name not in spelling:
            spelling[lower_name] = b["destination"]
        dest = spelling[lower_name]
        if dest not in stats:
            stats[dest] = {"bookings": 0, "travellers": 0, "revenue": 0.0}
        stats[dest]["bookings"] += 1
        stats[dest]["travellers"] += b["num_travellers"]
        stats[dest]["revenue"] += b["total_cost"]

    return stats


def display_destination_statistics(bookings):
    """Print destination-wise booking statistics in a table."""
    stats = get_destination_statistics(bookings)
    if not stats:
        print("\nNo confirmed bookings available for destination statistics.")
        return

    print("\n--- Destination-Wise Booking Statistics ---")
    print("=" * 72)
    print(f"{'Destination':<22} {'Bookings':<12} {'Travellers':<14} {'Revenue (INR)':<18}")
    print("-" * 72)
    for dest, data in sorted(stats.items()):
        print(
            f"{dest:<22} {data['bookings']:<12} "
            f"{data['travellers']:<14} {data['revenue']:<18.2f}"
        )
    print("=" * 72)


# ------------------------------------------------------------------------------
# C.6 - Identify Frequently Travelling Customers
# ------------------------------------------------------------------------------
def get_frequent_customers(bookings, customers, min_bookings=2):
    """
    Find customers who have made at least `min_bookings` confirmed bookings,
    sorted by number of bookings descending.
    """
    confirmed = _get_confirmed_bookings(bookings)
    cust_counts = {}

    for b in confirmed:
        cid = b["customer_id"]
        if cid not in cust_counts:
            cust_counts[cid] = {"bookings": 0, "total_spent": 0.0}
        cust_counts[cid]["bookings"] += 1
        cust_counts[cid]["total_spent"] += b["total_cost"]

    frequent = []
    for cid, data in cust_counts.items():
        if data["bookings"] >= min_bookings:
            name = customers[cid]["name"] if cid in customers else "Unknown"
            frequent.append(
                {
                    "customer_id": cid,
                    "name": name,
                    "bookings": data["bookings"],
                    "total_spent": round(data["total_spent"], 2),
                }
            )

    def sort_by_bookings(record):
        return (record["bookings"], record["total_spent"])

    frequent.sort(key=sort_by_bookings, reverse=True)
    return frequent


def display_frequent_customers(bookings, customers, min_bookings=2):
    """Print customers with >= min_bookings confirmed bookings."""
    frequent = get_frequent_customers(bookings, customers, min_bookings=min_bookings)
    if not frequent:
        print(f"\nNo customers found with {min_bookings} or more confirmed bookings.")
        return

    print(f"\n--- Frequently Travelling Customers ({min_bookings}+ Bookings) ---")
    print("=" * 70)
    print(f"{'Customer ID':<14} {'Name':<24} {'Bookings':<12} {'Total Spent (INR)':<18}")
    print("-" * 70)
    for c in frequent:
        print(
            f"{c['customer_id']:<14} {c['name']:<24} "
            f"{c['bookings']:<12} {c['total_spent']:<18.2f}"
        )
    print("=" * 70)
