#!/usr/bin/env python3
"""
GlycoGuide™ Web Server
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
from datetime import datetime
from typing import Dict, Optional, Any
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn
import base64

# Import our modular AI system
from glycoguide_ai_system_new import create_glycoguide_system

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
            }
        }
    except Exception as e:
        logger.error(f"❌ Status check failed: {str(e)}")
        raise HTTPException(status_code=500, detail="System status unavailable")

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

@app.get("/api/health")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "service": "GlycoGuide™ API",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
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
    """Initialize system on startup"""
    global glycoguide_system
    
    logger.info("🚀 Starting GlycoGuide™ API Server")
    logger.info("🤖 Multi-Agent AI System: Initializing...")
    
    # Initialize the modular multi-agent system
    glycoguide_system = create_glycoguide_system()
    
    # Verify system is ready
    status = glycoguide_system.get_system_status()
    logger.info(f"✅ System Status: {status['system_info']['status']}")
    logger.info(f"🎯 Agents Active: 4")
    logger.info("🌟 GlycoGuide™ ready for meal analysis!")

@app.on_event("shutdown") 
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down GlycoGuide™ API Server")

# ============================================================================
# Development Server
# ============================================================================

if __name__ == "__main__":
    print("🚀 Starting GlycoGuide™ Development Server")
    print("=" * 50)
    print("🌐 API Documentation: http://localhost:8000/api/docs")
    print("📊 System Status: http://localhost:8000/api/system/status")
    print("🧪 Demo Analysis: http://localhost:8000/api/demo/sample-analysis")
    print("=" * 50)
    
    uvicorn.run(
        "glycoguide_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )