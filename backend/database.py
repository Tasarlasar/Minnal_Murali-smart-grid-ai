#!/usr/bin/env python3
"""
Database module for storing simulation states
Falls back to in-memory store if PostgreSQL is unavailable
"""

from datetime import datetime
import os

# Try SQLAlchemy / PostgreSQL
try:
    from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, Boolean
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import sessionmaker
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    SQLALCHEMY_AVAILABLE = False

Base = declarative_base() if SQLALCHEMY_AVAILABLE else None

if SQLALCHEMY_AVAILABLE:
    class SimulationState(Base):
        __tablename__ = 'simulation_states'
        id = Column(Integer, primary_key=True, autoincrement=True)
        timestamp = Column(DateTime, default=datetime.now)
        time_step = Column(Integer)
        hour = Column(Integer)
        grid_demand = Column(Float)
        solar_generation = Column(Float)
        wind_generation = Column(Float)
        ev_load = Column(Float)
        net_load = Column(Float)
        grid_stress = Column(Float)
        renewable_share = Column(Float)
        risk_score = Column(Float)
        risk_level = Column(String(20))
        agent_action = Column(String(50), nullable=True)
        disturbance_active = Column(Boolean, default=False)


    class ActionLog(Base):
        __tablename__ = 'action_logs'
        id = Column(Integer, primary_key=True, autoincrement=True)
        timestamp = Column(DateTime, default=datetime.now)
        action = Column(String(50))
        action_type = Column(String(20))
        stress_before = Column(Float)
        stress_after = Column(Float)
        risk_before = Column(Float)
        risk_after = Column(Float)
        reasoning = Column(String(500))
        before_state = Column(String(2000))  # JSON string
        after_state = Column(String(2000))   # JSON string
        meta_data = Column(String(1000))      # JSON string (renamed from metadata)


    class LogSummary(Base):
        __tablename__ = 'log_summaries'
        id = Column(Integer, primary_key=True, autoincrement=True)
        timestamp = Column(DateTime, default=datetime.now)
        start_time = Column(DateTime)
        end_time = Column(DateTime)
        summary_text = Column(String(2000))
        actions_count = Column(Integer)
        avg_stress_reduction = Column(Float)
        log_count = Column(Integer)


class Database:
    """Database manager with in-memory fallback"""

    def __init__(self):
        self.engine = None
        self.Session = None
        self._memory_store = []  # fallback

        if not SQLALCHEMY_AVAILABLE:
            print("⚠️  SQLAlchemy not installed — using in-memory store")
            return

        DB_USER = os.getenv('DB_USER', 'home')
        DB_PASSWORD = os.getenv('DB_PASSWORD', '')
        DB_HOST = os.getenv('DB_HOST', 'localhost')
        DB_PORT = os.getenv('DB_PORT', '5432')
        DB_NAME = os.getenv('DB_NAME', 'smart_grid')
        db_url = f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

        try:
            self.engine = create_engine(db_url, connect_args={"connect_timeout": 3})
            Base.metadata.create_all(self.engine)
            self.Session = sessionmaker(bind=self.engine)
            # Quick connectivity test
            with self.engine.connect():
                pass
            print("✅ PostgreSQL connected")
        except Exception as e:
            print(f"⚠️  PostgreSQL unavailable ({e}) — using in-memory store")
            self.engine = None
            self.Session = None

    # ------------------------------------------------------------------
    def store_state(self, state: dict, risk_score: float, risk_level: str,
                    agent_action: str = None):
        record = {
            'timestamp': datetime.now().isoformat(),
            'time_step': int(state.get('time_step', 0)),
            'hour':      int(state.get('hour', 0)),
            'grid_demand':        float(state.get('grid_demand', 0)),
            'solar_generation':   float(state.get('solar_generation', 0)),
            'wind_generation':    float(state.get('wind_generation', 0)),
            'ev_load':            float(state.get('ev_load', 0)),
            'net_load':           float(state.get('net_load', 0)),
            'grid_stress':        float(state.get('grid_stress', 0)),
            'renewable_share':    float(state.get('renewable_share', 0)),
            'risk_score':         float(risk_score),
            'risk_level':         risk_level,
            'agent_action':       agent_action,
            'disturbance_active': bool(state.get('disturbance_active', False)),
        }

        # Sanity-check before writing — mirrors DB constraints
        # Rejects values that are physically impossible for this grid model
        bounds = {
            'grid_demand':      (0, 100000),
            'solar_generation': (0, 40000),
            'wind_generation':  (0, 50000),
            'ev_load':          (0, 200),
            'grid_stress':      (0, 150000),
            'risk_score':       (0, 100),
        }
        for field, (lo, hi) in bounds.items():
            val = record.get(field)
            if val is not None and not (lo <= val <= hi):
                print(f"⚠️  Rejected corrupt record: {field}={val} outside [{lo}, {hi}]")
                return  # drop the record entirely

        if self.Session:
            try:
                session = self.Session()
                row = SimulationState(**{k: v for k, v in record.items()
                                         if k != 'timestamp'})
                session.add(row)
                session.commit()
                session.close()
            except Exception as e:
                print(f"DB write error: {e}")
                session.rollback()
                session.close()
        else:
            self._memory_store.append(record)
            if len(self._memory_store) > 1000:
                self._memory_store = self._memory_store[-1000:]

    # ------------------------------------------------------------------
    def get_recent_states(self, limit: int = 100):
        if self.Session:
            try:
                session = self.Session()
                rows = session.query(SimulationState).order_by(
                    SimulationState.timestamp.desc()
                ).limit(limit).all()
                session.close()
                return [
                    {c.name: getattr(r, c.name)
                     for c in SimulationState.__table__.columns}
                    for r in rows
                ]
            except Exception as e:
                print(f"DB read error: {e}")

        return list(reversed(self._memory_store[-limit:]))

    def store_action_log(self, log_entry: dict):
        """Store an action log entry."""
        import json
        
        record = {
            'timestamp': datetime.now(),
            'action': log_entry.get('action', ''),
            'action_type': log_entry.get('action_type', ''),
            'stress_before': float(log_entry.get('stress_before', 0)),
            'stress_after': float(log_entry.get('stress_after', 0)),
            'risk_before': float(log_entry.get('risk_before', 0)),
            'risk_after': float(log_entry.get('risk_after', 0)),
            'reasoning': log_entry.get('reasoning', '')[:500],
            'before_state': json.dumps(log_entry.get('before_state', {}))[:2000],
            'after_state': json.dumps(log_entry.get('after_state', {}))[:2000],
            'meta_data': json.dumps(log_entry.get('metadata', {}))[:1000],
        }
        
        if self.Session:
            try:
                session = self.Session()
                row = ActionLog(**record)
                session.add(row)
                session.commit()
                session.close()
            except Exception as e:
                print(f"Action log DB error: {e}")
                session.rollback()
                session.close()

    def store_log_summary(self, summary: dict):
        """Store a log summary."""
        record = {
            'timestamp': datetime.now(),
            'start_time': summary.get('time_range', {}).get('start'),
            'end_time': summary.get('time_range', {}).get('end'),
            'summary_text': summary.get('text', '')[:2000],
            'actions_count': summary.get('statistics', {}).get('total_actions', 0),
            'avg_stress_reduction': summary.get('statistics', {}).get('avg_stress_reduction', 0),
            'log_count': summary.get('log_count', 0),
        }
        
        if self.Session:
            try:
                session = self.Session()
                row = LogSummary(**record)
                session.add(row)
                session.commit()
                session.close()
            except Exception as e:
                print(f"Log summary DB error: {e}")
                session.rollback()
                session.close()

    def get_recent_summaries(self, limit: int = 10):
        """Get recent log summaries."""
        if self.Session:
            try:
                session = self.Session()
                rows = session.query(LogSummary).order_by(
                    LogSummary.timestamp.desc()
                ).limit(limit).all()
                session.close()
                return [
                    {c.name: getattr(r, c.name)
                     for c in LogSummary.__table__.columns}
                    for r in rows
                ]
            except Exception as e:
                print(f"Summary read error: {e}")
        return []
