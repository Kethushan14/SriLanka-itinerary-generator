# smart_itinerary_generator.py  —  improved version 2025

from typing import Dict, List, Any
import random
import math
from datetime import datetime

class SmartItineraryGenerator:
    def __init__(self, image_fetcher):
        self.image_fetcher = image_fetcher
        self.used_places_global = set()           # names of places already in itinerary
        self.popular_order = [
            "Sigiriya Rock Fortress", "Temple of the Sacred Tooth Relic", "Galle Fort",
            "Yala National Park", "Nine Arches Bridge", "Dambulla Cave Temple",
            "Mirissa Beach", "Polonnaruwa Ancient City", "Anuradhapura Sacred City",
            "Horton Plains National Park", "Arugam Bay Beach", "Sinharaja Forest Reserve",
            "Udawalawe National Park", "Adam's Peak", "Bentota Beach"
        ]

    def generate_itinerary(self, trip: Dict) -> Dict:
        self.used_places_global.clear()

        duration    = trip.get("duration_days", 7)
        interests   = trip.get("interests", ["historical", "nature"])
        must_see    = trip.get("specific_places", [])
        budget      = trip.get("budget_level", "mid-range")
        travelers   = trip.get("travelers_count", 2)

        # ── 1. Select reasonable number of cities ───────────────────────────────
        cities = self._select_cities(must_see, interests, duration)

        # ── 2. Distribute days realistically ────────────────────────────────────
        city_days = self._distribute_days(cities, duration)

        # ── 3. Build day-by-day plan ────────────────────────────────────────────
        days = self._build_days(city_days, interests, budget, travelers)

        # ── 4. Collect featured places (no duplicates) ──────────────────────────
        featured_places = self._collect_featured_places(cities, must_see, duration)

        # ── 5. Gallery = popular places NOT used in itinerary ───────────────────
        gallery = self._get_gallery_excluding(featured_places)

        # ── 6. Final structure ──────────────────────────────────────────────────
        return {
            "name":             trip.get("name", f"{duration}-Day Sri Lanka Journey"),
            "duration_days":    duration,
            "budget_level":     budget,
            "travelers_count":  travelers,
            "interests":        interests,
            "specific_places":  must_see,
            "days":             days,
            "places":           featured_places,
            "cities":           cities,
            "popular_destinations": gallery,
            "source":           "smart-2025",
            "generated_at":     datetime.now().isoformat()
        }

    def _select_cities(self, must_see: list, interests: list, days: int) -> list[dict]:
        selected = set()

        # Priority 1 — must-see places
        for name in must_see:
            city = self._find_city_of_place(name)
            if city:
                selected.add(city)

        # Priority 2 — interest-based
        scores = {}
        for city_name, data in SRI_LANKA_CITIES.items():
            if city_name in selected: continue
            score = 0
            t = data.get("type", "")
            for interest in interests:
                if interest in t:               score += 4
                if interest in city_name.lower(): score += 2
            if score > 0:
                scores[city_name] = score

        # Take best matches
        extra = sorted(scores.items(), key=lambda x: -x[1])
        for city_name, _ in extra:
            selected.add(city_name)
            if len(selected) >= 4: break

        # Limit hard
        max_cities = max(2, min(4, days // 2 + (1 if days >= 10 else 0)))
        selected = list(selected)[:max_cities]

        # Try to sort in realistic travel order
        return self._sort_cities_geographically(list(selected))

    def _sort_cities_geographically(self, cities: list[str]) -> list[dict]:
        order_hint = [
            "Colombo", "Negombo", "Bentota", "Galle", "Mirissa", "Tangalle",
            "Yala", "Udawalawe", "Ella", "Nuwara Eliya", "Kandy",
            "Dambulla", "Sigiriya", "Polonnaruwa", "Anuradhapura",
            "Trincomalee", "Arugam Bay"
        ]

        city_objs = []
        seen = set()

        for name in order_hint:
            if name in cities and name not in seen:
                info = self._make_city_info(name)
                if info:
                    city_objs.append(info)
                    seen.add(name)

        # append leftovers
        for name in cities:
            if name not in seen:
                info = self._make_city_info(name)
                if info:
                    city_objs.append(info)

        return city_objs

    def _make_city_info(self, name: str) -> dict | None:
        if name not in SRI_LANKA_CITIES:
            return None
        data = SRI_LANKA_CITIES[name].copy()
        data["name"] = name
        data["image_url"] = self.image_fetcher.get_city_image(name)["url"]
        return data

    def _distribute_days(self, cities: list[dict], total_days: int) -> dict:
        if not cities:
            return {}

        city_days = {}
        remaining = total_days

        # Priority cities usually deserve 2–3 nights
        priority = {"Kandy", "Galle", "Sigiriya", "Nuwara Eliya", "Ella"}

        for c in cities:
            name = c["name"]
            if name in priority:
                d = min(3, max(2, remaining // len(cities)))
            else:
                d = min(2, max(1, remaining // (len(cities) * 2)))

            city_days[name] = d
            remaining -= d

        # distribute leftovers
        i = 0
        while remaining > 0:
            name = cities[i % len(cities)]["name"]
            city_days[name] += 1
            remaining -= 1
            i += 1

        return city_days

    def _build_days(self, city_days: dict, interests: list, budget: str, travelers: int) -> list:
        plan = []
        day_nr = 1

        for city_name, nights in city_days.items():
            city_info = self._make_city_info(city_name)

            for _ in range(nights):
                activities = self._generate_activities_for_day(
                    city_name, interests, already_used=self.used_places_global
                )

                plan.append({
                    "day": day_nr,
                    "city": city_name,
                    "theme": self._choose_theme(city_name, interests),
                    "activities": activities,
                    "accommodation": self._suggest_accommodation(budget, city_name, travelers),
                    "transport": self._suggest_transport(budget, travelers),
                    "city_info": city_info,
                    "coordinates": (city_info["lat"], city_info["lon"]) if city_info else (7.0, 80.0)
                })
                day_nr += 1

        return plan

    def _choose_theme(self, city: str, interests: list) -> str:
        prefixes = ["Explore", "Discover", "Experience", "Journey through"]
        themes = ["Highlights", "Culture & Heritage", "Nature & Wildlife", "Beaches & Relaxation", "Adventure"]
        return f"{random.choice(prefixes)} {random.choice(themes)} in {city}"

    def _generate_activities_for_day(self, city_name: str, interests: list, already_used: set) -> list:
        places_in_city = [p for p in SRI_LANKA_PLACES if p.get("city") == city_name]

        candidates = []
        for p in places_in_city:
            name = p["name"]
            if name in already_used:
                continue

            score = 0
            cat = p.get("category", "").lower()
            for interest in interests:
                if interest.lower() in cat:
                    score += 3
            if score > 0:
                candidates.append((p, score))

        candidates.sort(key=lambda x: -x[1])

        selected = []
        for place, _ in candidates[:3]:
            already_used.add(place["name"])
            selected.append({
                "title": place["name"],
                "description": place["description"],
                "category": place.get("category"),
                "image_url": self.image_fetcher.get_place_image(place["name"], place.get("category"), city_name)["url"]
            })

        # fill up to 3
        generic = [
            {"title": f"Walk around {city_name}",     "category": "City life"},
            {"title": f"Try local food in {city_name}", "category": "Food"},
            {"title": f"Sunset / evening relax",      "category": "Relax"}
        ]

        while len(selected) < 3:
            for g in generic:
                if len(selected) < 3:
                    selected.append(g)

        return selected

    def _collect_featured_places(self, cities: list, must_see: list, max_places: int) -> list:
        featured = []

        # 1. must-see first
        for name in must_see:
            place = self._find_place_by_name(name)
            if place and place["name"] not in self.used_places_global:
                featured.append(place)
                self.used_places_global.add(place["name"])

        # 2. best matching places from selected cities
        for c in cities:
            name = c["name"]
            places_here = [p for p in SRI_LANKA_PLACES if p.get("city") == name]
            for p in sorted(places_here, key=lambda x: random.random())[:4]:
                if p["name"] not in self.used_places_global:
                    featured.append(p)
                    self.used_places_global.add(p["name"])
                    if len(featured) >= max_places:
                        return featured

        return featured

    def _get_gallery_excluding(self, used_places: list) -> list:
        used_names = {p["name"] for p in used_places}
        gallery = []

        for name in self.popular_order:
            if name in used_names:
                continue
            place = self._find_place_by_name(name)
            if place:
                gallery.append(place)
            if len(gallery) >= 10:
                break

        return gallery

    def _find_place_by_name(self, name: str) -> dict | None:
        n = name.lower()
        for p in SRI_LANKA_PLACES:
            if n in p["name"].lower():
                return p.copy()
        return None

    def _find_city_of_place(self, place_name: str) -> str | None:
        n = place_name.lower()
        for p in SRI_LANKA_PLACES:
            if n in p["name"].lower():
                return p.get("city")
        return None

    def _suggest_accommodation(self, level: str, city: str, travelers: int) -> str:
        if level == "luxury":   return f"4–5★ hotel/resort in {city}"
        if level == "budget":   return f"Guest house / 2–3★ hotel in {city}"
        return f"Comfortable 3–4★ hotel in {city}"

    def _suggest_transport(self, level: str, travelers: int) -> str:
        if level == "luxury":   return "Private air-conditioned vehicle + driver"
        if travelers > 4:       return "Private van with driver"
        return "Private car / tuktuk combination"

# ── Helper to attach to Flask app ──────────────────────────────────────────────
# image_fetcher = MultiImageFetcher(...)   # your existing class
# smart_generator = SmartItineraryGenerator(image_fetcher)