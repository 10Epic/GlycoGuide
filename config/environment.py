#!/usr/bin/env python3
"""
Environment Configuration for GlycoGuide™
Seamless deployment across Local, Staging, and Production
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

class EnvironmentConfig:
    """Environment-specific configuration management"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.environment = self.detect_environment()
        self.load_env_file()
        
    def detect_environment(self) -> str:
        """Auto-detect deployment environment"""
        # Priority order: explicit env var > file markers > defaults
        
        # 1. Explicit environment variable
        if os.getenv('GLYCOGUIDE_ENV'):
            return os.getenv('GLYCOGUIDE_ENV').lower()
            
        # 2. Platform detection
        if os.getenv('VERCEL'):
            return 'production'
        elif os.getenv('HEROKU_APP_NAME'):
            return 'production'
        elif os.getenv('AWS_LAMBDA_FUNCTION_NAME'):
            return 'production'
        elif os.getenv('GITHUB_ACTIONS'):
            return 'staging'
        elif os.getenv('CI'):
            return 'staging'
            
        # 3. File markers
        if (self.base_dir / '.production').exists():
            return 'production'
        elif (self.base_dir / '.staging').exists():
            return 'staging'
            
        # 4. Default to local
        return 'local'
        
    def load_env_file(self):
        """Load environment-specific .env file"""
        env_files = [
            f'.env.{self.environment}',  # .env.local, .env.staging, .env.production
            '.env.local',                # Local override
            '.env'                       # Default fallback
        ]
        
        for env_file in env_files:
            env_path = self.base_dir / env_file
            if env_path.exists():
                load_dotenv(env_path)
                print(f"🔧 Loaded config: {env_file}")
                break
                
    def get_config(self) -> Dict[str, Any]:
        """Get environment-specific configuration"""
        base_config = {
            'environment': self.environment,
            'debug': self.environment == 'local',
            'log_level': 'DEBUG' if self.environment == 'local' else 'INFO',
            'base_dir': str(self.base_dir)
        }
        
        if self.environment == 'local':
            return {
                **base_config,
                'backend_port': int(os.getenv('BACKEND_PORT', 8080)),
                'frontend_port': int(os.getenv('FRONTEND_PORT', 3000)),
                'host': os.getenv('HOST', '127.0.0.1'),
                'reload': True,
                'workers': 1,
                'timeout': 60,
                'api_validation': 'strict',
                'mock_mode': os.getenv('DEMO_MODE', 'false').lower() == 'true'
            }
            
        elif self.environment == 'staging':
            return {
                **base_config,
                'backend_port': int(os.getenv('PORT', 8080)),
                'frontend_port': int(os.getenv('FRONTEND_PORT', 8080)),
                'host': '0.0.0.0',
                'reload': False,
                'workers': 2,
                'timeout': 120,
                'api_validation': 'lenient',
                'mock_mode': os.getenv('STAGING_MOCK_MODE', 'true').lower() == 'true'
            }
            
        elif self.environment == 'production':
            return {
                **base_config,
                'backend_port': int(os.getenv('PORT', 80)),
                'frontend_port': int(os.getenv('PORT', 80)),
                'host': '0.0.0.0',
                'reload': False,
                'workers': int(os.getenv('WEB_CONCURRENCY', 4)),
                'timeout': 300,
                'api_validation': 'production',
                'mock_mode': False,
                'ssl_keyfile': os.getenv('SSL_KEYFILE'),
                'ssl_certfile': os.getenv('SSL_CERTFILE')
            }
            
    def validate_environment(self) -> Dict[str, bool]:
        """Validate environment-specific requirements"""
        validation = {
            'config_loaded': True,
            'required_env_vars': True,
            'api_keys_present': False,
            'dependencies_installed': True,
            'ready_for_deployment': False
        }
        
        # Check required environment variables
        required_vars = ['OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'GEMINI_API_KEY']
        
        if self.environment == 'local':
            # Local: at least one API key for demo
            api_keys_present = any(os.getenv(var) for var in required_vars)
            validation['api_keys_present'] = api_keys_present
            validation['ready_for_deployment'] = api_keys_present
            
        elif self.environment == 'staging':
            # Staging: can use mock mode
            validation['api_keys_present'] = True  # Mock mode allowed
            validation['ready_for_deployment'] = True
            
        elif self.environment == 'production':
            # Production: all API keys required
            api_keys_present = all(os.getenv(var) for var in required_vars)
            validation['api_keys_present'] = api_keys_present
            validation['ready_for_deployment'] = api_keys_present
            
        return validation

# Global environment config instance
env_config = EnvironmentConfig()
CONFIG = env_config.get_config()
ENVIRONMENT = env_config.environment

def get_environment() -> str:
    """Get current environment"""
    return ENVIRONMENT

def get_config() -> Dict[str, Any]:
    """Get current configuration"""
    return CONFIG

def is_local() -> bool:
    """Check if running in local environment"""
    return ENVIRONMENT == 'local'

def is_staging() -> bool:
    """Check if running in staging environment"""
    return ENVIRONMENT == 'staging'

def is_production() -> bool:
    """Check if running in production environment"""
    return ENVIRONMENT == 'production'

def validate_deployment() -> bool:
    """Validate if environment is ready for deployment"""
    validation = env_config.validate_environment()
    return validation['ready_for_deployment']