"""
Docstring for testing.populate

class Studio(db.Model):
    __tablename__ = 'studios'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    address = db.Column(db.String(500), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    price_per_hour = db.Column(db.Float, nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    owner = db.relationship('User', back_populates='studios')
    equipment = db.relationship('Equipment', back_populates='studio', cascade='all, delete-orphan')
    bookings = db.relationship('Booking', back_populates='studio', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Studio {self.name}>'

"""

"""
    class Equipment(db.Model):
    __tablename__ = 'equipment'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    type = db.Column(db.String(100), nullable=False)
    brand = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)
    price_per_hour = db.Column(db.Float, nullable=False)
    studio_id = db.Column(db.Integer, db.ForeignKey('studios.id'), nullable=False)
    is_available = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    studio = db.relationship('Studio', back_populates='equipment')
    
    def __repr__(self):
        return f'<Equipment {self.name}>'

"""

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


