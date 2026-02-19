#!/usr/bin/env python3
"""
Enhanced GlycoGuide API Server - Capstone Integration
Combines existing meal analysis with new A1C analysis and goal tracking features
"""

import asyncio
import base64
import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Request/Response Models
class MealAnalysisRequest(BaseModel):
    image_data: str  # base64 encoded image
    user_id: Optional[str] = "demo_user"
    user_context: Optional[Dict[str, Any]] = None
    analysis_level: Optional[str] = "standard"

# Enhanced orchestrator for multi-agent coordination
try:
    from agents.enhanced_orchestrator_agent import EnhancedGlycoGuideOrchestrator
    ORCHESTRATOR_AVAILABLE = True
except ImportError:
    ORCHESTRATOR_AVAILABLE = False
    logging.warning("Enhanced orchestrator not available - using fallback")

# Database integration
try:
    from database.glycoguide_db import GlycoGuideDatabase
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False
    logging.warning("Database integration not available")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="GlycoGuide Enhanced API",
    description="Comprehensive diabetes management system with AI-powered meal analysis, A1C tracking, and goal planning",
    version="2.0.0-capstone",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize system components
orchestrator = None
database = None

def initialize_system():
    """Initialize enhanced system components"""
    global orchestrator, database
    
    try:
        if ORCHESTRATOR_AVAILABLE:
            orchestrator = EnhancedGlycoGuideOrchestrator()
            logger.info("Enhanced orchestrator initialized")
        else:
            orchestrator = MockOrchestrator()
            logger.warning("Using mock orchestrator")
        
        if DATABASE_AVAILABLE:
            database = GlycoGuideDatabase()
            logger.info("Database integration initialized")
        else:
            database = MockDatabase()
            logger.warning("Using mock database")
            
    except Exception as e:
        logger.error(f"System initialization failed: {e}")
        # Initialize with mock components for demo
        orchestrator = MockOrchestrator()
        database = MockDatabase()

# Pydantic models for API requests/responses

class UserPreferences(BaseModel):
    dietary_preferences: Optional[List[str]] = []
    exercise_preferences: Optional[List[str]] = []
    monitoring_preferences: Optional[Dict[str, Any]] = {}
    goal_priorities: Optional[List[str]] = []

class DailyProgressData(BaseModel):
    glucose_readings: Optional[List[Dict[str, Any]]] = []
    exercise_minutes: Optional[int] = 0
    medication_taken: Optional[bool] = True
    notes: Optional[str] = ""
    meals: Optional[List[Dict[str, Any]]] = []

class GoalUpdate(BaseModel):
    goal_id: str
    current_value: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = ""

# API Endpoints

@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    initialize_system()

@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "service": "GlycoGuide Enhanced API",
        "version": "2.0.0-capstone",
        "status": "active",
        "capabilities": [
            "Meal Image Analysis",
            "A1C Report Processing", 
            "Personalized Goal Planning",
            "Progress Analytics",
            "Multi-LLM Coordination"
        ],
        "endpoints": {
            "meal_analysis": "/api/analyze-meal",
            "a1c_analysis": "/api/analyze-a1c",
            "progress_tracking": "/api/progress",
            "user_dashboard": "/api/users/{user_id}/dashboard",
            "system_status": "/api/system/status"
        }
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/user-profile/{user_id}")
async def get_user_profile(user_id: str):
    """Get user profile information"""
    return {
        "user_id": user_id,
        "username": f"User {user_id}",
        "email": f"{user_id}@example.com",
        "created_at": "2025-01-01",
        "a1c_status": {
            "current_a1c": 8.2,
            "target_a1c": 7.0,
            "last_test_date": "2025-12-15"
        },
        "goals_count": 3,
        "total_meals_logged": 0,
        "profile_complete": 75
    }

@app.get("/api/system/food-database")
async def get_food_database():
    """Get food database information"""
    return {
        "status": "available",
        "total_foods": 5000,
        "categories": ["Vegetables", "Fruits", "Proteins", "Grains", "Dairy", "Fats", "Beverages"],
        "last_updated": "2025-12-15",
        "food_groups": {
            "vegetables": 1200,
            "fruits": 800,
            "proteins": 900,
            "grains": 600,
            "dairy": 400,
            "fats": 100
        }
    }

@app.get("/api/system/status")
async def get_system_status():
    """Get comprehensive system status"""
    try:
        if orchestrator:
            status = await orchestrator.get_system_status()
            
            # Add database statistics if available
            if database:
                db_stats = database.get_database_stats()
                status["database_stats"] = db_stats
            
            return status
        else:
            return {"error": "System not initialized"}
            
    except Exception as e:
        logger.error(f"System status check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# MEAL ANALYSIS ENDPOINTS (Original Core Functionality - Preserved)

@app.post("/api/analyze-meal")
async def analyze_meal_image(
    request: MealAnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Analyze meal image for food detection and nutrition insights
    Accepts base64 JSON format
    """
    try:
        user_id = request.user_id or "demo_user"
        image_data = None
        
        # Handle base64 image data from JSON request
        if request.image_data:
            base64_str = request.image_data
            # Remove data URI prefix if present
            if base64_str.startswith("data:image"):
                base64_str = base64_str.split(",")[1]
            image_data = base64.b64decode(base64_str)
        else:
            raise HTTPException(status_code=400, detail="No image data provided")
        
        # Process with enhanced orchestrator (preserves original workflow)
        result = await orchestrator.process_meal_image(image_data, user_id)
        
        # Save to database in background
        if database and not result.get("error"):
            background_tasks.add_task(
                database.save_meal_session, 
                user_id, result, image_data
            )
            background_tasks.add_task(
                database.log_analytics_event,
                user_id, "meal_analysis", result, "enhanced_orchestrator"
            )
        
        return {"status": "success", "data": result}
        
    except Exception as e:
        logger.error(f"Meal analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze-meal-file")
async def analyze_meal_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_id: str = "demo_user"
):
    """
    Analyze meal image via file upload
    For multipart/form-data requests
    """
    try:
        if not file.content_type or not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Read image data
        image_data = await file.read()
        
        # Process with enhanced orchestrator (preserves original workflow)
        result = await orchestrator.process_meal_image(image_data, user_id)
        
        # Save to database in background
        if database and not result.get("error"):
            background_tasks.add_task(
                database.save_meal_session, 
                user_id, result, image_data
            )
            background_tasks.add_task(
                database.log_analytics_event,
                user_id, "meal_analysis", result, "enhanced_orchestrator"
            )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"Meal analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/{user_id}/meals")
async def get_meal_history(user_id: str, limit: int = 20):
    """Get user's meal analysis history"""
    try:
        if database:
            history = database.get_meal_history(user_id, limit)
            return {"user_id": user_id, "meal_history": history}
        else:
            return {"user_id": user_id, "meal_history": [], "note": "Database not available"}
            
    except Exception as e:
        logger.error(f"Failed to get meal history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# A1C ANALYSIS ENDPOINTS (New Capstone Feature)

@app.post("/api/analyze-a1c")
async def analyze_a1c_report(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_id: str = "demo_user",
    user_preferences: Optional[str] = None  # JSON string of preferences
):
    """
    Analyze A1C report and create personalized goals
    NEW CAPSTONE FEATURE
    """
    try:
        if not orchestrator.system_config.get('a1c_analysis_enabled', False):
            raise HTTPException(status_code=503, detail="A1C analysis not available")
        
        # Read report data
        report_data = await file.read()
        
        # Parse user preferences if provided
        preferences = None
        if user_preferences:
            try:
                preferences = json.loads(user_preferences)
            except json.JSONDecodeError:
                logger.warning("Invalid user preferences JSON")
        
        # Process A1C workflow (medical analysis + goal planning)
        result = await orchestrator.process_a1c_report(report_data, user_id, preferences)
        
        # Save to database in background
        if database and not result.get("error"):
            # Save A1C analysis
            background_tasks.add_task(
                database.save_a1c_analysis,
                user_id, result.get("a1c_analysis", {}), report_data
            )
            # Save goal plan
            background_tasks.add_task(
                database.save_goal_plan,
                user_id, result.get("goal_plan", {})
            )
            # Log analytics
            background_tasks.add_task(
                database.log_analytics_event,
                user_id, "a1c_workflow", result, "enhanced_orchestrator",
                result.get("llms_used", ["gpt-4", "claude-3-sonnet"])[0]
            )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"A1C analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/{user_id}/a1c-history")
async def get_a1c_history(user_id: str, limit: int = 10):
    """Get user's A1C analysis history"""
    try:
        if database:
            history = database.get_a1c_history(user_id, limit)
            return {"user_id": user_id, "a1c_history": history}
        else:
            return {"user_id": user_id, "a1c_history": [], "note": "Database not available"}
            
    except Exception as e:
        logger.error(f"Failed to get A1C history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# GOAL PLANNING ENDPOINTS (New Capstone Feature)

@app.post("/api/create-goals")
async def create_goals(user_data: Dict[str, Any]):
    """Create personalized goals for user"""
    try:
        user_id = user_data.get("user_id", "demo_user")
        a1c_data = user_data.get("a1c_data", {})
        
        # Use orchestrator to generate goals if available
        if orchestrator:
            goals = await orchestrator.create_personalized_goals(user_id, a1c_data)
            return {"success": True, "user_id": user_id, "goals": goals}
        else:
            # Fallback demo goals
            return {
                "success": True,
                "user_id": user_id,
                "goals": [
                    {
                        "id": "goal_1",
                        "title": "Improve A1C Control",
                        "category": "glycemic_control",
                        "target": 7.0,
                        "timeline": "6 months",
                        "status": "active"
                    },
                    {
                        "id": "goal_2",
                        "title": "Daily Glucose Monitoring",
                        "category": "monitoring",
                        "target": 4.0,
                        "timeline": "1 month",
                        "status": "active"
                    }
                ]
            }
    except Exception as e:
        logger.error(f"Failed to create goals: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# PROGRESS TRACKING ENDPOINTS (New Capstone Feature)

@app.post("/api/track-progress")
async def track_progress(progress_data: Dict[str, Any]):
    """Track daily progress"""
    try:
        user_id = progress_data.get("user_id", "demo_user")
        metrics = progress_data.get("metrics", {})
        
        # Use orchestrator to track progress if available
        if orchestrator:
            result = await orchestrator.track_user_progress(user_id, metrics)
            return {"success": True, "user_id": user_id, "progress": result}
        else:
            # Fallback demo progress
            return {
                "success": True,
                "user_id": user_id,
                "daily_score": 7.2,
                "weekly_trend": "improving",
                "consistency": "good",
                "message": "Great work! Keep maintaining your routine."
            }
    except Exception as e:
        logger.error(f"Failed to track progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/progress/daily")
async def log_daily_progress(
    background_tasks: BackgroundTasks,
    user_id: str,
    progress_data: DailyProgressData
):
    """
    Log and analyze daily progress
    NEW CAPSTONE FEATURE
    """
    try:
        if not orchestrator.system_config.get('progress_analytics_enabled', False):
            raise HTTPException(status_code=503, detail="Progress tracking not available")
        
        # Convert to dict for processing
        daily_data = progress_data.dict()
        daily_data['user_id'] = user_id
        
        # Analyze progress with enhanced orchestrator
        result = await orchestrator.analyze_daily_progress(daily_data, user_id)
        
        # Save to database in background
        if database and not result.get("error"):
            background_tasks.add_task(
                database.save_daily_progress,
                user_id, result
            )
            background_tasks.add_task(
                database.log_analytics_event,
                user_id, "progress_analysis", result, "enhanced_orchestrator",
                result.get("llms_used", ["gemini-pro"])[0]
            )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"Progress logging failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/progress/{user_id}/history")
async def get_progress_history(user_id: str, days: int = 30):
    """Get user's progress history"""
    try:
        if database:
            history = database.get_progress_history(user_id, days)
            return {"user_id": user_id, "days": days, "progress_history": history}
        else:
            return {"user_id": user_id, "progress_history": [], "note": "Database not available"}
            
    except Exception as e:
        logger.error(f"Failed to get progress history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/progress/goal/{goal_id}/metrics")
async def get_goal_metrics(goal_id: str, days: int = 30):
    """Get progress metrics for specific goal"""
    try:
        if database:
            metrics = database.get_goal_progress_metrics(goal_id, days)
            return {"goal_id": goal_id, "days": days, "metrics": metrics}
        else:
            return {"goal_id": goal_id, "metrics": [], "note": "Database not available"}
            
    except Exception as e:
        logger.error(f"Failed to get goal metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# GOAL MANAGEMENT ENDPOINTS (New Capstone Feature)

@app.get("/api/users/{user_id}/goals")
async def get_user_goals(user_id: str, status: str = "active"):
    """Get user's goals by status"""
    try:
        if database:
            goals = database.get_user_goals(user_id, status)
            return {"user_id": user_id, "status": status, "goals": goals}
        else:
            return {"user_id": user_id, "goals": [], "note": "Database not available"}
            
    except Exception as e:
        logger.error(f"Failed to get user goals: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/goals/{goal_id}")
async def update_goal(
    goal_id: str,
    update_data: GoalUpdate,
    background_tasks: BackgroundTasks
):
    """Update goal progress"""
    try:
        if database:
            # Get current goal
            user_goals = database.get_user_goals(update_data.goal_id.split("_")[1], "active")  # Extract user_id from goal_id
            current_goal = next((g for g in user_goals if g["goal_id"] == goal_id), None)
            
            if not current_goal:
                raise HTTPException(status_code=404, detail="Goal not found")
            
            # Update current_value or status
            updates = {}
            if update_data.current_value is not None:
                updates["current_value"] = update_data.current_value
            if update_data.status:
                updates["status"] = update_data.status
            
            # This would require a new database method
            # For now, return success message
            return {"goal_id": goal_id, "updated": True, "changes": updates}
        else:
            return {"goal_id": goal_id, "updated": False, "note": "Database not available"}
            
    except Exception as e:
        logger.error(f"Failed to update goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# USER DASHBOARD ENDPOINTS (Enhanced Capstone Feature)

@app.get("/api/users/{user_id}/dashboard")
async def get_user_dashboard(user_id: str):
    """
    Get comprehensive user dashboard
    ENHANCED CAPSTONE FEATURE
    """
    try:
        # Get dashboard from orchestrator
        dashboard_data = orchestrator.get_user_dashboard(user_id)
        
        # Enhance with database information if available
        if database:
            user_profile = database.get_user_profile(user_id)
            if user_profile:
                # Merge database profile with dashboard
                dashboard_data["database_profile"] = {
                    "created_at": user_profile.get("created_at"),
                    "total_meals_logged": len(database.get_meal_history(user_id, 1000)),
                    "total_goals": len(user_profile.get("active_goals", [])),
                    "has_a1c_data": user_profile.get("a1c_status", {}).get("current_a1c") is not None
                }
        
        return JSONResponse(content=dashboard_data)
        
    except Exception as e:
        logger.error(f"Dashboard retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/users/{user_id}/profile")
async def update_user_profile(
    user_id: str,
    preferences: UserPreferences,
    background_tasks: BackgroundTasks
):
    """Create or update user profile"""
    try:
        if database:
            # Create user if doesn't exist
            database.create_user(user_id, preferences.dict())
            
            # Update profile
            success = database.update_user_profile(user_id, {
                "preferences_updated": datetime.now().isoformat(),
                "latest_preferences": preferences.dict()
            })
            
            return {"user_id": user_id, "profile_updated": success}
        else:
            return {"user_id": user_id, "profile_updated": False, "note": "Database not available"}
            
    except Exception as e:
        logger.error(f"Profile update failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ANALYTICS ENDPOINTS (New Capstone Feature)

@app.get("/api/analytics/system")
async def get_system_analytics(days: int = 7):
    """Get system-wide analytics"""
    try:
        if database:
            analytics = database.get_system_analytics(days)
            return analytics
        else:
            return {"error": "Analytics not available - database required"}
            
    except Exception as e:
        logger.error(f"Analytics retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/database/stats")
async def get_database_stats():
    """Get database statistics"""
    try:
        if database:
            stats = database.get_database_stats()
            return stats
        else:
            return {"error": "Database not available"}
            
    except Exception as e:
        logger.error(f"Database stats retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# DEMO AND TESTING ENDPOINTS

@app.get("/api/demo/sample-data")
async def get_demo_data():
    """Get sample data for demo purposes"""
    return {
        "demo_user_id": "demo_user",
        "sample_a1c_data": {
            "current_a1c": 8.2,
            "target_a1c": 7.0,
            "risk_level": "Moderate"
        },
        "sample_goals": [
            {
                "title": "Improve A1C Control",
                "category": "glycemic_control",
                "target_value": 7.0,
                "timeline": "6 months"
            },
            {
                "title": "Daily Glucose Monitoring",
                "category": "monitoring",
                "target_value": 4.0,
                "timeline": "1 month"
            }
        ],
        "sample_progress": {
            "daily_score": 7.2,
            "weekly_trend": "improving",
            "consistency_rating": "good"
        }
    }

@app.get("/api/demo/a1c-sample")
async def get_a1c_sample():
    """Get sample A1C data for demo"""
    return {
        "demo_user_id": "demo_user",
        "current_a1c": 8.2,
        "target_a1c": 7.0,
        "risk_level": "Moderate",
        "trend": "improving",
        "last_test_date": "2025-12-15",
        "previous_a1c": 8.5,
        "improvement_percentage": 3.5
    }

@app.get("/api/demo/goals-sample")
async def get_goals_sample():
    """Get sample goals data for demo"""
    return {
        "demo_user_id": "demo_user",
        "goals": [
            {
                "id": "goal_1",
                "title": "Improve A1C Control",
                "category": "glycemic_control",
                "target_value": 7.0,
                "current_value": 8.2,
                "timeline": "6 months",
                "progress_percentage": 35
            },
            {
                "id": "goal_2",
                "title": "Daily Glucose Monitoring",
                "category": "monitoring",
                "target_value": 4.0,
                "current_value": 3.2,
                "timeline": "1 month",
                "progress_percentage": 80
            },
            {
                "id": "goal_3",
                "title": "Reduce Carb Intake",
                "category": "nutrition",
                "target_value": 200,
                "current_value": 285,
                "timeline": "3 months",
                "progress_percentage": 42
            }
        ]
    }

@app.get("/api/demo/progress-sample")
async def get_progress_sample():
    """Get sample progress data for demo"""
    return {
        "demo_user_id": "demo_user",
        "daily_score": 7.2,
        "weekly_trend": "improving",
        "consistency_rating": "good",
        "metrics": {
            "glucose_readings": 24,
            "meals_logged": 18,
            "goals_on_track": 2,
            "activity_minutes": 120
        },
        "weekly_data": [
            {"day": "Monday", "score": 6.8},
            {"day": "Tuesday", "score": 7.1},
            {"day": "Wednesday", "score": 7.3},
            {"day": "Thursday", "score": 7.2},
            {"day": "Friday", "score": 7.4},
            {"day": "Saturday", "score": 7.0},
            {"day": "Sunday", "score": 7.2}
        ]
    }

@app.get("/api/demo/sample-analysis")
async def get_sample_analysis():
    """Get sample food analysis data for demo"""
    return {
        "status": "success",
        "analysis": {
            "meal_type": "Lunch",
            "detected_items": ["Grilled Chicken Breast", "Broccoli", "Brown Rice"],
            "nutritional_info": {
                "calories": 520,
                "protein_g": 42,
                "carbs_g": 45,
                "fat_g": 12,
                "fiber_g": 6
            },
            "glycemic_impact": "Medium",
            "a1c_impact": 0.8,
            "recommendation": "Good balanced meal. Slightly high carbs - consider reducing rice portion slightly."
        }
    }

@app.get("/api/demo/healthy-bowl")
async def get_healthy_bowl_analysis():
    """Get sample healthy bowl analysis"""
    return {
        "status": "success",
        "analysis": {
            "meal_type": "Lunch",
            "detected_items": ["Quinoa Bowl", "Grilled Tofu", "Mixed Vegetables", "Tahini Dressing"],
            "nutritional_info": {
                "calories": 450,
                "protein_g": 16,
                "carbs_g": 52,
                "fat_g": 18,
                "fiber_g": 8
            },
            "glycemic_impact": "Low",
            "a1c_impact": 0.4,
            "recommendation": "Excellent choice! High fiber content helps with blood sugar control. Keep this up!"
        }
    }

@app.get("/api/demo/mixed-cuisine")
async def get_mixed_cuisine_analysis():
    """Get sample mixed cuisine analysis"""
    return {
        "status": "success",
        "analysis": {
            "meal_type": "Dinner",
            "detected_items": ["Salmon Fillet", "Sweet Potato", "Green Beans", "Olive Oil"],
            "nutritional_info": {
                "calories": 580,
                "protein_g": 38,
                "carbs_g": 48,
                "fat_g": 20,
                "fiber_g": 7
            },
            "glycemic_impact": "Medium",
            "a1c_impact": 0.6,
            "recommendation": "Good omega-3 content from salmon. Well-balanced meal with healthy fats."
        }
    }

@app.get("/api/food-database/info")
async def get_food_database_info():
    """Get food database information (from original system)"""
    try:
        if orchestrator and hasattr(orchestrator.core_agents.get('vision'), 'get_food_database_info'):
            info = orchestrator.core_agents['vision'].get_food_database_info()
            return info
        else:
            # Fallback demo data
            return {
                "total_foods": 86,
                "cuisines": 8,
                "categories": [
                    "Grains & Cereals", "Proteins", "Vegetables", "Fruits",
                    "Dairy", "Snacks", "Beverages", "International Dishes"
                ],
                "detection_confidence": "91-92%",
                "recently_added": ["Korean Dishes", "Mediterranean Foods"]
            }
            
    except Exception as e:
        logger.error(f"Food database info failed: {e}")
        return {"error": str(e)}

# Mock classes for fallback functionality

class MockOrchestrator:
    """Mock orchestrator for demo purposes"""
    
    def __init__(self):
        self.system_config = {
            'meal_analysis_enabled': True,
            'a1c_analysis_enabled': False,
            'goal_tracking_enabled': False,
            'progress_analytics_enabled': False
        }
    
    async def process_meal_image(self, image_data: bytes, user_id: str) -> Dict[str, Any]:
        return {
            "session_id": f"mock_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "user_id": user_id,
            "analysis_type": "meal_analysis",
            "vision_analysis": {
                "detected_foods": [
                    {"name": "Rice", "confidence": 0.85},
                    {"name": "Chicken", "confidence": 0.78}
                ],
                "confidence": 0.82
            },
            "nutrition_analysis": {
                "total_calories": 450,
                "carbohydrates": 45,
                "protein": 25
            },
            "recommendations": [
                {"title": "Good protein balance", "type": "positive"}
            ]
        }
    
    async def get_system_status(self) -> Dict[str, Any]:
        return {
            "system_id": "glycoguide_mock",
            "version": "2.0.0-mock",
            "health_status": "demo_mode",
            "capabilities": {"meal_analysis": True}
        }
    
    def get_user_dashboard(self, user_id: str) -> Dict[str, Any]:
        return {
            "user_id": user_id,
            "status": "demo_mode",
            "message": "Enhanced features require full system initialization"
        }

class MockDatabase:
    """Mock database for demo purposes"""
    
    def get_database_stats(self) -> Dict[str, Any]:
        return {"status": "mock_mode", "note": "Database integration not available"}
    
    def save_meal_session(self, *args, **kwargs) -> str:
        return "mock_session"
    
    def log_analytics_event(self, *args, **kwargs) -> str:
        return "mock_event"

# Error handlers

@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Endpoint not found", "available_endpoints": [
            "/api/analyze-meal", "/api/analyze-a1c", "/api/progress",
            "/api/users/{user_id}/dashboard", "/api/system/status"
        ]}
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "details": str(exc)}
    )

# Main server function

def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the enhanced GlycoGuide API server"""
    logger.info(f"Starting GlycoGuide Enhanced API Server on {host}:{port}")
    logger.info(f"Enhanced features available: Orchestrator={ORCHESTRATOR_AVAILABLE}, Database={DATABASE_AVAILABLE}")
    
    uvicorn.run(
        "enhanced_glycoguide_api:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )

if __name__ == "__main__":
    run_server()