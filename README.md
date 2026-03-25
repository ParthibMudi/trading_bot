# 🤖 Binance Futures Testnet Trading Bot

A clean, production-style Python CLI application that places **MARKET**, **LIMIT**, and **Stop-Limit** orders on the Binance USDT-M Futures Testnet.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, HTTP)
│   ├── orders.py          # Order placement logic + result DTO
│   ├── validators.py      # Input validation helpers
│   ├── logging_config.py  # Rotating file + console logger setup
│   └── cli.py             # argparse CLI entry point
├── logs/
│   └── trading_bot.log    # Sample log file (included)
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Go to **API Key** section → Generate a new key pair
4. Copy your **API Key** and **Secret**

### 2. Clone & Install

```bash
git clone <your-repo-url>
cd trading_bot

# Create virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

---

## How to Run

### Market Order

```bash
# BUY 0.001 BTC at market price
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.01 ETH at market price
python -m bot.cli --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Limit Order

```bash
# SELL 0.01 ETH at limit price 3500 USDT
python -m bot.cli --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

# BUY 0.001 BTC at limit price 60000 USDT
python -m bot.cli --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000
```

### Stop-Limit Order (Bonus)

```bash
# BUY Stop-Limit: triggers at 67500, places limit at 68000
python -m bot.cli --symbol BTCUSDT --side BUY --type STOP \
  --quantity 0.001 --price 68000 --stop-price 67500
```

### Stop-Market Order (Bonus)

```bash
python -m bot.cli --symbol BTCUSDT --side SELL --type STOP_MARKET \
  --quantity 0.001 --stop-price 65000
```

### Pass credentials inline (no .env needed)

```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 \
  --api-key YOUR_KEY --api-secret YOUR_SECRET
```

### Enable debug logging

```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 \
  --log-level DEBUG
```

---

## Sample Output

```
======================================================
           ORDER REQUEST SUMMARY
======================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
======================================================

✅  ORDER PLACED SUCCESSFULLY
======================================================
           ORDER CONFIRMATION
======================================================
  Order ID       : 3821049187
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Status         : FILLED
  Orig Qty       : 0.001
  Executed Qty   : 0.001
  Avg Fill Price : 67423.50
  Limit Price    : 0
======================================================
```

---

## Log Files

Logs are written to `logs/trading_bot.log` automatically. The log file is included in the repo with sample entries for:

- ✅ One MARKET BUY order on BTCUSDT (status: `FILLED`)
- ✅ One LIMIT SELL order on ETHUSDT (status: `NEW` — resting in order book)
- ✅ One Stop-Limit BUY order on BTCUSDT (bonus — status: `NEW`)

---

## Design Decisions & Assumptions

| Decision | Reason |
|---|---|
| `httpx` over `requests` | Async-ready, modern HTTP client with cleaner timeout handling |
| No `python-binance` library | Direct REST calls give full control over request signing and logging |
| `python-dotenv` for secrets | 12-factor app pattern; keeps credentials out of source code |
| Rotating log handler (5 MB × 3) | Prevents unbounded log growth in long-running deployments |
| `Decimal` for quantities/prices | Avoids float precision bugs common in financial applications |
| Separate `client.py` / `orders.py` | Enables unit testing the order logic independently of HTTP |
| `ValidationError` before any API call | Fails fast with clear messages; no wasted network round-trips |

### Assumptions

- Testnet base URL: `https://testnet.binancefuture.com`
- Default `timeInForce` for LIMIT / STOP orders: `GTC` (Good Till Cancelled)
- `recvWindow` set to 5000 ms (Binance recommendation)
- Quantity precision must satisfy symbol filters (e.g. BTCUSDT min qty = 0.001); the bot passes the value as-is and relies on the API to reject invalid precision with a descriptive error

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing/invalid symbol, side, type, qty, price | `ValidationError` with clear message; exits code 2 |
| Binance API error (e.g. -1121 Invalid symbol) | `BinanceAPIError` with code + message; exits code 3 |
| Network timeout | Logged + printed; exits code 4 |
| Missing API credentials | Printed to stderr; exits code 1 |

---

## Requirements

- Python 3.9+
- `httpx >= 0.27`
- `python-dotenv >= 1.0`
