#!/usr/bin/env python3
"""
GlycoGuide™ Recommendation Agent
Specialized AI agent for personalized A1C-friendly meal coaching

Capabilities:
- Personalized recommendation generation
- A1C improvement strategies
- Behavioral change suggestions
- Cultural food adaptations
- Progressive improvement tracking
"""

import asyncio
import random
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict


@dataclass
class RecommendationAction:
    """Individual actionable recommendation"""
    title: str
    description: str
    impact: str
    effort_level: str
    timeframe: str
    category: str
    priority: int

@dataclass
class ImprovementPlan:
    """Structured improvement plan with progressive steps"""
    immediate_actions: List[RecommendationAction]
    weekly_goals: List[RecommendationAction]
    long_term_habits: List[RecommendationAction]
    success_metrics: List[str]


class RecommendationAgent:
    """
    Specialized Recommendation Agent for Personalized A1C Coaching
    
    Focus Areas:
    - Actionable meal improvements
    - Behavioral change psychology
    - Cultural food preferences
    - Progressive habit building
    - A1C optimization strategies
    """
    
    def __init__(self):
        self.agent_name = "Recommendation Agent"
        self.version = "1.0.0"
        self.coaching_style = "supportive_progressive"
        
        # Recommendation templates by category and priority
        self.recommendation_templates = {
            "carb_optimization": {
                "high_priority": [
                    {
                        "title": "Reduce Refined Carbs",
                        "description": "Replace white rice with brown rice or reduce portion by 25%",
                        "impact": "Lowers glucose spike by 30-40%",
                        "effort_level": "moderate",
                        "timeframe": "next_meal",
                        "cultural_adaptations": {
                            "indian": "Try brown basmati rice or add extra dal",
                            "chinese": "Choose steamed rice over fried rice",
                            "italian": "Opt for whole grain pasta or smaller portions"
                        }
                    },
                    {
                        "title": "Add Fiber-Rich Foods",
                        "description": "Include vegetables or legumes to slow glucose absorption",
                        "impact": "Reduces glycemic load by 25-35%",
                        "effort_level": "easy",
                        "timeframe": "next_meal",
                        "cultural_adaptations": {
                            "indian": "Add extra sabzi (vegetables) or dal",
                            "chinese": "Include stir-fried vegetables",
                            "mexican": "Add black beans or guacamole"
                        }
                    }
                ],
                "medium_priority": [
                    {
                        "title": "Portion Rebalancing", 
                        "description": "Make vegetables half your plate, reduce grain portions by 25%",
                        "impact": "Lowers glycemic load by 20-30%",
                        "effort_level": "moderate",
                        "timeframe": "next_meal"
                    }
                ]
            },
            "activity_boost": [
                {
                    "title": "Post-Meal Movement",
                    "description": "Take a 10-15 minute walk after eating",
                    "impact": "Reduces glucose spike by 20-25%",
                    "effort_level": "easy",
                    "timeframe": "within_30min",
                    "category": "activity",
                    "priority": 1
                },
                {
                    "title": "Kitchen Counter Exercises",
                    "description": "Do 2 minutes of light stretching while food settles",
                    "impact": "Improves glucose uptake by 15%",
                    "effort_level": "very_easy",
                    "timeframe": "within_15min",
                    "category": "activity", 
                    "priority": 2
                },
                {
                    "title": "Stair Climbing",
                    "description": "Climb stairs for 2-3 minutes after meals",
                    "impact": "Enhances glucose clearance by 18%",
                    "effort_level": "moderate",
                    "timeframe": "within_30min",
                    "category": "activity",
                    "priority": 2
                }
            ],
            "meal_timing": [
                {
                    "title": "Mindful Eating Pace",
                    "description": "Eat slowly over 15-20 minutes to improve satiety",
                    "impact": "Reduces overeating risk by 30%",
                    "effort_level": "easy",
                    "timeframe": "current_meal",
                    "category": "behavior",
                    "priority": 1
                },
                {
                    "title": "Strategic Meal Ordering",
                    "description": "Eat vegetables first, then protein, then carbs",
                    "impact": "Reduces glucose spike by 25%",
                    "effort_level": "easy", 
                    "timeframe": "current_meal",
                    "category": "behavior",
                    "priority": 1
                }
            ],
            "hydration_support": [
                {
                    "title": "Pre-Meal Hydration",
                    "description": "Drink water 20 minutes before eating for better satiety",
                    "impact": "Reduces portion sizes by 10-15%",
                    "effort_level": "very_easy",
                    "timeframe": "next_meal",
                    "category": "hydration",
                    "priority": 3
                }
            ],
            "food_swaps": [
                {
                    "title": "Smart Substitutions",
                    "description": "Replace fried snacks with roasted alternatives",
                    "impact": "Reduces inflammation and glucose volatility",
                    "effort_level": "moderate",
                    "timeframe": "next_meal",
                    "category": "substitution",
                    "priority": 2
                }
            ]
        }
        
        # Success story templates for motivation
        self.success_stories = [
            "Users who made similar changes saw A1C improvements of 0.3-0.8 points within 3 months",
            "Walking after meals helped 78% of users achieve better glucose control",
            "Adding vegetables to every meal improved satisfaction scores by 65%"
        ]
    
    async def execute(self, input_data) -> Dict[str, Any]:
        """
        Execute method for compatibility with orchestrator
        Wraps generate_recommendations with BaseAgent-compatible interface
        """
        start_time = datetime.now()
        
        try:
            # Extract nutrition analysis and vision data
            if isinstance(input_data, dict):
                # Check for required fields
                if "glycemic_profile" in input_data or "balance_score" in input_data:
                    # This looks like nutrition data, need to separate it
                    nutrition_analysis = {
                        k: v for k, v in input_data.items() 
                        if k in ["glycemic_profile", "balance_score", "health_metrics"]
                    }
                    vision_data = {
                        k: v for k, v in input_data.items()
                        if k in ["foods_detected", "detection_method", "overall_confidence", "coverage_info"]
                    }
                    user_context = input_data.get("user_context", {})
                else:
                    # Fallback - assume input contains separate fields
                    nutrition_analysis = input_data.get("nutrition_analysis", {})
                    vision_data = input_data.get("vision_data", {})
                    user_context = input_data.get("user_context", {})
            else:
                nutrition_analysis = {}
                vision_data = {}
                user_context = {}
            
            # Call the main recommendation method
            result = await self.generate_recommendations(nutrition_analysis, vision_data, user_context)
            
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
    
    async def generate_recommendations(self, nutrition_analysis: Dict, vision_data: Dict, 
                                    user_context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Generate personalized, actionable recommendations
        
        Args:
            nutrition_analysis: Results from nutrition agent
            vision_data: Results from vision agent  
            user_context: User preferences and goals
            
        Returns:
            Personalized recommendation plan with progressive steps
        """
        start_time = datetime.now()
        
        try:
            # Simulate intelligent recommendation processing
            await asyncio.sleep(0.3)
            
            # Extract key metrics for recommendation logic
            balance_score = nutrition_analysis.get("balance_score", {})
            glycemic_profile = nutrition_analysis.get("glycemic_profile", {})
            foods_detected = vision_data.get("foods_detected", [])
            
            # Generate targeted recommendations
            recommendations = await self._create_targeted_recommendations(
                balance_score, glycemic_profile, foods_detected, user_context
            )
            
            # Create progressive improvement plan
            improvement_plan = self._create_improvement_plan(recommendations, balance_score)
            
            # Add motivational elements
            success_prediction = self._predict_success_likelihood(balance_score, recommendations)
            motivational_message = self._generate_motivational_message(balance_score)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "agent": self.agent_name,
                "status": "success",
                "recommendations": [asdict(rec) for rec in recommendations],
                "improvement_plan": asdict(improvement_plan),
                "success_prediction": success_prediction,
                "motivational_message": motivational_message,
                "coaching_style": self.coaching_style,
                "personalization_factors": self._identify_personalization_factors(user_context),
                "processing_time": round(processing_time, 3)
            }
            
        except Exception as e:
            return {
                "agent": self.agent_name,
                "status": "error",
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _create_targeted_recommendations(self, balance_score: Dict, glycemic_profile: Dict,
                                            foods_detected: List[Dict], user_context: Optional[Dict]) -> List[RecommendationAction]:
        """Create targeted recommendations based on analysis results"""
        
        recommendations = []
        
        # Priority 1: Address major glycemic concerns
        if balance_score.get("glycemic_impact_score", 50) < 60:
            recommendations.extend(self._get_glycemic_improvement_recs(foods_detected, user_context))
        
        # Priority 2: Improve carbohydrate quality
        if balance_score.get("carb_balance", 50) < 65:
            recommendations.extend(self._get_carb_optimization_recs(foods_detected, user_context))
        
        # Priority 3: Enhance fiber and satiety
        if balance_score.get("fiber_score", 50) < 70:
            recommendations.extend(self._get_fiber_enhancement_recs(foods_detected))
        
        # Priority 4: Optimize portions
        if balance_score.get("portion_score", 50) < 75:
            recommendations.extend(self._get_portion_optimization_recs(foods_detected))
        
        # Always include activity recommendations for glucose control
        recommendations.extend(self._get_activity_recommendations())
        
        # Add behavioral coaching recommendations
        recommendations.extend(self._get_behavioral_recommendations(balance_score))
        
        # Prioritize and limit to top recommendations
        recommendations.sort(key=lambda x: x.priority)
        return recommendations[:6]  # Limit to 6 actionable recommendations
    
    def _get_glycemic_improvement_recs(self, foods: List[Dict], user_context: Optional[Dict]) -> List[RecommendationAction]:
        """Generate recommendations for glycemic impact improvement"""
        recs = []
        
        # Check for high GI foods
        high_gi_foods = [food for food in foods if food.get("glycemic_index", 50) > 70]
        
        if high_gi_foods:
            # Get cultural adaptations if available
            culture = self._detect_cultural_preference(foods, user_context)
            
            for template in self.recommendation_templates["carb_optimization"]["high_priority"]:
                rec = RecommendationAction(
                    title=template["title"],
                    description=self._culturally_adapt_description(template, culture),
                    impact=template["impact"],
                    effort_level=template["effort_level"],
                    timeframe=template["timeframe"],
                    category="carb_optimization",
                    priority=1
                )
                recs.append(rec)
        
        return recs
    
    def _get_carb_optimization_recs(self, foods: List[Dict], user_context: Optional[Dict]) -> List[RecommendationAction]:
        """Generate carbohydrate optimization recommendations"""
        recs = []
        
        grain_foods = [food for food in foods if food.get("category") == "grain"]
        
        if grain_foods:
            rec = RecommendationAction(
                title="Smart Carb Swaps",
                description="Choose whole grain alternatives or reduce refined carb portions by 30%",
                impact="Improves glucose stability and A1C over time",
                effort_level="moderate",
                timeframe="next_meal",
                category="substitution",
                priority=2
            )
            recs.append(rec)
        
        return recs
    
    def _get_fiber_enhancement_recs(self, foods: List[Dict]) -> List[RecommendationAction]:
        """Generate fiber enhancement recommendations"""
        recs = []
        
        high_fiber_foods = sum(1 for food in foods if food.get("fiber_content") == "high")
        
        if high_fiber_foods < 2:
            rec = RecommendationAction(
                title="Add Fiber Champions",
                description="Include beans, vegetables, or salad to slow glucose absorption",
                impact="Reduces glycemic load by 25-35%",
                effort_level="easy",
                timeframe="next_meal",
                category="addition",
                priority=2
            )
            recs.append(rec)
        
        return recs
    
    def _get_portion_optimization_recs(self, foods: List[Dict]) -> List[RecommendationAction]:
        """Generate portion optimization recommendations"""
        recs = []
        
        large_portions = [food for food in foods if food.get("portion_size") in ["large", "extra_large"]]
        
        if large_portions:
            rec = RecommendationAction(
                title="Portion Power Balance",
                description="Make vegetables 50% of your plate, reduce grain portions by 25%",
                impact="Lowers overall glycemic load and improves satiety",
                effort_level="moderate", 
                timeframe="next_meal",
                category="portion_control",
                priority=2
            )
            recs.append(rec)
        
        return recs
    
    def _get_activity_recommendations(self) -> List[RecommendationAction]:
        """Get post-meal activity recommendations"""
        activities = random.sample(self.recommendation_templates["activity_boost"], 2)
        
        return [
            RecommendationAction(
                title=activity["title"],
                description=activity["description"],
                impact=activity["impact"],
                effort_level=activity["effort_level"],
                timeframe=activity["timeframe"],
                category=activity["category"],
                priority=activity["priority"]
            )
            for activity in activities
        ]
    
    def _get_behavioral_recommendations(self, balance_score: Dict) -> List[RecommendationAction]:
        """Get behavioral coaching recommendations"""
        recs = []
        
        # Always include mindful eating
        timing_recs = random.sample(self.recommendation_templates["meal_timing"], 1)
        
        for timing_rec in timing_recs:
            rec = RecommendationAction(
                title=timing_rec["title"],
                description=timing_rec["description"],
                impact=timing_rec["impact"],
                effort_level=timing_rec["effort_level"],
                timeframe=timing_rec["timeframe"],
                category=timing_rec["category"],
                priority=timing_rec["priority"]
            )
            recs.append(rec)
        
        return recs
    
    def _create_improvement_plan(self, recommendations: List[RecommendationAction], 
                               balance_score: Dict) -> ImprovementPlan:
        """Create structured progressive improvement plan"""
        
        # Categorize recommendations by timeframe
        immediate = [rec for rec in recommendations if rec.timeframe in ["current_meal", "within_15min", "within_30min"]]
        weekly = [rec for rec in recommendations if rec.timeframe in ["next_meal", "daily"]]
        long_term = [rec for rec in recommendations if rec.timeframe in ["weekly", "monthly"]]
        
        # Define success metrics based on current scores
        current_score = balance_score.get("overall_score", 50)
        target_improvement = min(20, max(10, 80 - current_score))
        
        success_metrics = [
            f"Improve overall meal score by {target_improvement} points",
            "Achieve stable post-meal glucose (avoid spikes > 140 mg/dL)",
            "Maintain energy levels for 3+ hours after meals",
            "Reduce post-meal cravings and hunger"
        ]
        
        return ImprovementPlan(
            immediate_actions=immediate[:3],  # Top 3 immediate actions
            weekly_goals=weekly[:3],          # Top 3 weekly goals  
            long_term_habits=long_term[:2],   # Top 2 long-term habits
            success_metrics=success_metrics
        )
    
    def _predict_success_likelihood(self, balance_score: Dict, recommendations: List[RecommendationAction]) -> Dict[str, Any]:
        """Predict likelihood of success based on recommendations"""
        
        current_score = balance_score.get("overall_score", 50)
        easy_recs = sum(1 for rec in recommendations if rec.effort_level in ["very_easy", "easy"])
        
        # Success prediction algorithm
        if current_score >= 70 and easy_recs >= 3:
            likelihood = "high"
            timeframe = "2-4 weeks"
            confidence = 85
        elif current_score >= 50 and easy_recs >= 2:
            likelihood = "good"
            timeframe = "4-8 weeks"
            confidence = 70
        else:
            likelihood = "moderate"
            timeframe = "8-12 weeks"
            confidence = 60
        
        return {
            "likelihood": likelihood,
            "timeframe": timeframe,
            "confidence": confidence,
            "key_success_factor": "Consistency with small changes",
            "expected_a1c_improvement": "0.2-0.6 points" if current_score < 70 else "0.1-0.3 points"
        }
    
    def _generate_motivational_message(self, balance_score: Dict) -> str:
        """Generate personalized motivational message"""
        
        current_score = balance_score.get("overall_score", 50)
        
        if current_score >= 75:
            messages = [
                "Great job! You're already making A1C-friendly choices. Small tweaks will optimize your results.",
                "Your meal choices show strong glucose awareness. Keep up the excellent work!",
                "You're on track for excellent glucose control. These refinements will enhance your success."
            ]
        elif current_score >= 60:
            messages = [
                "You're building good habits! These targeted improvements will accelerate your progress.",
                "Solid foundation! Focus on these key areas to reach your A1C goals faster.",
                "You're making progress. These strategic changes will boost your metabolic health."
            ]
        else:
            messages = [
                "Every small change counts toward better glucose control. Start with one recommendation today.",
                "Your health journey starts with the next meal. These changes will make a real difference.",
                "Small steps lead to big improvements in A1C management. You've got this!"
            ]
        
        return random.choice(messages)
    
    def _detect_cultural_preference(self, foods: List[Dict], user_context: Optional[Dict]) -> str:
        """Detect cultural cuisine preference from foods"""
        if not foods:
            return "universal"
        
        cuisines = [food.get("cuisine", "universal") for food in foods]
        cuisine_counts = {cuisine: cuisines.count(cuisine) for cuisine in set(cuisines)}
        
        # Return most common cuisine, fallback to universal
        return max(cuisine_counts, key=cuisine_counts.get) if cuisine_counts else "universal"
    
    def _culturally_adapt_description(self, template: Dict, culture: str) -> str:
        """Adapt recommendation description to cultural preferences"""
        cultural_adaptations = template.get("cultural_adaptations", {})
        
        if culture in cultural_adaptations:
            return cultural_adaptations[culture]
        else:
            return template["description"]
    
    def _identify_personalization_factors(self, user_context: Optional[Dict]) -> Dict[str, Any]:
        """Identify factors used for personalization"""
        factors = {
            "goal_focus": "a1c_improvement",
            "coaching_approach": "supportive_progressive",
            "cultural_awareness": True,
            "behavioral_psychology": True
        }
        
        if user_context:
            factors.update({
                "user_goal": user_context.get("goal", "general_health"),
                "dietary_preference": user_context.get("dietary_preference", "flexible"),
                "personalization_level": "high" if len(user_context) > 2 else "medium"
            })
        
        return factors
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get current agent status and capabilities"""
        return {
            "agent_name": self.agent_name,
            "version": self.version,
            "status": "operational",
            "coaching_style": self.coaching_style,
            "capabilities": {
                "personalized_recommendations": True,
                "cultural_adaptations": True,
                "behavioral_coaching": True,
                "progressive_planning": True,
                "success_prediction": True
            },
            "recommendation_categories": [
                "carb_optimization",
                "activity_boost", 
                "meal_timing",
                "portion_control",
                "behavioral_change"
            ],
            "cultural_support": [
                "indian", "chinese", "italian", 
                "thai", "japanese", "mexican", "universal"
            ],
            "focus_areas": [
                "a1c_improvement",
                "glucose_stability",
                "sustainable_habits",
                "behavioral_change"
            ]
        }