import requests
import json
import random
import time
import threading

# Config
BASE_URL = "http://localhost:5001"
BOOKING_URL = "http://localhost:5002"
SEARCH_URL = "http://localhost:5003"
KEYCLOAK_URL = "http://localhost:8080"
CLIENT_ID = "booking-client"
CLIENT_SECRET = "BsIbj4inNwNVZm3x1PDKFPJwb5MsrQLG"

def get_token(username, password):
    print(f"\nGetting token for {username}...")
    
    url = f"{KEYCLOAK_URL}/realms/booking-realm/protocol/openid-connect/token"
    data = {
        'grant_type': 'password',
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'username': username,
        'password': password,
        'scope': 'openid profile email'
    }
    
    response = requests.post(url, data=data)
    
    if response.status_code == 200:
        token = response.json()['access_token']
        print(f"Got token: {token[:50]}...")
        return token
    else:
        print(f"Failed to get token: {response.status_code}")
        print(response.text)
        return None

# ====================================================

def test_get_profile(token):
    print("\nTesting GET /auth/profile...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{BASE_URL}/auth/profile/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Profile: {data}")
        return data
    else:
        print(f"Failed: {response.text}")
        return None

def test_update_profile(token, username, email):
    print("\nTesting PUT /auth/profile/...")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    data = {
        'update_type': 'profile',
        'username': username,
        'email': email
    }

    response = requests.put(f"{BASE_URL}/auth/profile", headers=headers, json=data) 
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"Updated Profile: {data}")
        return data
    else:
        print(f"Failed: {response.text}")
        return None



 #

# ====================================================

def test_list_studios():
    print("\nTesting GET /studios/ (no auth)...")
    
    response = requests.get(f"{BASE_URL}/studios/")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Found {len(data['studios'])} studios")
        return data['studios']
    else:
        print(f"Failed: {response.text}")
        return None

def test_create_studio(token):
    print("\nTesting POST /studios/create...")
    
    headers = {'Authorization': f'Bearer {token}'}
    data = {
        'name': 'Test Studio from Script',
        'description': 'Created by simple test script',
        'address': '123 Test Street',
        'city': 'Bucharest',
        'price_per_hour': 150.0,
        'is_active': 'on'
    }
    
    response = requests.post(f"{BASE_URL}/studios/create/", headers=headers, data=data)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 201:
        result = response.json()
        studio_id = result['studio']['id']
        print(f"Created studio ID: {studio_id}")
        print(f"  Name: {result['studio']['name']}")
        return studio_id
    else:
        print(f"Failed: {response.text}")
        return None

def test_get_studio(token, studio_id):
    print(f"\nTesting GET /studios/{studio_id}...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{BASE_URL}/studios/{studio_id}/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Studio: {data['studio']['name']}")
        print(f"  Equipment count: {len(data['equipment'])}")
        return data
    else:
        print(f"Failed: {response.text}")
        return None

def test_update_studio(token, studio_id):
    print(f"\nTesting PUT /studios/{studio_id}/update...")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    data = {
        'name': 'Updated Studio Name',
        'description': 'Updated via script',
        'address': '123 Test Street',
        'city': 'Bucharest',
        'price_per_hour': 200.0,
        'is_active': True
    }
    
    response = requests.put(
        f"{BASE_URL}/studios/{studio_id}/update/",
        headers=headers,
        json=data
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Updated: {result['studio']['name']}")
        print(f"  New price: {result['studio']['price_per_hour']}")
        return result
    else:
        print(f"Failed: {response.text}")
        return None

def test_delete_studio(token, studio_id):
    print(f"\nTesting DELETE /studios/{studio_id}/delete...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.delete(f"{BASE_URL}/studios/{studio_id}/delete/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Deleted: {result['deleted']['studio_name']}")
        return True
    else:
        print(f"Failed: {response.text}")
        return False

def test_studio_availability(studio_id, start_time, end_time):
    print(f"\nTesting GET /studios/{studio_id}/availability...")
    
    params = {
        'start_time': start_time,
        'end_time': end_time
    }
    response = requests.get(f"{BASE_URL}/studios/{studio_id}/availability/", params=params)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        availability = data['is_available']
        status = "available" if availability else "not available"
        print(f"Studio {studio_id} is {status} from {start_time} to {end_time}")
        return availability
    else:
        print(f"Failed: {response.text}")
        return None

def test_owned_studios(token):
    print("\nTesting GET /studios/owned/...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{BASE_URL}/studios/owned/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        studios = data['studios']
        print(f"Found {len(studios)} owned studios")
        for studio in studios:
            print(f"  Studio ID: {studio['id']}, Name: {studio['name']}")
        return studios
    else:
        print(f"Failed: {response.text}")
        return None

def test_studio_equipment(token, studio_id):
    print(f"\nTesting GET /studios/{studio_id}/equipment/...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{BASE_URL}/studios/{studio_id}/equipment/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        equipment = data['equipment']
        print(f"Found {len(equipment)} equipment items in studio {studio_id}")
        for eq in equipment:
            print(f"  Equipment ID: {eq['id']}, Name: {eq['name']}, Available: {eq['is_available']}")
        return equipment
    else:
        print(f"Failed: {response.text}")
        return None

def test_studio_workflow():
    """Test studio creation, update, retrieval, and deletion workflow"""
    
    owner_token = get_token('testowner', 'test123')
    if not owner_token:
        print("Failed to authenticate as owner")
        return
    
    studio_id = test_create_studio(owner_token)
    if not studio_id:
        print("Failed to create studio")
        return
    print(60*"=")
    test_get_studio(owner_token, studio_id)
    print(60*"=")
    test_update_studio(owner_token, studio_id)
    print(60*"=")
    test_get_studio(owner_token, studio_id)
    print(60*"=")
    test_studio_equipment(owner_token, studio_id)
    print(60*"=")
    test_delete_studio(owner_token, studio_id)
    print(60*"=")

# ====================================================

def test_create_equipment(studio_id):   
    print(f"\nTesting POST /equipment/create...")

    token = get_token('testowner', 'test123')

    headers = {'Authorization': f'Bearer {token}'}
    data = {
        'studio_id': studio_id,
        'name': 'Test Guitar',
        'type': 'Electric Guitar',
        'brand': 'Fender',
        'description': 'Test equipment',
        'price_per_hour': 25.0,
        'is_available': 'on'
    }
    
    response = requests.post(f"{BASE_URL}/equipment/create/", headers=headers, data=data)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 201:
        result = response.json()
        equipment_id = result['equipment']['id']
        print(f"Created equipment ID: {equipment_id}")
        print(f"  Name: {result['equipment']['name']}")
        return equipment_id
    else:
        print(f"Failed: {response.text}")
        return None

def test_get_equipment(token, equipment_id):
    print(f"\nTesting GET /equipment/{equipment_id}/...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{BASE_URL}/equipment/{equipment_id}/", headers=headers)
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"Equipment: {data['equipment']['name']}")
        return data
    else:
        print(f"Failed: {response.text}")
        return None

def test_update_equipment(token, equipment_id):
    print(f"\nTesting PUT /equipment/{equipment_id}/update...")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    data = {
        'name': 'Updated Guitar Name',
        'type': 'Electric Guitar',
        'brand': 'Gibson',
        'description': 'Updated via script',
        'price_per_hour': 30.0,
        'is_available': True
    }

    response = requests.put(
        f"{BASE_URL}/equipment/{equipment_id}/update/",
        headers=headers,
        json=data
    )   

    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Updated: {result['equipment']['name']}")
        print(f"  New price: {result['equipment']['price_per_hour']}")
        return result
    else:
        print(f"Failed: {response.text}")
        return None

def test_delete_equipment(token, equipment_id):
    print(f"\nTesting DELETE /equipment/{equipment_id}/delete...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.delete(f"{BASE_URL}/equipment/{equipment_id}/delete/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Deleted: {result['deleted']['equipment_name']}")
        return True
    else:
        print(f"Failed: {response.text}")
        return False

def test_equipement_availability(equipment_id, start_time, end_time):
    print(f"\nTesting GET /equipment/{equipment_id}/availability...")
    
    params = {
        'start_time': start_time,
        'end_time': end_time
    }
    response = requests.get(f"{BASE_URL}/equipment/{equipment_id}/availability/", params=params)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        availability = data['is_available']
        status = "available" if availability else "not available"
        print(f"Equipment {equipment_id} is {status} from {start_time} to {end_time}")
        return availability
    else:
        print(f"Failed: {response.text}")
        return None
    
def test_equipment_workflow():
    """Test equipment creation, update, retrieval, and deletion workflow"""
    
    owner_token = get_token('testowner', 'test123')
    if not owner_token:
        print("Failed to authenticate as owner")
        return
    
    studios = test_owned_studios(owner_token)
    if not studios or len(studios) == 0:
        print("No owned studios found. Please create a studio first.")
        return
    studio_id = studios[0]['id']
    equipment_id = test_create_equipment(studio_id)
    if not equipment_id:
        print("Failed to create equipment")
        return
    print(60*"=")
    test_get_equipment(owner_token, equipment_id)
    print(60*"=")
    test_update_equipment(owner_token, equipment_id)
    print(60*"=")
    test_get_equipment(owner_token, equipment_id)
    print(60*"=")
    test_delete_equipment(owner_token, equipment_id)
    print(60*"=")

# =====================================================

def test_create_single_booking(token, studio_id):
    """Create a single booking for testing"""
    print(f"\nTesting single booking creation...")
    
    headers = {'Authorization': f'Bearer {token}'}
    booking_data = {
        'studio_id': studio_id,
        'start_time': '2026-04-25T14:00:00',
        'end_time': '2026-04-25T16:00:00'
    }
    
    response = requests.post(
        f"{BOOKING_URL}/bookings/create/",
        headers=headers,
        data=booking_data
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 201:
        result = response.json()
        print(f"  Booking created successfully!")
        print(f"  Booking ID: {result['booking']['id']}")
        print(f"  Studio: {result['booking']['studio']['name']}")
        print(f"  Time: {result['booking']['start_time']} to {result['booking']['end_time']}")
        print(f"  Total Price: ${result['booking']['total_price']}")
        print(f"  Status: {result['booking']['status']}")
        return result['booking']['id']
    else:
        print(f"  Failed to create booking")
        print(f"  Response: {response.text}")
        return None

def test_get_booking_details(token, booking_id):
    """Get details of a specific booking"""
    print(f"\nTesting GET /bookings/{booking_id}...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{BOOKING_URL}/bookings/{booking_id}/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        booking = data['booking']
        print(f"  Booking found!")
        print(f"  ID: {booking['id']}")
        print(f"  Studio: {booking['studio']['name']}")
        print(f"  Client: {booking['client']['username']}")
        print(f"  Time: {booking['start_time']} to {booking['end_time']}")
        print(f"  Price: ${booking['total_price']}")
        print(f"  Status: {booking['status']}")
        return data
    else:
        print(f"  Failed to get booking")
        print(f"  Response: {response.text}")
        return None

def test_list_bookings(token):
    """List all bookings for current user"""
    print(f"\nTesting GET /bookings/ (list my bookings)...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f"{BOOKING_URL}/bookings/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        bookings = data['bookings']
        print(f"  Found {len(bookings)} booking(s)")
        
        for booking in bookings:
            print(f"\n  Booking #{booking['id']}:")
            print(f"    Studio: {booking['studio']['name']}")
            print(f"    Time: {booking['start_time']} to {booking['end_time']}")
            print(f"    Price: ${booking['total_price']}")
            print(f"    Status: {booking['status']}")
        
        return bookings
    else:
        print(f"  Failed to list bookings")
        print(f"  Response: {response.text}")
        return None

def test_single_booking():
    """Test booking scenario: Single user creates a booking and verifies it"""

    token = get_token('testclient', 'test123')
    if not token:
        print("Failed to authenticate")
        return
    
    studios = test_list_studios()
    if not studios or len(studios) == 0:
        print("No studios available. Please create a studio first.")
        return

    studio_id = studios[0]['id']
    print(f"Using studio: {studios[0]['name']} (ID: {studio_id})")

    booking_id = test_create_single_booking(token, studio_id)
    if not booking_id:
        print("Failed to create booking")
        return
    
    print(60*"=")
    test_get_booking_details(token, booking_id)
    print(60*"=")
    test_list_bookings(token)
    print(60*"=")

def test_delete_booking(token, booking_id):
    """Delete a specific booking"""
    print(f"\nTesting DELETE /bookings/{booking_id}/delete...")
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.delete(f"{BOOKING_URL}/bookings/{booking_id}/delete/", headers=headers)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"  Deleted booking ID: {result['deleted']['booking_id']}")
        return True
    else:
        print(f"  Failed to delete booking")
        print(f"  Response: {response.text}")
        return False

def test_concurrent_booking():
    """Test booking scenario: First user starts booking, second tries while it's processing"""
    
    client1_token = get_token('testclient', 'test123')
    client2_token = get_token('testclient2', 'test123')
    
    studios = test_list_studios()
    studio_id = studios[0]['id']
    
    booking_data = {
        'studio_id': studio_id,
        'start_time': '2026-03-15T14:00:00',
        'end_time': '2026-03-15T16:00:00'
    }
    
    results = {'client1': None, 'client2': None}
    
    def client1_books():
        headers = {'Authorization': f'Bearer {client1_token}'}
        print("\n[Client 1] Starting booking...")
        response = requests.post(
            f"{BOOKING_URL}/bookings/create/",
            headers=headers,
            data=booking_data
        )
        results['client1'] = {'status': response.status_code, 'json': response.json()}
        print(f"[Client 1] Completed: {response.status_code}\nResponse: {response.json()}")
    
    def client2_books():
        time.sleep(5) 
        headers = {'Authorization': f'Bearer {client2_token}'}
        print("[Client 2] Attempting to book...")
        response = requests.post(
            f"{BOOKING_URL}/bookings/create/",
            headers=headers,
            data=booking_data
        )
        results['client2'] = {'status': response.status_code, 'json': response.json()}
        print(f"[Client 2] Completed: {response.status_code}\nResponse: {response.json()}")
    
    thread1 = threading.Thread(target=client1_books)
    thread2 = threading.Thread(target=client2_books)
    
    thread1.start()
    thread2.start()
    
    thread1.join()
    thread2.join()

# =====================================================

def main():
    pass

if __name__ == "__main__":
    main()