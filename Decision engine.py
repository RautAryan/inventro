"""
INVENTRO - Decision Engine
==========================
Inputs   : ESP32-CAM  -> {"src":"cam","label":"surf_excel_soap","conf":0.93,"count":1}
           ESP32 scale-> {"src":"scale","weight_g":88.2}
           Inventory  -> your Flask/SQLAlchemy `Product` and `Transaction` tables

How it decides
--------------
1. Weight goes above PLACE_THRESHOLD_G          -> an item was placed on the scale.
2. Weight becomes stable                        -> camera votes + weight are matched with the inventory.
      * camera label picks the product family   (e.g. "Surf Excel Soap")
      * measured weight picks the pack size     (e.g. 88 g = Rs.10 pack, 190 g = Rs.20 pack)
3. Weight returns to ~0                         -> the item was taken away = SOLD.
      * Product.quantity is reduced by 1
      * a Transaction row is written (sales + profit)

Safety rule: if the engine is NOT sure (camera saw nothing, weight matches no pack
size, or two pack sizes look alike) it records NOTHING and prints a warning.

Live billing (customer-by-customer):
  The cashier presses "New Bill" on the dashboard before a customer's items are
  weighed. While NO bill is open, the scale is watched but nothing is recorded -
  placing or removing items does nothing. Once a bill is open, every identified
  item that is placed then removed is added as a LINE ITEM to that bill (stock is
  NOT reduced yet). The cashier can remove a line from the dashboard, then either
  "Generate Bill" (writes Transactions, reduces stock, makes a PDF) or
  "Cancel Bill" (discards everything). Either action closes the bill; the next
  detected item does nothing again until "New Bill" is pressed.

Run live       : python decision_engine.py
Test, no hardware / DB : python decision_engine.py --simulate
Check your inventory   : python decision_engine.py --check
Type  q  + Enter to stop.

Install once   : pip install pyserial
Place this file in the SAME folder as your Flask app (app.py).
"""

import importlib
import json
import queue
import re
import sys
import threading
import time
from collections import Counter, deque

import serial

# =============================== SETTINGS ===============================
CAM_PORT = "COM6"            # ESP32-CAM
SCALE_PORT = "COM11"          # <-- change to the port of the SCALE ESP32
BAUD = 115200

# --- your Flask project ---
APP_MODULE = "app"           # file that contains  app  and  db      (app.py -> "app")
MODELS_MODULE = "app"        # file that contains Product/Transaction (same file -> "app")
SHOP_USER_ID = 1             # users.id of the shop whose inventory is updated

# --- camera ---
MIN_CAM_CONF = 0.50          # same threshold as the ESP32-CAM sketch (what the LCD shows)
CAM_LOOKBACK_S = 2.0         # also use camera results from just before the weight appeared
MIN_VOTE_SHARE = 0.60        # the winning label needs at least 60% of camera votes

# --- scale ---
PLACE_THRESHOLD_G = 8.0      # above this  = something is on the scale
ZERO_THRESHOLD_G = 3.0       # below this  = scale is empty
STABLE_READINGS = 2          # this many readings in a row must agree...
STABLE_TOLERANCE_G = 2.0     # ...within this many grams
EMPTY_READINGS = 2           # empty for this many readings = item removed = sold

# --- matching weight to pack size ---
WEIGHT_TOLERANCE = 0.15      # allowed difference = 15% of the pack weight ...
WEIGHT_TOLERANCE_MIN_G = 8.0 # ... but never less than this many grams (light packs vary by a few g)
AMBIGUITY_RATIO = 2.0        # 2nd-best pack size must be 2x further away, otherwise "not sure"
CAM_WAIT_S = 4.0             # wait this long for the camera before printing "not identified"

# Real scale weight per product id, if it differs from the printed net weight
# (packaging adds weight). Example: {1: 95.0, 2: 201.0}
WEIGHT_OVERRIDES_G = {}

# If the camera label is spelled differently from the product name in inventory
# Example: {"soanpapdi": "Soan Papdi"}
LABEL_ALIASES = {"goderaj_no1_soap": "Godrej_no1_soap"}   # camera label typo -> real product name

VERBOSE = False              # True = print every weight reading
BILL_CHECK_INTERVAL_S = 1.0  # how often to re-check whether a bill is open (avoids hammering the DB)
# ========================================================================

stop_event = threading.Event()


def log(tag, msg):
    print(f"[{time.strftime('%H:%M:%S')}] [{tag}] {msg}", flush=True)


# ----------------------------- helpers --------------------------------
UNIT_TO_G = {
    "g": 1.0, "gm": 1.0, "gms": 1.0, "gram": 1.0, "grams": 1.0,
    "kg": 1000.0, "kgs": 1000.0,
    "ml": 1.0,                                   # assumes 1 ml ~ 1 g
    "l": 1000.0, "ltr": 1000.0, "litre": 1000.0, "liter": 1000.0,
}


def parse_net_weight(text):
    """'88g' -> 88.0 | '88' -> 88.0 | '1.5 kg' -> 1500.0 | '250ml' -> 250.0 | '6 pcs' -> None"""
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-zA-Z]*)", str(text))
    if not m:
        return None
    unit = m.group(2).lower() or "g"             # no unit typed -> assume grams
    factor = UNIT_TO_G.get(unit)
    return float(m.group(1)) * factor if factor else None


def expected_weight_g(product):
    if product["id"] in WEIGHT_OVERRIDES_G:
        return WEIGHT_OVERRIDES_G[product["id"]]
    return parse_net_weight(product["net_weight"])


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


_ALIAS_NORM = {norm(k): v for k, v in LABEL_ALIASES.items()}


def label_matches(label, product_name):
    return norm(_ALIAS_NORM.get(norm(label), label)) == norm(product_name)


# ------------------------- inventory back-ends ------------------------
class FlaskInventory:
    """Reads/writes your real Product and Transaction tables."""

    def __init__(self):
        app_mod = importlib.import_module(APP_MODULE)
        models_mod = importlib.import_module(MODELS_MODULE)
        self.app = app_mod.app
        self.db = app_mod.db
        self.Product = models_mod.Product
        self.Transaction = models_mod.Transaction
        self.User = models_mod.User
        self.Bill = models_mod.Bill
        self.BillItem = models_mod.BillItem
        self.last_error = ""

    @staticmethod
    def _to_dict(p):
        return {
            "id": p.id, "category": p.category, "product_name": p.product_name,
            "net_weight": p.net_weight, "cost_price": p.cost_price,
            "selling_price": p.selling_price, "quantity": p.quantity,
        }

    def all_products(self):
        with self.app.app_context():
            rows = self.Product.query.filter_by(user_id=SHOP_USER_ID).order_by(self.Product.id).all()
            return [self._to_dict(p) for p in rows]

    def list_users(self):
        with self.app.app_context():
            return [(u.id, u.shop_name, u.mobile) for u in self.User.query.all()]

    def products_for_label(self, label):
        """Returns a list of matching products, or None if the database can't be read."""
        try:
            return [p for p in self.all_products() if label_matches(label, p["product_name"])]
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {str(e)[:120]}"
            return None

    def get_open_bill(self):
        """Returns {'id':..,'bill_no':..} if the cashier has an open bill, else None."""
        with self.app.app_context():
            try:
                b = self.Bill.query.filter_by(user_id=SHOP_USER_ID, status='open').first()
                return {"id": b.id, "bill_no": b.bill_no} if b else None
            except Exception as e:
                self.last_error = f"{type(e).__name__}: {str(e)[:120]}"
                return None

    def add_to_bill(self, bill_id, product_id):
        """
        Adds ONE unit of product_id as a line item on the open bill.
        Does NOT touch Product.quantity and does NOT write a Transaction -
        that only happens when the cashier presses Generate Bill.
        """
        with self.app.app_context():
            try:
                bill = self.Bill.query.filter_by(id=bill_id, user_id=SHOP_USER_ID, status='open').first()
                p = self.Product.query.filter_by(id=product_id, user_id=SHOP_USER_ID).first()
                if bill is None or p is None:
                    return None
                self.db.session.add(self.BillItem(
                    bill_id=bill.id, product_id=p.id, quantity=1,
                    selling_price=p.selling_price, cost_price=p.cost_price,
                ))
                self.db.session.commit()
                line_count = self.BillItem.query.filter_by(bill_id=bill.id).count()
                return {
                    "product_name": p.product_name, "net_weight": p.net_weight,
                    "selling_price": p.selling_price, "bill_no": bill.bill_no,
                    "line_count": line_count,
                }
            except Exception as e:
                self.db.session.rollback()
                log("ERROR", f"Database write failed: {e}")
                return None


class MockInventory:
    """In-memory sample data, used only for --simulate."""

    def __init__(self):
        self.products = [
            dict(id=1, category="Soap", product_name="Surf Excel Soap", net_weight="88g",
                 cost_price=8.5, selling_price=10.0, quantity=20),
            dict(id=2, category="Soap", product_name="Surf Excel Soap", net_weight="190g",
                 cost_price=17.5, selling_price=20.0, quantity=15),
            dict(id=3, category="Sweets", product_name="Soan Papdi", net_weight="250g",
                 cost_price=60.0, selling_price=80.0, quantity=10),
            dict(id=4, category="Soap", product_name="Godrej_no1_soap", net_weight="43",
                 cost_price=6.5, selling_price=10.0, quantity=60),
            dict(id=5, category="Chocolates", product_name="5_Star", net_weight="10",
                 cost_price=3.5, selling_price=5.0, quantity=60),
        ]
        self.bill_open = True          # --simulate keeps a bill open throughout, for simplicity
        self.bill_lines = []

    def products_for_label(self, label):
        return [dict(p) for p in self.products if label_matches(label, p["product_name"])]

    def get_open_bill(self):
        return {"id": 1, "bill_no": "SIM-0001"} if self.bill_open else None

    def add_to_bill(self, bill_id, product_id):
        for p in self.products:
            if p["id"] == product_id:
                self.bill_lines.append(p["product_name"])
                return {"product_name": p["product_name"], "net_weight": p["net_weight"],
                        "selling_price": p["selling_price"], "bill_no": "SIM-0001",
                        "line_count": len(self.bill_lines)}
        return None


# ----------------------------- the engine -----------------------------
class DecisionEngine:
    EMPTY, SETTLING, HOLDING = "EMPTY", "SETTLING", "HOLDING"

    def __init__(self, inventory):
        self.inv = inventory
        self.cam_history = deque(maxlen=300)     # (time, label, conf) - confident detections only
        self.raw_cam = deque(maxlen=300)         # every camera reading, for diagnostics
        self.active_bill = None                  # {'id':..,'bill_no':..} while a bill is open
        self._bill_checked_at = 0.0
        self._reset()

    def _reset(self):
        self.state = self.EMPTY
        self.readings = []
        self.placed_at = None
        self.stable_weight = None
        self.decision = None
        self.empty_count = 0
        self.fail_announced = False
        self.cam_history.clear()
        self.raw_cam.clear()

    def _refresh_bill(self, t):
        """Re-checks whether a bill is open, at most once every BILL_CHECK_INTERVAL_S."""
        if t - self._bill_checked_at >= BILL_CHECK_INTERVAL_S:
            self._bill_checked_at = t
            bill = self.inv.get_open_bill()
            if bill and not self.active_bill:
                log("BILL", f"Bill {bill['bill_no']} is open - now watching the scale.")
            elif not bill and self.active_bill:
                log("BILL", f"Bill {self.active_bill['bill_no']} is no longer open - back to idle.")
                self._reset()
            self.active_bill = bill
        return self.active_bill

    # ---- inputs ----
    def on_cam(self, t, label, conf):
        self.raw_cam.append((t, label, conf))
        if label.lower() == "none" or conf < MIN_CAM_CONF:
            return
        self.cam_history.append((t, label, conf))

    def on_weight(self, t, w):
        if VERBOSE:
            log("SCALE", f"{w:.1f} g")

        if self.state == self.EMPTY:
            if w >= PLACE_THRESHOLD_G:
                if not self._refresh_bill(t):
                    return                         # no bill open -> ignore completely
                self.state = self.SETTLING
                self.placed_at = t
                self.readings = [w]
                log("PLACED", f"Item on scale ({w:.1f} g). Waiting for the weight to settle...")

        elif self.state == self.SETTLING:
            if w < ZERO_THRESHOLD_G:
                log("INFO", "Item removed before the weight settled - ignored.")
                self._reset()
                return
            self.readings.append(w)
            recent = self.readings[-STABLE_READINGS:]
            if len(recent) >= STABLE_READINGS and max(recent) - min(recent) <= STABLE_TOLERANCE_G:
                self.stable_weight = sum(recent) / len(recent)
                self.state = self.HOLDING
                self.empty_count = 0
                self.fail_announced = False
                self._try_decide(t)

        elif self.state == self.HOLDING:
            if w < ZERO_THRESHOLD_G:
                self.empty_count += 1
                if self.empty_count >= EMPTY_READINGS:
                    self._finish_sale()
                return
            self.empty_count = 0

            # Weight went UP a lot -> another item was added, start again (safe: one item at a time)
            if w > self.stable_weight * 1.10 + STABLE_TOLERANCE_G:
                log("WARN", f"Weight increased to {w:.1f} g - another item added? Re-checking. "
                            "Place ONE item at a time.")
                self.state = self.SETTLING
                self.placed_at = t
                self.readings = [w]
                self.decision = None
                self.fail_announced = False
                return

            # Not identified yet (camera may be slow) -> keep trying while the item is on the scale
            if not self.decision or not self.decision["ok"]:
                self._try_decide(t)

    # ---- decision ----
    @staticmethod
    def _fail(reason):
        return {"ok": False, "reason": reason}

    def _try_decide(self, t):
        """Decide now. A failure is only printed after CAM_WAIT_S, because the camera is slower than the scale."""
        d = self._decide(self.stable_weight)
        self.decision = d
        if d["ok"]:
            self._announce(d)
        elif not self.fail_announced and (t - self.placed_at) >= CAM_WAIT_S:
            self._announce(d)
            self.fail_announced = True

    def _cam_summary(self):
        since = self.placed_at - CAM_LOOKBACK_S
        raw = [(l, c) for (ts, l, c) in self.raw_cam if ts >= since]
        if not raw:
            return "no camera data received - is the ESP32-CAM connected?"
        nones = sum(1 for l, _ in raw if l.lower() == "none")
        best = {}
        for l, c in raw:
            if l.lower() != "none":
                best[l] = max(best.get(l, 0.0), c)
        parts = [f"'none' x{nones}"] if nones else []
        parts += [f"'{l}' best {c:.0%} (below {MIN_CAM_CONF:.0%})" for l, c in best.items()]
        return "camera reported: " + ", ".join(parts)

    def _decide(self, weight):
        since = self.placed_at - CAM_LOOKBACK_S
        votes = [(l, c) for (ts, l, c) in self.cam_history if ts >= since]
        if not votes:
            return self._fail(f"camera has not recognised any product ({self._cam_summary()})")

        counts = Counter(l for l, _ in votes)
        label, n = counts.most_common(1)[0]
        if n / len(votes) < MIN_VOTE_SHARE:
            return self._fail(f"camera is undecided between {dict(counts)}")
        avg_conf = sum(c for l, c in votes if l == label) / n

        products = self.inv.products_for_label(label)
        if products is None:
            return self._fail(f"database not reachable ({self.inv.last_error}) - is XAMPP MySQL running?")
        if not products:
            return self._fail(f"'{label}' is not in the inventory (check name / LABEL_ALIASES)")

        scored = []
        for p in products:
            exp = expected_weight_g(p)
            if exp:
                scored.append((abs(weight - exp), exp, p))
        if not scored:
            return self._fail(f"no readable net weight for '{label}' in the inventory")
        scored.sort(key=lambda x: x[0])

        diff, exp, best = scored[0]
        allowed = max(WEIGHT_TOLERANCE * exp, WEIGHT_TOLERANCE_MIN_G)
        if diff > allowed:
            sizes = ", ".join(f"{p['net_weight']} (~{e:.0f} g)" for _, e, p in scored)
            return self._fail(f"camera says '{label}', but {weight:.0f} g matches no pack size "
                              f"[{sizes}] (allowed +/-{allowed:.0f} g)")

        if len(scored) > 1:
            diff2, exp2, second = scored[1]
            allowed2 = max(WEIGHT_TOLERANCE * exp2, WEIGHT_TOLERANCE_MIN_G)
            if diff2 <= allowed2 and diff2 < AMBIGUITY_RATIO * diff:
                return self._fail(f"ambiguous: {best['net_weight']} vs {second['net_weight']} "
                                  f"both fit {weight:.0f} g")

        return {"ok": True, "product": best, "label": label, "cam_conf": avg_conf,
                "weight": weight, "expected": exp}

    def _announce(self, d):
        if d["ok"]:
            p = d["product"]
            log("DECISION",
                f"{p['product_name']} {p['net_weight']} (Rs.{p['selling_price']:.0f}) | "
                f"camera '{d['label']}' {d['cam_conf']:.0%} | "
                f"weight {d['weight']:.0f} g vs expected {d['expected']:.0f} g "
                f"-> will be sold when removed")
        else:
            log("WARN", f"Not identified: {d['reason']}")

    def _finish_sale(self):
        d = self.decision
        if d and d["ok"]:
            if not self.active_bill:
                log("WARN", "Bill closed while the item was on the scale - nothing added.")
            else:
                r = self.inv.add_to_bill(self.active_bill["id"], d["product"]["id"])
                if r:
                    log("ADDED", f"{r['product_name']} {r['net_weight']} (Rs.{r['selling_price']:.2f}) "
                                f"-> Bill {r['bill_no']} now has {r['line_count']} item(s)")
                else:
                    log("ERROR", "Could not add the item to the bill.")
        else:
            reason = d["reason"] if d else "never settled"
            log("WARN", f"Item removed but was never identified ({reason}) - nothing added.")
        self._reset()


# ------------------------------ live mode -----------------------------
def wait_for_q():
    while not stop_event.is_set():
        try:
            text = input()
        except EOFError:
            return
        if text.strip().lower() == "q":
            stop_event.set()


def serial_reader(port, q):
    try:
        ser = serial.Serial()
        ser.port = port
        ser.baudrate = BAUD
        ser.timeout = 1
        ser.dtr = False          # keeps the ESP32 from being held in reset
        ser.rts = False
        with ser:
            log("SERIAL", f"{port} connected")
            time.sleep(3)
            ser.reset_input_buffer()
            while not stop_event.is_set():
                raw = ser.readline().decode("utf-8", errors="ignore").strip()
                if not raw.startswith("{"):
                    continue
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                q.put((time.time(), data))
    except serial.SerialException as e:
        log("ERROR", f"{port}: {e}  (check port name; close Arduino Serial Monitor)")
        stop_event.set()


def run_live():
    engine = DecisionEngine(FlaskInventory())
    q = queue.Queue()
    for port in (CAM_PORT, SCALE_PORT):
        threading.Thread(target=serial_reader, args=(port, q), daemon=True).start()
    threading.Thread(target=wait_for_q, daemon=True).start()

    log("READY", "Decision engine running. Type q + Enter to stop.")
    while not stop_event.is_set():
        try:
            t, data = q.get(timeout=0.5)
        except queue.Empty:
            continue
        src = data.get("src")
        try:
            if src == "cam":
                engine.on_cam(t, str(data.get("label", "none")), float(data.get("conf", 0)))
            elif src == "scale":
                engine.on_weight(t, float(data.get("weight_g", 0)))
        except Exception as e:
            log("ERROR", f"{type(e).__name__}: {e}")
    log("STOP", "Stopped.")


# ---------------------------- simulation mode -------------------------
def simulate():
    """Feeds fake camera + scale data so you can test the logic without hardware."""
    inv = MockInventory()
    engine = DecisionEngine(inv)
    clock = [1000.0]

    def run(title, label, weights, conf=0.95, cam_delay=0):
        print(f"\n--- {title} ---")
        step = 0
        for w in weights:
            step += 1
            seen = w >= 8 and step > cam_delay       # cam_delay = camera is slow to react
            for _ in range(3):                       # camera sends several results per second
                clock[0] += 0.3
                engine.on_cam(clock[0], label if seen else "none", conf if seen else 0.0)
            clock[0] += 0.1
            engine.on_weight(clock[0], w)

    run("Rs.10 soap (88 g)", "surf_excel_soap", [0, 0, 30, 88.2, 88.1, 88.3, 40, 0, 0])
    run("Rs.20 soap (190 g)", "surf_excel_soap", [0, 0, 190.4, 190.1, 190.3, 0, 0])
    run("Soap with a weight that fits nothing (140 g)", "surf_excel_soap", [0, 140, 140.2, 140.1, 0, 0])
    run("Camera sees nothing, item stays on scale", "none", [0, 88, 88.1, 88.0, 88.1, 88.0, 88.1, 0, 0])
    run("Soan Papdi (250 g)", "soanpapdi", [0, 251, 250.6, 250.8, 0, 0])
    run("Light chocolate, weight 6 g off (16 g vs 10 g)", "5_star", [0, 16, 16.2, 16.1, 0, 0])
    run("Camera label typo 'goderaj_no1_soap' (alias)", "goderaj_no1_soap", [0, 45, 45.3, 45.1, 0, 0])
    run("Slow camera (reacts 3 s late)", "godrej_no1_soap", [0, 44, 44.3, 44.1, 44.2, 44.2, 0, 0], cam_delay=3)

    print("\n--- No bill open: item placed and removed must be IGNORED ---")
    inv.bill_open = False
    run("Idle scale activity (no customer, no New Bill pressed)", "surf_excel_soap",
        [0, 88, 88.2, 88.1, 0, 0])
    inv.bill_open = True

    print(f"\nBill lines added during simulation: {inv.bill_lines}")
    print("(stock quantities are unchanged - they only change when 'Generate Bill' is pressed,"
          " which is a Flask action, not part of the engine itself)")


def check_inventory():
    """Shows what the engine can see in your database (no hardware needed)."""
    inv = FlaskInventory()
    try:
        print("Users in the database (use the id for SHOP_USER_ID):")
        for uid, shop, mobile in inv.list_users():
            print(f"  id={uid}   shop={shop}   mobile={mobile}")
        rows = inv.all_products()
    except Exception as e:
        print(f"\nCould not read the database: {type(e).__name__}: {e}")
        print("Is XAMPP MySQL running, and is pymysql installed?  (pip install pymysql)")
        return
    print(f"\nProducts for SHOP_USER_ID = {SHOP_USER_ID}:")
    if not rows:
        print("  (none - wrong SHOP_USER_ID, or no stock added yet)")
        return
    print(f"  {'id':<5}{'product_name':<26}{'net_weight':<12}{'grams':<9}{'stock':<7}camera label")
    for p in rows:
        g = expected_weight_g(p)
        g_txt = f"{g:.0f}" if g else "??"
        flag = "" if g else "   <-- cannot read weight, will be skipped"
        print(f"  {p['id']:<5}{p['product_name']:<26}{str(p['net_weight']):<12}{g_txt:<9}{p['quantity']:<7}"
              f"{norm(p['product_name'])}{flag}")
    print("\n(camera label matches ignoring capitals, spaces and underscores)")


if __name__ == "__main__":
    if "--simulate" in sys.argv:
        simulate()
    elif "--check" in sys.argv:
        check_inventory()
    else:
        try:
            run_live()
        except KeyboardInterrupt:
            print("\nStopped.")