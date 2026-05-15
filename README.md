# ScraperX — E-Commerce Web Scraper

A full-stack web scraping application built with **Flask** that scrapes product data from e-commerce websites, stores it in a database, and provides a premium dark UI with search, filtering, and Excel export.

## Features

- 🕷️ **Scrape** product data (title, price, rating, reviews, description, category, image)
- 🗄️ **SQLite database** storage with deduplication
- 🔍 **Search & Filter** by keyword, category, source site, with sorting
- 📊 **Export to Excel** (.xlsx) with styled formatting
- 🔌 **REST API** endpoint (`/api/products`)
- 🌐 Supports **books.toscrape.com** (demo-safe) + any custom URL via heuristic extraction

## Tech Stack

| Layer      | Technology             |
|------------|------------------------|
| Backend    | Python 3.9+, Flask 3   |
| Database   | SQLite + Flask-SQLAlchemy |
| Scraping   | BeautifulSoup4, Requests |
| Export     | openpyxl               |
| Frontend   | Vanilla HTML/CSS/JS (dark UI) |

## Setup

```bash
# Clone the repo
git clone https://github.com/gagankumarks/webscrapping.git
cd webscrapping

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate      # Linux/macOS
venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Open **http://localhost:5050** in your browser.

## Usage

1. **Dashboard** — overview of all scraped products and stats
2. **Scrape** — choose a target (Books to Scrape or custom URL), set pages, launch
3. **Products** — browse, search, filter, and sort all products
4. **Export** — download current filtered results as a styled Excel file

## Project Structure

```
webscrapping/
├── app.py          # Flask app factory & entry point
├── models.py       # SQLAlchemy Product model
├── routes.py       # All Flask routes & API
├── scraper.py      # Multi-site scraper engine
├── exporter.py     # Excel export with openpyxl
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── products.html
│   ├── product_detail.html
│   └── scrape.html
└── static/
    ├── css/style.css
    └── js/main.js
```

## API

```
GET /api/products?q=<search_term>
```
Returns JSON array of up to 100 matching products.
