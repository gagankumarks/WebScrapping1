"""
routes.py – All Flask routes
"""

import os
import threading
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, jsonify, send_file
)
from models import db, Product
from scraper import run_scraper
from exporter import export_to_excel

main_bp = Blueprint("main", __name__)

# simple in-memory progress tracker
_scrape_state = {"running": False, "count": 0, "total": 0, "done": False, "error": ""}


# ─────────────────────────── Home / dashboard ────────────────────────────────

@main_bp.route("/")
def index():
    total   = Product.query.count()
    sources = db.session.query(Product.source_site, db.func.count(Product.id))\
                .group_by(Product.source_site).all()
    recent  = Product.query.order_by(Product.scraped_at.desc()).limit(6).all()
    return render_template("index.html",
                           total=total, sources=sources, recent=recent)


# ─────────────────────────── Products list ───────────────────────────────────

@main_bp.route("/products")
def products():
    query   = request.args.get("q", "").strip()
    category= request.args.get("category", "").strip()
    source  = request.args.get("source", "").strip()
    sort_by = request.args.get("sort", "scraped_at")
    page    = request.args.get("page", 1, type=int)

    qs = Product.query

    if query:
        like = f"%{query}%"
        qs = qs.filter(
            db.or_(
                Product.title.ilike(like),
                Product.description.ilike(like),
                Product.category.ilike(like),
            )
        )
    if category:
        qs = qs.filter(Product.category.ilike(f"%{category}%"))
    if source:
        qs = qs.filter(Product.source_site == source)

    sort_map = {
        "scraped_at": Product.scraped_at.desc(),
        "title":      Product.title.asc(),
        "price":      Product.price.asc(),
        "rating":     Product.rating.desc(),
    }
    qs = qs.order_by(sort_map.get(sort_by, Product.scraped_at.desc()))

    pagination = qs.paginate(page=page, per_page=20, error_out=False)

    categories = [r[0] for r in db.session.query(Product.category).distinct()
                  if r[0]]
    sources    = [r[0] for r in db.session.query(Product.source_site).distinct()
                  if r[0]]

    return render_template("products.html",
                           pagination=pagination,
                           products=pagination.items,
                           query=query,
                           selected_category=category,
                           selected_source=source,
                           sort_by=sort_by,
                           categories=categories,
                           sources=sources)


# ─────────────────────────── Product detail ──────────────────────────────────

@main_bp.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product_detail.html", product=product)


# ─────────────────────────── Scrape (async) ──────────────────────────────────

def _do_scrape(target, pages, custom_url):
    global _scrape_state
    _scrape_state = {"running": True, "count": 0, "total": 0, "done": False, "error": ""}
    try:
        from app import create_app
        app = create_app()
        with app.app_context():
            items = run_scraper(target=target, pages=pages, custom_url=custom_url)
            _scrape_state["total"] = len(items)
            for i, item in enumerate(items):
                # deduplicate by title + source
                exists = Product.query.filter_by(
                    title=item["title"], source_site=item.get("source_site", "")
                ).first()
                if not exists:
                    p = Product(**{k: v for k, v in item.items()
                                   if k in Product.__table__.columns.keys()})
                    db.session.add(p)
                    db.session.commit()
                _scrape_state["count"] = i + 1
    except Exception as exc:
        _scrape_state["error"] = str(exc)
    finally:
        _scrape_state["running"] = False
        _scrape_state["done"]    = True


@main_bp.route("/scrape", methods=["GET", "POST"])
def scrape():
    if request.method == "POST":
        if _scrape_state["running"]:
            flash("A scrape job is already running. Please wait.", "warning")
            return redirect(url_for("main.scrape"))

        target     = request.form.get("target", "books")
        pages      = int(request.form.get("pages", 3))
        custom_url = request.form.get("custom_url", "").strip()
        pages      = max(1, min(pages, 10))

        t = threading.Thread(target=_do_scrape, args=(target, pages, custom_url), daemon=True)
        t.start()
        flash("Scraping started! Watch the progress below.", "success")
        return redirect(url_for("main.scrape"))

    return render_template("scrape.html", state=_scrape_state)


@main_bp.route("/scrape/status")
def scrape_status():
    return jsonify(_scrape_state)


# ─────────────────────────── Export ──────────────────────────────────────────

@main_bp.route("/export")
def export():
    query    = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    source   = request.args.get("source", "").strip()

    qs = Product.query
    if query:
        like = f"%{query}%"
        qs = qs.filter(
            db.or_(Product.title.ilike(like), Product.description.ilike(like))
        )
    if category:
        qs = qs.filter(Product.category.ilike(f"%{category}%"))
    if source:
        qs = qs.filter(Product.source_site == source)

    products = qs.all()
    if not products:
        flash("No products to export.", "warning")
        return redirect(url_for("main.products"))

    filepath = export_to_excel(products)
    return send_file(filepath, as_attachment=True,
                     download_name=os.path.basename(filepath))


# ─────────────────────────── Delete all ──────────────────────────────────────

@main_bp.route("/clear", methods=["POST"])
def clear_db():
    Product.query.delete()
    db.session.commit()
    flash("All products deleted from database.", "info")
    return redirect(url_for("main.index"))


# ─────────────────────────── API ─────────────────────────────────────────────

@main_bp.route("/api/products")
def api_products():
    query = request.args.get("q", "").strip()
    qs    = Product.query
    if query:
        like = f"%{query}%"
        qs   = qs.filter(
            db.or_(Product.title.ilike(like), Product.description.ilike(like))
        )
    items = qs.order_by(Product.scraped_at.desc()).limit(100).all()
    return jsonify([p.to_dict() for p in items])
