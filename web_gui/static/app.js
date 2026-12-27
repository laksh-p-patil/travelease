/* ==========================================================================
   TravelEase Local Web GUI — Frontend Controller
   Talks strictly to web_gui/server.py over JSON APIs.
   Clearly demarcated into Parts A, B, C, and D.
   ========================================================================== */

const TAB_META = {
  "part-a": {
    title: "Part A — Travel Package Management",
    subtitle: "Add, display, search, update, and filter travel packages by budget or seat availability.",
  },
  "part-b": {
    title: "Part B — Booking Management",
    subtitle: "Register customers, check availability, estimate cost, confirm bookings, and process cancellations.",
  },
  "part-c": {
    title: "Part C — Tourism Analytics",
    subtitle: "Explore top destinations, revenue metrics, destination-wise stats, and frequent travellers.",
  },
  "part-d": {
    title: "Part D — Reports & Data Management",
    subtitle: "Persist packages in CSV, bookings & payments in JSON, reload records, and export monthly reports.",
  },
};

// Format numbers nicely as INR
function formatINR(value) {
  return "INR " + Number(value || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// Make user-typed text safe to place inside HTML (so a name like <b>Goa</b> shows as plain text)
function escapeHTML(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// Show toast message
let toastTimer = null;
function showToast(message, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.className = "toast " + (isError ? "error" : "success");
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 4500);
}

// Generic JSON fetch wrapper
async function apiRequest(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.message || "Request failed.");
  }
  return data;
}

// --------------------------------------------------------------------------
// Global Overview KPI Bar
// --------------------------------------------------------------------------
async function refreshOverview() {
  const data = await apiRequest("/api/overview");
  document.getElementById("kpi-packages").textContent = data.packages_count;
  document.getElementById("kpi-customers").textContent = data.customers_count;
  document.getElementById("kpi-bookings").textContent = data.confirmed_bookings_count;
  document.getElementById("kpi-revenue").textContent = formatINR(data.total_revenue);
}

async function refreshEverything() {
  await Promise.all([
    refreshOverview(),
    loadPackages(),
    loadCustomersAndBookings(),
    loadAnalytics(),
    loadPaymentsAndMonthlyReport(),
  ]);
}

// ==========================================================================
// PART A: TRAVEL PACKAGE MANAGEMENT (A.1 - A.6)
// ==========================================================================
function renderPackagesTable(pkgList, statusText) {
  document.getElementById("pkg-filter-status").textContent = statusText;
  const tbody = document.getElementById("packages-tbody");

  if (!pkgList.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No matching travel packages found.</td></tr>';
    return;
  }

  tbody.innerHTML = pkgList
    .map((pkg) => {
      const isLimited = pkg.available_seats <= 5;
      const badge =
        pkg.available_seats === 0
          ? '<span class="badge badge-red">Sold Out</span>'
          : isLimited
          ? '<span class="badge badge-amber">Limited Seats</span>'
          : '<span class="badge badge-green">Available</span>';

      return `
        <tr>
          <td><strong>${escapeHTML(pkg.package_id)}</strong></td>
          <td>${escapeHTML(pkg.destination)}</td>
          <td>${pkg.duration} days</td>
          <td>${formatINR(pkg.price)}</td>
          <td>${pkg.available_seats}</td>
          <td>${badge}</td>
          <td>
            <button class="btn btn-ghost btn-sm" data-id="${escapeHTML(pkg.package_id)}" data-dest="${escapeHTML(pkg.destination)}" onclick="prefillUpdatePackage(this.dataset.id, this.dataset.dest, ${pkg.duration}, ${pkg.price}, ${pkg.available_seats})">
              Edit (A.4)
            </button>
          </td>
        </tr>
      `;
    })
    .join("");
}

window.prefillUpdatePackage = function (id, dest, duration, price, seats) {
  document.getElementById("upd-pkg-id").value = id;
  document.getElementById("upd-pkg-dest").value = dest;
  document.getElementById("upd-pkg-duration").value = duration;
  document.getElementById("upd-pkg-price").value = price;
  document.getElementById("upd-pkg-seats").value = seats;
  document.getElementById("upd-pkg-dest").focus();
};

async function loadPackages() {
  const data = await apiRequest("/api/packages");
  renderPackagesTable(data.packages, `Showing all ${data.packages.length} travel package(s).`);

  // Also keep Part B's Package dropdown synced
  const pkgSelect = document.getElementById("bk-pkg-id");
  const prev = pkgSelect.value;
  if (!data.packages.length) {
    pkgSelect.innerHTML = '<option value="">-- No packages available --</option>';
  } else {
    pkgSelect.innerHTML = data.packages
      .map(
        (p) =>
          `<option value="${escapeHTML(p.package_id)}">${escapeHTML(p.package_id)} — ${escapeHTML(p.destination)} (${formatINR(p.price)}, ${p.available_seats} seats)</option>`
      )
      .join("");
    if (prev && data.packages.some((p) => p.package_id === prev)) {
      pkgSelect.value = prev;
    }
  }
}

// A.1 Add Package
document.getElementById("form-add-package").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const payload = {
      package_id: document.getElementById("pkg-id").value,
      destination: document.getElementById("pkg-dest").value,
      duration: document.getElementById("pkg-duration").value,
      price: document.getElementById("pkg-price").value,
      available_seats: document.getElementById("pkg-seats").value,
    };
    const res = await apiRequest("/api/packages", { method: "POST", body: JSON.stringify(payload) });
    showToast(res.message);
    e.target.reset();
    await refreshEverything();
  } catch (err) {
    showToast(err.message, true);
  }
});

// A.4 Update Package
document.getElementById("form-update-package").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("upd-pkg-id").value.trim().toUpperCase();
  try {
    const payload = {
      destination: document.getElementById("upd-pkg-dest").value,
      duration: document.getElementById("upd-pkg-duration").value,
      price: document.getElementById("upd-pkg-price").value,
      available_seats: document.getElementById("upd-pkg-seats").value,
    };
    const res = await apiRequest(`/api/packages/${encodeURIComponent(id)}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    showToast(res.message);
    e.target.reset();
    await refreshEverything();
  } catch (err) {
    showToast(err.message, true);
  }
});

// A.3 Search
document.getElementById("btn-search-pkg").addEventListener("click", async () => {
  try {
    const q = document.getElementById("search-pkg-input").value.trim();
    const data = await apiRequest(`/api/packages/search?q=${encodeURIComponent(q)}`);
    renderPackagesTable(data.packages, `[A.3] Search results for "${q || "all"}": ${data.packages.length} found.`);
  } catch (err) {
    showToast(err.message, true);
  }
});

// A.5 Budget filter
document.getElementById("btn-budget-pkg").addEventListener("click", async () => {
  try {
    const max = document.getElementById("budget-pkg-input").value;
    if (max === "") return showToast("Enter a maximum budget first.", true);
    const data = await apiRequest(`/api/packages/budget?max=${encodeURIComponent(max)}`);
    renderPackagesTable(data.packages, `[A.5] Packages within ${formatINR(max)}: ${data.packages.length} found.`);
  } catch (err) {
    showToast(err.message, true);
  }
});

// A.6 Limited availability
document.getElementById("btn-limited-pkg").addEventListener("click", async () => {
  try {
    const threshold = document.getElementById("limited-pkg-input").value || 5;
    const data = await apiRequest(`/api/packages/limited?threshold=${encodeURIComponent(threshold)}`);
    renderPackagesTable(
      data.packages,
      `[A.6] Packages with <= ${threshold} seat(s) left: ${data.packages.length} found.`
    );
  } catch (err) {
    showToast(err.message, true);
  }
});

document.getElementById("btn-reset-pkg-filters").addEventListener("click", () => loadPackages().catch((err) => showToast(err.message, true)));

// ==========================================================================
// PART B: BOOKING MANAGEMENT (B.1 - B.6)
// ==========================================================================
async function loadCustomersAndBookings() {
  const [custData, bkData] = await Promise.all([apiRequest("/api/customers"), apiRequest("/api/bookings")]);

  // Populate customers table
  const cTbody = document.getElementById("customers-tbody");
  if (!custData.customers.length) {
    cTbody.innerHTML = '<tr><td colspan="3" class="empty-row">No registered customers yet.</td></tr>';
  } else {
    cTbody.innerHTML = custData.customers
      .map(
        (c) => `
        <tr>
          <td><strong>${escapeHTML(c.customer_id)}</strong></td>
          <td>${escapeHTML(c.name)}</td>
          <td>${escapeHTML(c.contact)}</td>
        </tr>
      `
      )
      .join("");
  }

  // Sync Customer dropdown
  const custSelect = document.getElementById("bk-cust-id");
  const prevCust = custSelect.value;
  if (!custData.customers.length) {
    custSelect.innerHTML = '<option value="">-- Register a customer first --</option>';
  } else {
    custSelect.innerHTML = custData.customers
      .map((c) => `<option value="${escapeHTML(c.customer_id)}">${escapeHTML(c.customer_id)} — ${escapeHTML(c.name)}</option>`)
      .join("");
    if (prevCust && custData.customers.some((c) => c.customer_id === prevCust)) {
      custSelect.value = prevCust;
    }
  }

  // Populate bookings table
  const bTbody = document.getElementById("bookings-tbody");
  if (!bkData.bookings.length) {
    bTbody.innerHTML = '<tr><td colspan="9" class="empty-row">No bookings created yet.</td></tr>';
  } else {
    bTbody.innerHTML = bkData.bookings
      .map((b) => {
        const statusBadge =
          b.status === "Confirmed"
            ? '<span class="badge badge-green">Confirmed</span>'
            : '<span class="badge badge-red">Cancelled</span>';

        const cancelBtn =
          b.status === "Confirmed"
            ? `<button class="btn btn-danger btn-sm" data-id="${escapeHTML(b.booking_id)}" onclick="cancelBookingById(this.dataset.id)">Cancel</button>`
            : '<span style="color:#94a3b8;font-size:12px;">Cancelled</span>';

        return `
          <tr>
            <td><strong>${escapeHTML(b.booking_id)}</strong></td>
            <td>${escapeHTML(b.customer_id)}</td>
            <td>${escapeHTML(b.package_id)}</td>
            <td>${escapeHTML(b.destination)}</td>
            <td>${b.num_travellers}</td>
            <td>${formatINR(b.total_cost)}</td>
            <td>${escapeHTML(b.booking_date)}</td>
            <td>${statusBadge}</td>
            <td>${cancelBtn}</td>
          </tr>
        `;
      })
      .join("");
  }
}

// B.1 Register Customer
document.getElementById("form-register-customer").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const payload = {
      customer_id: document.getElementById("cust-id").value,
      name: document.getElementById("cust-name").value,
      contact: document.getElementById("cust-contact").value,
    };
    const res = await apiRequest("/api/customers", { method: "POST", body: JSON.stringify(payload) });
    showToast(res.message);
    e.target.reset();
    await refreshEverything();
  } catch (err) {
    showToast(err.message, true);
  }
});

// B.3 Verify Availability + B.4 Calculate Total Cost
document.getElementById("btn-check-availability").addEventListener("click", async () => {
  const pkgId = document.getElementById("bk-pkg-id").value;
  const travellers = document.getElementById("bk-travellers").value;
  const box = document.getElementById("booking-check-result");

  if (!pkgId) {
    showToast("Please select a package first.", true);
    return;
  }

  try {
    const res = await apiRequest(
      `/api/bookings/check?package_id=${encodeURIComponent(pkgId)}&travellers=${encodeURIComponent(travellers)}`
    );
    box.classList.remove("hidden", "ok", "bad");
    box.classList.add(res.available ? "ok" : "bad");
    const costText = res.estimated_cost !== null ? ` | Estimated Cost (B.4): ${formatINR(res.estimated_cost)}` : "";
    box.textContent = `[B.3] ${res.available ? "Available" : "Unavailable"}: ${res.message}${costText}`;
  } catch (err) {
    showToast(err.message, true);
  }
});

// B.2 Create Booking
document.getElementById("form-create-booking").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const payload = {
      booking_id: document.getElementById("bk-id").value,
      customer_id: document.getElementById("bk-cust-id").value,
      package_id: document.getElementById("bk-pkg-id").value,
      num_travellers: document.getElementById("bk-travellers").value,
      booking_date: document.getElementById("bk-date").value,
    };
    const res = await apiRequest("/api/bookings", { method: "POST", body: JSON.stringify(payload) });
    showToast(res.message);
    document.getElementById("bk-id").value = "";
    document.getElementById("booking-check-result").classList.add("hidden");
    await refreshEverything();
  } catch (err) {
    showToast(err.message, true);
  }
});

// B.5 Process Booking Cancellation
window.cancelBookingById = async function (bookingId) {
  try {
    const res = await apiRequest(`/api/bookings/${encodeURIComponent(bookingId)}/cancel`, { method: "POST" });
    showToast(res.message);
    await refreshEverything();
  } catch (err) {
    showToast(err.message, true);
  }
};

// ==========================================================================
// PART C: TOURISM ANALYTICS (C.1 - C.6)
// ==========================================================================
async function loadAnalytics() {
  const minBookings = document.getElementById("min-bookings-input").value || 2;
  const data = await apiRequest(`/api/analytics?min_bookings=${encodeURIComponent(minBookings)}`);

  // C.2 Total Revenue
  document.getElementById("an-total-revenue").textContent = formatINR(data.total_revenue);

  // C.3 Highest-Revenue Package
  const best = data.highest_revenue_packages;
  if (best.length) {
    document.getElementById("an-best-package").textContent = best
      .map((hp) => `${hp.package_id} (${hp.destination})`)
      .join(", ");
    document.getElementById("an-best-package-sub").textContent = `Revenue earned: ${formatINR(best[0].revenue)}`;
  } else {
    document.getElementById("an-best-package").textContent = "—";
    document.getElementById("an-best-package-sub").textContent = "No confirmed bookings yet";
  }

  // C.4 Average Booking Value
  document.getElementById("an-avg-value").textContent = formatINR(data.average_booking_value);

  // C.1 Top 3 Most Popular Destinations
  const topEl = document.getElementById("top-destinations-list");
  if (!data.top_destinations.length) {
    topEl.innerHTML = '<p class="status-note">No confirmed bookings to rank yet.</p>';
  } else {
    const maxBookings = Math.max(...data.top_destinations.map((d) => d.bookings), 1);
    topEl.innerHTML = data.top_destinations
      .map((d) => {
        const pct = Math.round((d.bookings / maxBookings) * 100);
        return `
          <div class="bar-item">
            <div class="bar-meta">
              <span>#${d.rank} ${escapeHTML(d.destination)}</span>
              <span>${d.bookings} booking(s) &middot; ${d.travellers} traveller(s)</span>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          </div>
        `;
      })
      .join("");
  }

  // C.5 Destination-Wise Statistics
  const destTbody = document.getElementById("dest-stats-tbody");
  if (!data.destination_stats.length) {
    destTbody.innerHTML = '<tr><td colspan="5" class="empty-row">No destination statistics available.</td></tr>';
  } else {
    const totalRev = data.total_revenue || 1;
    destTbody.innerHTML = data.destination_stats
      .map((row) => {
        const pct = Math.round((row.revenue / totalRev) * 100);
        return `
          <tr>
            <td><strong>${escapeHTML(row.destination)}</strong></td>
            <td>${row.bookings}</td>
            <td>${row.travellers}</td>
            <td>${formatINR(row.revenue)}</td>
            <td>
              <span class="inline-bar-track"><span class="bar-fill" style="display:block;width:${pct}%"></span></span>
              ${pct}%
            </td>
          </tr>
        `;
      })
      .join("");
  }

  // C.6 Frequently Travelling Customers
  const freqTbody = document.getElementById("frequent-customers-tbody");
  if (!data.frequent_customers.length) {
    freqTbody.innerHTML = `<tr><td colspan="4" class="empty-row">No customers with ${minBookings}+ confirmed bookings.</td></tr>`;
  } else {
    freqTbody.innerHTML = data.frequent_customers
      .map(
        (c) => `
        <tr>
          <td><strong>${escapeHTML(c.customer_id)}</strong></td>
          <td>${escapeHTML(c.name)}</td>
          <td><span class="badge badge-green">${c.bookings} trips</span></td>
          <td>${formatINR(c.total_spent)}</td>
        </tr>
      `
      )
      .join("");
  }
}

document.getElementById("btn-refresh-frequent").addEventListener("click", () => loadAnalytics().catch((err) => showToast(err.message, true)));

// ==========================================================================
// PART D: REPORTS & DATA MANAGEMENT (D.1 - D.5)
// ==========================================================================
async function loadPaymentsAndMonthlyReport() {
  const [payData, repData] = await Promise.all([
    apiRequest("/api/payments"),
    apiRequest("/api/reports/monthly"),
  ]);

  // D.3 Payment Records
  const pTbody = document.getElementById("payments-tbody");
  if (!payData.payments.length) {
    pTbody.innerHTML = '<tr><td colspan="6" class="empty-row">No payment records logged yet.</td></tr>';
  } else {
    pTbody.innerHTML = payData.payments
      .map((p) => {
        const badge =
          p.status === "Paid"
            ? '<span class="badge badge-green">Paid</span>'
            : '<span class="badge badge-amber">Refunded</span>';
        return `
          <tr>
            <td><strong>${escapeHTML(p.payment_id)}</strong></td>
            <td>${escapeHTML(p.booking_id)}</td>
            <td>${escapeHTML(p.customer_id)}</td>
            <td>${formatINR(p.amount)}</td>
            <td>${badge}</td>
            <td>${escapeHTML(p.payment_date)}</td>
          </tr>
        `;
      })
      .join("");
  }

  // D.5 Monthly Booking & Revenue Report
  const mChart = document.getElementById("monthly-chart");
  const mTbody = document.getElementById("monthly-report-tbody");
  const rows = repData.monthly_report;

  if (!rows.length) {
    mChart.innerHTML = "";
    mTbody.innerHTML = '<tr><td colspan="5" class="empty-row">No bookings available for monthly report.</td></tr>';
  } else {
    const maxRev = Math.max(...rows.map((r) => r.revenue), 1);
    mChart.innerHTML = rows
      .map((r) => {
        const pct = Math.round((r.revenue / maxRev) * 100);
        return `
          <div class="bar-item">
            <div class="bar-meta">
              <span>${escapeHTML(r.month)}</span>
              <span>${formatINR(r.revenue)}</span>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          </div>
        `;
      })
      .join("");

    mTbody.innerHTML =
      rows
        .map(
          (r) => `
        <tr>
          <td><strong>${escapeHTML(r.month)}</strong></td>
          <td>${r.confirmed_bookings}</td>
          <td>${r.cancelled_bookings}</td>
          <td>${r.travellers}</td>
          <td>${formatINR(r.revenue)}</td>
        </tr>
      `
        )
        .join("") +
      `
        <tr style="background:#f0fdfa;font-weight:700;">
          <td colspan="4">GRAND TOTAL REVENUE</td>
          <td>${formatINR(repData.grand_total)}</td>
        </tr>
      `;
  }
}

document.getElementById("btn-save-csv").addEventListener("click", async () => {
  try {
    const res = await apiRequest("/api/data/save-packages-csv", { method: "POST" });
    showToast(res.message);
  } catch (err) {
    showToast(err.message, true);
  }
});

document.getElementById("btn-save-json").addEventListener("click", async () => {
  try {
    const res = await apiRequest("/api/data/save-bookings-json", { method: "POST" });
    showToast(res.message);
  } catch (err) {
    showToast(err.message, true);
  }
});

document.getElementById("btn-save-payments").addEventListener("click", async () => {
  try {
    const res = await apiRequest("/api/data/save-payments-json", { method: "POST" });
    showToast(res.message);
  } catch (err) {
    showToast(err.message, true);
  }
});

document.getElementById("btn-load-disk").addEventListener("click", async () => {
  try {
    const res = await apiRequest("/api/data/load-all", { method: "POST" });
    showToast(res.message);
    await refreshEverything();
  } catch (err) {
    showToast(err.message, true);
  }
});

document.getElementById("btn-export-monthly").addEventListener("click", async () => {
  try {
    const res = await apiRequest("/api/reports/monthly/export", { method: "POST" });
    showToast(res.message);
  } catch (err) {
    showToast(err.message, true);
  }
});

// --------------------------------------------------------------------------
// Demo Data Loader & Tab Switching
// --------------------------------------------------------------------------
document.getElementById("btn-load-demo").addEventListener("click", async () => {
  if (!confirm("This replaces ALL current data with sample data. Continue?")) return;
  try {
    const res = await apiRequest("/api/demo/load", { method: "POST" });
    showToast(res.message);
    await refreshEverything();
  } catch (err) {
    showToast(err.message, true);
  }
});

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tabId = btn.dataset.tab;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));

    btn.classList.add("active");
    document.getElementById("tab-" + tabId).classList.add("active");
    document.getElementById("page-title").textContent = TAB_META[tabId].title;
    document.getElementById("page-subtitle").textContent = TAB_META[tabId].subtitle;
  });
});

// A booking cannot be dated in the future, so limit the date picker to today
const now = new Date();
document.getElementById("bk-date").max = [
  now.getFullYear(),
  String(now.getMonth() + 1).padStart(2, "0"),
  String(now.getDate()).padStart(2, "0"),
].join("-");

// Initial Load
refreshEverything().catch((err) => showToast(err.message, true));
