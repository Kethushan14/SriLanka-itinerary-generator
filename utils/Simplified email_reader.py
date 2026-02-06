import re
import json
from datetime import datetime
from email import message_from_string
from email.header import decode_header

class EmailReader:
    def __init__(self):
        self.sri_lanka_keywords = [
            'sri lanka', 'colombo', 'kandy', 'galle', 'sigiriya',
            'ella', 'mirissa', 'nuwara eliya', 'polonnaruwa',
            'anuradhapura', 'yala', 'udawalawe', 'adam\'s peak',
            'temple of tooth', 'dambulla', 'bentota', 'hikkaduwa',
            'unawatuna', 'negombo', 'trincomalee', 'jaffna'
        ]
    
    def extract_trip_details(self, email_content):
        """Extract trip details from email content"""
        try:
            # Try to parse as proper email
            email_msg = message_from_string(email_content)
            
            # Get subject
            subject = self._decode_header(email_msg.get('Subject', ''))
            
            # Get body
            body = self._get_email_body(email_msg)
            
            if not body:
                body = email_content
            
            # Combine subject and body for analysis
            full_text = f"{subject}\n\n{body}"
            
        except:
            # If not a proper email, use content as is
            full_text = email_content
        
        # Extract details using patterns
        details = {
            'destination': self._extract_destination(full_text),
            'duration': self._extract_duration(full_text),
            'dates': self._extract_dates(full_text),
            'budget': self._extract_budget(full_text),
            'interests': self._extract_interests(full_text),
            'travelers': self._extract_travelers(full_text),
            'preferences': self._extract_preferences(full_text),
            'raw_text': full_text[:500]  # Keep first 500 chars for reference
        }
        
        return details
    
    def _decode_header(self, header):
        """Decode email header"""
        try:
            decoded_parts = decode_header(header)
            decoded_string = ""
            for part, encoding in decoded_parts:
                if isinstance(part, bytes):
                    if encoding:
                        decoded_string += part.decode(encoding)
                    else:
                        decoded_string += part.decode('utf-8', errors='ignore')
                else:
                    decoded_string += part
            return decoded_string
        except:
            return header
    
    def _get_email_body(self, email_msg):
        """Extract email body - simplified version"""
        body = ""
        
        if email_msg.is_multipart():
            for part in email_msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            # Try UTF-8 first, then fallback to latin-1
                            try:
                                body = payload.decode('utf-8')
                            except UnicodeDecodeError:
                                body = payload.decode('latin-1', errors='ignore')
                        break
                    except:
                        pass
        else:
            try:
                payload = email_msg.get_payload(decode=True)
                if payload:
                    try:
                        body = payload.decode('utf-8')
                    except UnicodeDecodeError:
                        body = payload.decode('latin-1', errors='ignore')
            except:
                pass
        
        return body
    
    def _extract_destination(self, text):
        """Extract destination from text"""
        text_lower = text.lower()
        
        # Check for Sri Lanka references
        if any(keyword in text_lower for keyword in self.sri_lanka_keywords):
            return "Sri Lanka"
        
        return "Sri Lanka"  # Default for this app
    
    def _extract_duration(self, text):
        """Extract trip duration"""
        patterns = [
            r'(\d+)\s*(?:days?|nights?)',
            r'for\s+(\d+)\s*(?:days?|nights?)',
            r'duration:\s*(\d+)\s*(?:days?|nights?)',
            r'(\d+)\s*day trip',
            r'(\d+)\s*-?\s*(\d+)\s*days?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                if len(match.groups()) > 1:
                    return f"{match.group(1)}-{match.group(2)} days"
                return f"{match.group(1)} days"
        
        return "7 days"  # Default
    
    def _extract_dates(self, text):
        """Extract travel dates"""
        patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})',
            r'from\s+([^,]+?)\s+to\s+([^,]+)',
            r'date[s]?:\s*([^,\n]+)'
        ]
        
        dates = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    dates.extend([m for m in match if m])
                else:
                    dates.append(match)
        
        return dates[:2] if dates else []
    
    def _extract_budget(self, text):
        """Extract budget information"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['luxury', 'premium', 'expensive', '5-star', 'five star']):
            return 'luxury'
        elif any(word in text_lower for word in ['budget', 'cheap', 'economy', 'low cost', 'backpacker']):
            return 'budget'
        elif any(word in text_lower for word in ['mid-range', 'moderate', 'standard', 'comfortable']):
            return 'mid-range'
        
        # Look for budget amounts
        patterns = [
            r'\$(\d+(?:,\d+)*(?:\.\d+)?)',
            r'USD\s*(\d+(?:,\d+)*(?:\.\d+)?)',
            r'budget.*?\$(\d+(?:,\d+)*(?:\.\d+)?)',
            r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:dollars|usd)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount = match.group(1).replace(',', '')
                try:
                    amount_num = float(amount)
                    if amount_num < 1000:
                        return 'budget'
                    elif amount_num < 3000:
                        return 'mid-range'
                    else:
                        return 'luxury'
                except:
                    pass
        
        return 'mid-range'  # Default
    
    def _extract_interests(self, text):
        """Extract travel interests"""
        text_lower = text.lower()
        interests = []
        
        interest_categories = {
            'beach': ['beach', 'coastal', 'sea', 'ocean', 'swim', 'surf'],
            'culture': ['culture', 'historical', 'heritage', 'temple', 'ruins', 'museum'],
            'adventure': ['adventure', 'hiking', 'trekking', 'climbing', 'safari'],
            'nature': ['nature', 'wildlife', 'national park', 'forest', 'elephant'],
            'relaxation': ['relax', 'spa', 'wellness', 'yoga', 'meditation'],
            'food': ['food', 'cuisine', 'cooking', 'restaurant', 'local food']
        }
        
        for category, keywords in interest_categories.items():
            if any(keyword in text_lower for keyword in keywords):
                interests.append(category)
        
        return list(set(interests)) if interests else ['culture', 'nature']
    
    def _extract_travelers(self, text):
        """Extract number of travelers"""
        patterns = [
            r'(\d+)\s*(?:people|persons|travelers|adults)',
            r'group of\s*(\d+)',
            r'(\d+)\s*of us',
            r'traveling with\s*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                return match.group(1)
        
        return '2'
    
    def _extract_preferences(self, text):
        """Extract any special preferences"""
        preferences = []
        
        # Look for specific mentions
        if 'vegetarian' in text.lower():
            preferences.append('vegetarian')
        if 'vegan' in text.lower():
            preferences.append('vegan')
        if 'family' in text.lower() or 'children' in text.lower():
            preferences.append('family friendly')
        if 'honeymoon' in text.lower() or 'romantic' in text.lower():
            preferences.append('romantic')
        if 'solo' in text.lower():
            preferences.append('solo travel')
        if 'accessible' in text.lower() or 'accessibility' in text.lower():
            preferences.append('accessible')
        
        return ', '.join(preferences) if preferences else ''