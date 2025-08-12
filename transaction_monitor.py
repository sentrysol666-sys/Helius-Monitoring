#!/usr/bin/env python3
"""
Helius Transaction & Wallet Monitor
Combines RPC, DAS, and WebSocket APIs for comprehensive blockchain monitoring
"""

import os
import json
import asyncio
import websockets
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Set
import aiohttp
import base58
from dataclasses import dataclass, asdict
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NetworkType(Enum):
    MAINNET = "mainnet"
    DEVNET = "devnet"

class MonitorType(Enum):
    ACCOUNT = "account"
    TRANSACTION = "transaction"
    PROGRAM = "program"
    TOKEN = "token"

@dataclass
class TransactionInfo:
    signature: str
    slot: int
    block_time: int
    fee: int
    status: str
    accounts: List[str]
    programs: List[str]
    token_balances: List[Dict[str, Any]]
    instructions: List[Dict[str, Any]]
    logs: List[str]
    timestamp: str

@dataclass
class AccountInfo:
    address: str
    balance: int
    owner: str
    executable: bool
    rent_epoch: int
    data: Dict[str, Any]
    last_updated: str

@dataclass
class TokenInfo:
    mint: str
    owner: str
    amount: int
    decimals: int
    symbol: str
    name: str
    price: Optional[float]
    last_updated: str

class HeliusMonitor:
    """Comprehensive blockchain monitor using Helius APIs"""
    
    def __init__(self, api_key: str, network: NetworkType = NetworkType.MAINNET):
        self.api_key = api_key
        self.network = network
        self.base_url = f"https://{network.value}.helius-rpc.com"
        self.ws_url = f"wss://{network.value}.helius-rpc.com"
        self.enhanced_ws_url = f"wss://atlas-{network.value}.helius-rpc.com"
        
        # Monitoring state
        self.active_subscriptions: Set[int] = set()
        self.monitored_accounts: Set[str] = set()
        self.monitored_programs: Set[str] = set()
        self.transaction_history: List[TransactionInfo] = []
        self.account_cache: Dict[str, AccountInfo] = {}
        self.token_cache: Dict[str, TokenInfo] = {}
        
        # WebSocket connections
        self.standard_ws: Optional[websockets.WebSocketServerProtocol] = None
        self.enhanced_ws: Optional[websockets.WebSocketServerProtocol] = None
        
        # Event handlers
        self.transaction_handlers: List[callable] = []
        self.account_handlers: List[callable] = []
        self.token_handlers: List[callable] = []
        
        logger.info(f"HeliusMonitor initialized for {network.value}")
    
    async def start_monitoring(self):
        """Start all monitoring services"""
        try:
            # Start WebSocket connections
            await self._connect_standard_websocket()
            await self._connect_enhanced_websocket()
            
            # Start background tasks
            asyncio.create_task(self._heartbeat_loop())
            asyncio.create_task(self._cache_cleanup_loop())
            
            logger.info("Monitoring started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start monitoring: {e}")
            raise
    
    async def stop_monitoring(self):
        """Stop all monitoring services"""
        try:
            if self.standard_ws:
                await self.standard_ws.close()
            if self.enhanced_ws:
                await self.enhanced_ws.close()
            
            logger.info("Monitoring stopped")
            
        except Exception as e:
            logger.error(f"Error stopping monitoring: {e}")
    
    # RPC API Methods
    async def get_account_info(self, address: str) -> Optional[AccountInfo]:
        """Get account information using RPC API"""
        try:
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getAccountInfo",
                    "params": [
                        address,
                        {"encoding": "jsonParsed", "commitment": "confirmed"}
                    ]
                }
                
                async with session.post(
                    f"{self.base_url}/?api-key={self.api_key}",
                    json=payload
                ) as response:
                    data = await response.json()
                    
                    if "result" in data and data["result"]["value"]:
                        account_data = data["result"]["value"]
                        account_info = AccountInfo(
                            address=address,
                            balance=account_data.get("lamports", 0),
                            owner=account_data.get("owner", ""),
                            executable=account_data.get("executable", False),
                            rent_epoch=account_data.get("rentEpoch", 0),
                            data=account_data.get("data", {}),
                            last_updated=datetime.utcnow().isoformat()
                        )
                        
                        # Cache the result
                        self.account_cache[address] = account_info
                        return account_info
                    
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting account info for {address}: {e}")
            return None
    
    async def get_transaction(self, signature: str) -> Optional[TransactionInfo]:
        """Get transaction details using RPC API"""
        try:
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getTransaction",
                    "params": [
                        signature,
                        {
                            "encoding": "jsonParsed",
                            "commitment": "confirmed",
                            "maxSupportedTransactionVersion": 0
                        }
                    ]
                }
                
                async with session.post(
                    f"{self.base_url}/?api-key={self.api_key}",
                    json=payload
                ) as response:
                    data = await response.json()
                    
                    if "result" in data and data["result"]:
                        tx_data = data["result"]
                        transaction_info = TransactionInfo(
                            signature=signature,
                            slot=tx_data.get("slot", 0),
                            block_time=tx_data.get("blockTime", 0),
                            fee=tx_data.get("meta", {}).get("fee", 0),
                            status="Success" if tx_data.get("meta", {}).get("err") is None else "Failed",
                            accounts=[key.pubkey for key in tx_data.get("transaction", {}).get("message", {}).get("accountKeys", [])],
                            programs=[key.pubkey for key in tx_data.get("transaction", {}).get("message", {}).get("accountKeys", []) if key.signer],
                            token_balances=tx_data.get("meta", {}).get("postTokenBalances", []),
                            instructions=tx_data.get("transaction", {}).get("message", {}).get("instructions", []),
                            logs=tx_data.get("meta", {}).get("logMessages", []),
                            timestamp=datetime.utcnow().isoformat()
                        )
                        
                        return transaction_info
                    
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting transaction {signature}: {e}")
            return None
    
    # DAS API Methods
    async def get_assets_by_owner(self, owner_address: str) -> List[Dict[str, Any]]:
        """Get all assets owned by an address using DAS API"""
        try:
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getAssetsByOwner",
                    "params": {
                        "ownerAddress": owner_address,
                        "displayOptions": {
                            "showFungible": True,
                            "showUnverifiedCollections": True
                        }
                    }
                }
                
                async with session.post(
                    f"{self.base_url}/?api-key={self.api_key}",
                    json=payload
                ) as response:
                    data = await response.json()
                    
                    if "result" in data and "items" in data["result"]:
                        return data["result"]["items"]
                    
                    return []
                    
        except Exception as e:
            logger.error(f"Error getting assets for owner {owner_address}: {e}")
            return []
    
    async def get_asset(self, mint_address: str) -> Optional[Dict[str, Any]]:
        """Get asset information using DAS API"""
        try:
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getAsset",
                    "params": [mint_address]
                }
                
                async with session.post(
                    f"{self.base_url}/?api-key={self.api_key}",
                    json=payload
                ) as response:
                    data = await response.json()
                    
                    if "result" in data:
                        return data["result"]
                    
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting asset {mint_address}: {e}")
            return None
    
    # WebSocket Methods
    async def _connect_standard_websocket(self):
        """Connect to standard WebSocket for basic monitoring"""
        try:
            self.standard_ws = await websockets.connect(
                f"{self.ws_url}/?api-key={self.api_key}"
            )
            logger.info("Standard WebSocket connected")
            
            # Start message handler
            asyncio.create_task(self._handle_standard_ws_messages())
            
        except Exception as e:
            logger.error(f"Failed to connect to standard WebSocket: {e}")
    
    async def _connect_enhanced_websocket(self):
        """Connect to enhanced WebSocket for advanced monitoring"""
        try:
            self.enhanced_ws = await websockets.connect(
                f"{self.enhanced_ws_url}/?api-key={self.api_key}"
            )
            logger.info("Enhanced WebSocket connected")
            
            # Start message handler
            asyncio.create_task(self._handle_enhanced_ws_messages())
            
        except Exception as e:
            logger.error(f"Failed to connect to enhanced WebSocket: {e}")
    
    async def subscribe_to_account(self, account_address: str):
        """Subscribe to account changes"""
        if not self.standard_ws:
            logger.error("Standard WebSocket not connected")
            return
        
        try:
            subscription_request = {
                "jsonrpc": "2.0",
                "id": len(self.active_subscriptions) + 1,
                "method": "accountSubscribe",
                "params": [
                    account_address,
                    {"encoding": "jsonParsed", "commitment": "confirmed"}
                ]
            }
            
            await self.standard_ws.send(json.dumps(subscription_request))
            self.monitored_accounts.add(account_address)
            self.active_subscriptions.add(subscription_request["id"])
            
            logger.info(f"Subscribed to account: {account_address}")
            
        except Exception as e:
            logger.error(f"Failed to subscribe to account {account_address}: {e}")
    
    async def subscribe_to_transactions(self, filter_config: Dict[str, Any]):
        """Subscribe to transactions with filtering"""
        if not self.enhanced_ws:
            logger.error("Enhanced WebSocket not connected")
            return
        
        try:
            subscription_request = {
                "jsonrpc": "2.0",
                "id": len(self.active_subscriptions) + 1,
                "method": "transactionSubscribe",
                "params": [
                    filter_config,
                    {
                        "commitment": "confirmed",
                        "encoding": "jsonParsed",
                        "transactionDetails": "full",
                        "maxSupportedTransactionVersion": 0
                    }
                ]
            }
            
            await self.enhanced_ws.send(json.dumps(subscription_request))
            self.active_subscriptions.add(subscription_request["id"])
            
            logger.info(f"Subscribed to transactions with filter: {filter_config}")
            
        except Exception as e:
            logger.error(f"Failed to subscribe to transactions: {e}")
    
    async def subscribe_to_program(self, program_id: str):
        """Subscribe to program interactions"""
        filter_config = {
            "accountInclude": [program_id],
            "vote": False,
            "failed": False
        }
        
        await self.subscribe_to_transactions(filter_config)
        self.monitored_programs.add(program_id)
    
    # Message Handlers
    async def _handle_standard_ws_messages(self):
        """Handle messages from standard WebSocket"""
        try:
            async for message in self.standard_ws:
                data = json.loads(message)
                
                if data.get("method") == "accountNotification":
                    await self._handle_account_update(data)
                    
        except websockets.exceptions.ConnectionClosed:
            logger.warning("Standard WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error handling standard WebSocket message: {e}")
    
    async def _handle_enhanced_ws_messages(self):
        """Handle messages from enhanced WebSocket"""
        try:
            async for message in self.enhanced_ws:
                data = json.loads(message)
                
                if data.get("method") == "transactionNotification":
                    await self._handle_transaction_update(data)
                    
        except websockets.exceptions.ConnectionClosed:
            logger.warning("Enhanced WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error handling enhanced WebSocket message: {e}")
    
    async def _handle_account_update(self, data: Dict[str, Any]):
        """Handle account update notifications"""
        try:
            account_info = data["params"]["result"]["value"]
            address = data["params"]["result"]["context"]["slot"]
            
            # Update cache
            if address in self.account_cache:
                self.account_cache[address].balance = account_info.get("lamports", 0)
                self.account_cache[address].last_updated = datetime.utcnow().isoformat()
            
            # Notify handlers
            for handler in self.account_handlers:
                try:
                    await handler(address, account_info)
                except Exception as e:
                    logger.error(f"Error in account handler: {e}")
            
            logger.info(f"Account update received for: {address}")
            
        except Exception as e:
            logger.error(f"Error handling account update: {e}")
    
    async def _handle_transaction_update(self, data: Dict[str, Any]):
        """Handle transaction update notifications"""
        try:
            transaction_data = data["params"]["result"]
            signature = transaction_data["signature"]
            
            # Create transaction info
            transaction_info = TransactionInfo(
                signature=signature,
                slot=transaction_data.get("slot", 0),
                block_time=transaction_data.get("blockTime", 0),
                fee=transaction_data.get("meta", {}).get("fee", 0),
                status="Success" if transaction_data.get("meta", {}).get("err") is None else "Failed",
                accounts=[key.pubkey for key in transaction_data.get("transaction", {}).get("message", {}).get("accountKeys", [])],
                programs=[key.pubkey for key in transaction_data.get("transaction", {}).get("message", {}).get("accountKeys", []) if key.signer],
                token_balances=transaction_data.get("meta", {}).get("postTokenBalances", []),
                instructions=transaction_data.get("transaction", {}).get("message", {}).get("instructions", []),
                logs=transaction_data.get("meta", {}).get("logMessages", []),
                timestamp=datetime.utcnow().isoformat()
            )
            
            # Add to history
            self.transaction_history.append(transaction_info)
            if len(self.transaction_history) > 1000:  # Keep last 1000 transactions
                self.transaction_history = self.transaction_history[-1000:]
            
            # Notify handlers
            for handler in self.transaction_handlers:
                try:
                    await handler(transaction_info)
                except Exception as e:
                    logger.error(f"Error in transaction handler: {e}")
            
            logger.info(f"Transaction update received: {signature}")
            
        except Exception as e:
            logger.error(f"Error handling transaction update: {e}")
    
    # Utility Methods
    async def _heartbeat_loop(self):
        """Send periodic heartbeats to keep connections alive"""
        while True:
            try:
                if self.standard_ws and self.standard_ws.open:
                    await self.standard_ws.ping()
                
                if self.enhanced_ws and self.enhanced_ws.open:
                    await self.enhanced_ws.ping()
                
                await asyncio.sleep(30)  # Ping every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")
                await asyncio.sleep(5)
    
    async def _cache_cleanup_loop(self):
        """Periodically clean up old cache entries"""
        while True:
            try:
                current_time = datetime.utcnow()
                
                # Clean up old account cache entries (older than 1 hour)
                old_accounts = [
                    addr for addr, info in self.account_cache.items()
                    if (current_time - datetime.fromisoformat(info.last_updated)).total_seconds() > 3600
                ]
                for addr in old_accounts:
                    del self.account_cache[addr]
                
                # Clean up old token cache entries (older than 1 hour)
                old_tokens = [
                    mint for mint, info in self.token_cache.items()
                    if (current_time - datetime.fromisoformat(info.last_updated)).total_seconds() > 3600
                ]
                for mint in old_tokens:
                    del self.token_cache[mint]
                
                await asyncio.sleep(300)  # Clean up every 5 minutes
                
            except Exception as e:
                logger.error(f"Error in cache cleanup loop: {e}")
                await asyncio.sleep(60)
    
    # Event Handler Registration
    def add_transaction_handler(self, handler: callable):
        """Add a transaction event handler"""
        self.transaction_handlers.append(handler)
    
    def add_account_handler(self, handler: callable):
        """Add an account event handler"""
        self.account_handlers.append(handler)
    
    def add_token_handler(self, handler: callable):
        """Add a token event handler"""
        self.token_handlers.append(handler)
    
    # Monitoring Status
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status"""
        return {
            "network": self.network.value,
            "active_subscriptions": len(self.active_subscriptions),
            "monitored_accounts": list(self.monitored_accounts),
            "monitored_programs": list(self.monitored_programs),
            "transaction_history_count": len(self.transaction_history),
            "account_cache_size": len(self.account_cache),
            "token_cache_size": len(self.token_cache),
            "websocket_status": {
                "standard": self.standard_ws.open if self.standard_ws else False,
                "enhanced": self.enhanced_ws.open if self.enhanced_ws else False
            }
        }

# Example usage and event handlers
async def example_transaction_handler(transaction: TransactionInfo):
    """Example transaction handler"""
    print(f"New transaction: {transaction.signature}")
    print(f"Status: {transaction.status}")
    print(f"Fee: {transaction.fee} lamports")
    print(f"Accounts involved: {len(transaction.accounts)}")
    print("---")

async def example_account_handler(address: str, account_info: Dict[str, Any]):
    """Example account handler"""
    print(f"Account update: {address}")
    print(f"New balance: {account_info.get('lamports', 0)} lamports")
    print("---")

async def main():
    """Example usage of the HeliusMonitor"""
    api_key = os.getenv("HELIUS_API_KEY")
    if not api_key:
        print("Please set HELIUS_API_KEY environment variable")
        return
    
    # Create monitor instance
    monitor = HeliusMonitor(api_key, NetworkType.MAINNET)
    
    # Add event handlers
    monitor.add_transaction_handler(example_transaction_handler)
    monitor.add_account_handler(example_account_handler)
    
    try:
        # Start monitoring
        await monitor.start_monitoring()
        
        # Subscribe to some accounts and programs
        await monitor.subscribe_to_account("9PejEmViKHgUkVFWN57cNEZnFS4Qo6SzsLj5UPAXfDTF")
        await monitor.subscribe_to_program("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
        
        # Monitor specific transactions
        filter_config = {
            "accountInclude": ["EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"],  # USDC mint
            "vote": False,
            "failed": False
        }
        await monitor.subscribe_to_transactions(filter_config)
        
        # Keep running
        print("Monitoring started. Press Ctrl+C to stop.")
        await asyncio.sleep(3600)  # Run for 1 hour
        
    except KeyboardInterrupt:
        print("\nStopping monitor...")
    finally:
        await monitor.stop_monitoring()

if __name__ == "__main__":
    asyncio.run(main())
