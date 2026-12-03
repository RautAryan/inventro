
from datetime import datetime, timedelta, date
from sqlalchemy import func

from app import app, db, Product, Transaction


def get_sales_summary(user_id):
    """get lifetime sales, profit and units sold."""

    with app.app_context():
        result = db.session.query(
            func.coalesce(func.sum(Transaction.total_sales), 0),
            func.coalesce(func.sum(Transaction.profit), 0),
            func.coalesce(func.sum(Transaction.quantity), 0)
        ).filter(
            Transaction.user_id == user_id
        ).first()

        return {
            "total_sales": round(float(result[0]), 2),
            "total_profit": round(float(result[1]), 2),
            "units_sold": int(result[2])
        }


def get_top_products(user_id, limit=5):
    """Find the best-selling products."""

    with app.app_context():
        results = db.session.query(
            Product.product_name,
            func.sum(Transaction.quantity).label("units_sold"),
            func.sum(Transaction.total_sales).label("revenue"),
            func.sum(Transaction.profit).label("profit")
        ).join(
            Transaction,
            Transaction.product_id == Product.id
        ).filter(
            Product.user_id == user_id,
            Transaction.user_id == user_id
        ).group_by(
            Product.id,
            Product.product_name
        ).order_by(
            func.sum(Transaction.quantity).desc()
        ).limit(limit).all()

        return [
            {
                "product_name": row.product_name,
                "units_sold": int(row.units_sold),
                "revenue": round(float(row.revenue), 2),
                "profit": round(float(row.profit), 2)
            }
            for row in results
        ]


def get_low_stock(user_id, threshold=5):
    """Find products with low stock."""

    with app.app_context():
        products = Product.query.filter(
            Product.user_id == user_id,
            Product.quantity <= threshold
        ).order_by(
            Product.quantity.asc()
        ).all()

        return [
            {
                "product_name": product.product_name,
                "category": product.category,
                "available_quantity": product.quantity,
                "selling_price": product.selling_price
            }
            for product in products
        ]


def get_daily_sales(user_id, target_date=None):
    """Get sales and profit for a particular date."""

    if target_date is None:
        target_date = date.today()

    start = datetime.combine(target_date, datetime.min.time())
    end = start + timedelta(days=1)

    with app.app_context():
        result = db.session.query(
            func.coalesce(func.sum(Transaction.total_sales), 0),
            func.coalesce(func.sum(Transaction.profit), 0),
            func.coalesce(func.sum(Transaction.quantity), 0),
            func.count(Transaction.id)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.timestamp >= start,
            Transaction.timestamp < end
        ).first()

        return {
            "date": target_date.isoformat(),
            "total_sales": round(float(result[0]), 2),
            "total_profit": round(float(result[1]), 2),
            "units_sold": int(result[2]),
            "transactions": int(result[3])
        }


def get_monthly_sales(user_id, year=None, month=None):
    """Get sales and profit for a particular month."""

    now = date.today()
    year = year or now.year
    month = month or now.month

    start = datetime(year, month, 1)

    if month == 12:
        end = datetime(year + 1, 1, 1)
    else:
        end = datetime(year, month + 1, 1)

    with app.app_context():
        result = db.session.query(
            func.coalesce(func.sum(Transaction.total_sales), 0),
            func.coalesce(func.sum(Transaction.profit), 0),
            func.coalesce(func.sum(Transaction.quantity), 0),
            func.count(Transaction.id)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.timestamp >= start,
            Transaction.timestamp < end
        ).first()

        return {
            "month": start.strftime("%B %Y"),
            "total_sales": round(float(result[0]), 2),
            "total_profit": round(float(result[1]), 2),
            "units_sold": int(result[2]),
            "transactions": int(result[3])
        }


def get_inventory_value(user_id):
    """Calculate the current inventory value."""

    with app.app_context():
        result = db.session.query(
            func.coalesce(
                func.sum(Product.cost_price * Product.quantity), 0
            ),
            func.coalesce(
                func.sum(Product.selling_price * Product.quantity), 0
            ),
            func.coalesce(func.sum(Product.quantity), 0)
        ).filter(
            Product.user_id == user_id
        ).first()

        return {
            "stock_cost_value": round(float(result[0]), 2),
            "potential_sales_value": round(float(result[1]), 2),
            "total_stock_units": int(result[2])
        }



def get_monthly_sales_comparison(user_id):
    """Compare historical monthly sales and identify the highest sales month."""

    with app.app_context():
        results = db.session.query(
            func.date_format(
                Transaction.timestamp, '%Y-%m'
            ).label("month"),
            func.sum(Transaction.total_sales).label("revenue"),
            func.sum(Transaction.profit).label("profit"),
            func.sum(Transaction.quantity).label("units_sold")
        ).filter(
            Transaction.user_id == user_id
        ).group_by(
            func.date_format(Transaction.timestamp, '%Y-%m')
        ).order_by(
            func.date_format(Transaction.timestamp, '%Y-%m')
        ).all()

        monthly_data = []

        for row in results:
            monthly_data.append({
                "month": row.month,
                "total_sales": float(row.revenue or 0),
                "total_profit": float(row.profit or 0),
                "units_sold": int(row.units_sold or 0)
            })

        highest_sales_month = None

        if monthly_data:
            highest_sales_month = max(
                monthly_data,
                key=lambda x: x["total_sales"]
            )

        return {
            "months": monthly_data,
            "highest_sales_month": highest_sales_month
        }

