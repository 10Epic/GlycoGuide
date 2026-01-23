#!/usr/bin/env python3
"""
GlycoGuide™ Nutrition Agent
Specialized AI agent for glycemic impact analysis and A1C-friendly scoring

Capabilities:
- Glycemic load calculation
- Insulin impact modeling
- Macronutrient balance analysis
- A1C-friendly scoring (0-100 scale)
- Health risk assessment
"""

import asyncio
import math
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict


@dataclass
class GlycemicProfile:
    """Comprehensive glycemic impact analysis"""
    glycemic_load: float
    insulin_impact: str
    glucose_stability: str
    carb_quality: str
    post_meal_prediction: str

@dataclass
class BalanceScore:
    """A1C-friendly balance scoring system"""
    overall_score: int
    carb_balance: int
    protein_balance: int
    fiber_score: int
    portion_score: int
    glycemic_impact_score: int

@dataclass
class HealthMetrics:
    """Advanced health impact metrics"""
    a1c_impact: str
    glucose_spike_risk: str
    insulin_demand: str
    satiety_index: float
    inflammation_risk: str


class NutritionAgent:
    """
    Specialized Nutrition Agent for Glycemic Impact Analysis
    
    Focus Areas:
    - A1C management optimization
    - Glucose stability prediction
    - Insulin response modeling
    - Metabolic health scoring
    - Personalized nutritional insights
    """
    
    def __init__(self):
        self.agent_name = "Nutrition Agent"
        self.version = "1.0.0"
        self.scoring_algorithm = "A1C-Optimized v2.1"
        
        # Glycemic index categories and weights
        self.gi_categories = {
            "low": {"range": (0, 55), "weight": 1.0, "a1c_friendly": True},
            "medium": {"range": (56, 69), "weight": 0.7, "a1c_friendly": True},
            "high": {"range": (70, 100), "weight": 0.3, "a1c_friendly": False}
        }
        
        # Fiber content impact multipliers
        self.fiber_multipliers = {
            "high": 0.6,    # Reduces glycemic impact by 40%
            "medium": 0.8,  # Reduces glycemic impact by 20%
            "low": 1.0,     # No reduction
            "none": 1.1     # Slight increase
        }
        
        # Portion size modifiers
        self.portion_modifiers = {
            "small": 0.7,
            "medium": 1.0,
            "large": 1.4,
            "extra_large": 1.8
        }
        
        # Food category nutritional profiles
        self.category_profiles = {
            "grain": {"protein": 0.1, "carb": 0.8, "fiber_factor": 1.2},
            "protein": {"protein": 0.9, "carb": 0.0, "fiber_factor": 0.0},
            "vegetable": {"protein": 0.2, "carb": 0.3, "fiber_factor": 2.0},
            "legume": {"protein": 0.4, "carb": 0.5, "fiber_factor": 1.8},
            "fruit": {"protein": 0.1, "carb": 0.7, "fiber_factor": 1.4},
            "dairy": {"protein": 0.4, "carb": 0.3, "fiber_factor": 0.1},
            "fried": {"protein": 0.3, "carb": 0.4, "fiber_factor": 0.5},
            "mixed": {"protein": 0.3, "carb": 0.5, "fiber_factor": 0.8}
        }
    
    async def execute(self, input_data) -> Dict[str, Any]:
        """
        Execute method for compatibility with orchestrator
        Wraps analyze_nutrition with BaseAgent-compatible interface
        """
        start_time = datetime.now()
        
        try:
            # Handle both foods list and dict inputs
            if isinstance(input_data, list):
                foods_detected = input_data
                user_context = {}
            else:
                foods_detected = input_data.get("foods_detected", [])
                user_context = input_data.get("user_context", {})
            
            # Call the main analysis method
            result = await self.analyze_nutrition(foods_detected, user_context)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "agent": self.agent_name,
                "status": "success", 
                "execution_time": round(execution_time, 3),
                "result": result
            }
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return {
                "agent": self.agent_name,
                "status": "error",
                "execution_time": round(execution_time, 3),
                "error": str(e)
            }
    
    async def analyze_nutrition(self, foods_detected: List[Dict], user_context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Comprehensive nutritional and glycemic analysis
        
        Args:
            foods_detected: List of detected foods with nutritional data
            user_context: Optional user preferences and health goals
            
        Returns:
            Complete nutritional analysis with A1C-friendly scoring
        """
        start_time = datetime.now()
        
        try:
            # Simulate complex nutritional calculations
            await asyncio.sleep(0.4)
            
            # Core analysis components
            glycemic_profile = await self._analyze_glycemic_impact(foods_detected)
            balance_score = await self._calculate_balance_score(foods_detected)
            health_metrics = await self._assess_health_impact(foods_detected, balance_score)
            meal_composition = self._analyze_meal_composition(foods_detected)
            
            # Personalization based on user context
            personalized_insights = self._personalize_analysis(
                glycemic_profile, balance_score, user_context
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "agent": self.agent_name,
                "status": "success",
                "glycemic_profile": asdict(glycemic_profile),
                "balance_score": asdict(balance_score),
                "health_metrics": asdict(health_metrics),
                "meal_composition": meal_composition,
                "personalized_insights": personalized_insights,
                "analysis_confidence": "high",
                "processing_time": round(processing_time, 3),
                "algorithm_version": self.scoring_algorithm
            }
            
        except Exception as e:
            return {
                "agent": self.agent_name,
                "status": "error",
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _analyze_glycemic_impact(self, foods: List[Dict]) -> GlycemicProfile:
        """Calculate comprehensive glycemic impact profile"""
        
        total_glycemic_load = 0
        weighted_gi_sum = 0
        total_carb_weight = 0
        
        for food in foods:
            gi = food.get("glycemic_index", 50)
            portion_modifier = self.portion_modifiers.get(food.get("portion_size", "medium"), 1.0)
            fiber_modifier = self.fiber_multipliers.get(food.get("fiber_content", "low"), 1.0)
            
            # Estimate carb content based on category
            category = food.get("category", "mixed")
            carb_percentage = self.category_profiles.get(category, {}).get("carb", 0.5)
            
            # Calculate glycemic load (simplified formula)
            estimated_carbs = 30 * carb_percentage * portion_modifier  # Base 30g carbs
            glycemic_load = (gi * estimated_carbs * fiber_modifier) / 100
            
            total_glycemic_load += glycemic_load
            weighted_gi_sum += gi * portion_modifier
            total_carb_weight += portion_modifier
        
        # Calculate average weighted GI
        avg_glycemic_index = weighted_gi_sum / max(total_carb_weight, 1)
        
        # Determine impact categories
        insulin_impact = self._calculate_insulin_impact(total_glycemic_load, avg_glycemic_index)
        glucose_stability = self._predict_glucose_stability(foods, total_glycemic_load)
        carb_quality = self._assess_carb_quality(foods)
        post_meal_prediction = self._predict_post_meal_response(total_glycemic_load, foods)
        
        return GlycemicProfile(
            glycemic_load=round(total_glycemic_load, 2),
            insulin_impact=insulin_impact,
            glucose_stability=glucose_stability,
            carb_quality=carb_quality,
            post_meal_prediction=post_meal_prediction
        )
    
    async def _calculate_balance_score(self, foods: List[Dict]) -> BalanceScore:
        """Calculate A1C-friendly balance score (0-100 scale)"""
        
        # Component scores
        carb_score = self._score_carbohydrate_balance(foods)
        protein_score = self._score_protein_adequacy(foods)
        fiber_score = self._score_fiber_content(foods)
        portion_score = self._score_portion_sizes(foods)
        glycemic_score = self._score_glycemic_friendliness(foods)
        
        # Weighted overall score (A1C optimization focus)
        overall_score = (
            carb_score * 0.25 +      # 25% weight
            protein_score * 0.15 +    # 15% weight
            fiber_score * 0.20 +      # 20% weight
            portion_score * 0.15 +    # 15% weight
            glycemic_score * 0.25     # 25% weight (highest for A1C)
        )
        
        return BalanceScore(
            overall_score=int(overall_score),
            carb_balance=carb_score,
            protein_balance=protein_score,
            fiber_score=fiber_score,
            portion_score=portion_score,
            glycemic_impact_score=glycemic_score
        )
    
    async def _assess_health_impact(self, foods: List[Dict], balance_score: BalanceScore) -> HealthMetrics:
        """Assess comprehensive health impact metrics"""
        
        # A1C impact assessment
        a1c_impact = self._predict_a1c_impact(balance_score.overall_score)
        
        # Glucose spike risk
        glucose_spike_risk = self._assess_glucose_spike_risk(foods)
        
        # Insulin demand calculation
        insulin_demand = self._calculate_insulin_demand(foods)
        
        # Satiety index prediction
        satiety_index = self._predict_satiety(foods)
        
        # Inflammation risk assessment
        inflammation_risk = self._assess_inflammation_risk(foods)
        
        return HealthMetrics(
            a1c_impact=a1c_impact,
            glucose_spike_risk=glucose_spike_risk,
            insulin_demand=insulin_demand,
            satiety_index=satiety_index,
            inflammation_risk=inflammation_risk
        )
    
    def _calculate_insulin_impact(self, glycemic_load: float, avg_gi: float) -> str:
        """Calculate insulin response impact"""
        if glycemic_load < 10:
            return "minimal"
        elif glycemic_load < 20:
            return "moderate"
        else:
            return "significant"
    
    def _predict_glucose_stability(self, foods: List[Dict], glycemic_load: float) -> str:
        """Predict post-meal glucose stability"""
        fiber_foods = sum(1 for food in foods if food.get("fiber_content") in ["high", "medium"])
        protein_foods = sum(1 for food in foods if food.get("category") == "protein")
        
        stability_score = (fiber_foods * 2 + protein_foods) - (glycemic_load / 10)
        
        if stability_score >= 3:
            return "stable"
        elif stability_score >= 1:
            return "moderate"
        else:
            return "unstable"
    
    def _assess_carb_quality(self, foods: List[Dict]) -> str:
        """Assess overall carbohydrate quality"""
        carb_foods = [food for food in foods if food.get("category") in ["grain", "fruit", "mixed"]]
        
        if not carb_foods:
            return "excellent"
        
        high_fiber_carbs = sum(1 for food in carb_foods if food.get("fiber_content") in ["high", "medium"])
        quality_ratio = high_fiber_carbs / len(carb_foods)
        
        if quality_ratio >= 0.7:
            return "excellent"
        elif quality_ratio >= 0.4:
            return "good"
        else:
            return "needs_improvement"
    
    def _predict_post_meal_response(self, glycemic_load: float, foods: List[Dict]) -> str:
        """Predict expected post-meal metabolic response"""
        if glycemic_load < 15:
            return "gentle_rise_stable_decline"
        elif glycemic_load < 25:
            return "moderate_rise_gradual_decline"
        else:
            return "sharp_spike_rapid_crash"
    
    def _score_carbohydrate_balance(self, foods: List[Dict]) -> int:
        """Score carbohydrate balance and quality (0-100)"""
        carb_foods = [food for food in foods if food.get("category") in ["grain", "fruit"]]
        
        if not carb_foods:
            return 85  # No refined carbs is good
        
        low_gi_carbs = sum(1 for food in carb_foods if food.get("glycemic_index", 50) < 55)
        high_fiber_carbs = sum(1 for food in carb_foods if food.get("fiber_content") in ["high", "medium"])
        
        quality_score = ((low_gi_carbs + high_fiber_carbs) / (len(carb_foods) * 2)) * 100
        return max(20, min(100, int(quality_score)))
    
    def _score_protein_adequacy(self, foods: List[Dict]) -> int:
        """Score protein adequacy for satiety and glucose control"""
        protein_foods = [food for food in foods if food.get("category") == "protein"]
        
        if not protein_foods:
            return 40  # Need some protein
        
        total_protein_portions = sum(
            self.portion_modifiers.get(food.get("portion_size", "medium"), 1.0)
            for food in protein_foods
        )
        
        # Optimal protein is 0.8-1.2 portions per meal
        if 0.8 <= total_protein_portions <= 1.2:
            return 95
        elif 0.5 <= total_protein_portions <= 1.5:
            return 80
        else:
            return 60
    
    def _score_fiber_content(self, foods: List[Dict]) -> int:
        """Score fiber adequacy for glucose control and satiety"""
        high_fiber_foods = sum(1 for food in foods if food.get("fiber_content") == "high")
        medium_fiber_foods = sum(1 for food in foods if food.get("fiber_content") == "medium")
        
        fiber_score = (high_fiber_foods * 30 + medium_fiber_foods * 15)
        return max(20, min(100, fiber_score))
    
    def _score_portion_sizes(self, foods: List[Dict]) -> int:
        """Score portion size appropriateness"""
        large_portions = sum(1 for food in foods if food.get("portion_size") in ["large", "extra_large"])
        total_foods = len(foods)
        
        if total_foods == 0:
            return 50
        
        large_portion_ratio = large_portions / total_foods
        
        # Penalty for too many large portions
        if large_portion_ratio <= 0.3:
            return 90
        elif large_portion_ratio <= 0.5:
            return 70
        else:
            return 40
    
    def _score_glycemic_friendliness(self, foods: List[Dict]) -> int:
        """Score overall glycemic friendliness for A1C management"""
        total_score = 0
        total_weight = 0
        
        for food in foods:
            gi = food.get("glycemic_index", 50)
            portion_modifier = self.portion_modifiers.get(food.get("portion_size", "medium"), 1.0)
            fiber_modifier = self.fiber_multipliers.get(food.get("fiber_content", "low"), 1.0)
            
            # Calculate food-specific glycemic friendliness
            base_score = max(0, 100 - gi)  # Higher GI = lower score
            fiber_bonus = (1.0 - fiber_modifier) * 50  # High fiber = bonus points
            portion_adjustment = (2.0 - portion_modifier) * 20  # Small portions = bonus
            
            food_score = base_score + fiber_bonus + portion_adjustment
            total_score += food_score * portion_modifier
            total_weight += portion_modifier
        
        return max(10, min(100, int(total_score / max(total_weight, 1))))
    
    def _predict_a1c_impact(self, overall_score: int) -> str:
        """Predict impact on A1C levels"""
        if overall_score >= 80:
            return "positive"  # Helps lower A1C
        elif overall_score >= 60:
            return "neutral"   # Maintains current A1C
        else:
            return "negative"  # May raise A1C over time
    
    def _assess_glucose_spike_risk(self, foods: List[Dict]) -> str:
        """Assess risk of post-meal glucose spikes"""
        high_gi_foods = sum(1 for food in foods if food.get("glycemic_index", 50) > 70)
        large_portions = sum(1 for food in foods if food.get("portion_size") in ["large", "extra_large"])
        
        risk_factors = high_gi_foods + large_portions
        
        if risk_factors == 0:
            return "low"
        elif risk_factors <= 2:
            return "moderate"
        else:
            return "high"
    
    def _calculate_insulin_demand(self, foods: List[Dict]) -> str:
        """Calculate expected insulin demand"""
        carb_load = sum(
            self.portion_modifiers.get(food.get("portion_size", "medium"), 1.0)
            for food in foods if food.get("category") in ["grain", "fruit", "mixed"]
        )
        
        if carb_load <= 1.5:
            return "low"
        elif carb_load <= 3.0:
            return "moderate"
        else:
            return "high"
    
    def _predict_satiety(self, foods: List[Dict]) -> float:
        """Predict meal satiety index"""
        protein_content = sum(
            self.portion_modifiers.get(food.get("portion_size", "medium"), 1.0)
            for food in foods if food.get("category") == "protein"
        )
        
        fiber_content = sum(
            self.portion_modifiers.get(food.get("portion_size", "medium"), 1.0)
            for food in foods if food.get("fiber_content") in ["high", "medium"]
        )
        
        satiety_score = (protein_content * 30 + fiber_content * 20) / len(foods) if foods else 0
        return round(min(100, max(20, satiety_score)), 1)
    
    def _assess_inflammation_risk(self, foods: List[Dict]) -> str:
        """Assess inflammatory potential of the meal"""
        fried_foods = sum(1 for food in foods if food.get("category") == "fried")
        processed_foods = sum(1 for food in foods if food.get("glycemic_index", 50) > 80)
        
        inflammation_factors = fried_foods + processed_foods
        
        if inflammation_factors == 0:
            return "low"
        elif inflammation_factors <= 1:
            return "moderate"
        else:
            return "high"
    
    def _analyze_meal_composition(self, foods: List[Dict]) -> Dict[str, Any]:
        """Analyze overall meal composition"""
        categories = {}
        for food in foods:
            category = food.get("category", "unknown")
            categories[category] = categories.get(category, 0) + 1
        
        return {
            "food_categories": categories,
            "total_items": len(foods),
            "diversity_score": len(categories),
            "predominant_category": max(categories, key=categories.get) if categories else "none"
        }
    
    def _personalize_analysis(self, glycemic_profile: GlycemicProfile, 
                            balance_score: BalanceScore, user_context: Optional[Dict]) -> Dict[str, Any]:
        """Personalize analysis based on user context"""
        insights = {
            "primary_focus": "a1c_management",
            "key_strength": self._identify_key_strength(balance_score),
            "improvement_priority": self._identify_improvement_priority(balance_score),
            "glucose_pattern_prediction": glycemic_profile.post_meal_prediction
        }
        
        if user_context:
            goal = user_context.get("goal", "a1c_improvement")
            if goal == "weight_management":
                insights["weight_focus"] = "Focus on portion control and satiety"
            elif goal == "diabetes_prevention":
                insights["prevention_focus"] = "Emphasize glucose stability"
        
        return insights
    
    def _identify_key_strength(self, balance_score: BalanceScore) -> str:
        """Identify the strongest aspect of the meal"""
        scores = {
            "fiber_content": balance_score.fiber_score,
            "protein_balance": balance_score.protein_balance,
            "carb_quality": balance_score.carb_balance,
            "portion_control": balance_score.portion_score,
            "glycemic_impact": balance_score.glycemic_impact_score
        }
        return max(scores, key=scores.get)
    
    def _identify_improvement_priority(self, balance_score: BalanceScore) -> str:
        """Identify the area most needing improvement"""
        scores = {
            "fiber_content": balance_score.fiber_score,
            "protein_balance": balance_score.protein_balance,
            "carb_quality": balance_score.carb_balance,
            "portion_control": balance_score.portion_score,
            "glycemic_impact": balance_score.glycemic_impact_score
        }
        return min(scores, key=scores.get)
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get current agent status and capabilities"""
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "status": "operational",
            "algorithm": self.scoring_algorithm,
            "capabilities": {
                "glycemic_analysis": True,
                "a1c_optimization": True,
                "balance_scoring": True,
                "health_risk_assessment": True,
                "personalization": True
            },
            "scoring_range": "0-100 (A1C-optimized)",
            "focus_areas": [
                "glucose_stability",
                "insulin_response",
                "a1c_management",
                "metabolic_health"
            ]
        }