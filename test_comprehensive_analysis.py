#!/usr/bin/env python3
"""
Test script for the new comprehensive financial analysis features
"""

import requests
import json
from datetime import datetime

def test_comprehensive_analysis():
    """Test the new comprehensive financial analysis endpoint"""
    
    base_url = "http://localhost:8001/api"
    test_symbols = ["AAPL", "TSLA", "MSFT"]
    
    print("🔍 Testing Comprehensive Financial Analysis")
    print("=" * 50)
    
    for symbol in test_symbols:
        print(f"\n📊 Analyzing {symbol}...")
        
        try:
            # Test comprehensive analysis endpoint
            response = requests.get(f"{base_url}/comprehensive-analysis/{symbol}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Extract key information
                analysis_summary = data.get('analysis_summary', {})
                financial_analysis = data.get('financial_analysis', {})
                
                print(f"✅ {symbol} Analysis Complete")
                print(f"   Investment Grade: {analysis_summary.get('investment_grade', 'N/A')}")
                print(f"   Growth Outlook: {analysis_summary.get('growth_outlook', 'N/A')}")
                print(f"   Risk Level: {analysis_summary.get('risk_level', 'N/A')}")
                print(f"   Next Quarter: {analysis_summary.get('next_quarter_outlook', 'N/A')}")
                
                # Show PE analysis
                pe_data = financial_analysis.get('valuation_metrics', {}).get('pe_ratio', {})
                if pe_data.get('value'):
                    print(f"   PE Ratio: {pe_data.get('value')} ({pe_data.get('status')})")
                
                # Show key strengths
                strengths = analysis_summary.get('key_strengths', [])
                if strengths:
                    print(f"   Key Strengths: {', '.join(strengths)}")
                
                print(f"   Investment Thesis: {analysis_summary.get('investment_thesis', 'N/A')}")
                
            else:
                print(f"❌ Error analyzing {symbol}: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Exception analyzing {symbol}: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Testing Backward Compatibility")
    
    # Test that existing endpoint still works
    try:
        response = requests.post(f"{base_url}/analyze-stock", 
                               json={"symbol": "AAPL"})
        
        if response.status_code == 200:
            data = response.json()
            fundamental = data.get('fundamental_analysis', {})
            
            print("✅ Backward compatibility maintained")
            print(f"   Traditional format: PE={fundamental.get('pe_ratio')}, "
                  f"Growth={fundamental.get('growth_potential')}")
            
            # Check if comprehensive analysis is included
            if 'comprehensive_analysis' in fundamental:
                print("✅ Enhanced data available in traditional endpoint")
            else:
                print("⚠️  Enhanced data not found in traditional endpoint")
                
        else:
            print(f"❌ Backward compatibility test failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Backward compatibility test exception: {e}")

if __name__ == "__main__":
    test_comprehensive_analysis()