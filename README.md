<div align="center">

# INVENTRO
### The Next Generation of Smart Retail

**Recognize. Weigh. Bill. Analyze. Ask.**

> *Transforming traditional retail into intelligent retail, one checkout at a time.*

<img src="docs/screenshots/hardware.jpeg" alt="Inventro hardware prototype" width="50%">

<sub>The Inventro checkout station: ESP32-CAM, load-cell scale and live LCD feedback.</sub>

</div>

---

Inventro is an AI-powered Smart Inventory & Billing System for kirana and traditional retail stores. A camera recognizes the product, a smart scale weighs it, a decision engine builds the bill, and **Inventro AI, a Gemini-powered assistant, lets the shopkeeper simply ask questions about their business and get answers as text or charts.**

---

## Table of Contents

- [Inventro AI: the Intelligent Business Assistant](#-inventro-ai--the-intelligent-business-assistant)
- [Smart Checkout System](#smart-checkout-system)
- [Screenshots](#screenshots)
- [Hardware](#hardware)
- [System Architecture](#system-architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [API Reference](#api-reference)
- [Vision and Roadmap](#our-vision)

---

## 🤖 Inventro AI: the Intelligent Business Assistant

> **Ask your shop a question. Get an answer, not a spreadsheet.**

Most kirana owners do not have time to dig through dashboards and reports. **Inventro AI** is an integrated chatbot, available on every page through a floating chat button, that understands everyday questions and answers them using the shop's **real transaction data**.

Powered by the **Google Gemini API** (Google Gen AI Python SDK) and connected to the **MySQL** database through Python business tools, Inventro AI never guesses numbers. When a question needs data, Gemini calls a registered tool, the tool queries the database, and Gemini explains the result in plain language.

<table>
<tr>
<td width="50%" align="center">
  <img src="docs/screenshots/ai-chart.png" alt="Inventro AI chart response"><br>
  <sub><b>Graphical answer:</b> "Show me a chart of monthly sales"</sub>
</td>
<td width="50%" align="center">
  <img src="docs/screenshots/ai-margin.png" alt="Inventro AI descriptive response"><br>
  <sub><b>Descriptive answer:</b> "Which is the highest margin product?"</sub>
</td>
</tr>
</table>

### What can you ask?

| Ask this | Inventro AI does this |
|---|---|
| *"How are my sales so far?"* | Returns total recorded sales, transaction profit and units sold |
| *"Which are my best-selling products?"* | Ranks the top 5 products from actual sales |
| *"What is running low on stock?"* | Lists products with 5 or fewer units left |
| *"How did I do today?"* | Today's sales, profit, units sold and transaction count |
| *"How is this month going?"* | Current month's sales, profit, units and transactions |
| *"What is my stock worth?"* | Inventory cost value, potential sales value and total units |
| *"Compare my monthly sales"* | Month-by-month comparison with the best month highlighted |
| *"Show me a chart / graph / trend"* | Renders an interactive bar or line chart right inside the chat |

### How Inventro AI works (flowchart)

```mermaid
flowchart TD
    A(["Shopkeeper types a question in the chat widget"]) --> B["POST /api/chat"]
    B --> C{"Logged in?"}
    C -- No --> C1["401: Please log in to use Inventro AI"]
    C -- Yes --> D{"Message valid?<br/>(not empty, max 1000 chars)"}
    D -- No --> D1["400: Validation error"]
    D -- Yes --> E["Scope everything to the<br/>logged-in shop's user_id"]
    E --> F{"Chart requested?<br/>(chart, graph, plot, trend, visualize)"}

    F -- Yes --> G["get_monthly_sales_comparison(user_id)"]
    G --> H{"Any monthly data?"}
    H -- No --> H1["Reply: no data available to chart"]
    H -- Yes --> I["Build chart JSON<br/>bar chart, or line chart for 'trend'<br/>Revenue vs Transaction Profit"]
    I --> Z

    F -- No --> J["Create Gemini chat session<br/>system instruction + 7 business tools<br/>temperature 0.2"]
    J --> K["Gemini reads the question"]
    K --> L{"Needs shop data?"}
    L -- Yes --> M["Gemini calls a business tool<br/>(business_tools.py)"]
    M --> N[("MySQL via SQLAlchemy")]
    N --> O["Structured result returned to Gemini"]
    O --> P["Gemini writes a concise,<br/>natural-language answer"]
    L -- No --> P
    P --> Z["Flask returns JSON<br/>{ answer, chart? }"]

    Z --> UI(["Chat widget shows the text and/or the chart"])
    J -. "any failure" .-> X["503: Inventro AI temporarily unavailable"]
```

### Step by step

1. **Ask:** the shopkeeper types a question in the Inventro AI chat widget.
2. **Authenticate:** Flask checks the session. Only a logged-in shop owner can use the assistant, and every query is scoped to **that shop's own data**.
3. **Validate:** empty messages and messages over 1000 characters are rejected.
4. **Route:** if the message asks for a chart, graph, plot, trend or visualization, the backend builds a chart directly from the monthly sales records. Otherwise the question goes to Gemini.
5. **Reason:** Gemini receives the question along with the Inventro AI system instructions and **7 registered business tools**, then decides whether shop data is needed.
6. **Retrieve:** if it is, Gemini calls the matching Python tool in `business_tools.py`, which queries MySQL through SQLAlchemy.
7. **Respond:** Gemini turns the tool output into a concise, practical answer. Flask returns it as JSON, and the frontend renders the text or draws the chart.

### Built to be trustworthy

- **No invented numbers.** The model is instructed to use tools for any shop data and to say so clearly when data is unavailable.
- **Ranking is preserved.** The exact order returned by the tools is kept in the answer.
- **Honest about profit.** Revenue and *transaction profit* are kept distinct. Transaction profit is not net profit, because shop overhead such as rent and salaries is not included.
- **Low temperature (0.2)** keeps answers consistent and factual.
- **Per-shop isolation.** Tools are bound to the authenticated `user_id`; one shop can never see another's data.
- **Graceful failure.** Errors are logged on the server and the user sees a friendly message.

### The 7 business tools

| Tool function (`business_tools.py`) | Returns |
|---|---|
| `get_sales_summary` | Total sales, transaction profit, units sold |
| `get_top_products` | Five best-selling products |
| `get_low_stock` | Products with 5 or fewer units remaining |
| `get_daily_sales` | Today's sales, profit, units, transactions |
| `get_monthly_sales` | Current month's sales, profit, units, transactions |
| `get_inventory_value` | Stock cost value, potential sales value, total units |
| `get_monthly_sales_comparison` | Historical month-by-month comparison and best month |

### Technical implementation

| Component | Technology |
|---|---|
| AI Model | Google Gemini |
| AI Integration | Google Gen AI Python SDK (`google-genai`), configured in `ai_service.py` |
| Tool calling | Python functions registered as Gemini tools |
| Backend | Python and Flask (`/api/chat`) |
| Database | MySQL |
| ORM | SQLAlchemy |
| Business logic | Custom functions in `business_tools.py` |
| Charts | Chart-ready JSON (type, labels, datasets) rendered by the frontend |

---

## Smart Checkout System

Inventro AI is powered by the data that the smart checkout creates, so every sale is captured automatically.

### Features

<table>
<tr>
<td width="50%">

**AI Product Recognition**
Recognizes products through camera input using computer vision.

</td>
<td width="50%">

**Smart Weighing**
A load-cell scale captures real-time weight to confirm the item.

</td>
</tr>
<tr>
<td width="50%">

**Intelligent Decision Engine**
Combines detection and weight to decide when an item is ready to be billed.

</td>
<td width="50%">

**Live Smart Billing**
Items are added to an open bill automatically; stock is only deducted when the bill is generated.

</td>
</tr>
<tr>
<td width="50%">

**Dynamic UPI QR Payments**
A QR code is generated from the open bill's amount, read from the database and not from the browser.

</td>
<td width="50%">

**PDF Bills**
Printable A5 bills with item list, totals, payment method and customer details.

</td>
</tr>
<tr>
<td width="50%">

**Inventory Management**
Stock, cost price, selling price and automatic deduction after every bill.

</td>
<td width="50%">

**Udhari / Khata**
Credit ledger with pending balances, payment receiving and WhatsApp reminders.

</td>
</tr>
<tr>
<td colspan="2">

**Sales Analytics**
Daily revenue, net margin, category contribution and revenue-share breakdown for any date.

</td>
</tr>
</table>

### Checkout workflow

```mermaid
flowchart TD
    A["Customer places product on the scale"] --> B["ESP32-CAM captures the product"]
    A --> C["Load cell + HX711 measures weight"]
    B --> D["Product recognition"]
    C --> E["Weight processing"]
    D --> F["Decision Engine"]
    E --> F
    F --> G["Item added to the OPEN bill<br/>(stock not touched yet)"]
    G --> H{"More items?"}
    H -- Yes --> A
    H -- No --> I["Cashier presses Generate Bill"]
    I --> J{"Payment method"}
    J -- Cash --> K["Cash"]
    J -- Online --> L["UPI QR code"]
    J -- Udhari --> M["Select or add customer"]
    K --> N["Stock validated and deducted<br/>Transactions recorded"]
    L --> N
    M --> N
    N --> O["PDF bill generated"]
    N --> P["Inventory updated"]
    N --> Q["Analytics updated"]
    N --> R(["Data available to Inventro AI"])
```

1. **Detect:** the camera identifies the product placed on the scale.
2. **Weigh:** the scale confirms the weight and reports when the item is removed.
3. **Bill:** the decision engine adds the item to the customer's open bill.
4. **Pay:** the cashier chooses Cash, Online (UPI QR) or Udhari.
5. **Record:** on Generate, stock is validated and deducted, and one transaction per item is stored with its cost, price and profit.
6. **Analyze:** dashboards update instantly, and Inventro AI can answer questions about the new data.

---

## Screenshots

### Live dashboard
Today's gross sales (Cash / Online / Udhari), net profit, live camera billing and a real-time transaction feed.

<p align="center"><img src="docs/screenshots/dashboard.png" alt="Inventro live dashboard" width="90%"></p>

### Udhari Khata
Track credit customers, receive payments by Cash or Online, and send WhatsApp reminders in one click.

<p align="center"><img src="docs/screenshots/udhari.png" alt="Udhari Khata" width="90%"></p>

### Daily sales analytics
Pick any date to see gross revenue, net margin, category contribution and revenue share.

<p align="center"><img src="docs/screenshots/analytics.png" alt="Daily sales analytics" width="90%"></p>

---

## Hardware

| Component | Role |
|---|---|
| ESP32-CAM | Captures images of the product on the scale |
| Load cell + HX711 | Measures item weight in real time |
| 16x2 I2C LCD (left) | Shows detected object, confidence and count (e.g. `Obj: godrej_no1_`, `Acc: 99%`, `Cnt: 1`) |
| 16x2 I2C LCD (right) | Shows the Inventro splash and live weight (e.g. `Wt: 0.0 g`) |
| Push button | Manual control input on the station |
| Laptop / PC | Runs the Flask backend and web dashboard |

---

## System Architecture

```mermaid
flowchart TD
    CAM["ESP32-CAM"] --> REC["Product Recognition<br/>Cam reciver.py"]
    SCALE["Load Cell + HX711"] --> SR["Scale receiver.py"]
    REC --> DE["Decision engine.py"]
    SR --> DE
    DE --> FLASK["Flask Backend (app.py)"]

    FLASK --> BILL["Billing + UPI QR + PDF"]
    FLASK --> INV["Inventory"]
    FLASK --> AN["Analytics"]
    FLASK --> KH["Udhari / Khata"]
    FLASK --> AIAPI["/api/chat"]

    AIAPI --> GEM["Google Gemini<br/>ai_service.py"]
    GEM <--> TOOLS["business_tools.py<br/>7 business tools"]
    TOOLS --> DB

    BILL --> DB[("MySQL<br/>SQLAlchemy")]
    INV --> DB
    AN --> DB
    KH --> DB

    FLASK --> WEB["Web Dashboard<br/>HTML, CSS, JS + Inventro AI chat"]
```

---

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming and processing |
| Flask | Backend web framework |
| SQLAlchemy / Flask-SQLAlchemy | Database ORM |
| MySQL (PyMySQL) | Persistent storage, with optional SSL for cloud databases |
| **Google Gemini + Google Gen AI SDK** | **Inventro AI assistant with tool calling** |
| Computer Vision | Product recognition |
| ESP32-CAM, HX711 + Load Cell | Image capture and real-time weight |
| qrcode | Dynamic UPI QR generation |
| fpdf2 | PDF bill generation |
| python-dotenv | Environment configuration |
| HTML5, CSS3, JavaScript, Jinja2 | Frontend and templating |
| UPI, WhatsApp | Payments and Udhari reminders |

---

## Project Structure

```text
inventro/
│
├── app.py                  # Flask app: models, routes, billing, Udhari, analytics, /api/chat
├── ai_service.py           # Gemini client and model configuration
├── business_tools.py       # Business functions called by Inventro AI
├── init_db.py              # Database initialisation
│
├── Cam reciver.py          # Camera communication & product recognition
├── Scale receiver.py       # Weighing scale communication
├── Decision engine.py      # Combines detection + weight, adds items to the bill
│
├── check_available_model.py  # Utility: list available Gemini models
├── checking.py               # Utility / test script
│
├── templates/
│   ├── base.html
│   ├── home.html           # Live dashboard + billing + Inventro AI chat
│   ├── login.html
│   ├── signup.html
│   ├── stock.html
│   ├── analytics.html
│   ├── udhari.html
│   └── profile.html
│
├── static/
├── docs/screenshots/       # Images used in this README
│
├── requirements.txt
├── .env                    # Secrets (never commit)
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- MySQL Server (XAMPP works for local development)
- A **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/)
- ESP32-CAM and scale hardware (optional; the web app runs without it)

### 1. Clone

```bash
git clone https://github.com/YOUR-USERNAME/Inventro.git
cd Inventro
```

### 2. Virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
SECRET_KEY=your_long_random_secret
DATABASE_URL=mysql+pymysql://root:@localhost:3306/inventro_db
UPI_ID=yourshop@upi
GEMINI_API_KEY=your_gemini_api_key
# DB_SSL_CA=path/to/ca.pem      # only for SSL cloud databases
```

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask session secret (**required**; the app will not start without it) |
| `DATABASE_URL` | SQLAlchemy URL; defaults to local XAMPP MySQL `inventro_db` |
| `UPI_ID` | Shop UPI ID used in dynamic payment QR codes |
| `GEMINI_API_KEY` | Powers Inventro AI (read in `ai_service.py`) |
| `DB_SSL_CA` | Optional CA certificate for cloud MySQL |

> ⚠️ Never commit `.env` or API keys. Make sure `.env` is in `.gitignore`.

### 5. Create the database and run

Create an empty MySQL database named `inventro_db`, then:

```bash
python app.py
```

Tables are created automatically on first run. Open the Flask address in your browser, sign up, add stock, and click the chat button to talk to **Inventro AI**.

---

## API Reference

| Route | Method | Description |
|---|---|---|
| `/api/chat` | POST | **Inventro AI.** Body: `{ "message": "..." }`. Returns `{ "answer": "...", "chart": {...}? }` |
| `/bill/status` | GET | Current open bill (polled by the dashboard) |
| `/bill/new` | POST | Open a new bill |
| `/bill/item/<id>/remove` | POST | Remove an item from the open bill |
| `/bill/qr` | GET | UPI QR for the open bill |
| `/bill/generate` | POST | Finalise bill, deduct stock, record transactions |
| `/bill/cancel` | POST | Cancel the open bill |
| `/bill/<id>/pdf` | GET | Download the bill as PDF |
| `/customers/search` | GET | Search Udhari customers |
| `/udhari` | GET | Udhari ledger |
| `/udhari/<id>/pay` | POST | Record an Udhari payment |
| `/stock` | GET, POST | Inventory management |
| `/analytics` | GET | Daily sales analytics |

---

## Our Vision

We envision a future where every local retailer, from a neighbourhood kirana shop to a growing retail business, has access to intelligent technology without complicated infrastructure or expensive enterprise software.

**Technology should empower local businesses, not replace the people behind them.**

## Future Roadmap

- [x] Camera + scale based automatic billing
- [x] Inventro AI assistant with Gemini tool calling and chart responses
- [x] Udhari Khata with WhatsApp reminders and PDF bills
- [ ] Dedicated profit-margin tool for Inventro AI (margin % per product)
- [ ] Voice questions in Hindi / Marathi for Inventro AI
- [ ] Proactive AI alerts (low stock, slow-moving items, overdue Udhari)
- [ ] AI-powered demand forecasting and discount suggestions
- [ ] Improved recognition accuracy and multi-product checkout
- [ ] Product expiry tracking
- [ ] WhatsApp-based daily sales reports
- [ ] Retailer-friendly mobile dashboard
- [ ] Cloud sync and multi-store management

---

<div align="center">

# INVENTRO

### Smart Retail. Smarter Decisions. Simplified Business.

**Built for the shops that power everyday India.**

</div>
<img width="1932" height="2576" alt="hardware" src="https://github.com/user-attachments/assets/fb877a98-734a-4c36-beb4-bb8d3f10d21b" />
<img width="618" height="642" alt="ai-chart" src="https://github.com/user-attachments/assets/b3c83716-5a7a-478f-9494-08f177cabac8" />
<img width="1262" height="702" alt="dashboard" src="https://github.com/user-attachments/assets/df21162b-d9f2-4404-a6a0-18018f2fb9ec" />
<img width="610" height="633" alt="ai-margin" src="https://github.com/user-attachments/assets/b7d4bef7-7ca5-4027-bd40-6140e1a07243" />
<img width="1217" height="542" alt="udhari" src="https://github.com/user-attachments/assets/3900f3ad-c663-4f4d-85b9-e8274c374cd4" />
<img width="1191" height="626" alt="analytics" src="https://github.com/user-attachments/assets/8a8fa149-2e02-497b-b0ca-f4f6744b7894" />
