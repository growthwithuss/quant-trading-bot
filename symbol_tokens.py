# Common NSE stocks ke Angel One SmartAPI tokens
# (Real order se pehle OpenAPI Scrip Master se latest token verify kar sakte hain)
ANGEL_TOKENS = {
    "RELIANCE.NS":   {"tradingsymbol": "RELIANCE-EQ",   "token": "2885",  "exchange": "NSE"},
    "TCS.NS":        {"tradingsymbol": "TCS-EQ",        "token": "11536", "exchange": "NSE"},
    "HDFCBANK.NS":   {"tradingsymbol": "HDFCBANK-EQ",   "token": "1333",  "exchange": "NSE"},
    "INFY.NS":       {"tradingsymbol": "INFY-EQ",       "token": "1594",  "exchange": "NSE"},
    "ICICIBANK.NS":  {"tradingsymbol": "ICICIBANK-EQ",  "token": "4963",  "exchange": "NSE"},
    "SBIN.NS":       {"tradingsymbol": "SBIN-EQ",       "token": "3045",  "exchange": "NSE"},
    "TATAMOTORS.NS": {"tradingsymbol": "TATAMOTORS-EQ", "token": "3456",  "exchange": "NSE"},
    "ITC.NS":        {"tradingsymbol": "ITC-EQ",        "token": "1660",  "exchange": "NSE"},
    "BHARTIARTL.NS": {"tradingsymbol": "BHARTIARTL-EQ", "token": "10604", "exchange": "NSE"},
    "KOTAKBANK.NS":  {"tradingsymbol": "KOTAKBANK-EQ",  "token": "1922",  "exchange": "NSE"},
}

def get_angel_symbol(yf_symbol: str):
    return ANGEL_TOKENS.get(yf_symbol.upper())