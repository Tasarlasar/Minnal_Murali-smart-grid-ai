import React, { useState, useEffect } from 'react';
import {
  Container, Paper, Typography, Slider, Button,
  FormControl, InputLabel, Select, MenuItem,
  Switch, FormControlLabel, Grid, Box, Alert, Chip
} from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import StopIcon from '@mui/icons-material/Stop';
import SkipNextIcon from '@mui/icons-material/SkipNext';
import axios from 'axios';
import './App.css';

const API_URL = 'http://localhost:8000';

// ── Slider configs grounded in real training data ranges ──────────────────────
// Source: smart_grid_master_dataset.csv (50,401 records, 2014-2020)
const SLIDERS = [
  {
    key: 'gridDemand',
    label: 'Grid Demand',
    unit: 'MW',
    min: 35000, max: 78000, step: 500,
    default: 55000,
    hint: 'Real data: median 55,092 MW  |  range 31k – 78k MW',
  },
  {
    key: 'solarGeneration',
    label: 'Solar Generation (capacity)',
    unit: 'MW',
    min: 0, max: 33000, step: 500,
    default: 5000,
    hint: 'Real data: median 164 MW (night/winter)  |  p95 20,267 MW (summer noon)',
  },
  {
    key: 'windGeneration',
    label: 'Wind Generation',
    unit: 'MW',
    min: 0, max: 46000, step: 500,
    default: 9000,
    hint: 'Real data: median 9,018 MW  |  p95 30,592 MW',
  },
  {
    key: 'evLoad',
    label: 'EV Load',
    unit: 'MW',
    min: 0, max: 75, step: 1,
    default: 30,
    hint: 'Real data: median 30 MW  |  max 75 MW',
  },
];

const RISK_COLOR = { LOW: 'success', MODERATE: 'info', HIGH: 'warning', CRITICAL: 'error' };

function SliderRow({ config, value, onChange, disabled }) {
  return (
    <Box sx={{ mt: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
        <Typography variant="body1">{config.label}</Typography>
        <Typography variant="body2" fontWeight="bold">
          {value.toLocaleString()} {config.unit}
        </Typography>
      </Box>
      <Slider
        value={value}
        onChange={(_, v) => onChange(v)}
        min={config.min}
        max={config.max}
        step={config.step}
        disabled={disabled}
        marks={[
          { value: config.min, label: `${(config.min/1000).toFixed(0)}k` },
          { value: config.max, label: `${(config.max/1000).toFixed(0)}k` },
        ]}
        sx={{ mt: 0.5 }}
      />
      <Typography variant="caption" color="text.secondary">{config.hint}</Typography>
    </Box>
  );
}

export default function App() {
  const defaults = Object.fromEntries(SLIDERS.map(s => [s.key, s.default]));

  const [values, setValues]           = useState(defaults);
  const [disturbanceType, setDist]    = useState('none');
  const [disturbanceMag, setMag]      = useState(0.5);
  const [autoMode, setAutoMode]       = useState(true);
  const [isRunning, setIsRunning]     = useState(false);
  const [currentState, setCurrentState] = useState(null);
  const [status, setStatus]           = useState(null);
  const [error, setError]             = useState(null);

  const payload = () => ({
    grid_demand:        values.gridDemand,
    solar_generation:   values.solarGeneration,
    wind_generation:    values.windGeneration,
    ev_load:            values.evLoad,
    disturbance_type:   disturbanceType === 'none' ? null : disturbanceType,
    disturbance_magnitude: disturbanceMag,
    auto_mode:          autoMode,
  });

  const handleStart = async () => {
    try {
      await axios.post(`${API_URL}/simulation/start`, payload());
      setIsRunning(true);
      setStatus('Simulation started');
      setError(null);
    } catch (e) { setError('Failed to start: ' + e.message); }
  };

  const handleStop = async () => {
    try {
      await axios.post(`${API_URL}/simulation/stop`);
      setIsRunning(false);
      setStatus('Simulation stopped');
    } catch (e) { setError('Failed to stop: ' + e.message); }
  };

  const handleStep = async () => {
    try {
      const res = await axios.post(`${API_URL}/simulation/step`, payload());
      setCurrentState(res.data);
      setStatus(`Step ${res.data.time_step} — risk ${res.data.risk_score?.toFixed(1)}/100`);
      setError(null);
    } catch (e) { setError('Step failed: ' + e.message); }
  };

  // Auto-run loop
  useEffect(() => {
    if (!isRunning) return;
    const id = setInterval(handleStep, 2000);
    return () => clearInterval(id);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isRunning, values, disturbanceType, disturbanceMag, autoMode]);

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Typography variant="h4" gutterBottom align="center">⚡ AGSE Input Dashboard</Typography>
      <Typography variant="body2" align="center" color="text.secondary" sx={{ mb: 3 }}>
        Set baseline grid conditions and inject disturbances. All ranges match real training data.
      </Typography>

      {error  && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>{error}</Alert>}
      {status && <Alert severity="info"  sx={{ mb: 2 }} onClose={() => setStatus(null)}>{status}</Alert>}

      <Grid container spacing={3}>

        {/* Grid Parameters */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>Grid Parameters</Typography>
            {SLIDERS.map(cfg => (
              <SliderRow
                key={cfg.key}
                config={cfg}
                value={values[cfg.key]}
                onChange={v => setValues(prev => ({ ...prev, [cfg.key]: v }))}
                disabled={isRunning}
              />
            ))}
          </Paper>
        </Grid>

        {/* Disturbances */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>Disturbance Injection</Typography>
            <Typography variant="caption" color="text.secondary">
              Disturbance fires once at simulation start, then the agent responds.
            </Typography>

            <FormControl fullWidth sx={{ mt: 2 }}>
              <InputLabel>Disturbance Type</InputLabel>
              <Select
                value={disturbanceType}
                onChange={e => setDist(e.target.value)}
                disabled={isRunning}
                label="Disturbance Type"
              >
                <MenuItem value="none">None — stable baseline</MenuItem>
                <MenuItem value="solar_drop">Solar Generation Drop</MenuItem>
                <MenuItem value="wind_drop">Wind Generation Drop</MenuItem>
                <MenuItem value="ev_surge">EV Charging Surge</MenuItem>
                <MenuItem value="demand_spike">Demand Spike</MenuItem>
                <MenuItem value="combined">Combined (solar drop + EV surge)</MenuItem>
                <MenuItem value="blackout_risk">Blackout Risk (extreme)</MenuItem>
              </Select>
            </FormControl>

            {disturbanceType !== 'none' && (
              <Box sx={{ mt: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Typography variant="body2">Severity</Typography>
                  <Typography variant="body2" fontWeight="bold">
                    {disturbanceMag <= 0.3 ? 'Mild' : disturbanceMag <= 0.6 ? 'Moderate' : disturbanceMag <= 0.8 ? 'Severe' : 'Extreme'}
                    {' '}({disturbanceMag.toFixed(1)}x)
                  </Typography>
                </Box>
                <Slider
                  value={disturbanceMag}
                  onChange={(_, v) => setMag(v)}
                  min={0.1} max={1.0} step={0.1}
                  disabled={isRunning}
                  marks={[
                    { value: 0.1, label: 'Mild' },
                    { value: 0.5, label: 'Moderate' },
                    { value: 1.0, label: 'Extreme' },
                  ]}
                />
                <Typography variant="caption" color="text.secondary">
                  Capped at real-world limits internally — extreme won't exceed historical max.
                </Typography>
              </Box>
            )}

            <FormControlLabel
              control={
                <Switch
                  checked={autoMode}
                  onChange={e => setAutoMode(e.target.checked)}
                  disabled={isRunning}
                />
              }
              label="Autonomous Agent Mode"
              sx={{ mt: 3, display: 'block' }}
            />
            <Typography variant="caption" color="text.secondary">
              {autoMode
                ? '🤖 Agent monitors and responds to instability automatically'
                : '👤 Manual — agent inactive, observe raw grid dynamics'}
            </Typography>
          </Paper>
        </Grid>

        {/* Live state readout */}
        {currentState && (
          <Grid item xs={12}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>Current Grid State</Typography>
              <Grid container spacing={2}>
                {[
                  { label: 'Grid Stress',     value: `${currentState.grid_stress?.toLocaleString(undefined, {maximumFractionDigits:0})} MW` },
                  { label: 'Risk Score',      value: `${currentState.risk_score?.toFixed(1)} / 100` },
                  { label: 'Renewable Share', value: `${((currentState.renewable_share || 0) * 100).toFixed(1)}%` },
                  { label: 'EV Load',         value: `${currentState.ev_load?.toFixed(1)} MW` },
                ].map(({ label, value }) => (
                  <Grid item xs={6} md={3} key={label}>
                    <Typography variant="caption" color="text.secondary">{label}</Typography>
                    <Typography variant="h6">{value}</Typography>
                  </Grid>
                ))}
                <Grid item xs={6} md={3}>
                  <Typography variant="caption" color="text.secondary">Risk Level</Typography>
                  <Box sx={{ mt: 0.5 }}>
                    <Chip
                      label={currentState.risk_level}
                      color={RISK_COLOR[currentState.risk_level] || 'default'}
                      size="small"
                    />
                  </Box>
                </Grid>
                <Grid item xs={6} md={3}>
                  <Typography variant="caption" color="text.secondary">Agent Action</Typography>
                  <Typography variant="body2" sx={{ mt: 0.5 }}>
                    {currentState.agent_action
                      ? currentState.agent_action.replace(/_/g, ' ')
                      : 'Monitoring'}
                  </Typography>
                </Grid>
              </Grid>
            </Paper>
          </Grid>
        )}

        {/* Controls */}
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center', flexWrap: 'wrap' }}>
              <Button variant="contained" color="success" startIcon={<PlayArrowIcon />}
                onClick={handleStart} disabled={isRunning} size="large">
                Start
              </Button>
              <Button variant="contained" color="error" startIcon={<StopIcon />}
                onClick={handleStop} disabled={!isRunning} size="large">
                Stop
              </Button>
              <Button variant="outlined" startIcon={<SkipNextIcon />}
                onClick={handleStep} disabled={isRunning} size="large">
                Single Step
              </Button>
            </Box>
          </Paper>
        </Grid>

      </Grid>
    </Container>
  );
}
