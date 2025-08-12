# Helius Transaction & Wallet Monitor

A comprehensive blockchain monitoring solution that combines Helius RPC, DAS, and WebSocket APIs to provide real-time transaction and wallet monitoring capabilities.

## 🚀 Features

- **Real-time Transaction Monitoring**: Subscribe to live blockchain transactions with advanced filtering
- **Wallet Balance Tracking**: Monitor specific addresses for balance changes and updates
- **Program Interaction Monitoring**: Track interactions with specific Solana programs
- **DAS API Integration**: Access comprehensive token and NFT data
- **Threat Analysis**: Built-in threat detection and scoring system
- **Flask Integration**: RESTful API endpoints for easy integration
- **Asynchronous Architecture**: High-performance async/await implementation
- **Comprehensive Logging**: Detailed logging for debugging and monitoring

## 🏗️ Architecture

The solution consists of three main components:

1. **`transaction_monitor.py`** - Core monitoring engine with Helius API integration
2. **`helius_integration.py`** - Flask integration layer for web applications
3. **`helius_demo.py`** - Comprehensive demo script showcasing all capabilities

## 📋 Prerequisites

- Python 3.8+
- Helius API key (get one at [dashboard.helius.dev](https://dashboard.helius.dev))
- Solana knowledge (basic understanding of addresses, programs, and transactions)

## 🛠️ Installation

1. **Clone the repository and navigate to the testing directory:**
```bash
cd testing
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set your Helius API key:**
```bash
export HELIUS_API_KEY=your_api_key_here
```

## 🚀 Quick Start

### 1. Run the Demo Script

The easiest way to see all APIs in action:

```bash
python helius_demo.py
```

This will:
- Initialize the Helius monitor
- Demonstrate RPC API calls
- Show DAS API functionality
- Set up WebSocket subscriptions
- Run real-time monitoring for 30 seconds
- Display comprehensive results

### 2. Use the Core Monitor

```python
from transaction_monitor import HeliusMonitor, NetworkType
import asyncio

async def main():
    # Initialize monitor
    monitor = HeliusMonitor("your_api_key", NetworkType.MAINNET)
    
    # Add event handlers
    monitor.add_transaction_handler(lambda tx: print(f"New tx: {tx.signature}"))
    monitor.add_account_handler(lambda addr, info: print(f"Account update: {addr}"))
    
    # Start monitoring
    await monitor.start_monitoring()
    
    # Subscribe to addresses and programs
    await monitor.subscribe_to_account("your_wallet_address")
    await monitor.subscribe_to_program("program_id")
    
    # Keep running
    await asyncio.sleep(3600)  # Run for 1 hour

asyncio.run(main())
```

### 3. Use the Flask Integration

```bash
python helius_integration.py
```

This starts a Flask server with REST API endpoints for:
- Starting/stopping monitoring
- Managing monitored addresses and programs
- Retrieving transaction and alert data
- Real-time status information

## 📚 API Reference

### Core Monitor Class

#### `HeliusMonitor(api_key, network)`

**Parameters:**
- `api_key` (str): Your Helius API key
- `network` (NetworkType): MAINNET or DEVNET

**Methods:**

##### RPC APIs
- `get_account_info(address)` - Get account information
- `get_transaction(signature)` - Get transaction details

##### DAS APIs
- `get_assets_by_owner(owner_address)` - Get all assets owned by an address
- `get_asset(mint_address)` - Get specific asset information

##### WebSocket Subscriptions
- `subscribe_to_account(address)` - Monitor account changes
- `subscribe_to_program(program_id)` - Monitor program interactions
- `subscribe_to_transactions(filter_config)` - Monitor transactions with filters

##### Event Handlers
- `add_transaction_handler(handler)` - Add transaction event handler
- `add_account_handler(handler)` - Add account event handler
- `add_token_handler(handler)` - Add token event handler

##### Control
- `start_monitoring()` - Start all monitoring services
- `stop_monitoring()` - Stop all monitoring services
- `get_monitoring_status()` - Get current status

### Flask Integration API

#### Endpoints

- `GET /api/helius/status` - Get monitoring status
- `POST /api/helius/start` - Start monitoring service
- `POST /api/helius/stop` - Stop monitoring service
- `GET/POST/DELETE /api/helius/addresses` - Manage monitored addresses
- `GET/POST /api/helius/programs` - Manage monitored programs
- `GET /api/helius/transactions` - Get recent transactions
- `GET /api/helius/alerts` - Get recent alerts
- `POST /api/helius/analyze` - Analyze a specific address

## 🔍 Use Cases

### 1. DeFi Protocol Monitoring

```python
# Monitor Solend protocol interactions
await monitor.subscribe_to_program("So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo")

# Monitor USDC transactions
usdc_filter = {
    "accountInclude": ["EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"],
    "vote": False,
    "failed": False
}
await monitor.subscribe_to_transactions(usdc_filter)
```

### 2. Wallet Security Monitoring

```python
# Monitor specific wallet addresses
await monitor.subscribe_to_account("your_wallet_address")

# Set up alert handlers
def security_alert(transaction):
    if transaction.fee > 1000000000:  # 1 SOL
        send_alert(f"Large transaction detected: {transaction.signature}")

monitor.add_transaction_handler(security_alert)
```

### 3. NFT Collection Tracking

```python
# Get all NFTs for a wallet
assets = await monitor.get_assets_by_owner("wallet_address")

# Monitor for new NFTs
for asset in assets:
    if asset.get('content', {}).get('metadata', {}).get('collection'):
        collection = asset['content']['metadata']['collection']
        print(f"Found NFT from collection: {collection}")
```

### 4. Real-time Analytics

```python
# Monitor program interactions for analytics
await monitor.subscribe_to_program("analytics_program_id")

def analytics_handler(transaction):
    # Process transaction for analytics
    update_dashboard(transaction)
    store_metrics(transaction)

monitor.add_transaction_handler(analytics_handler)
```

## ⚙️ Configuration

### Alert Thresholds

```python
# Customize threat detection thresholds
monitor.alert_thresholds = {
    "large_transaction": 5000000000,  # 5 SOL
    "suspicious_programs": ["custom_program_id"],
    "blacklisted_addresses": ["known_bad_address"]
}
```

### Network Selection

```python
# Use devnet for testing
monitor = HeliusMonitor(api_key, NetworkType.DEVNET)

# Use mainnet for production
monitor = HeliusMonitor(api_key, NetworkType.MAINNET)
```

### WebSocket Options

```python
# Enhanced WebSocket for better performance
enhanced_ws_url = "wss://atlas-mainnet.helius-rpc.com"

# Standard WebSocket for compatibility
standard_ws_url = "wss://mainnet.helius-rpc.com"
```

## 🔧 Advanced Features

### Custom Transaction Filters

```python
# Monitor specific transaction patterns
custom_filter = {
    "accountInclude": ["address1", "address2"],
    "accountExclude": ["excluded_address"],
    "vote": False,
    "failed": True,  # Include failed transactions
    "accountRequired": ["required_address"]
}

await monitor.subscribe_to_transactions(custom_filter)
```

### Batch Asset Retrieval

```python
# Get assets with pagination
async def get_all_assets(owner_address):
    all_assets = []
    page = 1
    
    while True:
        assets = await monitor.get_assets_by_owner(owner_address, page=page)
        if not assets:
            break
        all_assets.extend(assets)
        page += 1
    
    return all_assets
```

### Custom Event Handlers

```python
class CustomHandler:
    def __init__(self):
        self.transaction_count = 0
    
    async def handle_transaction(self, transaction):
        self.transaction_count += 1
        print(f"Transaction #{self.transaction_count}: {transaction.signature}")
        
        # Custom logic here
        if transaction.status == "Failed":
            await self.handle_failed_transaction(transaction)
    
    async def handle_failed_transaction(self, transaction):
        # Custom failed transaction handling
        pass

handler = CustomHandler()
monitor.add_transaction_handler(handler.handle_transaction)
```

## 🚨 Error Handling

### Connection Management

```python
# Automatic reconnection
async def robust_monitoring():
    while True:
        try:
            await monitor.start_monitoring()
            await asyncio.sleep(3600)  # Run for 1 hour
        except Exception as e:
            print(f"Monitor error: {e}")
            await asyncio.sleep(5)  # Wait before retry
        finally:
            await monitor.stop_monitoring()
```

### Rate Limiting

```python
# Implement rate limiting for RPC calls
import asyncio

async def rate_limited_call(func, *args, **kwargs):
    result = await func(*args, **kwargs)
    await asyncio.sleep(0.1)  # 100ms delay between calls
    return result
```

## 📊 Monitoring and Logging

### Logging Configuration

```python
import logging

# Configure detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('helius_monitor.log'),
        logging.StreamHandler()
    ]
)
```

### Performance Metrics

```python
# Track API performance
import time

async def timed_api_call(func, *args, **kwargs):
    start_time = time.time()
    result = await func(*args, **kwargs)
    duration = time.time() - start_time
    
    print(f"API call took {duration:.2f} seconds")
    return result
```

## 🔒 Security Considerations

1. **API Key Protection**: Never expose your Helius API key in client-side code
2. **Rate Limiting**: Implement appropriate rate limiting to avoid hitting API limits
3. **Input Validation**: Validate all addresses and program IDs before using them
4. **Error Handling**: Implement proper error handling to avoid exposing sensitive information
5. **Network Security**: Use HTTPS/WSS connections in production

## 🧪 Testing

### Unit Tests

```bash
# Run basic tests
python -m pytest test_transaction_monitor.py

# Run with coverage
python -m pytest --cov=transaction_monitor test_transaction_monitor.py
```

### Integration Tests

```bash
# Test with devnet
export HELIUS_NETWORK=devnet
python helius_demo.py
```

## 📈 Performance Optimization

### Connection Pooling

```python
# Reuse HTTP sessions
import aiohttp

class OptimizedMonitor(HeliusMonitor):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.session = None
    
    async def get_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session
```

### Caching

```python
# Implement caching for frequently accessed data
import asyncio
from functools import lru_cache

class CachedMonitor(HeliusMonitor):
    @lru_cache(maxsize=1000)
    def get_cached_account_info(self, address):
        # Cache account information
        pass
```

## 🌐 Deployment

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5001

CMD ["python", "helius_integration.py"]
```

### Environment Variables

```bash
# Production configuration
export HELIUS_API_KEY=your_production_key
export HELIUS_NETWORK=mainnet
export FLASK_ENV=production
export FLASK_DEBUG=false
```

## 📞 Support

- **Documentation**: [Helius Docs](https://www.helius.dev/docs)
- **API Reference**: [Helius API Reference](https://www.helius.dev/docs/api-reference)
- **Discord**: [Helius Discord](https://discord.gg/helius)
- **GitHub Issues**: Report bugs and feature requests

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 🎯 Roadmap

- [ ] Enhanced threat detection algorithms
- [ ] Machine learning-based anomaly detection
- [ ] Multi-chain support
- [ ] Advanced filtering and querying
- [ ] Real-time dashboard
- [ ] Mobile app support
- [ ] Webhook integrations
- [ ] Advanced analytics and reporting

---

**Happy Monitoring! 🚀**

For questions or support, reach out to the Helius team or create an issue in this repository.
