import React, {
    useState,
    useEffect,
    useRef
} from 'react';
import axios from 'axios';
import './App.css';

const API_URL = '';

// Icons as SVG components
const BoltIcon = () => ( <
    svg width = "24"
    height = "24"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    polygon points = "13 2 3 14 12 14 11 22 21 10 12 10 13 2" > < /polygon> < /
    svg >
);

const SunIcon = () => ( <
    svg width = "20"
    height = "20"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    circle cx = "12"
    cy = "12"
    r = "5" > < /circle> <
    line x1 = "12"
    y1 = "1"
    x2 = "12"
    y2 = "3" > < /line> <
    line x1 = "12"
    y1 = "21"
    x2 = "12"
    y2 = "23" > < /line> <
    line x1 = "4.22"
    y1 = "4.22"
    x2 = "5.64"
    y2 = "5.64" > < /line> <
    line x1 = "18.36"
    y1 = "18.36"
    x2 = "19.78"
    y2 = "19.78" > < /line> <
    line x1 = "1"
    y1 = "12"
    x2 = "3"
    y2 = "12" > < /line> <
    line x1 = "21"
    y1 = "12"
    x2 = "23"
    y2 = "12" > < /line> <
    line x1 = "4.22"
    y1 = "19.78"
    x2 = "5.64"
    y2 = "18.36" > < /line> <
    line x1 = "18.36"
    y1 = "5.64"
    x2 = "19.78"
    y2 = "4.22" > < /line> < /
    svg >
);

const WindIcon = () => ( <
    svg width = "20"
    height = "20"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    path d = "M9.59 4.59A2 2 0 1 1 11 8H2m10.59 11.41A2 2 0 1 0 14 16H2m15.73-8.27A2.5 2.5 0 1 1 19.5 12H2" > < /path> < /
    svg >
);

const CarIcon = () => ( <
    svg width = "20"
    height = "20"
    viewBox = "0 0 24 24"
    fill = "none"
    stroke = "currentColor"
    strokeWidth = "2" >
    <
    path d = "M14 16H9m10 0h3v-3.15a1 1 0 0 0-.84-.99L16 11l-2.7-3.6a1 1 0 0 0-.8-.4H5.24a2 2 0 0 0-1.8 1.1l-.8 1.63A6 6 0 0 0 2 12.42V16h2" > < /path> <
    circle cx = "6.5"
    cy = "16.5"
    r = "2.5" > < /circle> <
    circle cx = "16.5"
    cy = "16.5"
    r = "2.5" > < /circle> < /
    svg >
);

const PlayIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "currentColor" >
    <
    polygon points = "5 3 19 12 5 21 5 3" > < /polygon> < /
    svg >
);

const StopIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "currentColor" >
    <
    rect x = "6"
    y = "6"
    width = "12"
    height = "12" > < /rect> < /
    svg >
);

const StepIcon = () => ( <
    svg width = "16"
    height = "16"
    viewBox = "0 0 24 24"
    fill = "currentColor" >
    <
    polygon points = "5 4 15 12 5 20 5 4" > < /polygon> <
    line x1 = "19"
    y1 = "5"
    x2 = "19"
    y2 = "19" > < /line> < /
    svg >
);

const currentHour = new Date().getHours();

const DEMAND_BY_HOUR = {
    0: 43487,
    1: 43389,
    2: 44254,
    3: 46868,
    4: 52512,
    5: 59280,
    6: 63188,
    7: 64432,
    8: 65756,
    9: 66990,
    10: 66522,
    11: 65610,
    12: 64266,
    13: 63094,
    14: 61706,
    15: 61342,
    16: 61218,
    17: 60985,
    18: 59117,
    19: 56534,
    20: 53568,
    21: 50175,
    22: 46822,
    23: 44775,
};

const SOLAR_BY_HOUR = {
    0: 0,
    1: 0,
    2: 0,
    3: 0,
    4: 3,
    5: 652,
    6: 3334,
    7: 6897,
    8: 10329,
    9: 12877,
    10: 14354,
    11: 14397,
    12: 13592,
    13: 11761,
    14: 8974,
    15: 5430,
    16: 2054,
    17: 140,
    18: 0,
    19: 0,
    20: 0,
    21: 0,
    22: 0,
    23: 0,
};

const SLIDER_CONFIGS = {
    gridDemand: {
        label: 'GRID DEMAND',
        unit: 'MW',
        min: 31000,
        max: 78000,
        step: 500,
        default: DEMAND_BY_HOUR[currentHour],
        median: 55092,
        range: '31k-78k MW',
        icon: < BoltIcon / > ,
        color: '#3b82f6'
    },
    solarGeneration: {
        label: 'SOLAR GENERATION',
        unit: 'MW',
        min: 0,
        max: 33000,
        step: 100,
        default: SOLAR_BY_HOUR[currentHour],
        median: 164,
        range: '0-33k MW, Peak: ~14k MW at noon',
        icon: < SunIcon / > ,
        color: '#f59e0b'
    },
    windGeneration: {
        label: 'WIND GENERATION',
        unit: 'MW',
        min: 135,
        max: 46000,
        step: 500,
        default: 9018,
        median: 9018,
        range: '135-46k MW',
        icon: < WindIcon / > ,
        color: '#06b6d4'
    },
    evLoad: {
        label: 'EV LOAD',
        unit: 'MW',
        min: 0,
        max: 75,
        step: 1,
        default: 30,
        median: 30,
        range: '0-75 MW, Peak: ~75 MW late evening',
        icon: < CarIcon / > ,
        color: '#10b981'
    }
};

const DISTURBANCE_TYPES = [{
        value: 'none',
        label: 'None — Stable Baseline'
    },
    {
        value: 'solar_drop',
        label: 'Solar Generation Drop'
    },
    {
        value: 'wind_drop',
        label: 'Wind Generation Drop'
    },
    {
        value: 'ev_surge',
        label: 'EV Charging Surge'
    },
    {
        value: 'demand_spike',
        label: 'Demand Spike'
    },
    {
        value: 'combined',
        label: 'Combined (solar drop + EV surge)'
    },
    {
        value: 'blackout_risk',
        label: 'Blackout Risk (extreme)'
    }
];

function SliderCard({
    config,
    value,
    onChange,
    disabled
}) {
    const percentage = ((value - config.min) / (config.max - config.min)) * 100;

    return ( <
        div className = {
            `slider-card ${disabled ? 'disabled' : ''}`
        } >
        <
        div className = "slider-header" >
        <
        div className = "slider-icon"
        style = {
            {
                color: config.color
            }
        } > {
            config.icon
        } <
        /div> <
        div className = "slider-title-group" >
        <
        div className = "slider-label" > {
            config.label
        } < /div> <
        div className = "slider-hint" > Median: {
            config.median.toLocaleString()
        }
        MW | Range: {
            config.range
        } < /div> < /
        div > <
        div className = "slider-value" > {
            value.toLocaleString()
        } <
        span className = "slider-unit" > {
            config.unit
        } < /span> < /
        div > <
        /div> <
        div className = "slider-track-container" >
        <
        div className = "slider-track" >
        <
        div className = "slider-fill"
        style = {
            {
                width: `${percentage}%`,
                backgroundColor: config.color
            }
        } >
        <
        /div> < /
        div > <
        input type = "range"
        min = {
            config.min
        }
        max = {
            config.max
        }
        step = {
            config.step
        }
        value = {
            value
        }
        onChange = {
            (e) => onChange(Number(e.target.value))
        }
        disabled = {
            disabled
        }
        className = "slider-input" /
        >
        <
        div className = "slider-range-labels" >
        <
        span > {
            config.min.toLocaleString()
        } < /span> <
        span > {
            config.max.toLocaleString()
        } < /span> < /
        div > <
        /div> < /
        div >
    );
}

export default function App() {
    const defaults = {
        gridDemand: SLIDER_CONFIGS.gridDemand.default,
        solarGeneration: SLIDER_CONFIGS.solarGeneration.default,
        windGeneration: SLIDER_CONFIGS.windGeneration.default,
        evLoad: SLIDER_CONFIGS.evLoad.default
    };

    const [values, setValues] = useState(defaults);
    const [disturbanceType, setDisturbanceType] = useState('none');
    const [autoMode, setAutoMode] = useState(true);
    const [isRunning, setIsRunning] = useState(false);
    const [currentState, setCurrentState] = useState(null);
    const [status, setStatus] = useState('SYSTEM STANDBY');
    const [error, setError] = useState(null);
    const [timeOfDay, setTimeOfDay] = useState(currentHour);
    const [simMode, setSimMode] = useState('live'); // 'live' or 'custom'

    const isRunningRef = useRef(false);
    isRunningRef.current = isRunning;

    const totalGeneration = values.solarGeneration + values.windGeneration;
    const netBalance = totalGeneration - values.gridDemand - values.evLoad;

    const startPayload = () => ({
        grid_demand: values.gridDemand,
        solar_generation: values.solarGeneration,
        wind_generation: values.windGeneration,
        ev_load: values.evLoad,
        disturbance_type: disturbanceType === 'none' ? null : disturbanceType,
        auto_mode: autoMode,
        time_of_day: simMode === 'custom' ? timeOfDay : null,
        sim_mode: simMode,
    });

    const handleStart = async () => {
        try {
            await axios.post(`${API_URL}/simulation/start`, startPayload());
            setIsRunning(true);
            setStatus('SIMULATION ACTIVE');
            setError(null);
        } catch (e) {
            setError('Failed to start: ' + e.message);
        }
    };

    const handleStop = async () => {
        try {
            await axios.post(`${API_URL}/simulation/stop`);
            setIsRunning(false);
            setStatus('SYSTEM STANDBY');
        } catch (e) {
            setError('Failed to stop: ' + e.message);
        }
    };

    const handleStep = async () => {
        try {
            const res = await axios.post(`${API_URL}/simulation/step`, {});
            setCurrentState(res.data);
            const hour = res.data.hour !== undefined ? res.data.hour : currentHour;
            const minute = res.data.sim_minute !== undefined ? res.data.sim_minute : 0;
            const modeTag = res.data.sim_mode === 'custom' ? 'SIM' : 'LIVE';
            setStatus(`STEP ${res.data.time_step} — ${hour.toString().padStart(2,'0')}:${minute.toString().padStart(2,'0')} [${modeTag}] — RISK ${(res.data.risk_score && res.data.risk_score.toFixed(1)) || 0}/100`);
            setError(null);
        } catch (e) {
            setError('Step failed: ' + e.message);
        }
    };

    const handleTimeChange = (newHour) => {
        setTimeOfDay(parseInt(newHour));
        // Auto-update solar and demand based on time of day
        setValues(prev => ({
            ...prev,
            solarGeneration: SOLAR_BY_HOUR[parseInt(newHour)] || 0,
            gridDemand: DEMAND_BY_HOUR[parseInt(newHour)] || 55000
        }));
    };

    useEffect(() => {
        if (!isRunning) return;
        const id = setInterval(() => {
            if (isRunningRef.current) handleStep();
        }, 2000);
        return () => clearInterval(id);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [isRunning]);

    return ( <
        div className = "app-container" > {
            /* Header */ } <
        header className = "app-header" >
        <
        div className = "header-left" >
        <
        div className = "logo" >
        <
        BoltIcon / >
        <
        /div> <
        div className = "header-title" >
        <
        h1 > AGSE Input Dashboard < /h1> <
        p > Autonomous Grid Stabilization Engine < /p> < /
        div > <
        /div> <
        div className = {
            `status-badge ${isRunning ? 'active' : 'standby'}`
        } > {
            status
        } <
        /div> < /
        header >

        {
            /* Main Content */ } <
        main className = "main-content" > {
            error && ( <
                div className = "error-banner"
                onClick = {
                    () => setError(null)
                } > {
                    error
                } <
                /div>
            )
        }

        <
        div className = "dashboard-grid" > {
            /* Left Column - Baseline Conditions */ } <
        div className = "panel" >
        <
        div className = "panel-header" >
        <
        div className = "panel-icon" > ⚡ < /div> <
        h2 > BASELINE GRID CONDITIONS < /h2> < /
        div > <
        p className = "panel-description" >
        Initial parameters locked at system start.Agent responds to these conditions autonomously during runtime. <
        /p>

        <
        div className = "sliders-container" > {
            Object.entries(SLIDER_CONFIGS).map(([key, config]) => ( <
                SliderCard key = {
                    key
                }
                config = {
                    config
                }
                value = {
                    values[key]
                }
                onChange = {
                    (v) => setValues(prev => ({
                        ...prev,
                        [key]: v
                    }))
                }
                disabled = {
                    isRunning
                }
                />
            ))
        } <
        /div> < /
        div >

        {
            /* Right Column - Disturbance Configuration */ } <
        div className = "panel" >
        <
        div className = "panel-header" >
        <
        div className = "panel-icon" > ⚠ < /div> <
        h2 > DISTURBANCE CONFIGURATION < /h2> < /
        div > <
        p className = "panel-description" >
        Disturbance fires once at step 1. Agent attempts autonomous grid recovery. <
        /p>

        <
        div className = "disturbance-section" >
        <
        label className = "field-label" > SIMULATION TIME MODE < /label> <
        div className = "sim-mode-toggle" >
        <
        button className = {
            `sim-mode-btn ${simMode === 'live' ? 'active' : ''}`
        }
        onClick = {
            () => setSimMode('live')
        }
        disabled = {
            isRunning
        } > 🕐Live Clock < /button> <
        button className = {
            `sim-mode-btn ${simMode === 'custom' ? 'active' : ''}`
        }
        onClick = {
            () => setSimMode('custom')
        }
        disabled = {
            isRunning
        } > 🎛Custom Time < /button> < /
        div > {
            simMode === 'live' ? ( <
                p className = "time-hint" > Using real system clock.Simulation advances with actual time. < /p>
            ) : ( <
                div > <
                label className = "field-label"
                style = {
                    {
                        marginTop: '10px'
                    }
                } > START HOUR < /label> <
                select value = {
                    timeOfDay
                }
                onChange = {
                    (e) => handleTimeChange(e.target.value)
                }
                disabled = {
                    isRunning
                }
                className = "disturbance-select" > {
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
                            i >= 6 && i < 18 ? ' Day' : ' Night'
                        } <
                        /option>
                    ))
                } <
                /select> <
                p className = "time-hint" >
                Each step = 1 minute.Solar: {
                    (SOLAR_BY_HOUR[timeOfDay] && SOLAR_BY_HOUR[timeOfDay].toLocaleString()) || 0
                }
                MW | Demand: {
                    (DEMAND_BY_HOUR[timeOfDay] && DEMAND_BY_HOUR[timeOfDay].toLocaleString()) || 55000
                }
                MW <
                /p> < /
                div >
            )
        } <
        /div>

        <
        div className = "disturbance-section" >
        <
        label className = "field-label" > DISTURBANCE TYPE < /label> <
        select value = {
            disturbanceType
        }
        onChange = {
            (e) => setDisturbanceType(e.target.value)
        }
        disabled = {
            isRunning
        }
        className = "disturbance-select" > {
            DISTURBANCE_TYPES.map(type => ( <
                option key = {
                    type.value
                }
                value = {
                    type.value
                } > {
                    type.label
                } <
                /option>
            ))
        } <
        /select> < /
        div >

        <
        div className = "autonomous-toggle" >
        <
        label className = "toggle-switch" >
        <
        input type = "checkbox"
        checked = {
            autoMode
        }
        onChange = {
            (e) => setAutoMode(e.target.checked)
        }
        disabled = {
            isRunning
        }
        /> <
        span className = "toggle-slider" > < /span> < /
        label > <
        div className = "toggle-label" >
        <
        span className = "toggle-title" > Autonomous Agent Mode < /span> <
        span className = "toggle-description" >
        Enable real - time monitoring and automated response to grid instability <
        /span> < /
        div > <
        /div>

        {
            /* Summary Cards */ } <
        div className = "summary-cards" >
        <
        div className = "summary-card" >
        <
        div className = "summary-label" > TOTAL GENERATION < /div> <
        div className = "summary-value" > {
            totalGeneration.toLocaleString()
        } < /div> <
        div className = "summary-unit" > MW < /div> < /
        div > <
        div className = "summary-card" >
        <
        div className = "summary-label" > NET BALANCE < /div> <
        div className = {
            `summary-value ${netBalance < 0 ? 'negative' : ''}`
        } > {
            netBalance >= 0 ? '+' : ''
        } {
            netBalance.toLocaleString()
        } <
        /div> <
        div className = "summary-unit" > MW < /div> < /
        div > <
        /div> < /
        div > <
        /div>

        {
            /* Control Bar */ } <
        div className = "control-bar" >
        <
        p className = "control-hint" > {
            isRunning ? 'System controls are locked during active simulation' : 'Configure parameters and click Start to begin'
        } <
        /p> <
        div className = "control-buttons" >
        <
        button onClick = {
            handleStart
        }
        disabled = {
            isRunning
        }
        className = "btn btn-primary" >
        <
        PlayIcon / >
        Start <
        /button> <
        button onClick = {
            handleStop
        }
        disabled = {
            !isRunning
        }
        className = "btn btn-secondary" >
        <
        StopIcon / >
        Stop <
        /button> <
        button onClick = {
            handleStep
        }
        disabled = {
            isRunning
        }
        className = "btn btn-secondary" >
        <
        StepIcon / >
        Single Step <
        /button> < /
        div > <
        /div> < /
        main > <
        /div>
    );
}