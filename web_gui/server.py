"""
================================================================================
TravelEase - Local Web Server (GUI Bridge)
================================================================================
This file is completely SEPARATE from the core backend modules
(part_a_packages.py, part_b_bookings.py, part_c_analytics.py,
part_d_reports_data.py). It simply imports those backend functions and exposes
them over local HTTP/JSON for the browser GUI in web_gui/static/.

Run from the project root or web_gui folder:
    python3 web_gui/server.py
Then open:
    http://127.0.0.1:8000
================================================================================
"""

import json
import math
import mimetypes
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

# Add parent directory (core backend folder) to Python's import path
WEB_GUI_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(WEB_GUI_DIR)
STATIC_DIR = os.path.join(WEB_GUI_DIR, "static")

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Import the untouched core backend modules
import part_a_packages as part_a
import part_b_bookings as part_b
import part_c_analytics as part_c
import part_d_reports_data as part_d
from main import load_sample_demo_data


# Shared in-memory application state loaded from disk on startup (Part D.4)
DATA_LOCK = threading.Lock()
packages, customers, bookings, payments = part_d.load_all_data()


class TravelEaseHandler(BaseHTTPRequestHandler):
    """Lightweight HTTP request handler for static GUI files and JSON APIs."""

    def log_message(self, format, *args):
        """Clean single-line server logs."""
        print(f"[TravelEase Web] {self.address_string()} - {format % args}")

    # ------------------------------------------------------------------
    # Response helpers
    # ------------------------------------------------------------------
    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def run_safely(self, handler):
        """Run a route. If something unexpected fails, reply with an error message."""
        try:
            handler()
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser closed the page before the reply was sent
        except OSError as error:
            self.send_json({"ok": False, "message": f"File error: {error}. Close the file if it is open."}, status=500)
        except Exception as error:
            print(f"[TravelEase Web] Unexpected error: {error!r}")
            self.send_json({"ok": False, "message": "Something went wrong. Please check the values entered."}, status=500)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except ValueError:
            return None
        return data if isinstance(data, dict) else None

    def serve_static_file(self, rel_path):
        if rel_path in ("", "/"):
            rel_path = "index.html"
        rel_path = rel_path.lstrip("/")

        # Prevent directory traversal outside static/
        full_path = os.path.abspath(os.path.join(STATIC_DIR, rel_path))
        if not full_path.startswith(os.path.abspath(STATIC_DIR) + os.sep):
            self.send_error(403, "Forbidden")
            return

        if not os.path.isfile(full_path):
            self.send_error(404, "File not found")
            return

        mime_type, _ = mimetypes.guess_type(full_path)
        if not mime_type:
            mime_type = "application/octet-stream"

        with open(full_path, "rb") as f:
            data = f.read()

        self.send_response(200)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def serve_data_download(self, filename):
        allowed_files = {
            "packages.csv": ("text/csv", part_d.PACKAGES_CSV),
            "bookings.json": ("application/json", part_d.BOOKINGS_JSON),
            "customers.json": ("application/json", part_d.CUSTOMERS_JSON),
            "payments.json": ("application/json", part_d.PAYMENTS_JSON),
            "monthly_report.csv": ("text/csv", os.path.join(part_d.DATA_DIR, "monthly_report.csv")),
        }
        if filename not in allowed_files:
            self.send_json({"ok": False, "message": "Unknown data file."}, status=404)
            return

        content_type, filepath = allowed_files[filename]
        if not os.path.isfile(filepath):
            self.send_json({"ok": False, "message": f"'{filename}' has not been generated yet. Click Save/Export first."}, status=404)
            return

        with open(filepath, "rb") as f:
            data = f.read()

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ------------------------------------------------------------------
    # GET Routes
    # ------------------------------------------------------------------
    def do_GET(self):
        self.run_safely(self.handle_get)

    def handle_get(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        # Static frontend files
        if not path.startswith("/api/"):
            self.serve_static_file(path)
            return

        with DATA_LOCK:
            # Overview summary for header KPIs
            if path == "/api/overview":
                confirmed_count = sum(1 for b in bookings.values() if b["status"] == "Confirmed")
                self.send_json({
                    "packages_count": len(packages),
                    "customers_count": len(customers),
                    "bookings_count": len(bookings),
                    "confirmed_bookings_count": confirmed_count,
                    "payments_count": len(payments),
                    "total_revenue": part_c.calculate_total_revenue(bookings),
                })
                return

            # --- PART A: Packages ---
            # A.2 Display all packages
            if path == "/api/packages":
                self.send_json({"packages": list(packages.values())})
                return

            # A.3 Search packages by destination or ID
            if path == "/api/packages/search":
                q = params.get("q", [""])[0]
                results = part_a.search_packages(packages, q) if q.strip() else list(packages.values())
                self.send_json({"packages": results})
                return

            # A.5 Packages within budget
            if path == "/api/packages/budget":
                try:
                    max_budget = float(params.get("max", ["0"])[0])
                    if not math.isfinite(max_budget):
                        raise ValueError
                except ValueError:
                    self.send_json({"ok": False, "message": "Invalid budget value."}, status=400)
                    return
                results = part_a.get_packages_within_budget(packages, max_budget)
                self.send_json({"packages": results, "max_budget": max_budget})
                return

            # A.6 Limited availability packages
            if path == "/api/packages/limited":
                try:
                    threshold = int(params.get("threshold", ["5"])[0])
                except ValueError:
                    self.send_json({"ok": False, "message": "Invalid seat threshold."}, status=400)
                    return
                results = part_a.get_limited_availability_packages(packages, seat_threshold=threshold)
                self.send_json({"packages": results, "threshold": threshold})
                return

            # --- PART B: Customers & Bookings ---
            if path == "/api/customers":
                self.send_json({"customers": list(customers.values())})
                return

            if path == "/api/bookings":
                self.send_json({"bookings": list(bookings.values())})
                return

            # B.3 Verify package availability + B.4 Calculate total cost
            if path == "/api/bookings/check":
                pkg_id = params.get("package_id", [""])[0].strip().upper()
                try:
                    travellers = int(params.get("travellers", ["0"])[0])
                except ValueError:
                    self.send_json({"ok": False, "message": "Invalid number of travellers."}, status=400)
                    return

                available, msg = part_b.verify_package_availability(packages, pkg_id, travellers)
                estimated_cost = None
                if pkg_id in packages and travellers > 0:
                    estimated_cost = part_b.calculate_booking_cost(packages[pkg_id], travellers)

                self.send_json({
                    "available": available,
                    "message": msg,
                    "estimated_cost": estimated_cost,
                })
                return

            # --- PART C: Tourism Analytics (C.1 - C.6) ---
            if path == "/api/analytics":
                try:
                    min_bookings = max(1, int(params.get("min_bookings", ["2"])[0]))
                except ValueError:
                    min_bookings = 2

                top_raw = part_c.get_top_destinations(bookings, top_n=3)
                top_destinations = [
                    {
                        "rank": idx + 1,
                        "destination": dest,
                        "bookings": stats["bookings"],
                        "travellers": stats["travellers"],
                    }
                    for idx, (dest, stats) in enumerate(top_raw)
                ]

                # More than one package is returned only if they tie for first
                highest_packages = [
                    {"package_id": pkg_id, "destination": dest, "revenue": revenue}
                    for pkg_id, dest, revenue in part_c.get_highest_revenue_packages(bookings, packages)
                ]

                dest_stats_raw = part_c.get_destination_statistics(bookings)
                destination_stats = [
                    {
                        "destination": dest,
                        "bookings": data["bookings"],
                        "travellers": data["travellers"],
                        "revenue": round(data["revenue"], 2),
                    }
                    for dest, data in sorted(dest_stats_raw.items())
                ]

                self.send_json({
                    "top_destinations": top_destinations,
                    "total_revenue": part_c.calculate_total_revenue(bookings),
                    "highest_revenue_packages": highest_packages,
                    "average_booking_value": part_c.calculate_average_booking_value(bookings),
                    "destination_stats": destination_stats,
                    "frequent_customers": part_c.get_frequent_customers(
                        bookings, customers, min_bookings=min_bookings
                    ),
                    "min_bookings": min_bookings,
                })
                return

            # --- PART D: Payments & Monthly Report ---
            if path == "/api/payments":
                self.send_json({"payments": payments})
                return

            if path == "/api/reports/monthly":
                report = part_d.generate_monthly_report(bookings)
                rows = [
                    {
                        "month": month,
                        "confirmed_bookings": stats["confirmed_bookings"],
                        "cancelled_bookings": stats["cancelled_bookings"],
                        "travellers": stats["travellers"],
                        "revenue": stats["revenue"],
                    }
                    for month, stats in report.items()
                ]
                grand_total = round(sum(r["revenue"] for r in rows), 2)
                self.send_json({"monthly_report": rows, "grand_total": grand_total})
                return

            if path.startswith("/api/data/download/"):
                filename = unquote(path.replace("/api/data/download/", "", 1))
                self.serve_data_download(filename)
                return

        self.send_json({"ok": False, "message": "Endpoint not found."}, status=404)

    # ------------------------------------------------------------------
    # POST Routes
    # ------------------------------------------------------------------
    def do_POST(self):
        self.run_safely(self.handle_post)

    def handle_post(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self.read_json_body()
        if body is None:
            self.send_json({"ok": False, "message": "Malformed JSON body."}, status=400)
            return

        with DATA_LOCK:
            # A.1 Add package
            if path == "/api/packages":
                try:
                    ok, msg = part_a.add_package(
                        packages,
                        str(body.get("package_id", "")),
                        str(body.get("destination", "")),
                        int(str(body.get("duration", 0))),
                        float(body.get("price", -1)),
                        int(str(body.get("available_seats", -1))),
                    )
                except (ValueError, TypeError):
                    self.send_json({"ok": False, "message": "Please enter valid numbers for duration, price, and seats."}, status=400)
                    return
                if ok:
                    part_d.save_packages_csv(packages)
                self.send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
                return

            # B.1 Register customer
            if path == "/api/customers":
                ok, msg = part_b.register_customer(
                    customers,
                    str(body.get("customer_id", "")),
                    str(body.get("name", "")),
                    str(body.get("contact", "")),
                )
                if ok:
                    part_d.save_customers_json(customers)
                self.send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
                return

            # B.2 Create booking (internally runs B.3, B.4, B.6, D.3)
            if path == "/api/bookings":
                try:
                    travellers = int(str(body.get("num_travellers", 0)))
                except (ValueError, TypeError):
                    self.send_json({"ok": False, "message": "Invalid number of travellers."}, status=400)
                    return

                date_val = str(body.get("booking_date", "")).strip() or None
                ok, msg = part_b.create_booking(
                    bookings,
                    customers,
                    packages,
                    payments,
                    str(body.get("booking_id", "")),
                    str(body.get("customer_id", "")),
                    str(body.get("package_id", "")),
                    travellers,
                    booking_date=date_val,
                )
                if ok:
                    part_d.save_all_data(packages, customers, bookings, payments)
                self.send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
                return

            # B.5 Cancel booking (internally restores seats B.6 & logs refund D.3)
            if path.startswith("/api/bookings/") and path.endswith("/cancel"):
                booking_id = unquote(path[len("/api/bookings/") : -len("/cancel")])
                ok, msg = part_b.cancel_booking(bookings, packages, payments, booking_id)
                if ok:
                    part_d.save_all_data(packages, customers, bookings, payments)
                self.send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
                return

            # D.1 Save packages CSV
            if path == "/api/data/save-packages-csv":
                saved_path = part_d.save_packages_csv(packages)
                self.send_json({"ok": True, "message": f"Saved {len(packages)} packages to CSV.", "path": saved_path})
                return

            # D.2 Save bookings & customers JSON
            if path == "/api/data/save-bookings-json":
                bk_path = part_d.save_bookings_json(bookings)
                part_d.save_customers_json(customers)
                self.send_json({"ok": True, "message": f"Saved {len(bookings)} bookings and {len(customers)} customers to JSON.", "path": bk_path})
                return

            # D.3 Save payment records JSON
            if path == "/api/data/save-payments-json":
                pay_path = part_d.save_payments_json(payments)
                self.send_json({"ok": True, "message": f"Saved {len(payments)} payment records.", "path": pay_path})
                return

            # D.4 Load previous records from disk
            if path == "/api/data/load-all":
                lp, lc, lb, lpay = part_d.load_all_data()
                packages.clear()
                packages.update(lp)
                customers.clear()
                customers.update(lc)
                bookings.clear()
                bookings.update(lb)
                payments.clear()
                payments.extend(lpay)
                self.send_json({
                    "ok": True,
                    "message": f"Loaded {len(packages)} packages, {len(customers)} customers, {len(bookings)} bookings, {len(payments)} payments.",
                })
                return

            # D.5 Export monthly report CSV
            if path == "/api/reports/monthly/export":
                report_path = part_d.display_and_export_monthly_report(bookings, export_csv=True)
                if not report_path:
                    self.send_json({"ok": False, "message": "No bookings available to export monthly report."}, status=400)
                    return
                self.send_json({"ok": True, "message": "Monthly report exported to data/monthly_report.csv.", "path": report_path})
                return

            # Demo data loader
            if path == "/api/demo/load":
                load_sample_demo_data(packages, customers, bookings, payments)
                self.send_json({"ok": True, "message": "Sample demo data loaded and saved to data/ folder!"})
                return

        self.send_json({"ok": False, "message": "Endpoint not found."}, status=404)

    # ------------------------------------------------------------------
    # PUT Routes
    # ------------------------------------------------------------------
    def do_PUT(self):
        self.run_safely(self.handle_put)

    def handle_put(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self.read_json_body()
        if body is None:
            self.send_json({"ok": False, "message": "Malformed JSON body."}, status=400)
            return

        with DATA_LOCK:
            # A.4 Update package details
            if path.startswith("/api/packages/"):
                pkg_id = unquote(path[len("/api/packages/") :])
                try:
                    dest = str(body.get("destination") or "")
                    dur = int(str(body["duration"])) if body.get("duration") not in (None, "") else None
                    price = float(body["price"]) if body.get("price") not in (None, "") else None
                    seats = int(str(body["available_seats"])) if body.get("available_seats") not in (None, "") else None
                except (ValueError, TypeError):
                    self.send_json({"ok": False, "message": "Invalid numeric values provided."}, status=400)
                    return

                ok, msg = part_a.update_package(
                    packages, pkg_id, destination=dest, duration=dur, price=price, available_seats=seats
                )
                if ok:
                    part_d.save_packages_csv(packages)
                self.send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
                return

        self.send_json({"ok": False, "message": "Endpoint not found."}, status=404)


def run_server(host="127.0.0.1", port=8000):
    try:
        server = ThreadingHTTPServer((host, port), TravelEaseHandler)
    except OSError:
        print(f"Port {port} is already in use. Close the other TravelEase window and try again.")
        return
    print("=" * 68)
    print(f"  TravelEase Web GUI running at: http://{host}:{port}")
    print(f"  Backend modules directory   : {BACKEND_DIR}")
    print(f"  Frontend static directory   : {STATIC_DIR}")
    print("  Press Ctrl+C to stop the server.")
    print("=" * 68)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down TravelEase Web Server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    run_server(port=port)
