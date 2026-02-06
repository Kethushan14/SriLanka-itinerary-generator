# app.py - Enhanced with dynamic day-by-day itinerary generation
from flask import Flask, render_template, request, jsonify, redirect, url_for, send_from_directory
from flask_cors import CORS
import json
import os
import uuid
import random
import requests
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
import re
from typing import Dict, List, Any, Set, Tuple
import urllib.parse
import math
from collections import defaultdict

app = Flask(__name__,
            static_folder='static',
            template_folder='templates')

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'sri-lanka-travel-secret-2024')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # 16MB max upload
app.config['UNSPLASH_ACCESS_KEY'] = os.environ.get('UNSPLASH_ACCESS_KEY', '')
app.config['PEXELS_API_KEY'] = os.environ.get('PEXELS_API_KEY', '')
app.config['GROQ_API_KEY'] = os.environ.get('GROQ_API_KEY', 'your-groq-api-key-here')
app.config['GROQ_MODEL'] = os.environ.get('GROQ_MODEL', 'llama-3.3-70b-versatile')

CORS(app)

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static/js', exist_ok=True)

# In-memory session storage
user_sessions = {}

# Sri Lanka cities with coordinates and travel time
SRI_LANKA_CITIES = {
    "Colombo": {"lat": 6.9271, "lon": 79.8612, "region": "Western Province", "type": "capital", "priority": 1},
    "Kandy": {"lat": 7.2906, "lon": 80.6337, "region": "Central Province", "type": "cultural", "priority": 1},
    "Galle": {"lat": 6.0535, "lon": 80.2210, "region": "Southern Province", "type": "beach/historical", "priority": 2},
    "Negombo": {"lat": 7.2090, "lon": 79.8367, "region": "Western Province", "type": "beach", "priority": 3},
    "Bentota": {"lat": 6.4210, "lon": 79.9988, "region": "Southern Province", "type": "beach", "priority": 3},
    "Hikkaduwa": {"lat": 6.1390, "lon": 80.1038, "region": "Southern Province", "type": "beach", "priority": 3},
    "Mirissa": {"lat": 5.9455, "lon": 80.4583, "region": "Southern Province", "type": "beach/whale", "priority": 2},
    "Weligama": {"lat": 5.9743, "lon": 80.4294, "region": "Southern Province", "type": "beach/surfing", "priority": 3},
    "Tangalle": {"lat": 6.0167, "lon": 80.7833, "region": "Southern Province", "type": "beach", "priority": 3},
    "Nuwara Eliya": {"lat": 6.9708, "lon": 80.7829, "region": "Central Province", "type": "hill/tea", "priority": 2},
    "Ella": {"lat": 6.8675, "lon": 81.0486, "region": "Uva Province", "type": "hill/hiking", "priority": 2},
    "Sigiriya": {"lat": 7.9570, "lon": 80.7603, "region": "Central Province", "type": "historical", "priority": 1},
    "Dambulla": {"lat": 7.8567, "lon": 80.6491, "region": "Central Province", "type": "historical", "priority": 3},
    "Polonnaruwa": {"lat": 7.9403, "lon": 81.0188, "region": "North Central Province", "type": "historical", "priority": 3},
    "Anuradhapura": {"lat": 8.3114, "lon": 80.4037, "region": "North Central Province", "type": "historical", "priority": 3},
    "Trincomalee": {"lat": 8.5874, "lon": 81.2152, "region": "Eastern Province", "type": "beach/historical", "priority": 2},
    "Arugam Bay": {"lat": 6.8385, "lon": 81.8352, "region": "Eastern Province", "type": "beach/surfing", "priority": 2},
    "Jaffna": {"lat": 9.6615, "lon": 80.0255, "region": "Northern Province", "type": "cultural/historical", "priority": 3},
    "Yala": {"lat": 6.3833, "lon": 81.5167, "region": "Southern Province", "type": "wildlife", "priority": 2},
    "Udawalawe": {"lat": 6.4435, "lon": 80.8747, "region": "Sabaragamuwa Province", "type": "wildlife", "priority": 3},
    "Kitulgala": {"lat": 6.9894, "lon": 80.4175, "region": "Sabaragamuwa Province", "type": "adventure", "priority": 3},
    "Ratnapura": {"lat": 6.6828, "lon": 80.3992, "region": "Sabaragamuwa Province", "type": "cultural/gem", "priority": 3},
}

# Comprehensive Sri Lanka places database with unique IDs and categories
SRI_LANKA_PLACES = [
    # Colombo places (15 places)
    {"id": 101, "name": "Gangaramaya Temple", "category": "Religious", "city": "Colombo",
     "description": "A beautiful Buddhist temple complex with traditional architecture and museum.", 
     "keywords": ["temple", "buddhist"], "popularity": 7, "visit_time": 2, "best_time": "morning"},
    {"id": 102, "name": "National Museum of Colombo", "category": "Cultural", "city": "Colombo",
     "description": "The largest museum in Sri Lanka showcasing cultural artifacts and historical exhibits.",
     "keywords": ["museum", "history"], "popularity": 8, "visit_time": 3, "best_time": "anytime"},
    {"id": 103, "name": "Galle Face Green", "category": "Recreational", "city": "Colombo",
     "description": "Ocean-side urban park perfect for evening walks and sunset views.",
     "keywords": ["park", "beach", "sunset"], "popularity": 9, "visit_time": 2, "best_time": "evening"},
    {"id": 104, "name": "Viharamahadevi Park", "category": "Nature", "city": "Colombo",
     "description": "The largest public park in Colombo with beautiful gardens and a giant Buddha statue.",
     "keywords": ["park", "garden"], "popularity": 6, "visit_time": 2, "best_time": "morning"},
    {"id": 105, "name": "Pettah Market", "category": "Shopping", "city": "Colombo",
     "description": "Bustling market area with street vendors selling everything from spices to electronics.",
     "keywords": ["market", "shopping"], "popularity": 7, "visit_time": 3, "best_time": "morning"},
    {"id": 106, "name": "Colombo Lotus Tower", "category": "Landmark", "city": "Colombo",
     "description": "Tallest self-supported structure in South Asia with observation deck and panoramic views.",
     "keywords": ["tower", "viewpoint"], "popularity": 8, "visit_time": 2, "best_time": "evening"},
    {"id": 107, "name": "Independence Square", "category": "Historical", "city": "Colombo",
     "description": "Historic monument commemorating independence from British rule.",
     "keywords": ["monument", "history"], "popularity": 6, "visit_time": 1, "best_time": "anytime"},
    {"id": 108, "name": "Seema Malaka Temple", "category": "Religious", "city": "Colombo",
     "description": "Buddhist temple on Beira Lake with beautiful architecture and serene atmosphere.",
     "keywords": ["temple", "lake"], "popularity": 7, "visit_time": 1, "best_time": "morning"},
    {"id": 109, "name": "Colombo Dutch Museum", "category": "Cultural", "city": "Colombo",
     "description": "Museum showcasing Dutch colonial history in Sri Lanka.",
     "keywords": ["museum", "colonial"], "popularity": 5, "visit_time": 2, "best_time": "anytime"},
    {"id": 110, "name": "Beira Lake", "category": "Nature", "city": "Colombo",
     "description": "Historic lake in Colombo with boat rides and scenic views.",
     "keywords": ["lake", "boating"], "popularity": 6, "visit_time": 2, "best_time": "evening"},
    
    # Kandy places (12 places)
    {"id": 201, "name": "Temple of the Sacred Tooth Relic", "category": "Religious", "city": "Kandy",
     "description": "One of the most sacred Buddhist temples in the world, housing Buddha's tooth relic.",
     "keywords": ["temple", "buddhist", "sacred"], "popularity": 10, "visit_time": 2, "best_time": "morning"},
    {"id": 202, "name": "Royal Botanical Gardens", "category": "Nature", "city": "Kandy",
     "description": "Beautiful botanical gardens with orchids, palms, and a giant Javan fig tree.",
     "keywords": ["garden", "nature"], "popularity": 9, "visit_time": 3, "best_time": "morning"},
    {"id": 203, "name": "Kandy Lake", "category": "Nature", "city": "Kandy",
     "description": "Scenic artificial lake in the heart of Kandy, perfect for evening walks.",
     "keywords": ["lake", "scenic"], "popularity": 8, "visit_time": 1, "best_time": "evening"},
    {"id": 204, "name": "Bahiravokanda Vihara Buddha Statue", "category": "Religious", "city": "Kandy",
     "description": "Giant white Buddha statue overlooking Kandy with panoramic city views.",
     "keywords": ["buddha", "viewpoint"], "popularity": 7, "visit_time": 1, "best_time": "anytime"},
    {"id": 205, "name": "Kandy Cultural Show", "category": "Cultural", "city": "Kandy",
     "description": "Traditional dance and fire performances showcasing Sri Lankan culture.",
     "keywords": ["dance", "culture"], "popularity": 8, "visit_time": 2, "best_time": "evening"},
    {"id": 206, "name": "Udawatta Kele Sanctuary", "category": "Nature", "city": "Kandy",
     "description": "Forest reserve behind the Temple of the Tooth with walking trails.",
     "keywords": ["forest", "hiking"], "popularity": 6, "visit_time": 2, "best_time": "morning"},
    {"id": 207, "name": "Kandy Market", "category": "Shopping", "city": "Kandy",
     "description": "Local market selling spices, crafts, and traditional items.",
     "keywords": ["market", "shopping"], "popularity": 7, "visit_time": 2, "best_time": "morning"},
    {"id": 208, "name": "Commonwealth War Cemetery", "category": "Historical", "city": "Kandy",
     "description": "Beautifully maintained cemetery honoring WWII soldiers.",
     "keywords": ["cemetery", "history"], "popularity": 5, "visit_time": 1, "best_time": "anytime"},
    {"id": 209, "name": "Kandy View Point", "category": "Nature", "city": "Kandy",
     "description": "Best viewpoint to see Kandy city and surrounding hills.",
     "keywords": ["viewpoint", "scenic"], "popularity": 7, "visit_time": 1, "best_time": "evening"},
    
    # Sigiriya places (8 places)
    {"id": 301, "name": "Sigiriya Rock Fortress", "category": "Historical", "city": "Sigiriya",
     "description": "Ancient rock fortress and palace ruins with famous frescoes and lion's paw entrance.",
     "keywords": ["fortress", "rock", "unesco"], "popularity": 10, "visit_time": 4, "best_time": "morning"},
    {"id": 302, "name": "Pidurangala Rock", "category": "Adventure", "city": "Sigiriya",
     "description": "Alternative rock climb offering spectacular views of Sigiriya Rock.",
     "keywords": ["hiking", "viewpoint"], "popularity": 8, "visit_time": 3, "best_time": "sunrise"},
    {"id": 303, "name": "Sigiriya Museum", "category": "Cultural", "city": "Sigiriya",
     "description": "Modern museum showcasing Sigiriya's history and archaeological findings.",
     "keywords": ["museum", "history"], "popularity": 6, "visit_time": 1, "best_time": "anytime"},
    {"id": 304, "name": "Sigiriya Village Tour", "category": "Cultural", "city": "Sigiriya",
     "description": "Experience traditional village life and crafts near Sigiriya.",
     "keywords": ["village", "culture"], "popularity": 7, "visit_time": 2, "best_time": "afternoon"},
    {"id": 305, "name": "Sigiriya Frescoes", "category": "Art", "city": "Sigiriya",
     "description": "Ancient paintings on Sigiriya rock depicting celestial maidens.",
     "keywords": ["art", "paintings"], "popularity": 9, "visit_time": 1, "best_time": "morning"},
    
    # Galle places (10 places)
    {"id": 401, "name": "Galle Fort", "category": "Historical", "city": "Galle",
     "description": "UNESCO World Heritage Site with Dutch colonial architecture and sea views.",
     "keywords": ["fort", "colonial", "unesco"], "popularity": 10, "visit_time": 4, "best_time": "anytime"},
    {"id": 402, "name": "Galle Lighthouse", "category": "Landmark", "city": "Galle",
     "description": "Sri Lanka's oldest light station offering beautiful coastal views.",
     "keywords": ["lighthouse", "coastal"], "popularity": 7, "visit_time": 1, "best_time": "anytime"},
    {"id": 403, "name": "Japanese Peace Pagoda", "category": "Religious", "city": "Galle",
     "description": "Buddhist stupa offering panoramic views of Galle and the ocean.",
     "keywords": ["pagoda", "buddhist", "viewpoint"], "popularity": 6, "visit_time": 1, "best_time": "evening"},
    {"id": 404, "name": "Unawatuna Beach", "category": "Beach", "city": "Galle",
     "description": "Beautiful crescent-shaped beach near Galle Fort, perfect for swimming and relaxation.",
     "keywords": ["beach", "swimming"], "popularity": 9, "visit_time": 3, "best_time": "afternoon"},
    {"id": 405, "name": "Galle National Museum", "category": "Cultural", "city": "Galle",
     "description": "Museum showcasing Galle's colonial history and cultural heritage.",
     "keywords": ["museum", "history"], "popularity": 5, "visit_time": 2, "best_time": "anytime"},
    {"id": 406, "name": "Galle Fort Walls", "category": "Historical", "city": "Galle",
     "description": "Walk along the ancient fort walls with ocean views.",
     "keywords": ["walls", "walking"], "popularity": 8, "visit_time": 2, "best_time": "sunset"},
    {"id": 407, "name": "Galle Fort Shops", "category": "Shopping", "city": "Galle",
     "description": "Boutique shops and galleries within the Galle Fort.",
     "keywords": ["shopping", "art"], "popularity": 7, "visit_time": 2, "best_time": "afternoon"},
    
    # Nuwara Eliya places (10 places)
    {"id": 501, "name": "Horton Plains National Park", "category": "Nature", "city": "Nuwara Eliya",
     "description": "High-altitude national park with World's End viewpoint and beautiful trails.",
     "keywords": ["national park", "hiking"], "popularity": 9, "visit_time": 5, "best_time": "morning"},
    {"id": 502, "name": "Tea Plantations", "category": "Cultural", "city": "Nuwara Eliya",
     "description": "Visit tea estates to see tea picking and processing, with tea tasting sessions.",
     "keywords": ["tea", "plantation"], "popularity": 8, "visit_time": 3, "best_time": "morning"},
    {"id": 503, "name": "Gregory Lake", "category": "Nature", "city": "Nuwara Eliya",
     "description": "Scenic lake offering boating activities and beautiful mountain views.",
     "keywords": ["lake", "boating"], "popularity": 7, "visit_time": 2, "best_time": "afternoon"},
    {"id": 504, "name": "Victoria Park", "category": "Nature", "city": "Nuwara Eliya",
     "description": "Beautiful botanical garden with well-maintained lawns and flower beds.",
     "keywords": ["park", "garden"], "popularity": 6, "visit_time": 2, "best_time": "morning"},
    {"id": 505, "name": "Pedro Tea Factory", "category": "Cultural", "city": "Nuwara Eliya",
     "description": "Tour a working tea factory and learn about tea production.",
     "keywords": ["tea", "factory"], "popularity": 7, "visit_time": 2, "best_time": "morning"},
    {"id": 506, "name": "Lovers Leap Waterfall", "category": "Nature", "city": "Nuwara Eliya",
     "description": "Beautiful waterfall with a romantic legend attached to it.",
     "keywords": ["waterfall", "nature"], "popularity": 6, "visit_time": 1, "best_time": "morning"},
    
    # Ella places (10 places)
    {"id": 601, "name": "Ella Rock", "category": "Adventure", "city": "Ella",
     "description": "Challenging hike with breathtaking views of Ella Gap and surrounding hills.",
     "keywords": ["hiking", "viewpoint"], "popularity": 9, "visit_time": 4, "best_time": "morning"},
    {"id": 602, "name": "Nine Arch Bridge", "category": "Landmark", "city": "Ella",
     "description": "Iconic railway bridge amidst tea plantations, perfect for photography.",
     "keywords": ["bridge", "railway", "photography"], "popularity": 8, "visit_time": 2, "best_time": "anytime"},
    {"id": 603, "name": "Little Adam's Peak", "category": "Adventure", "city": "Ella",
     "description": "Easy hike with panoramic views of Ella's stunning landscapes.",
     "keywords": ["hiking", "viewpoint"], "popularity": 7, "visit_time": 2, "best_time": "sunrise"},
    {"id": 604, "name": "Ravana Falls", "category": "Nature", "city": "Ella",
     "description": "Beautiful waterfall with cascading waters, perfect for photography.",
     "keywords": ["waterfall", "nature"], "popularity": 7, "visit_time": 1, "best_time": "morning"},
    {"id": 605, "name": "Ella Spice Garden", "category": "Cultural", "city": "Ella",
     "description": "Learn about Sri Lankan spices and traditional medicine.",
     "keywords": ["spices", "garden"], "popularity": 6, "visit_time": 1, "best_time": "morning"},
    {"id": 606, "name": "Demodara Railway Loop", "category": "Landmark", "city": "Ella",
     "description": "Famous railway loop showcasing engineering marvel.",
     "keywords": ["railway", "engineering"], "popularity": 5, "visit_time": 1, "best_time": "anytime"},
    
    # Yala places (5 places)
    {"id": 701, "name": "Yala National Park", "category": "Wildlife", "city": "Yala",
     "description": "Sri Lanka's most famous wildlife park with leopards, elephants, and diverse fauna.",
     "keywords": ["wildlife", "safari", "leopard"], "popularity": 10, "visit_time": 6, "best_time": "morning"},
    {"id": 702, "name": "Yala Safari Experience", "category": "Adventure", "city": "Yala",
     "description": "Jeep safari to spot leopards, elephants, crocodiles and other wildlife.",
     "keywords": ["safari", "jeep"], "popularity": 9, "visit_time": 5, "best_time": "morning"},
    
    # Mirissa places (8 places)
    {"id": 801, "name": "Whale Watching", "category": "Adventure", "city": "Mirissa",
     "description": "Boat tours to see blue whales, dolphins, and other marine life.",
     "keywords": ["whale", "dolphin", "marine"], "popularity": 9, "visit_time": 4, "best_time": "morning"},
    {"id": 802, "name": "Mirissa Beach", "category": "Beach", "city": "Mirissa",
     "description": "Beautiful palm-fringed beach perfect for swimming, sunbathing, and surfing.",
     "keywords": ["beach", "surfing"], "popularity": 8, "visit_time": 3, "best_time": "anytime"},
    {"id": 803, "name": "Secret Beach", "category": "Beach", "city": "Mirissa",
     "description": "Secluded beach accessible through a small path, perfect for privacy.",
     "keywords": ["beach", "secluded"], "popularity": 7, "visit_time": 2, "best_time": "afternoon"},
    {"id": 804, "name": "Coconut Tree Hill", "category": "Nature", "city": "Mirissa",
     "description": "Iconic viewpoint with coconut trees overlooking the ocean.",
     "keywords": ["viewpoint", "coconut"], "popularity": 8, "visit_time": 1, "best_time": "sunset"},
    
    # Dambulla places (5 places)
    {"id": 901, "name": "Dambulla Cave Temple", "category": "Religious", "city": "Dambulla",
     "description": "UNESCO World Heritage Site with ancient cave temples and Buddha statues.",
     "keywords": ["cave temple", "buddhist", "unesco"], "popularity": 9, "visit_time": 3, "best_time": "morning"},
    {"id": 902, "name": "Dambulla Market", "category": "Shopping", "city": "Dambulla",
     "description": "Local market famous for fresh produce and spices.",
     "keywords": ["market", "shopping"], "popularity": 6, "visit_time": 2, "best_time": "morning"},
    
    # Anuradhapura places (8 places)
    {"id": 1001, "name": "Sacred City of Anuradhapura", "category": "Historical", "city": "Anuradhapura",
     "description": "Ancient capital with well-preserved ruins, stupas, and sacred Bodhi tree.",
     "keywords": ["ancient city", "unesco", "historical"], "popularity": 9, "visit_time": 6, "best_time": "morning"},
    {"id": 1002, "name": "Sri Maha Bodhi", "category": "Religious", "city": "Anuradhapura",
     "description": "Sacred fig tree grown from a cutting of the original Bodhi tree.",
     "keywords": ["tree", "sacred"], "popularity": 8, "visit_time": 1, "best_time": "morning"},
    {"id": 1003, "name": "Ruwanwelisaya Stupa", "category": "Religious", "city": "Anuradhapura",
     "description": "Magnificent white stupa and important Buddhist pilgrimage site.",
     "keywords": ["stupa", "buddhist"], "popularity": 8, "visit_time": 1, "best_time": "anytime"},
    
    # Polonnaruwa places (6 places)
    {"id": 1101, "name": "Ancient City of Polonnaruwa", "category": "Historical", "city": "Polonnaruwa",
     "description": "Medieval capital with impressive ruins, statues, and ancient architecture.",
     "keywords": ["ancient city", "unesco", "ruins"], "popularity": 8, "visit_time": 5, "best_time": "morning"},
    {"id": 1102, "name": "Gal Vihara", "category": "Religious", "city": "Polonnaruwa",
     "description": "Rock temple with four magnificent Buddha statues carved from granite.",
     "keywords": ["temple", "buddha", "rock"], "popularity": 9, "visit_time": 1, "best_time": "morning"},
    
    # Trincomalee places (7 places)
    {"id": 1201, "name": "Nilaveli Beach", "category": "Beach", "city": "Trincomalee",
     "description": "Pristine white sand beach with crystal clear waters, perfect for snorkeling.",
     "keywords": ["beach", "snorkeling"], "popularity": 8, "visit_time": 3, "best_time": "anytime"},
    {"id": 1202, "name": "Koneswaram Temple", "category": "Religious", "city": "Trincomalee",
     "description": "Ancient Hindu temple complex on Swami Rock with spectacular ocean views.",
     "keywords": ["temple", "hindu", "viewpoint"], "popularity": 7, "visit_time": 2, "best_time": "anytime"},
    {"id": 1203, "name": "Pigeon Island National Park", "category": "Nature", "city": "Trincomalee",
     "description": "Marine national park with coral reefs perfect for snorkeling and diving.",
     "keywords": ["national park", "snorkeling", "diving"], "popularity": 8, "visit_time": 4, "best_time": "morning"},
    
    # Arugam Bay places (6 places)
    {"id": 1301, "name": "Arugam Bay Beach", "category": "Beach", "city": "Arugam Bay",
     "description": "World-famous surfing destination with consistent waves and laid-back vibe.",
     "keywords": ["beach", "surfing"], "popularity": 8, "visit_time": 3, "best_time": "anytime"},
    {"id": 1302, "name": "Surf Lessons", "category": "Adventure", "city": "Arugam Bay",
     "description": "Professional surf lessons for beginners and intermediate surfers.",
     "keywords": ["surfing", "lessons"], "popularity": 7, "visit_time": 3, "best_time": "morning"},
    
    # Bentota places (7 places)
    {"id": 1401, "name": "Bentota Beach", "category": "Beach", "city": "Bentota",
     "description": "Beautiful golden sand beach offering water sports and relaxation.",
     "keywords": ["beach", "water sports"], "popularity": 7, "visit_time": 3, "best_time": "anytime"},
    {"id": 1402, "name": "Brief Garden", "category": "Nature", "city": "Bentota",
     "description": "Beautiful tropical garden created by renowned landscape artist Bevis Bawa.",
     "keywords": ["garden", "tropical"], "popularity": 6, "visit_time": 2, "best_time": "morning"},
    {"id": 1403, "name": "Bentota River Safari", "category": "Nature", "city": "Bentota",
     "description": "Boat safari on Bentota River to spot birds, crocodiles and mangroves.",
     "keywords": ["river", "safari", "wildlife"], "popularity": 7, "visit_time": 3, "best_time": "morning"},
]

class EnhancedEmailParser:
    def __init__(self, groq_api_key=None, groq_model="llama-3.3-70b-versatile"):
        self.groq_api_key = groq_api_key
        self.groq_model = groq_model
        self.groq_url = "https://api.groq.com/openai/v1/chat/completions"
        
    def extract_trip_details(self, email_content):
        """Extract trip details from email using GROQ AI"""
        if not self.groq_api_key:
            print("GROQ API key not available, using fallback")
            return self._extract_fallback(email_content)
        
        prompt = f"""Analyze this travel inquiry email and extract ALL travel details. The email may contain questions, requests for information, and specific requirements.

EMAIL CONTENT:
{email_content}

Extract these details accurately:
1. Duration in days (extract number from phrases like "5-day", "5 days", "5-day tour")
2. Number of travelers/persons (extract number)
3. Budget level mentioned or implied: "budget", "mid-range", or "luxury"
4. Interests mentioned: [cultural heritage, natural attractions, scenic destinations, hill country, beaches, wildlife parks, historical sites]
5. Specific Sri Lanka destinations mentioned or requested
6. Travel period/date mentioned
7. Special requirements: [accommodation preferences, transportation needs, tour guide, customizable packages]
8. Travel style: [cultural, adventure, relaxation, mixed]

Return ONLY JSON in this exact format:
{{
    "duration_days": 5,
    "travelers_count": 2,
    "budget_level": "mid-range",
    "interests": ["cultural", "nature"],
    "specific_places": [],
    "travel_dates": "Flexible",
    "special_requirements": ["tour guide", "customizable package"],
    "travel_pace": "medium",
    "email_type": "inquiry"
}}

Important: If the email asks for information without specifying details, use reasonable defaults based on the context."""

        try:
            headers = {
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.groq_model,
                "messages": [
                    {"role": "system", "content": "You are a travel agent expert at extracting details from travel inquiry emails. Extract all possible information and use reasonable defaults when information is not specified."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 1000
            }
            
            response = requests.post(self.groq_url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                
                try:
                    # Clean the response to extract JSON
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group()
                        extracted_data = json.loads(json_str)
                        print(f"GROQ extracted data: {extracted_data}")
                        
                        # Process extracted data
                        processed_data = self._process_extracted_data(extracted_data, email_content)
                        processed_data['source'] = 'groq_ai'
                        return processed_data
                    else:
                        print("No JSON found in response")
                        return self._extract_fallback(email_content)
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")
                    return self._extract_fallback(email_content)
            else:
                print(f"GROQ API error: {response.status_code}, {response.text}")
                return self._extract_fallback(email_content)
                
        except Exception as e:
            print(f"GROQ API exception: {str(e)}")
            return self._extract_fallback(email_content)
    
    def _process_extracted_data(self, extracted_data, email_content):
        """Process and validate extracted data from email"""
        # Default values
        defaults = {
            'duration_days': 5,
            'travelers_count': 2,
            'budget_level': 'mid-range',
            'interests': ['cultural', 'nature'],
            'specific_places': [],
            'travel_dates': 'Flexible',
            'special_requirements': [],
            'travel_pace': 'medium',
            'email_type': 'inquiry'
        }
        
        result = defaults.copy()
        
        # Process duration - look for patterns in email
        email_lower = email_content.lower()
        
        # Extract duration
        duration_match = re.search(r'(\d+)[-\s]*(?:day|days|day tour)', email_lower)
        if duration_match:
            days = int(duration_match.group(1))
            if 1 <= days <= 30:
                result['duration_days'] = days
        elif 'duration_days' in extracted_data:
            try:
                days = int(extracted_data['duration_days'])
                if 1 <= days <= 30:
                    result['duration_days'] = days
            except:
                pass
        
        # Extract number of travelers
        travelers_match = re.search(r'(\d+)\s*(?:person|persons|people|travelers|adults|pax)', email_lower)
        if travelers_match:
            travelers = int(travelers_match.group(1))
            if 1 <= travelers <= 200:
                result['travelers_count'] = travelers
        elif 'travelers_count' in extracted_data:
            try:
                travelers = int(extracted_data['travelers_count'])
                if 1 <= travelers <= 200:
                    result['travelers_count'] = travelers
            except:
                pass
        
        # Check for large group mention
        if '200 person' in email_content or '200 persons' in email_content or '200 people' in email_content:
            result['travelers_count'] = 200
            result['group_size'] = 'large_group'
        
        # Extract budget level
        if 'budget_level' in extracted_data:
            budget = str(extracted_data['budget_level']).lower()
            if budget in ['budget', 'mid-range', 'luxury']:
                result['budget_level'] = budget
        
        # Check for budget keywords in email
        if any(word in email_lower for word in ['luxury', 'premium', '5-star', 'deluxe']):
            result['budget_level'] = 'luxury'
        elif any(word in email_lower for word in ['budget', 'economy', 'low-cost']):
            result['budget_level'] = 'budget'
        
        # Extract interests
        interest_mapping = {
            'cultural heritage': 'cultural',
            'cultural sites': 'cultural',
            'natural attractions': 'nature',
            'scenic destinations': 'nature',
            'hill country': 'nature',
            'beaches': 'beach',
            'wildlife parks': 'wildlife',
            'historical sites': 'historical'
        }
        
        # Find interests in email
        found_interests = []
        for key, value in interest_mapping.items():
            if key in email_lower:
                if value not in found_interests:
                    found_interests.append(value)
        
        # Also check extracted data
        if 'interests' in extracted_data and extracted_data['interests']:
            for interest in extracted_data['interests']:
                if isinstance(interest, str):
                    interest_lower = interest.lower()
                    if interest_lower in ['cultural', 'nature', 'beach', 'wildlife', 'historical', 'adventure', 'relaxation']:
                        if interest_lower not in found_interests:
                            found_interests.append(interest_lower)
        
        # If no interests found, use common ones based on email content
        if not found_interests:
            if 'cultural' in email_lower or 'heritage' in email_lower:
                found_interests.append('cultural')
            if 'nature' in email_lower or 'natural' in email_lower or 'scenic' in email_lower:
                found_interests.append('nature')
            if 'beach' in email_lower:
                found_interests.append('beach')
            if 'wildlife' in email_lower:
                found_interests.append('wildlife')
        
        if found_interests:
            result['interests'] = found_interests[:3]
        
        # Extract specific places mentioned
        place_names = [place['name'] for place in SRI_LANKA_PLACES]
        specific_places = []
        for place in place_names:
            if place.lower() in email_lower:
                specific_places.append(place)
        
        # Also check extracted data
        if 'specific_places' in extracted_data and extracted_data['specific_places']:
            for place in extracted_data['specific_places']:
                if isinstance(place, str) and place not in specific_places:
                    specific_places.append(place)
        
        if specific_places:
            result['specific_places'] = specific_places[:5]
        
        # Extract travel dates
        if 'travel_dates' in extracted_data:
            result['travel_dates'] = str(extracted_data['travel_dates'])
        
        # Extract special requirements
        requirements = []
        
        # Check for common requirements in email
        if 'tour guide' in email_lower or 'guide availability' in email_lower:
            requirements.append('tour guide')
        if 'customizable' in email_lower or 'customize' in email_lower:
            requirements.append('customizable package')
        if 'accommodation' in email_lower or 'hotel' in email_lower:
            requirements.append('accommodation details')
        if 'transportation' in email_lower or 'transport' in email_lower:
            requirements.append('transportation arrangements')
        if 'itinerary' in email_lower:
            requirements.append('day-wise itinerary')
        
        # Also add from extracted data
        if 'special_requirements' in extracted_data and extracted_data['special_requirements']:
            for req in extracted_data['special_requirements']:
                if isinstance(req, str) and req not in requirements:
                    requirements.append(req)
        
        if requirements:
            result['special_requirements'] = requirements
        
        # Determine travel pace
        if 'travel_pace' in extracted_data:
            pace = str(extracted_data['travel_pace']).lower()
            if pace in ['slow', 'medium', 'fast']:
                result['travel_pace'] = pace
        
        # Add computed fields
        result['duration'] = f"{result['duration_days']} days"
        result['travelers'] = f"{result['travelers_count']} people"
        
        # Generate itinerary name based on extracted details
        interest_str = ' & '.join(result['interests'][:2]).title()
        if result['travelers_count'] > 10:
            result['name'] = f"{result['duration_days']}-Day {interest_str} Group Tour in Sri Lanka"
        else:
            result['name'] = f"{result['duration_days']}-Day {interest_str} Sri Lanka Adventure"
        
        # Add email type
        if 'inquiry' in email_lower or 'inquire' in email_lower:
            result['email_type'] = 'inquiry'
        
        # Add request details from email
        result['requests'] = self._extract_requests_from_email(email_content)
        
        return result
    
    def _extract_requests_from_email(self, email_content):
        """Extract specific requests from email"""
        requests = []
        email_lower = email_content.lower()
        
        if 'itinerary' in email_lower:
            requests.append('Detailed day-wise itinerary')
        if 'destinations' in email_lower or 'places' in email_lower:
            requests.append('List of destinations covered')
        if 'accommodation' in email_lower:
            requests.append('Accommodation details')
        if 'transportation' in email_lower:
            requests.append('Transportation arrangements')
        if 'tour guide' in email_lower:
            requests.append('Tour guide information')
        if 'cost' in email_lower or 'price' in email_lower:
            requests.append('Package cost details')
        if 'brochure' in email_lower or 'proposal' in email_lower:
            requests.append('Detailed brochure/proposal')
        
        return requests
    
    def _extract_fallback(self, email_content):
        """Fallback extraction for when GROQ fails"""
        text = email_content.lower()
        
        details = {
            'duration_days': 5,
            'duration': '5 days',
            'travelers_count': 2,
            'travelers': '2 people',
            'budget_level': 'mid-range',
            'interests': ['cultural', 'nature'],
            'specific_places': [],
            'travel_dates': 'Flexible dates',
            'special_requirements': [],
            'travel_pace': 'medium',
            'name': '5-Day Sri Lanka Cultural & Nature Tour',
            'source': 'regex_fallback',
            'email_type': 'inquiry',
            'requests': ['Detailed itinerary', 'Destination list', 'Accommodation details']
        }
        
        # Extract duration
        duration_patterns = [r'(\d+)[-\s]*(?:day|days|day tour)', r'(\d+)-day']
        for pattern in duration_patterns:
            match = re.search(pattern, text)
            if match:
                days = int(match.group(1))
                if 1 <= days <= 30:
                    details['duration_days'] = days
                    details['duration'] = f"{days} days"
                break
        
        # Extract travelers
        travelers_patterns = [r'(\d+)\s*(?:person|persons|people|travelers|adults|pax)']
        for pattern in travelers_patterns:
            match = re.search(pattern, text)
            if match:
                count = int(match.group(1))
                if 1 <= count <= 200:
                    details['travelers_count'] = count
                    details['travelers'] = f"{count} people"
                break
        
        # Check for 200 persons specifically
        if '200 person' in text or '200 persons' in text or '200 people' in text:
            details['travelers_count'] = 200
            details['travelers'] = '200 people'
            details['group_size'] = 'large_group'
        
        # Extract interests
        interest_keywords = {
            'cultural': ['cultural', 'heritage', 'culture', 'tradition'],
            'nature': ['nature', 'natural', 'scenic', 'landscape'],
            'beach': ['beach', 'coast', 'sea', 'ocean'],
            'wildlife': ['wildlife', 'animals', 'safari', 'national park'],
            'historical': ['historical', 'history', 'ancient', 'ruins'],
            'hill': ['hill country', 'hills', 'mountain'],
            'adventure': ['adventure', 'hiking', 'trekking']
        }
        
        found_interests = []
        for interest, keywords in interest_keywords.items():
            if any(keyword in text for keyword in keywords):
                found_interests.append(interest)
        
        if found_interests:
            details['interests'] = found_interests[:3]
        
        # Update name
        interest_str = ' & '.join(details['interests'][:2]).title()
        if details.get('group_size') == 'large_group':
            details['name'] = f"{details['duration_days']}-Day {interest_str} Group Tour in Sri Lanka"
        else:
            details['name'] = f"{details['duration_days']}-Day {interest_str} Sri Lanka Adventure"
        
        return details

# Initialize email parser
email_parser = EnhancedEmailParser(
    groq_api_key=app.config['GROQ_API_KEY'],
    groq_model=app.config['GROQ_MODEL']
)

class SmartImageFetcher:
    def __init__(self, unsplash_key, pexels_key):
        self.unsplash_key = unsplash_key
        self.pexels_key = pexels_key
        self.cache = {}
        self.used_images = set()
        self.place_images = {}
        
    def get_unique_city_image(self, city_name):
        """Get unique image for a city without repetition"""
        cache_key = f"city_{city_name}"
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        queries = [
            f"{city_name} Sri Lanka",
            f"{city_name} Sri Lanka tourism",
            f"{city_name} city Sri Lanka",
            f"Sri Lanka {city_name}"
        ]
        
        # Try Unsplash first
        if self.unsplash_key:
            for query in queries:
                try:
                    url = "https://api.unsplash.com/search/photos"
                    headers = {"Authorization": f"Client-ID {self.unsplash_key}"}
                    params = {
                        "query": query,
                        "per_page": 20,
                        "orientation": "landscape"
                    }
                    response = requests.get(url, headers=headers, params=params, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('results'):
                            for photo in data['results']:
                                image_url = photo['urls']['regular']
                                if image_url not in self.used_images:
                                    result = {
                                        'url': image_url,
                                        'small_url': photo['urls']['small'],
                                        'photographer': photo['user']['name'],
                                        'photographer_url': photo['user']['links']['html'],
                                        'source': 'unsplash'
                                    }
                                    self.cache[cache_key] = result
                                    self.used_images.add(image_url)
                                    return result
                except Exception as e:
                    print(f"Unsplash error for {city_name}: {e}")
                    continue
        
        # Try Pexels as fallback
        if self.pexels_key:
            for query in queries:
                try:
                    url = "https://api.pexels.com/v1/search"
                    headers = {"Authorization": self.pexels_key}
                    params = {
                        "query": query,
                        "per_page": 20,
                        "orientation": "landscape"
                    }
                    response = requests.get(url, headers=headers, params=params, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('photos'):
                            for photo in data['photos']:
                                image_url = photo['src']['large']
                                if image_url not in self.used_images:
                                    result = {
                                        'url': image_url,
                                        'small_url': photo['src']['medium'],
                                        'photographer': photo['photographer'],
                                        'photographer_url': photo['photographer_url'],
                                        'source': 'pexels'
                                    }
                                    self.cache[cache_key] = result
                                    self.used_images.add(image_url)
                                    return result
                except Exception as e:
                    print(f"Pexels error for {city_name}: {e}")
                    continue
        
        # Fallback images for Sri Lanka
        fallback_images = [
            'https://images.unsplash.com/photo-1593693399743-5535ab4c0a8f?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
            'https://images.unsplash.com/photo-1548013146-72479768bada?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
            'https://images.unsplash.com/photo-1573843989-c9d4a65d6c8c?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
            'https://images.unsplash.com/photo-1552465011-b4e30bf7349d?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
            'https://images.unsplash.com/photo-1585506936724-fa0c19c7b3c4?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80'
        ]
        
        for img_url in fallback_images:
            if img_url not in self.used_images:
                result = {
                    'url': img_url,
                    'small_url': img_url.replace('2070', '800'),
                    'photographer': 'Unsplash',
                    'photographer_url': 'https://unsplash.com',
                    'source': 'fallback'
                }
                self.cache[cache_key] = result
                self.used_images.add(img_url)
                return result
        
        # If all used, use first fallback
        result = {
            'url': fallback_images[0],
            'small_url': fallback_images[0].replace('2070', '800'),
            'photographer': 'Unsplash',
            'photographer_url': 'https://unsplash.com',
            'source': 'fallback'
        }
        return result
    
    def get_unique_place_image(self, place_name, category, city):
        """Get unique image for a place without repetition"""
        cache_key = f"place_{place_name}_{city}"
        
        if cache_key in self.place_images:
            return self.place_images[cache_key]
        
        # Try specific place queries
        queries = [
            f"{place_name} Sri Lanka",
            f"{place_name} {city} Sri Lanka",
            f"{category} Sri Lanka",
            f"{city} {category} Sri Lanka"
        ]
        
        if self.unsplash_key:
            for query in queries:
                try:
                    url = "https://api.unsplash.com/search/photos"
                    headers = {"Authorization": f"Client-ID {self.unsplash_key}"}
                    params = {
                        "query": query,
                        "per_page": 15,
                        "orientation": "landscape"
                    }
                    response = requests.get(url, headers=headers, params=params, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('results'):
                            for photo in data['results']:
                                image_url = photo['urls']['regular']
                                if image_url not in self.used_images:
                                    result = {
                                        'url': image_url,
                                        'small_url': photo['urls']['small'],
                                        'photographer': photo['user']['name'],
                                        'photographer_url': photo['user']['links']['html'],
                                        'source': 'unsplash'
                                    }
                                    self.place_images[cache_key] = result
                                    self.used_images.add(image_url)
                                    return result
                except Exception as e:
                    print(f"Unsplash error for {place_name}: {e}")
                    continue
        
        if self.pexels_key:
            for query in queries:
                try:
                    url = "https://api.pexels.com/v1/search"
                    headers = {"Authorization": self.pexels_key}
                    params = {
                        "query": query,
                        "per_page": 15,
                        "orientation": "landscape"
                    }
                    response = requests.get(url, headers=headers, params=params, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('photos'):
                            for photo in data['photos']:
                                image_url = photo['src']['large']
                                if image_url not in self.used_images:
                                    result = {
                                        'url': image_url,
                                        'small_url': photo['src']['medium'],
                                        'photographer': photo['photographer'],
                                        'photographer_url': photo['photographer_url'],
                                        'source': 'pexels'
                                    }
                                    self.place_images[cache_key] = result
                                    self.used_images.add(image_url)
                                    return result
                except Exception as e:
                    print(f"Pexels error for {place_name}: {e}")
                    continue
        
        # Fallback to city image
        city_image = self.get_unique_city_image(city)
        result = city_image.copy()
        result['source'] = 'city_fallback'
        self.place_images[cache_key] = result
        return result

# Initialize image fetcher
image_fetcher = SmartImageFetcher(
    unsplash_key=app.config['UNSPLASH_ACCESS_KEY'],
    pexels_key=app.config['PEXELS_API_KEY']
)

class AIItineraryGenerator:
    def __init__(self, groq_api_key=None, groq_model="llama-3.3-70b-versatile"):
        self.groq_api_key = groq_api_key
        self.groq_model = groq_model
        self.groq_url = "https://api.groq.com/openai/v1/chat/completions"
        
    def generate_detailed_itinerary(self, trip_details):
        """Generate detailed itinerary using GROQ AI with dynamic day-by-day planning"""
        
        print(f"Generating itinerary for: {trip_details}")
        
        # Select cities based on trip details
        selected_cities = self._select_cities(trip_details)
        
        # Create day-by-day plan with different cities each day
        day_plans = self._create_daily_itinerary(trip_details, selected_cities)
        
        # Get AI-generated detailed content
        detailed_itinerary = self._get_ai_itinerary_details(trip_details, day_plans)
        
        if detailed_itinerary and 'days' in detailed_itinerary and len(detailed_itinerary['days']) > 0:
            print(f"AI generated detailed itinerary with {len(detailed_itinerary['days'])} days")
            # Enhance with real data and images
            enhanced_itinerary = self._enhance_itinerary(detailed_itinerary, trip_details, selected_cities)
            return enhanced_itinerary
        else:
            # Fallback to algorithmic generation with dynamic daily planning
            print("AI generation failed, using algorithmic fallback with dynamic days")
            return self._generate_dynamic_fallback_itinerary(trip_details, selected_cities)
    
    def _create_daily_itinerary(self, trip_details, cities):
        """Create day-by-day itinerary with different cities each day"""
        duration = trip_details['duration_days']
        
        # If duration is less than or equal to cities count, assign one city per day
        if duration <= len(cities):
            daily_cities = cities[:duration]
        else:
            # Distribute cities across days
            daily_cities = []
            for i in range(duration):
                city_index = i % len(cities)
                daily_cities.append(cities[city_index])
        
        day_plans = []
        day_counter = 1
        
        for city in daily_cities:
            day_plan = {
                'day': day_counter,
                'city': city,
                'theme': self._get_day_theme(city, day_counter, trip_details['interests']),
                'activities': self._get_daily_activities(city, trip_details['interests'], day_counter),
                'accommodation': self._get_accommodation(trip_details['budget_level'], city),
                'transport': self._get_transport(trip_details['budget_level'], day_counter),
                'food_recommendations': self._get_food_recommendations(city, trip_details['budget_level']),
                'estimated_cost': self._estimate_day_cost(trip_details, city),
                'key_attractions': self._get_key_attractions_for_city(city, trip_details['interests'])
            }
            day_plans.append(day_plan)
            day_counter += 1
        
        return day_plans
    
    def _get_day_theme(self, city, day_number, interests):
        """Generate theme for the day"""
        themes = {
            'Colombo': ['Colombo City Exploration', 'Urban Sri Lanka Discovery', 'Capital City Highlights'],
            'Kandy': ['Cultural Heartland Tour', 'Temple of Tooth Experience', 'Hill Capital Discovery'],
            'Galle': ['Dutch Fort Adventure', 'Coastal Heritage Tour', 'Beach & History Day'],
            'Sigiriya': ['Ancient Rock Fortress', 'Historical Marvel Tour', 'Lion Rock Adventure'],
            'Nuwara Eliya': ['Tea Country Experience', 'Hill Station Relaxation', 'Cool Climate Exploration'],
            'Ella': ['Mountain Adventure', 'Scenic Train Journey', 'Hill Country Hiking'],
            'Yala': ['Wildlife Safari Adventure', 'Leopard Spotting Day', 'National Park Exploration'],
            'Mirissa': ['Whale Watching Experience', 'Beach Relaxation Day', 'Coastal Paradise']
        }
        
        if city in themes:
            city_themes = themes[city]
        else:
            city_themes = [f'{city} Discovery', f'Exploring {city}', f'{city} Adventure']
        
        theme_index = (day_number - 1) % len(city_themes)
        return city_themes[theme_index]
    
    def _get_daily_activities(self, city, interests, day_number):
        """Get activities for a specific day in a city"""
        activities = []
        
        # Get places for this city
        city_places = get_places_by_city(city)
        
        # Filter places based on interests
        relevant_places = []
        for place in city_places:
            # Check if place matches any interests
            place_matches = False
            for interest in interests:
                if (interest in place.get('category', '').lower() or
                    any(interest in kw.lower() for kw in place.get('keywords', []))):
                    place_matches = True
                    break
            
            if place_matches or len(relevant_places) < 3:  # Include at least 3 places
                relevant_places.append(place)
        
        # Take top 3-4 places for the day
        selected_places = relevant_places[:min(4, len(relevant_places))]
        
        # Time slots for the day
        time_slots = [
            ('9:00 AM', 'Morning Exploration'),
            ('12:00 PM', 'Lunch Break'),
            ('2:00 PM', 'Afternoon Discovery'),
            ('6:00 PM', 'Evening Experience')
        ]
        
        # Create activities based on selected places
        for i, (time, default_title) in enumerate(time_slots):
            if i == 1:  # Lunch time
                activities.append({
                    'time': time,
                    'title': f'Lunch in {city}',
                    'description': f'Enjoy traditional Sri Lankan cuisine at a local restaurant in {city}',
                    'location': f'Local restaurant in {city}',
                    'duration': '1.5 hours',
                    'type': 'Food'
                })
            else:
                place_index = i if i < len(selected_places) else 0
                if place_index < len(selected_places):
                    place = selected_places[place_index]
                    activities.append({
                        'time': time,
                        'title': f'Visit {place["name"]}',
                        'description': place['description'],
                        'location': place['name'],
                        'duration': f'{place.get("visit_time", 2)} hours',
                        'type': place['category']
                    })
                else:
                    activities.append({
                        'time': time,
                        'title': f'Explore {city}',
                        'description': f'Discover the beauty and culture of {city}',
                        'location': city,
                        'duration': '2-3 hours',
                        'type': 'Sightseeing'
                    })
        
        return activities
    
    def _get_key_attractions_for_city(self, city, interests):
        """Get key attractions for a city based on interests"""
        city_places = get_places_by_city(city)
        
        # Sort by popularity and interest match
        scored_places = []
        for place in city_places:
            score = place.get('popularity', 0)
            
            # Bonus for interest match
            for interest in interests:
                if (interest in place.get('category', '').lower() or
                    any(interest in kw.lower() for kw in place.get('keywords', []))):
                    score += 5
            
            scored_places.append((place, score))
        
        # Take top 3-4 places
        scored_places.sort(key=lambda x: x[1], reverse=True)
        return [place['name'] for place, _ in scored_places[:min(4, len(scored_places))]]
    
    def _get_accommodation(self, budget_level, city):
        """Get accommodation recommendation"""
        accommodations = {
            'budget': {
                'name': f'Budget Guesthouse in {city}',
                'category': '2-3 Star Guesthouse',
                'facilities': ['Wi-Fi', 'Breakfast', 'AC Room', 'Hot Water']
            },
            'mid-range': {
                'name': f'Comfort Hotel in {city}',
                'category': '3-4 Star Hotel',
                'facilities': ['Wi-Fi', 'Swimming Pool', 'Restaurant', 'AC', 'Breakfast Included']
            },
            'luxury': {
                'name': f'Luxury Resort in {city}',
                'category': '5 Star Luxury Resort',
                'facilities': ['Wi-Fi', 'Spa', 'Multiple Restaurants', 'Swimming Pool', 'Luxury Suites', 'Butler Service']
            }
        }
        
        return accommodations.get(budget_level, accommodations['mid-range'])
    
    def _get_transport(self, budget_level, day_number):
        """Get transport recommendation"""
        transports = {
            'budget': {
                'type': 'Local Transport',
                'details': 'Tuk-tuks and local buses',
                'driver_guide': 'Optional local guide'
            },
            'mid-range': {
                'type': 'Private Car',
                'details': 'Air-conditioned private vehicle',
                'driver_guide': 'English-speaking driver/guide included'
            },
            'luxury': {
                'type': 'Luxury Vehicle',
                'details': 'Premium air-conditioned vehicle',
                'driver_guide': 'Professional guide and dedicated driver'
            }
        }
        
        return transports.get(budget_level, transports['mid-range'])
    
    def _get_food_recommendations(self, city, budget_level):
        """Get food recommendations for the day"""
        recommendations = {
            'breakfast': f'Breakfast at hotel in {city}',
            'lunch': f'Traditional Sri Lankan lunch at local restaurant in {city}',
            'dinner': f'Dinner at recommended restaurant in {city}'
        }
        
        if budget_level == 'luxury':
            recommendations = {
                'breakfast': f'Gourmet breakfast at luxury hotel in {city}',
                'lunch': f'Fine dining experience in {city}',
                'dinner': f'Premium restaurant dinner with local specialties in {city}'
            }
        elif budget_level == 'budget':
            recommendations = {
                'breakfast': f'Simple breakfast at guesthouse in {city}',
                'lunch': f'Local street food or budget restaurant in {city}',
                'dinner': f'Affordable local dinner in {city}'
            }
        
        return recommendations
    
    def _estimate_day_cost(self, trip_details, city):
        """Estimate cost for a day"""
        budget_multipliers = {
            'budget': (40, 70),
            'mid-range': (80, 150),
            'luxury': (200, 400)
        }
        
        base_min, base_max = budget_multipliers.get(trip_details['budget_level'], (80, 150))
        
        # Adjust for city (some cities are more expensive)
        city_multipliers = {
            'Colombo': 1.2,
            'Galle': 1.1,
            'Kandy': 1.0,
            'Nuwara Eliya': 0.9,
            'Ella': 0.9,
            'Sigiriya': 1.0,
            'Mirissa': 1.1,
            'Yala': 1.0
        }
        
        multiplier = city_multipliers.get(city, 1.0)
        base_min *= multiplier
        base_max *= multiplier
        
        # Multiply by number of travelers
        cost_min = int(base_min * trip_details['travelers_count'])
        cost_max = int(base_max * trip_details['travelers_count'])
        
        return f"${cost_min}-${cost_max}"
    
    def _get_ai_itinerary_details(self, trip_details, day_plans):
        """Get AI-generated detailed itinerary"""
        if not self.groq_api_key:
            return None
        
        # Create prompt with day plans
        day_plans_text = ""
        for day in day_plans:
            day_plans_text += f"\nDay {day['day']}: {day['city']} - {day['theme']}"
            day_plans_text += f"\n  Key Attractions: {', '.join(day['key_attractions'][:3])}"
            day_plans_text += f"\n  Accommodation: {day['accommodation']['name']}"
            day_plans_text += f"\n  Transport: {day['transport']['type']}"
        
        prompt = f"""Create a detailed day-by-day itinerary for Sri Lanka based on this plan:

TRIP DETAILS:
- Duration: {trip_details['duration_days']} days
- Travelers: {trip_details['travelers_count']} people
- Budget: {trip_details['budget_level']}
- Interests: {', '.join(trip_details['interests'])}
- Travel Pace: {trip_details.get('travel_pace', 'medium')}

PLANNED DAY-BY-DAY STRUCTURE:
{day_plans_text}

FOR EACH DAY, provide:
1. Detailed time-scheduled activities (morning, afternoon, evening)
2. Specific attractions to visit with descriptions
3. Food recommendations (breakfast, lunch, dinner locations)
4. Travel notes and tips for the day
5. Estimated costs breakdown

Make the itinerary engaging, informative, and realistic. Each day should feel unique and showcase different aspects of Sri Lanka.

Return as valid JSON with this structure:
{{
    "itinerary_name": "Descriptive name",
    "summary": "Brief overview",
    "days": [
        {{
            "day": 1,
            "city": "City Name",
            "theme": "Day theme",
            "detailed_activities": [
                {{
                    "time": "9:00 AM",
                    "title": "Activity title",
                    "description": "Detailed description",
                    "location": "Specific location",
                    "duration": "2 hours",
                    "type": "Activity type"
                }}
            ],
            "food_details": {{
                "breakfast": "Specific breakfast recommendation",
                "lunch": "Specific lunch recommendation",
                "dinner": "Specific dinner recommendation"
            }},
            "travel_notes": "Specific notes for this day",
            "cost_breakdown": "Detailed cost breakdown"
        }}
    ]
}}"""

        try:
            headers = {
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.groq_model,
                "messages": [
                    {"role": "system", "content": "You are a Sri Lanka travel expert creating detailed, engaging day-by-day itineraries."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": 4000
            }
            
            response = requests.post(self.groq_url, headers=headers, json=payload, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                
                try:
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group()
                        itinerary_data = json.loads(json_str)
                        return itinerary_data
                except json.JSONDecodeError:
                    return None
            return None
                
        except Exception as e:
            print(f"GROQ API exception: {str(e)}")
            return None
    
    def _enhance_itinerary(self, ai_itinerary, trip_details, cities):
        """Enhance AI itinerary with images and additional data"""
        enhanced_days = []
        total_cost_min = 0
        total_cost_max = 0
        
        # Get city info and images
        city_info_map = {}
        for city_name in cities:
            city_info = get_city_info(city_name)
            if city_info:
                city_info_map[city_name] = city_info
        
        # Process each day
        for day_data in ai_itinerary.get('days', []):
            city_name = day_data.get('city', 'Unknown')
            
            # Get city coordinates
            city_coords = get_city_coordinates(city_name)
            
            # Get activities with images
            activities = []
            for activity in day_data.get('detailed_activities', []):
                # Get image for activity
                img_result = image_fetcher.get_unique_place_image(
                    activity.get('title', city_name),
                    activity.get('type', 'sightseeing'),
                    city_name
                )
                
                enhanced_activity = {
                    'time': activity.get('time', 'Full Day'),
                    'title': activity.get('title', f'Explore {city_name}'),
                    'description': activity.get('description', f'Enjoy activities in {city_name}'),
                    'location': activity.get('location', city_name),
                    'city': city_name,
                    'image': img_result['url'],
                    'category': activity.get('type', 'sightseeing'),
                    'duration': activity.get('duration', '2-3 hours')
                }
                activities.append(enhanced_activity)
            
            # If no AI activities, create default ones
            if not activities:
                activities = self._create_default_activities(city_name, trip_details['interests'])
            
            # Parse cost
            day_cost_str = day_data.get('cost_breakdown', f'${self._estimate_day_cost_value(trip_details, city_name)}')
            day_cost_range = self._parse_cost_range(day_cost_str)
            
            # Get food recommendations
            food_recs = day_data.get('food_details', {})
            if not food_recs:
                food_recs = self._get_food_recommendations(city_name, trip_details['budget_level'])
            
            # Get key attractions
            key_attractions = self._get_key_attractions_for_city(city_name, trip_details['interests'])
            
            enhanced_day = {
                'day': day_data.get('day', 1),
                'city': city_name,
                'theme': day_data.get('theme', f'Day in {city_name}'),
                'accommodation': self._get_accommodation(trip_details['budget_level'], city_name),
                'transport': self._get_transport(trip_details['budget_level'], day_data.get('day', 1)),
                'food_recommendations': food_recs,
                'estimated_cost': day_cost_str,
                'cost_min': day_cost_range[0],
                'cost_max': day_cost_range[1],
                'activities': activities,
                'key_attractions': key_attractions,
                'travel_notes': day_data.get('travel_notes', f'Enjoy exploring {city_name}'),
                'city_info': city_info_map.get(city_name),
                'coordinates': city_coords
            }
            
            enhanced_days.append(enhanced_day)
            
            # Add to cost totals
            total_cost_min += day_cost_range[0]
            total_cost_max += day_cost_range[1]
        
        # Get recommended places
        recommended_places = self._get_recommended_places(cities, trip_details['interests'])
        
        # Prepare complete itinerary
        itinerary = {
            'name': ai_itinerary.get('itinerary_name', trip_details['name']),
            'summary': ai_itinerary.get('summary', f"Discover Sri Lanka with this {trip_details['duration_days']}-day itinerary"),
            'duration': trip_details['duration'],
            'duration_days': trip_details['duration_days'],
            'budget': trip_details['budget_level'],
            'budget_level': trip_details['budget_level'],
            'travelers': trip_details['travelers'],
            'travelers_count': trip_details['travelers_count'],
            'interests': trip_details['interests'],
            'specific_places': trip_details.get('specific_places', []),
            'travel_dates': trip_details.get('travel_dates', 'Flexible'),
            'special_requirements': trip_details.get('special_requirements', []),
            'email_requests': trip_details.get('requests', []),
            'days': enhanced_days,
            'inclusions': [
                'All accommodation as per itinerary',
                'Daily breakfast at hotels',
                'Transportation in private vehicle',
                'Professional English-speaking driver/guide',
                'All taxes and service charges',
                'Entrance fees to major attractions'
            ],
            'exclusions': [
                'International flights',
                'Visa fees',
                'Travel insurance',
                'Lunches and dinners (unless specified)',
                'Personal expenses',
                'Optional activities'
            ],
            'customization_note': 'This itinerary can be customized based on your preferences.',
            'places': recommended_places,
            'cities': [city_info_map.get(city) for city in cities if city_info_map.get(city)],
            'popular_destinations': self._get_popular_destinations(),
            'budget_info': get_budget_categories(
                trip_details['budget_level'],
                trip_details['duration_days'],
                trip_details['travelers_count']
            ),
            'emergency_info': get_emergency_info(),
            'city_images': {city: image_fetcher.get_unique_city_image(city)['url'] for city in cities},
            'stats': {
                'total_days': len(enhanced_days),
                'cities_visited': len(set([day['city'] for day in enhanced_days])),
                'places_visited': len(recommended_places),
                'estimated_total_cost': f"${int(total_cost_min)}-${int(total_cost_max)} USD",
                'daily_average_cost': f"${int((total_cost_min + total_cost_max) / 2 / len(enhanced_days))}",
                'per_person_cost': f"${int(total_cost_min / trip_details['travelers_count'])}-${int(total_cost_max / trip_details['travelers_count'])}"
            },
            'source': 'ai_generated',
            'generation_timestamp': datetime.now().isoformat(),
            'response_type': 'professional_proposal'
        }
        
        return itinerary
    
    def _create_default_activities(self, city, interests):
        """Create default activities for a city"""
        activities = []
        
        # Time slots
        time_slots = [
            ('9:00 AM', f'Morning Exploration of {city}'),
            ('12:30 PM', f'Lunch in {city}'),
            ('2:30 PM', f'Afternoon Discovery in {city}'),
            ('7:00 PM', f'Evening Experience in {city}')
        ]
        
        for time, title in time_slots:
            if 'Lunch' in title:
                description = f'Enjoy traditional Sri Lankan cuisine at a local restaurant'
                category = 'Food'
            elif 'Evening' in title:
                description = f'Relax and enjoy the evening atmosphere of {city}'
                category = 'Leisure'
            else:
                description = f'Discover the attractions and culture of {city}'
                category = 'Sightseeing'
            
            activities.append({
                'time': time,
                'title': title,
                'description': description,
                'location': city,
                'city': city,
                'category': category,
                'duration': '2-3 hours'
            })
        
        return activities
    
    def _estimate_day_cost_value(self, trip_details, city):
        """Estimate day cost as numeric value"""
        budget_values = {
            'budget': 50,
            'mid-range': 100,
            'luxury': 250
        }
        
        base_cost = budget_values.get(trip_details['budget_level'], 100)
        return base_cost * trip_details['travelers_count']
    
    def _parse_cost_range(self, cost_str):
        """Parse cost range from string"""
        try:
            if not cost_str:
                return (50, 100)
            
            if isinstance(cost_str, (int, float)):
                return (cost_str, cost_str * 1.3)
            
            # Remove currency symbols and text
            clean_str = re.sub(r'[^\d.-]', '', str(cost_str))
            if '-' in clean_str:
                parts = clean_str.split('-')
                if len(parts) == 2:
                    min_val = float(parts[0]) if parts[0] else 50
                    max_val = float(parts[1]) if parts[1] else min_val * 1.3
                    return (min_val, max_val)
            
            # Single number
            num = float(clean_str) if clean_str else 50
            return (num, num * 1.3)
        except:
            return (50, 100)
    
    def _select_cities(self, trip_details):
        """Select optimal cities based on trip parameters"""
        duration = trip_details.get('duration_days', 5)
        interests = trip_details.get('interests', ['cultural', 'nature'])
        specific_places = trip_details.get('specific_places', [])
        
        selected = set()
        
        # Get cities for specific places mentioned
        for place_name in specific_places:
            city = self._find_city_for_place(place_name)
            if city:
                selected.add(city)
        
        # Add cities based on interests
        interest_cities = {
            'cultural': ['Kandy', 'Colombo', 'Galle', 'Anuradhapura', 'Polonnaruwa'],
            'nature': ['Nuwara Eliya', 'Ella', 'Horton Plains', 'Kitulgala'],
            'beach': ['Galle', 'Mirissa', 'Bentota', 'Hikkaduwa', 'Arugam Bay'],
            'wildlife': ['Yala', 'Udawalawe', 'Wilpattu'],
            'historical': ['Sigiriya', 'Dambulla', 'Anuradhapura', 'Polonnaruwa'],
            'hill': ['Nuwara Eliya', 'Ella', 'Hatton'],
            'adventure': ['Ella', 'Kitulgala', 'Adam\'s Peak']
        }
        
        for interest in interests:
            if interest in interest_cities:
                for city in interest_cities[interest]:
                    if city in SRI_LANKA_CITIES:
                        selected.add(city)
        
        # Add must-see cities based on duration
        if duration <= 3:
            must_see = ['Colombo', 'Kandy']
        elif duration <= 5:
            must_see = ['Colombo', 'Kandy', 'Sigiriya', 'Galle']
        elif duration <= 7:
            must_see = ['Colombo', 'Kandy', 'Sigiriya', 'Nuwara Eliya', 'Galle']
        else:
            must_see = ['Colombo', 'Kandy', 'Sigiriya', 'Nuwara Eliya', 'Ella', 'Galle', 'Mirissa']
        
        for city in must_see:
            selected.add(city)
        
        # Order logically
        ordered_cities = self._order_cities_logically(list(selected))
        
        # Limit to reasonable number based on duration
        max_cities = min(len(ordered_cities), max(2, duration))
        return ordered_cities[:max_cities]
    
    def _find_city_for_place(self, place_name):
        """Find city for a place"""
        for place in SRI_LANKA_PLACES:
            if place_name.lower() in place['name'].lower():
                return place.get('city')
        return None
    
    def _order_cities_logically(self, cities):
        """Order cities in logical travel route"""
        route_order = [
            'Colombo', 'Negombo', 'Kandy', 'Sigiriya', 'Dambulla',
            'Polonnaruwa', 'Anuradhapura', 'Trincomalee', 'Arugam Bay',
            'Yala', 'Mirissa', 'Galle', 'Bentota', 'Hikkaduwa',
            'Nuwara Eliya', 'Ella'
        ]
        
        ordered = []
        for city in route_order:
            if city in cities:
                ordered.append(city)
        
        # Add any remaining cities
        for city in cities:
            if city not in ordered:
                ordered.append(city)
        
        return ordered
    
    def _get_recommended_places(self, cities, interests):
        """Get recommended places without repetition"""
        recommended = []
        seen_place_ids = set()
        
        for city in cities:
            city_places = get_places_by_city(city)
            
            # Sort by popularity and interest match
            scored_places = []
            for place in city_places:
                if place['id'] in seen_place_ids:
                    continue
                
                score = place.get('popularity', 0)
                
                # Bonus for interest match
                for interest in interests:
                    place_category = place.get('category', '').lower()
                    place_keywords = [kw.lower() for kw in place.get('keywords', [])]
                    
                    if (interest in place_category or
                        any(interest in kw for kw in place_keywords)):
                        score += 5
                
                scored_places.append((place, score))
            
            # Take top places per city
            scored_places.sort(key=lambda x: x[1], reverse=True)
            for place, _ in scored_places[:3]:
                img_result = image_fetcher.get_unique_place_image(
                    place['name'],
                    place['category'],
                    city
                )
                
                enhanced_place = place.copy()
                enhanced_place['image_url'] = img_result['url']
                enhanced_place['image_info'] = img_result
                recommended.append(enhanced_place)
                seen_place_ids.add(place['id'])
        
        return recommended
    
    def _get_popular_destinations(self):
        """Get popular destinations"""
        all_places = sorted(SRI_LANKA_PLACES, key=lambda x: x.get('popularity', 0), reverse=True)
        
        # Take top 10
        top_places = all_places[:10]
        
        # Add images
        for place in top_places:
            img_result = image_fetcher.get_unique_place_image(
                place['name'],
                place['category'],
                place.get('city', 'Sri Lanka')
            )
            place['image_url'] = img_result['url']
        
        return top_places
    
    def _generate_dynamic_fallback_itinerary(self, trip_details, cities):
        """Generate fallback itinerary with dynamic day-by-day planning"""
        print("Generating dynamic fallback itinerary...")
        
        # Create day-by-day plan
        day_plans = self._create_daily_itinerary(trip_details, cities)
        
        # Enhance with images
        enhanced_days = []
        total_cost_min = 0
        total_cost_max = 0
        
        for day_plan in day_plans:
            city_name = day_plan['city']
            
            # Get city info
            city_info = get_city_info(city_name)
            city_coords = get_city_coordinates(city_name)
            
            # Get activities with images
            activities_with_images = []
            for activity in day_plan['activities']:
                img_result = image_fetcher.get_unique_place_image(
                    activity.get('title', city_name),
                    activity.get('type', 'sightseeing'),
                    city_name
                )
                
                enhanced_activity = activity.copy()
                enhanced_activity['image'] = img_result['url']
                enhanced_activity['city'] = city_name
                activities_with_images.append(enhanced_activity)
            
            # Parse cost
            cost_range = self._parse_cost_range(day_plan['estimated_cost'])
            
            enhanced_day = {
                'day': day_plan['day'],
                'city': city_name,
                'theme': day_plan['theme'],
                'accommodation': day_plan['accommodation'],
                'transport': day_plan['transport'],
                'food_recommendations': day_plan['food_recommendations'],
                'estimated_cost': day_plan['estimated_cost'],
                'cost_min': cost_range[0],
                'cost_max': cost_range[1],
                'activities': activities_with_images,
                'key_attractions': day_plan['key_attractions'],
                'travel_notes': f'Enjoy your day in {city_name}',
                'city_info': city_info,
                'coordinates': city_coords
            }
            
            enhanced_days.append(enhanced_day)
            
            # Add to cost totals
            total_cost_min += cost_range[0]
            total_cost_max += cost_range[1]
        
        # Get recommended places
        recommended_places = self._get_recommended_places(cities, trip_details['interests'])
        
        # Calculate unique cities visited
        unique_cities = set([day['city'] for day in enhanced_days])
        
        # Prepare itinerary
        itinerary = {
            'name': trip_details['name'],
            'summary': f"Dynamic {trip_details['duration_days']}-day Sri Lanka adventure visiting {len(unique_cities)} different cities.",
            'duration': trip_details['duration'],
            'duration_days': trip_details['duration_days'],
            'budget': trip_details['budget_level'],
            'budget_level': trip_details['budget_level'],
            'travelers': trip_details['travelers'],
            'travelers_count': trip_details['travelers_count'],
            'interests': trip_details['interests'],
            'specific_places': trip_details.get('specific_places', []),
            'travel_dates': trip_details.get('travel_dates', 'Flexible'),
            'special_requirements': trip_details.get('special_requirements', []),
            'email_requests': trip_details.get('requests', []),
            'days': enhanced_days,
            'inclusions': [
                'All accommodation as per itinerary',
                'Daily breakfast at hotels',
                'Transportation in private vehicle',
                'Professional English-speaking driver/guide',
                'All taxes and service charges',
                'Entrance fees to major attractions'
            ],
            'exclusions': [
                'International flights',
                'Visa fees',
                'Travel insurance',
                'Lunches and dinners (unless specified)',
                'Personal expenses',
                'Optional activities'
            ],
            'customization_note': 'This itinerary can be fully customized based on your preferences.',
            'places': recommended_places,
            'cities': [get_city_info(city) for city in cities],
            'popular_destinations': self._get_popular_destinations(),
            'budget_info': get_budget_categories(
                trip_details['budget_level'],
                trip_details['duration_days'],
                trip_details['travelers_count']
            ),
            'emergency_info': get_emergency_info(),
            'city_images': {city: image_fetcher.get_unique_city_image(city)['url'] for city in cities},
            'stats': {
                'total_days': len(enhanced_days),
                'cities_visited': len(unique_cities),
                'places_visited': len(recommended_places),
                'estimated_total_cost': f"${int(total_cost_min)}-${int(total_cost_max)} USD",
                'daily_average_cost': f"${int((total_cost_min + total_cost_max) / 2 / len(enhanced_days))}",
                'per_person_cost': f"${int(total_cost_min / trip_details['travelers_count'])}-${int(total_cost_max / trip_details['travelers_count'])}"
            },
            'source': 'dynamic_algorithmic',
            'generation_timestamp': datetime.now().isoformat(),
            'response_type': 'dynamic_itinerary'
        }
        
        return itinerary

# Initialize itinerary generator
itinerary_generator = AIItineraryGenerator(
    groq_api_key=app.config['GROQ_API_KEY'],
    groq_model=app.config['GROQ_MODEL']
)

# Utility functions
def get_city_coordinates(city_name):
    """Get coordinates for a city"""
    if city_name in SRI_LANKA_CITIES:
        return {
            'lat': SRI_LANKA_CITIES[city_name]['lat'],
            'lon': SRI_LANKA_CITIES[city_name]['lon']
        }
    return {'lat': 7.8731, 'lon': 80.7718}

def get_places_by_city(city_name):
    """Get all places for a specific city"""
    return [place for place in SRI_LANKA_PLACES if place.get('city') == city_name]

def get_city_info(city_name):
    """Get information about a city"""
    if city_name in SRI_LANKA_CITIES:
        info = SRI_LANKA_CITIES[city_name].copy()
        info['name'] = city_name
        img_result = image_fetcher.get_unique_city_image(city_name)
        info['image_url'] = img_result['url']
        info['image_info'] = img_result
        info['places_count'] = len(get_places_by_city(city_name))
        
        # Description based on city type
        type_descriptions = {
            'capital': f"{city_name} is the bustling capital city and commercial hub of Sri Lanka.",
            'cultural': f"{city_name} is a cultural heartland with rich traditions and heritage sites.",
            'beach': f"{city_name} offers beautiful beaches and coastal experiences with water activities.",
            'historical': f"{city_name} is rich in historical and archaeological UNESCO World Heritage sites.",
            'hill': f"{city_name} is located in Sri Lanka's scenic hill country with cool climate and tea plantations.",
            'wildlife': f"{city_name} is known for its wildlife sanctuaries and natural beauty."
        }
        
        description = f"Explore {city_name} in {info['region']}."
        for type_key, desc in type_descriptions.items():
            if type_key in info.get('type', ''):
                description = desc
                break
        
        info['description'] = description
        return info
    return None

def get_emergency_info():
    """Get emergency information"""
    return {
        'police': '119',
        'ambulance': '110',
        'fire': '110',
        'tourist_police': '+94 11 242 1052',
        'emergency_services': '112',
        'important_notes': [
            'Keep digital copies of passport and visa',
            'Register with your embassy upon arrival',
            'Save local emergency numbers in your phone',
            'Carry travel insurance details at all times',
            'Drink bottled water only'
        ]
    }

def get_budget_categories(budget_level="mid-range", duration_days=7, travelers=2):
    """Get budget planning categories"""
    base_costs = {
        'budget': {'accommodation': 15, 'food': 8, 'transport': 8, 'activities': 15},
        'mid-range': {'accommodation': 40, 'food': 15, 'transport': 20, 'activities': 30},
        'luxury': {'accommodation': 120, 'food': 40, 'transport': 50, 'activities': 80}
    }
    
    level_key = budget_level if budget_level in base_costs else 'mid-range'
    
    costs = base_costs[level_key]
    
    accommodation_multiplier = travelers
    food_multiplier = travelers
    transport_multiplier = min(travelers, 4)
    
    categories = [
        {
            'category': 'Accommodation',
            'budget': {
                'budget': f'${int(costs["accommodation"] * accommodation_multiplier)}-${int(costs["accommodation"] * accommodation_multiplier * 1.5)}',
                'mid-range': f'${int(costs["accommodation"] * accommodation_multiplier * 1.5)}-${int(costs["accommodation"] * accommodation_multiplier * 2.5)}',
                'luxury': f'${int(costs["accommodation"] * accommodation_multiplier * 3)}-${int(costs["accommodation"] * accommodation_multiplier * 6)}+'
            },
            'icon': 'bed',
            'daily_cost': costs["accommodation"] * accommodation_multiplier
        },
        {
            'category': 'Food & Dining',
            'budget': {
                'budget': f'${int(costs["food"] * food_multiplier)}-${int(costs["food"] * food_multiplier * 1.5)}',
                'mid-range': f'${int(costs["food"] * food_multiplier * 1.5)}-${int(costs["food"] * food_multiplier * 2.5)}',
                'luxury': f'${int(costs["food"] * food_multiplier * 2.5)}-${int(costs["food"] * food_multiplier * 5)}+'
            },
            'icon': 'utensils',
            'daily_cost': costs["food"] * food_multiplier
        },
        {
            'category': 'Transport',
            'budget': {
                'budget': f'${int(costs["transport"] * transport_multiplier)}-${int(costs["transport"] * transport_multiplier * 1.5)}',
                'mid-range': f'${int(costs["transport"] * transport_multiplier * 1.5)}-${int(costs["transport"] * transport_multiplier * 2.5)}',
                'luxury': f'${int(costs["transport"] * transport_multiplier * 2)}-${int(costs["transport"] * transport_multiplier * 4)}+'
            },
            'icon': 'car',
            'daily_cost': costs["transport"] * transport_multiplier
        },
        {
            'category': 'Activities',
            'budget': {
                'budget': f'${int(costs["activities"] * travelers)}-${int(costs["activities"] * travelers * 1.5)}',
                'mid-range': f'${int(costs["activities"] * travelers * 1.5)}-${int(costs["activities"] * travelers * 2.5)}',
                'luxury': f'${int(costs["activities"] * travelers * 2)}-${int(costs["activities"] * travelers * 4)}+'
            },
            'icon': 'ticket',
            'daily_cost': costs["activities"] * travelers
        }
    ]
    
    total_daily = sum([cat['daily_cost'] for cat in categories])
    total_min = total_daily * duration_days
    total_max = total_daily * 1.5 * duration_days
    
    totals = {
        'budget': f'${int(total_min)}-${int(total_max)}',
        'mid-range': f'${int(total_min * 1.5)}-${int(total_max * 1.5)}',
        'luxury': f'${int(total_min * 3)}-${int(total_max * 3)}+'
    }
    
    return {
        'categories': categories,
        'total': totals.get(level_key, totals['mid-range']),
        'level': budget_level,
        'duration_days': duration_days,
        'travelers': travelers,
        'total_min': int(total_min),
        'total_max': int(total_max)
    }

# Flask Routes
@app.route('/')
def home():
    """Home page"""
    return render_template('home.html')

@app.route('/template/<int:template_num>')
def template_view(template_num):
    """Render specific template"""
    templates = {1: 'index.html', 2: 'index1.html', 3: 'index2.html'}
    if template_num not in templates:
        return redirect('/')
    
    session_id = request.args.get('session_id', '')
    return render_template(templates[template_num], session_id=session_id)

@app.route('/api/process-email', methods=['POST'])
def process_email():
    """Process email and generate itinerary"""
    try:
        email_content = request.form.get('email_text', '')
        
        if not email_content or len(email_content) < 10:
            return jsonify({'success': False, 'error': 'Please provide email content (at least 10 characters)'}), 400
        
        session_id = str(uuid.uuid4())
        
        print(f"Processing email with {len(email_content)} characters...")
        print(f"Email content preview: {email_content[:200]}...")
        
        # Extract trip details using enhanced parser
        trip_details = email_parser.extract_trip_details(email_content)
        
        print(f"Extracted trip details:")
        print(f" Duration: {trip_details['duration_days']} days")
        print(f" Travelers: {trip_details['travelers_count']} people")
        print(f" Budget: {trip_details['budget_level']}")
        print(f" Interests: {trip_details['interests']}")
        print(f" Specific places: {trip_details['specific_places']}")
        print(f" Travel dates: {trip_details.get('travel_dates', 'Flexible')}")
        print(f" Special requirements: {trip_details.get('special_requirements', [])}")
        print(f" Email type: {trip_details.get('email_type', 'unknown')}")
        print(f" Source: {trip_details.get('source', 'unknown')}")
        
        # Generate itinerary using AI with dynamic day-by-day planning
        itinerary = itinerary_generator.generate_detailed_itinerary(trip_details)
        
        # Store in session
        user_sessions[session_id] = {
            'trip_details': trip_details,
            'itinerary': itinerary,
            'created_at': datetime.now().isoformat(),
            'email_preview': email_content[:200] + '...' if len(email_content) > 200 else email_content
        }
        
        print(f"Generated itinerary:")
        print(f" Name: {itinerary['name']}")
        print(f" Days: {len(itinerary['days'])}")
        print(f" Unique cities: {itinerary['stats']['cities_visited']}")
        print(f" Total cost: {itinerary['stats']['estimated_total_cost']}")
        print(f" Source: {itinerary.get('source', 'unknown')}")
        print(f" Response type: {itinerary.get('response_type', 'unknown')}")
        
        # Print day-by-day plan
        print("\nDay-by-Day Plan:")
        for day in itinerary['days']:
            print(f"  Day {day['day']}: {day['city']} - {day['theme']}")
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'preview': {
                'name': itinerary['name'],
                'duration': itinerary['duration'],
                'duration_days': itinerary['duration_days'],
                'budget': itinerary['budget'],
                'travelers': itinerary['travelers'],
                'travelers_count': itinerary['travelers_count'],
                'interests': itinerary['interests'][:3],
                'specific_places': itinerary['specific_places'][:3],
                'days_count': len(itinerary['days']),
                'cities_count': itinerary['stats']['cities_visited'],
                'total_cost': itinerary['stats']['estimated_total_cost'],
                'per_person_cost': itinerary['stats'].get('per_person_cost', ''),
                'ai_generated': itinerary.get('source') == 'ai_generated',
                'summary': itinerary.get('summary', ''),
                'response_type': itinerary.get('response_type', 'itinerary'),
                'day_plan': [f"Day {day['day']}: {day['city']}" for day in itinerary['days'][:5]]
            }
        })
        
    except Exception as e:
        print(f"Error processing email: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/get-itinerary/<session_id>/<int:template_num>')
def get_itinerary(session_id, template_num):
    """Get itinerary for session and template"""
    try:
        if session_id not in user_sessions:
            print(f"Session not found: {session_id}")
            return jsonify({'success': False, 'error': 'Session not found. Please generate a new itinerary.'}), 404
        
        session = user_sessions[session_id]
        
        return jsonify({
            'success': True,
            'itinerary': session['itinerary'],
            'trip_details': session['trip_details']
        })
    except Exception as e:
        print(f"Error getting itinerary: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/budget-info')
def budget_info():
    """Get budget information"""
    level = request.args.get('level', 'mid-range')
    duration = int(request.args.get('duration', 7))
    travelers = int(request.args.get('travelers', 2))
    return jsonify(get_budget_categories(level, duration, travelers))

@app.route('/api/emergency-info')
def emergency_info():
    """Get emergency information"""
    return jsonify(get_emergency_info())

@app.route('/api/places')
def get_places():
    """Get all places with images"""
    places_with_images = []
    seen_images = set()
    
    for place in SRI_LANKA_PLACES:
        place_copy = place.copy()
        img_result = image_fetcher.get_unique_place_image(
            place['name'],
            place['category'],
            place.get('city', 'Sri Lanka')
        )
        
        if img_result['url'] not in seen_images:
            place_copy['image_url'] = img_result['url']
            places_with_images.append(place_copy)
            seen_images.add(img_result['url'])
    
    random.shuffle(places_with_images)
    return jsonify(places_with_images[:20])

@app.route('/api/cities')
def get_cities():
    """Get all Sri Lankan cities with images"""
    cities_with_images = []
    seen_images = set()
    
    for city_name, city_data in SRI_LANKA_CITIES.items():
        city_info = city_data.copy()
        city_info['name'] = city_name
        
        img_result = image_fetcher.get_unique_city_image(city_name)
        
        if img_result['url'] not in seen_images:
            city_info['image_url'] = img_result['url']
            city_info['places_count'] = len(get_places_by_city(city_name))
            cities_with_images.append(city_info)
            seen_images.add(img_result['url'])
    
    return jsonify(cities_with_images)

@app.route('/api/test')
def test_api():
    """Test API endpoint"""
    return jsonify({
        'success': True,
        'message': 'API is working',
        'timestamp': datetime.now().isoformat(),
        'sessions': len(user_sessions),
        'groq_available': bool(app.config['GROQ_API_KEY']),
        'unsplash_available': bool(app.config['UNSPLASH_ACCESS_KEY']),
        'pexels_available': bool(app.config['PEXELS_API_KEY'])
    })

@app.route('/static/js/<path:filename>')
def serve_js(filename):
    """Serve JavaScript files"""
    return send_from_directory('static/js', filename)

# Cleanup old sessions
def cleanup_sessions():
    """Remove sessions older than 24 hours"""
    now = datetime.now()
    expired = []
    for session_id, session in user_sessions.items():
        created = datetime.fromisoformat(session['created_at'])
        if now - created > timedelta(hours=24):
            expired.append(session_id)
    
    for session_id in expired:
        del user_sessions[session_id]
    if expired:
        print(f"Cleaned up {len(expired)} expired sessions")

if __name__ == '__main__':
    cleanup_sessions()
    
    port = int(os.environ.get('PORT', 5000))
    print("=" * 70)
    print("SRI LANKA AI ITINERARY GENERATOR - DYNAMIC DAY-BY-DAY VERSION")
    print("=" * 70)
    print(f"GROQ API: {'ENABLED' if app.config['GROQ_API_KEY'] else 'DISABLED'}")
    print(f"GROQ Model: {app.config['GROQ_MODEL']}")
    print(f"Unsplash API: {'ENABLED' if app.config['UNSPLASH_ACCESS_KEY'] else 'DISABLED'}")
    print(f"Pexels API: {'ENABLED' if app.config['PEXELS_API_KEY'] else 'DISABLED'}")
    print(f"Server Port: {port}")
    print(f"Server URL: http://localhost:{port}")
    print("=" * 70)
    print("Features:")
    print("- Dynamic day-by-day itinerary generation")
    print("- Different city each day (when possible)")
    print("- Interest-based activity selection")
    print("- Real images from Unsplash/Pexels")
    print("- Budget calculations for groups")
    print("- Professional tour proposals")
    print("=" * 70)
    
    app.run(host='0.0.0.0', port=port, debug=True)