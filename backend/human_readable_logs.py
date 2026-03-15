#!/usr/bin/env python3
"""
Human Readable Log Generator
Converts technical action logs into natural language summaries using Groq AI.
Generates 30-minute consolidated reports for operators.
"""

import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from action_logger import ActionLogger, ActionType

# Import Groq agent if available
try:
    import sys
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    from models.groq_agent import GroqAgenticController
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False


class HumanReadableLogGenerator:
    """
    Generates human-readable summaries from technical action logs.
    Runs on a schedule (every 30 minutes) to create consolidated reports.
    """
    
    def __init__(
        self,
        action_logger: ActionLogger,
        groq_controller: Optional['GroqAgenticController'] = None,
        summary_interval_minutes: int = 30
    ):
        """
        Initialize the log generator.
        
        Args:
            action_logger: ActionLogger instance to pull logs from
            groq_controller: Optional GroqAgenticController for AI summaries
            summary_interval_minutes: How often to generate summaries (default 30)
        """
        self.logger = action_logger
        self.groq = groq_controller
        self.summary_interval = summary_interval_minutes
        self.summaries: List[Dict] = []
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_summary_time: Optional[datetime] = None
        
    def start_scheduler(self):
        """Start the background scheduler for automatic summaries."""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._thread.start()
        print(f"📋 Human-readable log scheduler started ({self.summary_interval}min intervals)")
    
    def stop_scheduler(self):
        """Stop the background scheduler."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        print("📋 Log scheduler stopped")
    
    def _scheduler_loop(self):
        """Background loop that checks for summary generation."""
        while self._running:
            try:
                if self.logger.should_generate_summary():
                    summary = self.generate_summary()
                    if summary:
                        print(f"📝 Generated 30-min summary: {summary['text'][:100]}...")
                time.sleep(60)  # Check every minute
            except Exception as e:
                print(f"Log scheduler error: {e}")
                time.sleep(60)
    
    def generate_summary(self, force: bool = False) -> Optional[Dict]:
        """
        Generate a human-readable summary of recent logs.
        
        Args:
            force: Generate even if not enough time has passed
            
        Returns:
            Summary dict with text, statistics, and metadata
        """
        if not force and not self.logger.should_generate_summary():
            return None
        
        # Get logs from the last window
        logs = self.logger.get_window_logs(self.summary_interval)
        
        if not logs:
            self.logger.mark_summary_generated()
            return None
        
        # Get statistics
        stats = self.logger.get_action_statistics(self.summary_interval)
        
        # Generate human-readable text
        if self.groq and self.groq.is_available():
            summary_text = self.groq.generate_human_readable_log(logs)
        else:
            summary_text = self._generate_fallback_summary(logs, stats)
        
        # Create summary entry
        summary = {
            'id': f"summary_{int(time.time())}",
            'timestamp': datetime.now().isoformat(),
            'text': summary_text,
            'time_range': stats['time_range'],
            'statistics': {
                'total_actions': stats['total_actions'],
                'action_breakdown': stats['action_breakdown'],
                'avg_stress_reduction': round(stats['avg_stress_reduction'], 1),
                'avg_risk_reduction': round(stats['avg_risk_reduction'], 1)
            },
            'log_count': len(logs)
        }
        
        self.summaries.append(summary)
        self.logger.mark_summary_generated()
        self._last_summary_time = datetime.now()
        
        # Keep only last 100 summaries
        if len(self.summaries) > 100:
            self.summaries = self.summaries[-100:]
        
        return summary
    
    def get_latest_summary(self) -> Optional[Dict]:
        """Get the most recent summary."""
        return self.summaries[-1] if self.summaries else None
    
    def get_summaries(
        self,
        since: Optional[datetime] = None,
        limit: int = 10
    ) -> List[Dict]:
        """
        Retrieve summaries with optional filtering.
        
        Args:
            since: Only summaries after this time
            limit: Maximum number to return
            
        Returns:
            List of summaries (most recent first)
        """
        results = []
        for summary in reversed(self.summaries):
            if since:
                summary_time = datetime.fromisoformat(summary['timestamp'])
                if summary_time < since:
                    continue
            results.append(summary)
            if len(results) >= limit:
                break
        return results
    
    def get_summary_for_period(
        self,
        start: datetime,
        end: datetime
    ) -> Optional[Dict]:
        """
        Get or generate a summary for a specific time period.
        
        Args:
            start: Period start time
            end: Period end time
            
        Returns:
            Summary dict or None if no logs in period
        """
        # Check if we already have a summary for this period
        for summary in self.summaries:
            summary_start = datetime.fromisoformat(summary['time_range']['start'])
            summary_end = datetime.fromisoformat(summary['time_range']['end'])
            
            if abs((summary_start - start).total_seconds()) < 60:
                return summary
        
        # Get logs for this period
        logs = self.logger.get_logs(since=start, until=end, limit=1000)
        
        if not logs:
            return None
        
        # Generate summary
        if self.groq and self.groq.is_available():
            summary_text = self.groq.generate_human_readable_log(logs)
        else:
            stats = {
                'total_actions': len(logs),
                'action_breakdown': {},
                'avg_stress_reduction': 0,
                'avg_risk_reduction': 0,
                'time_range': {'start': start.isoformat(), 'end': end.isoformat()}
            }
            summary_text = self._generate_fallback_summary(logs, stats)
        
        return {
            'id': f"summary_period_{int(time.time())}",
            'timestamp': datetime.now().isoformat(),
            'text': summary_text,
            'time_range': {'start': start.isoformat(), 'end': end.isoformat()},
            'log_count': len(logs),
            'is_period_summary': True
        }
    
    def _generate_fallback_summary(self, logs: List[Dict], stats: Dict) -> str:
        """Generate a simple rule-based summary when Groq is unavailable."""
        if not logs:
            return "No grid operations recorded in the last 30 minutes."
        
        # Count action types
        stabilization_count = sum(
            1 for l in logs 
            if l['action_type'] == ActionType.STABILIZATION.value
        )
        pricing_count = sum(
            1 for l in logs 
            if l['action_type'] == ActionType.PRICING.value
        )
        routing_count = sum(
            1 for l in logs 
            if l['action_type'] == ActionType.ROUTING.value
        )
        disturbance_count = sum(
            1 for l in logs 
            if l['action_type'] == ActionType.DISTURBANCE.value
        )
        
        # Build summary
        parts = []
        
        # Opening
        start_time = datetime.fromisoformat(stats['time_range']['start'])
        parts.append(f"Grid Operations Summary ({start_time.strftime('%H:%M')} - {datetime.now().strftime('%H:%M')})")
        
        # Disturbances
        if disturbance_count > 0:
            parts.append(f"• {disturbance_count} disturbance(s) detected")
        
        # Stabilization actions
        if stabilization_count > 0:
            avg_reduction = stats['avg_stress_reduction']
            parts.append(
                f"• {stabilization_count} stabilization action(s) taken, "
                f"reducing grid stress by an average of {avg_reduction:.0f} MW"
            )
        
        # Pricing changes
        if pricing_count > 0:
            parts.append(f"• {pricing_count} EV pricing adjustment(s) made")
        
        # Routing changes
        if routing_count > 0:
            parts.append(f"• {routing_count} circuit re-routing operation(s) performed")
        
        # If nothing happened
        if len(parts) == 1:
            parts.append("• Grid remained stable with no interventions required")
        
        return "\n".join(parts)
    
    def format_summary_for_display(self, summary: Dict) -> str:
        """Format a summary for nice display."""
        lines = [
            "=" * 60,
            f"📊 GRID OPERATIONS SUMMARY",
            f"   Period: {summary['time_range']['start'][11:16]} - {summary['timestamp'][11:16]}",
            "-" * 60,
            summary['text'],
            "-" * 60,
            f"Actions: {summary['statistics']['total_actions']} | "
            f"Avg Stress Reduction: {summary['statistics']['avg_stress_reduction']:.0f} MW",
            "=" * 60
        ]
        return "\n".join(lines)


class LogSummaryStore:
    """
    Persistent storage for log summaries.
    Can be backed by database or file system.
    """
    
    def __init__(self, db_connection=None, file_path: Optional[str] = None):
        self.db = db_connection
        self.file_path = file_path
        self._memory_store: List[Dict] = []
    
    def store(self, summary: Dict):
        """Store a summary."""
        self._memory_store.append(summary)
        
        # TODO: Implement database persistence if needed
        # if self.db:
        #     self._store_in_db(summary)
        
        if self.file_path:
            self._append_to_file(summary)
    
    def get_recent(self, limit: int = 10) -> List[Dict]:
        """Get recent summaries."""
        return list(reversed(self._memory_store[-limit:]))
    
    def _append_to_file(self, summary: Dict):
        """Append summary to file."""
        import json
        try:
            with open(self.file_path, 'a') as f:
                f.write(json.dumps(summary) + '\n')
        except Exception as e:
            print(f"Failed to write summary to file: {e}")


# Convenience function for quick setup
def create_log_generator(
    action_logger: Optional[ActionLogger] = None,
    groq_api_key: Optional[str] = None
) -> HumanReadableLogGenerator:
    """
    Create a configured HumanReadableLogGenerator.
    
    Args:
        action_logger: Existing ActionLogger or None to create new
        groq_api_key: Groq API key for AI summaries
        
    Returns:
        Configured HumanReadableLogGenerator
    """
    logger = action_logger or ActionLogger()
    
    groq = None
    if groq_api_key and GROQ_AVAILABLE:
        groq = GroqAgenticController(api_key=groq_api_key)
    
    return HumanReadableLogGenerator(
        action_logger=logger,
        groq_controller=groq,
        summary_interval_minutes=30
    )
