# TravelEase — Travel Booking & Tourism Management System

Python solution for **Problem Statement 5: TravelEase** (UE26CS151A Hackathon), using **only the Python Standard Library** (no `pip install` required).

## Project Structure

### Core Backend (Pure Python)
Each section of the problem statement is cleanly separated into its own file, with every numbered subpart (`A.1`–`D.5`) clearly labeled:

- `part_a_packages.py` — **Part A: Travel Package Management** (`A.1`–`A.6`)
- `part_b_bookings.py` — **Part B: Booking Management** (`B.1`–`B.6`)
- `part_c_analytics.py` — **Part C: Tourism Analytics** (`C.1`–`C.6`)
- `part_d_reports_data.py` — **Part D: Reports and Data Management** (`D.1`–`D.5`)
- `main.py` — Interactive terminal menu (press `S` to load sample demo data)
- `test_demo.py` — Automated checks for all 23 subparts and wrong inputs (uses a temporary folder)

### Separate Local Web Server & GUI
Kept completely separate from the core backend modules:

- `web_gui/server.py` — Local HTTP/JSON server (`http.server`) bridging the GUI to the core backend
- `web_gui/static/index.html`, `styles.css`, `app.js` — 4-tab browser dashboard (Parts A, B, C, D)

## How to Run
On Windows, type `python` instead of `python3`.

### Option 1: Local Web GUI (Recommended for Demo)
```bash
python3 web_gui/server.py
```
Open **http://127.0.0.1:8000** in your browser. Click **Load Sample Demo Data** in the sidebar to populate sample data right away.

### Option 2: Terminal CLI Backend Only
```bash
python3 main.py
```

### Option 3: Run Automated Checks (All 23 Subparts)
```bash
python3 test_demo.py
```

## Input Rules
- IDs: letters and numbers only, no blanks or duplicates
- Contact number: exactly 10 digits
- Booking date: a real date in `YYYY-MM-DD` format, not in the future
- The same customer cannot book the same package twice on the same date
- Every change is saved to the `data/` folder straight away
