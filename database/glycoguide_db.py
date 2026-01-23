#!/usr/bin/env python3
"""
Database Integration Module for GlycoGuide Enhanced System
SQLite-based persistent storage for capstone functionality
"""

import sqlite3
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from contextlib import contextmanager
import os
from pathlib import Path

class GlycoGuideDatabase:
    """
    SQLite Database Manager for GlycoGuide System
    
    Capstone Criteria:
    ✅ Database Integration: Persistent storage for all agent data
    ✅ User Profiles: A1C history, goals, preferences
    ✅ Progress Tracking: Daily scores, metrics, trends
    ✅ Analytics Data: Time-series analysis, pattern recognition
    """
    
    def __init__(self, db_path: str = "glycoguide.db"):
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        
        # Ensure database directory exists
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        
        # Initialize database schema
        self._initialize_database()
        
        self.logger.info(f"Database initialized at {db_path}")
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            self.logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def _initialize_database(self):
        """Initialize database schema with all required tables"""
        
        schema_sql = """
        -- User Profiles Table
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            preferences TEXT, -- JSON
            profile_data TEXT -- JSON
        );
        
        -- A1C Reports and Analysis
        CREATE TABLE IF NOT EXISTS a1c_reports (
            report_id TEXT PRIMARY KEY,
            user_id TEXT,
            report_date DATE,
            current_a1c REAL,
            previous_a1c REAL,
            risk_level TEXT,
            clinical_analysis TEXT, -- JSON
            raw_report_data BLOB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        
        -- Goals and Goal Plans
        CREATE TABLE IF NOT EXISTS goals (
            goal_id TEXT PRIMARY KEY,
            user_id TEXT,
            category TEXT,
            title TEXT,
            description TEXT,
            target_value REAL,
            current_value REAL,
            unit TEXT,
            timeline TEXT,
            priority TEXT,
            difficulty TEXT,
            status TEXT DEFAULT 'active',
            milestones TEXT, -- JSON
            success_criteria TEXT, -- JSON
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        
        -- Daily Progress Tracking
        CREATE TABLE IF NOT EXISTS daily_progress (
            progress_id TEXT PRIMARY KEY,
            user_id TEXT,
            date DATE,
            daily_score REAL,
            meal_logs TEXT, -- JSON
            glucose_readings TEXT, -- JSON
            exercise_minutes INTEGER,
            medication_taken BOOLEAN,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        
        -- Goal Progress Metrics
        CREATE TABLE IF NOT EXISTS goal_metrics (
            metric_id TEXT PRIMARY KEY,
            goal_id TEXT,
            user_id TEXT,
            date DATE,
            metric_value REAL,
            progress_percentage REAL,
            trend TEXT,
            measurement_data TEXT, -- JSON
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (goal_id) REFERENCES goals (goal_id),
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        
        -- Meal Analysis Sessions
        CREATE TABLE IF NOT EXISTS meal_sessions (
            session_id TEXT PRIMARY KEY,
            user_id TEXT,
            meal_datetime TIMESTAMP,
            detected_foods TEXT, -- JSON
            nutrition_analysis TEXT, -- JSON
            recommendations TEXT, -- JSON
            confidence_score REAL,
            image_data BLOB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        
        -- System Analytics
        CREATE TABLE IF NOT EXISTS analytics_events (
            event_id TEXT PRIMARY KEY,
            user_id TEXT,
            event_type TEXT,
            event_data TEXT, -- JSON
            agent_source TEXT,
            llm_model TEXT,
            processing_time REAL,
            confidence_score REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        
        -- User Achievements and Milestones
        CREATE TABLE IF NOT EXISTS achievements (
            achievement_id TEXT PRIMARY KEY,
            user_id TEXT,
            achievement_type TEXT,
            title TEXT,
            description TEXT,
            earned_date DATE,
            criteria_met TEXT, -- JSON
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        
        -- Create indexes for performance
        CREATE INDEX IF NOT EXISTS idx_users_id ON users(user_id);
        CREATE INDEX IF NOT EXISTS idx_a1c_user_date ON a1c_reports(user_id, report_date);
        CREATE INDEX IF NOT EXISTS idx_goals_user_status ON goals(user_id, status);
        CREATE INDEX IF NOT EXISTS idx_progress_user_date ON daily_progress(user_id, date);
        CREATE INDEX IF NOT EXISTS idx_metrics_goal_date ON goal_metrics(goal_id, date);
        CREATE INDEX IF NOT EXISTS idx_meals_user_date ON meal_sessions(user_id, meal_datetime);
        CREATE INDEX IF NOT EXISTS idx_analytics_user_type ON analytics_events(user_id, event_type);
        CREATE INDEX IF NOT EXISTS idx_achievements_user ON achievements(user_id);
        """
        
        with self.get_connection() as conn:
            conn.executescript(schema_sql)
            conn.commit()
    
    # User Management Methods
    
    def create_user(self, user_id: str, preferences: Dict[str, Any] = None, 
                   profile_data: Dict[str, Any] = None) -> bool:
        """Create new user profile"""
        try:
            with self.get_connection() as conn:
                conn.execute(
                    """INSERT INTO users (user_id, preferences, profile_data)
                       VALUES (?, ?, ?)""",
                    (user_id, 
                     json.dumps(preferences or {}),
                     json.dumps(profile_data or {}))
                )
                conn.commit()
                self.logger.info(f"✅ User {user_id} created successfully")
                return True
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                self.logger.debug(f"User {user_id} already exists (UNIQUE constraint)")
                return False
            else:
                self.logger.error(f"Database integrity error creating user {user_id}: {e}")
                return False
        except Exception as e:
            self.logger.error(f"Failed to create user {user_id}: {e}")
            return False
    
    def get_user_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user profile with all related data"""
        try:
            with self.get_connection() as conn:
                # Get basic user info
                user_row = conn.execute(
                    "SELECT * FROM users WHERE user_id = ?", (user_id,)
                ).fetchone()
                
                if not user_row:
                    return None
                
                # Get latest A1C data
                a1c_row = conn.execute(
                    """SELECT * FROM a1c_reports 
                       WHERE user_id = ? 
                       ORDER BY report_date DESC LIMIT 1""", (user_id,)
                ).fetchone()
                
                # Get active goals
                goals_rows = conn.execute(
                    """SELECT * FROM goals 
                       WHERE user_id = ? AND status = 'active'
                       ORDER BY priority DESC, created_at DESC""", (user_id,)
                ).fetchall()
                
                # Get recent progress
                progress_row = conn.execute(
                    """SELECT * FROM daily_progress 
                       WHERE user_id = ? 
                       ORDER BY date DESC LIMIT 1""", (user_id,)
                ).fetchone()
                
                # Compile comprehensive profile
                profile = {
                    "user_id": user_row["user_id"],
                    "created_at": user_row["created_at"],
                    "updated_at": user_row["updated_at"],
                    "preferences": json.loads(user_row["preferences"] or "{}"),
                    "profile_data": json.loads(user_row["profile_data"] or "{}"),
                    
                    # A1C Information
                    "a1c_status": {
                        "current_a1c": a1c_row["current_a1c"] if a1c_row else None,
                        "previous_a1c": a1c_row["previous_a1c"] if a1c_row else None,
                        "risk_level": a1c_row["risk_level"] if a1c_row else "Unknown",
                        "last_report_date": a1c_row["report_date"] if a1c_row else None
                    },
                    
                    # Active Goals
                    "active_goals": [
                        {
                            "goal_id": row["goal_id"],
                            "category": row["category"],
                            "title": row["title"],
                            "target_value": row["target_value"],
                            "current_value": row["current_value"],
                            "priority": row["priority"],
                            "timeline": row["timeline"]
                        } for row in goals_rows
                    ],
                    
                    # Recent Progress
                    "latest_progress": {
                        "date": progress_row["date"] if progress_row else None,
                        "daily_score": progress_row["daily_score"] if progress_row else 0,
                        "exercise_minutes": progress_row["exercise_minutes"] if progress_row else 0,
                        "medication_taken": bool(progress_row["medication_taken"]) if progress_row else False
                    } if progress_row else None
                }
                
                return profile
                
        except Exception as e:
            self.logger.error(f"Failed to get user profile {user_id}: {e}")
            return None
    
    def update_user_profile(self, user_id: str, updates: Dict[str, Any]) -> bool:
        """Update user profile data"""
        try:
            with self.get_connection() as conn:
                # Get current profile
                current = conn.execute(
                    "SELECT profile_data FROM users WHERE user_id = ?", (user_id,)
                ).fetchone()
                
                if not current:
                    return False
                
                # Merge updates with existing data
                current_data = json.loads(current["profile_data"] or "{}")
                current_data.update(updates)
                
                # Update database
                conn.execute(
                    """UPDATE users 
                       SET profile_data = ?, updated_at = CURRENT_TIMESTAMP
                       WHERE user_id = ?""",
                    (json.dumps(current_data), user_id)
                )
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to update user profile {user_id}: {e}")
            return False
    
    # A1C Analysis Methods
    
    def save_a1c_analysis(self, user_id: str, a1c_data: Dict[str, Any], 
                         report_data: bytes = None) -> str:
        """Save A1C report analysis"""
        try:
            report_id = f"a1c_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            medical_data = a1c_data.get("medical_data", {})
            clinical_analysis = a1c_data.get("clinical_analysis", {})
            
            with self.get_connection() as conn:
                conn.execute(
                    """INSERT INTO a1c_reports 
                       (report_id, user_id, report_date, current_a1c, previous_a1c,
                        risk_level, clinical_analysis, raw_report_data)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (report_id, user_id, datetime.now().date(),
                     medical_data.get("current_a1c"),
                     medical_data.get("previous_a1c"),
                     a1c_data.get("summary", {}).get("risk_level"),
                     json.dumps(clinical_analysis),
                     report_data)
                )
                conn.commit()
                
                self.logger.info(f"A1C analysis saved: {report_id}")
                return report_id
                
        except Exception as e:
            self.logger.error(f"Failed to save A1C analysis: {e}")
            return ""
    
    def get_a1c_history(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get A1C history for user"""
        try:
            with self.get_connection() as conn:
                rows = conn.execute(
                    """SELECT * FROM a1c_reports 
                       WHERE user_id = ? 
                       ORDER BY report_date DESC LIMIT ?""",
                    (user_id, limit)
                ).fetchall()
                
                return [
                    {
                        "report_id": row["report_id"],
                        "report_date": row["report_date"],
                        "current_a1c": row["current_a1c"],
                        "previous_a1c": row["previous_a1c"],
                        "risk_level": row["risk_level"],
                        "clinical_analysis": json.loads(row["clinical_analysis"] or "{}")
                    } for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get A1C history for {user_id}: {e}")
            return []
    
    def get_a1c_reports(self, user_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get A1C reports for progress tracking"""
        return self.get_a1c_history(user_id, limit)
    
    def get_daily_progress(self, user_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get daily progress entries"""
        try:
            start_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                rows = conn.execute(
                    """SELECT * FROM daily_progress 
                       WHERE user_id = ? AND date >= ? 
                       ORDER BY date DESC""",
                    (user_id, start_date.strftime('%Y-%m-%d'))
                ).fetchall()
                
                return [
                    {
                        "progress_id": row["progress_id"],
                        "date": row["date"],
                        "daily_score": row["daily_score"],
                        "meal_logs": json.loads(row["meal_logs"] or "[]"),
                        "glucose_readings": json.loads(row["glucose_readings"] or "[]"),
                        "exercise_minutes": row["exercise_minutes"],
                        "medication_taken": row["medication_taken"],
                        "notes": row["notes"]
                    } for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get daily progress for {user_id}: {e}")
            return []
    
    def get_goal_metrics(self, user_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get goal progress metrics"""
        try:
            start_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                rows = conn.execute(
                    """SELECT * FROM goal_metrics 
                       WHERE user_id = ? AND date >= ?
                       ORDER BY date DESC""",
                    (user_id, start_date.strftime('%Y-%m-%d'))
                ).fetchall()
                
                return [
                    {
                        "metric_id": row["metric_id"],
                        "goal_id": row["goal_id"],
                        "date": row["date"],
                        "metric_value": row["metric_value"],
                        "progress_percentage": row["progress_percentage"],
                        "trend": row["trend"],
                        "measurement_data": json.loads(row["measurement_data"] or "{}")
                    } for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get goal metrics for {user_id}: {e}")
            return []

    # Goal Management Methods
    
    def save_goal_plan(self, user_id: str, goal_plan: Dict[str, Any]) -> List[str]:
        """Save complete goal plan"""
        try:
            goal_ids = []
            
            with self.get_connection() as conn:
                # Deactivate existing goals
                conn.execute(
                    "UPDATE goals SET status = 'archived' WHERE user_id = ? AND status = 'active'",
                    (user_id,)
                )
                
                # Insert new goals
                for goal_data in goal_plan.get("goals", []):
                    goal_id = goal_data.get("id", f"goal_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
                    
                    conn.execute(
                        """INSERT INTO goals 
                           (goal_id, user_id, category, title, description, target_value,
                            current_value, unit, timeline, priority, difficulty, milestones,
                            success_criteria)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (goal_id, user_id, goal_data.get("category"),
                         goal_data.get("title"), goal_data.get("description"),
                         goal_data.get("target_value"), goal_data.get("current_value"),
                         goal_data.get("unit"), goal_data.get("timeline"),
                         goal_data.get("priority"), goal_data.get("difficulty"),
                         json.dumps(goal_data.get("milestones", [])),
                         json.dumps(goal_data.get("success_criteria", [])))
                    )
                    goal_ids.append(goal_id)
                
                conn.commit()
                self.logger.info(f"Goal plan saved for {user_id}: {len(goal_ids)} goals")
                return goal_ids
                
        except Exception as e:
            self.logger.error(f"Failed to save goal plan: {e}")
            return []
    
    def get_user_goals(self, user_id: str, status: str = "active") -> List[Dict[str, Any]]:
        """Get user goals by status"""
        try:
            with self.get_connection() as conn:
                rows = conn.execute(
                    """SELECT * FROM goals 
                       WHERE user_id = ? AND status = ?
                       ORDER BY priority DESC, created_at DESC""",
                    (user_id, status)
                ).fetchall()
                
                return [
                    {
                        "goal_id": row["goal_id"],
                        "category": row["category"],
                        "title": row["title"],
                        "description": row["description"],
                        "target_value": row["target_value"],
                        "current_value": row["current_value"],
                        "unit": row["unit"],
                        "timeline": row["timeline"],
                        "priority": row["priority"],
                        "difficulty": row["difficulty"],
                        "milestones": json.loads(row["milestones"] or "[]"),
                        "success_criteria": json.loads(row["success_criteria"] or "[]"),
                        "created_at": row["created_at"],
                        "updated_at": row["updated_at"]
                    } for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get goals for {user_id}: {e}")
            return []
    
    # Progress Tracking Methods
    
    def save_daily_progress(self, user_id: str, progress_data: Dict[str, Any]) -> str:
        """Save daily progress data"""
        try:
            progress_id = f"progress_{user_id}_{datetime.now().strftime('%Y%m%d')}"
            
            daily_data = progress_data.get("daily_data", {})
            
            with self.get_connection() as conn:
                # Use INSERT OR REPLACE to handle duplicate dates
                conn.execute(
                    """INSERT OR REPLACE INTO daily_progress
                       (progress_id, user_id, date, daily_score, meal_logs,
                        glucose_readings, exercise_minutes, medication_taken, notes)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (progress_id, user_id, daily_data.get("date", datetime.now().date()),
                     progress_data.get("progress_summary", {}).get("daily_score", 0),
                     json.dumps(daily_data.get("meal_logs", [])),
                     json.dumps(daily_data.get("glucose_readings", [])),
                     daily_data.get("exercise_minutes", 0),
                     daily_data.get("medication_taken", False),
                     daily_data.get("notes", ""))
                )
                
                # Save goal metrics
                for metric in progress_data.get("progress_metrics", []):
                    metric_id = f"metric_{metric.get('goal_id')}_{datetime.now().strftime('%Y%m%d')}"
                    
                    conn.execute(
                        """INSERT OR REPLACE INTO goal_metrics
                           (metric_id, goal_id, user_id, date, metric_value,
                            progress_percentage, trend, measurement_data)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (metric_id, metric.get("goal_id"), user_id,
                         datetime.now().date(), metric.get("current_value"),
                         metric.get("progress_percentage"), metric.get("trend"),
                         json.dumps(metric.get("measurements", [])))
                    )
                
                conn.commit()
                self.logger.info(f"Daily progress saved: {progress_id}")
                return progress_id
                
        except Exception as e:
            self.logger.error(f"Failed to save daily progress: {e}")
            return ""
    
    def get_progress_history(self, user_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get progress history for specified days"""
        try:
            start_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                rows = conn.execute(
                    """SELECT * FROM daily_progress 
                       WHERE user_id = ? AND date >= ?
                       ORDER BY date DESC""",
                    (user_id, start_date.date())
                ).fetchall()
                
                return [
                    {
                        "date": row["date"],
                        "daily_score": row["daily_score"],
                        "meal_logs": json.loads(row["meal_logs"] or "[]"),
                        "glucose_readings": json.loads(row["glucose_readings"] or "[]"),
                        "exercise_minutes": row["exercise_minutes"],
                        "medication_taken": bool(row["medication_taken"]),
                        "notes": row["notes"]
                    } for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get progress history for {user_id}: {e}")
            return []
    
    def get_goal_progress_metrics(self, goal_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get progress metrics for specific goal"""
        try:
            start_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                rows = conn.execute(
                    """SELECT * FROM goal_metrics 
                       WHERE goal_id = ? AND date >= ?
                       ORDER BY date DESC""",
                    (goal_id, start_date.date())
                ).fetchall()
                
                return [
                    {
                        "date": row["date"],
                        "metric_value": row["metric_value"],
                        "progress_percentage": row["progress_percentage"],
                        "trend": row["trend"],
                        "measurement_data": json.loads(row["measurement_data"] or "[]")
                    } for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get goal metrics for {goal_id}: {e}")
            return []
    
    # Meal Analysis Methods
    
    def save_meal_session(self, user_id: str, session_data: Dict[str, Any], 
                         image_data: bytes = None) -> str:
        """Save meal analysis session"""
        try:
            session_id = session_data.get("session_id", f"meal_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            
            with self.get_connection() as conn:
                conn.execute(
                    """INSERT INTO meal_sessions
                       (session_id, user_id, meal_datetime, detected_foods,
                        nutrition_analysis, recommendations, confidence_score, image_data)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (session_id, user_id, datetime.now(),
                     json.dumps(session_data.get("vision_analysis", {}).get("detected_foods", [])),
                     json.dumps(session_data.get("nutrition_analysis", {})),
                     json.dumps(session_data.get("recommendations", [])),
                     session_data.get("confidence_score", 0.8),
                     image_data)
                )
                conn.commit()
                
                self.logger.info(f"Meal session saved: {session_id}")
                return session_id
                
        except Exception as e:
            self.logger.error(f"Failed to save meal session: {e}")
            return ""
    
    def get_meal_history(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get meal analysis history"""
        try:
            with self.get_connection() as conn:
                rows = conn.execute(
                    """SELECT session_id, meal_datetime, detected_foods, nutrition_analysis,
                              recommendations, confidence_score FROM meal_sessions
                       WHERE user_id = ?
                       ORDER BY meal_datetime DESC LIMIT ?""",
                    (user_id, limit)
                ).fetchall()
                
                return [
                    {
                        "session_id": row["session_id"],
                        "meal_datetime": row["meal_datetime"],
                        "detected_foods": json.loads(row["detected_foods"] or "[]"),
                        "nutrition_analysis": json.loads(row["nutrition_analysis"] or "{}"),
                        "recommendations": json.loads(row["recommendations"] or "[]"),
                        "confidence_score": row["confidence_score"]
                    } for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get meal history for {user_id}: {e}")
            return []
    
    # Analytics Methods
    
    def log_analytics_event(self, user_id: str, event_type: str, event_data: Dict[str, Any],
                           agent_source: str = "", llm_model: str = "", 
                           processing_time: float = 0, confidence_score: float = 0) -> str:
        """Log analytics event"""
        try:
            event_id = f"event_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{event_type}"
            
            with self.get_connection() as conn:
                conn.execute(
                    """INSERT INTO analytics_events
                       (event_id, user_id, event_type, event_data, agent_source,
                        llm_model, processing_time, confidence_score)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (event_id, user_id, event_type, json.dumps(event_data),
                     agent_source, llm_model, processing_time, confidence_score)
                )
                conn.commit()
                return event_id
                
        except Exception as e:
            self.logger.error(f"Failed to log analytics event: {e}")
            return ""
    
    def get_system_analytics(self, days: int = 7) -> Dict[str, Any]:
        """Get system-wide analytics"""
        try:
            start_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                # User activity
                user_activity = conn.execute(
                    """SELECT COUNT(DISTINCT user_id) as active_users,
                              COUNT(*) as total_events
                       FROM analytics_events 
                       WHERE created_at >= ?""",
                    (start_date,)
                ).fetchone()
                
                # Event types
                event_types = conn.execute(
                    """SELECT event_type, COUNT(*) as count
                       FROM analytics_events 
                       WHERE created_at >= ?
                       GROUP BY event_type""",
                    (start_date,)
                ).fetchall()
                
                # LLM usage
                llm_usage = conn.execute(
                    """SELECT llm_model, COUNT(*) as usage_count,
                              AVG(processing_time) as avg_processing_time,
                              AVG(confidence_score) as avg_confidence
                       FROM analytics_events 
                       WHERE created_at >= ? AND llm_model != ''
                       GROUP BY llm_model""",
                    (start_date,)
                ).fetchall()
                
                return {
                    "period_days": days,
                    "user_activity": {
                        "active_users": user_activity["active_users"],
                        "total_events": user_activity["total_events"]
                    },
                    "event_types": [
                        {"type": row["event_type"], "count": row["count"]} 
                        for row in event_types
                    ],
                    "llm_usage": [
                        {
                            "model": row["llm_model"],
                            "usage_count": row["usage_count"],
                            "avg_processing_time": row["avg_processing_time"],
                            "avg_confidence": row["avg_confidence"]
                        } for row in llm_usage
                    ]
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get system analytics: {e}")
            return {}
    
    # Utility Methods
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            with self.get_connection() as conn:
                stats = {}
                
                tables = ['users', 'a1c_reports', 'goals', 'daily_progress', 
                         'goal_metrics', 'meal_sessions', 'analytics_events', 'achievements']
                
                for table in tables:
                    count = conn.execute(f"SELECT COUNT(*) as count FROM {table}").fetchone()
                    stats[table] = count["count"]
                
                # Database file size
                db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
                stats["database_size_mb"] = round(db_size / (1024 * 1024), 2)
                
                return stats
                
        except Exception as e:
            self.logger.error(f"Failed to get database stats: {e}")
            return {}
    
    def backup_database(self, backup_path: str = None) -> bool:
        """Create database backup"""
        try:
            if not backup_path:
                backup_path = f"glycoguide_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            
            # Simple file copy for SQLite
            import shutil
            shutil.copy2(self.db_path, backup_path)
            
            self.logger.info(f"Database backed up to {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Database backup failed: {e}")
            return False
    
    def cleanup_old_data(self, days: int = 365) -> int:
        """Clean up old analytics events (keep user data)"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                result = conn.execute(
                    "DELETE FROM analytics_events WHERE created_at < ?",
                    (cutoff_date,)
                )
                conn.commit()
                
                deleted_count = result.rowcount
                self.logger.info(f"Cleaned up {deleted_count} old analytics events")
                return deleted_count
                
        except Exception as e:
            self.logger.error(f"Data cleanup failed: {e}")
            return 0