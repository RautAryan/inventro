# from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
# from flask_sqlalchemy import SQLAlchemy
# from werkzeug.security import generate_password_hash, check_password_hash
# from datetime import datetime, date
# from sqlalchemy import func
# from io import BytesIO
# from urllib.parse import quote
# import re
# import qrcode
# from fpdf import FPDF
# import logging
#
# class _HideBillStatus(logging.Filter):
#     def filter(self, record):
#         return '/bill/status' not in record.getMessage()
#
# logging.getLogger('werkzeug').addFilter(_HideBillStatus())
#
# app = Flask(__name__)
# app.secret_key = "inventro_super_secret_session_key_2026"
#
# # Database Configuration for XAMPP (MySQL default user: root, password empty)
# app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost:3306/inventro_db'
# app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
#
# db = SQLAlchemy(app)
#
# # Shown on the printed bill. Not a real GST number - replace if you register for one.
# FAKE_GSTIN = "27ABCDE1234F1Z5"
#
# # >>> CHANGE THIS to your real UPI ID (the one on your PhonePe / GPay / Paytm QR) <<<
# SHOP_UPI_ID = "9529309348@ibl"
#
# PAYMENT_METHODS = ('cash', 'online', 'udhari')
# PAYMENT_LABELS = {'cash': 'Cash', 'online': 'Online (UPI)', 'udhari': 'Udhari'}
#
# # --- Predefined Category & Product Catalog ---
# PRODUCT_CATALOG = {
#     "Soap": ["Godrej_no1_soap", "Lifebuoy", "Dettol", "Dove", "Lux"],
#     "Detergent": ["Surf_excel", "Ariel", "Tide", "Wheel", "Rin"],
#     "Waffers & Namkeen": ["Bhujia_Sev", "Lays_Classic", "Kurkure", "Balaji_Wafers", "Haldiram_Aloo_Bhujia"],
#     "Chocolates": ["5_Star", "DairyMilk", "KitKat", "Munch", "Perk"],
#     "Instant Food": ["Maggi", "Yippee", "Top_Ramen"],
#     "Biscuits": ["krackjack", "Parle_G", "Good_Day", "Monaco", "Oreo"],
#     "Sweets": ["Soan_papdi", "Gulab_Jamun_Tin", "Rasgulla_Tin"],
#     "Spices": ["Turmeric_Powder", "Red_Chilli_Powder", "Coriander_Powder", "Garam_Masala"],
#     "Oil": ["Fortune_Sunflower_Oil", "Dhara_Mustard_Oil", "Saffola_Gold"],
#     "Dal": ["Toor_Dal", "Moong_Dal", "Chana_Dal", "Urad_Dal"],
#     "Icecream": ["Amul_Vanilla", "Kwality_Walls_Chocolate", "Cornetto"],
#     "Facewash": ["Himalaya_Purifying_Neem", "Garnier_Men", "Clean_and_Clear"],
#     "Cosmetics": ["Ponds_Cold_Cream", "Fair_and_Lovely", "Nivea_Body_Lotion"],
#     "Bhakti": ["Agarbatti_Cycle_Brand", "Camphor_Pills", "Dhoop_Sticks", "Pooja_Oil"]
# }
#
# # --- Database Models ---
#
# class User(db.Model):
#     __tablename__ = 'users'
#     id = db.Column(db.Integer, primary_key=True)
#     first_name = db.Column(db.String(50), nullable=False)
#     last_name = db.Column(db.String(50), nullable=False)
#     email = db.Column(db.String(120), nullable=False)
#     mobile = db.Column(db.String(15), unique=True, nullable=False)
#     shop_name = db.Column(db.String(150), nullable=False)
#     password_hash = db.Column(db.String(255), nullable=False)
#
# class Product(db.Model):
#     __tablename__ = 'products'
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     category = db.Column(db.String(100), nullable=False)
#     product_name = db.Column(db.String(150), nullable=False)
#     net_weight = db.Column(db.String(50), nullable=False)
#     cost_price = db.Column(db.Float, nullable=False)
#     selling_price = db.Column(db.Float, nullable=False)
#     quantity = db.Column(db.Integer, default=0)
#     created_at = db.Column(db.DateTime, default=datetime.utcnow)
#
#
# class Customer(db.Model):
#     """A person who has an udhari (credit) account at the shop."""
#     __tablename__ = 'customers'
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     name = db.Column(db.String(120), nullable=False)
#     mobile = db.Column(db.String(15), nullable=False)          # WhatsApp number
#     created_at = db.Column(db.DateTime, default=datetime.utcnow)
#
#
# class UdhariPayment(db.Model):
#     """Money the customer paid back against their udhari."""
#     __tablename__ = 'udhari_payments'
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
#     amount = db.Column(db.Float, nullable=False)
#     method = db.Column(db.String(15), default='cash')
#     timestamp = db.Column(db.DateTime, default=datetime.utcnow)
#
#
# class Transaction(db.Model):
#     __tablename__ = 'transactions'
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
#     quantity = db.Column(db.Integer, nullable=False)
#     selling_price = db.Column(db.Float, nullable=False)
#     cost_price = db.Column(db.Float, nullable=False)
#     total_sales = db.Column(db.Float, nullable=False)
#     profit = db.Column(db.Float, nullable=False)
#     payment_method = db.Column(db.String(15), default='cash')      # NEW
#     timestamp = db.Column(db.DateTime, default=datetime.utcnow)
#
#     product = db.relationship('Product', backref='sales')
#
#
# class Bill(db.Model):
#     """
#     One 'customer visit'. Created when the cashier presses New Bill.
#     While status == 'open', the decision engine adds items to it as it
#     detects+weighs products. Nothing touches stock until Generate is pressed.
#     """
#     __tablename__ = 'bills'
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     bill_no = db.Column(db.String(40), unique=True, nullable=False)
#     status = db.Column(db.String(15), default='open')   # 'open' | 'generated' | 'cancelled'
#     created_at = db.Column(db.DateTime, default=datetime.utcnow)
#     closed_at = db.Column(db.DateTime)
#     payment_method = db.Column(db.String(15))                                  # NEW
#     customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'))         # NEW (udhari only)
#     total_amount = db.Column(db.Float, default=0)                              # NEW
#
#     items = db.relationship('BillItem', backref='bill', cascade='all, delete-orphan',
#                             order_by='BillItem.added_at')
#     customer = db.relationship('Customer')
#
#
# class BillItem(db.Model):
#     """One product line inside a Bill. Price is captured at the moment it's added."""
#     __tablename__ = 'bill_items'
#     id = db.Column(db.Integer, primary_key=True)
#     bill_id = db.Column(db.Integer, db.ForeignKey('bills.id'), nullable=False)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
#     quantity = db.Column(db.Integer, default=1)
#     selling_price = db.Column(db.Float, nullable=False)
#     cost_price = db.Column(db.Float, nullable=False)
#     added_at = db.Column(db.DateTime, default=datetime.utcnow)
#
#     product = db.relationship('Product')
#
#
# # --- Helper ---
# def is_authenticated():
#     return 'user_id' in session
#
#
# def bill_totals(items):
#     revenue = sum(i.selling_price * i.quantity for i in items)
#     profit = sum((i.selling_price - i.cost_price) * i.quantity for i in items)
#     return revenue, profit
#
#
# def customer_balance(customer_id):
#     """Pending udhari = all generated udhari bills - all payments received."""
#     billed = db.session.query(func.coalesce(func.sum(Bill.total_amount), 0.0)).filter(
#         Bill.customer_id == customer_id, Bill.status == 'generated',
#         Bill.payment_method == 'udhari').scalar() or 0.0
#     paid = db.session.query(func.coalesce(func.sum(UdhariPayment.amount), 0.0)).filter(
#         UdhariPayment.customer_id == customer_id).scalar() or 0.0
#     return round(float(billed) - float(paid), 2)
#
#
# def bill_to_json(bill):
#     items = bill.items
#     revenue, profit = bill_totals(items)
#     return {
#         "open": bill.status == 'open',
#         "bill_id": bill.id,
#         "bill_no": bill.bill_no,
#         "status": bill.status,
#         "created_at": bill.created_at.strftime('%I:%M %p'),
#         "items": [
#             {
#                 "item_id": i.id,
#                 "product_name": i.product.product_name,
#                 "net_weight": i.product.net_weight,
#                 "quantity": i.quantity,
#                 "selling_price": i.selling_price,
#                 "subtotal": i.selling_price * i.quantity,
#             }
#             for i in items
#         ],
#         "total": round(revenue, 2),
#         "profit": round(profit, 2),
#         "item_count": len(items),
#     }
#
#
# # def make_bill_no(user_id):
# #     today_str = datetime.utcnow().strftime('%Y%m%d')
# #     count_today = Bill.query.filter(
# #         Bill.user_id == user_id,
# #         func.date(Bill.created_at) == date.today()
# #     ).count()
# #     return f"INV-{today_str}-{count_today + 1:04d}"
# def make_bill_no(user_id):
#     prefix = f"INV-{datetime.utcnow().strftime('%Y%m%d')}-"
#     last = Bill.query.filter(Bill.bill_no.like(prefix + '%')) \
#                      .order_by(Bill.bill_no.desc()).first()
#     n = int(last.bill_no.split('-')[-1]) + 1 if last else 1
#     return f"{prefix}{n:04d}"
#
# def generate_bill_pdf(bill, items, shop_name):
#     pdf = FPDF(format='A5')
#     pdf.add_page()
#     pdf.set_font("Helvetica", "B", 15)
#     pdf.cell(0, 8, shop_name or "Store", align="C", new_x="LMARGIN", new_y="NEXT")
#     pdf.set_font("Helvetica", "", 9)
#     pdf.cell(0, 5, f"GSTIN: {FAKE_GSTIN}", align="C", new_x="LMARGIN", new_y="NEXT")
#     pdf.ln(3)
#     pdf.set_draw_color(180, 180, 180)
#     pdf.line(pdf.get_x(), pdf.get_y(), pdf.get_x() + 148, pdf.get_y())
#     pdf.ln(3)
#
#     pdf.set_font("Helvetica", "", 9)
#     pdf.cell(74, 5, f"Bill No: {bill.bill_no}")
#     when = (bill.closed_at or bill.created_at).strftime('%d-%m-%Y  %I:%M %p')
#     pdf.cell(74, 5, f"Date: {when}", align="R", new_x="LMARGIN", new_y="NEXT")
#     pdf.ln(3)
#
#     pdf.set_font("Helvetica", "B", 9)
#     pdf.set_fill_color(240, 240, 240)
#     pdf.cell(66, 7, "Item", border=1, fill=True)
#     pdf.cell(22, 7, "Pack", border=1, fill=True, align="C")
#     pdf.cell(15, 7, "Qty", border=1, fill=True, align="C")
#     pdf.cell(23, 7, "Price", border=1, fill=True, align="R")
#     pdf.cell(22, 7, "Amount", border=1, fill=True, align="R", new_x="LMARGIN", new_y="NEXT")
#
#     pdf.set_font("Helvetica", "", 9)
#     total = 0.0
#     for it in items:
#         subtotal = it.selling_price * it.quantity
#         total += subtotal
#         name = it.product.product_name.replace('_', ' ')
#         pdf.cell(66, 7, name[:32], border=1)
#         pdf.cell(22, 7, str(it.product.net_weight), border=1, align="C")
#         pdf.cell(15, 7, str(it.quantity), border=1, align="C")
#         pdf.cell(23, 7, f"{it.selling_price:.2f}", border=1, align="R")
#         pdf.cell(22, 7, f"{subtotal:.2f}", border=1, align="R", new_x="LMARGIN", new_y="NEXT")
#
#     pdf.set_font("Helvetica", "B", 10)
#     pdf.cell(126, 8, "Total", border=1, align="R")
#     pdf.cell(22, 8, f"Rs.{total:.2f}", border=1, align="R", new_x="LMARGIN", new_y="NEXT")
#
#     # --- payment info ---
#     pdf.ln(3)
#     pdf.set_font("Helvetica", "", 9)
#     method_label = PAYMENT_LABELS.get(bill.payment_method, "Cash")
#     pdf.cell(0, 5, f"Payment: {method_label}", new_x="LMARGIN", new_y="NEXT")
#     if bill.payment_method == 'udhari' and bill.customer:
#         pdf.cell(0, 5, f"Customer: {bill.customer.name} ({bill.customer.mobile})",
#                  new_x="LMARGIN", new_y="NEXT")
#         pdf.set_font("Helvetica", "B", 9)
#         pdf.cell(0, 5, f"Total udhari pending: Rs.{customer_balance(bill.customer_id):.2f}",
#                  new_x="LMARGIN", new_y="NEXT")
#
#     pdf.ln(4)
#     pdf.set_font("Helvetica", "I", 8)
#     pdf.cell(0, 5, "Thank you for shopping with us!", align="C")
#
#     return bytes(pdf.output())
#
#
# # --- Auth Routes ---
#
# @app.route('/signup', methods=['GET', 'POST'])
# def signup():
#     if request.method == 'POST':
#         mobile = request.form.get('mobile', '').strip()
#         email = request.form.get('email', '').strip().lower()
#
#         if User.query.filter_by(mobile=mobile).first():
#             flash("This mobile number is already registered. Please log in.", "warning")
#             return redirect(url_for('login'))
#
#         new_user = User(
#             first_name=request.form.get('first_name', '').strip(),
#             last_name=request.form.get('last_name', '').strip(),
#             shop_name=request.form.get('shop_name', '').strip(),
#             email=email,
#             mobile=mobile,
#             password_hash=generate_password_hash(request.form.get('password'))
#         )
#         db.session.add(new_user)
#         db.session.commit()
#         flash("Account created! Log in with your mobile number.", "success")
#         return redirect(url_for('login'))
#
#     return render_template('signup.html')
#
#
# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         mobile = request.form.get('mobile', '').strip()
#         password = request.form.get('password', '')
#
#         user = User.query.filter_by(mobile=mobile).first()
#         if user and check_password_hash(user.password_hash, password):
#             session['user_id'] = user.id
#             session['shop_name'] = user.shop_name
#             session['user_name'] = f"{user.first_name} {user.last_name}"
#             flash(f"Logged in as {user.first_name}.", "success")
#             return redirect(url_for('home'))
#         else:
#             flash("Invalid Mobile Number or Password.", "danger")
#
#     return render_template('login.html')
#
#
# @app.route('/logout')
# def logout():
#     session.clear()
#     flash("You have been logged out.", "info")
#     return redirect(url_for('login'))
#
#
# # --- Core Sites ---
#
# # Site 1: Home (Live Dashboard)
# @app.route('/')
# def home():
#     if not is_authenticated():
#         return redirect(url_for('login'))
#
#     user_id = session['user_id']
#     products = Product.query.filter_by(user_id=user_id).filter(Product.quantity > 0).all()
#     recent_txs = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.timestamp.desc()).limit(10).all()
#
#     today = date.today()
#     todays_txs = Transaction.query.filter(
#         Transaction.user_id == user_id,
#         func.date(Transaction.timestamp) == today
#     ).all()
#
#     today_revenue = sum(t.total_sales for t in todays_txs)
#     today_profit = sum(t.profit for t in todays_txs)
#
#     # how today's sales were paid
#     pay_split = {'cash': 0.0, 'online': 0.0, 'udhari': 0.0}
#     for t in todays_txs:
#         pay_split[t.payment_method if t.payment_method in pay_split else 'cash'] += t.total_sales
#
#     return render_template('home.html', products=products, recent_txs=recent_txs,
#                            today_revenue=today_revenue, today_profit=today_profit,
#                            pay_split=pay_split)
#
#
# @app.route('/checkout', methods=['POST'])
# def checkout():
#     if not is_authenticated():
#         return redirect(url_for('login'))
#
#     user_id = session['user_id']
#     product_id = int(request.form.get('product_id'))
#     qty = int(request.form.get('quantity'))
#
#     product = Product.query.filter_by(id=product_id, user_id=user_id).first()
#     if not product or product.quantity < qty:
#         flash("Insufficient stock for the requested quantity.", "danger")
#         return redirect(url_for('home'))
#
#     total_sales = product.selling_price * qty
#     total_cost = product.cost_price * qty
#     profit = total_sales - total_cost
#
#     product.quantity -= qty
#     tx = Transaction(
#         user_id=user_id,
#         product_id=product.id,
#         quantity=qty,
#         selling_price=product.selling_price,
#         cost_price=product.cost_price,
#         total_sales=total_sales,
#         profit=profit,
#         payment_method='cash'
#     )
#     db.session.add(tx)
#     db.session.commit()
#
#     flash(f"Billed: {qty}x {product.product_name} for ₹{total_sales:.2f}", "success")
#     return redirect(url_for('home'))
#
#
# # ------------------------- Live camera billing API -------------------------
# # Used by the dashboard (polling) and by decision_engine.py (via FlaskInventory)
#
# @app.route('/bill/status')
# def bill_status():
#     if not is_authenticated():
#         return jsonify({"open": False}), 401
#     bill = Bill.query.filter_by(user_id=session['user_id'], status='open').first()
#     if not bill:
#         return jsonify({"open": False})
#     return jsonify(bill_to_json(bill))
#
#
# @app.route('/bill/new', methods=['POST'])
# def bill_new():
#     if not is_authenticated():
#         return jsonify({"error": "not logged in"}), 401
#     user_id = session['user_id']
#
#     existing = Bill.query.filter_by(user_id=user_id, status='open').first()
#     if existing:
#         return jsonify(bill_to_json(existing))          # already have one open - reuse it
#
#     bill = Bill(user_id=user_id, bill_no=make_bill_no(user_id), status='open')
#     db.session.add(bill)
#     db.session.commit()
#     return jsonify(bill_to_json(bill))
#
#
# @app.route('/bill/item/<int:item_id>/remove', methods=['POST'])
# def bill_remove_item(item_id):
#     if not is_authenticated():
#         return jsonify({"error": "not logged in"}), 401
#     user_id = session['user_id']
#
#     item = BillItem.query.join(Bill).filter(
#         BillItem.id == item_id, Bill.user_id == user_id, Bill.status == 'open'
#     ).first()
#     if not item:
#         return jsonify({"error": "item not found in an open bill"}), 404
#
#     bill = item.bill
#     db.session.delete(item)
#     db.session.commit()
#     return jsonify(bill_to_json(bill))
#
#
# # ---------- UPI QR for the open bill (amount is read from the DB, not from the browser) ----------
# @app.route('/bill/qr')
# def bill_qr():
#     if not is_authenticated():
#         return "not logged in", 401
#     bill = Bill.query.filter_by(user_id=session['user_id'], status='open').first()
#     if not bill or not bill.items:
#         return "no open bill", 404
#
#     amount, _ = bill_totals(bill.items)
#     shop = session.get('shop_name', 'Shop')
#     upi_uri = (f"upi://pay?pa={SHOP_UPI_ID}&pn={quote(shop)}"
#                f"&am={amount:.2f}&cu=INR&tn={quote(bill.bill_no)}")
#
#     img = qrcode.make(upi_uri, box_size=8, border=2)
#     buf = BytesIO()
#     img.save(buf, format='PNG')
#     buf.seek(0)
#     resp = send_file(buf, mimetype='image/png')
#     resp.headers['Cache-Control'] = 'no-store'
#     return resp
#
#
# # ---------- udhari customer search (old member) ----------
# @app.route('/customers/search')
# def customers_search():
#     if not is_authenticated():
#         return jsonify([]), 401
#     q = request.args.get('q', '').strip()
#     query = Customer.query.filter_by(user_id=session['user_id'])
#     if q:
#         like = f"%{q}%"
#         query = query.filter(db.or_(Customer.name.like(like), Customer.mobile.like(like)))
#     rows = query.order_by(Customer.name).limit(15).all()
#     return jsonify([
#         {"id": c.id, "name": c.name, "mobile": c.mobile, "balance": customer_balance(c.id)}
#         for c in rows
#     ])
#
#
# @app.route('/bill/generate', methods=['POST'])
# def bill_generate():
#     if not is_authenticated():
#         return jsonify({"error": "not logged in"}), 401
#     user_id = session['user_id']
#     data = request.get_json(silent=True) or {}
#
#     bill = Bill.query.filter_by(user_id=user_id, status='open').first()
#     if not bill:
#         return jsonify({"error": "no open bill"}), 404
#     if not bill.items:
#         return jsonify({"error": "bill is empty - add items or cancel"}), 400
#
#     method = data.get('payment_method')
#     if method not in PAYMENT_METHODS:
#         return jsonify({"error": "please choose a payment method"}), 400
#
#     # ---- udhari: find or create the customer ----
#     customer = None
#     if method == 'udhari':
#         if data.get('customer_id'):
#             customer = Customer.query.filter_by(id=data['customer_id'], user_id=user_id).first()
#             if not customer:
#                 return jsonify({"error": "udhari customer not found"}), 404
#         else:
#             nc = data.get('new_customer') or {}
#             name = (nc.get('name') or '').strip()
#             mobile = re.sub(r'\D', '', nc.get('mobile') or '')[-10:]
#             if not name or len(mobile) != 10:
#                 return jsonify({"error": "enter the customer's name and a 10-digit WhatsApp number"}), 400
#             customer = Customer.query.filter_by(user_id=user_id, mobile=mobile).first()
#             if not customer:
#                 customer = Customer(user_id=user_id, name=name, mobile=mobile)
#                 db.session.add(customer)
#                 db.session.flush()          # gets customer.id
#
#     revenue, _ = bill_totals(bill.items)
#
#     for item in bill.items:
#         product = Product.query.get(item.product_id)
#         if product:
#             product.quantity = max(0, product.quantity - item.quantity)
#         db.session.add(Transaction(
#             user_id=user_id, product_id=item.product_id, quantity=item.quantity,
#             selling_price=item.selling_price, cost_price=item.cost_price,
#             total_sales=item.selling_price * item.quantity,
#             profit=(item.selling_price - item.cost_price) * item.quantity,
#             payment_method=method,
#         ))
#
#     bill.status = 'generated'
#     bill.payment_method = method
#     bill.customer_id = customer.id if customer else None
#     bill.total_amount = round(revenue, 2)
#     bill.closed_at = datetime.utcnow()
#     db.session.commit()
#     return jsonify({"bill_id": bill.id, "pdf_url": url_for('bill_pdf', bill_id=bill.id)})
#
#
# @app.route('/bill/cancel', methods=['POST'])
# def bill_cancel():
#     if not is_authenticated():
#         return jsonify({"error": "not logged in"}), 401
#     user_id = session['user_id']
#
#     bill = Bill.query.filter_by(user_id=user_id, status='open').first()
#     if not bill:
#         return jsonify({"error": "no open bill"}), 404
#
#     bill.status = 'cancelled'
#     bill.closed_at = datetime.utcnow()
#     db.session.commit()
#     return jsonify({"ok": True})
#
#
# @app.route('/bill/<int:bill_id>/pdf')
# def bill_pdf(bill_id):
#     if not is_authenticated():
#         return redirect(url_for('login'))
#     bill = Bill.query.filter_by(id=bill_id, user_id=session['user_id']).first()
#     if not bill or bill.status != 'generated':
#         flash("That bill is not available to download.", "danger")
#         return redirect(url_for('home'))
#
#     pdf_bytes = generate_bill_pdf(bill, bill.items, session.get('shop_name', ''))
#     return send_file(
#         BytesIO(pdf_bytes), mimetype='application/pdf',
#         as_attachment=True, download_name=f"{bill.bill_no}.pdf"
#     )
#
#
# # ------------------------------ Udhari ledger page ------------------------------
# @app.route('/udhari', methods=['GET'])
# def udhari():
#     if not is_authenticated():
#         return redirect(url_for('login'))
#     user_id = session['user_id']
#     customers = Customer.query.filter_by(user_id=user_id).order_by(Customer.name).all()
#     rows = [{"c": c, "balance": customer_balance(c.id),
#              "wa_text": quote(f"Namaste {c.name}, aapka {session.get('shop_name','')} me "
#                               f"Rs.{customer_balance(c.id):.0f} udhari baaki hai. Kripya jaldi chuka dein. Dhanyavaad!")}
#             for c in customers]
#     rows.sort(key=lambda r: r["balance"], reverse=True)
#     total_pending = sum(r["balance"] for r in rows if r["balance"] > 0)
#     return render_template('udhari.html', rows=rows, total_pending=total_pending)
#
#
# @app.route('/udhari/<int:customer_id>/pay', methods=['POST'])
# def udhari_pay(customer_id):
#     if not is_authenticated():
#         return redirect(url_for('login'))
#     user_id = session['user_id']
#     c = Customer.query.filter_by(id=customer_id, user_id=user_id).first()
#     if not c:
#         flash("Customer not found.", "danger")
#         return redirect(url_for('udhari'))
#     try:
#         amount = float(request.form.get('amount', '0'))
#     except ValueError:
#         amount = 0
#     method = request.form.get('method', 'cash')
#     if method not in ('cash', 'online'):
#         method = 'cash'
#     balance = customer_balance(c.id)
#     if amount <= 0:
#         flash("Enter a valid amount.", "danger")
#     elif amount > balance + 0.001:
#         flash(f"{c.name} only owes ₹{balance:.2f}.", "danger")
#     else:
#         db.session.add(UdhariPayment(user_id=user_id, customer_id=c.id, amount=amount, method=method))
#         db.session.commit()
#         flash(f"Received ₹{amount:.2f} from {c.name}. Pending: ₹{customer_balance(c.id):.2f}", "success")
#     return redirect(url_for('udhari'))
#
#
# # Site 2: Stock & Inventory Management
# @app.route('/stock', methods=['GET', 'POST'])
# def stock():
#     if not is_authenticated():
#         return redirect(url_for('login'))
#
#     user_id = session['user_id']
#
#     if request.method == 'POST':
#         category = request.form.get('category')
#         product_name = request.form.get('product_name')
#         net_weight = request.form.get('net_weight')
#         cost_price = float(request.form.get('cost_price'))
#         selling_price = float(request.form.get('selling_price'))
#         quantity = int(request.form.get('quantity'))
#
#         existing_item = Product.query.filter_by(
#             user_id=user_id, product_name=product_name, net_weight=net_weight
#         ).first()
#
#         if existing_item:
#             existing_item.quantity += quantity
#             existing_item.cost_price = cost_price
#             existing_item.selling_price = selling_price
#             flash(f"Updated {product_name} (+{quantity} units).", "info")
#         else:
#             new_item = Product(
#                 user_id=user_id, category=category, product_name=product_name,
#                 net_weight=net_weight, cost_price=cost_price,
#                 selling_price=selling_price, quantity=quantity
#             )
#             db.session.add(new_item)
#             flash(f"Added {product_name} ({net_weight}) to inventory.", "success")
#
#         db.session.commit()
#         return redirect(url_for('stock'))
#
#     products = Product.query.filter_by(user_id=user_id).order_by(Product.id.desc()).all()
#     return render_template('stock.html', products=products, catalog=PRODUCT_CATALOG)
#
#
# # Site 3: Daily Sales Analytics
# @app.route('/analytics')
# def analytics():
#     if not is_authenticated():
#         return redirect(url_for('login'))
#
#     user_id = session['user_id']
#     selected_date_str = request.args.get('date', date.today().strftime('%Y-%m-%d'))
#
#     try:
#         query_date = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
#     except ValueError:
#         query_date = date.today()
#         selected_date_str = query_date.strftime('%Y-%m-%d')
#
#     txs = Transaction.query.filter(
#         Transaction.user_id == user_id,
#         func.date(Transaction.timestamp) == query_date
#     ).all()
#
#     total_sales = sum(t.total_sales for t in txs)
#     total_profit = sum(t.profit for t in txs)
#
#     category_summary = {}
#     for t in txs:
#         cat = t.product.category
#         category_summary[cat] = category_summary.get(cat, 0.0) + t.total_sales
#
#     chart_labels = list(category_summary.keys())
#     chart_values = [round(v, 2) for v in category_summary.values()]
#
#     return render_template(
#         'analytics.html',
#         selected_date=selected_date_str,
#         total_sales=total_sales,
#         total_profit=total_profit,
#         category_summary=category_summary,
#         chart_labels=chart_labels,
#         chart_values=chart_values
#     )
#
#
# # Site 4: My Profile
# @app.route('/profile')
# def profile():
#     if not is_authenticated():
#         return redirect(url_for('login'))
#
#     user = User.query.get(session['user_id'])
#     return render_template('profile.html', user=user)
#
#
# if __name__ == '__main__':
#     with app.app_context():
#         db.create_all()
#     app.run(debug=True)



from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, timezone
from sqlalchemy import func
from io import BytesIO
from urllib.parse import quote
import re
import qrcode
from fpdf import FPDF
import logging

class _HideBillStatus(logging.Filter):
    def filter(self, record):
        return '/bill/status' not in record.getMessage()

logging.getLogger('werkzeug').addFilter(_HideBillStatus())

app = Flask(__name__)
app.secret_key = "inventro_super_secret_session_key_2026"

# Database Configuration for XAMPP (MySQL default user: root, password empty)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost:3306/inventro_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Shown on the printed bill. Not a real GST number - replace if you register for one.
FAKE_GSTIN = "27ABCDE1234F1Z5"

# >>> CHANGE THIS to your real UPI ID (the one on your PhonePe / GPay / Paytm QR) <<<
SHOP_UPI_ID = "9529309348@ibl"

PAYMENT_METHODS = ('cash', 'online', 'udhari')
PAYMENT_LABELS = {'cash': 'Cash', 'online': 'Online (UPI)', 'udhari': 'Udhari'}

# --- Predefined Category & Product Catalog ---
PRODUCT_CATALOG = {
    "Soap": ["Godrej_no1_soap", "Lifebuoy", "Dettol", "Dove", "Lux"],
    "Detergent": ["Surf_excel", "Ariel", "Tide", "Wheel", "Rin"],
    "Waffers & Namkeen": ["Bhujia_Sev", "Lays_Classic", "Kurkure", "Balaji_Wafers", "Haldiram_Aloo_Bhujia"],
    "Chocolates": ["5_Star", "DairyMilk", "KitKat", "Munch", "Perk"],
    "Instant Food": ["Maggi", "Yippee", "Top_Ramen"],
    "Biscuits": ["krackjack", "Parle_G", "Good_Day", "Monaco", "Oreo"],
    "Sweets": ["Soan_papdi", "Gulab_Jamun_Tin", "Rasgulla_Tin"],
    "Spices": ["Turmeric_Powder", "Red_Chilli_Powder", "Coriander_Powder", "Garam_Masala"],
    "Oil": ["Fortune_Sunflower_Oil", "Dhara_Mustard_Oil", "Saffola_Gold"],
    "Dal": ["Toor_Dal", "Moong_Dal", "Chana_Dal", "Urad_Dal"],
    "Icecream": ["Amul_Vanilla", "Kwality_Walls_Chocolate", "Cornetto"],
    "Facewash": ["Himalaya_Purifying_Neem", "Garnier_Men", "Clean_and_Clear"],
    "Cosmetics": ["Ponds_Cold_Cream", "Fair_and_Lovely", "Nivea_Body_Lotion"],
    "Bhakti": ["Agarbatti_Cycle_Brand", "Camphor_Pills", "Dhoop_Sticks", "Pooja_Oil"]
}


def utcnow():
    """Current UTC time as a naive datetime (same as the old datetime.utcnow(), without the deprecation warning)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# --- Database Models ---

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    mobile = db.Column(db.String(15), unique=True, nullable=False)
    shop_name = db.Column(db.String(150), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    product_name = db.Column(db.String(150), nullable=False)
    net_weight = db.Column(db.String(50), nullable=False)
    cost_price = db.Column(db.Float, nullable=False)
    selling_price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=utcnow)


class Customer(db.Model):
    """A person who has an udhari (credit) account at the shop."""
    __tablename__ = 'customers'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    mobile = db.Column(db.String(15), nullable=False)          # WhatsApp number
    created_at = db.Column(db.DateTime, default=utcnow)


class UdhariPayment(db.Model):
    """Money the customer paid back against their udhari."""
    __tablename__ = 'udhari_payments'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(15), default='cash')
    timestamp = db.Column(db.DateTime, default=utcnow)


class Transaction(db.Model):
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    selling_price = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, nullable=False)
    total_sales = db.Column(db.Float, nullable=False)
    profit = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(15), default='cash')      # NEW
    timestamp = db.Column(db.DateTime, default=utcnow)

    product = db.relationship('Product', backref='sales')


class Bill(db.Model):
    """
    One 'customer visit'. Created when the cashier presses New Bill.
    While status == 'open', the decision engine adds items to it as it
    detects+weighs products. Nothing touches stock until Generate is pressed.
    """
    __tablename__ = 'bills'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    bill_no = db.Column(db.String(40), unique=True, nullable=False)
    status = db.Column(db.String(15), default='open')   # 'open' | 'generated' | 'cancelled'
    created_at = db.Column(db.DateTime, default=utcnow)
    closed_at = db.Column(db.DateTime)
    payment_method = db.Column(db.String(15))                                  # NEW
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'))         # NEW (udhari only)
    total_amount = db.Column(db.Float, default=0)                              # NEW

    items = db.relationship('BillItem', backref='bill', cascade='all, delete-orphan',
                            order_by='BillItem.added_at')
    customer = db.relationship('Customer')


class BillItem(db.Model):
    """One product line inside a Bill. Price is captured at the moment it's added."""
    __tablename__ = 'bill_items'
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    selling_price = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, nullable=False)
    added_at = db.Column(db.DateTime, default=utcnow)

    product = db.relationship('Product')


# --- Helper ---
def is_authenticated():
    return 'user_id' in session


def bill_totals(items):
    revenue = sum(i.selling_price * i.quantity for i in items)
    profit = sum((i.selling_price - i.cost_price) * i.quantity for i in items)
    return revenue, profit


def customer_balance(customer_id):
    """Pending udhari = all generated udhari bills - all payments received."""
    billed = db.session.query(func.coalesce(func.sum(Bill.total_amount), 0.0)).filter(
        Bill.customer_id == customer_id, Bill.status == 'generated',
        Bill.payment_method == 'udhari').scalar() or 0.0
    paid = db.session.query(func.coalesce(func.sum(UdhariPayment.amount), 0.0)).filter(
        UdhariPayment.customer_id == customer_id).scalar() or 0.0
    return round(float(billed) - float(paid), 2)


def bill_to_json(bill):
    items = bill.items
    revenue, profit = bill_totals(items)
    return {
        "open": bill.status == 'open',
        "bill_id": bill.id,
        "bill_no": bill.bill_no,
        "status": bill.status,
        "created_at": bill.created_at.strftime('%I:%M %p'),
        "items": [
            {
                "item_id": i.id,
                "product_name": i.product.product_name,
                "net_weight": i.product.net_weight,
                "quantity": i.quantity,
                "selling_price": i.selling_price,
                "subtotal": i.selling_price * i.quantity,
            }
            for i in items
        ],
        "total": round(revenue, 2),
        "profit": round(profit, 2),
        "item_count": len(items),
    }


def make_bill_no(user_id):
    prefix = f"INV-{utcnow().strftime('%Y%m%d')}-"
    last = Bill.query.filter(Bill.bill_no.like(prefix + '%')) \
                     .order_by(Bill.bill_no.desc()).first()
    n = int(last.bill_no.split('-')[-1]) + 1 if last else 1
    return f"{prefix}{n:04d}"


def item_label(name, net_weight):
    """
    Product name + pack size for the customer's bill.
    ('Surf_excel', '88')   -> 'Surf excel 88g'
    ('Surf_excel', '88g')  -> 'Surf excel 88g'
    ('Pooja_Oil', '250ml') -> 'Pooja Oil 250ml'
    """
    name = str(name).replace('_', ' ').strip()
    nw = str(net_weight).strip()
    if nw and nw[-1].isdigit():      # only a number was typed -> assume grams
        nw += "g"
    return f"{name} {nw}".strip()


def generate_bill_pdf(bill, items, shop_name):
    # A5 is 148 mm wide, with 10 mm margins on each side -> 128 mm usable.
    # All column widths below add up to exactly 128 mm so nothing is cut off.
    W_ITEM, W_QTY, W_PRICE, W_AMT = 68, 15, 22, 23        # = 128
    W_TOTAL = W_ITEM + W_QTY + W_PRICE                    # = 105 (width of the "Total" label cell)

    pdf = FPDF(format='A5')
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 8, shop_name or "Store", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, f"GSTIN: {FAKE_GSTIN}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_draw_color(180, 180, 180)
    pdf.line(pdf.get_x(), pdf.get_y(), pdf.get_x() + 128, pdf.get_y())
    pdf.ln(3)

    pdf.set_font("Helvetica", "", 9)
    pdf.cell(64, 5, f"Bill No: {bill.bill_no}")
    when = (bill.closed_at or bill.created_at).strftime('%d-%m-%Y  %I:%M %p')
    pdf.cell(64, 5, f"Date: {when}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # --- table header (no Pack column: pack size is part of the item name) ---
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(W_ITEM, 7, "Item", border=1, fill=True)
    pdf.cell(W_QTY, 7, "Qty", border=1, fill=True, align="C")
    pdf.cell(W_PRICE, 7, "Price", border=1, fill=True, align="R")
    pdf.cell(W_AMT, 7, "Amount", border=1, fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

    # --- item rows ---
    pdf.set_font("Helvetica", "", 9)
    total = 0.0
    for it in items:
        subtotal = it.selling_price * it.quantity
        total += subtotal
        label = item_label(it.product.product_name, it.product.net_weight)
        pdf.cell(W_ITEM, 7, label[:38], border=1)
        pdf.cell(W_QTY, 7, str(it.quantity), border=1, align="C")
        pdf.cell(W_PRICE, 7, f"{it.selling_price:.2f}", border=1, align="R")
        pdf.cell(W_AMT, 7, f"{subtotal:.2f}", border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    # --- total row ---
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(W_TOTAL, 8, "Total", border=1, align="R")
    pdf.cell(W_AMT, 8, f"Rs.{total:.2f}", border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    # --- payment info ---
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 9)
    method_label = PAYMENT_LABELS.get(bill.payment_method, "Cash")
    pdf.cell(0, 5, f"Payment: {method_label}", new_x="LMARGIN", new_y="NEXT")
    if bill.payment_method == 'udhari' and bill.customer:
        pdf.cell(0, 5, f"Customer: {bill.customer.name} ({bill.customer.mobile})",
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(0, 5, f"Total udhari pending: Rs.{customer_balance(bill.customer_id):.2f}",
                 new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.cell(0, 5, "Thank you for shopping with us!", align="C")

    return bytes(pdf.output())


# --- Auth Routes ---

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        mobile = request.form.get('mobile', '').strip()
        email = request.form.get('email', '').strip().lower()

        if User.query.filter_by(mobile=mobile).first():
            flash("This mobile number is already registered. Please log in.", "warning")
            return redirect(url_for('login'))

        new_user = User(
            first_name=request.form.get('first_name', '').strip(),
            last_name=request.form.get('last_name', '').strip(),
            shop_name=request.form.get('shop_name', '').strip(),
            email=email,
            mobile=mobile,
            password_hash=generate_password_hash(request.form.get('password'))
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Account created! Log in with your mobile number.", "success")
        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        mobile = request.form.get('mobile', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(mobile=mobile).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['shop_name'] = user.shop_name
            session['user_name'] = f"{user.first_name} {user.last_name}"
            flash(f"Logged in as {user.first_name}.", "success")
            return redirect(url_for('home'))
        else:
            flash("Invalid Mobile Number or Password.", "danger")

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))


# --- Core Sites ---

# Site 1: Home (Live Dashboard)
@app.route('/')
def home():
    if not is_authenticated():
        return redirect(url_for('login'))

    user_id = session['user_id']
    products = Product.query.filter_by(user_id=user_id).filter(Product.quantity > 0).all()
    recent_txs = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.timestamp.desc()).limit(10).all()

    today = date.today()
    todays_txs = Transaction.query.filter(
        Transaction.user_id == user_id,
        func.date(Transaction.timestamp) == today
    ).all()

    today_revenue = sum(t.total_sales for t in todays_txs)
    today_profit = sum(t.profit for t in todays_txs)

    # how today's sales were paid
    pay_split = {'cash': 0.0, 'online': 0.0, 'udhari': 0.0}
    for t in todays_txs:
        pay_split[t.payment_method if t.payment_method in pay_split else 'cash'] += t.total_sales

    return render_template('home.html', products=products, recent_txs=recent_txs,
                           today_revenue=today_revenue, today_profit=today_profit,
                           pay_split=pay_split)


@app.route('/checkout', methods=['POST'])
def checkout():
    if not is_authenticated():
        return redirect(url_for('login'))

    user_id = session['user_id']
    product_id = int(request.form.get('product_id'))
    qty = int(request.form.get('quantity'))

    product = Product.query.filter_by(id=product_id, user_id=user_id).first()
    if not product or product.quantity < qty:
        flash("Insufficient stock for the requested quantity.", "danger")
        return redirect(url_for('home'))

    total_sales = product.selling_price * qty
    total_cost = product.cost_price * qty
    profit = total_sales - total_cost

    product.quantity -= qty
    tx = Transaction(
        user_id=user_id,
        product_id=product.id,
        quantity=qty,
        selling_price=product.selling_price,
        cost_price=product.cost_price,
        total_sales=total_sales,
        profit=profit,
        payment_method='cash'
    )
    db.session.add(tx)
    db.session.commit()

    flash(f"Billed: {qty}x {product.product_name} for ₹{total_sales:.2f}", "success")
    return redirect(url_for('home'))


# ------------------------- Live camera billing API -------------------------
# Used by the dashboard (polling) and by decision_engine.py (via FlaskInventory)

@app.route('/bill/status')
def bill_status():
    if not is_authenticated():
        return jsonify({"open": False}), 401
    bill = Bill.query.filter_by(user_id=session['user_id'], status='open').first()
    if not bill:
        return jsonify({"open": False})
    return jsonify(bill_to_json(bill))


@app.route('/bill/new', methods=['POST'])
def bill_new():
    if not is_authenticated():
        return jsonify({"error": "not logged in"}), 401
    user_id = session['user_id']

    existing = Bill.query.filter_by(user_id=user_id, status='open').first()
    if existing:
        return jsonify(bill_to_json(existing))          # already have one open - reuse it

    bill = Bill(user_id=user_id, bill_no=make_bill_no(user_id), status='open')
    db.session.add(bill)
    db.session.commit()
    return jsonify(bill_to_json(bill))


@app.route('/bill/item/<int:item_id>/remove', methods=['POST'])
def bill_remove_item(item_id):
    if not is_authenticated():
        return jsonify({"error": "not logged in"}), 401
    user_id = session['user_id']

    item = BillItem.query.join(Bill).filter(
        BillItem.id == item_id, Bill.user_id == user_id, Bill.status == 'open'
    ).first()
    if not item:
        return jsonify({"error": "item not found in an open bill"}), 404

    bill = item.bill
    db.session.delete(item)
    db.session.commit()
    return jsonify(bill_to_json(bill))


# ---------- UPI QR for the open bill (amount is read from the DB, not from the browser) ----------
@app.route('/bill/qr')
def bill_qr():
    if not is_authenticated():
        return "not logged in", 401
    bill = Bill.query.filter_by(user_id=session['user_id'], status='open').first()
    if not bill or not bill.items:
        return "no open bill", 404

    amount, _ = bill_totals(bill.items)
    shop = session.get('shop_name', 'Shop')
    upi_uri = (f"upi://pay?pa={SHOP_UPI_ID}&pn={quote(shop)}"
               f"&am={amount:.2f}&cu=INR&tn={quote(bill.bill_no)}")

    img = qrcode.make(upi_uri, box_size=8, border=2)
    buf = BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    resp = send_file(buf, mimetype='image/png')
    resp.headers['Cache-Control'] = 'no-store'
    return resp


# ---------- udhari customer search (old member) ----------
@app.route('/customers/search')
def customers_search():
    if not is_authenticated():
        return jsonify([]), 401
    q = request.args.get('q', '').strip()
    query = Customer.query.filter_by(user_id=session['user_id'])
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Customer.name.like(like), Customer.mobile.like(like)))
    rows = query.order_by(Customer.name).limit(15).all()
    return jsonify([
        {"id": c.id, "name": c.name, "mobile": c.mobile, "balance": customer_balance(c.id)}
        for c in rows
    ])


@app.route('/bill/generate', methods=['POST'])
def bill_generate():
    if not is_authenticated():
        return jsonify({"error": "not logged in"}), 401
    user_id = session['user_id']
    data = request.get_json(silent=True) or {}

    bill = Bill.query.filter_by(user_id=user_id, status='open').first()
    if not bill:
        return jsonify({"error": "no open bill"}), 404
    if not bill.items:
        return jsonify({"error": "bill is empty - add items or cancel"}), 400

    method = data.get('payment_method')
    if method not in PAYMENT_METHODS:
        return jsonify({"error": "please choose a payment method"}), 400

    # ---- udhari: find or create the customer ----
    customer = None
    if method == 'udhari':
        if data.get('customer_id'):
            customer = Customer.query.filter_by(id=data['customer_id'], user_id=user_id).first()
            if not customer:
                return jsonify({"error": "udhari customer not found"}), 404
        else:
            nc = data.get('new_customer') or {}
            name = (nc.get('name') or '').strip()
            mobile = re.sub(r'\D', '', nc.get('mobile') or '')[-10:]
            if not name or len(mobile) != 10:
                return jsonify({"error": "enter the customer's name and a 10-digit WhatsApp number"}), 400
            customer = Customer.query.filter_by(user_id=user_id, mobile=mobile).first()
            if not customer:
                customer = Customer(user_id=user_id, name=name, mobile=mobile)
                db.session.add(customer)
                db.session.flush()          # gets customer.id

    revenue, _ = bill_totals(bill.items)

    for item in bill.items:
        product = db.session.get(Product, item.product_id)
        if product:
            product.quantity = max(0, product.quantity - item.quantity)
        db.session.add(Transaction(
            user_id=user_id, product_id=item.product_id, quantity=item.quantity,
            selling_price=item.selling_price, cost_price=item.cost_price,
            total_sales=item.selling_price * item.quantity,
            profit=(item.selling_price - item.cost_price) * item.quantity,
            payment_method=method,
        ))

    bill.status = 'generated'
    bill.payment_method = method
    bill.customer_id = customer.id if customer else None
    bill.total_amount = round(revenue, 2)
    bill.closed_at = utcnow()
    db.session.commit()
    return jsonify({"bill_id": bill.id, "pdf_url": url_for('bill_pdf', bill_id=bill.id)})


@app.route('/bill/cancel', methods=['POST'])
def bill_cancel():
    if not is_authenticated():
        return jsonify({"error": "not logged in"}), 401
    user_id = session['user_id']

    bill = Bill.query.filter_by(user_id=user_id, status='open').first()
    if not bill:
        return jsonify({"error": "no open bill"}), 404

    bill.status = 'cancelled'
    bill.closed_at = utcnow()
    db.session.commit()
    return jsonify({"ok": True})


@app.route('/bill/<int:bill_id>/pdf')
def bill_pdf(bill_id):
    if not is_authenticated():
        return redirect(url_for('login'))
    bill = Bill.query.filter_by(id=bill_id, user_id=session['user_id']).first()
    if not bill or bill.status != 'generated':
        flash("That bill is not available to download.", "danger")
        return redirect(url_for('home'))

    pdf_bytes = generate_bill_pdf(bill, bill.items, session.get('shop_name', ''))
    return send_file(
        BytesIO(pdf_bytes), mimetype='application/pdf',
        as_attachment=True, download_name=f"{bill.bill_no}.pdf"
    )


# ------------------------------ Udhari ledger page ------------------------------
@app.route('/udhari', methods=['GET'])
def udhari():
    if not is_authenticated():
        return redirect(url_for('login'))
    user_id = session['user_id']
    customers = Customer.query.filter_by(user_id=user_id).order_by(Customer.name).all()
    rows = [{"c": c, "balance": customer_balance(c.id),
             "wa_text": quote(f"Namaste {c.name}, aapka {session.get('shop_name','')} me "
                              f"Rs.{customer_balance(c.id):.0f} udhari baaki hai. Kripya jaldi chuka dein. Dhanyavaad!")}
            for c in customers]
    rows.sort(key=lambda r: r["balance"], reverse=True)
    total_pending = sum(r["balance"] for r in rows if r["balance"] > 0)
    return render_template('udhari.html', rows=rows, total_pending=total_pending)


@app.route('/udhari/<int:customer_id>/pay', methods=['POST'])
def udhari_pay(customer_id):
    if not is_authenticated():
        return redirect(url_for('login'))
    user_id = session['user_id']
    c = Customer.query.filter_by(id=customer_id, user_id=user_id).first()
    if not c:
        flash("Customer not found.", "danger")
        return redirect(url_for('udhari'))
    try:
        amount = float(request.form.get('amount', '0'))
    except ValueError:
        amount = 0
    method = request.form.get('method', 'cash')
    if method not in ('cash', 'online'):
        method = 'cash'
    balance = customer_balance(c.id)
    if amount <= 0:
        flash("Enter a valid amount.", "danger")
    elif amount > balance + 0.001:
        flash(f"{c.name} only owes ₹{balance:.2f}.", "danger")
    else:
        db.session.add(UdhariPayment(user_id=user_id, customer_id=c.id, amount=amount, method=method))
        db.session.commit()
        flash(f"Received ₹{amount:.2f} from {c.name}. Pending: ₹{customer_balance(c.id):.2f}", "success")
    return redirect(url_for('udhari'))


# Site 2: Stock & Inventory Management
@app.route('/stock', methods=['GET', 'POST'])
def stock():
    if not is_authenticated():
        return redirect(url_for('login'))

    user_id = session['user_id']

    if request.method == 'POST':
        category = request.form.get('category')
        product_name = request.form.get('product_name')
        net_weight = request.form.get('net_weight')
        cost_price = float(request.form.get('cost_price'))
        selling_price = float(request.form.get('selling_price'))
        quantity = int(request.form.get('quantity'))

        existing_item = Product.query.filter_by(
            user_id=user_id, product_name=product_name, net_weight=net_weight
        ).first()

        if existing_item:
            existing_item.quantity += quantity
            existing_item.cost_price = cost_price
            existing_item.selling_price = selling_price
            flash(f"Updated {product_name} (+{quantity} units).", "info")
        else:
            new_item = Product(
                user_id=user_id, category=category, product_name=product_name,
                net_weight=net_weight, cost_price=cost_price,
                selling_price=selling_price, quantity=quantity
            )
            db.session.add(new_item)
            flash(f"Added {product_name} ({net_weight}) to inventory.", "success")

        db.session.commit()
        return redirect(url_for('stock'))

    products = Product.query.filter_by(user_id=user_id).order_by(Product.id.desc()).all()
    return render_template('stock.html', products=products, catalog=PRODUCT_CATALOG)


# Site 3: Daily Sales Analytics
@app.route('/analytics')
def analytics():
    if not is_authenticated():
        return redirect(url_for('login'))

    user_id = session['user_id']
    selected_date_str = request.args.get('date', date.today().strftime('%Y-%m-%d'))

    try:
        query_date = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
    except ValueError:
        query_date = date.today()
        selected_date_str = query_date.strftime('%Y-%m-%d')

    txs = Transaction.query.filter(
        Transaction.user_id == user_id,
        func.date(Transaction.timestamp) == query_date
    ).all()

    total_sales = sum(t.total_sales for t in txs)
    total_profit = sum(t.profit for t in txs)

    category_summary = {}
    for t in txs:
        cat = t.product.category
        category_summary[cat] = category_summary.get(cat, 0.0) + t.total_sales

    chart_labels = list(category_summary.keys())
    chart_values = [round(v, 2) for v in category_summary.values()]

    return render_template(
        'analytics.html',
        selected_date=selected_date_str,
        total_sales=total_sales,
        total_profit=total_profit,
        category_summary=category_summary,
        chart_labels=chart_labels,
        chart_values=chart_values
    )


# Site 4: My Profile
@app.route('/profile')
def profile():
    if not is_authenticated():
        return redirect(url_for('login'))

    user = db.session.get(User, session['user_id'])
    return render_template('profile.html', user=user)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)