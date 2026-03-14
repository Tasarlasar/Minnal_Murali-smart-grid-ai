import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box, Container, Grid, Paper, Typography, Chip, Divider,
  Table, TableBody, TableCell, TableHead, TableRow, TableContainer,
} from '@mui/material';
import {
  AreaChart, Area, LineChart, Line, BarChart, Bar, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine, ReferenceBand,
} from 'recharts';
import BoltIcon from '@mui/icons-material/Bolt';
import WarningAmberIcon from '@mui/icons-material/WarningAmber';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import SmartToyIcon from '@mui/icons-material/SmartToy';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import TrendingDownIcon from '@mui/icons-material/TrendingDown';

const WS_URL      = 'ws://localhost:8000/ws/monitor';
const API_URL     = 'http://localhost:8000';
const MAX_HISTORY = 60;

// MW thresholds derived from risk model: risk% × 73,410 MW
const MW = { MODERATE: 44046, HIGH: 55058, CRITICAL: 66069 };

const STABILITY = {
  STABLE:   { label: 'STABLE',   color: '#27ae60', bg: '#eafaf1', min: 80 },
  WATCH:    { label: 'WATCH',    color: '#f39c12', bg: '#fef9e7', min: 60 },
  UNSTABLE: { label: 'UNSTABLE', color: '#e67e22', bg: '#fdf2e9', min: 40 },
  CRITICAL: { label: 'CRITICAL', color: '#e74c3c', bg: '#fdedec', min: 0  },
};

function stabilityBand(score) {
  if (score >= 80) return STABILITY.STABLE;
  if (score >= 60) return STABILITY.WATCH;
  if (score >= 40) return STABILITY.UNSTABLE;
  return STABILITY.CRITICAL;
}

// ── Small reusable components ─────────────────────────────────────────────────
function MetricTile({ label, value, unit, color = '#1976d2' }) {
  return (
    <Paper sx={{ p: 1.5, textAlign: 'center', borderTop: `3px solid ${color}` }}>
      <Typography variant="caption" color="text.secondary" display="block">{label}</Typography>
      <Typography variant="h6" fontWeight="bold" sx={{ color }}>
        {typeof value === 'number'
          ? value.toLocaleString(undefined, { maximumFractionDigits: 1 })
          : (value ?? '—')}
      </Typography>
      {unit && <Typography variant="caption" color="text.secondary">{unit}</Typography>}
    </Paper>
  );
}

function SectionHeader({ children }) {
  return (
    <Typography variant="overline" color="text.secondary"
      sx={{ letterSpacing: 2, fontSize: 11, mb: 1, display: 'block' }}>
      {children}
    </Typography>
  );
}

// ── Layer 1: Grid Status Banner ───────────────────────────────────────────────
function StatusBanner({ latest }) {
  if (!latest) {
    return (
      <Paper sx={{ p: 3, textAlign: 'center', bgcolor: '#f5f5f5' }}>
        <Typography color="text.secondary">Waiting for simulation data…</Typography>
      </Paper>
    );
  }

  const score = latest.stability_score ?? (100 - (latest.risk_score || 0));
  const band  = stabilityBand(score);

  return (
    <Paper sx={{ p: 2.5, bgcolor: band.bg, border: `2px solid ${band.color}` }}>
      <Grid container alignItems="center" spacing={2}>
        {/* Status + score */}
        <Grid item xs={12} md={3}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Box sx={{ color: band.color, display: 'flex' }}>
              {score >= 60 ? <CheckCircleIcon sx={{ fontSize: 40 }} />
                           : <BoltIcon sx={{ fontSize: 40 }} />}
            </Box>
            <Box>
              <Typography variant="caption" color="text.secondary">GRID STATUS</Typography>
              <Typography variant="h5" fontWeight="bold" sx={{ color: band.color, lineHeight: 1 }}>
                {band.label}
              </Typography>
            </Box>
          </Box>
        </Grid>

        {/* Stability score gauge */}
        <Grid item xs={12} md={3}>
          <Typography variant="caption" color="text.secondary">Stability Score</Typography>
          <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 0.5 }}>
            <Typography variant="h4" fontWeight="bold" sx={{ color: band.color }}>
              {score.toFixed(0)}
            </Typography>
            <Typography variant="body2" color="text.secondary">/ 100</Typography>
          </Box>
          <Box sx={{ height: 6, bgcolor: '#ddd', borderRadius: 3, mt: 0.5 }}>
            <Box sx={{
              height: '100%', borderRadius: 3,
              width: `${score}%`, bgcolor: band.color,
              transition: 'width 0.6s ease',
            }} />
          </Box>
        </Grid>

        {/* Primary cause */}
        <Grid item xs={12} md={3}>
          <Typography variant="caption" color="text.secondary">Primary Cause</Typography>
          <Typography variant="body1" fontWeight="bold">
            {latest.primary_cause || 'Normal Operation'}
          </Typography>
          {latest.causes?.slice(1, 3).map((c, i) => (
            <Typography key={i} variant="caption" color="text.secondary" display="block">
              + {c.cause}
            </Typography>
          ))}
        </Grid>

        {/* Agent response */}
        <Grid item xs={12} md={3}>
          <Typography variant="caption" color="text.secondary">Autonomous Response</Typography>
          {latest.agent_action && latest.agent_action !== 'no_action' ? (
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mt: 0.3 }}>
              <SmartToyIcon sx={{ color: '#2980b9', fontSize: 18 }} />
              <Typography variant="body1" fontWeight="bold" sx={{ color: '#2980b9' }}>
                {latest.agent_action.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}
              </Typography>
            </Box>
          ) : (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.3 }}>
              Monitoring — no action needed
            </Typography>
          )}
        </Grid>
      </Grid>
    </Paper>
  );
}

// ── Layer 2: Forecast Panel ───────────────────────────────────────────────────
function ForecastPanel({ history, forecast }) {
  // Merge past (last 12 steps) + forecast into one timeline
  const past = history.slice(-12).map(h => ({
    label: `${h.step}`,
    stress: h.grid_stress,
    type: 'actual',
  }));

  const future = (forecast || []).map(f => ({
    label: `+${f.minutes_ahead}m`,
    forecast: f.predicted_stress,
    type: 'forecast',
  }));

  const combined = [
    ...past,
    // bridge point
    past.length > 0
      ? { label: 'now', stress: past[past.length - 1]?.stress, forecast: past[past.length - 1]?.stress }
      : null,
    ...future,
  ].filter(Boolean);

  return (
    <Paper sx={{ p: 2 }}>
      <SectionHeader>Layer 2 — 1-Hour Forecast</SectionHeader>
      <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
        Past (actual) → Predicted grid stress. Each forecast step = 5 minutes.
      </Typography>
      <ResponsiveContainer width="100%" height={220}>
        <AreaChart data={combined} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="actualGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#3498db" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#3498db" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="forecastGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#8e44ad" stopOpacity={0.25} />
              <stop offset="95%" stopColor="#8e44ad" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
          <XAxis dataKey="label" tick={{ fontSize: 10 }} />
          <YAxis tick={{ fontSize: 10 }} domain={['auto', 'auto']} />
          <Tooltip formatter={(v, n) => [`${v?.toLocaleString()} MW`, n]} />
          <ReferenceLine y={MW.MODERATE} stroke="#f39c12" strokeDasharray="4 4"
            label={{ value: 'WATCH', fontSize: 9, fill: '#f39c12' }} />
          <ReferenceLine y={MW.HIGH} stroke="#e67e22" strokeDasharray="4 4"
            label={{ value: 'UNSTABLE', fontSize: 9, fill: '#e67e22' }} />
          <ReferenceLine y={MW.CRITICAL} stroke="#e74c3c" strokeDasharray="4 4"
            label={{ value: 'CRITICAL', fontSize: 9, fill: '#e74c3c' }} />
          <Area type="monotone" dataKey="stress"    stroke="#3498db" fill="url(#actualGrad)"
            strokeWidth={2} dot={false} name="Actual" connectNulls />
          <Area type="monotone" dataKey="forecast"  stroke="#8e44ad" fill="url(#forecastGrad)"
            strokeWidth={2} dot={false} strokeDasharray="5 3" name="Forecast" connectNulls />
        </AreaChart>
      </ResponsiveContainer>
    </Paper>
  );
}

// ── Agent Decision Panel ──────────────────────────────────────────────────────
function AgentPanel({ latest }) {
  const plan = latest?.agent_plan;
  const action = latest?.agent_action;
  const reasoning = latest?.action_reasoning;

  return (
    <Paper sx={{ p: 2, height: '100%' }}>
      <SectionHeader>Agent Decision</SectionHeader>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1.5 }}>
        <SmartToyIcon sx={{ color: '#2980b9' }} />
        <Typography variant="subtitle2" fontWeight="bold">
          {action && action !== 'no_action'
            ? action.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
            : 'Monitoring — Grid Stable'}
        </Typography>
      </Box>

      {reasoning && (
        <Box sx={{ bgcolor: '#f8f9fa', borderRadius: 1, p: 1.5, mb: 1.5,
                   borderLeft: '3px solid #2980b9' }}>
          <Typography variant="caption" color="text.secondary" display="block">Reasoning</Typography>
          <Typography variant="body2">{reasoning}</Typography>
        </Box>
      )}

      {plan && (
        <>
          <Divider sx={{ my: 1 }} />
          <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 0.5 }}>
            Expected Impact
          </Typography>
          <Box sx={{ display: 'flex', gap: 2 }}>
            <Box>
              <Typography variant="caption" color="text.secondary">Stress ↓</Typography>
              <Typography variant="body2" fontWeight="bold" color="success.main">
                {plan.expected_stress_reduction?.toLocaleString()} MW
              </Typography>
            </Box>
            <Box>
              <Typography variant="caption" color="text.secondary">Risk ↓</Typography>
              <Typography variant="body2" fontWeight="bold" color="success.main">
                {plan.expected_risk_reduction} pts
              </Typography>
            </Box>
          </Box>

          {plan.all_options?.length > 0 && (
            <>
              <Divider sx={{ my: 1 }} />
              <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 0.5 }}>
                Options Evaluated
              </Typography>
              {plan.all_options.slice(0, 4).map((opt, i) => (
                <Box key={i} sx={{
                  display: 'flex', justifyContent: 'space-between',
                  py: 0.3, borderBottom: '1px solid #f0f0f0',
                  bgcolor: opt.action === action ? '#eaf4fb' : 'transparent',
                  px: 0.5, borderRadius: 0.5,
                }}>
                  <Typography variant="caption">
                    {opt.action === action ? '✓ ' : ''}{opt.action.replace(/_/g, ' ')}
                  </Typography>
                  <Typography variant="caption" color={opt.stress_reduction > 0 ? 'success.main' : 'text.secondary'}>
                    {opt.stress_reduction > 0 ? '-' : ''}{Math.abs(opt.stress_reduction).toLocaleString()} MW
                  </Typography>
                </Box>
              ))}
            </>
          )}
        </>
      )}
    </Paper>
  );
}

// ── Cause Attribution Panel ───────────────────────────────────────────────────
function CausePanel({ latest }) {
  const attribution = latest?.cause_attribution || [];

  const barData = attribution.map(d => ({
    cause: d.cause,
    value: Math.abs(d.delta_mw),
    raw: d.delta_mw,
  }));

  const COLORS = ['#e74c3c', '#e67e22', '#f39c12', '#3498db'];

  return (
    <Paper sx={{ p: 2, height: '100%' }}>
      <SectionHeader>Cause Analysis — Instability Drivers</SectionHeader>
      {barData.length === 0 || (barData.length === 1 && barData[0].cause === 'Baseline Conditions') ? (
        <Box sx={{ textAlign: 'center', py: 3 }}>
          <CheckCircleIcon sx={{ color: '#27ae60', fontSize: 32 }} />
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Grid operating near baseline — no significant stress drivers
          </Typography>
        </Box>
      ) : (
        <>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={barData} layout="vertical"
              margin={{ top: 0, right: 40, bottom: 0, left: 10 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 10 }}
                tickFormatter={v => `${(v/1000).toFixed(0)}k`} />
              <YAxis type="category" dataKey="cause" tick={{ fontSize: 10 }} width={110} />
              <Tooltip formatter={(v, _, props) => [
                `${props.payload.raw > 0 ? '+' : ''}${props.payload.raw.toLocaleString()} MW`,
                'Stress contribution'
              ]} />
              <Bar dataKey="value" radius={[0, 3, 3, 0]}>
                {barData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <Divider sx={{ my: 1 }} />
          {barData.map((d, i) => (
            <Box key={i} sx={{ display: 'flex', justifyContent: 'space-between', py: 0.3 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                <Box sx={{ width: 8, height: 8, borderRadius: '50%',
                           bgcolor: COLORS[i % COLORS.length] }} />
                <Typography variant="caption">{d.cause}</Typography>
              </Box>
              <Typography variant="caption" fontWeight="bold"
                sx={{ color: d.raw > 0 ? '#e74c3c' : '#27ae60' }}>
                {d.raw > 0 ? '+' : ''}{d.raw.toLocaleString()} MW
              </Typography>
            </Box>
          ))}
        </>
      )}
    </Paper>
  );
}

// ── Event Timeline ────────────────────────────────────────────────────────────
function EventTimeline({ events }) {
  if (!events.length) {
    return (
      <Paper sx={{ p: 2 }}>
        <SectionHeader>Event Timeline</SectionHeader>
        <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 2 }}>
          No events yet. Start simulation.
        </Typography>
      </Paper>
    );
  }

  const TYPE_COLOR = {
    disturbance: '#e74c3c',
    action:      '#2980b9',
    recovery:    '#27ae60',
    warning:     '#f39c12',
  };

  return (
    <Paper sx={{ p: 2 }}>
      <SectionHeader>Event Timeline</SectionHeader>
      <Box sx={{ maxHeight: 260, overflowY: 'auto' }}>
        {events.map((ev, i) => (
          <Box key={i} sx={{
            display: 'flex', gap: 1.5, mb: 1,
            pb: 1, borderBottom: i < events.length - 1 ? '1px solid #f0f0f0' : 'none',
          }}>
            <Box sx={{
              width: 8, height: 8, borderRadius: '50%', mt: 0.7, flexShrink: 0,
              bgcolor: TYPE_COLOR[ev.type] || '#888',
            }} />
            <Box sx={{ flex: 1 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                <Typography variant="caption" fontWeight="bold">{ev.message}</Typography>
                <Typography variant="caption" color="text.secondary">
                  Step {ev.step} · {ev.time}
                </Typography>
              </Box>
              {ev.detail && (
                <Typography variant="caption" color="text.secondary">{ev.detail}</Typography>
              )}
            </Box>
          </Box>
        ))}
      </Box>
    </Paper>
  );
}

// ── Telemetry Table ───────────────────────────────────────────────────────────
function TelemetryTable({ history }) {
  const rows = [...history].reverse().slice(0, 15);

  return (
    <Paper sx={{ p: 2 }}>
      <SectionHeader>Layer 3 — Raw Telemetry</SectionHeader>
      <TableContainer sx={{ maxHeight: 280 }}>
        <Table size="small" stickyHeader>
          <TableHead>
            <TableRow>
              {['Step', 'Demand MW', 'Solar MW', 'Wind MW', 'EV MW',
                'Net Load MW', 'Grid Stress MW', 'Renew %', 'Risk'].map(h => (
                <TableCell key={h} sx={{ fontSize: 10, fontWeight: 'bold',
                  bgcolor: '#1a1a2e', color: '#fff', py: 0.8 }}>
                  {h}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((r, i) => {
              const netLoad = r.grid_demand - r.solar - r.wind;
              const riskColor =
                r.risk_score >= 90 ? '#fdecea' :
                r.risk_score >= 75 ? '#fff3e0' :
                r.risk_score >= 60 ? '#fffde7' : 'transparent';
              return (
                <TableRow key={i} sx={{ bgcolor: i === 0 ? '#f0f7ff' : riskColor }}>
                  <TableCell sx={{ fontSize: 11 }}>{r.step}</TableCell>
                  <TableCell sx={{ fontSize: 11 }}>{r.grid_demand?.toLocaleString()}</TableCell>
                  <TableCell sx={{ fontSize: 11 }}>{r.solar?.toLocaleString()}</TableCell>
                  <TableCell sx={{ fontSize: 11 }}>{r.wind?.toLocaleString()}</TableCell>
                  <TableCell sx={{ fontSize: 11 }}>{r.ev_load?.toFixed(1)}</TableCell>
                  <TableCell sx={{ fontSize: 11 }}>{netLoad?.toLocaleString(undefined, {maximumFractionDigits: 0})}</TableCell>
                  <TableCell sx={{ fontSize: 11, fontWeight: 'bold' }}>{r.grid_stress?.toLocaleString()}</TableCell>
                  <TableCell sx={{ fontSize: 11 }}>{r.renewable_share?.toFixed(1)}%</TableCell>
                  <TableCell sx={{ fontSize: 11 }}>{r.risk_score?.toFixed(1)}</TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>
    </Paper>
  );
}

// ── Supply vs Demand chart ────────────────────────────────────────────────────
function SupplyDemandChart({ history }) {
  return (
    <Paper sx={{ p: 2 }}>
      <SectionHeader>Grid Metrics — Supply vs Demand</SectionHeader>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={history} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
          <XAxis dataKey="step" tick={{ fontSize: 10 }} />
          <YAxis tick={{ fontSize: 10 }} tickFormatter={v => `${(v/1000).toFixed(0)}k`} />
          <Tooltip formatter={(v, n) => [`${v?.toLocaleString()} MW`, n]} />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          <Line type="monotone" dataKey="grid_demand" stroke="#3498db" strokeWidth={2}
            dot={false} name="Demand" />
          <Line type="monotone" dataKey="solar"       stroke="#f1c40f" strokeWidth={2}
            dot={false} name="Solar" />
          <Line type="monotone" dataKey="wind"        stroke="#1abc9c" strokeWidth={2}
            dot={false} name="Wind" />
          <Line type="monotone" dataKey="net_load"    stroke="#e67e22" strokeWidth={1.5}
            dot={false} strokeDasharray="4 2" name="Net Load" />
        </LineChart>
      </ResponsiveContainer>
    </Paper>
  );
}

// ── Main App ──────────────────────────────────────────────────────────────────
export default function App() {
  const [history,   setHistory]   = useState([]);
  const [latest,    setLatest]    = useState(null);
  const [connected, setConnected] = useState(false);
  const [forecast,  setForecast]  = useState([]);
  const [events,    setEvents]    = useState([]);
  const wsRef = useRef(null);

  // Fetch forecast every 10 seconds
  const refreshForecast = useCallback(() => {
    fetch(`${API_URL}/simulation/forecast?steps=12`)
      .then(r => r.json())
      .then(data => { if (Array.isArray(data)) setForecast(data); })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const id = setInterval(refreshForecast, 10000);
    refreshForecast();
    return () => clearInterval(id);
  }, [refreshForecast]);

  // Pre-populate from history
  useEffect(() => {
    fetch(`${API_URL}/simulation/history?limit=60`)
      .then(r => r.json())
      .then(data => {
        if (!Array.isArray(data) || !data.length) return;
        setHistory(data.map(mapToChartPoint));
        setLatest(data[data.length - 1]);
      })
      .catch(() => {});
  }, []);

  // WebSocket
  useEffect(() => {
    function connect() {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => { setConnected(true); ws.send('ping'); };

      ws.onmessage = evt => {
        try {
          const data = JSON.parse(evt.data);
          setLatest(data);

          setHistory(prev => {
            const next = [...prev, mapToChartPoint(data)];
            return next.slice(-MAX_HISTORY);
          });

          // Build event timeline entries
          const now = new Date().toLocaleTimeString();
          setEvents(prev => {
            const newEvents = [];

            if (data.disturbance_active) {
              newEvents.push({ type: 'disturbance', step: data.time_step,
                message: 'Disturbance Detected', detail: data.primary_cause, time: now });
            }
            if (data.agent_action && data.agent_action !== 'no_action') {
              newEvents.push({ type: 'action', step: data.time_step,
                message: `Agent: ${data.agent_action.replace(/_/g, ' ')}`,
                detail: data.action_reasoning || '', time: now });
            }
            if (data.risk_level === 'CRITICAL') {
              newEvents.push({ type: 'warning', step: data.time_step,
                message: 'CRITICAL risk level reached',
                detail: `Stability score: ${(100 - data.risk_score).toFixed(0)}`, time: now });
            }
            const score = 100 - (data.risk_score || 0);
            const prevLatest = prev[0];
            if (prevLatest && score > 60 && (100 - (prevLatest.risk_score || 0)) <= 60) {
              newEvents.push({ type: 'recovery', step: data.time_step,
                message: 'Grid recovering — risk dropping', time: now });
            }

            return newEvents.length ? [...newEvents, ...prev].slice(0, 30) : prev;
          });

          // Refresh forecast after each step
          refreshForecast();
        } catch (_) {}
      };

      ws.onclose = () => { setConnected(false); setTimeout(connect, 3000); };
      ws.onerror = () => ws.close();
    }

    connect();
    return () => wsRef.current?.close();
  }, [refreshForecast]);

  return (
    <Box sx={{ bgcolor: '#f0f2f5', minHeight: '100vh', pb: 5 }}>
      {/* ── Header ── */}
      <Box sx={{ bgcolor: '#1a1a2e', color: '#fff', py: 1.5, px: 3, mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <BoltIcon sx={{ color: '#f1c40f', fontSize: 28 }} />
            <Typography variant="h6" fontWeight="bold">AGSE Monitoring Dashboard</Typography>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Box sx={{
              width: 9, height: 9, borderRadius: '50%',
              bgcolor: connected ? '#2ecc71' : '#e74c3c',
              boxShadow: connected ? '0 0 8px #2ecc71' : 'none',
            }} />
            <Typography variant="body2">{connected ? 'Live' : 'Disconnected'}</Typography>
            {latest?.time_step != null && (
              <Typography variant="body2" sx={{ color: '#aaa' }}>
                Step {latest.time_step}
              </Typography>
            )}
          </Box>
        </Box>
      </Box>

      <Container maxWidth="xl">

        {/* ── Layer 1: Status Banner ── */}
        <Box sx={{ mb: 2 }}>
          <StatusBanner latest={latest} />
        </Box>

        {/* ── Layer 2: Forecast + Agent + Cause ── */}
        <Grid container spacing={2} sx={{ mb: 2 }}>
          <Grid item xs={12} md={6}>
            <ForecastPanel history={history} forecast={forecast} />
          </Grid>
          <Grid item xs={12} md={3}>
            <AgentPanel latest={latest} />
          </Grid>
          <Grid item xs={12} md={3}>
            <CausePanel latest={latest} />
          </Grid>
        </Grid>

        {/* ── Grid Metrics + Event Timeline ── */}
        <Grid container spacing={2} sx={{ mb: 2 }}>
          <Grid item xs={12} md={8}>
            <SupplyDemandChart history={history} />
          </Grid>
          <Grid item xs={12} md={4}>
            <EventTimeline events={events} />
          </Grid>
        </Grid>

        {/* ── Layer 3: Telemetry ── */}
        <Box>
          <TelemetryTable history={history} />
        </Box>

      </Container>
    </Box>
  );
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function mapToChartPoint(d) {
  return {
    step:            d.time_step,
    grid_demand:     Math.round(d.grid_demand   || 0),
    solar:           Math.round(d.solar_generation || 0),
    wind:            Math.round(d.wind_generation  || 0),
    ev_load:         parseFloat((d.ev_load || 0).toFixed(1)),
    net_load:        Math.round((d.net_load || d.grid_demand - d.solar_generation - d.wind_generation) || 0),
    grid_stress:     Math.round(d.grid_stress   || 0),
    risk_score:      parseFloat((d.risk_score   || 0).toFixed(1)),
    renewable_share: parseFloat(((d.renewable_share || 0) * 100).toFixed(1)),
  };
}
