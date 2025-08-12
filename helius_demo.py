#!/usr/bin/env python3
"""
Helius API Demo Script
Demonstrates the combined use of RPC, DAS, and WebSocket APIs for transaction and wallet monitoring
"""

import os
import asyncio
import json
import time
from datetime import datetime
from typing import Dict, List, Any

from transaction_monitor import HeliusMonitor, NetworkType, TransactionInfo, AccountInfo

class HeliusDemo:
    """Comprehensive demo of Helius APIs"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.monitor = None
        self.demo_results = []
        
        # Demo configuration
        self.demo_addresses = [
            "9PejEmViKHgUkVFWN57cNEZnFS4Qo6SzsLj5UPAXfDTF",  # Example wallet
            "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC mint
            "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo"   # Solend program
        ]
        
        self.demo_programs = [
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # SPL Token
            "11111111111111111111111111111111",  # System Program
            "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo"   # Solend
        ]
        
        print("🚀 Helius API Demo Initialized")
        print("=" * 50)
    
    async def run_comprehensive_demo(self):
        """Run the complete demo showcasing all APIs"""
        try:
            print("\n📡 Starting Helius Monitor...")
            self.monitor = HeliusMonitor(self.api_key, NetworkType.MAINNET)
            
            # Add event handlers
            self.monitor.add_transaction_handler(self._demo_transaction_handler)
            self.monitor.add_account_handler(self._demo_account_handler)
            
            print("✅ Monitor initialized successfully")
            
            # Start monitoring
            await self.monitor.start_monitoring()
            print("✅ WebSocket connections established")
            
            # Run demo sections
            await self._demo_rpc_apis()
            await self._demo_das_apis()
            await self._demo_websocket_subscriptions()
            await self._demo_real_time_monitoring()
            
            # Show results
            self._display_demo_results()
            
        except Exception as e:
            print(f"❌ Demo failed: {e}")
        finally:
            if self.monitor:
                await self.monitor.stop_monitoring()
                print("✅ Monitor stopped")
    
    async def _demo_rpc_apis(self):
        """Demonstrate RPC API capabilities"""
        print("\n🔍 Demo: RPC APIs")
        print("-" * 30)
        
        # Get account information
        print("📊 Fetching account information...")
        for address in self.demo_addresses[:2]:  # Limit to avoid rate limits
            account_info = await self.monitor.get_account_info(address)
            if account_info:
                print(f"  Address: {address[:8]}...{address[-8:]}")
                print(f"  Balance: {account_info.balance} lamports")
                print(f"  Owner: {account_info.owner[:8]}...{account_info.owner[-8:]}")
                print(f"  Executable: {account_info.executable}")
                print()
                
                self.demo_results.append({
                    "type": "rpc_account_info",
                    "address": address,
                    "balance": account_info.balance,
                    "timestamp": datetime.utcnow().isoformat()
                })
            else:
                print(f"  ❌ Failed to get info for {address[:8]}...{address[-8:]}")
        
        # Get recent transaction (if available)
        print("📝 Fetching recent transaction...")
        # Note: In a real scenario, you'd have a transaction signature
        # For demo purposes, we'll skip this to avoid errors
        
        print("✅ RPC API demo completed")
    
    async def _demo_das_apis(self):
        """Demonstrate DAS API capabilities"""
        print("\n🎨 Demo: DAS APIs")
        print("-" * 30)
        
        # Get assets by owner
        print("🖼️  Fetching assets for demo wallet...")
        demo_wallet = self.demo_addresses[0]
        assets = await self.monitor.get_assets_by_owner(demo_wallet)
        
        if assets:
            print(f"  Found {len(assets)} assets")
            for i, asset in enumerate(assets[:3]):  # Show first 3 assets
                print(f"  Asset {i+1}:")
                print(f"    Name: {asset.get('content', {}).get('metadata', {}).get('name', 'Unknown')}")
                print(f"    Symbol: {asset.get('content', {}).get('metadata', {}).get('symbol', 'Unknown')}")
                print(f"    Type: {asset.get('content', {}).get('metadata', {}).get('tokenStandard', 'Unknown')}")
                
                # Check for price info
                if asset.get('token_info', {}).get('price_info'):
                    price_info = asset['token_info']['price_info']
                    print(f"    Price: ${price_info.get('price_per_token', 'Unknown')}")
                    print(f"    Market Cap: ${price_info.get('market_cap_fd', 'Unknown')}")
                else:
                    print(f"    Price: Not available (Jupiter-verified tokens only)")
                print()
                
                self.demo_results.append({
                    "type": "das_asset",
                    "wallet": demo_wallet,
                    "asset_name": asset.get('content', {}).get('metadata', {}).get('name', 'Unknown'),
                    "asset_count": len(assets),
                    "timestamp": datetime.utcnow().isoformat()
                })
        else:
            print(f"  ❌ No assets found for {demo_wallet[:8]}...{demo_wallet[-8:]}")
        
        # Get specific asset info
        print("🔍 Fetching specific asset information...")
        # Try to get info for USDC
        usdc_mint = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
        usdc_info = await self.monitor.get_asset(usdc_mint)
        
        if usdc_info:
            print(f"  USDC Asset Info:")
            print(f"    Name: {usdc_info.get('content', {}).get('metadata', {}).get('name', 'Unknown')}")
            print(f"    Symbol: {usdc_info.get('content', {}).get('metadata', {}).get('symbol', 'Unknown')}")
            print(f"    Decimals: {usdc_info.get('content', {}).get('metadata', {}).get('decimals', 'Unknown')}")
            print(f"    Supply: {usdc_info.get('content', {}).get('metadata', {}).get('supply', 'Unknown')}")
            print()
            
            self.demo_results.append({
                "type": "das_usdc_info",
                "mint": usdc_mint,
                "name": usdc_info.get('content', {}).get('metadata', {}).get('name', 'Unknown'),
                "symbol": usdc_info.get('content', {}).get('metadata', {}).get('symbol', 'Unknown'),
                "timestamp": datetime.utcnow().isoformat()
            })
        else:
            print(f"  ❌ Failed to get USDC info")
        
        print("✅ DAS API demo completed")
    
    async def _demo_websocket_subscriptions(self):
        """Demonstrate WebSocket subscription capabilities"""
        print("\n🔌 Demo: WebSocket Subscriptions")
        print("-" * 30)
        
        # Subscribe to accounts
        print("👛 Subscribing to demo accounts...")
        for address in self.demo_addresses[:2]:
            await self.monitor.subscribe_to_account(address)
            print(f"  ✅ Subscribed to {address[:8]}...{address[-8:]}")
        
        # Subscribe to programs
        print("⚙️  Subscribing to demo programs...")
        for program_id in self.demo_programs[:2]:
            await self.monitor.subscribe_to_program(program_id)
            print(f"  ✅ Subscribed to {program_id[:8]}...{program_id[-8:]}")
        
        # Subscribe to specific transaction types
        print("💸 Subscribing to USDC transactions...")
        usdc_filter = {
            "accountInclude": ["EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"],
            "vote": False,
            "failed": False
        }
        await self.monitor.subscribe_to_transactions(usdc_filter)
        print("  ✅ Subscribed to USDC transactions")
        
        print("✅ WebSocket subscription demo completed")
    
    async def _demo_real_time_monitoring(self):
        """Demonstrate real-time monitoring capabilities"""
        print("\n⏰ Demo: Real-Time Monitoring")
        print("-" * 30)
        
        print("🔄 Starting real-time monitoring for 30 seconds...")
        print("  (This will capture live blockchain activity)")
        print("  (Press Ctrl+C to stop early)")
        
        start_time = time.time()
        transaction_count = 0
        account_update_count = 0
        
        try:
            while time.time() - start_time < 30:
                # Check for new transactions
                if len(self.monitor.transaction_history) > transaction_count:
                    new_transactions = len(self.monitor.transaction_history) - transaction_count
                    transaction_count = len(self.monitor.transaction_history)
                    print(f"  📝 Captured {new_transactions} new transactions")
                
                # Check for account updates
                if len(self.monitor.account_cache) > account_update_count:
                    new_updates = len(self.monitor.account_cache) - account_update_count
                    account_update_count = len(self.monitor.account_cache)
                    print(f"  👛 Captured {new_updates} account updates")
                
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            print("\n  ⏹️  Monitoring stopped by user")
        
        # Show final counts
        print(f"\n📊 Monitoring Results:")
        print(f"  Total transactions captured: {len(self.monitor.transaction_history)}")
        print(f"  Total account updates: {len(self.monitor.account_cache)}")
        print(f"  Active subscriptions: {len(self.monitor.active_subscriptions)}")
        
        self.demo_results.append({
            "type": "real_time_monitoring",
            "transactions_captured": len(self.monitor.transaction_history),
            "account_updates": len(self.monitor.account_cache),
            "active_subscriptions": len(self.monitor.active_subscriptions),
            "monitoring_duration": 30,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        print("✅ Real-time monitoring demo completed")
    
    def _demo_transaction_handler(self, transaction: TransactionInfo):
        """Handle transaction events during demo"""
        print(f"  🔔 New transaction: {transaction.signature[:8]}...{transaction.signature[-8:]}")
        print(f"     Status: {transaction.status}")
        print(f"     Fee: {transaction.fee} lamports")
        print(f"     Accounts: {len(transaction.accounts)}")
    
    def _demo_account_handler(self, address: str, account_info: Dict[str, Any]):
        """Handle account events during demo"""
        print(f"  🔔 Account update: {address[:8]}...{address[-8:]}")
        print(f"     Balance: {account_info.get('lamports', 0)} lamports")
    
    def _display_demo_results(self):
        """Display comprehensive demo results"""
        print("\n📊 Demo Results Summary")
        print("=" * 50)
        
        # Group results by type
        rpc_results = [r for r in self.demo_results if r["type"].startswith("rpc")]
        das_results = [r for r in self.demo_results if r["type"].startswith("das")]
        monitoring_results = [r for r in self.demo_results if r["type"] == "real_time_monitoring"]
        
        print(f"🔍 RPC API Calls: {len(rpc_results)}")
        for result in rpc_results:
            if result["type"] == "rpc_account_info":
                print(f"  ✅ Account info retrieved for {result['address'][:8]}...{result['address'][-8:]}")
                print(f"     Balance: {result['balance']} lamports")
        
        print(f"\n🎨 DAS API Calls: {len(das_results)}")
        for result in das_results:
            if result["type"] == "das_asset":
                print(f"  ✅ Assets retrieved for wallet: {result['asset_count']} assets found")
            elif result["type"] == "das_usdc_info":
                print(f"  ✅ USDC info retrieved: {result['symbol']} ({result['name']})")
        
        print(f"\n⏰ Real-Time Monitoring:")
        if monitoring_results:
            result = monitoring_results[0]
            print(f"  ✅ Transactions captured: {result['transactions_captured']}")
            print(f"  ✅ Account updates: {result['account_updates']}")
            print(f"  ✅ Active subscriptions: {result['active_subscriptions']}")
            print(f"  ✅ Monitoring duration: {result['monitoring_duration']} seconds")
        
        print(f"\n🎯 Total API Operations: {len(self.demo_results)}")
        print("✅ Demo completed successfully!")
    
    def get_demo_results(self) -> List[Dict[str, Any]]:
        """Get demo results for external use"""
        return self.demo_results

async def main():
    """Main demo function"""
    # Check for API key
    api_key = os.getenv("HELIUS_API_KEY")
    if not api_key:
        print("❌ Error: HELIUS_API_KEY environment variable not set")
        print("Please set your Helius API key:")
        print("export HELIUS_API_KEY=your_api_key_here")
        return
    
    print("🚀 Starting Helius API Comprehensive Demo")
    print("This demo will showcase:")
    print("  • RPC APIs for account and transaction data")
    print("  • DAS APIs for token and NFT information")
    print("  • WebSocket subscriptions for real-time monitoring")
    print("  • Combined monitoring capabilities")
    print()
    
    # Create and run demo
    demo = HeliusDemo(api_key)
    await demo.run_comprehensive_demo()
    
    print("\n🎉 Demo completed!")
    print("You can now integrate these APIs into your applications.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⏹️  Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
