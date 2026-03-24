# Amazon Price Tracker

A local-only full-stack web application for tracking Amazon product prices over time. Search for products, save them to a local database, and visualize price trends with interactive charts.

![Tech Stack](https://img.shields.io/badge/Next.js-black?logo=next.js) ![Tech Stack](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white) ![Tech Stack](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white) ![Tech Stack](https://img.shields.io/badge/D3.js-F9A03C?logo=d3.js&logoColor=white) ![Tech Stack](https://img.shields.io/badge/Tailwind_CSS-06B6D4?logo=tailwindcss&logoColor=white)

---

## Features

- **Search** Amazon products by keyword
- **Scrape by URL** — paste any Amazon product link to track it directly
- **Track** products and save them to a local SQLite database
- **Price history** recorded each time a product is scraped
- **Interactive D3.js chart** with tooltips showing price trends over time
- **Price stats** — lowest, average, and highest tracked prices at a glance
- **Re-scrape** individual products to get updated prices on demand
- **Favorite** products for quick filtering
- **Sort & filter** tracked products by date, title, or rating
- **Export** price history to CSV
- **Scheduled re-scraping** via APScheduler (configurable interval)
- **Fallback data** — if Amazon blocks a request, sample products are shown so the UI stays usable
- **Responsive UI** with loading, error, and empty states

---

## Quick Start

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm

### 1. Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Create a .env file
cp .env.example .env         # or create manually (see Configuration below)

# Start the server
uvicorn app.main:app --reload --port 8000
```

API runs at **http://localhost:8000** — interactive docs at **/docs**.

### 2. Frontend

```bash
cd frontend

# Install dependencies
npm install

# Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api" > .env.local

# Start dev server
npm run dev
```

UI runs at **http://localhost:3000**.

### 3. Scheduler (Optional)

Re-scrape all tracked products on a recurring interval:

```bash
cd backend
python -m app.scheduler
```

Default: every 6 hours. Configurable via `SCRAPE_INTERVAL_HOURS` in `.env`.

---

## Configuration

Create `backend/.env`:

```env
BACKEND_PORT=8000
SCRAPE_INTERVAL_HOURS=6
REQUEST_TIMEOUT=15
USER_AGENT=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36
DATABASE_URL=sqlite:///./app/db/tracker.db
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

> If you change the backend port, update `NEXT_PUBLIC_API_URL` to match.

---

## API Endpoints

| Method | Endpoint                         | Description                        |
|--------|----------------------------------|------------------------------------|
| GET    | `/api/search?q=...`              | Search Amazon products             |
| POST   | `/api/scrape`                    | Save a product from search results |
| POST   | `/api/scrape-url`                | Scrape & save by Amazon URL        |
| GET    | `/api/products`                  | List all tracked products          |
| GET    | `/api/products/{id}`             | Get product with price history     |
| GET    | `/api/products/{id}/history`     | Get price history only             |
| POST   | `/api/products/{id}/rescrape`    | Re-scrape a single product         |
| POST   | `/api/products/{id}/favorite`    | Toggle favorite status             |
| GET    | `/api/products/{id}/export`      | Export price history as CSV        |

### Example Usage

```bash
# Search
curl "http://localhost:8000/api/search?q=AirPods+Pro"

# Scrape by URL
curl -X POST http://localhost:8000/api/scrape-url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.amazon.com/dp/B0D1XD1ZV3"}'

# List tracked products (sorted, filtered)
curl "http://localhost:8000/api/products?sort_by=rating&order=desc&favorites_only=false"

# Get product detail with price history
curl "http://localhost:8000/api/products/1"

# Re-scrape
curl -X POST "http://localhost:8000/api/products/1/rescrape"

# Export CSV
curl "http://localhost:8000/api/products/1/export" -o prices.csv
```

---

## Project Structure

```
amazon-price-tracker/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py          # REST API endpoints
│   │   ├── db/
│   │   │   ├── database.py        # SQLite connection & schema
│   │   │   └── repository.py      # Data access layer
│   │   ├── models/
│   │   │   └── schemas.py         # Pydantic request/response models
│   │   ├── services/
│   │   │   └── scraper.py         # Amazon scraping logic + fallback data
│   │   ├── config.py              # Environment configuration
│   │   ├── main.py                # FastAPI application entry point
│   │   └── scheduler.py           # APScheduler for periodic re-scraping
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx           # Home — search + scrape-by-URL
│   │   │   ├── products/
│   │   │   │   ├── page.tsx       # Tracked products grid
│   │   │   │   └── [id]/page.tsx  # Product detail + D3 chart
│   │   │   ├── layout.tsx         # Root layout with nav
│   │   │   └── globals.css        # Tailwind + theme variables
│   │   ├── components/
│   │   │   ├── ProductCard.tsx    # Product card component
│   │   │   ├── PriceChart.tsx     # D3.js interactive price chart
│   │   │   └── SearchBar.tsx      # Search input component
│   │   └── lib/
│   │       └── api.ts             # Axios API client
│   └── package.json
├── .gitignore
└── README.md
```

---

## Tech Stack

| Layer     | Technology                              |
|-----------|-----------------------------------------|
| Frontend  | Next.js, React, Tailwind CSS, Axios     |
| Charts    | D3.js                                   |
| Backend   | Python, FastAPI, BeautifulSoup, Requests |
| Database  | SQLite                                  |
| Scheduler | APScheduler                             |

---

## How It Works

1. **Search** — enter a keyword; the backend scrapes Amazon search results and returns product data
2. **Track** — click "Track This Product" to save it to the local SQLite database with its current price
3. **History** — each time a product is scraped (manually or by the scheduler), a new price entry is recorded
4. **Visualize** — the product detail page shows a D3.js line chart of price over time, plus min/avg/max stats
5. **Fallback** — if Amazon blocks the scraping request, the app shows sample data so the UI remains functional

---

## Troubleshooting

**Backend won't start**
- Ensure Python 3.10+ is installed and the virtual environment is activated
- Run `pip install -r requirements.txt` if dependencies are missing

**Frontend can't connect to backend**
- Ensure the backend is running and the port in `frontend/.env.local` matches
- CORS allows all origins by default for local use

**No search results / Amazon blocking**
- Amazon may return a CAPTCHA for automated requests — the app falls back to sample data
- Try the "Scrape by URL" feature instead (paste a direct product link)
- Wait a few minutes and try again; the scraper rotates user agents automatically
- Check the backend terminal for detailed logs

**Database issues**
- The SQLite database is created automatically at `backend/app/db/tracker.db` on first run
- To reset, delete `tracker.db` and restart the backend

**Port conflicts**
- Change ports via `.env` / `.env.local` and restart both servers

---

## License

This project is for personal/local use only.
