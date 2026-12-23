import pyotp
from SmartApi import SmartConnect

# Apni Angel One SmartAPI details yahan daalein (kisi ke sath share na karein)
API_KEY = "YOUR_API_KEY"
CLIENT_CODE = "YOUR_CLIENT_CODE"
MPIN = "YOUR_MPIN"
TOTP_SECRET = "YOUR_TOTP_SECRET"

def login_angel():
    smart = SmartConnect(api_key=API_KEY)
    totp = pyotp.TOTP(TOTP_SECRET).now()
    session = smart.generateSession(CLIENT_CODE, MPIN, totp)
    if not session.get("status"):
        raise Exception(f"Angel One Login failed: {session}")
    return smart

def place_robo_order(symbol_trading: str, symbol_token: str, action: str, qty: int, price: float, stop_loss: float, target: float, exchange: str = "NSE"):
    """
    Angel One par ROBO (Bracket Order) place karta hai jisme
    Entry + Stop-Loss + Target ek sath lagte hain.
    """
    smart = login_angel()

    # ROBO order mein stoploss aur squareoff points mein dena hota hai
    sl_points = round(abs(price - stop_loss), 1)
    target_points = round(abs(target - price), 1)

    orderparams = {
        "variety": "ROBO",
        "tradingsymbol": symbol_trading,   # e.g. "RELIANCE-EQ"
        "symboltoken": str(symbol_token),  # e.g. "2885"
        "transactiontype": action,         # "BUY" or "SELL"
        "exchange": exchange,
        "ordertype": "LIMIT",
        "producttype": "BO",
        "duration": "DAY",
        "price": str(round(price, 1)),
        "squareoff": str(target_points),
        "stoploss": str(sl_points),
        "quantity": str(qty),
    }

    order_id = smart.placeOrder(orderparams)
    return {"status": "sent", "order_id": order_id, "params": orderparams}