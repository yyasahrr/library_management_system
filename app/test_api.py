import requests
import json

BASE_URL = "http://localhost:8000"

def test_api():
    print("Testing Library Management System API")
    print("=" * 50)
    
    # 1. Register a new user
    print("\n1. Registering a new user...")
    register_data = {
        "full_name": "Test User",
        "email": "test@example.com",
        "password": "TestPass123!"
    }
    
    response = requests.post(f"{BASE_URL}/auth/register", json=register_data)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    # 2. Login
    print("\n2. Logging in...")
    login_data = {
        "email": "test@example.com",
        "password": "TestPass123!"
    }
    
    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    if response.status_code == 200:
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("Login successful!")
    else:
        print(f"Login failed: {response.json()}")
        return
    
    # 3. Get user info
    print("\n3. Getting user info...")
    response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
    print(f"Status: {response.status_code}")
    print(f"User: {response.json()}")
    
    # 4. List books
    print("\n4. Listing books...")
    response = requests.get(f"{BASE_URL}/books", headers=headers, params={"page": 1, "size": 5})
    print(f"Status: {response.status_code}")
    books = response.json()
    print(f"Total books: {books['total']}")
    
    # 5. Get book details (if books exist)
    if books["items"]:
        book_id = books["items"][0]["id"]
        print(f"\n5. Getting details for book {book_id}...")
        response = requests.get(f"{BASE_URL}/books/{book_id}", headers=headers)
        print(f"Status: {response.status_code}")
        book_details = response.json()
        print(f"Title: {book_details['title']}")
        print(f"Available copies: {book_details['availability']['available_copies']}")
    
    print("\n" + "=" * 50)
    print("API Test Completed!")
    print(f"\nYou can now visit:")
    print(f"- API Docs: {BASE_URL}/docs")
    print(f"- Health Check: {BASE_URL}/health")

if __name__ == "__main__":
    test_api()