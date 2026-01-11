import requests
import json
from concurrent.futures import ThreadPoolExecutor

# Config
BASE_URL = "http://localhost:5001"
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


def test_create_equipment(token, studio_id):
    print(f"\nTesting POST /equipment/create...")
    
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


def test_concurrent_bookings(token, studio_id, num_attempts=5):
    print(f"\nTesting concurrent bookings ({num_attempts} simultaneous attempts)...")
    
    booking_data = {
        'studio_id': studio_id,
        'start_time': '2025-01-25T10:00:00',
        'end_time': '2025-01-25T12:00:00'
    }
    
    def attempt_booking(attempt_num):
        headers = {'Authorization': f'Bearer {token}'}
        response = requests.post(
            f"{BASE_URL}/bookings/create/",
            headers=headers,
            data=booking_data
        )
        return {
            'attempt': attempt_num,
            'status': response.status_code,
            'success': response.status_code == 201
        }
    
    # Launch concurrent requests
    with ThreadPoolExecutor(max_workers=num_attempts) as executor:
        results = list(executor.map(attempt_booking, range(num_attempts)))
    
    # Count results
    successes = sum(1 for r in results if r['success'])
    conflicts = sum(1 for r in results if r['status'] == 409)
    
    print(f"\nResults:")
    print(f"Successful: {successes}")
    print(f"Conflicts: {conflicts}")
    print(f"Other: {num_attempts - successes - conflicts}")
    
    if successes == 1 and conflicts == num_attempts - 1:
        print(f"\nDistributed locking works correctly!")
    else:
        print(f"\nExpected 1 success and {num_attempts-1} conflicts")
    
    return results


def main():
    token = get_token('testowner', 'test123')
    if not token:
        print("Failed to get token")
        return

    test_get_profile(token)
    test_update_profile(token, 'newusername', 'email@example.com')
    test_get_profile(token)


if __name__ == "__main__":
    main()