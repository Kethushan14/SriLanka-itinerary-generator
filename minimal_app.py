from flask import Flask, render_template, request, jsonify
import json
import random
import requests
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key')

class SimpleEmailReader:
    def extract_trip_details(self, email_content):
        """Simple email extraction"""
        text = email_content.lower()
        
        details = {
            'destination': 'Sri Lanka',
            'duration': self._extract_duration(text),
            'budget': self._extract_budget(text),
            'interests': self._extract_interests(text),
            'travelers': self._extract_travelers(text),
            'preferences': self._extract_preferences(text)
        }
        
        return details
    
    def _extract_duration(self, text):
        patterns = [r'(\d+)\s*(?:days?|nights?)', r'for\s+(\d+)\s*(?:days?|nights?)']
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return f"{match.group(1)} days"
        return "7 days"
    
    def _extract_budget(self, text):
        if any(word in text for word in ['luxury', 'premium', '5-star']):
            return 'luxury'
        elif any(word in text for word in ['budget', 'cheap', 'economy']):
            return 'budget'
        return 'mid-range'
    
    def _extract_interests(self, text):
        interests = []
        categories = {
            'beach': ['beach', 'sea', 'ocean', 'coastal'],
            'culture': ['culture', 'historical', 'temple', 'ruins'],
            'nature': ['nature', 'wildlife', 'national park', 'elephant'],
            'adventure': ['adventure', 'hiking', 'safari', 'trekking']
        }
        
        for category, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                interests.append(category)
        
        return interests if interests else ['culture', 'nature']
    
    def _extract_travelers(self, text):
        match = re.search(r'(\d+)\s*(?:people|persons|travelers)', text)
        return match.group(1) if match else '2'
    
    def _extract_preferences(self, text):
        prefs = []
        if 'vegetarian' in text:
            prefs.append('vegetarian')
        if 'family' in text or 'children' in text:
            prefs.append('family friendly')
        return ', '.join(prefs)

class SimpleItineraryGenerator:
    def __init__(self):
        self.places = {
            'historical': ['Sigiriya Rock Fortress', 'Polonnaruwa', 'Anuradhapura', 'Galle Fort'],
            'cultural': ['Temple of the Sacred Tooth Relic', 'Kandy Cultural Show', 'Colombo Museum'],
            'nature': ['Yala National Park', 'Udawalawe Elephant Transit Home', 'Sinharaja Rain Forest'],
            'beach': ['Mirissa Beach', 'Unawatuna Beach', 'Bentota Beach'],
            'adventure': ['Ella Rock Hike', 'Adams Peak', 'Whale Watching Mirissa']
        }
        
        self.templates = {
            'cultural': 'Cultural Explorer - Discover ancient heritage',
            'nature': 'Nature Lover - Wildlife and scenic beauty',
            'beach': 'Beach Relaxation - Sun, sand and sea'
        }
    
    def generate_itineraries(self, trip_details):
        duration = self._parse_duration(trip_details.get('duration', '7 days'))
        interests = trip_details.get('interests', [])
        
        itineraries = []
        for template_name in list(self.templates.keys())[:3]:
            itinerary = self._create_itinerary(template_name, duration, trip_details)
            itineraries.append(itinerary)
        
        return itineraries
    
    def _parse_duration(self, duration_str):
        try:
            return int(duration_str.split()[0])
        except:
            return 7
    
    def _create_itinerary(self, template_name, days, trip_details):
        itinerary = {
            'name': template_name.capitalize(),
            'description': self.templates.get(template_name, 'Sri Lanka Adventure'),
            'duration': f"{days} days",
            'budget_level': trip_details.get('budget', 'mid-range'),
            'total_estimated_cost': self._estimate_cost(trip_details.get('budget', 'mid-range'), days),
            'days': []
        }
        
        for day in range(1, days + 1):
            day_plan = {
                'day': day,
                'theme': ['Cultural', 'Nature', 'Beach', 'Adventure'][(day-1) % 4],
                'activities': []
            }
            
            # Add 2-3 activities per day
            for time_slot in ['Morning', 'Afternoon', 'Evening'][:random.randint(2,3)]:
                activity = {
                    'time': time_slot,
                    'activity': f"Visit {random.choice(self.places.get(day_plan['theme'].lower(), self.places['cultural']))}",
                    'location': f"Sri Lanka Location {day}",
                    'description': f"Experience Sri Lanka's beauty in {day_plan['theme'].lower()} theme",
                    'duration': f"{random.randint(2,4)} hours"
                }
                day_plan['activities'].append(activity)
            
            itinerary['days'].append(day_plan)
        
        return itinerary
    
    def _estimate_cost(self, budget, days):
        costs = {'budget': 50, 'mid-range': 150, 'luxury': 400}
        base = costs.get(budget, 150) * days
        return f"${base} - ${base * 1.5} USD"
    
    def get_location_image(self, location_name):
        # Fallback images
        images = [
            "https://images.unsplash.com/photo-1551632811-561732d1e306?w=800&auto=format",
            "https://images.unsplash.com/photo-1516483638261-f4dbaf036963?w-800&auto=format",
            "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&auto=format"
        ]
        return random.choice(images)

# Initialize
import re
email_reader = SimpleEmailReader()
itinerary_gen = SimpleItineraryGenerator()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/process-email', methods=['POST'])
def process_email():
    try:
        email_content = request.form.get('email_text', '')
        
        if not email_content:
            return jsonify({'error': 'No email content provided'}), 400
        
        # Extract trip details
        trip_details = email_reader.extract_trip_details(email_content)
        
        # Generate itineraries
        itineraries = itinerary_gen.generate_itineraries(trip_details)
        
        # Add images
        for itinerary in itineraries:
            for day in itinerary.get('days', []):
                for activity in day.get('activities', []):
                    activity['image_url'] = itinerary_gen.get_location_image(activity['location'])
        
        return jsonify({
            'success': True,
            'trip_details': trip_details,
            'itineraries': itineraries
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate-itinerary', methods=['POST'])
def generate_itinerary():
    try:
        data = request.json
        
        trip_details = {
            'duration': data.get('duration', '7 days'),
            'budget': data.get('budget', 'mid-range'),
            'interests': data.get('interests', []),
            'travel_style': data.get('travel_style', 'balanced')
        }
        
        # Generate itineraries
        itineraries = itinerary_gen.generate_itineraries(trip_details)
        
        # Add images
        for itinerary in itineraries:
            for day in itinerary.get('days', []):
                for activity in day.get('activities', []):
                    activity['image_url'] = itinerary_gen.get_location_image(activity['location'])
        
        return jsonify({
            'success': True,
            'itineraries': itineraries
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)