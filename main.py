from fastapi.responses import FileResponse
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from ai_engine import run_ai_and_backtest, scan_market_stocks
from paper_trader import load_trades, place_paper_trade, reset_paper_account
from angel_trader import place_robo_order
LIVE_TRADING = False  # Real money order bhejne ke liye ise True karein
from symbol_tokens import get_angel_symbol
from auto_bot import bot_manager
app = FastAPI(title="Quant AI Terminal")

class TradeRequest(BaseModel):
    symbol: str
    action: str
    price: float
    qty: int
    stop_loss: float
    target: float

@app.get("/analyze/{symbol}")
def analyze_stock(symbol: str):
    return run_ai_and_backtest(symbol=symbol, period="2y")

@app.get("/scan")
def scan_all():
    return scan_market_stocks()

@app.get("/paper/portfolio")
def get_portfolio():
    return load_trades()

@app.post("/paper/trade")
def execute_trade(req: TradeRequest):
    return place_paper_trade(req.symbol, req.action, req.price, req.qty, req.stop_loss, req.target)

@app.post("/paper/reset")
def reset_account():
    return reset_paper_account()
class AngelOrderRequest(BaseModel):
    symbol_trading: str
    symbol_token: str
    action: str
    qty: int
    price: float
    stop_loss: float
    target: float

@app.post("/angel/order")
def angel_order(req: AngelOrderRequest):
    if not LIVE_TRADING:
        return {
            "status": "dry_run",
            "message": "LIVE_TRADING False hai — ye order sirf simulate hua hai.",
            "order": req.dict()
        }
    try:
        return place_robo_order(
            req.symbol_trading, req.symbol_token,
            req.action, req.qty, req.price,
            req.stop_loss, req.target
        )
    except Exception as e:
        return {"error": str(e)}

@app.post("/bot/start")
def start_bot(req: BotStartRequest):
    return bot_manager.start(
        live_mode=req.live_mode,
        qty=req.qty,
        min_prob=req.min_prob,
        max_daily_trades=req.max_daily_trades
    )

@app.post("/bot/stop")
def stop_bot():
    return bot_manager.stop()

@app.get("/bot/status")
def bot_status():
    return bot_manager.get_status()

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>QuantAI Terminal — Pro</title>
  <script src="https://unpkg.com/lightweight-charts@4.1.3/dist/lightweight-charts.standalone.production.js"></script>
  <style>
    :root {
      --bg: #0b0e11;
      --panel: #131722;
      --border: #2a2e39;
      --text: #d1d4dc;
      --muted: #787b86;
      --green: #089981;
      --red: #f23645;
      --blue: #2962ff;
      --yellow: #f59e0b;
    }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }

    /* Top Navbar */
    .topbar {
      height: 50px; background: var(--panel); border-bottom: 1px solid var(--border);
      display: flex; align-items: center; padding: 0 14px; gap: 14px; flex-shrink: 0;
    }
    .brand { font-weight: 800; font-size: 16px; color: #fff; letter-spacing: 0.3px; display: flex; align-items: center; gap: 6px; }
    .brand span { color: var(--blue); }
    .search-wrap { display: flex; gap: 6px; align-items: center; }
    .search-wrap input {
      background: #1e222d; border: 1px solid var(--border); color: #fff;
      padding: 6px 12px; border-radius: 4px; width: 220px; font-size: 13px; outline: none;
    }
    .search-wrap input:focus { border-color: var(--blue); }
    .btn {
      border: none; border-radius: 4px; padding: 6px 12px; font-size: 12px; font-weight: 600;
      cursor: pointer; color: #fff; background: #2a2e39; transition: 0.15s;
    }
    .btn:hover { filter: brightness(1.15); }
    .btn-blue { background: var(--blue); }
    .btn-green { background: var(--green); }
    .btn-red { background: var(--red); }
    .top-ticker { display: flex; align-items: baseline; gap: 10px; margin-left: 8px; }
    .t-sym { font-weight: 700; font-size: 15px; color: #fff; }
    .t-price { font-weight: 700; font-size: 16px; color: #fff; }
    .t-meta { font-size: 11px; color: var(--muted); }
    .top-right { margin-left: auto; display: flex; align-items: center; gap: 10px; font-size: 12px; }
    .cash-badge { background: #1e222d; border: 1px solid var(--border); padding: 5px 10px; border-radius: 4px; color: #4ade80; font-weight: 600; }

    /* Main 3-column Workspace */
    .workspace { display: flex; flex: 1; min-height: 0; }

    /* Left Watchlist */
    .sidebar {
      width: 215px; background: var(--panel); border-right: 1px solid var(--border);
      display: flex; flex-direction: column; flex-shrink: 0;
    }
    .side-title {
      padding: 10px 12px; font-size: 11px; font-weight: 700; color: var(--muted);
      text-transform: uppercase; border-bottom: 1px solid var(--border); letter-spacing: 0.6px;
    }
    .watchlist { overflow-y: auto; flex: 1; }
    .wl-item {
      padding: 9px 12px; border-bottom: 1px solid #1e222d; cursor: pointer;
      display: flex; justify-content: space-between; align-items: center; font-size: 12px;
    }
    .wl-item:hover, .wl-item.active { background: #1e222d; }
    .wl-item.active { border-left: 3px solid var(--blue); }
    .wl-name { font-weight: 600; color: #fff; }
    .wl-sub { font-size: 10px; color: var(--muted); }

    /* Center Area (Chart + Bottom Tabs) */
    .center { flex: 1; display: flex; flex-direction: column; min-width: 0; background: var(--bg); }
    .chart-header {
      height: 34px; background: var(--panel); border-bottom: 1px solid var(--border);
      display: flex; align-items: center; padding: 0 12px; gap: 16px; font-size: 12px;
    }
    .legend-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; }
    #tvChart { flex: 1; min-height: 280px; width: 100%; }

    /* Bottom Panel */
    .bottom-panel {
      height: 210px; background: var(--panel); border-top: 1px solid var(--border);
      display: flex; flex-direction: column; flex-shrink: 0;
    }
    .tabs { display: flex; border-bottom: 1px solid var(--border); background: #10141e; }
    .tab {
      padding: 8px 16px; font-size: 12px; font-weight: 600; color: var(--muted);
      cursor: pointer; border-bottom: 2px solid transparent;
    }
    .tab.active { color: #fff; border-bottom-color: var(--blue); background: var(--panel); }
    .tab-content { flex: 1; overflow-y: auto; padding: 0 12px 8px; display: none; }
    .tab-content.active { display: block; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; }
    th, td { text-align: left; padding: 7px 8px; border-bottom: 1px solid #1e222d; }
    th { color: var(--muted); font-weight: 600; position: sticky; top: 0; background: var(--panel); }

    /* Right Panel (AI + Order Ticket) */
    .right-panel {
      width: 270px; background: var(--panel); border-left: 1px solid var(--border);
      padding: 12px; display: flex; flex-direction: column; gap: 12px; overflow-y: auto; flex-shrink: 0;
    }
    .box { background: #1e222d; border: 1px solid var(--border); border-radius: 6px; padding: 12px; }
    .box-label { font-size: 10px; color: var(--muted); text-transform: uppercase; font-weight: 700; margin-bottom: 6px; letter-spacing: 0.5px; }
    .sig-badge {
      display: inline-block; padding: 4px 12px; border-radius: 4px; font-size: 16px; font-weight: 800; letter-spacing: 0.5px;
    }
    .sig-BUY { background: rgba(8,153,129,0.2); color: #26a69a; border: 1px solid var(--green); }
    .sig-SELL { background: rgba(242,54,69,0.2); color: #ef5350; border: 1px solid var(--red); }
    .sig-HOLD { background: rgba(245,158,11,0.2); color: #fbbf24; border: 1px solid var(--yellow); }
    .kv-row { display: flex; justify-content: space-between; font-size: 12px; margin-top: 6px; }
    .kv-k { color: var(--muted); }
    .kv-v { font-weight: 600; color: #fff; }
    .order-input {
      width: 100%; background: var(--panel); border: 1px solid var(--border); color: #fff;
      padding: 7px 10px; border-radius: 4px; font-size: 13px; margin-top: 4px;
    }
    .order-btns { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 10px; }
    .order-btns .btn { padding: 10px; font-size: 13px; }
    .buy-text { color: #26a69a; font-weight: 700; }
    .sell-text { color: #ef5350; font-weight: 700; }
    .hold-text { color: #fbbf24; font-weight: 700; }
    #statusMsg { font-size: 11px; color: #38bdf8; }
  </style>
</head>
<body>

  <!-- Top Navbar -->
  <div class="topbar">
    <div class="brand">Quant<span>AI</span> Pro</div>
    <div class="search-wrap">
      <input id="symbolInput" list="stockList" value="^NSEI" placeholder="Search e.g. Tata, Nifty, SBI..." />
      <datalist id="stockList">
        <option value="^NSEI">NIFTY 50 Index</option>
        <option value="^NSEBANK">BANK NIFTY Index</option>
        <option value="^BSESN">SENSEX Index</option>
        <option value="^CNXIT">NIFTY IT Index</option>
        <option value="^CNXAUTO">NIFTY AUTO Index</option>
        <option value="RELIANCE.NS">Reliance Industries</option>
        <option value="TCS.NS">Tata Consultancy Services</option>
        <option value="TATAMOTORS.NS">Tata Motors</option>
        <option value="TATASTEEL.NS">Tata Steel</option>
        <option value="TATAPOWER.NS">Tata Power</option>
        <option value="TITAN.NS">Titan Company</option>
        <option value="HDFCBANK.NS">HDFC Bank</option>
        <option value="ICICIBANK.NS">ICICI Bank</option>
        <option value="SBIN.NS">State Bank of India</option>
        <option value="AXISBANK.NS">Axis Bank</option>
        <option value="KOTAKBANK.NS">Kotak Mahindra Bank</option>
        <option value="INFY.NS">Infosys</option>
        <option value="WIPRO.NS">Wipro</option>
        <option value="BHARTIARTL.NS">Bharti Airtel</option>
        <option value="ITC.NS">ITC</option>
        <option value="LT.NS">Larsen & Toubro</option>
        <option value="HINDUNILVR.NS">Hindustan Unilever</option>
        <option value="BAJFINANCE.NS">Bajaj Finance</option>
        <option value="MARUTI.NS">Maruti Suzuki</option>
        <option value="ADANIENT.NS">Adani Enterprises</option>
        <option value="SUNPHARMA.NS">Sun Pharma</option>
        <option value="ZOMATO.NS">Zomato</option>
      </datalist>
      <button class="btn btn-blue" onclick="analyze()">Load</button>
    </div>

    <div class="top-ticker">
      <div class="t-sym" id="tSym">^NSEI</div>
      <div class="t-price" id="tPrice">—</div>
      <div class="t-meta" id="tMeta"></div>
    </div>

    <div class="top-right">
      <span id="statusMsg"></span>
      <button class="btn" style="background:#6d28d9;" onclick="scanMarket()">Scan Market</button>
      <span id="liveClock" style="color:#94a3b8;font-weight:600;"></span>
      <div class="cash-badge" id="capDisplay">Cash: ₹1,00,000</div>
    </div>
  </div>

  <!-- 3-Column Workspace -->
  <div class="workspace">

    <!-- Left Watchlist -->
    <div class="sidebar">
      <div class="side-title">Watchlist</div>
      <div class="watchlist" id="watchlist"></div>
    </div>

    <!-- Center Chart & Bottom Panel -->
    <div class="center">
      <div class="chart-header">
        <span style="color:#fff;font-weight:600;" id="chartLabel">1D Candlesticks</span>
        <span><span class="legend-dot" style="background:#26a69a;"></span>EMA 9</span>
        <span><span class="legend-dot" style="background:#f59e0b;"></span>EMA 21</span>
        <span style="margin-left:auto;color:var(--muted);">Scroll to Zoom · Drag to Pan</span>
      </div>
      <div id="tvChart"></div>

      <div class="bottom-panel">
        <div class="tabs">
          <div class="tab active" onclick="switchTab('orders', this)">Trade History</div>
          <div class="tab" onclick="switchTab('scanner', this)">AI Scanner</div>
          <div class="tab" onclick="switchTab('fii', this)">FII / DII Activity</div>
        </div>

        <div class="tab-content active" id="tab-orders">
          <table id="tradesTable">
            <thead><tr><th>Time</th><th>Symbol</th><th>Side</th><th>Qty</th><th>Price</th><th>SL</th><th>Target</th><th>Value</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>

        <div class="tab-content" id="tab-scanner">
          <table id="scanTable">
            <thead><tr><th>Symbol</th><th>Price</th><th>RSI (14)</th><th>AI Signal</th><th>Prob Up</th><th>SL</th><th>Target</th><th></th></tr></thead>
            <tbody><tr><td colspan="8" style="color:var(--muted);">Click "Scan Market" (top right) to scan major indices & stocks.</td></tr></tbody>
          </table>
        </div>

        <div class="tab-content" id="tab-fii">
          <table id="fiiTable">
            <thead><tr><th>Category</th><th>Date</th><th>Buy (Cr)</th><th>Sell (Cr)</th><th>Net (Cr)</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Right AI & Order Panel -->
    <div class="right-panel">
      <div class="box">
        <div class="box-label">AI Ensemble Signal (3-Day)</div>
        <div style="display:flex;align-items:center;justify-content:space-between;">
          <div class="sig-badge sig-HOLD" id="mSignal">—</div>
          <div style="text-align:right;">
            <div style="font-size:10px;color:var(--muted);">PROB UP</div>
            <div style="font-size:16px;font-weight:700;color:#fff;" id="mProb">—</div>
          </div>
        </div>
        <div class="kv-row"><span class="kv-k">RSI (14)</span><span class="kv-v" id="mRsi">—</span></div>
        <div class="kv-row"><span class="kv-k">ATR (14)</span><span class="kv-v" id="mAtr">—</span></div>
      </div>

      <div class="box">
        <div class="box-label">Risk Management (ATR)</div>
        <div class="kv-row"><span class="kv-k">Stop-Loss</span><span class="kv-v sell-text" id="mSL">—</span></div>
        <div class="kv-row"><span class="kv-k">Target</span><span class="kv-v buy-text" id="mTarget">—</span></div>
        <div class="kv-row"><span class="kv-k">Risk : Reward</span><span class="kv-v" id="mRR">—</span></div>
      </div>

      <div class="box">
        <div class="box-label">Backtest (AI vs Market)</div>
        <div class="kv-row"><span class="kv-k">AI Strategy</span><span class="kv-v" id="btAI">—</span></div>
        <div class="kv-row"><span class="kv-k">Buy & Hold</span><span class="kv-v" id="btMkt">—</span></div>
        <div class="kv-row"><span class="kv-k">Accuracy</span><span class="kv-v" id="btAcc">—</span></div>
      </div>

      <div class="box">
        <div class="box-label">Paper Order Ticket</div>
        <label style="font-size:11px;color:var(--muted);">Quantity</label>
        <input class="order-input" id="qtyInput" type="number" value="10" min="1" />
        <div class="kv-row"><span class="kv-k">Est. Value</span><span class="kv-v" id="estValue">₹0</span></div>
        <div class="order-btns">
          <button class="btn btn-green" onclick="placeTrade('BUY')">BUY</button>
          <button class="btn btn-red" onclick="placeTrade('SELL')">SELL</button>
        </div>
        <button class="btn" style="width:100%;margin-top:8px;" onclick="resetAccount()">Reset ₹1L Balance</button>
        <button class="btn" style="width:100%;margin-top:8px;background:#d97706;" onclick="sendAngelOrder('BUY')">Angel One BUY (ROBO)</button>
      <div style="margin-top:12px;padding:10px;border:1px solid #334155;border-radius:8px;background:#0f172a;">
  <div style="font-size:12px;font-weight:700;margin-bottom:8px;color:#e2e8f0;">
    AUTO-BOT <span id="botState" style="color:#f87171;">OFF</span>
  </div>
  <div style="display:flex;gap:6px;margin-bottom:6px;">
    <input id="botQty" type="number" value="1" min="1" placeholder="Qty" style="width:50%;background:#1e293b;color:#fff;border:1px solid #334155;padding:4px 6px;border-radius:4px;">
    <input id="botProb" type="number" value="60" min="50" max="95" placeholder="Min %" style="width:50%;background:#1e293b;color:#fff;border:1px solid #334155;padding:4px 6px;border-radius:4px;">
  </div>
  <label style="font-size:11px;color:#94a3b8;display:flex;align-items:center;gap:6px;margin-bottom:8px;">
    <input id="botLiveMode" type="checkbox"> Live Mode (Real Money)
  </label>
  <div style="display:flex;gap:6px;">
    <button class="btn" style="flex:1;background:#16a34a;" onclick="toggleBot(true)">Start Bot</button>
    <button class="btn" style="flex:1;background:#dc2626;" onclick="toggleBot(false)">Stop Bot</button>
  </div>
  <div id="botLogs" style="margin-top:8px;font-size:10px;color:#cbd5e1;max-height:90px;overflow-y:auto;line-height:1.4;"></div>
</div>
      </div>
    </div>

  </div>

<script>
const WATCHLIST = [
  { sym: "^NSEI", name: "NIFTY 50", sub: "NSE Index" },
  { sym: "^NSEBANK", name: "BANK NIFTY", sub: "NSE Index" },
  { sym: "^BSESN", name: "SENSEX", sub: "BSE Index" },
  { sym: "^CNXIT", name: "NIFTY IT", sub: "NSE Index" },
  { sym: "RELIANCE.NS", name: "RELIANCE", sub: "Energy" },
  { sym: "TCS.NS", name: "TCS", sub: "Tata · IT" },
  { sym: "TATAMOTORS.NS", name: "TATAMOTORS", sub: "Tata · Auto" },
  { sym: "TATASTEEL.NS", name: "TATASTEEL", sub: "Tata · Metal" },
  { sym: "HDFCBANK.NS", name: "HDFCBANK", sub: "Banking" },
  { sym: "ICICIBANK.NS", name: "ICICIBANK", sub: "Banking" },
  { sym: "SBIN.NS", name: "SBIN", sub: "PSU Bank" },
  { sym: "INFY.NS", name: "INFY", sub: "IT" },
  { sym: "ITC.NS", name: "ITC", sub: "FMCG" },
  { sym: "BAJFINANCE.NS", name: "BAJFINANCE", sub: "NBFC" }
];

let currentData = null;
let chart = null, candleSeries = null, ema9Series = null, ema21Series = null;

function initChart() {
  const container = document.getElementById('tvChart');container.innerHTML = "";
  chart = LightweightCharts.createChart(container, {width: container.clientWidth,
    height: container.clientHeight || 380,
    layout: { background: { color: '#0b0e11' }, textColor: '#787b86' },
    grid: { vertLines: { color: '#1e222d' }, horzLines: { color: '#1e222d' } },
    crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
    rightPriceScale: { borderColor: '#2a2e39' },
    timeScale: { borderColor: '#2a2e39', timeVisible: true }
  });
  candleSeries = chart.addCandlestickSeries({
    upColor: '#089981', downColor: '#f23645',
    borderVisible: false, wickUpColor: '#089981', wickDownColor: '#f23645'
  });
  ema9Series = chart.addLineSeries({ color: '#26a69a', lineWidth: 1.5 });
  ema21Series = chart.addLineSeries({ color: '#f59e0b', lineWidth: 1.5 });

  window.addEventListener('resize', () => {
    chart.applyOptions({ width: container.clientWidth, height: container.clientHeight });
  });
}

function renderWatchlist(activeSym) {
  const wl = document.getElementById('watchlist');
  wl.innerHTML = "";
  WATCHLIST.forEach(item => {
    const div = document.createElement('div');
    div.className = 'wl-item' + (item.sym === activeSym ? ' active' : '');
    div.innerHTML = `<div><div class="wl-name">${item.name}</div><div class="wl-sub">${item.sub}</div></div><div class="wl-sub">${item.sym}</div>`;
    div.onclick = () => {
      document.getElementById('symbolInput').value = item.sym;
      analyze();
    };
    wl.appendChild(div);
  });
}

function switchTab(id, el) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  el.classList.add('active');
  document.getElementById('tab-' + id).classList.add('active');
}

function updateEstValue() {
  if (!currentData) return;
  const qty = parseInt(document.getElementById('qtyInput').value) || 0;
  document.getElementById('estValue').innerText = "₹" + (qty * currentData.latest_close).toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

document.getElementById('qtyInput').addEventListener('input', updateEstValue);

async function analyze() {
  const sym = document.getElementById('symbolInput').value.trim();
  if (!sym) return;
  renderWatchlist(sym);
  document.getElementById('statusMsg').innerText = "Loading " + sym + "...";

  try {
    const res = await fetch('/analyze/' + encodeURIComponent(sym));
    const data = await res.json();
    if (data.error) { document.getElementById('statusMsg').innerText = data.error; return; }
    currentData = data;
    document.getElementById('statusMsg').innerText = "";

    document.getElementById('tSym').innerText = data.symbol;
    document.getElementById('tPrice').innerText = "₹" + data.latest_close.toLocaleString('en-IN');
    document.getElementById('tMeta').innerText = "As of " + data.latest_date;
    document.getElementById('chartLabel').innerText = data.symbol + " · 1D Candles";

    const sig = document.getElementById('mSignal');
    sig.innerText = data.ai_signal;
    sig.className = 'sig-badge sig-' + data.ai_signal;
    document.getElementById('mProb').innerText = data.probability_up_percent + "%";
    document.getElementById('mRsi').innerText = data.latest_rsi_14;
    document.getElementById('mAtr').innerText = data.atr_14;

    document.getElementById('mSL').innerText = "₹" + data.risk_management.stop_loss;
    document.getElementById('mTarget').innerText = "₹" + data.risk_management.target;
    document.getElementById('mRR').innerText = data.risk_management.risk_reward;

    const bt = data.backtest_summary;
    document.getElementById('btAI').innerText = bt.ai_strategy_return_percent + "%";
    document.getElementById('btMkt').innerText = bt.market_return_percent + "%";
    document.getElementById('btAcc').innerText = bt.model_accuracy_percent + "% (" + bt.test_days + "d)";

    // Update TradingView Candles + EMAs
    if (data.chart_data.candles) {
      candleSeries.setData(data.chart_data.candles);
    }
    const ema9 = data.chart_data.dates.map((d, i) => ({ time: d, value: data.chart_data.ema9[i] }));
    const ema21 = data.chart_data.dates.map((d, i) => ({ time: d, value: data.chart_data.ema21[i] }));
    ema9Series.setData(ema9);
    ema21Series.setData(ema21);
    chart.priceScale('right').applyOptions({ autoScale: true });
 chart.timeScale().fitContent();

    // FII/DII
    const fiiBody = document.querySelector('#fiiTable tbody');
    fiiBody.innerHTML = "";
    if (Array.isArray(data.fii_dii_data)) {
      data.fii_dii_data.forEach(r => {
        fiiBody.innerHTML += `<tr><td>${r.category}</td><td>${r.date}</td><td>${r.buyValue}</td><td>${r.sellValue}</td><td>${r.netValue}</td></tr>`;
      });
    }

    updateEstValue();
    loadPortfolio();
  } catch (e) {
    document.getElementById('statusMsg').innerText = "Error: " + e;
  }
}

async function scanMarket() {
  switchTab('scanner', document.querySelectorAll('.tab')[1]);
  document.getElementById('statusMsg').innerText = "Scanning market...";
  const tbody = document.querySelector('#scanTable tbody');
  tbody.innerHTML = '<tr><td colspan="8" style="color:var(--muted);">Scanning... (15-25s)</td></tr>';
  try {
    const res = await fetch('/scan');
    const data = await res.json();
    document.getElementById('statusMsg').innerText = "Scan done";
    tbody.innerHTML = "";
    data.scanned_stocks.forEach(s => {
      const cls = s.signal === 'BUY' ? 'buy-text' : s.signal === 'SELL' ? 'sell-text' : 'hold-text';
      tbody.innerHTML += `<tr>
        <td><b>${s.symbol}</b></td><td>₹${s.price}</td><td>${s.rsi}</td>
        <td class="${cls}">${s.signal}</td><td>${s.prob_up}%</td>
        <td>₹${s.stop_loss}</td><td>₹${s.target}</td>
        <td><button class="btn" style="padding:3px 8px;font-size:11px;" onclick="document.getElementById('symbolInput').value='${s.symbol}';analyze();">Chart</button></td>
      </tr>`;
    });
  } catch (e) {
    document.getElementById('statusMsg').innerText = "Scan error";
  }
}

async function loadPortfolio() {
  const res = await fetch('/paper/portfolio');
  const data = await res.json();
  document.getElementById('capDisplay').innerText = "Cash: ₹" + data.capital.toLocaleString('en-IN');
  const tbody = document.querySelector('#tradesTable tbody');
  tbody.innerHTML = "";
  if (data.trades.length === 0) {
    tbody.innerHTML = '<tr><td colspan="8" style="color:var(--muted);">No trades yet. Use the Order Ticket on the right.</td></tr>';
    return;
  }
  data.trades.forEach(t => {
    tbody.innerHTML += `<tr><td>${t.time}</td><td>${t.symbol}</td><td class="${t.action==='BUY'?'buy-text':'sell-text'}">${t.action}</td><td>${t.qty}</td><td>₹${t.price}</td><td>₹${t.stop_loss}</td><td>₹${t.target}</td><td>₹${t.value}</td></tr>`;
  });
}

async function placeTrade(action) {
  if (!currentData) return;
  const qty = parseInt(document.getElementById('qtyInput').value) || 1;
  const res = await fetch('/paper/trade', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      symbol: currentData.symbol,
      action,
      price: currentData.latest_close,
      qty,
      stop_loss: currentData.risk_management.stop_loss,
      target: currentData.risk_management.target
    })
  });
  const result = await res.json();
  if (result.error) alert(result.error);
  loadPortfolio();
}

async function sendAngelOrder(action) {
  if (!currentData) return;
  const qty = parseInt(document.getElementById('qtyInput').value) || 1;
  const tokenMap = {
    "RELIANCE.NS": "2885", "TCS.NS": "11536", "HDFCBANK.NS": "1333",
    "INFY.NS": "1594", "ICICIBANK.NS": "4963", "SBIN.NS": "3045",
    "TATAMOTORS.NS": "3456", "ITC.NS": "1660", "BHARTIARTL.NS": "10604",
    "KOTAKBANK.NS": "1922"
  };
  const token = tokenMap[currentData.symbol.toUpperCase()];
  if (!token) {
    alert(`Token not mapped for ${currentData.symbol}. Please add it in symbol_tokens.py.`);
    return;
  }
  const res = await fetch('/angel/order', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      symbol_trading: currentData.symbol.replace('.NS', '-EQ'),
      symbol_token: token,
      action,
      qty,
      price: currentData.latest_close,
      stop_loss: currentData.risk_management.stop_loss,
      target: currentData.risk_management.target
    })
  });
  const data = await res.json();
  alert(JSON.stringify(data, null, 2));
}

async function toggleBot(start) {
  if (start) {
    const live = document.getElementById('botLiveMode').checked;
    if (live && !confirm("WARNING: Real Money Live Mode ON hai! Kya aap sach mein Auto-Bot start karna chahte hain?")) return;
    await fetch('/bot/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        live_mode: live,
        qty: parseInt(document.getElementById('botQty').value) || 1,
        min_prob: (parseInt(document.getElementById('botProb').value) || 60) / 100,
        max_daily_trades: 3
      })
    });
  } else {
    await fetch('/bot/stop', { method: 'POST' });
  }
  refreshBotStatus();
}

async function refreshBotStatus() {
  try {
    const res = await fetch('/bot/status');
    const st = await res.json();
    const el = document.getElementById('botState');
    if (el) {
      el.textContent = st.running ? (st.live_mode ? 'LIVE ON' : 'DRY-RUN ON') : 'OFF';
      el.style.color = st.running ? (st.live_mode ? '#fbbf24' : '#4ade80') : '#f87171';
    }
    const logEl = document.getElementById('botLogs');
    if (logEl) logEl.innerHTML = (st.logs || []).slice(0, 8).map(l => `<div>${l}</div>`).join('');
  } catch (e) {}
}

setInterval(refreshBotStatus, 5000);
refreshBotStatus();

async function resetAccount() {
  await fetch('/paper/reset', { method: 'POST' });
  loadPortfolio();
}

initChart();
renderWatchlist('^NSEI');
analyze();

function updateClock() {
  const now = new Date();
  const ist = now.toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour12: true });
  const h = now.getHours(), m = now.getMinutes();
  const mins = h * 60 + m;
  const isOpen = (mins >= 555 && mins <= 930) && now.getDay() !== 0 && now.getDay() !== 6;
  document.getElementById('liveClock').innerHTML =
    `${ist} IST · <span style="color:${isOpen ? '#4ade80' : '#f87171'}">${isOpen ? 'MARKET OPEN' : 'MARKET CLOSED'}</span>`;
}
setInterval(updateClock, 1000);
updateClock();

setInterval(() => { analyze(); }, 60000);
</script>
</body>
</html>
"""
@app.get("/app")
def serve_app():
    return FileResponse("static/app.html")
    import os
import pyotp
from SmartApi import SmartConnect

def get_angel_session():
    api_key = os.getenv("ANGEL_API_KEY")
    client_id = os.getenv("ANGEL_CLIENT_ID")
    mpin = os.getenv("ANGEL_MPIN")
    totp_secret = os.getenv("ANGEL_TOTP_SECRET")

    obj = SmartConnect(api_key=api_key)
    totp = pyotp.TOTP(totp_secret).now()
    data = obj.generateSession(client_id, mpin, totp)
    if not data.get("status"):
        raise Exception(f"SmartAPI login failed: {data.get('message')}")
    return obj

@app.get("/api/live/ltp")
def get_live_ltp(exchange: str = "NSE", symbol: str = "RELIANCE-EQ", token: str = "2885"):
    try:
        obj = get_angel_session()
        res = obj.ltpData(exchange, symbol, token)
        return {"ok": True, "data": res.get("data", {})}
    except Exception as e:
        return {"ok": False, "error": str(e)}
