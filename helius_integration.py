#!/usr/bin/env python3
"""
Helius Integration for SentrySol
Integrates transaction and wallet monitoring with the existing threat analysis platform
"""

import os
import json
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import threading
import queue

from transaction_monitor import HeliusMonitor, NetworkType, TransactionInfo, AccountInfo

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HeliusSentryIntegration:
    """Integration layer between Helius Monitor and SentrySol"""
    
    def __init__(self, api_key: str, network: NetworkType = NetworkType.MAINNET):
        self.api_key = api_key
        self.network = network
        self.monitor = None
        self.monitor_thread = None
        self.monitor_running = False
        
        # Event queues for communication between threads
        self.transaction_queue = queue.Queue()
        self.account_queue = queue.Queue()
        self.alert_queue = queue.Queue()
        
        # Monitoring configuration
        self.monitored_addresses: List[str] = []
        self.monitored_programs: List[str] = []
        self.alert_thresholds: Dict[str, Any] = {
            "large_transaction": 1000000000,  # 1 SOL in lamports
            "suspicious_programs": [
                "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # SPL Token
                "11111111111111111111111111111111",  # System Program
                "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo"   # Solend
            ],
            "blacklisted_addresses": []
        }
        
        # Threat analysis results
        self.threat_analysis: Dict[str, Any] = {}
        
        logger.info("HeliusSentryIntegration initialized")
    
    def start_monitoring(self):
        """Start the monitoring service in a separate thread"""
        if self.monitor_running:
            logger.warning("Monitoring already running")
            return
        
        self.monitor_running = True
        self.monitor_thread = threading.Thread(target=self._monitor_worker, daemon=True)
        self.monitor_thread.start()
        logger.info("Monitoring service started")
    
    def stop_monitoring(self):
        """Stop the monitoring service"""
        self.monitor_running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logger.info("Monitoring service stopped")
    
    def _monitor_worker(self):
        """Worker thread for running the async monitor"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Create and start monitor
            self.monitor = HeliusMonitor(self.api_key, self.network)
            
            # Add event handlers
            self.monitor.add_transaction_handler(self._transaction_handler)
            self.monitor.add_account_handler(self._account_handler)
            
            # Start monitoring
            loop.run_until_complete(self.monitor.start_monitoring())
            
            # Subscribe to configured addresses and programs
            loop.run_until_complete(self._setup_subscriptions())
            
            # Keep running
            while self.monitor_running:
                loop.run_until_complete(asyncio.sleep(1))
                
        except Exception as e:
            logger.error(f"Monitor worker error: {e}")
        finally:
            if self.monitor:
                loop.run_until_complete(self.monitor.stop_monitoring())
            loop.close()
    
    async def _setup_subscriptions(self):
        """Setup initial subscriptions"""
        try:
            # Subscribe to monitored addresses
            for address in self.monitored_addresses:
                await self.monitor.subscribe_to_account(address)
            
            # Subscribe to monitored programs
            for program_id in self.monitored_programs:
                await self.monitor.subscribe_to_program(program_id)
            
            # Subscribe to suspicious program interactions
            for program_id in self.alert_thresholds["suspicious_programs"]:
                await self.monitor.subscribe_to_program(program_id)
            
            logger.info("Subscriptions setup completed")
            
        except Exception as e:
            logger.error(f"Error setting up subscriptions: {e}")
    
    def _transaction_handler(self, transaction: TransactionInfo):
        """Handle transaction events from the monitor"""
        try:
            # Add to queue for processing
            self.transaction_queue.put(transaction)
            
            # Perform real-time threat analysis
            threat_score = self._analyze_transaction_threat(transaction)
            
            if threat_score > 0.7:  # High threat threshold
                alert = {
                    "type": "high_threat_transaction",
                    "transaction": transaction.signature,
                    "threat_score": threat_score,
                    "timestamp": datetime.utcnow().isoformat(),
                    "details": {
                        "status": transaction.status,
                        "fee": transaction.fee,
                        "accounts_involved": len(transaction.accounts),
                        "programs": transaction.programs
                    }
                }
                self.alert_queue.put(alert)
                
        except Exception as e:
            logger.error(f"Error in transaction handler: {e}")
    
    def _account_handler(self, address: str, account_info: Dict[str, Any]):
        """Handle account update events from the monitor"""
        try:
            # Add to queue for processing
            self.account_queue.put({
                "address": address,
                "info": account_info,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Check for suspicious balance changes
            if self._is_suspicious_balance_change(address, account_info):
                alert = {
                    "type": "suspicious_balance_change",
                    "address": address,
                    "timestamp": datetime.utcnow().isoformat(),
                    "details": account_info
                }
                self.alert_queue.put(alert)
                
        except Exception as e:
            logger.error(f"Error in account handler: {e}")
    
    def _analyze_transaction_threat(self, transaction: TransactionInfo) -> float:
        """Analyze transaction for potential threats"""
        threat_score = 0.0
        
        try:
            # Check for large transactions
            if transaction.fee > self.alert_thresholds["large_transaction"]:
                threat_score += 0.3
            
            # Check for interactions with suspicious programs
            suspicious_program_count = sum(
                1 for program in transaction.programs
                if program in self.alert_thresholds["suspicious_programs"]
            )
            if suspicious_program_count > 0:
                threat_score += 0.2 * suspicious_program_count
            
            # Check for failed transactions (potential attack attempts)
            if transaction.status == "Failed":
                threat_score += 0.2
            
            # Check for blacklisted addresses
            blacklisted_involved = any(
                addr in self.alert_thresholds["blacklisted_addresses"]
                for addr in transaction.accounts
            )
            if blacklisted_involved:
                threat_score += 0.5
            
            # Normalize threat score to 0-1 range
            threat_score = min(threat_score, 1.0)
            
        except Exception as e:
            logger.error(f"Error analyzing transaction threat: {e}")
        
        return threat_score
    
    def _is_suspicious_balance_change(self, address: str, account_info: Dict[str, Any]) -> bool:
        """Check if balance change is suspicious"""
        try:
            # Check for extremely large balance changes
            balance = account_info.get("lamports", 0)
            
            # This is a simplified check - in production you'd want more sophisticated logic
            if balance > 1000000000000:  # 1000 SOL
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking balance change: {address}: {e}")
            return False
    
    # Public API methods
    def add_monitored_address(self, address: str):
        """Add an address to monitor"""
        if address not in self.monitored_addresses:
            self.monitored_addresses.append(address)
            if self.monitor and self.monitor_running:
                # Note: In a real implementation, you'd need to handle this asynchronously
                logger.info(f"Added monitored address: {address}")
    
    def remove_monitored_address(self, address: str):
        """Remove an address from monitoring"""
        if address in self.monitored_addresses:
            self.monitored_addresses.remove(address)
            logger.info(f"Removed monitored address: {address}")
    
    def add_monitored_program(self, program_id: str):
        """Add a program to monitor"""
        if program_id not in self.monitored_programs:
            self.monitored_programs.append(program_id)
            if self.monitor and self.monitor_running:
                logger.info(f"Added monitored program: {program_id}")
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status"""
        status = {
            "monitoring_active": self.monitor_running,
            "monitored_addresses": self.monitored_addresses,
            "monitored_programs": self.monitored_programs,
            "queue_sizes": {
                "transactions": self.transaction_queue.qsize(),
                "accounts": self.account_queue.qsize(),
                "alerts": self.alert_queue.qsize()
            }
        }
        
        if self.monitor:
            status.update(self.monitor.get_monitoring_status())
        
        return status
    
    def get_recent_transactions(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent transactions from the queue"""
        transactions = []
        try:
            while not self.transaction_queue.empty() and len(transactions) < limit:
                transaction = self.transaction_queue.get_nowait()
                transactions.append({
                    "signature": transaction.signature,
                    "status": transaction.status,
                    "fee": transaction.fee,
                    "timestamp": transaction.timestamp,
                    "accounts_count": len(transaction.accounts),
                    "programs_count": len(transaction.programs)
                })
        except Exception as e:
            logger.error(f"Error getting recent transactions: {e}")
        
        return transactions
    
    def get_recent_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent alerts from the queue"""
        alerts = []
        try:
            while not self.alert_queue.empty() and len(alerts) < limit:
                alert = self.alert_queue.get_nowait()
                alerts.append(alert)
        except Exception as e:
            logger.error(f"Error getting recent alerts: {e}")
        
        return alerts

# Flask application integration
def create_helius_app(api_key: str, network: NetworkType = NetworkType.MAINNET):
    """Create Flask app with Helius integration"""
    app = Flask(__name__)
    CORS(app)
    
    # Initialize Helius integration
    helius_integration = HeliusSentryIntegration(api_key, network)
    
    @app.route('/api/helius/status', methods=['GET'])
    def get_status():
        """Get monitoring status"""
        return jsonify(helius_integration.get_monitoring_status())
    
    @app.route('/api/helius/start', methods=['POST'])
    def start_monitoring():
        """Start monitoring service"""
        try:
            helius_integration.start_monitoring()
            return jsonify({"status": "success", "message": "Monitoring started"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    @app.route('/api/helius/stop', methods=['POST'])
    def stop_monitoring():
        """Stop monitoring service"""
        try:
            helius_integration.stop_monitoring()
            return jsonify({"status": "success", "message": "Monitoring stopped"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    @app.route('/api/helius/addresses', methods=['GET', 'POST', 'DELETE'])
    def manage_addresses():
        """Manage monitored addresses"""
        if request.method == 'GET':
            return jsonify({
                "monitored_addresses": helius_integration.monitored_addresses
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            address = data.get('address')
            if address:
                helius_integration.add_monitored_address(address)
                return jsonify({"status": "success", "message": f"Added {address}"})
            return jsonify({"status": "error", "message": "Address required"}), 400
        
        elif request.method == 'DELETE':
            data = request.get_json()
            address = data.get('address')
            if address:
                helius_integration.remove_monitored_address(address)
                return jsonify({"status": "success", "message": f"Removed {address}"})
            return jsonify({"status": "error", "message": "Address required"}), 400
    
    @app.route('/api/helius/programs', methods=['GET', 'POST'])
    def manage_programs():
        """Manage monitored programs"""
        if request.method == 'GET':
            return jsonify({
                "monitored_programs": helius_integration.monitored_programs
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            program_id = data.get('program_id')
            if program_id:
                helius_integration.add_monitored_program(program_id)
                return jsonify({"status": "success", "message": f"Added {program_id}"})
            return jsonify({"status": "error", "message": "Program ID required"}), 400
    
    @app.route('/api/helius/transactions', methods=['GET'])
    def get_transactions():
        """Get recent transactions"""
        limit = request.args.get('limit', 100, type=int)
        transactions = helius_integration.get_recent_transactions(limit)
        return jsonify({
            "transactions": transactions,
            "count": len(transactions)
        })
    
    @app.route('/api/helius/alerts', methods=['GET'])
    def get_alerts():
        """Get recent alerts"""
        limit = request.args.get('limit', 50, type=int)
        alerts = helius_integration.get_recent_alerts(limit)
        return jsonify({
            "alerts": alerts,
            "count": len(alerts)
        })
    
    @app.route('/api/helius/analyze', methods=['POST'])
    def analyze_address():
        """Analyze a specific address"""
        data = request.get_json()
        address = data.get('address')
        
        if not address:
            return jsonify({"status": "error", "message": "Address required"}), 400
        
        try:
            # This would integrate with the existing threat analysis
            # For now, return a basic analysis
            analysis = {
                "address": address,
                "risk_level": "UNKNOWN",
                "risk_score": 0.0,
                "monitoring_status": "not_monitored",
                "last_analysis": datetime.utcnow().isoformat()
            }
            
            if address in helius_integration.monitored_addresses:
                analysis["monitoring_status"] = "monitored"
                analysis["risk_level"] = "LOW"
                analysis["risk_score"] = 0.1
            
            return jsonify(analysis)
            
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500
    
    return app, helius_integration

if __name__ == "__main__":
    # Example usage
    api_key = os.getenv("HELIUS_API_KEY")
    if not api_key:
        print("Please set HELIUS_API_KEY environment variable")
        exit(1)
    
    app, integration = create_helius_app(api_key, NetworkType.MAINNET)
    
    # Start monitoring
    integration.start_monitoring()
    
    # Run Flask app
    app.run(debug=True, host='0.0.0.0', port=5001)
