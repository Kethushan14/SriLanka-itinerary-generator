import requests
import random
import concurrent.futures
from typing import List, Dict, Optional
from config import Config

class ImageFetcher:
    def __init__(self):
        self.pexels_key = Config.PEXELS_API_KEY
        self.unsplash_key = Config.UNSPLASH_ACCESS_KEY
        self.timeout = 15
        self.max_workers = 4
        
    def get_city_image(self, city_name: str, min_images: int = 10) -> List[Dict]:
        """Get multiple city images from multiple sources with fallback"""
        
        all_images = []
        
        # Create search queries
        queries = [
            f"{city_name} Sri Lanka tourism",
            f"{city_name} city Sri Lanka",
            f"{city_name} landscape Sri Lanka",
            f"{city_name} travel",
            f"{city_name} attractions",
            f"Sri Lanka {city_name}",
            f"{city_name} tourist places",
            f"{city_name} sightseeing",
            f"{city_name} culture",
            f"{city_name} architecture"
        ]
        
        # Try to fetch from both APIs concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit tasks for Pexels
            pexels_futures = []
            if self.pexels_key:
                for query in queries:
                    future = executor.submit(self._try_pexels_multiple, query, max_results=3)
                    pexels_futures.append(future)
            
            # Submit tasks for Unsplash
            unsplash_futures = []
            if self.unsplash_key:
                for query in queries:
                    future = executor.submit(self._try_unsplash_multiple, query, max_results=3)
                    unsplash_futures.append(future)
            
            # Collect results from Pexels
            for future in concurrent.futures.as_completed(pexels_futures):
                try:
                    result = future.result(timeout=self.timeout)
                    if result:
                        all_images.extend(result)
                except Exception as e:
                    print(f"Error fetching from Pexels: {str(e)}")
            
            # Collect results from Unsplash
            for future in concurrent.futures.as_completed(unsplash_futures):
                try:
                    result = future.result(timeout=self.timeout)
                    if result:
                        all_images.extend(result)
                except Exception as e:
                    print(f"Error fetching from Unsplash: {str(e)}")
        
        # Remove duplicates based on URL
        unique_images = []
        seen_urls = set()
        for image in all_images:
            if image['url'] not in seen_urls:
                seen_urls.add(image['url'])
                unique_images.append(image)
        
        # If we don't have enough images, add fallback images
        if len(unique_images) < min_images:
            additional_needed = min_images - len(unique_images)
            for i in range(additional_needed):
                fallback = self._get_fallback_image(i % len(self._get_fallback_images()))
                if fallback not in unique_images:
                    unique_images.append(fallback)
        
        # Return up to min_images (or all if more)
        return unique_images[:max(min_images, 15)]
    
    def get_place_image(self, place_name: str, category: str = None, city: str = None, min_images: int = 10) -> List[Dict]:
        """Get multiple place images from multiple sources"""
        
        all_images = []
        
        # Create search queries
        queries = []
        
        # Base queries with place name
        queries.extend([
            f"{place_name} Sri Lanka",
            f"{place_name} tourist attraction",
            f"{place_name} sightseeing",
            f"{place_name} travel",
        ])
        
        # Add category-specific queries
        if category:
            queries.extend([
                f"{category} Sri Lanka {place_name}",
                f"{category} tourist attraction Sri Lanka",
                f"{place_name} {category}"
            ])
        
        # Add city-specific queries
        if city:
            queries.extend([
                f"{city} Sri Lanka {place_name}",
                f"{place_name} {city} Sri Lanka",
                f"{city} tourist attractions"
            ])
        
        # Add generic Sri Lanka queries
        queries.extend([
            "Sri Lanka tourism",
            "Sri Lanka travel",
            "Sri Lanka attractions",
            "Sri Lanka beautiful places"
        ])
        
        # Try to fetch from both APIs concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit tasks for Pexels
            pexels_futures = []
            if self.pexels_key:
                for query in queries:
                    future = executor.submit(self._try_pexels_multiple, query, max_results=3)
                    pexels_futures.append(future)
            
            # Submit tasks for Unsplash
            unsplash_futures = []
            if self.unsplash_key:
                for query in queries:
                    future = executor.submit(self._try_unsplash_multiple, query, max_results=3)
                    unsplash_futures.append(future)
            
            # Collect results from Pexels
            for future in concurrent.futures.as_completed(pexels_futures):
                try:
                    result = future.result(timeout=self.timeout)
                    if result:
                        all_images.extend(result)
                except Exception as e:
                    print(f"Error fetching from Pexels: {str(e)}")
            
            # Collect results from Unsplash
            for future in concurrent.futures.as_completed(unsplash_futures):
                try:
                    result = future.result(timeout=self.timeout)
                    if result:
                        all_images.extend(result)
                except Exception as e:
                    print(f"Error fetching from Unsplash: {str(e)}")
        
        # Remove duplicates based on URL
        unique_images = []
        seen_urls = set()
        for image in all_images:
            if image['url'] not in seen_urls:
                seen_urls.add(image['url'])
                unique_images.append(image)
        
        # If we don't have enough images, add fallback images
        if len(unique_images) < min_images:
            additional_needed = min_images - len(unique_images)
            for i in range(additional_needed):
                fallback = self._get_fallback_image(i % len(self._get_fallback_images()))
                if fallback not in unique_images:
                    unique_images.append(fallback)
        
        # Return up to min_images (or all if more)
        return unique_images[:max(min_images, 15)]
    
    def _try_pexels_multiple(self, query: str, max_results: int = 5) -> List[Dict]:
        """Try to fetch multiple images from Pexels API"""
        if not self.pexels_key:
            return []
            
        try:
            url = "https://api.pexels.com/v1/search"
            headers = {"Authorization": self.pexels_key}
            params = {
                "query": query,
                "per_page": max_results,
                "orientation": "landscape",
                "page": 1
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('photos') and len(data['photos']) > 0:
                    images = []
                    for photo in data['photos']:
                        images.append({
                            'url': photo['src']['large'],
                            'small_url': photo['src']['medium'],
                            'photographer': photo['photographer'],
                            'photographer_url': photo['photographer_url'],
                            'source': 'pexels',
                            'query': query
                        })
                    return images
        except Exception as e:
            print(f"Pexels API error for query '{query}': {str(e)}")
        
        return []
    
    def _try_unsplash_multiple(self, query: str, max_results: int = 5) -> List[Dict]:
        """Try to fetch multiple images from Unsplash API"""
        if not self.unsplash_key:
            return []
            
        try:
            url = "https://api.unsplash.com/search/photos"
            headers = {"Authorization": f"Client-ID {self.unsplash_key}"}
            params = {
                "query": query,
                "per_page": max_results,
                "orientation": "landscape",
                "page": 1
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('results') and len(data['results']) > 0:
                    images = []
                    for photo in data['results']:
                        images.append({
                            'url': photo['urls']['regular'],
                            'small_url': photo['urls']['small'],
                            'photographer': photo['user']['name'],
                            'photographer_url': photo['user']['links']['html'],
                            'source': 'unsplash',
                            'query': query
                        })
                    return images
        except Exception as e:
            print(f"Unsplash API error for query '{query}': {str(e)}")
        
        return []
    
    def _get_fallback_images(self) -> List[Dict]:
        """Get list of fallback images"""
        return [
            {
                'url': 'https://images.unsplash.com/photo-1552465011-b4e30bf7349d?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1552465011-b4e30bf7349d?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1593693399743-5535ab4c0a8f?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1593693399743-5535ab4c0a8f?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1548013146-72479768bada?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1548013146-72479768bada?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1566296314736-6eaac1ca0cb9?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1566296314736-6eaac1ca0cb9?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1573843989-c9d4a65d6c8c?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1573843989-c9d4a65d6c8c?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1599658880860-43f5e6e3b432?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1599658880860-43f5e6e3b432?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1585504257055-4f0a27a6cdc8?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1585504257055-4f0a27a6cdc8?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1536098561742-ca998e48cbcc?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1536098561742-ca998e48cbcc?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1534008897995-27a23e859048?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1534008897995-27a23e859048?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            },
            {
                'url': 'https://images.unsplash.com/photo-1528181304800-259b08848526?ixlib=rb-4.0.3&auto=format&fit=crop&w=2070&q=80',
                'small_url': 'https://images.unsplash.com/photo-1528181304800-259b08848526?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
                'photographer': 'Unsplash',
                'photographer_url': 'https://unsplash.com',
                'source': 'fallback',
                'query': 'Sri Lanka'
            }
        ]
    
    def _get_fallback_image(self, index: int = 0) -> Dict:
        """Get a specific fallback image by index"""
        fallback_images = self._get_fallback_images()
        return fallback_images[index % len(fallback_images)]
    
    def get_single_city_image(self, city_name: str) -> Dict:
        """Get a single city image (for backward compatibility)"""
        images = self.get_city_image(city_name, min_images=1)
        return images[0] if images else self._get_fallback_image()
    
    def get_single_place_image(self, place_name: str, category: str = None, city: str = None) -> Dict:
        """Get a single place image (for backward compatibility)"""
        images = self.get_place_image(place_name, category, city, min_images=1)
        return images[0] if images else self._get_fallback_image()