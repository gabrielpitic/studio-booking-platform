import random
import requests

# Config
BASE_URL = "http://localhost:5001"
BOOKING_URL = "http://localhost:5002"
KEYCLOAK_URL = "http://localhost:8080"
CLIENT_ID = "booking-client"
CLIENT_SECRET = "BsIbj4inNwNVZm3x1PDKFPJwb5MsrQLG"


STUDIO_NAMES = [
    "Sunset Sound Studio",
    "Harmony Haven",
    "Echo Chamber Studios",
    "Rhythm Room",
    "Melody Makers Studio",
    "Bassline Studios",
    "Vibe Vault",
    "Soundwave Studios",
    "The Recording Loft",
    "Groove Garden",
    "The Mix Lab",
    "Pulse Studios",
    "The Sound Sanctuary",
    "The Beat Bunker",
    "The Audio Attic",
    "The Sonic Suite",
    "The Jam Joint",
    "The Music Mill",
    "The Tune Tower"
]

STUDIO_ADDRESSES = [
    "123 Melody Lane, Music City",
    "456 Harmony Blvd, Sound Town",
    "789 Rhythm St, Beatville",
    "101 Bass Ave, Groove City",
    "202 Echo Rd, Tune Town",
    "303 Vibe St, Soundville",
    "404 Pulse Pkwy, Musicville",
    "505 Wave Dr, Rhythm City",
    "606 Jam Ct, Beat Town",
    "707 Mix Ln, Groove Town",
    "808 Sound St, Tune City",
    "909 Beat Blvd, Music Town",
    "111 Tune Ave, Sound City",
    "222 Groove Rd, Rhythm Town",
    "333 Melody Dr, Beatville"
]

STUDIO_CITIES = [
    "New York",
    "Los Angeles",
    "Chicago",
    "Houston",
    "Phoenix",
    "Philadelphia",
    "San Antonio",
    "San Diego",
    "Dallas",
    "San Jose"
]

STUDIO_PRICE_RANGE = (50.0, 300.0)

EQUIPMENT_TYPES = {
    "Microphone": ["Shure SM7B", "AKG C414", "Neumann U87", "Rode NT1-A"],
    "Drum Kit": ["Yamaha Stage Custom", "Pearl Export", "Tama Imperialstar", "Ludwig Breakbeats"],
    "Guitar Amp": ["Fender Twin Reverb", "Marshall DSL40", "Vox AC30", "Orange Crush"],
    "Keyboard": ["Yamaha Motif", "Korg Kronos", "Roland Fantom", "Nord Stage"],
    "Mixer": ["Behringer X32", "Yamaha MG16XU", "Soundcraft Signature 22", "Allen & Heath ZED-14"],
    "Monitor Speaker": ["KRK Rokit 5", "Yamaha HS8", "JBL 305P MkII", "Adam Audio T5V"],
    "Audio Interface": ["Focusrite Scarlett 2i2", "Universal Audio Apollo Twin", "PreSonus AudioBox", "MOTU M2"],
    "Guitar": ["Fender Stratocaster", "Gibson Les Paul", "Ibanez RG", "PRS Custom 24"],
    "Bass Guitar": ["Fender Precision Bass", "Music Man StingRay", "Ibanez SR", "Yamaha TRBX"],
    "Synthesizer": ["Moog Sub 37", "Korg Minilogue", "Roland Juno-DS", "Arturia MiniBrute"]
}

EQUIPMENT_PRICE_RANGE = (10.0, 150.0)

# Description components for modular studio descriptions
STUDIO_FEATURES = [
    "professional acoustically treated rooms",
    "state-of-the-art recording equipment",
    "vintage analog gear collection",
    "modern digital workstations",
    "spacious live tracking rooms",
    "isolation booths for vocals",
    "world-class monitoring systems",
    "comfortable lounge area",
    "climate-controlled environment",
    "24-hour access availability"
]

STUDIO_SPECIALTIES = [
    "Specializing in rock and metal production",
    "Perfect for hip-hop and rap recordings",
    "Ideal for jazz and acoustic sessions",
    "Great for electronic music production",
    "Excellent for podcast recording",
    "Specialized in classical music recording",
    "Perfect for voice-over work",
    "Ideal for indie and alternative bands",
    "Great for orchestral recordings",
    "Perfect for live session recordings"
]

STUDIO_HIGHLIGHTS = [
    "Grammy-winning engineers available",
    "Experienced sound engineers on staff",
    "Award-winning production team",
    "Professional mixing and mastering services",
    "Video recording capabilities",
    "Live streaming setup available",
    "Instrument backline included",
    "Free parking available",
    "Located in music district",
    "Easy public transportation access"
]

# Equipment description components
EQUIPMENT_CONDITIONS = [
    "pristine condition, rarely used",
    "excellent condition, well-maintained",
    "good condition, regularly serviced",
    "vintage condition, fully functional",
    "professional grade, studio quality"
]

EQUIPMENT_FEATURES = [
    "Perfect for professional recordings",
    "Ideal for live performances",
    "Great for home studio setups",
    "Excellent for touring musicians",
    "Perfect for beginners and professionals",
    "Industry standard equipment",
    "Legendary sound quality",
    "Versatile and reliable",
    "Road-tested and proven",
    "Studio favorite worldwide"
]

EQUIPMENT_DESCRIPTIONS = {
    "Microphone": [
        "Crystal clear vocal capture with minimal noise",
        "Warm and natural sound reproduction",
        "Exceptional frequency response for vocals",
        "Perfect for broadcast and podcasting",
        "Industry standard for vocal recording"
    ],
    "Drum Kit": [
        "Powerful and punchy drum sounds",
        "Versatile tones for any music genre",
        "Professional touring quality shells",
        "Rich resonance and projection",
        "Perfect for rock, jazz, and pop"
    ],
    "Guitar Amp": [
        "Classic tube-driven tone",
        "Versatile clean to crunch sounds",
        "Legendary British rock tone",
        "Modern high-gain capabilities",
        "Perfect for blues and rock"
    ],
    "Keyboard": [
        "Comprehensive sound library included",
        "Realistic piano and organ sounds",
        "Professional synthesizer workstation",
        "Intuitive performance controls",
        "Perfect for stage and studio"
    ],
    "Mixer": [
        "Professional multi-channel mixing",
        "Built-in effects processing",
        "Crystal clear preamps",
        "Flexible routing options",
        "Perfect for live and recording"
    ],
    "Monitor Speaker": [
        "Accurate frequency response",
        "Transparent mixing reference",
        "Detailed sound reproduction",
        "Perfect for critical listening",
        "Professional studio standard"
    ],
    "Audio Interface": [
        "Low-latency performance",
        "High-quality preamps included",
        "Professional audio conversion",
        "Bus-powered convenience",
        "Studio-grade sound quality"
    ],
    "Guitar": [
        "Classic vintage tone",
        "Versatile pickup configurations",
        "Smooth playability and comfort",
        "Professional craftsmanship",
        "Perfect for any playing style"
    ],
    "Bass Guitar": [
        "Deep and powerful low end",
        "Punchy attack and sustain",
        "Versatile tonal options",
        "Professional build quality",
        "Perfect for any bass style"
    ],
    "Synthesizer": [
        "Warm analog synthesis",
        "Massive sound design capabilities",
        "Classic vintage character",
        "Modern digital flexibility",
        "Perfect for electronic music"
    ]
}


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

def generate_random_studio_description():
    """Generate a random studio description from components"""
    feature = random.choice(STUDIO_FEATURES)
    specialty = random.choice(STUDIO_SPECIALTIES)
    highlight = random.choice(STUDIO_HIGHLIGHTS)
    
    return f"A {feature}. {specialty}. {highlight}."

def generate_random_equipment_description(equipment_type):
    """Generate a random equipment description"""
    condition = random.choice(EQUIPMENT_CONDITIONS)
    feature = random.choice(EQUIPMENT_FEATURES)
    specific = random.choice(EQUIPMENT_DESCRIPTIONS.get(equipment_type, ["Professional quality equipment"]))
    
    return f"{specific}. In {condition}. {feature}."

def create_random_studio(token, name_index=None):
    """Create a single random studio"""
    if name_index is None:
        name_index = random.randint(0, len(STUDIO_NAMES) - 1)
    
    name = STUDIO_NAMES[name_index]
    address = random.choice(STUDIO_ADDRESSES)
    city = random.choice(STUDIO_CITIES)
    price = round(random.uniform(*STUDIO_PRICE_RANGE), 2)
    description = generate_random_studio_description()
    
    headers = {'Authorization': f'Bearer {token}'}
    data = {
        'name': name,
        'description': description,
        'address': address,
        'city': city,
        'price_per_hour': price,
        'is_active': 'on'
    }
    
    response = requests.post(f"{BASE_URL}/studios/create/", headers=headers, data=data)
    
    if response.status_code == 201:
        result = response.json()
        studio_id = result['studio']['id']
        print(f"Created: {name} (ID: {studio_id}, ${price}/hr in {city})")
        return studio_id
    else:
        print(f"Failed to create {name}: {response.status_code}")
        return None

def create_random_equipment_for_studio(token, studio_id, num_equipment=5):
    """Create random equipment items for a studio"""
    equipment_ids = []
    
    # Randomly select equipment types to add
    selected_types = random.sample(list(EQUIPMENT_TYPES.keys()), min(num_equipment, len(EQUIPMENT_TYPES)))
    
    for eq_type in selected_types:
        # Pick a random model for this type
        model = random.choice(EQUIPMENT_TYPES[eq_type])
        price = round(random.uniform(*EQUIPMENT_PRICE_RANGE), 2)
        description = generate_random_equipment_description(eq_type)
        
        # Extract brand from model name (first word usually)
        brand = model.split()[0]
        
        headers = {'Authorization': f'Bearer {token}'}
        data = {
            'studio_id': studio_id,
            'name': model,
            'type': eq_type,
            'brand': brand,
            'description': description,
            'price_per_hour': price,
            'is_available': 'on'
        }
        
        response = requests.post(f"{BASE_URL}/equipment/create/", headers=headers, data=data)
        
        if response.status_code == 201:
            result = response.json()
            equipment_id = result['equipment']['id']
            equipment_ids.append(equipment_id)
            print(f"    + {model} (${price}/hr)")
        else:
            print(f"    - Failed to add {model}")
    
    return equipment_ids

def setup_owner_studios(username, password, num_studios=3):
    """Setup studios for a single owner"""
    print(f"\n{'='*60}")
    print(f"Setting up studios for: {username}")
    print(f"{'='*60}")
    
    # Get token
    token = get_token(username, password)
    if not token:
        print(f"Failed to authenticate {username}")
        return []
    
    studios_created = []
    
    # Create studios
    for i in range(num_studios):
        studio_id = create_random_studio(token)
        if studio_id:
            studios_created.append(studio_id)
            # Add 3-7 random equipment items
            num_equipment = random.randint(3, 7)
            create_random_equipment_for_studio(token, studio_id, num_equipment)
    
    print(f"\n{username} created {len(studios_created)} studios")
    return studios_created

def populate_database():
    """Populate database with studios from multiple owners"""
    print("\n" + "="*60)
    print("POPULATING DATABASE WITH TEST DATA")
    print("="*60)
    
    all_studios = []
    
    # Setup studios for each owner
    owners = [
        ('testowner', 'test123', 4),   # 4 studios
        ('testowner2', 'test123', 3),  # 3 studios
        ('testowner3', 'test123', 3),  # 3 studios
    ]
    
    for username, password, num_studios in owners:
        studios = setup_owner_studios(username, password, num_studios)
        all_studios.extend(studios)
    
    print("\n" + "="*60)
    print(f"DATABASE POPULATED: {len(all_studios)} total studios created")
    print("="*60)
    
    return all_studios

def show_database_summary():
    """Display summary of what's in the database"""
    print("\n" + "="*60)
    print("DATABASE SUMMARY")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/studios/")
    
    if response.status_code == 200:
        data = response.json()
        studios = data['studios']
        
        print(f"\nTotal Studios: {len(studios)}")
        print("\nStudios by City:")
        
        # Group by city
        by_city = {}
        for studio in studios:
            city = studio['city']
            by_city[city] = by_city.get(city, 0) + 1
        
        for city, count in sorted(by_city.items()):
            print(f"  {city}: {count} studios")
        
        print("\nPrice Range:")
        prices = [s['price_per_hour'] for s in studios]
        print(f"  Min: ${min(prices):.2f}/hr")
        print(f"  Max: ${max(prices):.2f}/hr")
        print(f"  Avg: ${sum(prices)/len(prices):.2f}/hr")
        
        print("\nTotal Equipment:")
        total_equipment = sum(s['equipment_count'] for s in studios)
        print(f"  {total_equipment} items across all studios")
    else:
        print("Failed to get database summary")

def quick_populate_and_show():
    """Quick function to populate database and show summary"""
    populate_database()
    show_database_summary()


if __name__ == "__main__":
    quick_populate_and_show()