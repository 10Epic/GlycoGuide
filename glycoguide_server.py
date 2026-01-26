#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GlycoGuide Web Server
Modern FastAPI backend for multi-agent AI meal analysis

Features:
- Real-time meal photo processing (2-3 seconds)
- Multi-agent AI coordination
- A1C-friendly scoring and recommendations
- Modern REST API with async processing
- Healthcare-focused design
"""

import asyncio
import json
import time
import logging
import os
from datetime import datetime
from typing import Dict, Optional, Any
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

# Import database integration
from database.glycoguide_db import GlycoGuideDatabase

# Import for async testing of API connections
import asyncio

# Load environment variables
try:
    from dotenv import load_dotenv
    import os
    
    # Try multiple approaches to find .env file
    env_loaded = False
    
    # Method 1: Use __file__ if available
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        env_path = os.path.join(script_dir, '.env')
        if os.path.exists(env_path):
            load_dotenv(env_path)
            logging.info("Environment variables loaded from " + env_path)
            env_loaded = True
    except NameError:
        pass
    
    # Method 2: Try current directory
    if not env_loaded:
        if os.path.exists('.env'):
            load_dotenv('.env')
            logging.info("✅ Environment variables loaded from ./.env")
            env_loaded = True
    
    # Method 3: Try absolute path
    if not env_loaded:
        abs_env_path = '/Users/jagannathmishra/GLYCOGUIDE/.env'
        if os.path.exists(abs_env_path):
            load_dotenv(abs_env_path)
            logging.info("Environment variables loaded from " + str(abs_env_path))
            env_loaded = True
    
    if not env_loaded:
        logging.warning("❌ Could not find .env file")
    
    # Verify API key is loaded
    if os.getenv('OPENAI_API_KEY'):
        logging.info("✅ OpenAI API key successfully loaded")
    else:
        logging.warning("❌ OpenAI API key not found in environment")
        
except ImportError:
    logging.warning("python-dotenv not installed - using system environment variables only")
import base64

# Import our modular AI system
from glycoguide_ai_system import GlycoGuideSystem

# ============================================================================
# FastAPI Application Setup
# ============================================================================

app = FastAPI(
    title="GlycoGuide™ API",
    description="Agentic AI Food Coach for A1C Management",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize GlycoGuide Multi-Agent AI System
glycoguide_system = None  # Will be initialized on startup
database = None  # Database instance

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# Request/Response Models
# ============================================================================

class MealAnalysisRequest(BaseModel):
    image_data: str
    user_context: Optional[Dict[str, Any]] = None
    analysis_level: Optional[str] = "comprehensive"

class QuickAnalysisRequest(BaseModel):
    meal_description: str
    user_goal: Optional[str] = "a1c_improvement"

# ============================================================================
# Core API Endpoints
# ============================================================================

@app.post("/api/analyze-meal")
async def analyze_meal(request: MealAnalysisRequest):
    """
    Main meal analysis endpoint - processes meal photos with multi-agent AI
    
    Expected processing time: 2-3 seconds
    Returns: A1C-friendly score + personalized recommendations
    """
    try:
        start_time = time.time()
        logger.info(f"🍽️ Starting meal analysis - Level: {request.analysis_level}")
        
        # Validate image data
        if not request.image_data or len(request.image_data) < 10:
            raise HTTPException(status_code=400, detail="Invalid or missing image data")
        
        # Process with AI system
        result = await glycoguide_system.analyze_meal(
            image_data=request.image_data,
            user_context=request.user_context
        )
        
        processing_time = time.time() - start_time
        logger.info(f"✅ Analysis complete - Time: {processing_time:.2f}s")
        logger.debug(f"🔍 Analysis result structure: {list(result.keys()) if isinstance(result, dict) else type(result)}")
        logger.debug(f"🔍 Full result: {result}")
        
        if result.get("success", False):
            # Handle different response structures
            analysis_data = result.get("analysis", result)
            performance_data = result.get("system_performance", {})
            
            # Store meal analysis in database for progress tracking
            if database:
                try:
                    user_id = request.user_context.get("user_id", "default_user")
                    
                    # Extract relevant data for storage - Fix mapping issue
                    detected_foods = analysis_data.get("foods_detected", analysis_data.get("foods", []))
                    nutrition_analysis = {
                        "glycemic_score": analysis_data.get("glycemic_score", 0),
                        "nutrition_analysis": analysis_data.get("nutrition_analysis", {}),
                        "total_carbs": analysis_data.get("total_carbs", 0),
                        "glycemic_load": analysis_data.get("glycemic_load", 0)
                    }
                    recommendations = analysis_data.get("recommendations", [])
                    confidence_score = analysis_data.get("confidence_score", 0.8)
                    
                    # Store in database
                    session_data = {
                        "detected_foods": detected_foods,
                        "nutrition_analysis": nutrition_analysis,
                        "recommendations": recommendations,
                        "confidence_score": confidence_score,
                        "vision_analysis": {"detected_foods": detected_foods}
                    }
                    
                    session_id = database.save_meal_session(
                        user_id=user_id,
                        session_data=session_data,
                        image_data=request.image_data.encode() if request.image_data else None
                    )
                    
                    logger.info(f"📊 Meal analysis stored in database: {session_id}")
                    
                except Exception as db_error:
                    logger.error(f"❌ Database storage failed: {db_error}")
                    # Continue without failing the analysis
            
            return {
                "status": "success",
                "message": "Meal analysis completed successfully",
                "data": analysis_data,
                "performance": performance_data,
                "api_processing_time": round(processing_time, 3)
            }
        else:
            error_msg = result.get("error", "Analysis failed - unknown error")
            logger.error(f"❌ Analysis failed: {error_msg}")
            raise HTTPException(status_code=500, detail=error_msg)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/api/quick-analysis")
async def quick_analysis(request: QuickAnalysisRequest):
    """
    Quick text-based meal analysis for demo purposes
    Processes meal descriptions without image upload
    """
    try:
        logger.info(f"🚀 Quick analysis: {request.meal_description}")
        
        # Simulate image data for text-based analysis
        simulated_image = f"text_analysis:{request.meal_description}"
        
        result = await glycoguide_system.analyze_meal(
            image_data=simulated_image,
            user_context={"goal": request.user_goal, "input_type": "text"}
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Quick analysis completed",
                "data": result["analysis"],
                "input_method": "text_description"
            }
        else:
            raise HTTPException(status_code=500, detail=result["error"])
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Quick analysis failed: {str(e)}")

@app.get("/api/test-debug")
async def test_debug_endpoint():
    """Test endpoint to verify our enhanced debugging code is active"""
    logger.info("🔬 ✅ DEBUG: Enhanced debugging code is ACTIVE!")
    return {"status": "enhanced_debugging_active", "timestamp": datetime.now().isoformat()}

@app.post("/api/analyze-a1c")
async def analyze_a1c_report(file: UploadFile = File(...)):
    """
    Real A1C Report Analysis with LLM Integration
    Processes uploaded medical reports using OCR + GPT-4
    """
    try:
        print(f"\n🔬 === A1C UPLOAD DEBUG START ===")
        print(f"🔬 Processing A1C report: {file.filename}")
        print(f"🔬 File content type: {file.content_type}")
        print(f"🔬 File size: {file.size if hasattr(file, 'size') else 'unknown'} bytes")
        
        logger.info(f"📋 Processing A1C report: {file.filename}")
        logger.info(f"🔬 File content type: {file.content_type}")
        logger.info(f"🔬 File size: {file.size if hasattr(file, 'size') else 'unknown'} bytes")
        
        # Validate file type
        if not file.content_type.startswith(('image/', 'application/pdf')):
            raise HTTPException(status_code=400, detail="Invalid file type. Please upload PDF, JPG, or PNG")
        
        # Read file content
        file_content = await file.read()
        print(f"🔬 File content read: {len(file_content)} bytes")
        print(f"🔬 File starts with: {file_content[:20]}")
        
        logger.info(f"🔬 File content read: {len(file_content)} bytes")
        logger.info(f"🔬 File starts with: {file_content[:20]}")
        
        # Initialize A1C analysis agent
        from agents.a1c_analysis_agent import A1CAnalysisAgent
        a1c_agent = A1CAnalysisAgent()
        print(f"🔬 A1C agent initialized successfully")
        logger.info(f"🔬 A1C agent initialized successfully")
        
        # Process the medical report
        print(f"🔬 Starting A1C analysis...")
        logger.info(f"🔬 Starting A1C analysis...")
        try:
            result = await a1c_agent.analyze_medical_report(
                file_content=file_content,
                filename=file.filename,
                content_type=file.content_type
            )
            print(f"🔬 A1C analysis result: success={result.get('success', False)}")
            logger.info(f"🔬 A1C analysis result: success={result.get('success', False)}")
        except Exception as analysis_error:
            print(f"🔬 ❌ A1C analysis failed with exception: {analysis_error}")
            logger.error(f"🔬 ❌ A1C analysis failed with exception: {analysis_error}")
            logger.error(f"🔬 Exception type: {type(analysis_error).__name__}")
            import traceback
            logger.error(f"🔬 Traceback: {traceback.format_exc()}")
            raise analysis_error
        
        if result["success"]:
            logger.info("✅ A1C analysis completed successfully")
            
            # Store A1C report in database for progress tracking
            if database:
                try:
                    user_id = "default_user"  # Could get from request context
                    analysis_data = result["analysis"]
                    
                    # Extract A1C values from nested structure
                    medical_data = analysis_data.get("medical_data", {})
                    current_a1c = analysis_data.get("a1c_value") or medical_data.get("current_a1c", 0)
                    previous_a1c = medical_data.get("previous_a1c")
                    risk_level = analysis_data.get("risk_level", "unknown")
                    
                    # Store A1C report  
                    a1c_data = {
                        "medical_data": {
                            "current_a1c": current_a1c,
                            "previous_a1c": previous_a1c,
                            "risk_level": risk_level
                        },
                        "clinical_analysis": analysis_data
                    }
                    
                    report_id = database.save_a1c_analysis(
                        user_id=user_id,
                        a1c_data=a1c_data,
                        report_data=file_content.encode() if isinstance(file_content, str) else file_content
                    )
                    
                    logger.info(f"📊 A1C report stored in database: {report_id}")
                    
                except Exception as db_error:
                    logger.error(f"❌ Database storage failed: {db_error}")
                    # Continue without failing the analysis
            
            return {
                "status": "success",
                "message": "A1C report analyzed successfully",
                "analysis": result["analysis"],
                "recommendations": result.get("recommendations", []),
                "timestamp": datetime.now().isoformat(),
                "file_processed": file.filename
            }
        else:
            logger.error(f"❌ A1C analysis failed: {result.get('error', 'Unknown error')}")
            raise HTTPException(status_code=500, detail=result["error"])
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ A1C analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"A1C analysis failed: {str(e)}")

@app.post("/api/create-goals")
async def create_personalized_goals(request: Dict[str, Any]):
    """
    Real Goal Planning with Claude AI
    Creates personalized SMART goals based on user data and preferences
    """
    try:
        logger.info("🎯 Creating personalized goals with Claude AI")
        logger.info(f"🎯 Request keys: {list(request.keys())}")
        
        user_id = request.get("user_id", "default_user")
        
        # Get the most recent A1C data from database
        a1c_analysis = None
        if database:
            try:
                a1c_reports = database.get_a1c_reports(user_id, limit=1)
                if a1c_reports:
                    latest_a1c = a1c_reports[0]
                    a1c_analysis = {
                        "analysis": {
                            "a1c_value": latest_a1c.get("current_a1c") or latest_a1c.get("a1c_value", 5.7),
                            "risk_level": latest_a1c.get("risk_level", "Unknown"),
                            "medical_data": latest_a1c
                        }
                    }
                    logger.info(f"🎯 Using stored A1C data: {a1c_analysis['analysis']['a1c_value']}%")
                else:
                    logger.info("🎯 No A1C data found in database, using defaults")
            except Exception as db_error:
                logger.warning(f"🎯 Database A1C retrieval failed: {db_error}")
        
        # Initialize Goal Planning Agent
        from agents.goal_planning_agent import GoalPlanningAgent
        goal_agent = GoalPlanningAgent()
        
        # Process goal creation request - handle both patterns
        if "a1c_analysis" in request:
            # Pattern: a1c_analysis + user_preferences (legacy)
            result = await goal_agent.create_personalized_goals(
                a1c_analysis=request.get("a1c_analysis"),
                user_preferences=request.get("user_preferences", {})
            )
        elif a1c_analysis:
            # Pattern: database A1C + user preferences
            result = await goal_agent.create_personalized_goals(
                a1c_analysis=a1c_analysis,
                user_preferences=request.get("user_preferences", {}),
                user_profile=request.get("user_profile", {}),
                preferences=request.get("preferences", {})
            )
        else:
            # Pattern: user_profile + current_metrics + preferences (fallback)
            result = await goal_agent.create_personalized_goals(
                user_profile=request.get("user_profile", {}),
                current_metrics=request.get("current_metrics", {}),
                preferences=request.get("preferences", {})
            )
        
        logger.info(f"🎯 Goal agent result keys: {list(result.keys())}")
        
        if result.get("success", False):
            logger.info("✅ Goals created successfully")
            return {
                "status": "success",
                "message": "Personalized goals created",
                "goals": result.get("goals", []),
                "action_plan": result.get("implementation_plan", {}),
                "timeline": result.get("summary", {}).get("timeline", "6 months"),
                "timestamp": datetime.now().isoformat()
            }
        else:
            error_msg = result.get("error_message", "Goal planning failed")
            raise HTTPException(status_code=500, detail=error_msg)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Goal creation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Goal planning failed: {str(e)}")

@app.post("/api/track-progress")
async def analyze_progress_data(request: Dict[str, Any]):
    """
    Real Progress Tracking with Gemini AI
    Analyzes user data and generates progress insights and trends
    """
    try:
        logger.info("📈 Analyzing progress data with real historical data")
        
        user_id = request.get("user_id", "default_user")
        timeframe = request.get("timeframe", "30_days")
        
        # Get real historical data from database if available
        historical_data = []
        if database:
            try:
                # Get meal history
                meal_history = database.get_meal_history(user_id, limit=50)
                
                # Get A1C reports - automatically includes your uploaded 5.7% A1C
                a1c_reports = database.get_a1c_reports(user_id, limit=5)
                logger.info(f"📊 Retrieved {len(a1c_reports)} A1C reports from database")
                
                # Get daily progress entries
                daily_progress = database.get_daily_progress(user_id, days=30)
                
                # Get goal progress metrics
                goal_metrics = database.get_goal_metrics(user_id, days=30)
                
                # Combine into comprehensive historical data
                historical_data = {
                    "meal_sessions": meal_history,
                    "a1c_reports": a1c_reports,
                    "daily_progress": daily_progress,
                    "goal_metrics": goal_metrics,
                    "data_points": len(meal_history) + len(a1c_reports) + len(daily_progress)
                }
                
                logger.info(f"📊 Retrieved {historical_data['data_points']} real data points from database")
                
            except Exception as db_error:
                logger.warning(f"Database query failed, using provided data: {db_error}")
                historical_data = request.get("historical_data", [])
        else:
            # Fallback to provided data
            historical_data = request.get("historical_data", [])
        
        # Initialize Progress Tracking Agent
        from agents.progress_tracking_agent import ProgressTrackingAgent
        progress_agent = ProgressTrackingAgent()
        
        # Process progress analysis request with real data
        result = await progress_agent.analyze_user_progress(
            historical_data=historical_data,
            current_goals=request.get("current_goals", []),
            timeframe=timeframe
        )
        
        if result["success"]:
            logger.info("✅ Progress analysis completed with real data")
            return {
                "status": "success", 
                "message": "Progress analysis completed with historical data",
                "trends": result["trends"],
                "insights": result.get("insights", []),
                "recommendations": result.get("recommendations", []),
                "achievements": result.get("achievements", []),
                "data_source": "database" if database else "provided",
                "data_points": historical_data.get("data_points", 0) if isinstance(historical_data, dict) else len(historical_data),
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail=result["error"])
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Progress analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Progress tracking failed: {str(e)}")

@app.get("/api/system/status")
async def get_system_status():
    """Get comprehensive system health and performance metrics"""
    try:
        status = glycoguide_system.get_system_status()
        
        return {
            "status": "operational",
            "timestamp": datetime.now().isoformat(),
            "system": status,
            "api_info": {
                "framework": "FastAPI",
                "async_processing": True,
                "cors_enabled": True,
                "documentation": "/api/docs"
            },
            "database": {
                "connected": database is not None,
                "path": database.db_path if database else None
            }
        }
    except Exception as e:
        logger.error(f"❌ Status check failed: {str(e)}")
        raise HTTPException(status_code=500, detail="System status unavailable")

@app.get("/api/system/llm-status")
async def get_llm_status():
    """Get detailed LLM API status and authentication info"""
    try:
        from config.llm_config import LLMConfig
        
        # Get basic validation
        validation = LLMConfig.validate_setup()
        
        # Get actual model configurations
        openai_config = LLMConfig.get_agent_config('a1c_analysis')
        anthropic_config = LLMConfig.get_agent_config('goal_planning')
        gemini_config = LLMConfig.get_agent_config('progress_tracking')
        
        # Test each API if keys are available
        api_status = {
            "openai": {
                "api_key_configured": validation['openai_ready'],
                "connection_status": "not_tested",
                "model": openai_config['model'],
                "purpose": "A1C Analysis Agent"
            },
            "anthropic": {
                "api_key_configured": validation['anthropic_ready'],
                "connection_status": "not_tested", 
                "model": anthropic_config['model'],
                "purpose": "Goal Planning Agent"
            },
            "google_gemini": {
                "api_key_configured": validation['google_ready'],
                "connection_status": "not_tested",
                "model": gemini_config['model'],
                "purpose": "Progress Tracking Agent"
            }
        }
        
        # Test connections if keys are available
        if validation['openai_ready']:
            try:
                success = await test_openai_connection()
                api_status["openai"]["connection_status"] = "connected" if success else "failed"
            except:
                api_status["openai"]["connection_status"] = "failed"
        
        if validation['anthropic_ready']:
            try:
                success = await test_anthropic_connection()
                api_status["anthropic"]["connection_status"] = "connected" if success else "failed"
            except:
                api_status["anthropic"]["connection_status"] = "failed"
        
        if validation['google_ready']:
            try:
                success = await test_gemini_connection()
                api_status["google_gemini"]["connection_status"] = "connected" if success else "failed"
            except:
                api_status["google_gemini"]["connection_status"] = "failed"
        
        # Calculate overall status
        connected_count = sum(1 for api in api_status.values() if api["connection_status"] == "connected")
        total_configured = sum(1 for api in api_status.values() if api["api_key_configured"])
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": LLMConfig.get_demo_status(),
            "multi_llm_capable": validation['multi_llm_capable'],
            "apis_configured": total_configured,
            "apis_connected": connected_count,
            "api_details": api_status,
            "recommendations": get_api_recommendations(api_status)
        }
        
    except Exception as e:
        return {
            "timestamp": datetime.now().isoformat(),
            "error": f"Failed to get LLM status: {str(e)}"
        }

def get_api_recommendations(api_status):
    """Generate recommendations based on API status"""
    recommendations = []
    
    for provider, status in api_status.items():
        if not status["api_key_configured"]:
            recommendations.append(f"Configure {provider.upper()} API key for {status['purpose']}")
        elif status["connection_status"] == "failed":
            recommendations.append(f"Check {provider.upper()} API key and billing status")
    
    if not recommendations:
        recommendations.append("All configured APIs are working correctly!")
    
    return recommendations

@app.get("/api/system/capabilities")
async def get_capabilities():
    """Get detailed system capabilities and coverage"""
    return {
        "ai_architecture": "Multi-Agent System",
        "agents": {
            "vision_agent": {
                "purpose": "Food detection & portion analysis",
                "technology": "Google Vision API + ML fallback",
                "accuracy": "75-95%",
                "coverage": "86+ foods across 8 cuisines"
            },
            "nutrition_agent": {
                "purpose": "Glycemic impact & health analysis", 
                "capabilities": ["glycemic_load", "balance_scoring", "a1c_impact"],
                "scoring_range": "0-100"
            },
            "recommendation_agent": {
                "purpose": "Personalized AI coaching",
                "features": ["context_aware", "non_repetitive", "culturally_inclusive"],
                "recommendation_types": ["carb_optimization", "portion_balance", "activity_suggestions"]
            },
            "orchestrator_agent": {
                "purpose": "Workflow coordination",
                "capabilities": ["error_handling", "performance_monitoring", "result_aggregation"]
            }
        },
        "performance": {
            "target_latency": "2-3 seconds",
            "parallel_processing": True,
            "graceful_degradation": True
        },
        "supported_cuisines": [
            "Indian", "Chinese", "Italian", "Thai", "Japanese", "Mexican", "American", "Universal"
        ]
    }

@app.get("/api/system/food-database")
async def get_food_database_info():
    """Get current food database statistics"""
    try:
        # Import and create vision agent to get food database
        from agents.vision_agent import VisionAgent
        vision_agent = VisionAgent()
        food_count = len(vision_agent.food_database)
        
        # Count by cuisine
        cuisines = {}
        for food, data in vision_agent.food_database.items():
            cuisine = data['cuisine']
            if cuisine not in cuisines:
                cuisines[cuisine] = []
            cuisines[cuisine].append(food)
        
        return {
            "total_foods": food_count,
            "total_cuisines": len(cuisines),
            "cuisine_breakdown": {cuisine: len(foods) for cuisine, foods in cuisines.items()},
            "last_updated": "2026-01-20",
            "version": "2.0.0",
            "google_vision_active": vision_agent.use_google_vision
        }
    except Exception as e:
        logger.error(f"Error getting food database info: {e}")
        return {
            "total_foods": 86,
            "total_cuisines": 8,
            "error": str(e)
        }

# ============================================================================
# Demo & Testing Endpoints
# ============================================================================

@app.get("/api/demo/sample-analysis")
async def demo_sample_analysis():
    """Run a demo analysis with realistic sample meal"""
    try:
        logger.info("🎯 Running demo analysis")
        
        # Create a realistic demo meal - Indian thali (consistent demo)
        demo_request = MealAnalysisRequest(
            image_data="demo_indian_meal_rice_dal_curry",  # Specific demo identifier
            user_context={
                "goal": "a1c_improvement",
                "dietary_preference": "flexible", 
                "demo_mode": True,
                "meal_type": "lunch",
                "cuisine_preference": "indian"
            }
        )
        
        result = await analyze_meal(demo_request)
        
        return {
            "demo": True,
            "message": "Meal analysis completed successfully",
            **result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Demo failed: {str(e)}")

@app.get("/api/demo/healthy-bowl")
async def demo_healthy_bowl():
    """Demo: Healthy Bowl - Balanced Nutrition Analysis"""
    try:
        logger.info("🥗 Running healthy bowl demo")
        
        demo_request = MealAnalysisRequest(
            image_data="demo_healthy_bowl_balanced_nutrition",
            user_context={
                "goal": "a1c_improvement",
                "dietary_preference": "healthy", 
                "demo_mode": True,
                "meal_type": "lunch",
                "cuisine_preference": "healthy"
            }
        )
        
        result = await analyze_meal(demo_request)
        
        return {
            "demo": True,
            "demo_type": "healthy_bowl",
            "message": "Healthy bowl analysis completed successfully",
            **result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Healthy bowl demo failed: {str(e)}")

@app.get("/api/demo/mixed-cuisine")
async def demo_mixed_cuisine():
    """Demo: Mixed Cuisine - Multi-Cultural Food Analysis"""
    try:
        logger.info("🍝 Running mixed cuisine demo")
        
        demo_request = MealAnalysisRequest(
            image_data="demo_mixed_cuisine_multicultural",
            user_context={
                "goal": "a1c_improvement",
                "dietary_preference": "flexible", 
                "demo_mode": True,
                "meal_type": "dinner",
                "cuisine_preference": "mixed"
            }
        )
        
        result = await analyze_meal(demo_request)
        
        return {
            "demo": True,
            "demo_type": "mixed_cuisine",
            "message": "Mixed cuisine analysis completed successfully",
            **result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mixed cuisine demo failed: {str(e)}")

@app.get("/api/demo/a1c-sample")
async def demo_a1c_sample():
    """Demo: A1C Analysis Sample - Medical Assessment"""
    try:
        logger.info("🩺 Running A1C demo analysis")
        
        return {
            "demo": True,
            "demo_type": "a1c_analysis",
            "analysis": {
                "a1c_value": 7.2,  # Use numeric value, not string
                "risk_level": "Moderate Risk",
                "clinical_interpretation": "Your A1C level of 7.2% indicates moderate diabetes control. This is above the recommended target of <7% for most adults with diabetes.",
                "risk_factors": [
                    "A1C above target range (7.0%+)",
                    "Potential for cardiovascular complications",
                    "Increased risk of diabetic complications"
                ],
                "recommendations": [
                    {
                        "category": "Dietary Management",
                        "description": "Focus on low-glycemic foods and portion control. Limit refined carbohydrates and sugary foods."
                    },
                    {
                        "category": "Monitoring",
                        "description": "Monitor blood glucose levels more frequently, especially after meals."
                    },
                    {
                        "category": "Medical Consultation",
                        "description": "Discuss medication adjustments with your healthcare provider to improve glycemic control."
                    }
                ]
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"A1C demo failed: {str(e)}")

@app.get("/api/demo/goals-sample")
async def demo_goals_sample():
    """Demo: Goal Planning Sample - Personalized Goals"""
    try:
        logger.info("🎯 Running Goals demo")
        
        return {
            "demo": True,
            "demo_type": "goal_planning",
            "goals": [
                {
                    "id": 1,
                    "title": "Reduce A1C to Target",
                    "description": "Lower A1C from 8.2% to 7.0% through consistent glucose monitoring, carbohydrate management, and regular exercise routine. This is a priority goal given your current elevated level.",
                    "category": "Medical",
                    "target": "7.0%",
                    "current": "8.2%",
                    "progress": 20,
                    "timeline": "6 months",
                    "status": "In Progress",
                    "priority": "Critical",
                    "actions": [
                        "Monitor carb intake strictly (<150g/day)",
                        "Exercise 45 min, 5x/week minimum",
                        "Weekly meal prep with diabetes-friendly foods",
                        "Check blood glucose 4x daily",
                        "Monthly healthcare provider check-ins"
                    ]
                },
                {
                    "id": 2,
                    "title": "Weight Management",
                    "description": "Achieve sustainable weight loss from 195 lbs to 180 lbs through calorie management, increased protein intake, and portion control to support A1C reduction.",
                    "category": "Lifestyle",
                    "target": "180 lbs",
                    "current": "195 lbs",
                    "progress": 40,
                    "timeline": "8 months",
                    "status": "On Track",
                    "priority": "High",
                    "actions": [
                        "1600-1800 calorie daily limit",
                        "Increase protein to 25% of calories",
                        "Track portion sizes with measuring tools",
                        "Weekly weigh-ins for accountability"
                    ]
                },
                {
                    "id": 3,
                    "title": "Intensive Carb Management",
                    "description": "Reduce daily carbohydrate intake from 200g to 120g by choosing complex carbs, proper timing, and protein pairing strategies. Critical for A1C improvement.",
                    "category": "Nutrition",
                    "target": "120g/day",
                    "current": "200g/day",
                    "progress": 30,
                    "timeline": "3 months",
                    "status": "Needs Attention",
                    "priority": "Critical",
                    "actions": [
                        "Choose only complex, high-fiber carbs",
                        "Pair all carbs with protein or healthy fats",
                        "Time carbs around exercise periods",
                        "Use carb counting apps for accuracy"
                    ]
                }
            ],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Goals demo failed: {str(e)}")

@app.post("/api/create-goals-from-a1c")
async def create_goals_from_a1c_data(request: Dict[str, Any]):
    """
    Create personalized goals based on actual A1C analysis results
    """
    try:
        logger.info("🎯 Creating goals from A1C analysis data")
        
        # Extract A1C data from request
        a1c_value = request.get("current_a1c", 8.2)
        previous_a1c = request.get("previous_a1c")
        user_profile = request.get("user_profile", {})
        
        # Determine target A1C based on current level
        if a1c_value >= 9.0:
            target_a1c = 8.0
            timeline_months = 8
            priority = "Critical"
        elif a1c_value >= 8.0:
            target_a1c = 7.0
            timeline_months = 6
            priority = "Critical"
        elif a1c_value >= 7.5:
            target_a1c = 7.0
            timeline_months = 4
            priority = "High"
        else:
            target_a1c = 6.8
            timeline_months = 3
            priority = "Medium"
        
        # Calculate progress based on improvement needed
        improvement_needed = a1c_value - target_a1c
        progress = max(10, min(90, int((1 - improvement_needed / 3) * 100)))
        
        # Create personalized goals
        goals = [
            {
                "id": 1,
                "title": "Reduce A1C to Target",
                "description": f"Lower A1C from {a1c_value}% to {target_a1c}% through comprehensive diabetes management. {'Urgent medical intervention needed' if priority == 'Critical' else 'Systematic approach required'} given current elevation.",
                "category": "Medical",
                "target": f"{target_a1c}%",
                "current": f"{a1c_value}%",
                "progress": progress,
                "timeline": f"{timeline_months} months",
                "status": "In Progress" if a1c_value > 7.5 else "Maintenance",
                "priority": priority,
                "actions": [
                    f"Monitor carb intake strictly (<{120 if a1c_value > 8.0 else 150}g/day)",
                    f"Exercise {45 if a1c_value > 8.0 else 30} min, {'6x' if a1c_value > 8.5 else '5x'}/week",
                    "Meal prep with diabetes-friendly foods",
                    f"Check blood glucose {'4x' if a1c_value > 8.0 else '2-3x'} daily",
                    f"Healthcare provider visits every {'2-3' if a1c_value > 8.5 else '3-4'} weeks"
                ]
            },
            {
                "id": 2,
                "title": "Weight Management Support",
                "description": f"Support A1C reduction through weight management. Target sustainable loss to improve insulin sensitivity.",
                "category": "Lifestyle",
                "target": "180 lbs",
                "current": user_profile.get("current_weight", "195 lbs"),
                "progress": 35,
                "timeline": f"{timeline_months + 2} months",
                "status": "Supporting Goal",
                "priority": "High" if a1c_value > 8.0 else "Medium",
                "actions": [
                    f"{'1500-1700' if a1c_value > 8.5 else '1600-1800'} calorie daily limit",
                    "Increase protein to 25-30% of calories",
                    "Track portions with measuring tools",
                    "Weekly accountability check-ins"
                ]
            },
            {
                "id": 3,
                "title": "Intensive Carb Management",
                "description": f"Critical carbohydrate management to directly impact A1C. Reduce from estimated current intake to support glucose control.",
                "category": "Nutrition", 
                "target": f"{'100-120' if a1c_value > 8.5 else '120-150'}g/day",
                "current": f"{'200+' if a1c_value > 8.0 else '180'}g/day (estimated)",
                "progress": 25,
                "timeline": f"{max(2, timeline_months - 2)} months",
                "status": "Critical Focus",
                "priority": "Critical" if a1c_value > 8.0 else "High",
                "actions": [
                    "Choose only complex, high-fiber carbs",
                    "Pair ALL carbs with protein or healthy fats",
                    "Time carbs around exercise periods only",
                    "Use carb counting apps for precision tracking",
                    "Work with diabetes educator if available"
                ]
            }
        ]
        
        return {
            "success": True,
            "personalized": True,
            "based_on_a1c": a1c_value,
            "goals": goals,
            "timeline": f"{timeline_months} months",
            "priority_level": priority,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Personalized goal creation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Goal creation from A1C failed: {str(e)}")

@app.get("/api/demo/progress-sample")
async def demo_progress_sample():
    """Demo: Progress Tracking Sample - Analytics Dashboard"""
    try:
        logger.info("📈 Running Progress demo")
        
        return {
            "demo": True,
            "demo_type": "progress_tracking",
            "progress": {
                "days_tracked": 28,
                "meals_analyzed": 84,
                "avg_glycemic_load": 65.2,
                "improvement_trend": "+15%",
                "metrics": [
                    {
                        "name": "A1C Projection Trend",
                        "analysis": "Based on current meal patterns and glucose monitoring, your A1C is projected to improve from 8.2% to 7.5% over the next 3 months. Consistent carb management is showing positive results.",
                        "trend": "Improving ↗️",
                        "value": "8.2% → 7.5%"
                    },
                    {
                        "name": "Weight Management Progress", 
                        "analysis": "Lost 6 lbs in 4 weeks through consistent meal tracking and portion control. This weight loss is supporting better insulin sensitivity and glucose control.",
                        "trend": "Decreasing ↘️",
                        "value": "195 lbs → 189 lbs (-6 lbs)"
                    },
                    {
                        "name": "Glycemic Load Control",
                        "analysis": "Excellent progress! 75% of your meals are now under the target glycemic load of 70. Your average daily GL dropped from 95 to 65, significantly improving glucose stability.",
                        "trend": "Stable ➡️",
                        "value": "Average GL: 65 (Target: <70)"
                    },
                    {
                        "name": "Meal Consistency Tracking",
                        "analysis": "Outstanding adherence! 28 consecutive days of meal logging shows strong commitment. This data allows for precise A1C predictions and personalized recommendations.",
                        "trend": "Consistent ✅",
                        "value": "100% tracking rate (28/28 days)"
                    },
                    {
                        "name": "Blood Sugar Patterns",
                        "analysis": "Your post-meal glucose spikes have reduced by 22% since starting. The combination of low-GI foods and proper meal timing is working effectively.",
                        "trend": "Improving ↗️", 
                        "value": "Average spike: 48mg/dL (was 62mg/dL)"
                    }
                ]
            },
            "achievements": [
                {
                    "title": "Consistency Champion 🏆",
                    "description": "28 consecutive days of meal tracking - exceptional commitment to health management!",
                    "earned_date": "2026-01-20"
                },
                {
                    "title": "Low-GI Master 🌱",
                    "description": "80% of meals under target glycemic load - you're mastering blood sugar control!",
                    "earned_date": "2026-01-18"
                },
                {
                    "title": "A1C Improver 📈",
                    "description": "Projected 0.7% A1C reduction based on current progress - keep it up!",
                    "earned_date": "2026-01-15"
                }
            ],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Progress demo failed: {str(e)}")

@app.get("/api/health")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "service": "GlycoGuide™ API",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/api/test/database")
async def test_database():
    """Test database connection and functionality"""
    try:
        if not database:
            return {
                "status": "error", 
                "message": "Database not initialized",
                "database_connected": False
            }
        
        # Test database operations
        test_results = {
            "database_connected": True,
            "database_path": database.db_path,
            "tables_created": True,
            "test_operations": {}
        }
        
        # Test meal session save
        try:
            test_session_data = {
                "detected_foods": [{"name": "apple", "confidence": 0.9}],
                "nutrition_analysis": {"glycemic_load": 15},
                "recommendations": ["Good choice!"],
                "confidence_score": 0.8,
                "vision_analysis": {"detected_foods": [{"name": "apple", "confidence": 0.9}]}
            }
            
            session_id = database.save_meal_session(
                user_id="test_user",
                session_data=test_session_data
            )
            test_results["test_operations"]["meal_save"] = f"✅ Success: {session_id}"
        except Exception as e:
            test_results["test_operations"]["meal_save"] = f"❌ Failed: {str(e)}"
        
        # Test meal history retrieval
        try:
            history = database.get_meal_history("test_user", limit=5)
            test_results["test_operations"]["meal_history"] = f"✅ Retrieved {len(history)} records"
        except Exception as e:
            test_results["test_operations"]["meal_history"] = f"❌ Failed: {str(e)}"
        
        return test_results
        
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "database_connected": False
        }

# ============================================================================
# Metrics & Monitoring
# ============================================================================

@app.get("/api/metrics/performance")
async def get_performance_metrics():
    """Get system performance metrics for monitoring"""
    
    # Run a quick test analysis to measure current performance
    start_time = time.time()
    
    try:
        test_result = await glycoguide_system.analyze_meal(
            image_data="performance_test",
            user_context={"test": True}
        )
        
        test_time = time.time() - start_time
        
        return {
            "performance_test": {
                "success": test_result["success"],
                "processing_time": round(test_time, 3),
                "target_sla": "< 3 seconds",
                "sla_compliance": test_time < 3.0
            },
            "system_metrics": glycoguide_system.get_system_status(),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "performance_test": {
                "success": False,
                "error": str(e),
                "processing_time": time.time() - start_time
            },
            "timestamp": datetime.now().isoformat()
        }

# ============================================================================
# Frontend Routes
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the main frontend interface"""
    try:
        with open("frontend/index.html", "r") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(
            content="""
            <html>
                <head><title>GlycoGuide™</title></head>
                <body>
                    <h1>GlycoGuide™ API</h1>
                    <p>Frontend not found. API is running at:</p>
                    <ul>
                        <li><a href="/api/docs">API Documentation</a></li>
                        <li><a href="/api/system/status">System Status</a></li>
                        <li><a href="/api/demo/sample-analysis">Sample Analysis</a></li>
                    </ul>
                </body>
            </html>
            """
        )

# Mount static files
app.mount("/static", StaticFiles(directory="frontend", html=True), name="static")

# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler with structured error responses"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error": exc.detail,
            "timestamp": datetime.now().isoformat(),
            "path": str(request.url)
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle unexpected exceptions gracefully"""
    logger.error(f"❌ Unhandled exception: {str(exc)}")
    
    return JSONResponse(
        status_code=500,
        content={
            "status": "error", 
            "error": "Internal server error - please try again",
            "timestamp": datetime.now().isoformat(),
            "support": "Check system status at /api/system/status"
        }
    )

# ============================================================================
# Startup Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize system on startup with comprehensive API validation"""
    global glycoguide_system, database
    
    logger.info("🚀 Starting GlycoGuide™ API Server")
    logger.info("🤖 Multi-Agent AI System: Initializing...")
    
    # Step 1: Validate all LLM API keys and connections
    await validate_all_llm_apis()
    
    # Step 2: Initialize database
    try:
        database = GlycoGuideDatabase("data/glycoguide.db")
        logger.info("✅ Database initialized successfully")
        
        # Create a default user for testing (only if it doesn't exist)
        try:
            success = database.create_user("default_user", {"timezone": "PST"}, {"name": "Test User"})
            if success:
                logger.info("📊 Default user created for testing")
            else:
                logger.info("📊 Default user already exists - continuing")
        except Exception as user_error:
            logger.info("📊 Default user creation handled - continuing")
            
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        import traceback
        logger.error(f"Database traceback: {traceback.format_exc()}")
        database = None
    
    # Step 3: Initialize the modular multi-agent system
    glycoguide_system = GlycoGuideSystem()
    
    # Step 4: Verify system is ready
    status = glycoguide_system.get_system_status()
    logger.info(f"✅ System Status: {status['status']}")
    logger.info(f"🎯 Agents Active: 4")
    logger.info("🌟 GlycoGuide™ ready for meal analysis!")

async def validate_all_llm_apis():
    """Validate all LLM API keys and test connections during startup"""
    from config.llm_config import LLMConfig
    
    logger.info("🔐 Validating LLM API Authentication...")
    
    # Get validation status
    validation = LLMConfig.validate_setup()
    logger.info(f"📊 LLM Status: {LLMConfig.get_demo_status()}")
    
    # Test OpenAI (GPT-4 for A1C Analysis)
    if validation['openai_ready']:
        await test_openai_connection()
    else:
        logger.warning("❌ OpenAI API key not found - A1C analysis will use mock responses")
    
    # Test Anthropic (Claude for Goal Planning)
    if validation['anthropic_ready']:
        await test_anthropic_connection()
    else:
        logger.warning("❌ Anthropic API key not found - Goal planning will use mock responses")
    
    # Test Google/Gemini (for Progress Tracking)
    if validation['google_ready']:
        await test_gemini_connection()
    else:
        logger.warning("❌ Google API key not found - Progress tracking will use mock responses")
    
    # Summary
    active_llms = sum([validation['openai_ready'], validation['anthropic_ready'], validation['google_ready']])
    logger.info(f"🧠 LLM Status Summary: {active_llms}/3 providers active")
    
    if active_llms == 3:
        logger.info("🎉 Full Multi-LLM Architecture Active - All agents operational!")
    elif active_llms >= 1:
        logger.info("🟡 Partial LLM setup - Some agents will use mock responses")
    else:
        logger.warning("⚠️ No LLM APIs configured - All agents will use mock responses")

async def test_openai_connection():
    """Test OpenAI API connection"""
    try:
        import openai
        from config.llm_config import LLMConfig
        
        config = LLMConfig.get_agent_config('a1c_analysis')
        if config.get('api_key'):
            client = openai.OpenAI(api_key=config['api_key'])
            
            # Test with a minimal request
            response = client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": "Test connection. Respond with 'OK'."}],
                max_tokens=5
            )
            
            if response.choices[0].message.content:
                logger.info("✅ OpenAI GPT-4 API: Connected and authenticated")
                return True
        
    except Exception as e:
        logger.error(f"❌ OpenAI API connection failed: {str(e)}")
        if "authentication" in str(e).lower() or "api_key" in str(e).lower():
            logger.error("🔑 OpenAI API key authentication issue - check your API key")
        elif "quota" in str(e).lower():
            logger.error("💳 OpenAI API quota exceeded - check your billing")
    
    return False

async def test_anthropic_connection():
    """Test Anthropic Claude API connection"""
    try:
        import anthropic
        from config.llm_config import LLMConfig
        
        config = LLMConfig.get_agent_config('goal_planning')
        if config.get('api_key'):
            client = anthropic.Anthropic(api_key=config['api_key'])
            
            # Test with a minimal request
            response = client.messages.create(
                model="claude-3-haiku-20240307",  # Updated to available model
                max_tokens=5,
                messages=[{"role": "user", "content": "Test connection. Respond with 'OK'."}]
            )
            
            if response.content:
                logger.info("✅ Anthropic Claude API: Connected and authenticated")
                return True
        
    except Exception as e:
        logger.error(f"❌ Anthropic API connection failed: {str(e)}")
        if "authentication" in str(e).lower() or "api_key" in str(e).lower():
            logger.error("🔑 Anthropic API key authentication issue - check your API key")
        elif "credit" in str(e).lower() or "billing" in str(e).lower():
            logger.error("💳 Anthropic API credits issue - check your billing")
    
    return False

async def test_gemini_connection():
    """Test Google Gemini API connection with new google-genai package"""
    try:
        # Try new google.genai package first (recommended)
        try:
            import google.genai as genai
            from config.llm_config import LLMConfig
            
            config = LLMConfig.get_agent_config('progress_tracking')
            if config.get('api_key'):
                client = genai.Client(api_key=config['api_key'])
                
                # Test with a minimal request using new API
                response = client.models.generate_content(
                    model='gemini-2.0-flash-exp',
                    contents="Test connection. Respond with 'OK'."
                )
                
                if response.text:
                    logger.info("✅ Google Gemini API: Connected and authenticated (google-genai)")
                    return True
        
        except ImportError:
            # Fallback to deprecated package
            logger.warning("💡 Using deprecated google.generativeai package. Consider migrating to google-genai")
            import google.generativeai as old_genai
            from config.llm_config import LLMConfig
            
            config = LLMConfig.get_agent_config('progress_tracking')
            if config.get('api_key'):
                old_genai.configure(api_key=config['api_key'])
                model = old_genai.GenerativeModel('gemini-flash-latest')  # Updated to available model
                
                # Test with a minimal request
                response = model.generate_content("Test connection. Respond with 'OK'.")
                
                if response.text:
                    logger.info("✅ Google Gemini API: Connected and authenticated (deprecated google.generativeai)")
                    return True
        
    except Exception as e:
        logger.error(f"❌ Google Gemini API connection failed: {str(e)}")
        if "api_key" in str(e).lower() or "authentication" in str(e).lower():
            logger.error("🔑 Google API key authentication issue - check your API key")
        elif "quota" in str(e).lower():
            logger.error("💳 Google API quota exceeded - check your usage limits")
        elif "support for the `google.generativeai` package has ended" in str(e):
            logger.error("⚠️ URGENT: google.generativeai package is deprecated. Please migrate to google-genai package!")
    
    return False

@app.on_event("shutdown") 
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down GlycoGuide™ API Server")

# ============================================================================
# Development Server
# ============================================================================

if __name__ == "__main__":
    # Environment-aware server configuration
    port = int(os.getenv('PORT', 8080))  # Use PORT env var or default to 8080
    host = os.getenv('HOST', '0.0.0.0')
    environment = os.getenv('GLYCOGUIDE_ENV', 'local')
    
    print("🚀 Starting GlycoGuide™ Development Server")
    print("=" * 50)
    print(f"🌍 Environment: {environment.upper()}")
    print(f"🌐 Server: http://{host if host != '0.0.0.0' else 'localhost'}:{port}")
    print(f"📚 API Documentation: http://localhost:{port}/docs")
    print(f"📊 System Status: http://localhost:{port}/api/system/status")
    print(f"🧪 Demo Analysis: http://localhost:{port}/api/demo/sample-analysis")
    print("=" * 50)
    
    # Environment-specific uvicorn configuration
    uvicorn_config = {
        "app": "glycoguide_server:app",
        "host": host,
        "port": port,
        "log_level": "debug" if environment == 'local' else "info"
    }
    
    # Add reload only for local development
    if environment == 'local':
        uvicorn_config["reload"] = True
    
    uvicorn.run(**uvicorn_config)