import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score
from data_and_features import fetch_market_data, add_technical_indicators, fetch_fii_dii_data

FEATURES = [
    "EMA_9", "EMA_21", "EMA_50",
    "RSI_14", "MACD", "MACD_Signal",
    "BB_High", "BB_Low", "ATR_14",
    "Return_1d", "Return_5d", "EMA_Cross"
]

SCAN_SYMBOLS = [
    "^NSEI", "^NSEBANK", "^BSESN", "^CNXIT",
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "INFY.NS", "SBIN.NS", "BHARTIARTL.NS", "ITC.NS",
    "LT.NS", "TATAMOTORS.NS", "AXISBANK.NS", "KOTAKBANK.NS",
    "HINDUNILVR.NS", "BAJFINANCE.NS", "ADANIENT.NS", "SUNPHARMA.NS"
]

def build_ensemble_model():
    """Random Forest + Gradient Boosting ka Ensemble AI model"""
    rf = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42)
    gb = GradientBoostingClassifier(n_estimators=120, learning_rate=0.05, max_depth=3, random_state=42)
    ensemble = VotingClassifier(
        estimators=[("rf", rf), ("gb", gb)],
        voting="soft"
    )
    return make_pipeline(StandardScaler(), ensemble)

def run_ai_and_backtest(symbol="^NSEI", period="2y"):
    raw_df = fetch_market_data(symbol=symbol, period=period)
    if raw_df.empty or len(raw_df) < 120:
        return {"error": f"{symbol} ke liye data nahi mila. Sahi NSE symbol try karein."}

    df = add_technical_indicators(raw_df)
    df["Target"] = (df["Close"].shift(-3) > df["Close"]).astype(int)
    df = df.dropna()

    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx].copy()
    test_df = df.iloc[split_idx:].copy()

    model = build_ensemble_model()
    model.fit(train_df[FEATURES], train_df["Target"])

    test_df["Pred"] = model.predict(test_df[FEATURES])
    accuracy = accuracy_score(test_df["Target"], test_df["Pred"])

    test_df["Market_Ret"] = test_df["Close"].pct_change().fillna(0)
    test_df["Strategy_Ret"] = test_df["Market_Ret"] * test_df["Pred"].shift(1).fillna(0)

    cum_market = (1 + test_df["Market_Ret"]).cumprod().iloc[-1] - 1
    cum_strategy = (1 + test_df["Strategy_Ret"]).cumprod().iloc[-1] - 1

    latest_row = df.iloc[-1:]
    latest_close = float(latest_row["Close"].iloc[0])
    latest_atr = float(latest_row["ATR_14"].iloc[0])
    latest_pred = int(model.predict(latest_row[FEATURES])[0])
    latest_prob_up = float(model.predict_proba(latest_row[FEATURES])[0][1])

    if latest_pred == 1 and latest_prob_up >= 0.56:
        signal = "BUY"
        stop_loss = latest_close - (1.5 * latest_atr)
        target = latest_close + (2.5 * latest_atr)
    elif latest_pred == 0 and latest_prob_up <= 0.44:
        signal = "SELL"
        stop_loss = latest_close + (1.5 * latest_atr)
        target = latest_close - (2.5 * latest_atr)
    else:
        signal = "HOLD"
        stop_loss = latest_close - (1.5 * latest_atr)
        target = latest_close + (1.5 * latest_atr)

    chart_df = df.tail(120)
    chart_data = {
        "dates": [str(d.date()) for d in chart_df.index],
        "close": [round(float(x), 2) for x in chart_df["Close"]],
        "ema9": [round(float(x), 2) for x in chart_df["EMA_9"]],
        "ema21": [round(float(x), 2) for x in chart_df["EMA_21"]],
        "candles": [
            {
                "time": str(d.date()),
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
            }
            for d, row in chart_df.iterrows()
        ],
    }

    fii_dii = fetch_fii_dii_data()

    return {
        "symbol": symbol,
        "latest_date": str(latest_row.index[0].date()),
        "latest_close": round(latest_close, 2),
        "latest_rsi_14": round(float(latest_row["RSI_14"].iloc[0]), 2),
        "atr_14": round(latest_atr, 2),
        "ai_signal": signal,
        "probability_up_percent": round(latest_prob_up * 100, 2),
        "risk_management": {
            "stop_loss": round(stop_loss, 2),
            "target": round(target, 2),
            "risk_reward": "1 : 1.67" if signal != "HOLD" else "1 : 1"
        },
        "backtest_summary": {
            "test_days": len(test_df),
            "model_accuracy_percent": round(accuracy * 100, 2),
            "market_return_percent": round(cum_market * 100, 2),
            "ai_strategy_return_percent": round(cum_strategy * 100, 2)
        },
        "chart_data": chart_data,
        "fii_dii_data": fii_dii
    }

def scan_market_stocks():
    results = []
    for sym in SCAN_SYMBOLS:
        try:
            res = run_ai_and_backtest(sym, period="1y")
            if "error" not in res:
                results.append({
                    "symbol": sym,
                    "price": res["latest_close"],
                    "rsi": res["latest_rsi_14"],
                    "signal": res["ai_signal"],
                    "prob_up": res["probability_up_percent"],
                    "stop_loss": res["risk_management"]["stop_loss"],
                    "target": res["risk_management"]["target"]
                })
        except Exception:
            continue
    return {"scanned_stocks": results}