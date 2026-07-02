# Binance Futures Testnet Trading Bot

A small Python CLI that places **Market**, **Limit**, and **Stop-Limit** orders
on Binance Futures Testnet (USDT-M), with input validation, structured
logging, and clear success/failure output.

Talks to the exchange with plain `requests` calls (no `python-binance`
dependency) - request signing (HMAC-SHA256) is implemented directly in
`bot/client.py`.

## Project structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # HTTP + signing layer (talks to Binance)
    orders.py          # builds order payloads, formats responses
    validators.py       # validates/normalizes CLI input
    logging_config.py   # rotating file logger + secret redaction
  cli.py                 # command-line entry point
  logs/                  # trading_bot.log lives here (rotated at 1MB)
  .env.example           # template for your API credentials
  requirements.txt
  README.md
```

## Setup

1. **Create and activate a virtual environment**

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Get Binance Futures Testnet API credentials**

   - Register/log in at the [Binance Futures Testnet](https://testnet.binancefuture.com).
   - Generate an API Key + Secret from the testnet API management page.

4. **Configure credentials**

   Copy the example env file and fill in your real values:

   ```bash
   cp .env.example .env      # macOS/Linux
   copy .env.example .env    # Windows
   ```

   ```
   BINANCE_API_KEY=your_testnet_api_key_here
   BINANCE_API_SECRET=your_testnet_api_secret_here
   BINANCE_BASE_URL=https://testnet.binancefuture.com
   ```

   `.env` is already listed in `.gitignore` - never commit your real keys.

   **If your key has an IP restriction enabled** (you'll see connection/auth
   failures even with correct credentials), go to the testnet API management
   page and either set the key to **Unrestricted**, or add your current
   public IP address to its allowlist. Testnet keys/allowlists can also
   reset periodically, so re-check this if a previously-working key stops
   working.

5. **Verify connectivity** (optional, doesn't require a valid signature)

   ```bash
   python cli.py --check
   ```

   Expected output: `Connected to https://testnet.binancefuture.com - server time: <timestamp>`

## How to run

```bash
# Market order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

# Stop-Limit order (bonus order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.01 --price 59000 --stop-price 59500
```

Each run prints:

1. An **Order Request Summary** (what's about to be sent)
2. An **Order Response** (`orderId`, `status`, `executedQty`, `avgPrice`) on success
3. A clear success or failure message

All requests, responses, and errors are also written to `logs/trading_bot.log`
(API keys/secrets/signatures are automatically redacted from the log).

### CLI reference

| Flag           | Required for  | Description                          |
|----------------|----------------|---------------------------------------|
| `--symbol`     | always         | Trading pair, e.g. `BTCUSDT`          |
| `--side`       | always         | `BUY` or `SELL`                       |
| `--type`       | always         | `MARKET`, `LIMIT`, or `STOP`          |
| `--quantity`   | always         | Order size                            |
| `--price`      | `LIMIT`/`STOP` | Limit price                           |
| `--stop-price` | `STOP` only    | Trigger price for the stop-limit order|
| `--check`      | -              | Test connectivity only, then exit     |

## Error handling

- **Invalid input** (bad side, missing price for LIMIT, non-numeric quantity, etc.)
  is caught by `bot/validators.py` and printed as `Invalid input: <reason>` -
  no request is sent to Binance.
- **API errors** (e.g. invalid symbol, insufficient margin, bad signature)
  are caught as `BinanceAPIError` and printed with Binance's own error message.
- **Network errors** (timeouts, DNS failures, connection refused / IP not
  whitelisted) are caught as `NetworkError` and printed separately from API
  errors, since the fix is different (check connectivity/allowlist vs. fix
  the order parameters).

## Assumptions

- USDT-margined perpetual futures only (the `/fapi/v1/*` endpoints), not
  Coin-M futures or Spot.
- Account is in one-way position mode (Binance's default) - no `positionSide`
  parameter is sent.
- `LIMIT` and `STOP` orders default to `GTC` (Good-Til-Canceled) time-in-force.
- Symbol/quantity/price precision (e.g. lot size, tick size) is assumed valid
  for the chosen symbol; the exchange will reject values that violate its
  filters, and that rejection is surfaced as a `BinanceAPIError`.
- This project targets the Testnet only; pointing `BINANCE_BASE_URL` at
  the mainnet URL would work code-wise but is not what this task is for.

## Logs

[`logs/trading_bot.log`](logs/trading_bot.log) currently contains real request/response
entries against Binance's testnet/demo endpoints, captured while diagnosing an
account-side `-2015 Invalid API-key, IP, or permissions for action` error (the
API key's Futures Demo account was not yet fully authorized at the time of
this commit). The log demonstrates the error-handling and redaction working
correctly end-to-end (every signature is masked as `***REDACTED***`), including
against `python-binance` itself with the same credentials - confirming the
issue is account-side, not a bug in this code.

Once the Binance account/key permissions are resolved, running:

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

will append successful MARKET and LIMIT order entries (with `orderId`,
`status`, `executedQty`, `avgPrice`) to the same log file, satisfying the
task's log deliverable.
