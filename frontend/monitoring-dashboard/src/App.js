import React, {
    useState,
    useEffect,
    useRef,
    useCallback
} from 'react';
import {
    AreaChart,
    Area,
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer,
    ReferenceLine
} from 'recharts';
import './App.css';

const WS_URL = 'ws://localhost:8000/ws/monitor';
const API_URL = 'http://localhost:8000';
const MAX_HISTORY = 60;
const HISTORICAL_MAX_STRESS = 73410;

// Icons
const BoltIcon = () => ( <
    svg width = "20"
    height = "20"
    viewBox = "0 0 24 24"
    fill = "currentColor" >
    <
    polygon points = "13 2 3 14 12 14 11 22 21 10 12 10 13 2" / >
    <
    /svg>
);

const CheckIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "3" >
    <
    polyline points = "20 6 9 17 4 12" / >
    <
    /svg>
);

const RobotIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    rect x = "3"
    y = "11"
    width = "18"
    height = "10"
    rx = "2" / >
    <
    circle cx = "12"
    cy = "5"
    r = "2" / >
    <
    path d = "M12 7v4" / >
    <
    line x1 = "8"
    y1 = "16"
    x2 = "8"
    y2 = "16" / >
    <
    line x1 = "16"
    y1 = "16"
    x2 = "16"
    y2 = "16" / >
    <
    /svg>
);

const SunIcon = () => ( <
    svg width = "12"
    height = "12"
    viewBox = "0 0 24 24"
    fill = "currentColor" >
    <
    circle cx = "12"
    cy = "12"
    r = "5" / >
    <
    line x1 = "12"
    y1 = "1"
    x2 = "12"
    y2 = "3" / >
    <
    line x1 = "12"
    y1 = "21"
    x2 = "12"
    y2 = "23" / >
    <
    line x1 = "4.22"
    y1 = "4.22"
    x2 = "5.64"
    y2 = "5.64" / >
    <
    line x1 = "18.36"
    y1 = "18.36"
    x2 = "19.78"
    y2 = "19.78" / >
    <
    line x1 = "1"
    y1 = "12"
    x2 = "3"
    y2 = "12" / >
    <
    line x1 = "21"
    y1 = "12"
    x2 = "23"
    y2 = "12" / >
    <
    line x1 = "4.22"
    y1 = "19.78"
    x2 = "5.64"
    y2 = "18.36" / >
    <
    line x1 = "18.36"
    y1 = "5.64"
    x2 = "19.78"
    y2 = "4.22" / >
    <
    /svg>
);

const CarIcon = () => ( <
    svg width = "12"
    height = "12"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    path d = "M14 16H9m10 0h3v-3.15a1 1 0 0 0-.84-.99L16 11l-2.7-3.6a1 1 0 0 0-.8-.4H5.24a2 2 0 0 0-1.8 1.1l-.8 1.63A6 6 0 0 0 2 12.42V16h2" / >
    <
    circle cx = "6.5"
    cy = "16.5"
    r = "2.5" / >
    <
    circle cx = "16.5"
    cy = "16.5"
    r = "2.5" / >
    <
    /svg>
);

const AlertIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    path d = "M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" / >
    <
    line x1 = "12"
    y1 = "9"
    x2 = "12"
    y2 = "13" / >
    <
    line x1 = "12"
    y1 = "17"
    x2 = "12.01"
    y2 = "17" / >
    <
    /svg>
);

const stabilityConfig = {
    STABLE: {
        label: 'STABLE',
        color: '#10b981',
        bg: 'rgba(16, 185, 129, 0.15)',
        icon: CheckIcon
    },
    WATCH: {
        label: 'WATCH',
        color: '#f59e0b',
        bg: 'rgba(245, 158, 11, 0.15)',
        icon: AlertIcon
    },
    UNSTABLE: {
        label: 'UNSTABLE',
        color: '#ef4444',
        bg: 'rgba(239, 68, 68, 0.15)',
        icon: AlertIcon
    },
    CRITICAL: {
        label: 'CRITICAL',
        color: '#dc2626',
        bg: 'rgba(220, 38, 38, 0.15)',
        icon: AlertIcon
    }
};

function getStability(riskScore) {
    if (riskScore < 54) return stabilityConfig.STABLE; // LOW: below median
    if (riskScore < 80) return stabilityConfig.WATCH; // MODERATE: median to p95
    if (riskScore < 90) return stabilityConfig.UNSTABLE; // HIGH: p95 to p99
    return stabilityConfig.CRITICAL; // CRITICAL: above p99
}

function formatTime(date) {
    if (!date) return '--:--:--';
    return new Date(date).toLocaleTimeString('en-US', {
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}

function formatNumber(num, decimals = 1) {
    if (num === null || num === undefined || isNaN(num)) return '0';
    return Number(num).toFixed(decimals);
}

export default function App() {
    const [history, setHistory] = useState([]);
    const [latest, setLatest] = useState(null);
    const [connected, setConnected] = useState(false);
    const [step, setStep] = useState(0);
    const [events, setEvents] = useState([]);
    const [decisions, setDecisions] = useState([]);
    const [error, setError] = useState(null);
    const [simMode, setSimMode] = useState('live'); // 'live' or 'custom'
    const [timeOfDay, setTimeOfDay] = useState(new Date().getHours());
    const wsRef = useRef(null);
    const reconnectAttempts = useRef(0);
    const maxReconnectAttempts = 5;

    // Handle simulation mode change
    const handleSimModeChange = async (newMode) => {
        try {
            await fetch(`${API_URL}/simulation/mode`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    sim_mode: newMode,
                    time_of_day: newMode === 'custom' ? timeOfDay : null
                })
            });
            setSimMode(newMode);
        } catch (e) {
            console.error('Failed to update sim mode:', e);
            setError('Failed to update simulation mode');
        }
    };

    // Handle time of day change in custom mode
    const handleTimeChange = async (newHour) => {
        setTimeOfDay(parseInt(newHour));
        if (simMode === 'custom') {
            try {
                await fetch(`${API_URL}/simulation/mode`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        sim_mode: 'custom',
                        time_of_day: parseInt(newHour)
                    })
                });
            } catch (e) {
                console.error('Failed to update time:', e);
            }
        }
    };

    // Fetch initial history
    const fetchHistory = useCallback(async () => {
        try {
            const response = await fetch(`${API_URL}/simulation/history?limit=${MAX_HISTORY}`);
            if (!response.ok) throw new Error('Failed to fetch history');
            const data = await response.json();

            if (data && Array.isArray(data.history)) {
                const formatted = data.history.map(h => ({
                    ...h,
                    timestamp: new Date(h.timestamp),
                    time: formatTime(h.timestamp)
                }));
                setHistory(formatted);
                if (formatted.length > 0) {
                    setLatest(formatted[formatted.length - 1]);
                    setStep(formatted[formatted.length - 1].time_step || formatted[formatted.length - 1].step || 0);
                    // Update sim mode from latest data
                    if (formatted[formatted.length - 1].sim_mode) {
                        setSimMode(formatted[formatted.length - 1].sim_mode);
                    }
                    if (formatted[formatted.length - 1].hour !== undefined) {
                        setTimeOfDay(formatted[formatted.length - 1].hour);
                    }
                }
            }
            setError(null);
        } catch (err) {
            console.error('History fetch error:', err);
            setError('Failed to load history');
        }
    }, []);

    // Fetch events
    const fetchEvents = useCallback(async () => {
        try {
            const response = await fetch(`${API_URL}/logs/events`);
            if (!response.ok) throw new Error('Failed to fetch events');
            const data = await response.json();
            if (data && data.events) {
                setEvents(data.events);
            }
        } catch (err) {
            console.error('Events fetch error:', err);
        }
    }, []);

    // WebSocket connection
    useEffect(() => {
        let ws = null;
        let reconnectTimer = null;

        const connect = () => {
            if (reconnectAttempts.current >= maxReconnectAttempts) {
                console.log('Max reconnection attempts reached');
                return;
            }

            try {
                ws = new WebSocket(WS_URL);
                wsRef.current = ws;

                ws.onopen = () => {
                    console.log('WebSocket connected');
                    setConnected(true);
                    reconnectAttempts.current = 0;
                    setError(null);
                };

                ws.onclose = () => {
                    console.log('WebSocket disconnected');
                    setConnected(false);
                    wsRef.current = null;
                    reconnectAttempts.current++;

                    reconnectTimer = setTimeout(() => {
                        if (document.visibilityState !== 'hidden') {
                            connect();
                        }
                    }, 3000);
                };

                ws.onerror = (err) => {
                    console.error('WebSocket error:', err);
                };

                ws.onmessage = (e) => {
                    try {
                        const data = JSON.parse(e.data);

                        if (!data || typeof data !== 'object') {
                            console.warn('Invalid data received:', data);
                            return;
                        }

                        // Handle wrapped or unwrapped data
                        const message = data.data || data;

                        setLatest(message);
                        setStep(message.time_step || message.step || 0);

                        // Update sim mode and time
                        if (message.sim_mode) {
                            setSimMode(message.sim_mode);
                        }
                        if (message.hour !== undefined) {
                            setTimeOfDay(message.hour);
                        }

                        setHistory(prev => {
                            const newEntry = {
                                ...message,
                                timestamp: new Date(),
                                time: formatTime(new Date())
                            };
                            const newHistory = [...prev, newEntry];
                            if (newHistory.length > MAX_HISTORY) {
                                return newHistory.slice(-MAX_HISTORY);
                            }
                            return newHistory;
                        });

                        // Track agent decisions
                        const action = message.agent_action || message.action;
                        if (action && action !== 'no_action' && action !== 'monitor') {
                            setDecisions(prev => [{
                                step: message.time_step || message.step,
                                action: action,
                                reasoning: message.action_reasoning || message.reasoning || 'Taking corrective action',
                                stress: message.grid_stress || message.stress,
                                timestamp: new Date()
                            }, ...prev].slice(0, 10));
                        }
                    } catch (err) {
                        console.error('Message parsing error:', err);
                    }
                };
            } catch (err) {
                console.error('WebSocket connection error:', err);
                reconnectAttempts.current++;
            }
        };

        // Initial data fetch
        fetchHistory();
        fetchEvents();

        // Connect WebSocket
        connect();

        // Refresh events periodically
        const eventInterval = setInterval(fetchEvents, 10000);

        return () => {
            clearInterval(eventInterval);
            if (reconnectTimer) clearTimeout(reconnectTimer);
            if (ws) {
                ws.onclose = null;
                ws.close();
            }
        };
    }, [fetchHistory, fetchEvents]);

    // Calculate metrics safely
    const demand = latest ? (latest.grid_demand || 0) : 0;
    const solar = latest ? (latest.solar_generation || latest.solar_mw || 0) : 0;
    const wind = latest ? (latest.wind_generation || latest.wind_mw || 0) : 0;
    const evLoad = latest ? (latest.ev_load || latest.ev_load_mw || 0) : 0;
    const stress = latest ? (latest.grid_stress || latest.stress || 0) : 0;
    const risk = latest ? (latest.risk_score || latest.risk || 0) : 0;
    const renewTotal = solar + wind;
    const renewPct = demand > 0 ? ((renewTotal / demand) * 100) : 0;
    const conventional = Math.max(0, demand - renewTotal);
    const headroom = Math.max(0, HISTORICAL_MAX_STRESS - stress);
    const headroomPct = HISTORICAL_MAX_STRESS > 0 ? ((headroom / HISTORICAL_MAX_STRESS) * 100) : 0;

    const stability = getStability(risk);
    const StatusIcon = stability.icon;

    // Prepare chart data - limit to last 20 points for readability
    const MAX_CHART_POINTS = 20;
    const recentHistory = history.slice(-MAX_CHART_POINTS);

    const chartData = recentHistory.map((h, idx) => ({
        time: h.time || formatTime(h.timestamp),
        step: h.time_step || h.step || 0,
        demand: h.grid_demand || h.demand || 0,
        solar: h.solar_generation || h.solar_mw || 0,
        wind: h.wind_generation || h.wind_mw || 0,
        evLoad: h.ev_load || h.ev_load_mw || 0,
        stress: h.grid_stress || h.stress || 0,
        stability: h.stability_score || h.stability || 0,
        netLoad: (h.grid_demand || h.demand || 0) - (h.solar_generation || h.solar_mw || 0) - (h.wind_generation || h.wind_mw || 0),
        // Show label only for every 5th point
        showLabel: idx % 5 === 0
    }));

    // Generate forecast data - only 6 forecast points
    const forecastData = [];
    if (chartData.length > 0) {
        // Add historical data (last 15 points)
        const historicalPoints = chartData.slice(-15);
        historicalPoints.forEach(d => forecastData.push({
            ...d,
            type: 'historical'
        }));

        // Add forecast points
        const lastData = chartData[chartData.length - 1];
        for (let i = 1; i <= 6; i++) {
            forecastData.push({
                time: `+${i * 5}m`,
                step: (lastData.step || 0) + i,
                stress: lastData.stress + (Math.random() - 0.5) * 3000,
                type: 'forecast'
            });
        }
    }

    if (error) {
        return ( <
            div className = "dashboard error" >
            <
            div className = "error-message" >
            <
            AlertIcon / >
            <
            p > {
                error
            } < /p> <
            button onClick = {
                fetchHistory
            } > Retry < /button> < /
            div > <
            /div>
        );
    }

    return ( <
        div className = "dashboard" > {
            /* Header */
        } <
        header className = "dashboard-header" >
        <
        div className = "header-left" >
        <
        BoltIcon / >
        <
        h1 > AGSE Monitoring Dashboard < /h1> < /
        div > <
        div className = "header-right" >
        <
        span className = "time" > {
            formatTime(new Date())
        } < /span> <
        span className = {
            `live-badge ${connected ? 'connected' : ''}`
        } >
        <
        span className = "live-dot" > < /span> { connected ? 'Live' : 'Offline' } < /
        span > <
        span className = "step-badge" > Step {
            step
        } < /span> { latest && latest.hour !== undefined && ( < span className = { `hour-badge ${latest.sim_mode === 'custom' ? 'custom-mode' : 'live-mode'}` } > { latest.hour.toString().padStart(2, '0') }:{ (latest.sim_minute || 0).toString().padStart(2, '0') } { latest.sim_mode === 'custom' ? 'SIM' : 'LIVE' } < /span > )
} <
div className = "sim-mode-control" >
    <
    label className = "sim-mode-label" > SIM TIME: < /label> <
button className = {
    `sim-mode-btn ${simMode === 'live' ? 'active' : ''}`
}
onClick = {
    () => handleSimModeChange('live')
}
title = "Use real-time clock" > 🕐Live <
    /button> <
button className = {
    `sim-mode-btn ${simMode === 'custom' ? 'active' : ''}`
}
onClick = {
    () => handleSimModeChange('custom')
}
title = "Use custom simulation time" > 🎛Custom <
    /button> {
simMode === 'custom' && ( <
    select value = {
        timeOfDay
    }
    onChange = {
        (e) => handleTimeChange(e.target.value)
    }
    className = "time-select"
    title = "Select simulation start hour" > {
        Array.from({
            length: 24
        }, (_, i) => ( <
            option key = {
                i
            }
            value = {
                i
            } > {
                i.toString().padStart(2, '0')
            }: 00 {
                i >= 6 && i < 18 ? 'Day' : 'Night'
            } <
            /option>
        ))
    } <
    /select>
)
} <
/div> < /
div > < /
header >

    {
        /* Status Banner */
    } <
    div className = "status-banner"
style = {
        {
            background: stability.bg,
            borderColor: stability.color,
            opacity: latest ? 1 : 0.5
        }
    } >
    <
    div className = "status-main" >
    <
    div className = "status-indicator"
style = {
        {
            color: stability.color
        }
    } >
    <
    StatusIcon / >
    <
    div className = "status-text" >
    <
    span className = "status-label" > GRID STATUS < /span> <
span className = "status-value" > {
    latest ? stability.label : 'LOADING...'
} < /span> < /
div > <
    /div> < /
div >

    {
        latest && ( <
            div className = "status-metrics" >
            <
            div className = "metric" >
            <
            span className = "metric-label" > Capacity Headroom < /span> <
            span className = "metric-value"
            style = {
                {
                    color: '#10b981'
                }
            } > {
                formatNumber(headroomPct, 0)
            } %
            <
            /span> <
            span className = "metric-sub" > {
                formatNumber(headroom)
            }
            MW left before critical < /span> < /
            div >

            <
            div className = "metric" >
            <
            span className = "metric-label" > HOW DEMAND IS BEING MET < /span> <
            div className = "demand-breakdown" >
            <
            span className = "breakdown-item" > < SunIcon / > Solar + Wind < /span> <
            span className = "breakdown-item" > < CarIcon / > EV charging load < /span> < /
            div > <
            div className = "demand-values" >
            <
            span style = {
                {
                    color: '#10b981'
                }
            } > {
                formatNumber(renewTotal)
            }
            MW({
                formatNumber(renewPct, 1)
            } % ) <
            /span> <
            span style = {
                {
                    color: '#3b82f6'
                }
            } > {
                formatNumber(conventional)
            }
            MW({
                formatNumber(100 - renewPct, 0)
            } % ) <
            /span> <
            span style = {
                {
                    color: '#8b5cf6'
                }
            } > {
                formatNumber(evLoad)
            }
            MW <
            /span> < /
            div > <
            /div>

            <
            div className = "metric" >
            <
            span className = "metric-label" > Stress Driver < /span> <
            span className = "metric-value" > {
                risk > 50 ? 'High Demand' : risk > 20 ? 'Moderate Load' : 'Normal Operation'
            } <
            /span> < /
            div >

            <
            div className = "metric" >
            <
            span className = "metric-label" > Autonomous Response < /span> <
            span className = "metric-value" > {
                latest.agent_action && latest.agent_action !== 'no_action' ?
                'Active Intervention' : 'Monitoring — no action needed'
            } <
            /span> < /
            div > <
            /div>
        )
    } <
    /div>

{
    /* Main Content */
} <
div className = "dashboard-content" > {
        /* Left Column */
    } <
    div className = "content-left" > {
        /* Forecast Chart */
    } <
    div className = "chart-card" >
    <
    div className = "chart-header" >
    <
    h3 > LAYER 2— 1 - HOUR FORECAST < /h3> <
p className = "chart-subtitle" >
    Past(actual)→ Predicted grid stress.Each forecast step = 5 minutes. <
    /p> <
div className = "chart-legend" >
    <
    span className = "legend-item" > < span className = "dot historical" > < /span>Historical</span >
    <
    span className = "legend-item" > < span className = "dot forecast" > < /span>Forecast</span >
    <
    span className = "legend-item" > < span className = "line max" > < /span>Max Capacity</span >
    <
    /div> < /
div > <
    div className = "chart-body"
style = {
        {
            height: 280
        }
    } > {
        chartData.length > 0 ? ( <
            ResponsiveContainer width = "100%"
            height = "100%" >
            <
            AreaChart data = {
                forecastData
            }
            margin = {
                {
                    top: 20,
                    right: 40,
                    left: 20,
                    bottom: 30
                }
            } >
            <
            defs >
            <
            linearGradient id = "colorStress"
            x1 = "0"
            y1 = "0"
            x2 = "0"
            y2 = "1" >
            <
            stop offset = "5%"
            stopColor = "#8b5cf6"
            stopOpacity = {
                0.4
            }
            /> <
            stop offset = "95%"
            stopColor = "#8b5cf6"
            stopOpacity = {
                0.05
            }
            /> < /
            linearGradient > <
            /defs> <
            CartesianGrid strokeDasharray = "4 4"
            stroke = "#1e293b"
            strokeOpacity = {
                0.5
            }
            /> <
            XAxis dataKey = "time"
            stroke = "#64748b"
            fontSize = {
                12
            }
            fontWeight = {
                500
            }
            tickLine = {
                false
            }
            axisLine = {
                {
                    stroke: '#334155'
                }
            }
            tick = {
                {
                    fill: '#94a3b8'
                }
            }
            interval = {
                2
            }
            angle = {
                -45
            }
            textAnchor = "end"
            height = {
                50
            }
            /> <
            YAxis stroke = "#64748b"
            fontSize = {
                12
            }
            fontWeight = {
                500
            }
            tickLine = {
                false
            }
            axisLine = {
                {
                    stroke: '#334155'
                }
            }
            tick = {
                {
                    fill: '#94a3b8'
                }
            }
            tickFormatter = {
                (val) => formatNumber(val / 1000, 1) + 'k MW'
            }
            width = {
                70
            }
            /> <
            Tooltip contentStyle = {
                {
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    padding: '12px'
                }
            }
            labelStyle = {
                {
                    color: '#e2e8f0',
                    fontWeight: 600,
                    marginBottom: '8px'
                }
            }
            itemStyle = {
                {
                    color: '#94a3b8'
                }
            }
            formatter = {
                (val, name) => [formatNumber(val, 0) + ' MW', name]
            }
            /> <
            ReferenceLine y = {
                HISTORICAL_MAX_STRESS
            }
            stroke = "#ef4444"
            strokeDasharray = "8 4"
            strokeWidth = {
                2
            }
            label = {
                {
                    value: 'MAX CAPACITY (73.4k MW)',
                    fill: '#ef4444',
                    fontSize: 11,
                    fontWeight: 600,
                    position: 'right'
                }
            }
            /> <
            Area type = "monotone"
            dataKey = "stress"
            stroke = "#8b5cf6"
            fillOpacity = {
                1
            }
            fill = "url(#colorStress)"
            strokeWidth = {
                3
            }
            dot = {
                (props) => {
                    const {
                        cx,
                        cy,
                        payload
                    } = props;
                    if (!cx || !cy) return null;
                    const isForecast = payload.type === 'forecast';
                    return ( <
                        circle cx = {
                            cx
                        }
                        cy = {
                            cy
                        }
                        r = {
                            isForecast ? 5 : 4
                        }
                        fill = {
                            isForecast ? '#0f172a' : '#8b5cf6'
                        }
                        stroke = "#8b5cf6"
                        strokeWidth = {
                            2
                        }
                        />
                    );
                }
            }
            activeDot = {
                {
                    r: 7,
                    fill: '#8b5cf6',
                    stroke: '#fff',
                    strokeWidth: 2
                }
            }
            /> < /
            AreaChart > <
            /ResponsiveContainer>
        ) : ( <
            div className = "chart-loading" > Waiting
            for simulation data... < /div>
        )
    } <
    /div> < /
div >

    {
        /* Supply vs Demand Chart */
    } <
    div className = "chart-card" >
    <
    div className = "chart-header" >
    <
    h3 > GRID METRICS— SUPPLY VS DEMAND < /h3> <
p className = "chart-subtitle" >
    Real - time comparison of energy demand vs renewable generation. <
    /p> <
div className = "chart-legend" >
    <
    span className = "legend-item" > < span className = "dot demand" > < /span>Demand</span >
    <
    span className = "legend-item" > < span className = "dot solar" > < /span>Solar</span >
    <
    span className = "legend-item" > < span className = "dot wind" > < /span>Wind</span >
    <
    span className = "legend-item" > < span className = "dot net" > < /span>Net Load</span >
    <
    /div> < /
div > <
    div className = "chart-body"
style = {
        {
            height: 280
        }
    } > {
        chartData.length > 0 ? ( <
            ResponsiveContainer width = "100%"
            height = "100%" >
            <
            LineChart data = {
                chartData
            }
            margin = {
                {
                    top: 20,
                    right: 40,
                    left: 20,
                    bottom: 30
                }
            } >
            <
            CartesianGrid strokeDasharray = "4 4"
            stroke = "#1e293b"
            strokeOpacity = {
                0.5
            }
            /> <
            XAxis dataKey = "time"
            stroke = "#64748b"
            fontSize = {
                12
            }
            fontWeight = {
                500
            }
            tickLine = {
                false
            }
            axisLine = {
                {
                    stroke: '#334155'
                }
            }
            tick = {
                {
                    fill: '#94a3b8'
                }
            }
            interval = {
                3
            }
            angle = {
                -45
            }
            textAnchor = "end"
            height = {
                50
            }
            /> <
            YAxis stroke = "#64748b"
            fontSize = {
                12
            }
            fontWeight = {
                500
            }
            tickLine = {
                false
            }
            axisLine = {
                {
                    stroke: '#334155'
                }
            }
            tick = {
                {
                    fill: '#94a3b8'
                }
            }
            tickFormatter = {
                (val) => formatNumber(val / 1000, 1) + 'k MW'
            }
            width = {
                70
            }
            /> <
            Tooltip contentStyle = {
                {
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    padding: '12px'
                }
            }
            labelStyle = {
                {
                    color: '#e2e8f0',
                    fontWeight: 600,
                    marginBottom: '8px'
                }
            }
            itemStyle = {
                {
                    color: '#94a3b8'
                }
            }
            formatter = {
                (val, name) => [formatNumber(val, 0) + ' MW', name]
            }
            /> <
            Legend wrapperStyle = {
                {
                    fontSize: 12,
                    paddingTop: '10px'
                }
            }
            iconType = "circle" /
            >
            <
            Line type = "monotone"
            dataKey = "demand"
            stroke = "#3b82f6"
            strokeWidth = {
                3
            }
            dot = {
                false
            }
            name = "Demand"
            activeDot = {
                {
                    r: 6,
                    fill: '#3b82f6',
                    stroke: '#fff',
                    strokeWidth: 2
                }
            }
            /> <
            Line type = "monotone"
            dataKey = "solar"
            stroke = "#f59e0b"
            strokeWidth = {
                3
            }
            dot = {
                false
            }
            name = "Solar"
            activeDot = {
                {
                    r: 6,
                    fill: '#f59e0b',
                    stroke: '#fff',
                    strokeWidth: 2
                }
            }
            /> <
            Line type = "monotone"
            dataKey = "wind"
            stroke = "#10b981"
            strokeWidth = {
                3
            }
            dot = {
                false
            }
            name = "Wind"
            activeDot = {
                {
                    r: 6,
                    fill: '#10b981',
                    stroke: '#fff',
                    strokeWidth: 2
                }
            }
            /> <
            Line type = "monotone"
            dataKey = "netLoad"
            stroke = "#ef4444"
            strokeWidth = {
                3
            }
            dot = {
                false
            }
            name = "Net Load"
            strokeDasharray = "8 4"
            activeDot = {
                {
                    r: 6,
                    fill: '#ef4444',
                    stroke: '#fff',
                    strokeWidth: 2
                }
            }
            /> < /
            LineChart > <
            /ResponsiveContainer>
        ) : ( <
            div className = "chart-loading" > Waiting
            for simulation data... < /div>
        )
    } <
    /div> < /
div >

    {
        /* Agent Decision Log */
    } <
    div className = "log-card" >
    <
    div className = "log-header" >
    <
    h3 > AGENT DECISION LOG < /h3> < /
div > <
    div className = "log-body" > {
        decisions.length === 0 ? ( <
            div className = "log-empty" > No agent decisions yet.System is stable. < /div>
        ) : (
            decisions.map((d, i) => ( <
                div key = {
                    i
                }
                className = "log-entry" >
                <
                div className = "log-entry-header" >
                <
                span className = "log-action" > {
                    d.action.replace(/_/g, ' ').toUpperCase()
                } < /span> <
                span className = "log-step" > Step {
                    d.step
                } < /span> < /
                div > <
                div className = "log-stress" >
                Stress: {
                    formatNumber(d.stress)
                }
                MW {
                    d.stress > 0 && ( <
                        span className = "stress-change"
                        style = {
                            {
                                color: d.stress > 40000 ? '#ef4444' : '#10b981'
                            }
                        } >
                        ({
                            d.stress > 40000 ? '+' : ''
                        } {
                            formatNumber(d.stress - 40000)
                        }) <
                        /span>
                    )
                } <
                /div> <
                p className = "log-reasoning" > {
                    d.reasoning
                } < /p> < /
                div >
            ))
        )
    } <
    /div> < /
div > <
    /div>

{
    /* Right Column */
} <
div className = "content-right" > {
        /* Agent Decision */
    } <
    div className = "info-card" >
    <
    h4 > AGENT DECISION < /h4> <
div className = "decision-content" >
    <
    div className = "decision-icon" >
    <
    RobotIcon / >
    <
    /div> <
div className = "decision-text" >
    <
    span className = "decision-title" > {
        latest && latest.agent_action && latest.agent_action !== 'no_action' ?
        latest.agent_action.replace(/_/g, ' ').toUpperCase() : 'Monitoring — Grid Stable'
    } <
    /span> <
p className = "decision-reasoning" > {
        latest && (latest.action_reasoning || latest.reasoning) ?
        (latest.action_reasoning || latest.reasoning) : 'Grid operating within normal parameters'
    } <
    /p> < /
div > <
    /div> < /
div >

    {
        /* Cause Analysis */
    } <
    div className = "info-card" >
    <
    h4 > CAUSE ANALYSIS— INSTABILITY < /h4> <
div className = "cause-drivers" >
    <
    span className = "drivers-label" > DRIVERS < /span> <
div className = "driver-item" >
    <
    span > Demand Change < /span> <
span style = {
    {
        color: demand > 50000 ? '#ef4444' : '#10b981'
    }
} > {
    demand > 50000 ? '+' : ''
} {
    formatNumber(demand - 50000)
}
MW <
    /span> < /
div > <
    div className = "driver-item" >
    <
    span > Wind Variability < /span> <
span style = {
    {
        color: wind < 5000 ? '#ef4444' : '#10b981'
    }
} > {
    wind < 5000 ? '-' : '+'
} {
    formatNumber(wind - 8000)
}
MW <
    /span> < /
div > <
    div className = "driver-item" >
    <
    span > Solar Drop < /span> <
span style = {
    {
        color: solar < 3000 ? '#ef4444' : '#10b981'
    }
} > {
    solar < 3000 ? '+' : '-'
} {
    formatNumber(3000 - solar)
}
MW <
    /span> < /
div > <
    /div> < /
div >

    {
        /* Event Timeline */
    } <
    div className = "info-card" >
    <
    h4 > EVENT TIMELINE < /h4> <
div className = "timeline" > {
        events.length === 0 ? ( <
            div className = "timeline-empty" > No events yet.Start simulation. < /div>
        ) : (
            events.slice(0, 5).map((e, i) => ( <
                div key = {
                    i
                }
                className = "timeline-item" >
                <
                span className = {
                    `timeline-severity ${(e.severity || 'info').toLowerCase()}`
                } > < /span> <
                div className = "timeline-content" >
                <
                span className = "timeline-title" > {
                    e.title
                } < /span> <
                span className = "timeline-time" > {
                    e.timestamp ? formatTime(e.timestamp) : 'Just now'
                } <
                /span> < /
                div > <
                /div>
            ))
        )
    } <
    /div> < /
div > <
    /div> < /
div >

    {
        /* Raw Telemetry */
    } <
    div className = "telemetry-section" >
    <
    h3 > LAYER 3— RAW TELEMETRY < /h3> <
div className = "telemetry-table-container" >
    <
    table className = "telemetry-table" >
    <
    thead >
    <
    tr >
    <
    th > Step < /th> <
th > Demand MW < /th> <
th > Solar MW < /th> <
th > Wind MW < /th> <
th > EV MW < /th> <
th > Conventional MW < /th> <
th > Headroom MW < /th> <
th > Renew % < /th> <
th > Risk < /th> < /
tr > <
    /thead> <
tbody > {
        chartData.slice(-10).reverse().map((row, i) => ( <
            tr key = {
                i
            } >
            <
            td > {
                row.step
            } < /td> <
            td > {
                formatNumber(row.demand, 3)
            } < /td> <
            td style = {
                {
                    color: '#f59e0b'
                }
            } > {
                formatNumber(row.solar, 0)
            } < /td> <
            td style = {
                {
                    color: '#10b981'
                }
            } > {
                formatNumber(row.wind, 0)
            } < /td> <
            td style = {
                {
                    color: '#8b5cf6'
                }
            } > {
                formatNumber(row.evLoad, 1)
            } < /td> <
            td > {
                formatNumber(Math.max(0, row.demand - row.solar - row.wind), 3)
            } < /td> <
            td style = {
                {
                    color: '#10b981'
                }
            } > {
                formatNumber(Math.max(0, HISTORICAL_MAX_STRESS - row.stress), 3)
            } <
            /td> <
            td style = {
                {
                    color: row.solar + row.wind > row.demand * 0.2 ? '#10b981' : '#f59e0b'
                }
            } > {
                row.demand > 0 ? formatNumber((row.solar + row.wind) / row.demand * 100, 1) : '0'
            } %
            <
            /td> <
            td style = {
                {
                    color: row.stress > 50000 ? '#ef4444' : '#10b981'
                }
            } > {
                row.stress > 50000 ? 'HIGH' : 'LOW'
            } <
            /td> < /
            tr >
        ))
    } {
        chartData.length === 0 && ( <
            tr >
            <
            td colSpan = "9"
            className = "no-data" > No simulation data available < /td> < /
            tr >
        )
    } <
    /tbody> < /
table > <
    /div> <
p className = "telemetry-note" >
    Conventional MW = load on gas / coal / nuclear.Headroom = MW remaining before historical max stress(73, 410 MW). <
    /p> < /
div > <
    /div>
);
}