import json
import os
from datetime import datetime

TRADES_FILE = "trades.json"
INITIAL_CAPITAL = 100000.0

def load_trades():
    if not os.path.exists(TRADES_FILE):
        return {"capital": INITIAL_CAPITAL, "trades": []}
    with open(TRADES_FILE, "r") as f:
        return json.load(f)

def save_trades(data):
    with open(TRADES_FILE, "w") as f:
        json.dump(data, f, indent=2)

def place_paper_trade(symbol: str, action: str, price: float, qty: int, stop_loss: float, target: float):
    data = load_trades()
    trade_value = round(price * qty, 2)

    if action == "BUY" and trade_value > data["capital"]:
        return {"error": f"Balance kam hai! Available: ₹{data['capital']:.2f}, Required: ₹{trade_value:.2f}"}

    if action == "BUY":
        data["capital"] = round(data["capital"] - trade_value, 2)
    else:
        data["capital"] = round(data["capital"] + trade_value, 2)

    trade = {
        "id": len(data["trades"]) + 1,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "symbol": symbol,
        "action": action,
        "qty": qty,
        "price": price,
        "stop_loss": stop_loss,
        "target": target,
        "value": trade_value
    }
    data["trades"].insert(0, trade)
    save_trades(data)
    return {"status": "Trade Executed", "trade": trade, "remaining_capital": data["capital"]}

def reset_paper_account():
    data = {"capital": INITIAL_CAPITAL, "trades": []}
    save_trades(data)
    return data