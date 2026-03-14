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
            'time_step': state.get('time_step', 0),
            'hour': state.get('hour', 0),
            'grid_demand': state.get('grid_demand', 0),
            'solar_generation': state.get('solar_generation', 0),
            'wind_generation': state.get('wind_generation', 0),
            'ev_load': state.get('ev_load', 0),
            'net_load': state.get('net_load', 0),
            'grid_stress': state.get('grid_stress', 0),
            'renewable_share': state.get('renewable_share', 0),
            'risk_score': risk_score,
            'risk_level': risk_level,
            'agent_action': agent_action,
            'disturbance_active': state.get('disturbance_active', False),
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
