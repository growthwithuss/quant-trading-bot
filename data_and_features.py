import yfinance as yf
import pandas as pd
import numpy as np
import ta
from nsepython import nse_fiidii

def fetch_market_data(symbol="^NSEI", period="2y", interval="1d"):
    """yfinance se historical price data nikalna aur clean karna"""
    df = yf.download(symbol, period=period, interval=interval, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna().copy()
    return df

def add_technical_indicators(df):
    """EMA, RSI, MACD, Bollinger Bands, ATR aur ML features add karna"""
    df = df.copy()
    close = df["Close"]
    high = df["High"]
    low = df["Low"]

    # Trend Indicators
    df["EMA_9"] = ta.trend.EMAIndicator(close, window=9).ema_indicator()
    df["EMA_21"] = ta.trend.EMAIndicator(close, window=21).ema_indicator()
    df["EMA_50"] = ta.trend.EMAIndicator(close, window=50).ema_indicator()

    # Momentum Indicators
    df["RSI_14"] = ta.momentum.RSIIndicator(close, window=14).rsi()
    macd = ta.trend.MACD(close)
    df["MACD"] = macd.macd()
    df["MACD_Signal"] = macd.macd_signal()

    # Volatility Indicators
    bb = ta.volatility.BollingerBands(close, window=20, window_dev=2)
    df["BB_High"] = bb.bollinger_hband()
    df["BB_Low"] = bb.bollinger_lband()
    df["ATR_14"] = ta.volatility.AverageTrueRange(high, low, close, window=14).average_true_range()

    # Price Action & Returns Features
    df["Return_1d"] = close.pct_change()
    df["Return_5d"] = close.pct_change(5)
    df["EMA_Cross"] = (df["EMA_9"] > df["EMA_21"]).astype(int)

    # Target for AI Model: 1 agar agle din Close bada ho, warna 0
    df["Target"] = (close.shift(-1) > close).astype(int)

    return df.dropna()

def fetch_fii_dii_data():
    """NSE se latest FII/DII institutional data nikalna"""
    try:
        data = nse_fiidii()
        if isinstance(data, pd.DataFrame):
            return data.to_dict(orient="records")
        return data
    except Exception as e:
        return {"error": f"FII/DII fetch nahi ho paya: {str(e)}"}