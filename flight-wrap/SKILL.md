---
name: flight-wrap
description: >-
  Generate a Flighty-style Flight Passport and 2-slide 9:16 Instagram Story Flight Wrap
  from a user's calendar, email, or flight log — no iPhone or paid app required. Supports
  km/mi units, 3 color themes (Navan purple, Batik blue & gold, Star silver), and
  privacy-safe stat options (Cadence & Turnaround, Global Crossings, Ultra-Long-Haul,
  or opt-in Business vs. Personal split). Use when the user asks for a flight wrap,
  travel recap, flight passport, year-in-review flights, or Instagram Story cards of
  their flights.
---

# Flight Wrap (`flight-wrap`)

Turn a year of flights from **Google Calendar**, **email** (personal and/or work), or a **manual list** into a share-ready **3-card 9:16 Instagram Story deck** (high-DPI `2160×3840` PNGs):

1. **Card 0 — Flight Passport:** Dotted world map centered on your home hub, true 3D spherical great-circle flight arcs, circular country flags, total flights / distance / flight time / airports / airlines, and passport MRZ footer.
2. **Card 1 — Flight Wrap (01 / 02 · Distance & Cadence):** Progress to the Moon & Earth orbits, Top Routes breakdown, and 12-month flight activity sparkbar.
3. **Card 2 — Flight Wrap (02 / 02 · Airlines & Extremes):** Airline loyalty breakdown, customizable Card 05 stat slot, and Longest vs. Shortest leg extremes.

---

## Step 1: Collect & Reconcile Flights (Confirm Before Rendering)

Gather the user's flights for the target year from whatever sources they provide or grant access to:

- **Google Calendar:** Search primary, work, and shared travel calendars for `"Flight"` (especially `eventType=fromGmail` auto-created flight events) across `YYYY-01-01` to `YYYY-12-31`.
- **Email (Personal & Work):** Search for airline booking confirmations, e-tickets, check-in reminders, boarding passes, and corporate travel portals (e.g., Navan, Concur, Amex GBT, TripActions).
- **Manual / CSV / JSON:** Accept a pasted list or file directly if the user prefers.

**Mandatory Hygiene & Exclusions:**
1. Ask the user if any specific calendars, senders, or companions' itineraries should be **excluded** (e.g., partner's or teammates' flight notifications).
2. **Deduplicate** across calendar + email (e.g., same flight appearing on both personal and work calendars, or airline + travel-portal confirmations).
3. **Exclude** expired/unpaid holds, cancelled/disrupted legs replaced by rebooked flights, and future-year bookings purchased in Q4.
4. **Verify closed loops:** Check that origin → destination chains make sense and flag any gaps.
5. **Always list the reconciled flights and totals in a Markdown table and wait for user confirmation before rendering.**

---

## Step 2: Ask Style & Privacy Preferences

Before running the renderer, ask the user to choose:

1. **Color Theme (`--theme`):**
   - **`navan`** *(default)* — Deep royal purple & glowing lavender-pink (`#5b3cc4` / `#1b1535` / `#f0abfc`).
   - **`batik`** — Deep batik navy blue & warm gold (`#0c2340` / `#08172b` / `#f0b323`).
   - **`star`** — Sleek carbon-graphite, brushed silver & crisp white (`#2b2d34` / `#14161b` / `#e5e7eb`).
2. **Distance Units (`--units`):**
   - `km` *(default)* or `mi`.
3. **Story 2 · Card 05 Stat Slot (`--card5`):**
   - **`cadence`** *(recommended / privacy-safe)* — Flight cadence (1 flight every *N* days), fastest turnaround between flights, and average flight distance/duration.
   - **`crossings`** *(privacy-safe)* — Continents visited, Equator crossings, and International Date Line crossings.
   - **`ulh`** *(privacy-safe)* — Ultra-long-haul specialist (% of total distance from >10,000 km legs + average leg length).
   - **`business_split`** *(opt-in)* — Business vs. Personal travel split (% of distance and flight counts). **Never include business/personal split on rendered cards unless the user explicitly opts in.**
4. **Passport Identity:**
   - Name / initials for the circular badge (e.g., `AC`), home hub IATA code (e.g., `SIN` or `SFO`), and optional handle/domain for the bottom MRZ line (e.g., `EXAMPLE.COM` or `FLIGHTWRAP`).

---

## Step 3: Build Input JSON & Render

Write the confirmed flights to a JSON file matching [`examples/sample_flights.json`](./examples/sample_flights.json):

```json
{
  "year": 2026,
  "name": "ALEX CHEN",
  "initials": "AC",
  "home_airport": "SIN",
  "mrz_tag": "ALEXCHEN.DEV",
  "flights": [
    {
      "date": "2026-03-02",
      "dep_time": "10:10",
      "arr_time": "09:05",
      "flight": "SQ 32",
      "airline_code": "SQ",
      "airline": "Singapore Airlines",
      "origin": "SIN",
      "destination": "SFO",
      "duration_min": 895,
      "category": "work"
    }
  ]
}
```

- `dep_time`, `arr_time`, and `category` (`"work"` or `"personal"`) are optional.
- If a flight uses an airport not in the built-in 120+ airport table, add an `"airports"` dictionary in the JSON:
  ```json
  "airports": {
    "XYZ": {"lat": 1.23, "lon": 103.45, "city": "City", "country": "SG", "continent": "Asia"}
  }
  ```
- Optional `"fastest_turnaround"` override (`{"duration": "11h 40m", "route": "KUL → SIN → AMS (Oct 3)"}`) if exact local arrival/departure timestamps aren't on every flight.

Run the zero-dependency renderer (requires Python 3.9+ and Chrome, Edge, or Chromium installed locally):

```bash
python "<SKILL_DIR>/scripts/render_flight_wrap.py" \
  --input flights.json \
  --out-dir ./out \
  --theme navan \
  --units km \
  --card5 cadence
```

### CLI Flags

| Flag | Values | Default | Description |
| :--- | :--- | :--- | :--- |
| `--input` | path | *(required)* | Confirmed flights JSON file |
| `--out-dir` | path | `.` | Output directory for rendered PNGs |
| `--theme` | `navan`, `batik`, `star` | `navan` | Visual color palette (`navan` purple, `batik` blue, `star` silver) |
| `--units` | `km`, `mi` | `km` | Distance units across all cards |
| `--card5` | `cadence`, `crossings`, `ulh`, `business_split` | `cadence` | Story 2 Card 05 stat module |
| `--passport-ratio` | `story`, `card` | `story` | `story` = 9:16 (`1080×1920`), `card` = compact (`1080×1520`) |
| `--chrome` | path | *(auto-detect)* | Explicit path to Chrome / Edge / Chromium binary |

---

## Step 4: Visually Inspect & Deliver

1. Open and inspect all 3 generated PNGs (`flight_passport_<year>.png`, `flight_wrap_<year>_story1.png`, `flight_wrap_<year>_story2.png`) before showing them to the user.
2. Check that:
   - No text or MRZ characters clip or wrap awkwardly.
   - All great-circle arcs render smoothly without awkward edge jumps.
   - All country flags render cleanly (zero broken emoji boxes).
   - No opted-out private stats (such as business/personal split) appear anywhere on the cards or MRZ footer.
3. Present all 3 cards to the user and offer to swap themes, units, or Card 05 on demand.
