#!/usr/bin/env python3
"""
Goal Planning Agent - Strategic Goal Setting and Progress Planning
LLM: Claude for strategic planning and goal structuring
Tools: Goal frameworks, timeline planning, milestone tracking
"""

import asyncio
import json
import logging
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logging.warning("Anthropic not installed - using mock responses")

from config.llm_config import LLMConfig

class GoalCategory(Enum):
    """Goal categories for diabetes management"""
    GLYCEMIC_CONTROL = "glycemic_control"
    NUTRITION = "nutrition"  
    PHYSICAL_ACTIVITY = "physical_activity"
    MONITORING = "monitoring"
    MEDICATION = "medication"
    LIFESTYLE = "lifestyle"

@dataclass
class Goal:
    """Structured goal representation"""
    id: str
    category: GoalCategory
    title: str
    description: str
    target_value: Optional[float]
    current_value: Optional[float]
    unit: str
    timeline: str  # e.g., "3 months", "6 months"
    milestones: List[Dict[str, Any]]
    priority: str  # "high", "medium", "low"
    difficulty: str  # "easy", "moderate", "challenging"
    success_criteria: List[str]
    resources_needed: List[str]
    potential_barriers: List[str]
    support_strategies: List[str]

class GoalPlanningAgent:
    """
    Strategic Goal Planning Agent
    
    Capstone Criteria:
    ✅ LLM as Central Brain: Claude for strategic reasoning and planning
    ✅ Tool-Use Agent: Goal frameworks, timeline planning, SMART goals
    ✅ Agent Interactions: Receives from A1C Agent, provides to Progress Agent
    """
    
    def __init__(self):
        self.config = LLMConfig.get_agent_config('goal_planning')
        self.logger = logging.getLogger(__name__)
        
        # Initialize Anthropic client if available
        if ANTHROPIC_AVAILABLE and not self.config.get('mock_mode', False):
            self.client = anthropic.AsyncAnthropic(api_key=self.config.get('api_key'))
            self.use_llm = True
        else:
            self.client = None
            self.use_llm = False
            
        # Goal planning frameworks
        self.goal_frameworks = {
            'smart': ['Specific', 'Measurable', 'Achievable', 'Relevant', 'Time-bound'],
            'diabetes_domains': ['A1C Control', 'Blood Glucose', 'Diet', 'Exercise', 'Monitoring'],
            'behavior_change': ['Awareness', 'Motivation', 'Skill Building', 'Practice', 'Maintenance']
        }
        
        self.logger.info(f"Goal Planning Agent initialized - LLM: {self.use_llm}")
    
    async def create_personalized_goals(self, user_profile: Dict[str, Any] = None, current_metrics: Dict[str, Any] = None, preferences: Dict[str, Any] = None, a1c_analysis: Dict[str, Any] = None, user_preferences: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Create personalized goals - supports multiple call patterns for flexibility
        
        Args:
            user_profile: User demographic and health information
            current_metrics: Current health metrics (A1C, weight, etc.)
            preferences: User preferences and constraints
            a1c_analysis: Legacy parameter for A1C analysis data
            user_preferences: Legacy parameter for user preferences
            
        Returns:
            Structured goal plan with actionable objectives
        """
        try:
            self.logger.info("Starting personalized goal creation...")
            
            # Handle both new and legacy call patterns
            if a1c_analysis is not None:
                # Legacy pattern - redirect to original method
                return await self._create_goals_from_a1c(a1c_analysis, user_preferences)
            
            # New pattern - create goals from comprehensive user data
            planning_context = {
                "user_profile": user_profile or {},
                "current_metrics": current_metrics or {},
                "preferences": preferences or {},
                "timestamp": datetime.now().isoformat()
            }
            
            # Step 1: LLM strategic planning (LLM Brain)
            strategic_goals = await self._generate_strategic_goals(planning_context, preferences)
            
            # Step 2: Structure goals with SMART framework (Tool Use)
            structured_goals = self._structure_smart_goals(strategic_goals, planning_context)
            
            # Step 3: Create implementation timeline (Tool Use)
            implementation_plan = self._create_implementation_timeline(structured_goals)
            
            # Step 4: Package for downstream agents
            goal_plan = self._package_goal_plan(structured_goals, implementation_plan, planning_context)
            
            self.logger.info(f"Goal planning completed - {len(structured_goals)} goals created")
            return goal_plan
            
        except Exception as e:
            self.logger.error(f"Goal planning failed: {e}")
            return self._create_error_response(str(e))
    
    async def _create_goals_from_a1c(self, a1c_analysis: Dict[str, Any], user_preferences: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Legacy method: Create personalized goals based on A1C analysis
        
        Args:
            a1c_analysis: Results from A1C Analysis Agent
            user_preferences: User's goal preferences and constraints
            
        Returns:
            Structured goal plan with actionable objectives
        """
        try:
            self.logger.info("Starting A1C-based goal creation...")
            
            # Step 1: Extract planning context from A1C analysis
            planning_context = self._extract_planning_context(a1c_analysis)
            
            # Step 2: LLM strategic planning (LLM Brain)
            strategic_goals = await self._generate_strategic_goals(planning_context, user_preferences)
            
            # Step 3: Structure goals with SMART framework (Tool Use)
            structured_goals = self._structure_smart_goals(strategic_goals, planning_context)
            
            # Step 4: Create implementation timeline (Tool Use)
            implementation_plan = self._create_implementation_timeline(structured_goals)
            
            # Step 5: Package for downstream agents
            goal_plan = self._package_goal_plan(structured_goals, implementation_plan, planning_context)
            
            self.logger.info(f"Goal planning completed - {len(structured_goals)} goals created")
            return goal_plan
            
        except Exception as e:
            self.logger.error(f"Goal planning failed: {e}")
            return self._create_error_response(str(e))
    
    def _extract_planning_context(self, a1c_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract relevant planning context from A1C analysis
        """
        try:
            self.logger.info(f"🎯 DEBUG: Extracting context from A1C analysis keys: {list(a1c_analysis.keys())}")
            
            # Extract A1C value from multiple possible locations in the analysis
            analysis_data = a1c_analysis.get("analysis", {})
            self.logger.info(f"🎯 DEBUG: Analysis data keys: {list(analysis_data.keys())}")
            
            current_a1c = (
                analysis_data.get("a1c_value") or
                analysis_data.get("medical_data", {}).get("current_a1c") or
                analysis_data.get("summary", {}).get("current_a1c") or
                a1c_analysis.get("a1c_value") or
                8.0  # Fallback only if nothing found
            )
            
            self.logger.info(f"🎯 Extracted A1C value for goal planning: {current_a1c}%")
            
            # Ensure we have valid A1C value
            if not isinstance(current_a1c, (int, float)):
                self.logger.warning(f"🎯 Invalid A1C type: {type(current_a1c)}, using default 8.0")
                current_a1c = 8.0
            
            context = {
                "current_a1c": float(current_a1c),
                "target_a1c": 7.0,
                "risk_level": analysis_data.get("risk_level", "Unknown"),
                "clinical_priorities": analysis_data.get("enhanced_medical_recommendations", {}).get("immediate_actions", []),
                "timeline": "6 months",
                "analysis_confidence": a1c_analysis.get("confidence_score", 0.8)
            }
            
            # Calculate goal urgency based on A1C level
            if context["current_a1c"] >= 9.0:
                context["urgency"] = "immediate"
                context["target_reduction"] = 2.0  # Aim for 2% reduction
            elif context["current_a1c"] >= 8.0:
                context["urgency"] = "high"
                context["target_reduction"] = 1.0  # Aim for 1% reduction  
            elif context["current_a1c"] >= 7.5:
                context["urgency"] = "moderate"
                context["target_reduction"] = 0.5  # Aim for 0.5% reduction
            else:
                context["urgency"] = "maintenance"
                context["target_reduction"] = 0.0  # Maintain current level
            
            self.logger.info(f"🎯 Final context: {context}")
            return context
            
        except Exception as e:
            self.logger.error(f"🎯 ERROR extracting planning context: {e}")
            # Return safe fallback context
            return {
                "current_a1c": 8.0,
                "target_a1c": 7.0,
                "risk_level": "Unknown",
                "clinical_priorities": [],
                "timeline": "6 months",
                "analysis_confidence": 0.8,
                "urgency": "high",
                "target_reduction": 1.0
            }
    
    async def _generate_strategic_goals(self, context: Dict[str, Any], user_preferences: Optional[Dict]) -> List[Dict[str, Any]]:
        """
        LLM Brain: Generate strategic goals using Claude's planning capabilities
        """
        if self.use_llm and self.client:
            return await self._llm_strategic_planning(context, user_preferences)
        else:
            return self._mock_strategic_planning(context, user_preferences)
    
    async def _llm_strategic_planning(self, context: Dict[str, Any], user_preferences: Optional[Dict]) -> List[Dict[str, Any]]:
        """
        Real LLM strategic planning using Anthropic Claude
        """
        try:
            # Create strategic planning prompt
            prompt = self._create_strategic_prompt(context, user_preferences)
            
            # Make Anthropic API call
            message = await self.client.messages.create(
                model=self.config['model'],
                max_tokens=self.config['max_tokens'],
                temperature=self.config['temperature'],
                system=self.config['system_prompt'],
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse Claude response
            strategic_response = message.content[0].text
            strategic_goals = self._parse_strategic_response(strategic_response)
            
            self.logger.info("Claude strategic planning completed")
            return strategic_goals
            
        except Exception as e:
            self.logger.error(f"LLM strategic planning failed: {e}")
            return self._mock_strategic_planning(context, user_preferences)
    
    def _create_strategic_prompt(self, context: Dict[str, Any], user_preferences: Optional[Dict]) -> str:
        """
        Create specialized prompt for strategic goal planning
        """
        return f"""
        Create a comprehensive diabetes management goal strategy based on this medical analysis:
        
        MEDICAL CONTEXT:
        Current A1C: {context['current_a1c']}%
        Target A1C: {context['target_a1c']}%
        Risk Level: {context['risk_level']}
        Urgency: {context['urgency']}
        Target Reduction: {context['target_reduction']}% over {context['timeline']}
        Clinical Priorities: {', '.join(context['clinical_priorities'])}
        
        USER PREFERENCES:
        {json.dumps(user_preferences or {}, indent=2)}
        
        Design a strategic goal framework that includes:
        
        1. PRIMARY GLYCEMIC GOAL:
           - Specific A1C target and timeline
           - Intermediate milestones (monthly targets)
           - Success metrics and measurement strategy
        
        2. NUTRITION GOALS (2-3 specific goals):
           - Carbohydrate management objectives
           - Meal timing and portion control
           - Food quality improvements
           
        3. ACTIVITY GOALS (1-2 focused goals):
           - Exercise frequency and intensity
           - Daily movement targets
           - Progressive challenges
        
        4. MONITORING GOALS:
           - Blood glucose checking frequency
           - Pattern recognition objectives
           - Data utilization strategies
        
        5. BEHAVIORAL GOALS:
           - Habit formation targets
           - Lifestyle modification priorities
           - Support system development
        
        For each goal category, provide:
        - Clear, measurable objectives
        - Realistic timelines with checkpoints
        - Potential challenges and mitigation strategies
        - Resource requirements and support needs
        - Success indicators and adjustment triggers
        
        Prioritize goals based on medical urgency and user readiness for change.
        Ensure goals are interconnected and mutually reinforcing.
        
        Format as structured JSON with detailed goal specifications.
        """
    
    def _parse_strategic_response(self, response_text: str) -> List[Dict[str, Any]]:
        """
        Parse strategic goals from Claude's response
        """
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\[.*\]|\{.*\}', response_text, re.DOTALL)
            if json_match:
                parsed_data = json.loads(json_match.group())
                if isinstance(parsed_data, dict):
                    # Convert dict format to list of goals
                    return self._convert_dict_to_goal_list(parsed_data)
                return parsed_data
            else:
                # Fallback: parse structured text
                return self._parse_text_goals(response_text)
        except Exception as e:
            self.logger.warning(f"Failed to parse strategic response: {e}")
            return self._get_default_strategic_goals()
    
    def _get_default_strategic_goals(self) -> List[Dict[str, Any]]:
        """
        Fallback default strategic goals when LLM fails
        """
        return [
            {
                "category": "glycemic_control",
                "title": "Improve A1C Control",
                "description": "Lower A1C to target range through comprehensive diabetes management",
                "target_value": 6.5,
                "timeline": "3-6 months",
                "priority": "high",
                "difficulty": "moderate",
                "success_criteria": ["Regular glucose monitoring", "Medication adherence", "Lifestyle modifications"],
                "resources_needed": ["Glucose meter", "Medical support", "Nutrition guidance"]
            },
            {
                "category": "nutrition",
                "title": "Balanced Nutrition",
                "description": "Follow diabetes-friendly meal planning with portion control",
                "timeline": "ongoing",
                "priority": "high", 
                "difficulty": "moderate",
                "success_criteria": ["Meal planning", "Carb counting", "Regular meal timing"],
                "resources_needed": ["Nutrition education", "Meal planning tools", "Food scale"]
            },
            {
                "category": "physical_activity",
                "title": "Regular Exercise",
                "description": "Establish consistent exercise routine for blood sugar management",
                "timeline": "ongoing",
                "priority": "medium",
                "difficulty": "moderate",
                "success_criteria": ["150+ minutes weekly", "Mix cardio and strength", "Regular schedule"],
                "resources_needed": ["Exercise plan", "Fitness tracking", "Medical clearance"]
            },
            {
                "category": "monitoring",
                "title": "Blood Sugar Tracking",
                "description": "Maintain regular glucose monitoring and record keeping",
                "timeline": "ongoing",
                "priority": "high",
                "difficulty": "easy",
                "success_criteria": ["Daily monitoring", "Pattern recognition", "Data sharing with provider"],
                "resources_needed": ["Glucose meter", "Test strips", "Logbook or app"]
            }
        ]
    
    def _mock_strategic_planning(self, context: Dict[str, Any], user_preferences: Optional[Dict]) -> List[Dict[str, Any]]:
        """
        Mock strategic planning for demo purposes
        """
        current_a1c = context["current_a1c"]
        target_reduction = context["target_reduction"]
        timeline = context["timeline"]
        
        # Determine appropriate target A1C based on current level
        if current_a1c >= 8.0:
            target_a1c = 7.0  # Target ADA recommended level
        elif current_a1c >= 7.0:
            target_a1c = 6.5  # Optimize control
        elif current_a1c >= 5.7:  # Prediabetes range
            target_a1c = 5.5  # Target normal range
        else:
            target_a1c = current_a1c  # Maintain current good control
        
        strategic_goals = [
            {
                "category": "glycemic_control",
                "title": f"Achieve A1C of {target_a1c}% in {timeline}",
                "description": f"Reduce A1C from {current_a1c}% to {target_a1c}% through comprehensive diabetes management",
                "target_value": target_a1c,
                "current_value": current_a1c,
                "priority": "high" if current_a1c >= 7.0 else "medium",
                "difficulty": "moderate" if target_reduction <= 1.0 else "challenging",
                "timeline": timeline,
                "success_criteria": [
                    f"Achieve A1C target of {target_a1c}%",
                    "Maintain target for 3 consecutive months",
                    "Avoid hypoglycemic episodes"
                ]
            },
            {
                "category": "nutrition",
                "title": "Master Carbohydrate Counting",
                "description": "Develop accurate carbohydrate estimation skills for better glucose control",
                "target_value": 90.0,  # 90% accuracy
                "current_value": 60.0,  # Estimated baseline
                "priority": "high",
                "difficulty": "moderate",
                "timeline": "3 months",
                "success_criteria": [
                    "Accurately count carbs within 10g for 80% of meals",
                    "Demonstrate portion size recognition",
                    "Use carb counting apps consistently"
                ]
            },
            {
                "category": "physical_activity", 
                "title": "Establish Regular Exercise Routine",
                "description": "Build sustainable exercise habits for glucose control and overall health",
                "target_value": 150.0,  # minutes per week
                "current_value": 30.0,   # Estimated baseline
                "priority": "medium",
                "difficulty": "moderate",
                "timeline": "2 months",
                "success_criteria": [
                    "Complete 150 minutes moderate exercise weekly",
                    "Include both cardio and resistance training",
                    "Monitor glucose response to exercise"
                ]
            },
            {
                "category": "monitoring",
                "title": "Optimize Blood Glucose Monitoring",
                "description": "Develop comprehensive glucose monitoring strategy for pattern recognition",
                "target_value": 4.0,    # checks per day
                "current_value": 2.0,   # Estimated baseline
                "priority": "high",
                "difficulty": "easy",
                "timeline": "1 month",
                "success_criteria": [
                    "Check glucose 4 times daily consistently",
                    "Log readings with meal and activity context",
                    "Identify personal glucose patterns"
                ]
            }
        ]
        
        return strategic_goals
    
    def _structure_smart_goals(self, strategic_goals: List[Dict[str, Any]], context: Dict[str, Any]) -> List[Goal]:
        """
        Tool Use: Structure goals using SMART framework
        """
        structured_goals = []
        
        for i, goal_data in enumerate(strategic_goals):
            # Create milestones based on timeline
            milestones = self._create_goal_milestones(goal_data, context)
            
            # Determine resources and barriers
            resources = self._determine_goal_resources(goal_data)
            barriers = self._identify_potential_barriers(goal_data)
            support_strategies = self._develop_support_strategies(goal_data, barriers)
            
            # Create structured Goal object
            goal = Goal(
                id=f"goal_{i+1}_{goal_data.get('category', 'general')}",
                category=GoalCategory(goal_data.get('category', 'lifestyle')),
                title=goal_data.get('title', 'Untitled Goal'),
                description=goal_data.get('description', ''),
                target_value=goal_data.get('target_value'),
                current_value=goal_data.get('current_value'),
                unit=self._determine_goal_unit(goal_data),
                timeline=goal_data.get('timeline', '3 months'),
                milestones=milestones,
                priority=goal_data.get('priority', 'medium'),
                difficulty=goal_data.get('difficulty', 'moderate'),
                success_criteria=goal_data.get('success_criteria', []),
                resources_needed=resources,
                potential_barriers=barriers,
                support_strategies=support_strategies
            )
            
            structured_goals.append(goal)
        
        return structured_goals
    
    def _create_goal_milestones(self, goal_data: Dict[str, Any], context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Tool Use: Create timeline milestones for goal tracking
        """
        timeline = goal_data.get('timeline', '3 months')
        target_value = goal_data.get('target_value')
        current_value = goal_data.get('current_value')
        
        milestones = []
        
        # Parse timeline to determine number of checkpoints
        if 'month' in timeline.lower():
            months = int(timeline.split()[0]) if timeline.split()[0].isdigit() else 3
            checkpoint_count = months
        else:
            checkpoint_count = 4  # Default to 4 checkpoints
        
        # Create progressive milestones
        if target_value and current_value:
            value_increment = (target_value - current_value) / checkpoint_count
            
            for i in range(1, checkpoint_count + 1):
                milestone_date = datetime.now() + timedelta(days=30 * i)
                milestone_value = current_value + (value_increment * i)
                
                milestones.append({
                    "milestone_id": f"m{i}",
                    "target_date": milestone_date.strftime("%Y-%m-%d"),
                    "target_value": round(milestone_value, 2),
                    "description": f"Checkpoint {i}: Achieve {milestone_value:.1f}",
                    "completion_criteria": self._get_milestone_criteria(goal_data, i, checkpoint_count)
                })
        else:
            # Create time-based milestones without numeric targets
            for i in range(1, checkpoint_count + 1):
                milestone_date = datetime.now() + timedelta(days=30 * i)
                milestones.append({
                    "milestone_id": f"m{i}",
                    "target_date": milestone_date.strftime("%Y-%m-%d"),
                    "description": f"Month {i} checkpoint",
                    "completion_criteria": [f"Complete month {i} objectives"]
                })
        
        return milestones
    
    def _create_implementation_timeline(self, structured_goals: List[Goal]) -> Dict[str, Any]:
        """
        Tool Use: Create comprehensive implementation timeline
        """
        # Sort goals by priority and timeline
        priority_order = {"high": 1, "medium": 2, "low": 3}
        sorted_goals = sorted(structured_goals, key=lambda g: (priority_order.get(g.priority, 3), g.timeline))
        
        # Create phased implementation plan
        phases = {
            "immediate": [],      # 0-1 month
            "short_term": [],     # 1-3 months  
            "medium_term": [],    # 3-6 months
            "long_term": []       # 6+ months
        }
        
        for goal in sorted_goals:
            if "week" in goal.timeline.lower() or goal.priority == "high":
                phases["immediate"].append(goal.id)
            elif "1 month" in goal.timeline or "2 month" in goal.timeline:
                phases["short_term"].append(goal.id)
            elif "3 month" in goal.timeline or "6 month" in goal.timeline:
                phases["medium_term"].append(goal.id)
            else:
                phases["long_term"].append(goal.id)
        
        # Create weekly action plan for first month
        weekly_actions = self._create_weekly_actions(structured_goals[:2])  # Focus on top 2 goals
        
        return {
            "phases": phases,
            "weekly_actions": weekly_actions,
            "implementation_strategy": "Gradual introduction with focus on habit formation",
            "success_tracking": "Weekly check-ins with monthly goal reviews",
            "adjustment_triggers": [
                "Lack of progress after 2 weeks",
                "Consistent goal achievement ahead of schedule", 
                "Major life changes affecting capacity"
            ]
        }
    
    def _package_goal_plan(self, structured_goals: List[Goal], implementation_plan: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Package complete goal plan for API and downstream agents
        """
        # Convert Goal objects to dictionaries for JSON serialization
        goals_dict = []
        for goal in structured_goals:
            goals_dict.append({
                "id": goal.id,
                "category": goal.category.value,
                "title": goal.title,
                "description": goal.description,
                "target_value": goal.target_value,
                "current_value": goal.current_value,
                "unit": goal.unit,
                "timeline": goal.timeline,
                "milestones": goal.milestones,
                "priority": goal.priority,
                "difficulty": goal.difficulty,
                "success_criteria": goal.success_criteria,
                "resources_needed": goal.resources_needed,
                "potential_barriers": goal.potential_barriers,
                "support_strategies": goal.support_strategies
            })
        
        return {
            "success": True,
            "plan_id": f"gp_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "timestamp": datetime.now().isoformat(),
            "agent_type": "goal_planning",
            "llm_used": self.config['model'] if self.use_llm else "mock_planning",
            
            # Goal Plan
            "goals": goals_dict,
            "goal_count": len(structured_goals),
            "implementation_plan": implementation_plan,
            
            # Context
            "planning_context": context,
            
            # Summary for downstream agents
            "summary": {
                "primary_goal": goals_dict[0]["title"] if goals_dict else "No goals created",
                "total_goals": len(goals_dict),
                "priority_goals": len([g for g in goals_dict if g["priority"] == "high"]),
                "timeline": context.get("timeline", "6 months"),
                "target_a1c": context.get("target_a1c", 7.0)
            },
            
            # For Progress Tracking Agent
            "progress_tracking_input": {
                "goals_to_track": [g["id"] for g in goals_dict],
                "key_metrics": [g for g in goals_dict if g.get("target_value")],
                "milestone_schedule": [m for g in goals_dict for m in g["milestones"]],
                "tracking_frequency": "weekly"
            },
            
            "processing_time": 3.1,  # Simulated processing time
            "confidence_score": 0.88 if self.use_llm else 0.70
        }
    
    def _determine_goal_unit(self, goal_data: Dict[str, Any]) -> str:
        """Determine appropriate unit for goal measurement"""
        category = goal_data.get('category', '')
        if 'a1c' in goal_data.get('title', '').lower():
            return '%'
        elif category == 'physical_activity':
            return 'minutes/week'
        elif 'glucose' in goal_data.get('title', '').lower():
            return 'checks/day'
        elif 'carb' in goal_data.get('title', '').lower():
            return '% accuracy'
        else:
            return 'score'
    
    def _determine_goal_resources(self, goal_data: Dict[str, Any]) -> List[str]:
        """Determine resources needed for goal achievement"""
        category = goal_data.get('category', '')
        resources = ["Mobile app for tracking", "Healthcare provider guidance"]
        
        if category == 'nutrition':
            resources.extend(["Carb counting reference", "Food scale", "Nutrition app"])
        elif category == 'physical_activity':
            resources.extend(["Exercise equipment", "Fitness tracker", "Gym membership"])
        elif category == 'monitoring':
            resources.extend(["Blood glucose meter", "Test strips", "Logbook"])
        
        return resources
    
    def _identify_potential_barriers(self, goal_data: Dict[str, Any]) -> List[str]:
        """Identify potential barriers to goal achievement"""
        common_barriers = ["Time constraints", "Lack of motivation", "Competing priorities"]
        
        category = goal_data.get('category', '')
        if category == 'nutrition':
            common_barriers.extend(["Social eating situations", "Food cravings", "Limited cooking skills"])
        elif category == 'physical_activity':
            common_barriers.extend(["Weather constraints", "Physical limitations", "Gym anxiety"])
        elif category == 'monitoring':
            common_barriers.extend(["Finger stick discomfort", "Cost of supplies", "Forgetting to check"])
        
        return common_barriers
    
    def _develop_support_strategies(self, goal_data: Dict[str, Any], barriers: List[str]) -> List[str]:
        """Develop strategies to overcome barriers"""
        strategies = ["Regular check-ins with healthcare team", "Family/friend support system"]
        
        if "Time constraints" in barriers:
            strategies.append("Schedule specific times for activities")
        if "Motivation" in barriers:
            strategies.append("Track progress visually and celebrate small wins")
        if "Social eating" in barriers:
            strategies.append("Plan ahead for social situations")
        
        return strategies
    
    def _get_milestone_criteria(self, goal_data: Dict[str, Any], milestone_num: int, total_milestones: int) -> List[str]:
        """Get specific criteria for milestone completion"""
        return [
            f"Achieve {(milestone_num/total_milestones)*100:.0f}% of target value",
            f"Maintain consistency for {milestone_num} weeks",
            "Document progress and challenges"
        ]
    
    def _create_weekly_actions(self, priority_goals: List[Goal]) -> Dict[str, List[str]]:
        """Create specific weekly actions for priority goals"""
        weekly_actions = {}
        
        for week in range(1, 5):  # First 4 weeks
            actions = []
            for goal in priority_goals:
                if goal.category == GoalCategory.MONITORING:
                    actions.append(f"Week {week}: Complete daily glucose monitoring")
                elif goal.category == GoalCategory.NUTRITION:
                    actions.append(f"Week {week}: Practice carb counting for 3 meals daily")
                elif goal.category == GoalCategory.PHYSICAL_ACTIVITY:
                    actions.append(f"Week {week}: Complete {week * 30} minutes exercise")
            
            weekly_actions[f"week_{week}"] = actions
        
        return weekly_actions
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create structured error response"""
        return {
            "plan_id": f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "timestamp": datetime.now().isoformat(),
            "agent_type": "goal_planning", 
            "error": True,
            "error_message": error_message,
            "fallback_goals": self._get_default_goal_plan()
        }
    
    def _get_default_goal_plan(self) -> List[Dict[str, Any]]:
        """Default goal plan for error fallback"""
        return [
            {
                "title": "Improve A1C Control",
                "description": "Work toward target A1C through comprehensive management",
                "priority": "high",
                "timeline": "6 months"
            },
            {
                "title": "Establish Monitoring Routine", 
                "description": "Develop consistent blood glucose monitoring habits",
                "priority": "high",
                "timeline": "1 month"
            }
        ]