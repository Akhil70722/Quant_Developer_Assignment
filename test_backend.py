#!/usr/bin/env python
"""
Quick test script to verify backend is running and accessible.
"""
import requests
import sys

BACKEND_URL = "http://localhost:8000"

def test_backend():
    """Test if backend is accessible."""
    print("Testing backend connection...")
    print(f"Backend URL: {BACKEND_URL}\n")
    
    # Test 1: Health check
    try:
        response = requests.get(f"{BACKEND_URL}/api/", timeout=5)
        if response.status_code == 200:
            print("✓ Health check passed")
            print(f"  Response: {response.json()}")
        else:
            print(f"✗ Health check failed: Status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to backend")
        print("  Make sure Django server is running:")
        print("    cd backend")
        print("    python manage.py runserver")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False
    
    # Test 2: Check ingestion endpoint
    try:
        response = requests.post(
            f"{BACKEND_URL}/api/ingestion/start/",
            json={"symbols": ["BTCUSDT", "ETHUSDT"]},
            timeout=5
        )
        if response.status_code == 200:
            print("✓ Ingestion endpoint accessible")
            print(f"  Response: {response.json()}")
        else:
            print(f"✗ Ingestion endpoint error: Status {response.status_code}")
    except Exception as e:
        print(f"✗ Ingestion endpoint error: {e}")
    
    print("\n✓ Backend is running and accessible!")
    return True

if __name__ == "__main__":
    success = test_backend()
    sys.exit(0 if success else 1)


