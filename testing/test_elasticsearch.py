import requests
import json

# Config
SEARCH_URL = "http://localhost:5003"
BASE_URL = "http://localhost:5001"

def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)

def print_subsection(title):
    """Print a formatted subsection header"""
    print(f"\n--- {title} ---")

# =====================================================
# INDEX MANAGEMENT TESTS
# =====================================================

def test_create_index():
    """Create the ElasticSearch index"""
    print_section("CREATE INDEX")
    
    response = requests.post(f"{SEARCH_URL}/search/index/create")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 201:
        data = response.json()
        print(f"  Success: {data['message']}")
        return True
    else:
        print(f"  Failed: {response.text}")
        return False

def test_bulk_index_studios():
    """Bulk index all studios from PostgreSQL to ElasticSearch"""
    print_section("BULK INDEX ALL STUDIOS")
    
    response = requests.post(f"{SEARCH_URL}/search/index/bulk")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  Success: {data['message']}")
        print(f"  Indexed: {data['indexed']} studios")
        print(f"  Failed: {data['failed']} studios")
        return data['indexed']
    else:
        print(f"  Failed: {response.text}")
        return 0

def test_index_single_studio(studio_id):
    """Index a single studio"""
    print_section(f"INDEX SINGLE STUDIO (ID: {studio_id})")
    
    response = requests.post(f"{SEARCH_URL}/search/index/studio/{studio_id}")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  Success: {data['message']}")
        print(f"  Studio indexed: {json.dumps(data['document'], indent=2)}")
        return True
    else:
        print(f"  Failed: {response.text}")
        return False

# =====================================================
# BASIC SEARCH TESTS
# =====================================================

def test_search_all_studios():
    """Search all studios (no filters)"""
    print_section("SEARCH ALL STUDIOS")
    
    response = requests.get(f"{SEARCH_URL}/search/studios")
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  Found {data['total']} studios")
        print(f"  Took: {data['took_ms']} ms")
        print(f"  Page: {data['page']}, Size: {data['size']}")
        
        print(" Results:")
        for studio in data['results']:
            print(f"    {studio['name']} - ${studio['price_per_hour']}/hr in {studio['city']}")
            print(f"        Equipment: {studio['equipment_count']} items")
            print(f"        Description: {studio['description']}...")
        
        return data['results']
    else:
        print(f"  Failed: {response.text}")
        return []

def test_search_with_pagination():
    """Test pagination in search results"""
    print_section("SEARCH WITH PAGINATION")
    
    # Page 1
    print_subsection("Page 1 (5 results)")
    response = requests.get(f"{SEARCH_URL}/search/studios?size=5&page=1")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  Page 1: {len(data['results'])} results")
        for studio in data['results']:
            print(f"    {studio['name']}")
            print(f"        Description: {studio['description']}...")
    
    # Page 2
    print_subsection("Page 2 (5 results)")
    response = requests.get(f"{SEARCH_URL}/search/studios?size=5&page=2")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  Page 2: {len(data['results'])} results")
        for studio in data['results']:
            print(f"    {studio['name']}")

# =====================================================
# FUZZY SEARCH TESTS (TYPO TOLERANCE)
# =====================================================

def test_fuzzy_search():
    """Test fuzzy search with typos"""
    print_section("FUZZY SEARCH - TYPO TOLERANCE")
    
    test_queries = [
        ("Sunset", "Correct spelling"),
        ("Sunst", "Missing 'e'"),
        ("Sunet", "Swapped letters"),
        ("Harmoney", "Extra 'e' in Harmony"),
        ("Melodi", "Missing 'y' in Melody"),
        ("Beet", "Wrong vowel (Beat)"),
    ]
    
    for query, description in test_queries:
        print_subsection(f"Query: '{query}' ({description})")
        
        response = requests.get(f"{SEARCH_URL}/search/studios?q={query}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {data['total']} results in {data['took_ms']} ms")
            
            for studio in data['results']:
                print(f"    {studio['name']}")
                print(f"        Description: {studio['description']}...")
        else:
            print(f"  Failed: {response.text}")

# =====================================================
# TEXT SEARCH TESTS
# =====================================================

def test_text_search():
    """Test full-text search on studio names and descriptions"""
    print_section("TEXT SEARCH")
    
    test_queries = [
        ("professional", "Search in description"),
        ("recording", "Common word in descriptions"),
        ("vintage", "Specific feature"),
        ("rock", "Music genre"),
        ("studio", "Common word"),
        ("Sound", "Part of studio names"),
    ]
    
    for query, description in test_queries:
        print_subsection(f"Query: '{query}' ({description})")
        
        response = requests.get(f"{SEARCH_URL}/search/studios?q={query}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {data['total']} results")
            
            for studio in data['results']:
                print(f"    {studio['name']}")
                print(f"        Description: {studio['description']}...")
        else:
            print(f"  Failed: {response.text}")

# =====================================================
# FILTER TESTS
# =====================================================

def test_filter_by_city():
    """Test filtering by city"""
    print_section("FILTER BY CITY")
    
    cities = ["New York", "Los Angeles", "Chicago", "Houston"]
    
    for city in cities:
        print_subsection(f"City: {city}")
        
        response = requests.get(f"{SEARCH_URL}/search/studios?city={city}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {data['total']} studios in {city}")
            
            for studio in data['results']:
                print(f"    {studio['name']} - {studio['city']}")
                print(f"        Description: {studio['description']}...")
        else:
            print(f"  Failed: {response.text}")

def test_filter_by_price_range():
    """Test filtering by price range"""
    print_section("FILTER BY PRICE RANGE")
    
    price_ranges = [
        (None, 100, "Under $100/hr"),
        (100, 200, "$100-200/hr"),
        (200, None, "Over $200/hr"),
        (50, 150, "$50-150/hr"),
    ]
    
    for min_price, max_price, description in price_ranges:
        print_subsection(description)
        
        params = {}
        if min_price:
            params['min_price'] = min_price
        if max_price:
            params['max_price'] = max_price
        
        response = requests.get(f"{SEARCH_URL}/search/studios", params=params)
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {data['total']} studios")
            
            for studio in data['results']:
                print(f"    {studio['name']} - ${studio['price_per_hour']}/hr")
                print(f"        Description: {studio['description']}...")
        else:
            print(f"  Failed: {response.text}")

def test_filter_by_equipment_type():
    """Test filtering by equipment type"""
    print_section("FILTER BY EQUIPMENT TYPE")
    
    equipment_types = [
        "Microphone",
        "Drum Kit",
        "Guitar Amp",
        "Keyboard",
        "Synthesizer"
    ]
    
    for eq_type in equipment_types:
        print_subsection(f"Equipment: {eq_type}")
        
        response = requests.get(f"{SEARCH_URL}/search/studios?equipment_type={eq_type}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {data['total']} studios with {eq_type}")
            
            for studio in data['results']:
                print(f"    {studio['name']}")
                print(f"    Equipment types: {', '.join(studio['equipment_types'])}")
                print(f"        Description: {studio['description']}...")
        else:
            print(f"  Failed: {response.text}")

def test_filter_active_only():
    """Test filtering active studios only"""
    print_section("FILTER ACTIVE STUDIOS ONLY")
    
    response = requests.get(f"{SEARCH_URL}/search/studios?is_active=true")
    
    if response.status_code == 200:
        data = response.json()
        print(f"  Found {data['total']} active studios")
        
        for studio in data['results'][:3]:
            print(f"    {studio['name']} - Active: {studio['is_active']}")
            print(f"        Description: {studio['description']}...")
    else:
        print(f"  Failed: {response.text}")

# =====================================================
# COMBINED FILTER TESTS
# =====================================================

def test_combined_filters():
    """Test combining multiple filters"""
    print_section("COMBINED FILTERS")
    
    test_combinations = [
        {
            'params': {'city': 'New York', 'min_price': 100, 'max_price': 200},
            'description': 'New York studios, $100-200/hr'
        },
        {
            'params': {'q': 'professional', 'city': 'Los Angeles', 'equipment_type': 'Microphone'},
            'description': '"professional" in LA with Microphones'
        },
        {
            'params': {'min_price': 150, 'equipment_type': 'Drum Kit', 'is_active': 'true'},
            'description': 'Active studios over $150/hr with Drum Kits'
        },
        {
            'params': {'q': 'recording', 'max_price': 150, 'city': 'Chicago'},
            'description': '"recording" in Chicago under $150/hr'
        }
    ]
    
    for test in test_combinations:
        print_subsection(test['description'])
        
        response = requests.get(f"{SEARCH_URL}/search/studios", params=test['params'])
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {data['total']} results")
            print(f"  Query: {data['query']}")
            
            for studio in data['results'][:2]:
                print(f"    {studio['name']} - ${studio['price_per_hour']}/hr in {studio['city']}")
                print(f"        Description: {studio['description']}...")
        else:
            print(f"  Failed: {response.text}")

# =====================================================
# AGGREGATION TESTS
# =====================================================

def test_aggregations():
    """Test getting aggregations/statistics"""
    print_section("AGGREGATIONS & STATISTICS")
    
    response = requests.get(f"{SEARCH_URL}/search/studios/aggregations")
    
    if response.status_code == 200:
        data = response.json()
        aggs = data['aggregations']
        
        print_subsection("Studios by City")
        for city_data in aggs['cities'][:5]:
            print(f"  {city_data['city']}: {city_data['count']} studios")
        
        print_subsection("Equipment Types Available")
        for eq_data in aggs['equipment_types'][:10]:
            print(f"  {eq_data['type']}: {eq_data['count']} occurrences")
        
        print_subsection("Price Statistics")
        print(f"  Average price: ${aggs['avg_price']:.2f}/hr")
        print(f"  Active studios: {aggs['active_studios']}")
        
        print_subsection("Price Distribution")
        for price_data in aggs['price_ranges'][:5]:
            print(f"  ${price_data['price']:.0f}+: {price_data['count']} studios")
    else:
        print(f"  Failed: {response.text}")

# =====================================================
# AUTOCOMPLETE/SUGGESTIONS TESTS
# =====================================================

def test_autocomplete():
    """Test autocomplete suggestions"""
    print_section("AUTOCOMPLETE SUGGESTIONS")
    
    partial_queries = [
        "Sun",      # Should suggest Sunset
        "Har",      # Should suggest Harmony
        "Ech",      # Should suggest Echo
        "Mel",      # Should suggest Melody
        "Rhy",      # Should suggest Rhythm
        "Sou",      # Should suggest Sound/Soundwave
    ]
    
    for query in partial_queries:
        print_subsection(f"Partial query: '{query}'")
        
        response = requests.get(f"{SEARCH_URL}/search/studios/suggestions?q={query}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {len(data['suggestions'])} suggestions")
            
            for suggestion in data['suggestions']:
                print(f"    {suggestion['name']} in {suggestion['city']}")
        else:
            print(f"  Failed: {response.text}")

# =====================================================
# ADVANCED SEARCH SCENARIOS
# =====================================================

def test_advanced_search_scenarios():
    """Test realistic search scenarios"""
    print_section("ADVANCED SEARCH SCENARIOS")
    
    scenarios = [
        {
            'description': 'Looking for affordable studio in LA with drums',
            'params': {
                'city': 'Los Angeles',
                'max_price': 150,
                'equipment_type': 'Drum Kit'
            }
        },
        {
            'description': 'Professional recording studio with vintage gear',
            'params': {
                'q': 'professional vintage',
                'min_price': 150
            }
        },
        {
            'description': 'Cheap practice space in New York',
            'params': {
                'city': 'New York',
                'max_price': 100
            }
        },
        {
            'description': 'High-end studio with synthesizers',
            'params': {
                'min_price': 200,
                'equipment_type': 'Synthesizer'
            }
        }
    ]
    
    for scenario in scenarios:
        print_subsection(scenario['description'])
        
        response = requests.get(f"{SEARCH_URL}/search/studios", params=scenario['params'])
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Found {data['total']} matching studios")
            
            for studio in data['results'][:2]:
                print(f"    {studio['name']}")
                print(f"    ${studio['price_per_hour']}/hr in {studio['city']}")
                print(f"    Equipment: {', '.join(studio['equipment_types'][:3])}")
        else:
            print(f"  Failed: {response.text}")

# =====================================================

def setup_elasticsearch():
    """Setup ElasticSearch index and bulk index studios"""
    print("\n" + "="*70)
    print("  ELASTICSEARCH SETUP")
    print("="*70)
    
    # Create index
    if not test_create_index():
        print("\n Warning: Index creation failed (may already exist)")
    
    # Bulk index all studios
    indexed_count = test_bulk_index_studios()
    
    if indexed_count > 0:
        print(f"\n ElasticSearch setup complete: {indexed_count} studios indexed")
        return True
    else:
        print("\n ElasticSearch setup failed")
        return False

if __name__ == "__main__":
    pass
    # setup_elasticsearch()
    
    # Basic search tests
    # test_search_all_studios()
    # test_search_with_pagination()
    
    # # Fuzzy search tests
    # test_fuzzy_search()
    
    # # Text search tests
    # test_text_search()
    
    # # Filter tests
    # test_filter_by_city()
    # test_filter_by_price_range()
    # test_filter_by_equipment_type()
    # test_filter_active_only()
    
    # # Combined filters
    # test_combined_filters()
    
    # # Aggregations
    # test_aggregations()
    
    # # Autocomplete
    # test_autocomplete()
    
    # # Advanced scenarios
    # test_advanced_search_scenarios()
