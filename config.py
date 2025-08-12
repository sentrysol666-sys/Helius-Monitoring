#!/usr/bin/env python3
"""
Configuration file for Helius Transaction & Wallet Monitor
"""

import os
from typing import List, Dict, Any

class HeliusConfig:
    """Configuration class for Helius monitor"""
    
    # API Configuration
    HELIUS_API_KEY = os.getenv("HELIUS_API_KEY", "49107f03-be28-4419-b417-8341142ba90a")
    HELIUS_NETWORK = os.getenv("HELIUS_NETWORK", "mainnet")  # mainnet or devnet
    
    # WebSocket Configuration
    WEBSOCKET_TIMEOUT = 30  # seconds
    HEARTBEAT_INTERVAL = 30  # seconds
    RECONNECTION_DELAY = 5  # seconds
    MAX_RECONNECTION_ATTEMPTS = 5
    
    # Monitoring Configuration
    DEFAULT_MONITORED_ADDRESSES: List[str] = [
        # Add your default addresses here
        # "9PejEmViKHgUkVFWN57cNEZnFS4Qo6SzsLj5UPAXfDTF",
    ]
    
    DEFAULT_MONITORED_PROGRAMS: List[str] = [
        # Add your default programs here
        # "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # SPL Token
        # "11111111111111111111111111111111",  # System Program
    ]
    
    # Alert Thresholds
    ALERT_THRESHOLDS: Dict[str, Any] = {
        "large_transaction": 1000000000,  # 1 SOL in lamports
        "suspicious_programs": [
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # SPL Token
            "11111111111111111111111111111111",  # System Program
            "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo"   # Solend
        ],
        "blacklisted_addresses": [
            # Add known malicious addresses here
        ],
        "high_threat_score": 0.7,  # Threshold for high threat alerts
        "suspicious_balance_change": 1000000000000,  # 1000 SOL
    }
    
    # Cache Configuration
    CACHE_TTL = 3600  # 1 hour in seconds
    MAX_CACHE_SIZE = 10000  # Maximum number of cached items
    
    # Rate Limiting
    RPC_RATE_LIMIT = 0.1  # 100ms between RPC calls
    DAS_RATE_LIMIT = 0.2  # 200ms between DAS calls
    
    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE = "helius_monitor.log"
    
    # Flask Configuration
    FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5001"))
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    
    # Database Configuration (if using external database)
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    DATABASE_POOL_SIZE = int(os.getenv("DATABASE_POOL_SIZE", "10"))
    
    # Security Configuration
    ENABLE_CORS = True
    CORS_ORIGINS = ["*"]  # Configure appropriately for production
    API_RATE_LIMIT = "100 per minute"
    
    # Performance Configuration
    MAX_CONCURRENT_REQUESTS = 100
    REQUEST_TIMEOUT = 30  # seconds
    BATCH_SIZE = 100  # For batch operations
    
    # Demo Configuration
    DEMO_DURATION = 30  # seconds for real-time monitoring demo
    DEMO_ADDRESSES = [
        "9PejEmViKHgUkVFWN57cNEZnFS4Qo6SzsLj5UPAXfDTF",  # Example wallet
        "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC mint
        "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo"   # Solend program
    ]
    
    DEMO_PROGRAMS = [
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # SPL Token
        "11111111111111111111111111111111",  # System Program
        "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo"   # Solend
    ]
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate configuration settings"""
        if not cls.HELIUS_API_KEY:
            print("❌ Error: HELIUS_API_KEY not set")
            return False
        
        if cls.HELIUS_NETWORK not in ["mainnet", "devnet"]:
            print("❌ Error: HELIUS_NETWORK must be 'mainnet' or 'devnet'")
            return False
        
        if cls.ALERT_THRESHOLDS["high_threat_score"] < 0 or cls.ALERT_THRESHOLDS["high_threat_score"] > 1:
            print("❌ Error: high_threat_score must be between 0 and 1")
            return False
        
        print("✅ Configuration validation passed")
        return True
    
    @classmethod
    def get_network_urls(cls) -> Dict[str, str]:
        """Get network-specific URLs"""
        if cls.HELIUS_NETWORK == "mainnet":
            return {
                "rpc": "https://mainnet.helius-rpc.com",
                "websocket": "wss://mainnet.helius-rpc.com",
                "enhanced_websocket": "wss://atlas-mainnet.helius-rpc.com"
            }
        else:  # devnet
            return {
                "rpc": "https://devnet.helius-rpc.com",
                "websocket": "wss://devnet.helius-rpc.com",
                "enhanced_websocket": "wss://atlas-devnet.helius-rpc.com"
            }
    
    @classmethod
    def print_config(cls):
        """Print current configuration"""
        print("🔧 Helius Monitor Configuration")
        print("=" * 40)
        print(f"Network: {cls.HELIUS_NETWORK}")
        print(f"API Key: {cls.HELIUS_API_KEY[:8]}...{cls.HELIUS_API_KEY[-8:] if cls.HELIUS_API_KEY else 'Not set'}")
        print(f"Log Level: {cls.LOG_LEVEL}")
        print(f"Flask Host: {cls.FLASK_HOST}:{cls.FLASK_PORT}")
        print(f"Debug Mode: {cls.FLASK_DEBUG}")
        print(f"Cache TTL: {cls.CACHE_TTL} seconds")
        print(f"Rate Limits: RPC={cls.RPC_RATE_LIMIT}s, DAS={cls.DAS_RATE_LIMIT}s")
        print(f"Alert Threshold: {cls.ALERT_THRESHOLDS['high_threat_score']}")
        print(f"Monitored Addresses: {len(cls.DEFAULT_MONITORED_ADDRESSES)}")
        print(f"Monitored Programs: {len(cls.DEFAULT_MONITORED_PROGRAMS)}")
        print("=" * 40)

# Environment-specific configurations
class DevelopmentConfig(HeliusConfig):
    """Development environment configuration"""
    LOG_LEVEL = "DEBUG"
    FLASK_DEBUG = True
    CACHE_TTL = 300  # 5 minutes for development

class ProductionConfig(HeliusConfig):
    """Production environment configuration"""
    LOG_LEVEL = "WARNING"
    FLASK_DEBUG = False
    CORS_ORIGINS = ["https://yourdomain.com"]  # Configure appropriately
    ENABLE_CORS = True

class TestConfig(HeliusConfig):
    """Testing environment configuration"""
    LOG_LEVEL = "DEBUG"
    FLASK_DEBUG = True
    HELIUS_NETWORK = "devnet"
    CACHE_TTL = 60  # 1 minute for testing

# Configuration factory
def get_config(environment: str = None) -> HeliusConfig:
    """Get configuration based on environment"""
    if environment is None:
        environment = os.getenv("FLASK_ENV", "development")
    
    configs = {
        "development": DevelopmentConfig,
        "production": ProductionConfig,
        "testing": TestConfig
    }
    
    config_class = configs.get(environment, DevelopmentConfig)
    return config_class()

# Default configuration instance
config = get_config()

if __name__ == "__main__":
    # Print configuration when run directly
    config.print_config()
    
    # Validate configuration
    if config.validate_config():
        print("✅ Configuration is valid and ready to use!")
    else:
        print("❌ Configuration validation failed!")
        exit(1)
