#!/usr/bin/env python3
"""
Comprehensive backend API testing for Trading Forecast Application
Tests all endpoints: analyze, watchlist, signals, pine-script
"""

import requests
import sys
import json
import time
from datetime import datetime

class TradingAPITester:
    def __init__(self, base_url="https://crypto-forecast-38.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })

    def test_api_health(self):
        """Test basic API health"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                data = response.json()
                details += f", Message: {data.get('message', 'N/A')}"
            self.log_test("API Health Check", success, details)
            return success
        except Exception as e:
            self.log_test("API Health Check", False, str(e))
            return False

    def test_analyze_crypto(self):
        """Test crypto analysis (BTC)"""
        try:
            payload = {
                "symbol": "BTC",
                "asset_type": "crypto"
            }
            response = requests.post(f"{self.api_url}/analyze", json=payload, timeout=30)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                required_fields = ['symbol', 'direction', 'entry_price', 'stop_loss', 'take_profit_1', 'indicators', 'ai_prediction']
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    success = False
                    details = f"Missing fields: {missing_fields}"
                else:
                    details = f"Direction: {data['direction']}, Entry: ${data['entry_price']}, Confidence: {data.get('confidence', 'N/A')}"
            else:
                details = f"Status: {response.status_code}, Error: {response.text[:200]}"
            
            self.log_test("Analyze BTC (Crypto)", success, details)
            return success, response.json() if success else None
        except Exception as e:
            self.log_test("Analyze BTC (Crypto)", False, str(e))
            return False, None

    def test_analyze_stock(self):
        """Test stock analysis (AAPL)"""
        try:
            payload = {
                "symbol": "AAPL",
                "asset_type": "stock"
            }
            response = requests.post(f"{self.api_url}/analyze", json=payload, timeout=30)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                required_fields = ['symbol', 'direction', 'entry_price', 'indicators']
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    success = False
                    details = f"Missing fields: {missing_fields}"
                else:
                    details = f"Direction: {data['direction']}, Entry: ${data['entry_price']}"
            else:
                details = f"Status: {response.status_code}, Error: {response.text[:200]}"
            
            self.log_test("Analyze AAPL (Stock)", success, details)
            return success, response.json() if success else None
        except Exception as e:
            self.log_test("Analyze AAPL (Stock)", False, str(e))
            return False, None

    def test_watchlist_operations(self):
        """Test watchlist add, get, and remove operations"""
        # Test adding to watchlist
        try:
            payload = {
                "symbol": "ETH",
                "asset_type": "crypto"
            }
            response = requests.post(f"{self.api_url}/watchlist", json=payload, timeout=10)
            add_success = response.status_code == 200
            
            if add_success:
                data = response.json()
                details = f"Added {data['symbol']} ({data['asset_type']})"
            else:
                details = f"Status: {response.status_code}, Error: {response.text[:100]}"
            
            self.log_test("Add to Watchlist", add_success, details)
        except Exception as e:
            self.log_test("Add to Watchlist", False, str(e))
            add_success = False

        # Test getting watchlist
        try:
            response = requests.get(f"{self.api_url}/watchlist", timeout=10)
            get_success = response.status_code == 200
            
            if get_success:
                data = response.json()
                details = f"Retrieved {len(data)} items"
            else:
                details = f"Status: {response.status_code}"
            
            self.log_test("Get Watchlist", get_success, details)
        except Exception as e:
            self.log_test("Get Watchlist", False, str(e))
            get_success = False

        # Test removing from watchlist
        try:
            response = requests.delete(f"{self.api_url}/watchlist/ETH/crypto", timeout=10)
            remove_success = response.status_code == 200
            
            if remove_success:
                details = "Successfully removed ETH"
            else:
                details = f"Status: {response.status_code}, Error: {response.text[:100]}"
            
            self.log_test("Remove from Watchlist", remove_success, details)
        except Exception as e:
            self.log_test("Remove from Watchlist", False, str(e))
            remove_success = False

        return add_success and get_success and remove_success

    def test_signals_endpoint(self):
        """Test getting signals for a symbol"""
        try:
            response = requests.get(f"{self.api_url}/signals/BTC", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"Retrieved {len(data)} signals"
            else:
                details = f"Status: {response.status_code}, Error: {response.text[:100]}"
            
            self.log_test("Get Signals", success, details)
            return success
        except Exception as e:
            self.log_test("Get Signals", False, str(e))
            return False

    def test_pine_script_generation(self):
        """Test Pine Script generation"""
        try:
            response = requests.get(f"{self.api_url}/pine-script/BTC", timeout=15)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                pine_script = data.get('pine_script', '')
                if pine_script and '//@version=5' in pine_script:
                    details = f"Generated Pine Script ({len(pine_script)} chars)"
                else:
                    success = False
                    details = "Invalid Pine Script format"
            else:
                details = f"Status: {response.status_code}, Error: {response.text[:100]}"
            
            self.log_test("Pine Script Generation", success, details)
            return success
        except Exception as e:
            self.log_test("Pine Script Generation", False, str(e))
            return False

    def test_technical_indicators(self, signal_data):
        """Test technical indicators in signal data"""
        if not signal_data or 'indicators' not in signal_data:
            self.log_test("Technical Indicators", False, "No indicators data")
            return False

        indicators = signal_data['indicators']
        required_indicators = ['rsi', 'macd', 'bollinger_bands', 'ema', 'volume', 'support_resistance']
        missing_indicators = [ind for ind in required_indicators if ind not in indicators]
        
        if missing_indicators:
            self.log_test("Technical Indicators", False, f"Missing: {missing_indicators}")
            return False

        # Check RSI value range
        rsi = indicators.get('rsi', 0)
        if not (0 <= rsi <= 100):
            self.log_test("Technical Indicators", False, f"Invalid RSI: {rsi}")
            return False

        # Check MACD structure
        macd = indicators.get('macd', {})
        if not all(key in macd for key in ['macd', 'signal', 'histogram']):
            self.log_test("Technical Indicators", False, "Invalid MACD structure")
            return False

        self.log_test("Technical Indicators", True, f"RSI: {rsi}, MACD: {macd['histogram']}")
        return True

    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting Trading API Tests...")
        print(f"Testing against: {self.base_url}")
        print("=" * 60)

        # Test API health first
        if not self.test_api_health():
            print("❌ API is not accessible. Stopping tests.")
            return False

        # Test crypto analysis
        crypto_success, crypto_data = self.test_analyze_crypto()
        
        # Test stock analysis  
        stock_success, stock_data = self.test_analyze_stock()

        # Test technical indicators if we have data
        if crypto_data:
            self.test_technical_indicators(crypto_data)

        # Test watchlist operations
        self.test_watchlist_operations()

        # Test signals endpoint
        self.test_signals_endpoint()

        # Test Pine Script generation
        self.test_pine_script_generation()

        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return False

def main():
    tester = TradingAPITester()
    success = tester.run_all_tests()
    
    # Save test results
    with open('/app/test_reports/backend_test_results.json', 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'total_tests': tester.tests_run,
            'passed_tests': tester.tests_passed,
            'success_rate': tester.tests_passed / tester.tests_run if tester.tests_run > 0 else 0,
            'results': tester.test_results
        }, f, indent=2)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())