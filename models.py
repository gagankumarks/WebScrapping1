from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Product(db.Model):
    __tablename__ = "products"

    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(500), nullable=False)
    price       = db.Column(db.String(50),  nullable=True)
    rating      = db.Column(db.String(50),  nullable=True)
    reviews     = db.Column(db.String(50),  nullable=True)
    description = db.Column(db.Text,        nullable=True)
    category    = db.Column(db.String(200), nullable=True)
    image_url   = db.Column(db.String(1000),nullable=True)
    product_url = db.Column(db.String(1000),nullable=True)
    source_site = db.Column(db.String(200), nullable=True)
    scraped_at  = db.Column(db.DateTime,    default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":          self.id,
            "title":       self.title,
            "price":       self.price,
            "rating":      self.rating,
            "reviews":     self.reviews,
            "description": self.description,
            "category":    self.category,
            "image_url":   self.image_url,
            "product_url": self.product_url,
            "source_site": self.source_site,
            "scraped_at":  self.scraped_at.strftime("%Y-%m-%d %H:%M") if self.scraped_at else "",
        }

    def __repr__(self):
        return f"<Product {self.id}: {self.title[:40]}>"
