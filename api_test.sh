#!/bin/bash

# Studio Booking Platform - Complete API Test Suite
# Tests all implemented endpoints through backend exclusively

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
BASE_URL="http://localhost:8000"
KEYCLOAK_URL="http://localhost:8080"

# Test counters
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Function to print section headers
print_section() {
    echo -e "\n${CYAN}========================================${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}========================================${NC}\n"
}

# Function to print test headers
print_test() {
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    echo -e "${YELLOW}TEST $TOTAL_TESTS: $1${NC}"
}

# Function to print success
print_success() {
    PASSED_TESTS=$((PASSED_TESTS + 1))
    echo -e "${GREEN}✓ SUCCESS${NC}: $1\n"
}

# Function to print failure
print_failure() {
    FAILED_TESTS=$((FAILED_TESTS + 1))
    echo -e "${RED}✗ FAILED${NC}: $1\n"
}

# Function to print info
print_info() {
    echo -e "${BLUE}ℹ INFO${NC}: $1"
}

# Function to make HTTP request and check status
make_request() {
    local method=$1
    local url=$2
    local data=$3
    local expected_status=$4
    local description=$5
    
    print_test "$description"
    print_info "Request: $method $url"
    
    if [ -n "$data" ]; then
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$url" \
            -H "Content-Type: application/json" \
            -H "Cookie: $COOKIES" \
            -d "$data")
    else
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$url" \
            -H "Cookie: $COOKIES")
    fi
    
    status_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')
    
    if [ "$status_code" = "$expected_status" ]; then
        print_success "Status: $status_code"
        echo "$body" | python3 -m json.tool 2>/dev/null || echo "$body"
    else
        print_failure "Expected $expected_status, got $status_code"
        echo "$body"
    fi
    
    echo "$body"
}

# Function to extract cookies
extract_cookies() {
    local response=$1
    COOKIES=$(echo "$response" | grep -i "set-cookie" | awk '{print $2}' | tr -d '\r' | paste -sd ";" -)
}

print_section "MUSIC STUDIO BOOKING PLATFORM - API TEST SUITE"
echo "Testing API at: $BASE_URL"
echo "Starting comprehensive API tests..."

# ============================================
# 1. PUBLIC ENDPOINTS (No Auth Required)
# ============================================
print_section "1. PUBLIC ENDPOINTS"

# Test 1: Landing page
print_test "GET / - Landing page"
response=$(curl -s -w "\n%{http_code}" "$BASE_URL/")
status=$(echo "$response" | tail -n1)
if [ "$status" = "200" ]; then
    print_success "Landing page accessible"
else
    print_failure "Landing page returned $status"
fi

# Test 2: List all studios (public)
print_test "GET /studios - List all studios (public view)"
response=$(curl -s "$BASE_URL/studios/")
if echo "$response" | grep -q "studio"; then
    print_success "Studios list accessible to public"
    echo "$response" | grep -o "Downtown Recording Studio\|Rock Haven"
else
    print_failure "Could not access studios list"
fi

# Test 3: Studio details (public)
print_test "GET /studios/1 - View studio details (public)"
response=$(curl -s "$BASE_URL/studios/1/")
if echo "$response" | grep -q "Downtown Recording Studio"; then
    print_success "Studio details visible to public"
else
    print_failure "Studio details not accessible"
fi

# ============================================
# 2. AUTHENTICATION & AUTHORIZATION
# ============================================
print_section "2. AUTHENTICATION & AUTHORIZATION"

# Test 4: Register new client user
print_test "POST /auth/register - Register new client"
response=$(curl -s -i -X GET "$BASE_URL/auth/register/" \
    -c cookies.txt -b cookies.txt)
register_url=$(echo "$response" | grep -i "location:" | awk '{print $2}' | tr -d '\r')

if [ -n "$register_url" ]; then
    print_success "Registration redirect URL obtained"
    print_info "Redirect: $register_url"
    print_info "Manual step: Complete registration at Keycloak and return"
else
    print_failure "Could not get registration URL"
fi

# Test 5: Login (redirect to Keycloak)
print_test "GET /auth/login - Initiate login flow"
response=$(curl -s -i -X GET "$BASE_URL/auth/login/" \
    -c cookies.txt -b cookies.txt)
login_url=$(echo "$response" | grep -i "location:" | awk '{print $2}' | tr -d '\r')

if [ -n "$login_url" ]; then
    print_success "Login redirect URL obtained"
    print_info "Redirect: $login_url"
    print_info "Manual step: Complete login at Keycloak"
else
    print_failure "Could not get login URL"
fi

print_info "${YELLOW}PAUSING FOR MANUAL AUTH${NC}"
echo "Please complete the following steps manually:"
echo "1. Open browser and go to: $BASE_URL/auth/register"
echo "2. Register as 'testclient' with email testclient@example.com"
echo "3. Login with the created credentials"
echo "4. Open browser DevTools (F12) > Application > Cookies"
echo "5. Copy the 'sessionid' cookie value"
echo ""
read -p "Enter your sessionid cookie value: " SESSION_ID

if [ -n "$SESSION_ID" ]; then
    COOKIES="sessionid=$SESSION_ID"
    print_success "Session cookie set"
    
    # Test 6: Get profile (authenticated)
    print_test "GET /auth/profile - Get authenticated user profile"
    response=$(curl -s "$BASE_URL/auth/profile/" \
        -H "Cookie: $COOKIES")
    
    if echo "$response" | grep -q "testclient"; then
        print_success "Profile retrieved successfully"
        echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"
    else
        print_failure "Could not retrieve profile"
    fi
    
    # Test 7: Update profile
    print_test "PUT /auth/profile - Update user profile"
    response=$(curl -s -X PUT "$BASE_URL/auth/profile/" \
        -H "Cookie: $COOKIES" \
        -H "Content-Type: application/json" \
        -d '{
            "update_type": "profile",
            "username": "Test Client Updated",
            "email": "testclient@example.com"
        }')
    
    if echo "$response" | grep -q "success"; then
        print_success "Profile updated successfully"
    else
        print_failure "Profile update failed"
    fi
    
    # Test 8: Try to become owner
    print_test "PUT /auth/profile - Upgrade to owner role"
    response=$(curl -s -X PUT "$BASE_URL/auth/profile/" \
        -H "Cookie: $COOKIES" \
        -H "Content-Type: application/json" \
        -d '{
            "update_type": "role",
            "new_role": "owner"
        }')
    
    if echo "$response" | grep -q "owner"; then
        print_success "Successfully upgraded to owner role"
        USER_ROLE="owner"
    else
        print_failure "Could not upgrade to owner"
        USER_ROLE="client"
    fi
fi

# ============================================
# 3. STUDIO MANAGEMENT (Owner Operations)
# ============================================
print_section "3. STUDIO MANAGEMENT (Owner Only)"

if [ "$USER_ROLE" = "owner" ]; then
    # Test 9: List my studios
    print_test "GET /studios/ - List my studios as owner"
    response=$(curl -s "$BASE_URL/studios/" \
        -H "Cookie: $COOKIES")
    
    if echo "$response" | grep -q "My Studios"; then
        print_success "Owner studios list accessible"
    else
        print_failure "Could not access owner studios"
    fi
    
    # Test 10: Create new studio
    print_test "POST /studios/create/ - Create new studio"
    csrf_token=$(curl -s "$BASE_URL/studios/create/" -H "Cookie: $COOKIES" | grep -o 'csrfmiddlewaretoken.*value="[^"]*"' | sed 's/.*value="\([^"]*\)".*/\1/')
    
    response=$(curl -s -X POST "$BASE_URL/studios/create/" \
        -H "Cookie: $COOKIES" \
        -H "Content-Type: application/x-www-form-urlencoded" \
        -d "csrfmiddlewaretoken=$csrf_token&name=Test+Studio+API&description=Created+via+API+test&address=123+Test+Street&city=Bucharest&price_per_hour=50.00&is_active=on")
    
    if echo "$response" | grep -q "created successfully"; then
        print_success "Studio created successfully"
        NEW_STUDIO_ID=$(echo "$response" | grep -o "ID: [0-9]*" | grep -o "[0-9]*")
        print_info "New studio ID: $NEW_STUDIO_ID"
    else
        print_failure "Studio creation failed"
        NEW_STUDIO_ID=1
    fi
    
    # Test 11: Get studio details
    print_test "GET /studios/$NEW_STUDIO_ID/ - Get studio details"
    response=$(curl -s "$BASE_URL/studios/$NEW_STUDIO_ID/" \
        -H "Cookie: $COOKIES")
    
    if echo "$response" | grep -q "Test Studio"; then
        print_success "Studio details retrieved"
    else
        print_failure "Could not get studio details"
    fi
    
    # Test 12: Update studio
    print_test "PUT /studios/$NEW_STUDIO_ID/update/ - Update studio"
    csrf_token=$(curl -s "$BASE_URL/studios/$NEW_STUDIO_ID/update/" -H "Cookie: $COOKIES" | grep -o 'csrfmiddlewaretoken.*value="[^"]*"' | sed 's/.*value="\([^"]*\)".*/\1/')
    
    response=$(curl -s -X PUT "$BASE_URL/studios/$NEW_STUDIO_ID/update/" \
        -H "Cookie: $COOKIES" \
        -H "Content-Type: application/json" \
        -d '{
            "name": "Test Studio Updated",
            "description": "Updated via API",
            "address": "456 Updated Street",
            "city": "Bucharest",
            "price_per_hour": 60.00,
            "is_active": true
        }')
    
    if echo "$response" | grep -q "success"; then
        print_success "Studio updated successfully"
    else
        print_failure "Studio update failed"
    fi
    
    # Test 13: Check studio availability
    print_test "GET /studios/$NEW_STUDIO_ID/availability/ - Check availability"
    response=$(curl -s "$BASE_URL/studios/$NEW_STUDIO_ID/availability/?format=json" \
        -H "Cookie: $COOKIES")
    
    if echo "$response" | grep -q "availability"; then
        print_success "Availability data retrieved"
        echo "$response" | python3 -m json.tool
    else
        print_failure "Could not get availability"
    fi
    
    # Test 14: Check studio availability with date range
    print_test "GET /studios/1/availability/ - Check availability with dates"
    START_DATE=$(date +%Y-%m-%d)
    END_DATE=$(date -d "+7 days" +%Y-%m-%d)
    response=$(curl -s "$BASE_URL/studios/1/availability/?start_date=$START_DATE&end_date=$END_DATE&format=json" \
        -H "Cookie: $COOKIES")
    
    if echo "$response" | grep -q "availability"; then
        print_success "Date-range availability retrieved"
    else
        print_failure "Date-range availability failed"
    fi
    
else
    print_info "Skipping owner-only studio tests (user is client)"
fi

# ============================================
# 4. EQUIPMENT MANAGEMENT
# ============================================
print_section "4. EQUIPMENT MANAGEMENT"

# Test 15: List equipment in a studio
print_test "GET /studios/1/equipment/ - List studio equipment"
response=$(curl -s "$BASE_URL/studios/1/equipment/?format=json" \
    -H "Cookie: $COOKIES")

if echo "$response" | grep -q "equipment"; then
    print_success "Equipment list retrieved"
    echo "$response" | python3 -m json.tool | head -n 30
else
    print_failure "Could not get equipment list"
fi

# Test 16: Get equipment details
print_test "GET /equipment/1/ - Get equipment details"
response=$(curl -s "$BASE_URL/equipment/1/?format=json" \
    -H "Cookie: $COOKIES")

if echo "$response" | grep -q "Fender\|equipment"; then
    print_success "Equipment details retrieved"
    echo "$response" | python3 -m json.tool
else
    print_failure "Could not get equipment details"
fi

# Test 17: Check equipment availability
print_test "GET /equipment/1/availability/ - Check equipment availability"
response=$(curl -s "$BASE_URL/equipment/1/availability/?format=json" \
    -H "Cookie: $COOKIES")

if echo "$response" | grep -q "available\|equipment"; then
    print_success "Equipment availability retrieved"
    echo "$response" | python3 -m json.tool
else
    print_failure "Could not get equipment availability"
fi

if [ "$USER_ROLE" = "owner" ]; then
    # Test 18: Create equipment
    print_test "POST /equipment/create/ - Add equipment to studio"
    csrf_token=$(curl -s "$BASE_URL/equipment/create/?studio_id=1" -H "Cookie: $COOKIES" | grep -o 'csrfmiddlewaretoken.*value="[^"]*"' | sed 's/.*value="\([^"]*\)".*/\1/')
    
    response=$(curl -s -X POST "$BASE_URL/equipment/create/" \
        -H "Cookie: $COOKIES" \
        -H "Content-Type: application/x-www-form-urlencoded" \
        -d "csrfmiddlewaretoken=$csrf_token&studio_id=1&name=Test+Guitar+API&type=Electric+Guitar&brand=Test+Brand&description=Created+via+API&price_per_hour=12.50&is_available=on")
    
    if echo "$response" | grep -q "added successfully"; then
        print_success "Equipment created successfully"
        NEW_EQUIPMENT_ID=$(echo "$response" | grep -o "ID: [0-9]*" | grep -o "[0-9]*")
        print_info "New equipment ID: $NEW_EQUIPMENT_ID"
    else
        print_failure "Equipment creation failed"
        NEW_EQUIPMENT_ID=1
    fi
    
    # Test 19: Update equipment
    print_test "PUT /equipment/$NEW_EQUIPMENT_ID/update/ - Update equipment"
    response=$(curl -s -X PUT "$BASE_URL/equipment/$NEW_EQUIPMENT_ID/update/" \
        -H "Cookie: $COOKIES" \
        -H "Content-Type: application/json" \
        -d '{
            "name": "Test Guitar Updated",
            "type": "Electric Guitar",
            "brand": "Updated Brand",
            "description": "Updated via API",
            "price_per_hour": 15.00,
            "is_available": true
        }')
    
    if echo "$response" | grep -q "success"; then
        print_success "Equipment updated successfully"
    else
        print_failure "Equipment update failed"
    fi
    
    # Test 20: Delete equipment
    print_test "DELETE /equipment/$NEW_EQUIPMENT_ID/delete/ - Delete equipment"
    csrf_token=$(curl -s "$BASE_URL/equipment/$NEW_EQUIPMENT_ID/delete/" -H "Cookie: $COOKIES" | grep -o 'csrfmiddlewaretoken.*value="[^"]*"' | sed 's/.*value="\([^"]*\)".*/\1/')
    
    response=$(curl -s -X DELETE "$BASE_URL/equipment/$NEW_EQUIPMENT_ID/delete/" \
        -H "Cookie: $COOKIES" \
        -H "X-CSRFToken: $csrf_token")
    
    if echo "$response" | grep -q "success"; then
        print_success "Equipment deleted successfully"
    else
        print_failure "Equipment deletion failed"
    fi
    
    # Test 21: Delete studio (cleanup)
    if [ -n "$NEW_STUDIO_ID" ] && [ "$NEW_STUDIO_ID" != "1" ]; then
        print_test "DELETE /studios/$NEW_STUDIO_ID/delete/ - Delete studio (cleanup)"
        csrf_token=$(curl -s "$BASE_URL/studios/$NEW_STUDIO_ID/delete/" -H "Cookie: $COOKIES" | grep -o 'csrfmiddlewaretoken.*value="[^"]*"' | sed 's/.*value="\([^"]*\)".*/\1/')
        
        response=$(curl -s -X DELETE "$BASE_URL/studios/$NEW_STUDIO_ID/delete/" \
            -H "Cookie: $COOKIES" \
            -H "X-CSRFToken: $csrf_token")
        
        if echo "$response" | grep -q "success"; then
            print_success "Studio deleted successfully"
        else
            print_failure "Studio deletion failed"
        fi
    fi
fi

# ============================================
# 5. PERMISSION TESTS (Client trying owner operations)
# ============================================
print_section "5. PERMISSION TESTS"

print_info "Registering second user to test permissions..."
echo "Manual step: Register 'testclient2' and provide sessionid"
read -p "Enter testclient2 sessionid (or press Enter to skip): " CLIENT2_SESSION

if [ -n "$CLIENT2_SESSION" ]; then
    CLIENT2_COOKIES="sessionid=$CLIENT2_SESSION"
    
    # Test 22: Client tries to create studio (should fail)
    print_test "POST /studios/create/ - Client attempts to create studio (should fail)"
    response=$(curl -s "$BASE_URL/studios/create/" \
        -H "Cookie: $CLIENT2_COOKIES")
    
    if echo "$response" | grep -q "Access Denied\|permission"; then
        print_success "Correctly denied client access to create studio"
    else
        print_failure "Client should not be able to create studio"
    fi
    
    # Test 23: Client tries to update studio (should fail)
    print_test "PUT /studios/1/update/ - Client attempts to update studio (should fail)"
    response=$(curl -s "$BASE_URL/studios/1/update/" \
        -H "Cookie: $CLIENT2_COOKIES")
    
    if echo "$response" | grep -q "Access Denied\|permission"; then
        print_success "Correctly denied client access to update studio"
    else
        print_failure "Client should not be able to update studio"
    fi
    
    # Test 24: Client tries to delete equipment (should fail)
    print_test "DELETE /equipment/1/delete/ - Client attempts to delete equipment (should fail)"
    response=$(curl -s "$BASE_URL/equipment/1/delete/" \
        -H "Cookie: $CLIENT2_COOKIES")
    
    if echo "$response" | grep -q "Access Denied\|permission"; then
        print_success "Correctly denied client access to delete equipment"
    else
        print_failure "Client should not be able to delete equipment"
    fi
fi

# ============================================
# 6. LOGOUT
# ============================================
print_section "6. LOGOUT"

# Test 25: Logout
print_test "GET /auth/logout - Logout user"
response=$(curl -s -i "$BASE_URL/auth/logout/" \
    -H "Cookie: $COOKIES")

if echo "$response" | grep -q "302\|logout"; then
    print_success "User logged out successfully"
else
    print_failure "Logout failed"
fi

# ============================================
# TEST SUMMARY
# ============================================
print_section "TEST SUMMARY"

echo -e "${CYAN}Total Tests:${NC} $TOTAL_TESTS"
echo -e "${GREEN}Passed:${NC} $PASSED_TESTS"
echo -e "${RED}Failed:${NC} $FAILED_TESTS"

if [ $FAILED_TESTS -eq 0 ]; then
    echo -e "\n${GREEN}🎉 All tests passed!${NC}"
    exit 0
else
    echo -e "\n${YELLOW}⚠ Some tests failed. Check output above.${NC}"
    exit 1
fi
