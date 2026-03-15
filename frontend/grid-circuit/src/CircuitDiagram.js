import React, { useState, useEffect, useRef } from 'react';
import './CircuitDiagram.css';

const API_URL = 'http://localhost:8000';
const WS_URL = 'ws://localhost:8000/ws/circuit';

// Color scheme
const COLORS = {
    bg: '#0a0a0f',
    panel: '#1a1a2e',
    border: '#2d2d44',
    text: '#ffffff',
    textMuted: '#8b8b9e',
    green: '#10b981',
    greenBg: 'rgba(16, 185, 129, 0.15)',
    red: '#ef4444',
    redBg: 'rgba(239, 68, 68, 0.15)',
    yellow: '#f59e0b',
    yellowBg: 'rgba(245, 158, 11, 0.15)',
    purple: '#8b5cf6',
    purpleBg: 'rgba(139, 92, 246, 0.15)',
    blue: '#3b82f6',
    blueBg: 'rgba(59, 130, 246, 0.15)'
};

// Icons
const ZapIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "currentColor" >
    <
    polygon points = "13 2 3 14 12 14 11 22 21 10 12 10 13 2" / >
    <
    /svg>
);

const RouteIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    path d = "M4 16v-2.38C4 11.5 2.97 10.5 3 8c.03-2.72 1.49-6 4.5-6C9.37 2 11 3.8 11 8c0 1.25-.38 2.25-1 3.25" / >
    <
    path d = "M20 16v-2.38c0-2.12 1.03-3.12 1-5.62-.03-2.72-1.49-6-4.5-6C14.63 2 13 3.8 13 8c0 1.25.38 2.25 1 3.25" / >
    <
    path d = "M8 14v.5" / >
    <
    path d = "M16 14v.5" / >
    <
    path d = "M12 16v.5" / >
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

const RefreshIcon = () => ( <
    svg width = "14"
    height = "14"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    polyline points = "23 4 23 10 17 10" / >
    <
    path d = "M20.49 15a9 9 0 1 1-2.12-9.36L23 10" / >
    <
    /svg>
);

const BookIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    path d = "M4 19.5A2.5 2.5 0 0 1 6.5 17H20" / >
    <
    path d = "M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" / >
    <
    /svg>
);

// Status Badge Component
const StatusBadge = ({ status, isLive }) => ( <
    div className = "status-header" >
    <
    div className = { `status-badge ${status.toLowerCase()}` } >
    <
    span className = "status-dot" > < /span> <
    span className = "status-text" > { status } < /span> < /
    div > {
        isLive && ( <
            div className = "live-indicator" >
            <
            span className = "live-dot" > < /span> <
            span className = "live-text" > LIVE < /span> < /
            div >
        )
    } <
    /div>
);

// EV Price Card
const EVPriceCard = ({ price, tier, load }) => ( <
    div className = "panel ev-price-panel" >
    <
    div className = "panel-header" >
    <
    ZapIcon / >
    <
    span > EV CHARGING PRICE < /span> < /
    div > <
    div className = "panel-content" >
    <
    div className = "price-display" >
    <
    span className = "price-value" > $ { price } < /span> <
    span className = "price-unit" > /kWh</span >
    <
    /div> <
    div className = "price-tier" > { tier } < /div> <
    div className = "load-bar" >
    <
    div className = "load-fill"
    style = {
        { width: `${load}%` }
    } > < /div> < /
    div > <
    /div> < /
    div >
);

// AI Reroute Card
const AIRerouteCard = ({ reroutes }) => ( <
    div className = "panel ai-reroute-panel" >
    <
    div className = "panel-header" >
    <
    RouteIcon / >
    <
    span > AI AUTO - REROUTED({ reroutes.length }) < /span> < /
    div > <
    div className = "panel-content" > {
        reroutes.length === 0 ? ( <
            div className = "empty-state" > No active reroutes < /div>
        ) : (
            reroutes.slice(0, 3).map((route, i) => ( <
                div key = { i }
                className = "reroute-path" >
                <
                span className = "from" > { route.from } < /span> <
                span className = "arrow" > → < /span> <
                span className = "via" > via { route.via } < /span> <
                span className = "reroute-time" > { route.time } < /span> < /
                div >
            ))
        )
    } <
    /div> < /
    div >
);

// Active Faults Panel
const ActiveFaultsPanel = ({ faults, onClear }) => ( <
    div className = "panel faults-panel" >
    <
    div className = "panel-header" >
    <
    AlertIcon / >
    <
    span > ACTIVE FAULTS({ faults.length }) < /span> < /
    div > <
    div className = "panel-content" > {
        faults.length === 0 ? ( <
            div className = "empty-state" > No active faults < /div>
        ) : (
            faults.map((fault, i) => ( <
                div key = { i }
                className = "fault-item" >
                <
                div className = "fault-info" >
                <
                span className = "fault-line" > { fault.lineId || fault.line } < /span> <
                span className = "fault-time" > { fault.timestamp || 'Just now' } < /span> < /
                div > <
                button className = "clear-btn"
                onClick = {
                    () => onClear(fault)
                } >
                <
                RefreshIcon / > RESTORE <
                /button> < /
                div >
            ))
        )
    } <
    /div> < /
    div >
);

// Active Reroutes Panel
const ActiveReroutesPanel = ({ reroutes }) => ( <
    div className = "panel reroutes-panel" >
    <
    div className = "panel-header" >
    <
    RouteIcon / >
    <
    span > ACTIVE REROUTES({ reroutes.length }) < /span> < /
    div > <
    div className = "panel-content" > {
        reroutes.length === 0 ? ( <
            div className = "empty-state" > No active reroutes < /div>
        ) : (
            reroutes.map((route, i) => ( <
                div key = { i }
                className = "reroute-item" >
                <
                div className = "reroute-info" >
                <
                span className = "reroute-from" > { route.from } < /span> <
                span className = "reroute-arrow" > → < /span> <
                span className = "reroute-via" > { route.via } < /span> < /
                div > <
                span className = "reroute-time" > { route.time } < /span> < /
                div >
            ))
        )
    } <
    /div> < /
    div >
);

// Story Log Component - Shows narrative logs
const StoryLog = ({ logs }) => ( <
    div className = "log-summaries" >
    <
    div className = "log-header" >
    <
    BookIcon / >
    <
    h3 > GRID EVENT LOG < /h3> < /
    div > <
    div className = "log-list" > {
        logs.length === 0 ? ( <
            div className = "empty-state" > No events yet.The grid is operating normally. < /div>
        ) : (
            logs.map((log, i) => ( <
                div key = { i }
                className = { `story-entry ${log.type}` } >
                <
                div className = "story-header" >
                <
                span className = "story-time" > { log.timestamp } < /span> <
                span className = { `story-badge ${log.type}` } > { log.type } < /span> < /
                div > <
                h4 className = "story-title" > { log.title } < /h4> <
                p className = "story-problem" > < strong > Issue: < /strong> {log.problem}</p >
                <
                p className = "story-impact" > < strong > Impact: < /strong> {log.impact}</p > {
                    log.resolution && ( <
                        p className = "story-resolution" > < strong > Resolution: < /strong> {log.resolution}</p >
                    )
                } {
                    log.aiAction && ( <
                        div className = "ai-action" >
                        <
                        span className = "ai-label" > AI Action: < /span> <
                        span className = "ai-text" > { log.aiAction } < /span> < /
                        div >
                    )
                } <
                /div>
            ))
        )
    } <
    /div> < /
    div >
);

// Circuit Visualization Component
const CircuitVisualization = ({ topology, selectedItem, onSelect, activeFaults, activeReroutes }) => {
    if (!topology) return null;

    // Create a map of substation positions
    const substationMap = {};
    if (topology.substations) {
        topology.substations.forEach(sub => {
            substationMap[sub.id] = sub;
        });
    }

    // Calculate bounds
    const bounds = { minX: 0, minY: 0, maxX: 800, maxY: 600 };
    if (topology.substations) {
        topology.substations.forEach(sub => {
            bounds.minX = Math.min(bounds.minX, sub.x - 60);
            bounds.minY = Math.min(bounds.minY, sub.y - 60);
            bounds.maxX = Math.max(bounds.maxX, sub.x + 60);
            bounds.maxY = Math.max(bounds.maxY, sub.y + 60);
        });
    }
    const viewBoxWidth = bounds.maxX - bounds.minX;
    const viewBoxHeight = bounds.maxY - bounds.minY;

    // Check if a line is part of a reroute
    const isRerouteLine = (lineId) => {
        return activeReroutes.some(r => r.from === lineId || r.via.includes(lineId));
    };

    return ( <
        div className = "circuit-viz" >
        <
        svg viewBox = { `${bounds.minX} ${bounds.minY} ${viewBoxWidth} ${viewBoxHeight}` }
        className = "circuit-svg" >
        <
        defs >
        <
        filter id = "glow"
        x = "-50%"
        y = "-50%"
        width = "200%"
        height = "200%" >
        <
        feGaussianBlur stdDeviation = "3"
        result = "coloredBlur" / >
        <
        feMerge >
        <
        feMergeNode in = "coloredBlur" / >
        <
        feMergeNode in = "SourceGraphic" / >
        <
        /feMerge> < /
        filter > <
        pattern id = "grid"
        width = "40"
        height = "40"
        patternUnits = "userSpaceOnUse" >
        <
        path d = "M 40 0 L 0 0 0 40"
        fill = "none"
        stroke = "#1a1a2e"
        strokeWidth = "0.5" / >
        <
        /pattern> < /
        defs > <
        rect x = { bounds.minX }
        y = { bounds.minY }
        width = { viewBoxWidth }
        height = { viewBoxHeight }
        fill = "url(#grid)" / >

        { /* Power Lines */ } {
            topology.lines && topology.lines.map(line => {
                    const fromSub = substationMap[line.from];
                    const toSub = substationMap[line.to];
                    if (!fromSub || !toSub) return null;

                    const isSelected = selectedItem && selectedItem.id === line.id;
                    const isFault = activeFaults.some(f => f.lineId === line.id || f.line === line.id);
                    const isReroute = isRerouteLine(line.id);

                    // Determine line style
                    let lineColor = COLORS.green;
                    let strokeDasharray = "none";
                    let strokeWidth = isSelected ? 5 : 3;

                    if (isFault) {
                        lineColor = COLORS.red;
                        strokeDasharray = "8,4"; // Dotted line for faults
                        strokeWidth = isSelected ? 6 : 4;
                    } else if (isReroute) {
                        lineColor = COLORS.purple;
                        strokeWidth = isSelected ? 5 : 4;
                    }

                    return ( <
                            g key = { line.id }
                            className = "line-group" > { /* Invisible wider line for easier clicking */ } <
                            line x1 = { fromSub.x }
                            y1 = { fromSub.y }
                            x2 = { toSub.x }
                            y2 = { toSub.y }
                            stroke = "transparent"
                            strokeWidth = { 20 }
                            strokeLinecap = "round"
                            className = "click-target"
                            onClick = {
                                () => onSelect(line)
                            }
                            /> <
                            line x1 = { fromSub.x }
                            y1 = { fromSub.y }
                            x2 = { toSub.x }
                            y2 = { toSub.y }
                            stroke = { lineColor }
                            strokeWidth = { strokeWidth }
                            strokeLinecap = "round"
                            strokeDasharray = { strokeDasharray }
                            filter = { isFault ? "url(#glow)" : "" }
                            className = { `power-line ${isSelected ? 'selected' : ''} ${isFault ? 'fault' : ''} ${isReroute ? 'reroute' : ''}` }
                            onClick = {
                                () => onSelect(line)
                            }
                            /> {
                            isFault && ( <
                                g transform = { `translate(${(fromSub.x + toSub.x) / 2 - 8}, ${(fromSub.y + toSub.y) / 2 - 8})` } >
                                <
                                polygon points = "8,0 2,8 6,8 4,16 12,6 7,6"
                                fill = { COLORS.red }
                                className = "fault-bolt" >
                                <
                                animate attributeName = "opacity"
                                values = "1;0.3;1"
                                dur = "0.5s"
                                repeatCount = "indefinite" / >
                                <
                                /polygon> < /
                                g >
                            )
                        } {
                            isReroute && !isFault && ( <
                                circle cx = {
                                    (fromSub.x + toSub.x) / 2
                                }
                                cy = {
                                    (fromSub.y + toSub.y) / 2
                                }
                                r = "4"
                                fill = { COLORS.purple }
                                className = "reroute-indicator" /
                                >
                            )
                        } <
                        text x = {
                            (fromSub.x + toSub.x) / 2
                        }
                    y = {
                        (fromSub.y + toSub.y) / 2 - 10
                    }
                    textAnchor = "middle"
                    fill = { isFault ? COLORS.red : COLORS.textMuted }
                    fontSize = "10"
                    fontWeight = "600"
                    onClick = {
                        () => onSelect(line)
                    }
                    style = {
                            { cursor: 'pointer' }
                        } > { line.id } <
                        /text> < /
                        g >
                );
            })
    }

    { /* Substations */ } {
        topology.substations && topology.substations.map(sub => {
            const isSelected = selectedItem && selectedItem.id === sub.id;
            const hasFault = activeFaults.some(f => {
                const line = topology.lines.find(l => l.id === (f.lineId || f.line));
                return line && (line.from === sub.id || line.to === sub.id);
            });

            const statusColor = hasFault ? COLORS.red : COLORS.green;

            return ( <
                g key = { sub.id }
                transform = { `translate(${sub.x}, ${sub.y})` }
                onClick = {
                    () => onSelect(sub)
                }
                className = "substation-group" >
                <
                circle r = "30"
                fill = "none"
                stroke = { statusColor }
                strokeWidth = { isSelected ? 4 : 2 }
                className = "status-ring" / >
                <
                circle r = "24"
                fill = { COLORS.panel }
                stroke = "#4b5563"
                strokeWidth = "2" / >
                <
                circle r = "20"
                fill = { hasFault ? 'rgba(239, 68, 68, 0.2)' : 'rgba(16, 185, 129, 0.2)' }
                /> <
                text y = "-35"
                textAnchor = "middle"
                fill = { COLORS.text }
                fontSize = "10"
                fontWeight = "600" > { sub.name } <
                /text> <
                text y = "5"
                textAnchor = "middle"
                fill = { hasFault ? COLORS.red : COLORS.green }
                fontSize = "9"
                fontWeight = "700" > { hasFault ? 'FAULT' : 'OK' } <
                /text> < /
                g >
            );
        })
    } <
    /svg> < /
    div >
);
};

// Main Component
const CircuitDiagram = () => {
    const [topology, setTopology] = useState(null);
    const [selectedItem, setSelectedItem] = useState(null);
    const [storyLogs, setStoryLogs] = useState([]);
    const [evPrice] = useState({ price: '0.12', tier: 'Standard', load: 30.4 });
    const [activeFaults, setActiveFaults] = useState([]);
    const [activeReroutes, setActiveReroutes] = useState([]);
    const [gridStatus, setGridStatus] = useState('STABLE');
    const [isLive, setIsLive] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const wsRef = useRef(null);

    // Fetch topology on mount
    useEffect(() => {
        fetchTopology();
    }, []);

    const fetchTopology = async() => {
        try {
            const res = await fetch(`${API_URL}/circuit/status`);
            const data = await res.json();
            setTopology(data);
        } catch (err) {
            console.error('Failed to fetch topology:', err);
        }
    };

    // WebSocket connection
    useEffect(() => {
        let ws = null;
        let reconnectTimer = null;

        const connect = () => {
            try {
                ws = new WebSocket(WS_URL);
                wsRef.current = ws;

                ws.onopen = () => setIsLive(true);
                ws.onclose = () => {
                    setIsLive(false);
                    reconnectTimer = setTimeout(connect, 3000);
                };
                ws.onerror = () => {};
                ws.onmessage = (e) => {
                    try {
                        const data = JSON.parse(e.data);
                        if (data.substations || data.lines) {
                            setTopology(data);
                        }
                    } catch (err) {}
                };
            } catch (err) {}
        };
        connect();

        return () => {
            if (reconnectTimer) clearTimeout(reconnectTimer);
            if (ws) {
                ws.onclose = null;
                ws.close();
            }
        };
    }, []);

    // Generate story log for an event
    const generateStoryLog = (type, details) => {
        const timestamp = new Date().toLocaleTimeString();

        const stories = {
            FAULT: {
                type: 'fault',
                title: `Power Line ${details.lineId} Fault Detected`,
                problem: `Line ${details.lineId} experienced a critical fault due to ${details.cause || 'unexpected load surge'}. The line was carrying ${details.load || 'high'} MW when the fault occurred.`,
                impact: `Power delivery to ${details.affectedSubstations || 'connected substations'} was interrupted. Grid stability dropped temporarily as the system rerouted power.`,
                aiAction: 'AI immediately detected the anomaly and initiated emergency rerouting protocols within 200ms.'
            },
            REROUTE: {
                type: 'action',
                title: 'AI Autonomous Rerouting Executed',
                problem: `Alternative power pathways needed due to ${details.lineId} being offline.`,
                impact: `Power was successfully rerouted through ${details.via || 'backup lines'} maintaining 99.9% uptime for all substations.`,
                aiAction: `AI calculated optimal path through ${details.via || 'L2 → L6 → L12'} based on real-time load analysis, minimizing transmission losses.`
            },
            RESTORATION: {
                type: 'restoration',
                title: `Line ${details.lineId} Restored to Service`,
                problem: `Line ${details.lineId} was previously faulted and offline.`,
                impact: `Normal power flow resumed. Grid stability improved significantly.`,
                resolution: `Maintenance crews cleared the fault and verified line integrity. AI confirmed safe reconnection parameters.`,
                aiAction: 'AI performed post-restoration verification and rebalanced load distribution across the network.'
            }
        };

        const story = stories[type];
        return {
            timestamp,
            ...story,
            ...details
        };
    };

    // Simulate fault on a line
    const simulateFault = async(lineId) => {
        setIsLoading(true);
        try {
            const response = await fetch(`${API_URL}/circuit/simulate-fault`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ line_id: lineId })
            });
            const data = await response.json();

            if (data.fault_line || data.status === 'FAULT') {
                // Add fault
                const newFault = {
                    lineId: lineId,
                    line: lineId,
                    timestamp: new Date().toLocaleTimeString(),
                    affectedSubstations: (data.affected_substations && data.affected_substations.join(', ')) || 'SS1, SS2, SS3'
                };
                setActiveFaults(prev => [...prev, newFault]);
                setGridStatus('CRITICAL');

                // Add FAULT story log
                const faultStory = generateStoryLog('FAULT', {
                    lineId,
                    cause: 'overload condition',
                    load: '15,000',
                    affectedSubstations: (data.affected_substations && data.affected_substations.join(', ')) || 'SS1, SS2, SS3'
                });
                setStoryLogs(prev => [faultStory, ...prev]);

                // Add REROUTE story log
                const viaPath = (data.routing_plan && data.routing_plan.route_changes && data.routing_plan.route_changes[0] && data.routing_plan.route_changes[0].via) || 'L2 → L6 → L12';
                const rerouteStory = generateStoryLog('REROUTE', {
                    lineId,
                    via: viaPath
                });
                setStoryLogs(prev => [rerouteStory, ...prev]);

                // Add reroute to active list
                const newReroute = {
                    from: lineId,
                    via: viaPath,
                    time: new Date().toLocaleTimeString(),
                    id: Date.now()
                };
                setActiveReroutes(prev => [...prev, newReroute]);

                await fetchTopology();
            }
        } catch (err) {
            console.error('Failed to simulate fault:', err);
            // Fallback
            const newFault = { lineId, line: lineId, timestamp: new Date().toLocaleTimeString() };
            setActiveFaults(prev => [...prev, newFault]);
            setGridStatus('CRITICAL');

            setStoryLogs(prev => [
                generateStoryLog('FAULT', { lineId, cause: 'overload', load: '15,000', affectedSubstations: 'SS1, SS2' }),
                generateStoryLog('REROUTE', { lineId, via: 'L2 → L6 → L12' }),
                ...prev
            ]);

            setActiveReroutes(prev => [...prev, { from: lineId, via: 'L2 → L6 → L12', time: new Date().toLocaleTimeString(), id: Date.now() }]);
        }
        setIsLoading(false);
    };

    // Restore a line
    const restoreLine = async(lineId) => {
        setIsLoading(true);
        try {
            const response = await fetch(`${API_URL}/circuit/restore`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ line_id: lineId })
            });
            const data = await response.json();

            if (data.restored_line || data.success) {
                setActiveFaults(prev => prev.filter(f => f.lineId !== lineId && f.line !== lineId));
                setActiveReroutes(prev => prev.filter(r => r.from !== lineId));

                const remaining = activeFaults.filter(f => f.lineId !== lineId && f.line !== lineId).length - 1;
                if (remaining <= 0) setGridStatus('STABLE');

                // Add RESTORATION story log
                const restoreStory = generateStoryLog('RESTORATION', { lineId });
                setStoryLogs(prev => [restoreStory, ...prev]);

                await fetchTopology();
            }
        } catch (err) {
            console.error('Failed to restore line:', err);
            setActiveFaults(prev => prev.filter(f => f.lineId !== lineId && f.line !== lineId));
            setActiveReroutes(prev => prev.filter(r => r.from !== lineId));

            const remaining = activeFaults.filter(f => f.lineId !== lineId && f.line !== lineId).length;
            if (remaining === 0) setGridStatus('STABLE');

            setStoryLogs(prev => [generateStoryLog('RESTORATION', { lineId }), ...prev]);
        }
        setIsLoading(false);
    };

    // Reset all
    const resetAll = async() => {
        setIsLoading(true);
        for (const fault of activeFaults) {
            await restoreLine(fault.lineId || fault.line);
        }
        setActiveFaults([]);
        setActiveReroutes([]);
        setGridStatus('STABLE');
        await fetchTopology();
        setIsLoading(false);
    };

    return ( <
        div className = "circuit-container" >
        <
        StatusBadge status = { gridStatus }
        isLive = { isLive }
        />

        <
        div className = "circuit-grid" >
        <
        div className = "left-panel" >
        <
        EVPriceCard price = { evPrice.price }
        tier = { evPrice.tier }
        load = { evPrice.load }
        />

        <
        AIRerouteCard reroutes = { activeReroutes }
        />

        <
        ActiveFaultsPanel faults = { activeFaults }
        onClear = {
            (fault) => restoreLine(fault.lineId || fault.line)
        }
        />

        <
        ActiveReroutesPanel reroutes = { activeReroutes }
        />

        {
            selectedItem && selectedItem.id && selectedItem.id.startsWith('L') && ( <
                div className = "panel action-panel" >
                <
                div className = "panel-header" >
                <
                span > Line Actions: { selectedItem.id } < /span> < /
                div > <
                div className = "panel-content" >
                <
                button className = "action-btn fault-btn"
                onClick = {
                    () => simulateFault(selectedItem.id)
                }
                disabled = { isLoading || activeFaults.some(f => f.lineId === selectedItem.id || f.line === selectedItem.id) } > { isLoading ? 'Processing...' : 'Simulate Fault' } <
                /button> <
                button className = "action-btn restore-btn"
                onClick = {
                    () => restoreLine(selectedItem.id)
                }
                disabled = { isLoading || !activeFaults.some(f => f.lineId === selectedItem.id || f.line === selectedItem.id) } > { isLoading ? 'Processing...' : 'Restore Line' } <
                /button> < /
                div > <
                /div>
            )
        }

        <
        div className = "panel action-panel" >
        <
        div className = "panel-header" >
        <
        span > Global Actions < /span> < /
        div > <
        div className = "panel-content" >
        <
        button className = "action-btn restore-btn"
        onClick = { resetAll }
        disabled = { isLoading } > { isLoading ? 'Processing...' : 'Reset All Faults' } <
        /button> < /
        div > <
        /div> < /
        div >

        <
        div className = "center-panel" > {
            selectedItem && selectedItem.id && ( <
                div className = "selection-indicator" >
                Selected: { selectedItem.id } <
                /div>
            )
        } <
        CircuitVisualization topology = { topology }
        selectedItem = { selectedItem }
        onSelect = { setSelectedItem }
        activeFaults = { activeFaults }
        activeReroutes = { activeReroutes }
        /> < /
        div > <
        /div>

        <
        StoryLog logs = { storyLogs }
        /> < /
        div >
    );
};

export default CircuitDiagram;