#!/usr/bin/env python3
"""
GlycoGuide™ Orchestrator Agent
Central coordination agent for multi-agent meal analysis workflow

Responsibilities:
- Agent workflow orchestration
- Inter-agent communication
- Result aggregation and validation
- Error handling and graceful degradation
- Performance monitoring
"""

import asyncio
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

# Import specialized agents
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from vision_agent import VisionAgent
from nutrition_agent import NutritionAgent  
from recommendation_agent import RecommendationAgent


@dataclass
class MealAnalysisResult:
    """Complete meal analysis result structure"""
    analysis_id: str
    foods_detected: List[Dict]
    glycemic_profile: Dict
    balance_score: Dict
    health_metrics: Dict
    recommendations: List[Dict]
    improvement_plan: Dict
    processing_time: float
    confidence_level: str
    agent_performance: Dict
    success_prediction: Dict
    motivational_message: str


class OrchestratorAgent:
    """
    Central Orchestrator Agent - System Brain & Traffic Controller
    
    Core Responsibilities:
    - End-to-end workflow orchestration
    - Multi-agent coordination and communication
    - Result validation and aggregation
    - Performance monitoring and optimization
    - Error handling with graceful degradation
    - Quality assurance across agent outputs
    """
    
    def __init__(self):
        self.agent_name = "Orchestrator Agent"
        self.version = "1.0.0"
        self.workflow_version = "A1C-Optimized v2.1"
        
        # Initialize specialized agents
        self.vision_agent = VisionAgent()
        self.nutrition_agent = NutritionAgent()
        self.recommendation_agent = RecommendationAgent()
        
        # Performance tracking
        self.total_analyses = 0
        self.successful_analyses = 0
        self.average_processing_time = 0.0
        
        # Quality thresholds
        self.quality_thresholds = {
            "vision_confidence": 0.75,
            "nutrition_completeness": 0.8,
            "recommendation_relevance": 0.85
        }
    
    async def orchestrate_meal_analysis(self, image_data: str, user_context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Orchestrate complete end-to-end meal analysis workflow
        
        Args:
            image_data: Base64 encoded meal image or description
            user_context: Optional user preferences and context
            
        Returns:
            Complete aggregated meal analysis with all agent results
        """
        workflow_start = time.time()
        analysis_id = f"glyco_{int(time.time() * 1000)}"
        
        try:
            self.total_analyses += 1
            
            # Phase 1: Vision Analysis - Food Detection & Portion Analysis
            print(f"🔍 Phase 1: Vision Agent - Analyzing meal image...")
            vision_result = await self.vision_agent.analyze_image(image_data, user_context)
            
            if vision_result.get("status") != "success":
                raise Exception(f"Vision analysis failed: {vision_result.get('error', 'Unknown error')}")
            
            # Quality check: Vision confidence
            vision_confidence = vision_result.get("overall_confidence", 0.0)
            if vision_confidence < self.quality_thresholds["vision_confidence"]:
                print(f"⚠️  Vision confidence below threshold: {vision_confidence}")
            
            # Phase 2: Nutrition Analysis - Glycemic Impact & Health Scoring  
            print(f"📊 Phase 2: Nutrition Agent - Analyzing health impact...")
            foods_detected = vision_result.get("foods_detected", [])
            nutrition_result = await self.nutrition_agent.analyze_nutrition(foods_detected, user_context)
            
            if nutrition_result.get("status") != "success":
                raise Exception(f"Nutrition analysis failed: {nutrition_result.get('error', 'Unknown error')}")
            
            # Phase 3: Recommendation Generation - Personalized Coaching
            print(f"🎯 Phase 3: Recommendation Agent - Generating personalized coaching...")
            recommendation_result = await self.recommendation_agent.generate_recommendations(
                nutrition_result, vision_result, user_context
            )
            
            if recommendation_result.get("status") != "success":
                raise Exception(f"Recommendation generation failed: {recommendation_result.get('error', 'Unknown error')}")
            
            # Phase 4: Result Aggregation & Validation
            print(f"🔗 Phase 4: Orchestrator - Aggregating and validating results...")
            
            total_time = time.time() - workflow_start
            self.successful_analyses += 1
            
            # Update performance metrics
            self.average_processing_time = (
                (self.average_processing_time * (self.successful_analyses - 1) + total_time) 
                / self.successful_analyses
            )
            
            # Build comprehensive analysis result
            meal_analysis = await self._build_comprehensive_analysis(
                analysis_id=analysis_id,
                vision_data=vision_result,
                nutrition_data=nutrition_result,
                recommendation_data=recommendation_result,
                processing_time=total_time,
                user_context=user_context
            )
            
            # Final quality validation
            quality_score = self._validate_analysis_quality(meal_analysis)
            
            print(f"✅ Analysis complete - ID: {analysis_id} - Time: {total_time:.2f}s - Quality: {quality_score}")
            
            return {
                "status": "success",
                "analysis": meal_analysis,
                "quality_score": quality_score,
                "agent_performance": {
                    "vision_time": vision_result.get("processing_time", 0),
                    "nutrition_time": nutrition_result.get("processing_time", 0),
                    "recommendation_time": recommendation_result.get("processing_time", 0),
                    "orchestration_time": round(total_time, 3),
                    "total_agents": 3,
                    "success_rate": f"{(self.successful_analyses / self.total_analyses * 100):.1f}%"
                },
                "workflow_metadata": {
                    "workflow_version": self.workflow_version,
                    "analysis_id": analysis_id,
                    "timestamp": datetime.now().isoformat(),
                    "user_context_applied": bool(user_context)
                }
            }
            
        except Exception as e:
            error_time = time.time() - workflow_start
            print(f"❌ Analysis failed - ID: {analysis_id} - Error: {str(e)}")
            
            return {
                "status": "error", 
                "error": str(e),
                "analysis_id": analysis_id,
                "processing_time": error_time,
                "failed_phase": self._identify_failure_phase(str(e)),
                "recovery_suggestions": self._generate_recovery_suggestions(str(e))
            }
    
    async def _build_comprehensive_analysis(self, analysis_id: str, vision_data: Dict,
                                          nutrition_data: Dict, recommendation_data: Dict,
                                          processing_time: float, user_context: Optional[Dict]) -> Dict[str, Any]:
        """Build comprehensive meal analysis from all agent results"""
        
        try:
            # Extract and structure core data
            foods_detected = vision_data.get("foods_detected", [])
            glycemic_profile = nutrition_data.get("glycemic_profile", {})
            balance_score = nutrition_data.get("balance_score", {})
            health_metrics = nutrition_data.get("health_metrics", {})
            recommendations = recommendation_data.get("recommendations", [])
            improvement_plan = recommendation_data.get("improvement_plan", {})
            success_prediction = recommendation_data.get("success_prediction", {})
            motivational_message = recommendation_data.get("motivational_message", "")
            
            # Calculate overall confidence level
            confidence_level = self._determine_overall_confidence(
                vision_data.get("confidence_level", "medium"),
                nutrition_data.get("analysis_confidence", "medium"),
                len(recommendations)
            )
            
            # Build comprehensive analysis
            analysis = {
                "analysis_id": analysis_id,
                "foods_detected": foods_detected,
                "glycemic_profile": glycemic_profile,
                "balance_score": balance_score,
                "health_metrics": health_metrics,
                "recommendations": recommendations,
                "improvement_plan": improvement_plan,
                "processing_time": round(processing_time, 3),
                "confidence_level": confidence_level,
                "success_prediction": success_prediction,
                "motivational_message": motivational_message,
                
                # Additional analysis metadata
                "meal_summary": self._generate_meal_summary(foods_detected, balance_score),
                "key_insights": self._extract_key_insights(glycemic_profile, balance_score, recommendations),
                "progress_tracking": self._generate_progress_metrics(balance_score),
                "educational_content": self._generate_educational_content(glycemic_profile, foods_detected)
            }
            
            return analysis
            
        except Exception as e:
            # Fallback to basic structure if complex aggregation fails
            print(f"⚠️  Using fallback analysis structure due to: {str(e)}")
            return {
                "analysis_id": analysis_id,
                "foods_detected": vision_data.get("foods_detected", []),
                "glycemic_profile": nutrition_data.get("glycemic_profile", {}),
                "balance_score": nutrition_data.get("balance_score", {}),
                "recommendations": recommendation_data.get("recommendations", []),
                "processing_time": round(processing_time, 3),
                "confidence_level": "medium",
                "fallback_mode": True,
                "error_note": f"Simplified structure due to: {str(e)}"
            }
    
    def _determine_overall_confidence(self, vision_conf: str, nutrition_conf: str, num_recommendations: int) -> str:
        """Determine overall analysis confidence across all agents"""
        
        confidence_scores = {
            "low": 1, "medium": 2, "high": 3
        }
        
        vision_score = confidence_scores.get(vision_conf, 2)
        nutrition_score = confidence_scores.get(nutrition_conf, 2) 
        rec_score = min(3, max(1, num_recommendations / 2))  # 0-6 recs -> 1-3 score
        
        avg_confidence = (vision_score + nutrition_score + rec_score) / 3
        
        if avg_confidence >= 2.7:
            return "high"
        elif avg_confidence >= 2.0:
            return "medium"  
        else:
            return "low"
    
    def _validate_analysis_quality(self, analysis: Dict) -> float:
        """Validate overall analysis quality and completeness"""
        
        quality_factors = []
        
        # Check completeness of key components
        if analysis.get("foods_detected"):
            quality_factors.append(0.25)
        if analysis.get("balance_score", {}).get("overall_score"):
            quality_factors.append(0.25)
        if analysis.get("recommendations"):
            quality_factors.append(0.25)
        if analysis.get("glycemic_profile"):
            quality_factors.append(0.25)
        
        # Check data richness
        num_foods = len(analysis.get("foods_detected", []))
        num_recommendations = len(analysis.get("recommendations", []))
        
        richness_bonus = min(0.2, (num_foods * 0.05) + (num_recommendations * 0.02))
        
        quality_score = sum(quality_factors) + richness_bonus
        return round(min(1.0, quality_score), 3)
    
    def _generate_meal_summary(self, foods: List[Dict], balance_score: Dict) -> Dict[str, Any]:
        """Generate high-level meal summary"""
        
        if not foods:
            return {"summary": "No foods detected", "category": "unknown"}
        
        # Categorize meal type
        categories = [food.get("category", "unknown") for food in foods]
        cuisines = [food.get("cuisine", "universal") for food in foods]
        
        predominant_category = max(set(categories), key=categories.count) if categories else "mixed"
        predominant_cuisine = max(set(cuisines), key=cuisines.count) if cuisines else "universal"
        
        # Determine meal quality
        overall_score = balance_score.get("overall_score", 50)
        if overall_score >= 80:
            quality = "excellent"
        elif overall_score >= 65:
            quality = "good"
        elif overall_score >= 50:
            quality = "fair"
        else:
            quality = "needs_improvement"
        
        return {
            "summary": f"{quality.title()} {predominant_cuisine} meal with {len(foods)} items",
            "category": predominant_category,
            "cuisine": predominant_cuisine,
            "quality": quality,
            "item_count": len(foods)
        }
    
    def _extract_key_insights(self, glycemic_profile: Dict, balance_score: Dict, recommendations: List[Dict]) -> List[str]:
        """Extract key actionable insights from analysis"""
        
        insights = []
        
        # Glycemic insights
        glycemic_load = glycemic_profile.get("glycemic_load", 0)
        if glycemic_load > 20:
            insights.append("High glycemic load - consider reducing refined carbs")
        elif glycemic_load < 10:
            insights.append("Low glycemic impact - excellent for glucose control")
        
        # Balance insights
        overall_score = balance_score.get("overall_score", 50)
        if overall_score >= 80:
            insights.append("Well-balanced meal supporting A1C goals")
        elif overall_score < 60:
            insights.append("Significant room for A1C-friendly improvements")
        
        # Recommendation insights
        if recommendations:
            high_impact_recs = [rec for rec in recommendations if "30%" in rec.get("impact", "")]
            if high_impact_recs:
                insights.append("High-impact improvements available with small changes")
        
        return insights[:3]  # Limit to top 3 insights
    
    def _generate_progress_metrics(self, balance_score: Dict) -> Dict[str, Any]:
        """Generate progress tracking metrics"""
        
        current_score = balance_score.get("overall_score", 50)
        
        # Calculate progress toward A1C goals
        a1c_progress = {
            "current_level": "needs_improvement" if current_score < 60 else "good" if current_score < 80 else "excellent",
            "target_score": 80,
            "improvement_needed": max(0, 80 - current_score),
            "estimated_weeks_to_target": max(2, (80 - current_score) // 5)
        }
        
        return {
            "a1c_optimization": a1c_progress,
            "tracking_suggestions": [
                "Weekly meal photo analysis",
                "Post-meal glucose monitoring",
                "Energy level tracking"
            ]
        }
    
    def _generate_educational_content(self, glycemic_profile: Dict, foods: List[Dict]) -> Dict[str, Any]:
        """Generate educational content based on meal analysis"""
        
        content = {
            "glycemic_education": {},
            "food_facts": [],
            "a1c_tips": []
        }
        
        # Glycemic education
        glycemic_load = glycemic_profile.get("glycemic_load", 0)
        if glycemic_load > 20:
            content["glycemic_education"] = {
                "concept": "Glycemic Load", 
                "explanation": "Your meal's glycemic load is high, which may cause glucose spikes",
                "target": "Aim for glycemic load < 15 per meal for better A1C control"
            }
        
        # Food-specific facts
        for food in foods[:2]:  # Top 2 foods
            if food.get("glycemic_index", 0) > 70:
                content["food_facts"].append(
                    f"{food['name']} has high GI - try smaller portions or pair with fiber"
                )
        
        # A1C tips
        content["a1c_tips"] = [
            "Post-meal walks can reduce glucose spikes by 20-30%",
            "Eating vegetables first can lower meal glycemic impact",
            "Consistent meal timing helps stabilize blood sugar patterns"
        ]
        
        return content
    
    def _identify_failure_phase(self, error_message: str) -> str:
        """Identify which phase of analysis failed"""
        if "vision" in error_message.lower():
            return "vision_analysis"
        elif "nutrition" in error_message.lower():
            return "nutrition_analysis" 
        elif "recommendation" in error_message.lower():
            return "recommendation_generation"
        else:
            return "orchestration"
    
    def _generate_recovery_suggestions(self, error_message: str) -> List[str]:
        """Generate suggestions for error recovery"""
        suggestions = [
            "Try uploading a clearer meal image",
            "Ensure image contains recognizable food items",
            "Check internet connection for API services"
        ]
        
        if "vision" in error_message.lower():
            suggestions.append("Consider providing text description of meal")
        elif "timeout" in error_message.lower():
            suggestions.append("Retry analysis - system may be temporarily busy")
        
        return suggestions
    
    def get_orchestrator_status(self) -> Dict[str, Any]:
        """Get comprehensive orchestrator and system status"""
        
        success_rate = (self.successful_analyses / max(self.total_analyses, 1)) * 100
        
        return {
            "orchestrator_info": {
                "agent_name": self.agent_name,
                "version": self.version,
                "workflow_version": self.workflow_version,
                "status": "operational"
            },
            "system_performance": {
                "total_analyses": self.total_analyses,
                "successful_analyses": self.successful_analyses,
                "success_rate": f"{success_rate:.1f}%",
                "average_processing_time": f"{self.average_processing_time:.2f}s",
                "target_sla": "< 3 seconds",
                "sla_compliance": self.average_processing_time < 3.0
            },
            "agent_fleet": {
                "vision_agent": self.vision_agent.get_agent_status(),
                "nutrition_agent": self.nutrition_agent.get_agent_status(),
                "recommendation_agent": self.recommendation_agent.get_agent_status()
            },
            "quality_thresholds": self.quality_thresholds,
            "capabilities": {
                "multi_agent_coordination": True,
                "error_recovery": True,
                "quality_validation": True,
                "performance_monitoring": True,
                "progressive_learning": True
            }
        }