import yfinance as yf
import pandas as pd
import ta

print("Data fetch ho raha hai...")

# NIFTY 50 ka pichle 1 mahine ka daily data
df = yf.download("^NSEI", period="1mo", interval="1d")

# Multi-level columns ko clean karna (agar hon)
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)

# RSI (14) indicator calculate karna
df["RSI_14"] = ta.momentum.RSIIndicator(close=df["Close"], window=14).rsi()

print("\nLatest 5 days data:")
print(df[["Open", "High", "Low", "Close", "RSI_14"]].tail(5))