#!/usr/bin/env python3
"""
Multi-LLM Configuration for Enhanced GlycoGuide™ System
Supports different LLMs optimized for specific agent tasks
"""

import os
from typing import Dict, Any, Optional
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables - try .env.local first, then .env
env_path = Path(__file__).parent.parent / '.env.local'
if env_path.exists():
    load_dotenv(env_path)
else:
    load_dotenv(Path(__file__).parent.parent / '.env')

class LLMConfig:
    """
    Strategic LLM configuration for capstone demonstration
    Each LLM chosen for specific strengths and use case optimization
    """
    
    # API Keys (use environment variables for security)
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY') 
    GOOGLE_API_KEY = os.getenv('GEMINI_API_KEY')  # Fixed: Use GEMINI_API_KEY from .env
    
    # Multi-LLM Architecture - Different models for different cognitive tasks
    AGENT_MODELS = {
        'a1c_analysis': {
            'provider': 'openai',
            'model': 'gpt-4',
            'temperature': 0.1,  # Low temperature for medical precision
            'max_tokens': 2000,
            'rationale': 'Medical analysis requires highest accuracy and clinical knowledge',
            'system_prompt': 'You are a board-certified endocrinologist specializing in diabetes management.'
        },
        
        'goal_planning': {
            'provider': 'anthropic',
            'model': 'claude-3-haiku-20240307',  # Updated to available model
            'temperature': 0.3,  # Moderate creativity for strategic planning
            'max_tokens': 1800,
            'rationale': 'Strategic planning benefits from thoughtful, nuanced reasoning',
            'system_prompt': 'You are a diabetes coach and behavioral strategist creating personalized SMART goals.'
        },
        
        'progress_tracking': {
            'provider': 'google',
            'model': 'gemini-2.5-flash',  # Updated to current available model
            'temperature': 0.2,  # Low-moderate for analytical consistency
            'max_tokens': 1500,
            'rationale': 'Pattern recognition and trend analysis for high-frequency calls',
            'system_prompt': 'You are a data analyst specializing in diabetes management progress tracking.'
        },
        
        'enhanced_nutrition': {
            'provider': 'anthropic',
            'model': 'claude-3-sonnet',
            'temperature': 0.2,  # Balanced for detailed analysis
            'max_tokens': 1600,
            'rationale': 'Detailed nutritional analysis with evidence-based recommendations',
            'system_prompt': 'You are a registered dietitian specializing in diabetes nutrition.'
        },
        
        'workflow_orchestration': {
            'provider': 'openai', 
            'model': 'gpt-4-turbo',
            'temperature': 0.2,  # Balanced for coordination decisions
            'max_tokens': 2500,
            'rationale': 'Complex workflow coordination and system thinking',
            'system_prompt': 'You are an AI orchestrator coordinating multiple specialized agents.'
        }
    }
    
    # Fallback configurations
    FALLBACK_MODEL = {
        'provider': 'openai',
        'model': 'gpt-3.5-turbo',
        'temperature': 0.3,
        'max_tokens': 1000
    }
    
    @classmethod
    def get_agent_config(cls, agent_type: str) -> Dict[str, Any]:
        """Get LLM configuration for specific agent type"""
        config = cls.AGENT_MODELS.get(agent_type, cls.FALLBACK_MODEL)
        
        # Add API key based on provider
        if config['provider'] == 'openai' and cls.OPENAI_API_KEY:
            config['api_key'] = cls.OPENAI_API_KEY
        elif config['provider'] == 'anthropic' and cls.ANTHROPIC_API_KEY:
            config['api_key'] = cls.ANTHROPIC_API_KEY
        elif config['provider'] == 'google' and cls.GOOGLE_API_KEY:
            config['api_key'] = cls.GOOGLE_API_KEY
        else:
            logging.warning(f"No API key found for {config['provider']} - using mock responses")
            config['mock_mode'] = True
            
        return config
    
    @classmethod
    def validate_setup(cls) -> Dict[str, bool]:
        """Validate LLM setup for capstone demonstration"""
        validation = {
            'openai_ready': bool(cls.OPENAI_API_KEY),
            'anthropic_ready': bool(cls.ANTHROPIC_API_KEY),
            'google_ready': bool(cls.GOOGLE_API_KEY),
            'multi_llm_capable': False
        }
        
        # Check if we have at least 2 different providers for multi-LLM demo
        providers_available = sum([
            validation['openai_ready'],
            validation['anthropic_ready'], 
            validation['google_ready']
        ])
        
        validation['multi_llm_capable'] = providers_available >= 2
        validation['demo_ready'] = providers_available >= 1  # At least one for demo
        
        return validation

    @classmethod
    def get_demo_status(cls) -> str:
        """Get human-readable demo status"""
        validation = cls.validate_setup()
        
        if validation['multi_llm_capable']:
            return "✅ Multi-LLM Architecture Ready - Full Capstone Demo Enabled"
        elif validation['demo_ready']:
            return "🟡 Single LLM Available - Basic Demo Enabled (Mock responses for others)"
        else:
            return "❌ No LLM APIs Configured - Using Mock Responses Only"