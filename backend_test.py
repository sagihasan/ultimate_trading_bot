import requests
import sys
import json
from datetime import datetime
import time

class TradingBotAPITester:
    def __init__(self, base_url="https://smart-trade-helper-2.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = self.session.get(url, timeout=timeout)
            elif method == 'POST':
                response = self.session.post(url, json=data, timeout=timeout)
            
            success = response.status_code == expected_status
            
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'List with ' + str(len(response_data)) + ' items'}")
                    return True, response_data
                except:
                    return True, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                self.failed_tests.append({
                    'test': name,
                    'expected': expected_status,
                    'actual': response.status_code,
                    'response': response.text[:500]
                })
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Timeout after {timeout}s")
            self.failed_tests.append({
                'test': name,
                'error': f'Timeout after {timeout}s'
            })
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.failed_tests.append({
                'test': name,
                'error': str(e)
            })
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API", "GET", "", 200)

    def test_market_overview(self):
        """Test market overview endpoint"""
        success, data = self.run_test("Market Overview", "GET", "market-overview", 200)
        if success and isinstance(data, dict):
            required_keys = ['market_indices', 'market_sentiment', 'timestamp']
            missing_keys = [key for key in required_keys if key not in data]
            if missing_keys:
                print(f"⚠️  Warning: Missing keys in response: {missing_keys}")
            else:
                print(f"   Market sentiment: {data.get('market_sentiment', 'N/A')}")
                indices = data.get('market_indices', {})
                print(f"   Market indices count: {len(indices)}")
        return success

    def test_trading_signals(self):
        """Test trading signals endpoint"""
        success, data = self.run_test("Trading Signals", "GET", "trading-signals", 200)
        if success and isinstance(data, list):
            print(f"   Found {len(data)} trading signals")
            if len(data) > 0:
                signal = data[0]
                required_fields = ['symbol', 'signal_type', 'entry_price', 'stop_loss', 'take_profit']
                missing_fields = [field for field in required_fields if field not in signal]
                if missing_fields:
                    print(f"⚠️  Warning: Missing fields in signal: {missing_fields}")
                else:
                    print(f"   Latest signal: {signal.get('symbol')} - {signal.get('signal_type')}")
        return success

    def test_analyze_stock(self, symbol="AAPL"):
        """Test stock analysis endpoint"""
        print(f"   Analyzing symbol: {symbol}")
        success, data = self.run_test(
            f"Analyze Stock ({symbol})", 
            "POST", 
            "analyze-stock", 
            200, 
            {"symbol": symbol},
            timeout=60  # Longer timeout for AI analysis
        )
        
        if success and isinstance(data, dict):
            required_keys = ['symbol', 'current_price', 'technical_indicators', 'ai_analysis', 'trading_recommendation']
            missing_keys = [key for key in required_keys if key not in data]
            if missing_keys:
                print(f"⚠️  Warning: Missing keys in analysis: {missing_keys}")
            else:
                print(f"   Symbol: {data.get('symbol')}")
                print(f"   Current price: ${data.get('current_price', 0):.2f}")
                print(f"   AI analysis length: {len(data.get('ai_analysis', ''))}")
                
                # Check technical indicators
                tech_indicators = data.get('technical_indicators', {})
                indicator_keys = ['rsi', 'macd', 'sma_20', 'sma_50']
                available_indicators = [key for key in indicator_keys if key in tech_indicators and tech_indicators[key] is not None]
                print(f"   Available indicators: {available_indicators}")
                
                # Check trading recommendation
                recommendation = data.get('trading_recommendation', {})
                if recommendation:
                    print(f"   Trading signal: {recommendation.get('signal_type')} - Confidence: {recommendation.get('confidence_score', 0)*100:.0f}%")
        
        return success

    def test_market_scan(self):
        """Test market scan endpoint"""
        test_symbols = ["AAPL", "MSFT", "GOOGL"]
        print(f"   Scanning symbols: {test_symbols}")
        success, data = self.run_test(
            "Market Scan", 
            "POST", 
            "market-scan", 
            200, 
            {"symbols": test_symbols},
            timeout=120  # Longer timeout for multiple stock analysis
        )
        
        if success and isinstance(data, list):
            print(f"   Scanned {len(data)} stocks successfully")
            for stock in data:
                if isinstance(stock, dict):
                    symbol = stock.get('symbol', 'Unknown')
                    price = stock.get('current_price', 0)
                    signal = stock.get('trading_recommendation', {}).get('signal_type', 'N/A')
                    print(f"     {symbol}: ${price:.2f} - {signal}")
        
        return success

    def test_invalid_stock(self):
        """Test analysis with invalid stock symbol"""
        success, data = self.run_test(
            "Invalid Stock Analysis", 
            "POST", 
            "analyze-stock", 
            404, 
            {"symbol": "INVALIDSTOCK123"},
            timeout=30
        )
        return success

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Trading Bot API Tests")
        print("=" * 50)
        
        # Test basic connectivity
        print("\n📡 Testing Basic Connectivity...")
        self.test_root_endpoint()
        
        # Test market data endpoints
        print("\n📊 Testing Market Data Endpoints...")
        self.test_market_overview()
        self.test_trading_signals()
        
        # Test stock analysis
        print("\n🔍 Testing Stock Analysis...")
        self.test_analyze_stock("AAPL")
        time.sleep(2)  # Brief pause between AI calls
        self.test_analyze_stock("MSFT")
        
        # Test market scan
        print("\n🌐 Testing Market Scan...")
        self.test_market_scan()
        
        # Test error handling
        print("\n⚠️  Testing Error Handling...")
        self.test_invalid_stock()
        
        # Print final results
        print("\n" + "=" * 50)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 50)
        print(f"✅ Tests passed: {self.tests_passed}/{self.tests_run}")
        print(f"❌ Tests failed: {len(self.failed_tests)}")
        
        if self.failed_tests:
            print("\n🔍 FAILED TESTS DETAILS:")
            for i, failure in enumerate(self.failed_tests, 1):
                print(f"\n{i}. {failure['test']}")
                if 'expected' in failure:
                    print(f"   Expected: {failure['expected']}, Got: {failure['actual']}")
                if 'error' in failure:
                    print(f"   Error: {failure['error']}")
                if 'response' in failure:
                    print(f"   Response: {failure['response'][:200]}...")
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"\n🎯 Success Rate: {success_rate:.1f}%")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    tester = TradingBotAPITester()
    
    try:
        success = tester.run_all_tests()
        return 0 if success else 1
    except KeyboardInterrupt:
        print("\n\n⏹️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\n💥 Unexpected error during testing: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())