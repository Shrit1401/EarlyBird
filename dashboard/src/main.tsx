import React from "react";
import ReactDOM from "react-dom/client";
import { Activity, AlertTriangle, BarChart3, BookOpen, CircleDollarSign, Database, Info, LayoutDashboard, LineChart, Play, RefreshCw, ShieldCheck, Sparkles, Target, WalletCards } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart as ReLineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { TabsList, TabsTrigger } from "@/components/ui/tabs";
import { HelpTip } from "@/components/ui/tooltip";
import { money, pct } from "@/lib/utils";
import "./styles.css";

type Summary = {
  best_backtest?: Record<string, number | string>;
  paper?: Record<string, number | string>;
  signal_count: number;
  unique_tickers: number;
  data_health: Record<string, number>;
};

type BacktestResult = {
  cutoff: number;
  total_return_pct: number;
  final_value: number;
  positions: number;
  win_rate_pct: number;
  avg_trade_return_pct: number;
  spy_return_pct?: number;
  qqq_return_pct?: number;
  iwm_return_pct?: number;
};

type Trade = {
  ticker: string;
  cutoff: number;
  signal_score: number;
  entry_price?: number;
  exit_price?: number;
  return_pct?: number;
  pnl?: number;
  status?: string;
  company_name?: string;
  is_complete?: boolean;
};

type Signal = {
  ticker: string;
  signal_score: number;
  company_name?: string;
  recipient_name?: string;
  award_amount?: number;
  market_cap?: number;
  contract_quality_label?: string;
  reasons?: string;
};

type ApiState = {
  summary: Summary | null;
  backtest: { results: BacktestResult[]; equity: Record<string, number | string>[] };
  trades: Trade[];
  paper: { portfolio: Record<string, number | string>[]; trades: Trade[]; equity: Record<string, number | string>[] };
  signals: Signal[];
  health: { summary: Record<string, number>; warnings: string[] };
};

const initialState: ApiState = {
  summary: null,
  backtest: { results: [], equity: [] },
  trades: [],
  paper: { portfolio: [], trades: [], equity: [] },
  signals: [],
  health: { summary: {}, warnings: [] }
};

async function getJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

function MetricCard({ icon, label, value, note, help, tone = "neutral" }: { icon: React.ReactNode; label: string; value: string; note: string; help: string; tone?: "neutral" | "good" | "bad" | "warn" }) {
  return (
    <Card className="metric-card">
      <CardContent>
        <div className={`metric-icon ${tone}`}>{icon}</div>
        <span className="metric-label">{label}<HelpTip label={help} /></span>
        <strong className={`metric-value ${tone}`}>{value}</strong>
        <small>{note}</small>
      </CardContent>
    </Card>
  );
}

function SectionTitle({ icon, title, text, help }: { icon: React.ReactNode; title: string; text: string; help?: string }) {
  return (
    <div className="section-title">
      <div className="section-icon">{icon}</div>
      <div>
        <h2>{title}{help ? <HelpTip label={help} /> : null}</h2>
        <p>{text}</p>
      </div>
    </div>
  );
}

function PlainCard({ title, text, icon }: { title: string; text: string; icon: React.ReactNode }) {
  return (
    <Card className="plain-card">
      <CardContent>
        <div className="plain-icon">{icon}</div>
        <strong>{title}</strong>
        <p>{text}</p>
      </CardContent>
    </Card>
  );
}

function MiniSparkline({ color = "#0f8a4b" }: { color?: string }) {
  return (
    <svg className="mini-sparkline" viewBox="0 0 160 54" role="img" aria-label="small trend chart">
      <defs>
        <linearGradient id={`spark-${color.replace("#", "")}`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity=".22" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d="M2 40 C 18 34, 24 26, 39 30 S 63 47, 79 28 S 105 13, 119 22 S 143 39, 158 10" fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" />
      <path d="M2 40 C 18 34, 24 26, 39 30 S 63 47, 79 28 S 105 13, 119 22 S 143 39, 158 10 L158 54 L2 54 Z" fill={`url(#spark-${color.replace("#", "")})`} />
    </svg>
  );
}

function App() {
  const [state, setState] = React.useState<ApiState>(initialState);
  const [loading, setLoading] = React.useState(true);
  const [running, setRunning] = React.useState("");
  const [error, setError] = React.useState("");
  const [activeTab, setActiveTab] = React.useState("overview");

  const load = React.useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [summary, backtest, tradePayload, paper, signalPayload, health] = await Promise.all([
        getJson<Summary>("/api/summary"),
        getJson<ApiState["backtest"]>("/api/backtest"),
        getJson<{ trades: Trade[] }>("/api/backtest/trades"),
        getJson<ApiState["paper"]>("/api/paper"),
        getJson<{ signals: Signal[] }>("/api/signals"),
        getJson<ApiState["health"]>("/api/data-health")
      ]);
      setState({ summary, backtest, trades: tradePayload.trades, paper, signals: signalPayload.signals, health });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    load();
  }, [load]);

  async function run(kind: "backtest" | "paper") {
    setRunning(kind);
    setError("");
    try {
      const url = kind === "backtest" ? "/api/backtest/run?cutoffs=30,35,40,50,60,70&hold_days=10&stop_loss_pct=8" : "/api/paper/run?cash=10000&cutoff=35&hold_days=10&stop_loss_pct=8";
      await fetch(url, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Run failed.");
    } finally {
      setRunning("");
    }
  }

  const best = state.summary?.best_backtest ?? {};
  const paper = state.paper.portfolio[0] ?? state.summary?.paper ?? {};
  const tradeByTicker = [...state.trades]
    .filter((t) => t.return_pct !== undefined && t.return_pct !== null)
    .reduce<Record<string, Trade>>((acc, trade) => {
      const current = acc[trade.ticker];
      if (!current || Math.abs(Number(trade.return_pct)) > Math.abs(Number(current.return_pct))) {
        acc[trade.ticker] = trade;
      }
      return acc;
    }, {});
  const uniqueTrades = Object.values(tradeByTicker);
  const topTrades = [...uniqueTrades].filter((trade) => Number(trade.return_pct) > 0).sort((a, b) => Number(b.return_pct) - Number(a.return_pct)).slice(0, 6);
  const worstTrades = [...uniqueTrades].filter((trade) => Number(trade.return_pct) < 0).sort((a, b) => Number(a.return_pct) - Number(b.return_pct)).slice(0, 6);
  const uniqueSignals = [...state.signals].sort((a, b) => Number(b.signal_score) - Number(a.signal_score)).filter((signal, index, arr) => arr.findIndex((x) => x.ticker === signal.ticker) === index);
  const paperTrades = state.paper.trades;
  const winningPaper = paperTrades.filter((trade) => Number(trade.pnl ?? 0) > 0);
  const losingPaper = paperTrades.filter((trade) => Number(trade.pnl ?? 0) < 0);
  const bestPaper = [...paperTrades].sort((a, b) => Number(b.return_pct ?? 0) - Number(a.return_pct ?? 0))[0];
  const worstPaper = [...paperTrades].sort((a, b) => Number(a.return_pct ?? 0) - Number(b.return_pct ?? 0))[0];
  const navItems = [
    ["overview", "Dashboard"],
    ["backtest", "Analytics"],
    ["paper", "Paper Trades"],
    ["signals", "Signals"],
    ["health", "Health"],
    ["learn", "Learn"]
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><span /></div>
          <strong>EarlyBird</strong>
        </div>
        <TabsList className="side-nav">
          {navItems.map(([id, label]) => (
            <TabsTrigger key={id} active={activeTab === id} onClick={() => setActiveTab(id)}>
              {id === "overview" ? <LayoutDashboard size={17} /> : null}
              {id === "backtest" ? <LineChart size={17} /> : null}
              {id === "paper" ? <WalletCards size={17} /> : null}
              {id === "signals" ? <Activity size={17} /> : null}
              {id === "health" ? <ShieldCheck size={17} /> : null}
              {id === "learn" ? <BookOpen size={17} /> : null}
              {label}
            </TabsTrigger>
          ))}
        </TabsList>
        <div className="side-note">
          <Badge>balanced aggressive</Badge>
          <p>Cutoff 35, hold 10 days, simulated 8% stop-loss. Paper money only.</p>
        </div>
      </aside>

      <main className="dashboard-main">
      <header className="topbar">
        <div>
          <p className="kicker">Government contract signal lab</p>
          <h1>Good morning, EarlyBird</h1>
          <p>Balanced-aggressive paper trading using real market data. No real orders are placed.</p>
        </div>
        <div className="hero-actions top-actions">
          <Button onClick={load} disabled={loading || Boolean(running)}>
            <RefreshCw size={16} /> Refresh
          </Button>
          <Button onClick={() => run("backtest")} disabled={Boolean(running)}>
            <Play size={16} /> {running === "backtest" ? "Running..." : "Run backtest"}
          </Button>
          <Button onClick={() => run("paper")} disabled={Boolean(running)}>
            <WalletCards size={16} /> {running === "paper" ? "Running..." : "Run paper"}
          </Button>
        </div>
      </header>

      {error ? <div className="error"><AlertTriangle size={18} /> {error}. Start the API with <code>.venv/bin/python -m earlybird.api</code>.</div> : null}
      {loading ? <div className="loading">Loading EarlyBird data...</div> : null}

      {(activeTab === "overview" || activeTab === "backtest" || activeTab === "paper") && (
        <section className="metrics-grid">
          <MetricCard icon={<CircleDollarSign size={20} />} label="Fake account value" value={money(Number(paper.portfolio_value ?? 10000))} note={`${pct(Number(paper.total_return_pct ?? 0))} total return`} help="This is fake money only. It shows what the paper account would be worth, not real cash." tone={Number(paper.total_return_pct ?? 0) >= 0 ? "good" : "bad"} />
          <MetricCard icon={<BarChart3 size={20} />} label="Best cutoff" value={best.cutoff ? String(best.cutoff) : "-"} note={`${pct(Number(best.total_return_pct ?? 0))} in backtest`} help="A cutoff is the minimum signal score needed before the fake strategy buys. Paper mode now uses cutoff 35 to be a little more aggressive." tone={Number(best.total_return_pct ?? 0) >= 0 ? "good" : "bad"} />
          <MetricCard icon={<Activity size={20} />} label="Current signals" value={String(state.summary?.signal_count ?? 0)} note={`${state.summary?.unique_tickers ?? 0} unique tickers`} help="Signals are companies the system found. Unique tickers means duplicate awards for the same stock are counted once." />
          <MetricCard icon={<Target size={20} />} label="Risk mode" value="35 / 8%" note="cutoff / stop-loss" help="Cutoff 35 buys more signals than 40. The 8% stop-loss is simulated, so bad paper trades can be cut in the test." tone="warn" />
        </section>
      )}

      {activeTab === "overview" && (
        <section>
          <SectionTitle icon={<Sparkles size={20} />} title="Trade stats right now" text="Simple readout of how the fake trades are going." help="This section uses the paper-trade rows. It is fake money, but real price data." />
          <div className="trade-stats-grid">
            <Card className="balance-card">
              <CardContent>
                <div className="stat-topline">
                  <div>
                    <span className="metric-label">Paper balance <HelpTip label="Fake account value using real stock prices. It is not real cash." /></span>
                    <strong className={`hero-number ${Number(paper.total_return_pct ?? 0) >= 0 ? "good-text" : "bad-text"}`}>{money(Number(paper.portfolio_value ?? 10000))}</strong>
                    <small className={Number(paper.total_return_pct ?? 0) >= 0 ? "good-text" : "bad-text"}>{pct(Number(paper.total_return_pct ?? 0))} total return</small>
                  </div>
                  <MiniSparkline color={Number(paper.total_return_pct ?? 0) >= 0 ? "#0f8a4b" : "#c43d21"} />
                </div>
                <div className="balance-pills">
                  <Badge>{paperTrades.length} fake buys</Badge>
                  <Badge>{winningPaper.length} winning</Badge>
                  <Badge>{losingPaper.length} losing</Badge>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <span className="metric-label">Best open trade</span>
                <strong className="trade-symbol">{bestPaper?.ticker ?? "-"}</strong>
                <p className="muted">{bestPaper ? `${pct(bestPaper.return_pct)} return, ${money(bestPaper.pnl)} fake P/L` : "No paper trades yet."}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <span className="metric-label">Worst open trade</span>
                <strong className="trade-symbol">{worstPaper?.ticker ?? "-"}</strong>
                <p className="muted">{worstPaper ? `${pct(worstPaper.return_pct)} return, ${money(worstPaper.pnl)} fake P/L` : "No paper trades yet."}</p>
              </CardContent>
            </Card>
          </div>
          <div className="trade-strip">
            {paperTrades.map((trade) => (
              <div className="trade-chip" key={`${trade.ticker}-${trade.entry_price}`}>
                <div>
                  <strong>{trade.ticker}</strong>
                  <span>{money(trade.entry_price)} → {money(trade.exit_price)}</span>
                </div>
                <b className={Number(trade.return_pct ?? 0) >= 0 ? "good-text" : "bad-text"}>{pct(trade.return_pct)}</b>
              </div>
            ))}
            {!paperTrades.length ? <div className="trade-chip"><span>No paper trades yet. Run paper to start the fake account.</span></div> : null}
          </div>
          <div className="plain-grid compact">
            <PlainCard icon={<WalletCards size={18} />} title="Fake money only" text="No broker is connected. These are practice trades." />
            <PlainCard icon={<Play size={18} />} title="Balanced-aggressive mode" text="Cutoff 35 buys more ideas than 40, but avoids the weakest signals." />
            <PlainCard icon={<ShieldCheck size={18} />} title="Losses are watched" text="The simulation uses an 8% stop-loss on paper trades." />
          </div>
          <div className="overview-analytics">
            <Card>
              <CardHeader>
                <CardTitle>Which setting made money? <HelpTip label="Each bar is a different minimum score. Higher bars mean that rule made more fake money in the old test." /></CardTitle>
                <CardDescription>Backtest return by cutoff. Simple version: green is good.</CardDescription>
              </CardHeader>
              <CardContent className="mini-chart">
                <ResponsiveContainer width="100%" height={230}>
                  <BarChart data={state.backtest.results}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="cutoff" />
                    <YAxis tickFormatter={(v) => `${v}%`} />
                    <Tooltip formatter={(v) => pct(Number(v))} />
                    <Bar dataKey="total_return_pct" radius={[6, 6, 0, 0]}>
                      {state.backtest.results.map((r) => <Cell key={r.cutoff} fill={r.total_return_pct >= 0 ? "#0f8a4b" : "#c43d21"} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>How each fake trade is doing <HelpTip label="This shows fake dollar profit or loss for each paper trade. It uses real market prices." /></CardTitle>
                <CardDescription>Paper profit/loss by ticker.</CardDescription>
              </CardHeader>
              <CardContent className="mini-chart">
                <ResponsiveContainer width="100%" height={230}>
                  <BarChart data={paperTrades}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="ticker" />
                    <YAxis tickFormatter={(v) => `$${Math.round(Number(v))}`} />
                    <Tooltip formatter={(v) => money(Number(v))} />
                    <Bar dataKey="pnl" radius={[6, 6, 0, 0]}>
                      {paperTrades.map((r) => <Cell key={r.ticker} fill={Number(r.pnl ?? 0) >= 0 ? "#0f8a4b" : "#c43d21"} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>
          <div className="market-compare">
            <Card>
              <CardContent>
                <span className="metric-label">Easy read</span>
                <strong>{Number(paper.total_return_pct ?? 0) >= 0 ? "Paper account is up" : "Paper account is down"}</strong>
                <p className="muted">The fake account is {pct(Number(paper.total_return_pct ?? 0))}. This is practice money, using real prices.</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <span className="metric-label">Best backtest rule</span>
                <strong>Cutoff {best.cutoff ?? "-"}</strong>
                <p className="muted">This rule did best in the saved test: {pct(Number(best.total_return_pct ?? 0))}.</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <span className="metric-label">What to watch</span>
                <strong>{losingPaper.length ? `${losingPaper.length} loser` : "No losers"}</strong>
                <p className="muted">{losingPaper.length ? "Check the red trade before trusting the strategy too much." : "No losing paper trades right now."}</p>
              </CardContent>
            </Card>
          </div>
        </section>
      )}

      {activeTab === "backtest" && (
      <section>
        <SectionTitle icon={<LineChart size={20} />} title="Backtest: which score cutoff worked?" text="This buys one position per ticker and compares cutoffs 30, 35, 40, 50, 60, and 70." help="A backtest looks backward. It asks: if we had followed this rule in the past, would fake money have gone up or down?" />
        <div className="explain-strip">
          <div>
            <strong>Run backtest <HelpTip label="This does not buy anything. It only recalculates old what-if results." /></strong>
            <p>It looks backward. It asks: “If I had bought the May 12 signals, and sold after 10 trading days, which score cutoff would have made fake money?” It does not place trades.</p>
          </div>
          <div>
            <strong>Score cutoff <HelpTip label="A stock needs a signal score at or above this number before the fake strategy buys it." /></strong>
            <p>It updates the fake account. It uses $10,000 paper money, buys the current cutoff-35 signals, and tracks whether those fake positions are up or down.</p>
          </div>
        </div>
        <div className="chart-grid">
          <Card>
            <CardHeader>
              <CardTitle>Cutoff returns</CardTitle>
              <CardDescription>Higher is better. Empty cutoffs mean no stocks passed.</CardDescription>
            </CardHeader>
            <CardContent className="chart">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={state.backtest.results}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="cutoff" />
                  <YAxis tickFormatter={(v) => `${v}%`} />
                  <Tooltip formatter={(v) => pct(Number(v))} />
                  <Bar dataKey="total_return_pct" radius={[6, 6, 0, 0]}>
                    {state.backtest.results.map((r) => <Cell key={r.cutoff} fill={r.total_return_pct >= 0 ? "#0f8a4b" : "#c43d21"} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Portfolio value by cutoff</CardTitle>
              <CardDescription>Starts from fake $10,000.</CardDescription>
            </CardHeader>
            <CardContent className="chart">
              <ResponsiveContainer width="100%" height={280}>
                <ReLineChart data={state.backtest.results}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="cutoff" />
                  <YAxis domain={["dataMin - 100", "dataMax + 100"]} tickFormatter={(v) => `$${Math.round(Number(v) / 1000)}k`} />
                  <Tooltip formatter={(v) => money(Number(v))} />
                  <Line type="monotone" dataKey="final_value" stroke="#1f66e5" strokeWidth={3} dot={{ r: 5 }} />
                </ReLineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>
        <div className="table-wrap">
          <Table>
            <TableHeader>
              <TableRow><TableHead>Cutoff <HelpTip label="Minimum score needed to buy in the what-if test." /></TableHead><TableHead>Positions <HelpTip label="How many unique stocks were bought. Duplicate awards do not count twice." /></TableHead><TableHead>Return <HelpTip label="How much the fake basket gained or lost." /></TableHead><TableHead>Win rate <HelpTip label="Percent of trades that made money." /></TableHead><TableHead>Avg trade <HelpTip label="Average gain or loss per stock." /></TableHead><TableHead>SPY <HelpTip label="Broad market ETF benchmark. We compare against it to see if EarlyBird actually added value." /></TableHead><TableHead>QQQ</TableHead><TableHead>IWM</TableHead></TableRow>
            </TableHeader>
            <TableBody>
              {state.backtest.results.map((r) => (
                <TableRow key={r.cutoff}>
                  <TableCell>{r.cutoff}</TableCell><TableCell>{r.positions}</TableCell><TableCell className={r.total_return_pct >= 0 ? "good-text" : "bad-text"}>{pct(r.total_return_pct)}</TableCell><TableCell>{pct(r.win_rate_pct)}</TableCell><TableCell>{pct(r.avg_trade_return_pct)}</TableCell><TableCell>{pct(r.spy_return_pct)}</TableCell><TableCell>{pct(r.qqq_return_pct)}</TableCell><TableCell>{pct(r.iwm_return_pct)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </section>
      )}

      {activeTab === "paper" && (
      <section>
        <SectionTitle icon={<WalletCards size={20} />} title="Paper portfolio" text="This is the fake-money account. It buys cutoff-35 signals with simulated risk control." help="Paper trading means practice trading. It tracks fake profit/loss using market prices, but no broker is involved." />
        <div className="table-wrap">
          <Table>
            <TableHeader><TableRow><TableHead>Ticker <HelpTip label="The stock symbol." /></TableHead><TableHead>Status <HelpTip label="Open means the fake position is still being tracked. Closed means the pretend holding period ended." /></TableHead><TableHead>Entry <HelpTip label="The fake buy price." /></TableHead><TableHead>Latest price <HelpTip label="The latest price used to value the fake trade." /></TableHead><TableHead>P/L <HelpTip label="Profit or loss in fake dollars." /></TableHead><TableHead>Return <HelpTip label="Profit or loss as a percent." /></TableHead></TableRow></TableHeader>
            <TableBody>
              {state.paper.trades.map((t, idx) => (
                <TableRow key={`${t.ticker}-${idx}`}>
                  <TableCell>{t.ticker}</TableCell><TableCell><Badge>{t.status ?? (t.is_complete ? "closed" : "open")}</Badge></TableCell><TableCell>{money(t.entry_price)}</TableCell><TableCell>{money(t.exit_price)}</TableCell><TableCell className={Number(t.pnl ?? 0) >= 0 ? "good-text" : "bad-text"}>{money(t.pnl)}</TableCell><TableCell className={Number(t.return_pct ?? 0) >= 0 ? "good-text" : "bad-text"}>{pct(t.return_pct)}</TableCell>
                </TableRow>
              ))}
              {!state.paper.trades.length ? <TableRow><TableCell colSpan={6}>No paper trades yet. Run the paper portfolio.</TableCell></TableRow> : null}
            </TableBody>
          </Table>
        </div>
      </section>
      )}

      {activeTab === "paper" && (
      <section>
        <SectionTitle icon={<ShieldCheck size={20} />} title="Winners, losers, and lessons" text="The dashboard keeps the good and bad trades visible so we do not fool ourselves." help="This is not a recommendation list. It is a learning list showing which fake trades worked and which hurt." />
        <div className="two-col">
          <Card>
            <CardHeader><CardTitle>Best trades</CardTitle><CardDescription>What worked.</CardDescription></CardHeader>
            <CardContent>
              {topTrades.map((t) => <div className="trade-row" key={`${t.cutoff}-${t.ticker}-best`}><span>{t.ticker}</span><strong className="good-text">{pct(t.return_pct)}</strong></div>)}
              {!topTrades.length ? <p className="muted">No winning trades in this test yet.</p> : null}
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Worst trades</CardTitle><CardDescription>What hurt the basket.</CardDescription></CardHeader>
            <CardContent>
              {worstTrades.map((t) => <div className="trade-row" key={`${t.cutoff}-${t.ticker}-worst`}><span>{t.ticker}</span><strong className={Number(t.return_pct ?? 0) >= 0 ? "good-text" : "bad-text"}>{pct(t.return_pct)}</strong></div>)}
              {!worstTrades.length ? <p className="muted">No losing trades in this test yet.</p> : null}
            </CardContent>
          </Card>
        </div>
      </section>
      )}

      {activeTab === "signals" && (
      <section>
        <SectionTitle icon={<Activity size={20} />} title="Signals" text="One row per ticker, sorted by score. This avoids counting SAIC many times just because it has many awards." help="Signals are possible stock ideas found from contract data. They are not automatically real-money buys." />
        <div className="signal-grid">
          {uniqueSignals.map((s) => (
            <Card key={s.ticker} className="signal-card">
              <CardHeader>
                <div className="signal-head"><CardTitle>{s.ticker}</CardTitle><Badge>{s.signal_score}</Badge></div>
                <CardDescription>{s.company_name || s.recipient_name || "Unknown company"}</CardDescription>
              </CardHeader>
              <CardContent>
                <p><strong>{money(s.award_amount)}</strong> award</p>
                <p className="muted">{s.contract_quality_label || "unknown"} · {s.reasons || "No plain-English reason saved yet."}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>
      )}

      {activeTab === "health" && (
      <section>
        <SectionTitle icon={<AlertTriangle size={20} />} title="Data health" text="Things that can make the results lie if we ignore them." help="This protects you from trusting bad CSV state, missing prices, or stale review decisions." />
        <div className="warning-list">
          {state.health.warnings.map((w) => <div className="warning" key={w}><AlertTriangle size={16} /> {w}</div>)}
          {!state.health.warnings.length ? <div className="ok"><ShieldCheck size={16} /> No active stale-review warning. Old review rows are archived and cannot affect trades.</div> : null}
        </div>
      </section>
      )}

      {activeTab === "learn" && (
        <section>
          <SectionTitle icon={<BookOpen size={20} />} title="Tiny finance dictionary" text="Plain English for the words on this page." help="Use this when a number looks mysterious." />
          <div className="learn-grid">
            <PlainCard icon={<Info size={18} />} title="Backtest" text="A what-if test on old data. It does not trade. It only asks whether a rule would have worked." />
            <PlainCard icon={<WalletCards size={18} />} title="Paper trade" text="A fake trade. It tracks practice money so we can learn without risking real money." />
            <PlainCard icon={<BarChart3 size={18} />} title="Cutoff" text="The minimum score a stock needs before the fake system buys it." />
            <PlainCard icon={<Activity size={18} />} title="Signal" text="A stock idea found by the contract scanner. A signal is not the same as a safe buy." />
            <PlainCard icon={<CircleDollarSign size={18} />} title="P/L" text="Profit or loss. Green means fake money went up. Red means fake money went down." />
            <PlainCard icon={<Database size={18} />} title="Data health" text="A check that tells us whether old rows or missing prices could make the dashboard misleading." />
          </div>
        </section>
      )}
      </main>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(<App />);
