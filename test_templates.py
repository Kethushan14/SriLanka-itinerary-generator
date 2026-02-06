from utils.itinerary_generator import ItineraryGenerator

# Test the enhanced template system
generator = ItineraryGenerator()

# Test data
test_trip = {
    'duration': '7 days',
    'budget': 'mid-range',
    'interests': ['historical', 'nature', 'beach'],
    'travel_style': 'family',
    'group_size': '4',
    'preferences': 'vegetarian, family friendly'
}

# Generate itineraries
itineraries = generator.generate_itineraries(test_trip)

print(f"Generated {len(itineraries)} itinerary templates:")
print("-" * 50)

for i, itinerary in enumerate(itineraries):
    print(f"\nTemplate {i+1}: {itinerary['name']}")
    print(f"Description: {itinerary['description']}")
    print(f"Icon: {itinerary['icon']}")
    print(f"Activity Level: {itinerary['activity_level']}")
    print(f"Best For: {itinerary['best_for']}")
    print(f"Color: {itinerary['color']}")
    print(f"Duration: {itinerary['duration']}")
    print(f"Budget: {itinerary['budget_level']}")
    print(f"Estimated Cost: {itinerary['total_estimated_cost']}")
    print(f"Number of Days: {len(itinerary['days'])}")
    
    # Show first day details
    if itinerary['days']:
        first_day = itinerary['days'][0]
        print(f"\nDay 1 Theme: {first_day['theme']}")
        print(f"Accommodation: {first_day['accommodation_suggestion']}")
        print(f"Activities: {len(first_day['activities'])}")
        if first_day['activities']:
            print(f"First Activity: {first_day['activities'][0]['activity']}")
    
    print("-" * 50)

print("\n✅ Template generation test completed successfully!")