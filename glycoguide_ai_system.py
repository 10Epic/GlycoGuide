#!/usr/bin/env python3
"""
GlycoGuide™ Multi-Agent AI System
Agentic AI Food Coach for A1C Management

Architecture:
- Orchestrator Agent: Central coordinator
- Vision Agent: Food detection & portion analysis
- Nutrition Agent: Glycemic impact & health analysis  
- Recommendation Agent: Personalized coaching

Performance: 2-3 second meal analysis
Coverage: 60+ foods across 6 cuisines
"""

import json
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod
import random
import base64

# Import real agents
from agents.vision_agent import VisionAgent
from agents.nutrition_agent import NutritionAgent  
from agents.recommendation_agent import RecommendationAgent

# ============================================================================
# Core Data Structures
# ============================================================================

@dataclass
@dataclass
class FoodItem:
    name: str
    confidence: float
    portion_size: str
    category: str
    glycemic_index: int
    fiber_content: str
    
@dataclass
class GlycemicProfile:
    glycemic_load: float
    insulin_impact: str
    glucose_stability: str
    carb_quality: str
    
@dataclass
class BalanceScore:
    overall_score: int
    carb_balance: int
    protein_balance: int
    fiber_score: int
    portion_score: int
    
@dataclass
class RecommendationAction:
    title: str
    description: str
    impact: str
    effort_level: str
    timeframe: str

@dataclass
class MealAnalysis:
    analysis_id: str
    foods_detected: List[FoodItem]
    glycemic_profile: GlycemicProfile
    balance_score: BalanceScore
    recommendations: List[RecommendationAction]
    processing_time: float
    confidence_level: str

# ============================================================================
# Base Agent Architecture
# ============================================================================

class BaseAgent(ABC):
    """Base class for all GlycoGuide agents"""
    
    def __init__(self, name: str):
        self.name = name
        self.start_time = None
        
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent with timing and error handling"""
        self.start_time = time.time()
        try:
            result = await self.process(input_data)
            execution_time = time.time() - self.start_time
            return {
                "agent": self.name,
                "status": "success",
                "execution_time": round(execution_time, 3),
                "result": result
            }
        except Exception as e:
            execution_time = time.time() - self.start_time
            return {
                "agent": self.name,
                "status": "error",
                "execution_time": round(execution_time, 3),
                "error": str(e)
            }
    
    @abstractmethod
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Agent-specific processing logic"""
        pass

# ============================================================================
# GlycoGuide Main System Class
# ============================================================================

class GlycoGuideSystem:
    """
    Main GlycoGuide™ API System
    Multi-agent AI architecture for A1C-friendly meal analysis
    """
    
    def __init__(self):
        self.vision_agent = VisionAgent()
        self.nutrition_agent = NutritionAgent()
        self.recommendation_agent = RecommendationAgent()
        self.system_start_time = datetime.now()
        
    async def analyze_meal(self, image_data: str, user_context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Main meal analysis endpoint
        
        Args:
            image_data: Base64 encoded meal image
            user_context: Optional user preferences/goals
            
        Returns:
            Complete meal analysis with A1C-friendly recommendations
        """
        
        workflow_start = time.time()
        analysis_id = f"glyco_{int(time.time() * 1000)}"
        
        try:
            # Phase 1: Vision Analysis - Use original method
            vision_data = await self.vision_agent.analyze_image(image_data, user_context)
            
            # Phase 2: Nutrition Analysis - Use original method, pass foods list
            foods_detected = vision_data.get('foods_detected', [])
            nutrition_data = await self.nutrition_agent.analyze_nutrition(foods_detected, user_context)
            
            # Phase 3: Recommendation Generation - Use original method
            recommendation_data = await self.recommendation_agent.generate_recommendations(
                nutrition_data, vision_data, user_context
            )
            
            # Aggregate results
            total_time = time.time() - workflow_start
            
            # Build comprehensive meal analysis
            meal_analysis = self._build_meal_analysis(
                analysis_id=analysis_id,
                vision_data=vision_data,
                nutrition_data=nutrition_data, 
                recommendation_data=recommendation_data,
                processing_time=total_time
            )
            
            return {
                "success": True,
                "analysis": meal_analysis,
                "agent_performance": {
                    "total_time": round(total_time, 3)
                }
            }
            
        except Exception as e:
            return {
            }
    
    def _build_meal_analysis(self, analysis_id: str, vision_data: Dict, 
                           nutrition_data: Dict, recommendation_data: Dict, 
                           processing_time: float) -> Dict[str, Any]:
        """Build comprehensive meal analysis response"""
        
        try:
            # Convert detected foods to structured format with field mapping
            foods_detected_raw = vision_data.get("foods_detected", [])
            foods_detected = []
            
            for food in foods_detected_raw:
                try:
                    # Map vision agent fields to FoodItem fields
                    food_item = FoodItem(
                        name=food.get("name", "Unknown"),
                        confidence=food.get("confidence", 0.8),
                        portion_size=food.get("portion_size", "medium"),
                        category=food.get("category", "unknown"),
                        glycemic_index=food.get("gi_value", 50),  # Map gi_value to glycemic_index
                        fiber_content=food.get("fiber_content", "medium")
                    )
                    foods_detected.append(food_item)
                except Exception as food_error:
                    # If individual food conversion fails, keep raw data
                    foods_detected.append(food)
            
            # Build glycemic profile
            glycemic_profile = GlycemicProfile(**nutrition_data["glycemic_profile"])
            
            # Build balance score
            balance_score = BalanceScore(**nutrition_data["balance_score"])
            
            # Build recommendations
            recommendations = [
                RecommendationAction(**rec) for rec in recommendation_data.get("recommendations", [])
            ]
            
            # Determine confidence level
            confidence_level = self._determine_confidence_level(
                vision_data.get("confidence_level", "medium"),
                nutrition_data.get("analysis_confidence", "medium")
            )
            
            # Create meal analysis
            analysis = MealAnalysis(
                analysis_id=analysis_id,
                foods_detected=foods_detected,
                glycemic_profile=glycemic_profile,
                balance_score=balance_score,
                recommendations=recommendations,
                processing_time=round(processing_time, 3),
                confidence_level=confidence_level
            )
            
            return asdict(analysis)
            
        except Exception as e:
            # Return a fallback response if there's an error with dataclass conversion
            return {
                "analysis_id": analysis_id,
                "foods_detected": vision_data.get("foods_detected", []),
                "glycemic_profile": nutrition_data.get("glycemic_profile", {}),
                "balance_score": nutrition_data.get("balance_score", {}),
                "recommendations": recommendation_data.get("recommendations", []),
                "processing_time": round(processing_time, 3),
                "confidence_level": "medium",
                "error_note": f"Fallback format due to: {str(e)}"
            }
    
    def _determine_confidence_level(self, vision_confidence: str, nutrition_confidence: str) -> str:
        """Aggregate confidence across agents"""
        confidence_map = {"low": 1, "medium": 2, "high": 3}
        
        avg_confidence = (confidence_map.get(vision_confidence, 2) + 
                         confidence_map.get(nutrition_confidence, 2)) / 2
        
        if avg_confidence >= 2.5:
            return "high"
        elif avg_confidence >= 1.5:
            return "medium"
        else:
            return "low"
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get system health and capability status"""
        uptime = datetime.now() - self.system_start_time
        
        return {
            "status": "operational",
            "system_name": "GlycoGuide™ Multi-Agent AI System",
            "version": "1.0.0",
            "uptime_seconds": int(uptime.total_seconds()),
            "capabilities": {
                "food_detection": "active",
                "nutrition_analysis": "active", 
                "ai_recommendations": "active",
                "multi_agent_coordination": "active"
            },
            "performance": {
                "avg_processing_time": "2-3 seconds",
                "food_coverage": "60+ foods, 6 cuisines",
                "confidence_range": "75-95%"
            },
            "agents": {
                "vision_agent": "operational",
                "nutrition_agent": "operational",
                "recommendation_agent": "operational"
            }
        }
