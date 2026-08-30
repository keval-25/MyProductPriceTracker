# ⌨️ Personal Product Price Tracker

A fully functional, deployment-ready personal price-monitoring web application designed for tracking products across Indian e-commerce websites (Amazon India, Flipkart, Amkette Official) with automated twice-daily price checks, Telegram alerts, price drop detection, target price decision engine, interactive history charts, and modular scraper adapters.

---

## 🌟 Initial Tracked Product

* **Product**: EvoFox Katana X2 TKL Wired Mechanical Gaming Keyboard — White
* **Official URL**: [Amkette Product Page](https://www.amkette.com/products/evofox-katana-x2-tkl-wired-mechanical-gaming-keyboard-white)
* **Target Price**: **₹1,750**
* **Maximum Acceptable Price**: **₹2,000**
* **Preferred Buying Price**: **₹1,700 – ₹1,750**
* **Absolute Alert Rule**: Generate high-priority Telegram alert when reputable seller offers product at or below **₹1,750**.

---

## 🏗️ Architecture & Tech Stack

* **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0, `httpx`, `beautifulsoup4`, APScheduler.
* **Database**: SQLite (`./data/prices.db`) by default with clean PostgreSQL migration compatibility.
* **Frontend**: React 18, TypeScript, Tailwind CSS, Vite, Lucide Icons, Recharts.
* **Notifications**: Telegram Bot API integration (Daily summary report, Price drop alert, Target price reached alert, Exceptional deal alert).
* **Scraper Adapters**: Modular `RetailerAdapter` interface (`AmketteAdapter`, `FlipkartAdapter`, `AmazonAdapter`).
* **Deployment**: Docker, Docker Compose, Windows Task Scheduler support.

---

## 🚀 Quick Start (Local Setup)

### Prerequisites
* Python 3.11+
* Node.js 18+ and npm

### 1. Clone & Setup Environment

```bash
# Clone project repository
git clone https://github.com/your-username/product-tracker.git
cd product-tracker

# Create and activate Python virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

# Install Python backend dependencies
pip install -r backend/requirements.txt
```

### 2. Configure Secrets (.env)

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Edit `.env`:

```env
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGhIJKlmNoPQRsTUVwxyZ
TELEGRAM_CHAT_ID=987654321
TELEGRAM_NOTIFICATIONS_ENABLED=true
DATABASE_URL=sqlite:///./data/prices.db
TIMEZONE=Asia/Kolkata
CHECK_TIMES=10:00,20:00
HOST=0.0.0.0
PORT=8000
```

### 3. Run Application

To launch both the FastAPI backend and bundled React frontend:

```bash
python start.py
```

Open your browser at:
* **Dashboard**: [http://localhost:8000](http://localhost:8000)
* **OpenAPI Specs**: [http://localhost:8000/docs](http://localhost:8000/docs)

For frontend hot-reload development:
```bash
cd frontend
npm install
npm run dev
# Dashboard opens on http://localhost:5173
```

---

## 🤖 Telegram Bot Configuration Guide

### 1. Create a Telegram Bot
1. Open Telegram and search for `@BotFather`.
2. Send command: `/newbot`.
3. Choose a name and username for your bot (e.g. `MyPriceTrackerBot`).
4. Copy the HTTP API token provided by BotFather (e.g. `7890123456:AAFd...`).
5. Paste this into `TELEGRAM_BOT_TOKEN` in `.env` or in the UI **Settings → Telegram** panel.

### 2. Obtain Your Telegram Chat ID
1. Search for `@userinfobot` or `@raw_data_bot` on Telegram.
2. Send `/start` to get your numerical user `Id` (e.g. `987654321`).
3. Alternatively, send any message to your newly created bot, then visit:
   `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
4. Copy the `id` under `chat`.
5. Paste into `TELEGRAM_CHAT_ID` in `.env` or UI Settings.

### 3. Test Connection
In the web dashboard, click **Settings → Send Test Message**. You should immediately receive:
> `✅ Price Tracker Telegram integration is working.`

### 4. Interactive Telegram Bot Commands
You can message your Telegram bot directly with these commands:
* `/price` or `/status` — View current price observations, target comparison, and buy recommendations.
* `/check` — Trigger immediate price extraction across all stores.
* `/history` — View recent price observation logs.
* `/settings` — Display active scheduler and notification configuration.

---

## 🐳 Docker Deployment Guide

Run the full application in a containerized environment on any Linux VPS or server:

```bash
# Build and launch Docker container
docker compose -f docker/docker-compose.yml up -d --build

# View container logs
docker compose -f docker/docker-compose.yml logs -f
```

The database persists in Docker volume `price_tracker_data`.

---

## ⚙️ Running via Windows Task Scheduler (Option A)

To run automated checks on Windows without Docker:

1. Open **Task Scheduler** on Windows (`taskschd.msc`).
2. Click **Create Task...**
3. Set Name to `PriceTracker_Check`.
4. Under **Triggers**, create two daily triggers:
   * **10:00 AM IST**
   * **8:00 PM IST**
5. Under **Actions**, set Action to **Start a program**:
   * Program/script: `C:\CHECKOUTS\ProductTracker\.venv\Scripts\python.exe`
   * Arguments: `-c "import asyncio, sys; sys.path.insert(0, 'backend'); from app.scheduler import price_scheduler; asyncio.run(price_scheduler.run_all_checks())"`
   * Start in: `C:\CHECKOUTS\ProductTracker`

---

## ⚡ Quick Product Setup (URL or Product Name)

The application features a **Smart Auto-Setup Engine** (`POST /api/products/quick-add`). You can setup products in two easy ways:

### Option 1: Paste Direct E-Commerce Product URL
Simply paste any product page URL from Amkette, Flipkart, or Amazon:
1. Open the dashboard and click **+ Add Product** → **Quick Setup**.
2. Paste your store link (e.g. `https://www.amkette.com/products/evofox-katana-x2-tkl-wired-mechanical-gaming-keyboard-white`).
3. Click **Auto-Detect & Setup**.
4. The system automatically detects the retailer, scrapes live price & title, auto-calculates target/max thresholds, creates store listings, and begins monitoring!

### Option 2: Enter Product Name / Search Query
Enter a product name (e.g. `Redragon K552 RGB`):
1. Click **+ Add Product** → **Quick Setup**.
2. Enter the product title and optional target price.
3. Click **Auto-Detect & Setup**.

---

## 🛠️ How to Deploy (Deployment Options)

### Adding New Retailer Adapters
Create a new python file in `backend/app/scrapers/<retailer_name>.py`:

```python
from app.scrapers.base import RetailerAdapter, ScrapingResult, clean_price_string

class NewRetailerAdapter(RetailerAdapter):
    name = "NewRetailer"

    async def fetch_price(self, url: str, variant: str = None) -> ScrapingResult:
        # Extract HTML/JSON, parse price string using clean_price_string()
        return ScrapingResult(
            price=1750.0,
            mrp=2499.0,
            currency="INR",
            availability=True,
            seller="Official Store",
            url=url,
            status="SUCCESS"
        )
```

Register the adapter in `backend/app/scrapers/__init__.py`.

---

## ⚖️ Price Decision Engine Rules

| Status | Rule | Explanation |
| :--- | :--- | :--- |
| **BUY_NOW** | `price <= target_price` (₹1,750) | Target price reached or beaten! High priority alert. |
| **GOOD_PRICE** | `₹1,750 < price <= ₹1,800` | Close to target. Great deal if needed urgently. |
| **NEAR_TARGET** | `₹1,800 < price <= ₹1,900` | Within ₹150 of target price. |
| **WAIT** | `₹1,900 < price <= ₹2,000` | Within max budget, but wait for price drop. |
| **ABOVE_BUDGET** | `price > ₹2,000` | Exceeds maximum acceptable price. |
| **UNAVAILABLE** | Restricted / Out of Stock | Source blocked or unavailable. |
| **FETCH_FAILED** | Page structure changed / HTTP error | Scraper error logged gracefully. |

---

## 🧪 Unit Tests

Run unit tests to verify parsing, decision logic, deduplication, and failover:

```bash
python -m pytest backend/tests -v
```

---

## 🔒 Compliance & Limitations

* **Amazon India Protection Compliance**: The application strictly complies with legal and terms-of-service guidelines. It does **NOT** implement CAPTCHA bypass, stealth browser techniques, or proxy rotation. If Amazon returns bot verification or HTTP 503/403, the status is marked as `UNAVAILABLE` without crashing or interrupting other scrapers.
* **MRP vs Selling Price**: Selling price is strictly parsed from active product listing tags, ignoring EMI prices or unrelated variants.
* **Variant Matching**: Validates variant string (e.g. White / Red switch) to prevent false alerts on Black or Full-Size variants.
