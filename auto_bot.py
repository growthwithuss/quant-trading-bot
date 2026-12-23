import time
import threading
from datetime import datetime, timezone, timedelta

from ai_engine import run_ai_and_backtest
from angel_trader import place_robo_order
from symbol_tokens import ANGEL_TOKENS, get_angel_symbol

IST = timezone(timedelta(hours=5, minutes=30))

class AutoTradingBot:
    def __init__(self):
        self.running = False
        self.live_mode = False          # Default SAFE: Sirf simulate karega
        self.min_prob = 0.60            # 60%+ confidence par hi trade
        self.qty = 1                    # Default quantity per trade
        self.max_daily_trades = 3       # Ek din mein max 3 trades
        self.scan_interval = 300        # Har 5 minute (300 sec) mein scan
        self.traded_today = set()       # Duplicate trade rokne ke liye
        self.last_date = ""
        self.logs = []
        self._thread = None

    def _log(self, msg: str):
        ts = datetime.now(IST).strftime("%H:%M:%S")
        entry = f"[{ts}] {msg}"
        self.logs.insert(0, entry)
        self.logs = self.logs[:30]
        print(entry)

    def _is_market_open(self):
        now = datetime.now(IST)
        if now.weekday() >= 5:
            return False
        mins = now.hour * 60 + now.minute
        return 555 <= mins <= 920       # 9:15 AM to 3:20 PM IST

    def start(self, live_mode=False, qty=1, min_prob=0.60, max_daily_trades=3):
        if self.running:
            return {"status": "already_running"}
        self.live_mode = live_mode
        self.qty = int(qty)
        self.min_prob = float(min_prob)
        self.max_daily_trades = int(max_daily_trades)
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        mode_txt = "LIVE (REAL MONEY)" if self.live_mode else "DRY-RUN (SAFE)"
        self._log(f"Auto-Bot STARTED | Mode: {mode_txt} | Qty: {self.qty} | Min Prob: {int(self.min_prob*100)}%")
        return {"status": "started", "mode": mode_txt}

    def stop(self):
        self.running = False
        self._log("Auto-Bot STOPPED.")
        return {"status": "stopped"}

    def get_status(self):
        return {
            "running": self.running,
            "live_mode": self.live_mode,
            "qty": self.qty,
            "min_prob": self.min_prob,
            "max_daily_trades": self.max_daily_trades,
            "trades_today": list(self.traded_today),
            "logs": self.logs
        }

    def _loop(self):
        while self.running:
            today = datetime.now(IST).strftime("%Y-%m-%d")
            if today != self.last_date:
                self.traded_today.clear()
                self.last_date = today

            if not self._is_market_open():
                self._log("Market closed — waiting for market hours (9:15 AM - 3:20 PM IST)...")
                time.sleep(60)
                continue

            if len(self.traded_today) >= self.max_daily_trades:
                self._log(f"Daily limit ({self.max_daily_trades} trades) hit. Pausing for today.")
                time.sleep(60)
                continue

            for yf_symbol in ANGEL_TOKENS.keys():
                if not self.running or len(self.traded_today) >= self.max_daily_trades:
                    break
                if yf_symbol in self.traded_today:
                    continue

                try:
                    data = run_ai_and_backtest(yf_symbol, period="1y")
                    if "error" in data:
                        continue
                    signal = data.get("ai_signal", "HOLD")
                    prob_up = float(data.get("probability_up_percent", 50)) / 100.0
                    price = data.get("latest_close")
                    rm = data.get("risk_management", {})
                    sl = rm.get("stop_loss")
                    target = rm.get("target")

                    if signal == "BUY" and prob_up >= self.min_prob:
                        self._execute(yf_symbol, "BUY", price, sl, target, prob_up)
                    elif signal == "SELL" and (1 - prob_up) >= self.min_prob:
                        self._execute(yf_symbol, "SELL", price, sl, target, 1 - prob_up)
                except Exception as e:
                    self._log(f"Error scanning {yf_symbol}: {e}")

            time.sleep(self.scan_interval)

    def _execute(self, yf_symbol, action, price, sl, target, conf):
        info = get_angel_symbol(yf_symbol)
        if not info:
            self._log(f"Token missing for {yf_symbol}, skipped.")
            return

        if not self.live_mode:
            self._log(f"[DRY-RUN] {action} {info['tradingsymbol']} @ {price} | SL: {sl} | TGT: {target} | Conf: {round(conf*100,1)}%")
            self.traded_today.add(yf_symbol)
            return

        try:
            res = place_robo_order(
                symbol_trading=info["tradingsymbol"],
                symbol_token=info["token"],
                action=action,
                qty=self.qty,
                price=price,
                stop_loss=sl,
                target=target,
                exchange=info["exchange"]
            )
            self._log(f"[LIVE ORDER SENT] {action} {info['tradingsymbol']} | OrderID: {res.get('order_id')}")
            self.traded_today.add(yf_symbol)
        except Exception as e:
            self._log(f"[ORDER FAILED] {yf_symbol}: {e}")

bot_manager = AutoTradingBot()