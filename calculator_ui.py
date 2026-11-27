"""Run the trading calculator UI on localhost."""

import json
from decimal import Decimal, DecimalException
from http.server import BaseHTTPRequestHandler, HTTPServer

from position_size import calculate_position_size, calculate_required_margin
from risk_budget import calculate_risk_budget


PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Trading Calculator</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; background: #10151d; color: #edf1f7; font: 16px system-ui, sans-serif; }
main { max-width: 900px; margin: 8vh auto; padding: 0 24px; }
h1 { font-size: clamp(28px, 5vw, 46px); margin: 0 0 8px; }
p { margin-top: 0; color: #aab7c8; }
.layout { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
form, section { border: 1px solid #303b4b; border-radius: 16px; background: #171e29; padding: 24px; }
.fields { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
label { display: grid; gap: 6px; font-size: 14px; }
input, button { font: inherit; border-radius: 8px; padding: 10px 12px; }
input { min-width: 0; width: 100%; border: 1px solid #46556b; background: #10151d; color: inherit; }
button { width: 100%; margin-top: 20px; border: 0; background: #8eebca; color: #10221b; font-weight: 700; cursor: pointer; }
:focus-visible { outline: 2px solid #8eebca; outline-offset: 3px; }
h2 { font-size: 15px; margin: 0 0 6px; }
#margin { font-size: clamp(26px, 5vw, 42px); color: #8eebca; overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
dl { margin: 18px 0 0; }
dl div { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-top: 1px solid #303b4b; }
dt { color: #aab7c8; } dd { margin: 0; text-align: right; overflow-wrap: anywhere; min-width: 0; }
#error { color: #ffb8ad; margin: 10px 0 0; }
#error:empty { display: none; }
@media (max-width: 620px) { main { margin: 28px auto; } .layout { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<main>
<h1>Trading Calculator</h1>
<p>USDT 本位线性永续</p>
<div class="layout">
<form id="calculator">
<div class="fields">
<label>初始本金（USDT）<input name="initial_balance" type="number" min="0" step="any" required></label>
<label>单笔风险（%）<input name="risk_percent" type="number" min="0" max="100" step="any" value="0.3" required></label>
<label>入场价（USDT）<input name="entry_price" type="number" min="0" step="any" required></label>
<label>止损价（USDT）<input name="stop_price" type="number" min="0" step="any" required></label>
<label>杠杆（×）<input name="leverage" type="number" min="1" step="any" value="1" required></label>
</div>
<button type="submit">计算保证金</button>
<p id="error" role="alert"></p>
</form>
<section aria-live="polite">
<h2>所需保证金</h2>
<div id="margin">—</div>
<dl>
<div><dt>单笔风险预算</dt><dd id="risk">—</dd></div>
<div><dt>理论下单数量</dt><dd id="quantity">—</dd></div>
<div><dt>名义仓位</dt><dd id="notional">—</dd></div>
</dl>
</section>
</div>
</main>
<script>
const form = document.querySelector('#calculator');
const error = document.querySelector('#error');
const outputs = {
  margin: ' USDT',
  risk: ' USDT',
  quantity: '',
  notional: ' USDT'
};
let request;
function clearResults() {
  request?.abort();
  error.textContent = '';
  for (const key of Object.keys(outputs)) {
    document.getElementById(key).textContent = '—';
  }
}
form.addEventListener('input', clearResults);
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  clearResults();
  const controller = new AbortController();
  request = controller;
  try {
    const response = await fetch('/calculate', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(Object.fromEntries(new FormData(form))),
      signal: controller.signal
    });
    const result = await response.json();
    if (controller.signal.aborted) return;
    if (!response.ok) throw new Error(result.error);
    for (const [key, suffix] of Object.entries(outputs)) {
      document.getElementById(key).textContent = result[key] + suffix;
    }
  } catch (failure) {
    if (!controller.signal.aborted) error.textContent = failure.message;
  }
});
</script>
</body>
</html>
"""


def calculate(payload: dict) -> dict[str, str]:
    balance = Decimal(payload["initial_balance"])
    risk_percent = Decimal(payload["risk_percent"])
    entry = Decimal(payload["entry_price"])
    stop = Decimal(payload["stop_price"])
    leverage = Decimal(payload["leverage"])
    quantity = calculate_position_size(balance, entry, stop, risk_percent)
    margin = calculate_required_margin(quantity, entry, leverage)
    risk = calculate_risk_budget(balance, risk_percent)

    amounts = {"margin": margin, "risk": risk, "quantity": quantity, "notional": quantity * entry}
    return {
        key: format(amount.normalize(), "f") if -12 <= amount.adjusted() <= 18
        else str(amount.normalize())
        for key, amount in amounts.items()
    }


class CalculatorHandler(BaseHTTPRequestHandler):
    def send_body(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path != "/":
            self.send_error(404)
            return
        self.send_body(200, "text/html; charset=utf-8", PAGE.encode())

    def do_POST(self) -> None:
        if self.path != "/calculate":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("输入长度无效。")
            result = calculate(json.loads(self.rfile.read(length)))
        except (TypeError, KeyError, DecimalException, json.JSONDecodeError):
            result = {"error": "请输入有效的数字。"}
            status = 400
        except ValueError as error:
            result = {"error": str(error)}
            status = 400
        else:
            status = 200
        self.send_body(status, "application/json; charset=utf-8", json.dumps(result).encode())


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8765), CalculatorHandler) as server:
        print("http://127.0.0.1:8765", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
