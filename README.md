# INVENTRO
### The Next Generation of Smart Retail

> **Transforming traditional retail into intelligent retail — one checkout at a time.**

Inventro is an AI-powered Smart Inventory & Billing System designed to modernize the operations of traditional retail and kirana stores. By integrating **computer vision, smart weighing technology, automated billing, inventory management, and digital payments**, Inventro simplifies the checkout experience while helping retailers make smarter business decisions.

Instead of manually entering every product into a billing system, Inventro combines visual recognition and weight data to make retail transactions faster, smarter, and more efficient.

---

<div align="center">

### Recognize. Weigh. Bill. Analyze.

**Making every kirana store smarter.**

</div>

---

## What is Inventro?

Traditional retail stores often rely on manual billing, handwritten inventory records, and time-consuming stock management. These processes can lead to billing errors, inaccurate stock records, and limited visibility into daily business performance.

**Inventro bridges the gap between traditional retail and intelligent automation.**

It introduces a smart checkout ecosystem where a camera identifies products, a weighing scale captures weight, an intelligent decision engine processes the transaction, and the system automatically calculates the bill and updates inventory.

---

## Features

<table>
<tr>
<td width="50%">

### AI Product Recognition
Automatically recognizes products through camera input using computer vision, reducing the need for manual product selection.

</td>
<td width="50%">

### Smart Weighing System
Integrates with a digital weighing scale to capture real-time product weight and calculate weight-based pricing.

</td>
</tr>

<tr>
<td width="50%">

### Intelligent Decision Engine
Combines visual detection and weight measurements to process transactions and determine when an item is ready to be billed.

</td>
<td width="50%">

### Smart Billing
Automatically calculates product prices, quantities, weights, and cart totals to generate a dynamic checkout bill.

</td>
</tr>

<tr>
<td width="50%">

### Dynamic UPI Payments
Generates UPI payment QR codes based on the current bill amount, making digital checkout convenient.

</td>
<td width="50%">

### Inventory Management
Tracks available stock, product details, stock updates, and sales-based inventory deductions.

</td>
</tr>

<tr>
<td width="50%">

### Khata / Udhari Management
Maintains customer credit transactions and outstanding balances for stores supporting traditional credit-based purchases.

</td>
<td width="50%">

### Sales Analytics
Provides insights into daily transactions, sales performance, and inventory activity through an analytics dashboard.

</td>
</tr>
</table>

---

## How Inventro Works

```mermaid
flowchart TD
    A[Customer Places Product] --> B[Camera Captures Product]
    A --> C[Smart Scale Measures Weight]
    B --> D[AI Product Recognition]
    C --> E[Weight Processing]
    D --> F[Intelligent Decision Engine]
    E --> F
    F --> G[Product & Price Calculation]
    G --> H[Dynamic Bill Generation]
    H --> I[UPI QR Payment]
    H --> J[Udhari / Credit Entry]
    I --> K[Transaction Recorded]
    J --> K
    K --> L[Inventory Updated]
    K --> M[Sales Analytics Updated]
```

### The Checkout Workflow

**01 — Product Detection**
The camera captures the product placed at the checkout station and processes it through the product recognition system.

**02 — Weight Measurement**
The weighing scale measures the item's weight and sends the readings to the application.

**03 — Intelligent Processing**
The decision engine combines product detection and weight information to determine the transaction details.

**04 — Automatic Billing**
The system calculates the applicable price and adds the item to the customer's bill.

**05 — Payment or Credit**
The customer can complete payment through a generated UPI QR code or record the transaction under Udhari.

**06 — Business Intelligence**
The completed transaction updates inventory records and contributes to the store's sales analytics.

---

## System Architecture

```text
                  ┌─────────────────────────┐
                  │    Camera / ESP32-CAM  │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │  Product Recognition    │
                  │   Computer Vision       │
                  └────────────┬────────────┘
                               │
                               │
┌─────────────────────┐       ▼
│ Digital Weighing    │  ┌─────────────────────┐
│ Scale / HX711       │─▶│  Decision Engine    │
└─────────────────────┘  └──────────┬──────────┘
                                    │
                                    ▼
                          ┌─────────────────────┐
                          │   Flask Backend     │
                          │ Business Logic      │
                          └──────────┬──────────┘
                                     │
                ┌────────────────────┼──────────────────┐
                ▼                    ▼                  ▼
        ┌─────────────┐     ┌──────────────┐    ┌──────────────┐
        │ Inventory  │     │   Billing    │    │  Analytics   │
        │ Management │     │   & UPI QR    │    │  & Khata     │
        └─────────────┘     └──────────────┘    └──────────────┘
                │                    │                  │
                └────────────────────┼──────────────────┘
                                     ▼
                          ┌─────────────────────┐
                          │   Database Layer    │
                          │  Persistent Storage │
                          └─────────────────────┘
                                     │
                                     ▼
                          ┌─────────────────────┐
                          │  Web Dashboard      │
                          │ HTML, CSS, JS       │
                          └─────────────────────┘
```

---

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming and processing |
| Flask | Backend web framework |
| SQLAlchemy | Database ORM and data management |
| SQLite / Relational Database | Persistent storage |
| HTML5 | Web page structure |
| CSS3 | UI styling |
| JavaScript | Frontend interactivity |
| Jinja2 | Dynamic template rendering |
| Computer Vision | Product recognition |
| ESP32-CAM / Camera | Image capture |
| Digital Weighing Scale | Real-time weight input |
| UPI | Digital payment integration |

---

## Project Structure

```text
Inventro/
│
├── app.py                     # Main Flask application
├── db.py                      # Database models and configuration
│
├── Cam reciver.py             # Camera communication & recognition
├── Scale receiver.py          # Weighing scale communication
├── Decision engine.py         # Detection and weight processing
│
├── templates/
│   ├── home.html
│   ├── login.html
│   ├── dashboard.html
│   ├── analytics.html
│   ├── inventory.html
│   ├── stock.html
│   └── udhari.html
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- Git
- Camera module or compatible camera input
- Digital weighing scale interface (for hardware functionality)

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/Inventro.git
```

```bash
cd Inventro
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

**Windows:**

```bash
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the Application

Configure the database connection, camera communication, weighing scale interface, and other required settings according to your local environment.

### 5. Launch Inventro

```bash
python app.py
```

Open the local web address displayed by Flask in your browser.

---

## Core Modules

| Module | Description |
|---|---|
| Camera Receiver | Receives camera data and processes product recognition |
| Scale Receiver | Captures and processes real-time weight measurements |
| Decision Engine | Combines detection and scale data to determine billing actions |
| Billing System | Calculates totals and manages active bills |
| Inventory System | Maintains stock information and updates inventory |
| UPI Payment | Generates QR codes for payment |
| Khata System | Manages customer credit and outstanding dues |
| Analytics Dashboard | Displays sales and inventory insights |

---

## Our Vision

We envision a future where every local retailer — from a small neighborhood kirana shop to a growing retail business — has access to intelligent technology without complicated infrastructure or expensive enterprise software.

Inventro aims to bring the power of automation, artificial intelligence, and data-driven decision-making to the backbone of India's retail ecosystem.

**Technology should empower local businesses, not replace the people behind them.**

---

## Future Roadmap

- [ ] Improved product recognition accuracy
- [ ] Multi-product automated checkout
- [ ] Real-time inventory alerts
- [ ] Product expiry tracking
- [ ] Smart product recommendations
- [ ] Customer purchase insights
- [ ] WhatsApp-based sales reports
- [ ] Retailer-friendly mobile dashboard
- [ ] Cloud synchronization and multi-store management
- [ ] AI-powered demand forecasting
- [ ] Intelligent discount and promotion suggestions
- [ ] FMCG insights and analytics ecosystem

---

## The Problem We Solve

| Traditional Retail | Inventro |
|---|---|
| Manual product entry | Camera-assisted recognition |
| Manual weighing and calculation | Automated weight processing |
| Handwritten stock records | Digital inventory tracking |
| Manual bill calculation | Smart billing |
| Difficult sales tracking | Analytics dashboard |
| Manual credit records | Digital Khata management |
| Limited business insights | Data-driven decisions |

---

## Built With Innovation

Inventro is developed as an engineering project exploring the integration of **Artificial Intelligence, Embedded Systems, IoT, Web Development, and Retail Automation** into a practical real-world solution.

We are building toward a smarter retail ecosystem that makes technology accessible, practical, and valuable for India's local businesses.

---

<div align="center">

# INVENTRO

### Smart Retail. Smarter Decisions. Simplified Business.

**Built for the shops that power everyday India.**

</div>
