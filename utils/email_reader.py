import re
import json
import requests
from config import Config

class EnhancedEmailReader:
    def __init__(self):
        self.groq_api_key = Config.GROQ_API_KEY
        self.groq_url = "https://api.groq.com/openai/v1/chat/completions"
        
    def extract_trip_details_groq(self, email_content):
        """Extract trip details using GROQ AI for better accuracy"""
        
        prompt = f"""Extract travel details from this email and return as JSON with exact values:
        
        Email: {email_content}
        
        Extract these exact details:
        1. Destination (should be "Sri Lanka" if mentioned, otherwise "Sri Lanka")
        2. Duration in days (extract number of days from phrases like "7 days", "1 week", etc.)
        3. Number of travelers (extract exact number)
        4. Budget level (classify as "budget", "mid-range", or "luxury" based on keywords)
        5. Interests (list of interests mentioned: beach, historical, nature, adventure, cultural, wildlife, etc.)
        6. Travel dates (if mentioned, format as "YYYY-MM-DD to YYYY-MM-DD")
        7. Specific places mentioned in Sri Lanka
        8. Special requirements (dietary, accessibility, etc.)
        
        Return ONLY JSON in this format:
        {{
            "destination": "string",
            "duration_days": number,
            "travelers_count": number,
            "budget_level": "string",
            "interests": ["string"],
            "travel_dates": "string",
            "specific_places": ["string"],
            "special_requirements": ["string"],
            "email_summary": "string"
        }}"""
        
        try:
            headers = {
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "mixtral-8x7b-32768",
                "messages": [
                    {"role": "system", "content": "You are a travel itinerary expert that extracts precise details from emails. Always return valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 1000
            }
            
            response = requests.post(self.groq_url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                
                # Extract JSON from response
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    extracted_data = json.loads(json_match.group())
                    return self._process_groq_data(extracted_data)
                    
        except Exception as e:
            print(f"GROQ API error: {str(e)}")
        
        # Fallback to regex-based extraction
        return self.extract_trip_details_regex(email_content)
    
    def extract_trip_details_regex(self, email_content):
        """Fallback regex-based extraction"""
        text = email_content.lower()
        
        details = {
            'destination': 'Sri Lanka',
            'duration': self._extract_duration(text),
            'budget': self._extract_budget(text),
            'interests': self._extract_interests(text),
            'travelers': self._extract_travelers(text),
            'preferences': self._extract_preferences(text),
            'specific_places': self._extract_specific_places(email_content),
            'duration_days': self._parse_duration_to_days(self._extract_duration(text))
        }
        
        return details
    
    def _process_groq_data(self, groq_data):
        """Process GROQ extracted data into our format"""
        return {
            'destination': groq_data.get('destination', 'Sri Lanka'),
            'duration_days': groq_data.get('duration_days', 7),
            'duration': f"{groq_data.get('duration_days', 7)} days",
            'budget_level': groq_data.get('budget_level', 'mid-range'),
            'interests': groq_data.get('interests', ['historical', 'nature']),
            'travelers': f"{groq_data.get('travelers_count', 2)} people",
            'travelers_count': groq_data.get('travelers_count', 2),
            'specific_places': groq_data.get('specific_places', []),
            'preferences': ', '.join(groq_data.get('special_requirements', [])),
            'travel_dates': groq_data.get('travel_dates', 'Flexible'),
            'name': f"Sri Lanka {groq_data.get('interests', ['Adventure'])[0]} Adventure"
        }
    
    def _extract_specific_places(self, text):
        """Extract specific Sri Lankan places mentioned"""
        sri_lanka_places = [
            'sigiriya', 'kandy', 'galle', 'colombo', 'ella', 'nuwara eliya',
            'yala', 'mirissa', 'unawatuna', 'bentota', 'arugam bay', 'hikkaduwa',
            'dambulla', 'polonnaruwa', 'anuradhapura', 'trincomalee', 'jaffna'
        ]
        
        mentioned_places = []
        for place in sri_lanka_places:
            if place in text.lower():
                mentioned_places.append(place.title())
        
        return mentioned_places
    
    def _extract_duration(self, text):
        match = re.search(r'(\d+)\s*(?:days?|nights?)', text)
        return f"{match.group(1) if match else '7'} days"
    
    def _parse_duration_to_days(self, duration_str):
        try:
            return int(duration_str.split()[0])
        except:
            return 7
    
    def _extract_budget(self, text):
        if any(word in text for word in ['luxury', 'premium', '5-star', 'five star']):
            return 'luxury'
        elif any(word in text for word in ['budget', 'cheap', 'economy', 'low-cost']):
            return 'budget'
        return 'mid-range'
    
    def _extract_interests(self, text):
        interests = []
        interest_map = {
            'beach': ['beach', 'sea', 'ocean', 'coastal', 'sunbathing', 'swimming'],
            'historical': ['historical', 'history', 'heritage', 'ancient', 'ruins', 'temple'],
            'nature': ['nature', 'wildlife', 'jungle', 'forest', 'national park'],
            'adventure': ['adventure', 'hiking', 'trekking', 'climbing', 'rafting'],
            'cultural': ['cultural', 'culture', 'traditional', 'local', 'village'],
            'wildlife': ['wildlife', 'safari', 'elephant', 'leopard', 'birds']
        }
        
        for interest, keywords in interest_map.items():
            if any(keyword in text for keyword in keywords):
                interests.append(interest)
        
        return interests if interests else ['historical', 'nature']
    
    def _extract_travelers(self, text):
        match = re.search(r'(\d+)\s*(?:people|persons|travelers|adults)', text)
        return match.group(1) if match else '2'
    
    def _extract_preferences(self, text):
        prefs = []
        if any(word in text for word in ['vegetarian', 'vegan']):
            prefs.append('vegetarian')
        if any(word in text for word in ['family', 'children', 'kids']):
            prefs.append('family friendly')
        if any(word in text for word in ['accessible', 'disability']):
            prefs.append('accessible')
        return ', '.join(prefs)