import requests
import os
from datetime import datetime
from geopy.geocoders import Nominatim
from dotenv import load_dotenv

# Load API keys from .env file
load_dotenv()
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

# Initialize geocoder
geolocator = Nominatim(user_agent="accident-risk-app")


def get_coordinates(city_name: str) -> tuple:
    """
    Converts city name to latitude and longitude
    Example: "Vijayawada" → (16.5062, 80.6480)
    """
    location = geolocator.geocode(f"{city_name}, India")

    if not location:
        raise ValueError(f"Could not find coordinates for {city_name}")

    return location.latitude, location.longitude


def get_weather(city_name: str) -> str:
    """
    Fetches current weather condition for a city
    Returns weather string matching your model's categories
    """
    url = f"http://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": f"{city_name},IN",
        "appid": OPENWEATHER_API_KEY
    }

    response = requests.get(url, params=params)

    if response.status_code != 200:
        return "Normal"  # default if API fails

    data = response.json()
    weather_main = data["weather"][0]["main"]

    # Map OpenWeatherMap categories to your model's categories
    weather_map = {
        "Clear": "Normal",
        "Clouds": "Cloudy",
        "Rain": "Raining",
        "Drizzle": "Raining",
        "Thunderstorm": "Raining and Windy",
        "Snow": "Snow",
        "Mist": "Fog or mist",
        "Fog": "Fog or mist",
        "Haze": "Fog or mist",
        "Wind": "Windy",
        "Dust": "Other",
        "Sand": "Other",
        "Ash": "Other",
        "Squall": "Raining and Windy",
        "Tornado": "Raining and Windy"
    }

    return weather_map.get(weather_main, "Normal")


def get_light_condition() -> str:
    """
    Calculates light condition from current time
    No API needed — uses system clock
    """
    hour = datetime.now().hour

    if 6 <= hour <= 18:
        return "Daylight"
    elif 19 <= hour <= 20:
        return "Darkness - lights lit"
    else:
        return "Darkness - no lighting"


def get_road_surface_condition(weather: str) -> str:
    """
    Infers road surface condition from weather
    Since we can't know exact road surface remotely
    """
    if weather in ["Raining", "Raining and Windy", "Fog or mist"]:
        return "Wet or damp"
    elif weather == "Snow":
        return "Snow"
    else:
        return "Dry"


def get_city_junctions(lat: float, lon: float, city_name: str) -> list:
    """
    Fetches real road junctions from OpenStreetMap
    using Overpass API
    """
    
    overpass_urls = [
        "https://overpass-api.de/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
        "https://z.overpass-api.de/api/interpreter"
    ]
    
    # Query for traffic signals and crossings
    query = f"""
    [out:json][timeout:30];
    (
      node["highway"="traffic_signals"](around:12000,{lat},{lon});
      node["highway"="crossing"](around:12000,{lat},{lon});
    );
    out 30;
    """
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json"
    }
    
    for url in overpass_urls:
        try:
            print(f"Trying {url}...")
            response = requests.post(
                url,
                data={"data": query},
                headers=headers,
                timeout=30
            )
            
            print(f"Status code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                elements = data.get("elements", [])
                print(f"Elements found: {len(elements)}")
                
                if not elements:
                    continue
                
                junctions = []
                seen_locations = set()
                
                for element in elements:
                    junction_lat = element.get("lat")
                    junction_lon = element.get("lon")
                    
                    if not junction_lat or not junction_lon:
                        continue
                    
                    # Round to avoid duplicate nearby points
                    location_key = (
                        round(junction_lat, 3),
                        round(junction_lon, 3)
                    )
                    if location_key in seen_locations:
                        continue
                    seen_locations.add(location_key)
                    
                    tags = element.get("tags", {})
                    highway_type = tags.get("highway", "")
                    
                    # Map OSM highway type to your model categories
                    if highway_type == "traffic_signals":
                        junction_type = "T Shape"
                    elif highway_type == "crossing":
                        junction_type = "Crossing"
                    else:
                        junction_type = "Y Shape"
                    
                    # Get road name from tags
                    name = (
                        tags.get("name") or
                        tags.get("addr:street") or
                        tags.get("ref") or
                        f"Junction at ({junction_lat:.4f}, {junction_lon:.4f})"
                    )
                    
                    junctions.append({
                        "id": len(junctions) + 1,
                        "name": name,
                        "lat": junction_lat,
                        "lon": junction_lon,
                        "junction_type": junction_type,
                        "road_surface_type": "Asphalt roads"
                    })
                    
                    if len(junctions) >= 30:
                        break
                
                if junctions:
                    print(f"Successfully got {len(junctions)} real junctions")
                    return junctions
                    
        except Exception as e:
            print(f"Error with {url}: {e}")
            continue
    
    # If all Overpass servers fail — use Nominatim to get
    # real named locations in the city
    print("All Overpass servers failed — fetching named locations...")
    return get_named_locations(lat, lon, city_name)


def get_named_locations(lat: float, lon: float, 
                        city_name: str) -> list:
    """
    Backup — fetches real named locations in city
    using Nominatim reverse geocoding
    """
    
    # Use Overpass to get named roads and areas
    overpass_url = "https://overpass-api.de/api/interpreter"
    
    query = f"""
    [out:json][timeout:30];
    (
      way["highway"~"primary|secondary|trunk"]
         (around:8000,{lat},{lon});
    );
    out center 20;
    """
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json"
    }
    
    try:
        response = requests.post(
            overpass_url,
            data={"data": query},
            headers=headers,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            elements = data.get("elements", [])
            
            junctions = []
            seen_names = set()
            
            for element in elements:
                tags = element.get("tags", {})
                name = tags.get("name", "")
                
                if not name or name in seen_names:
                    continue
                seen_names.add(name)
                
                # Get center coordinates of the road
                center = element.get("center", {})
                j_lat = center.get("lat", lat)
                j_lon = center.get("lon", lon)
                
                junctions.append({
                    "id": len(junctions) + 1,
                    "name": name,
                    "lat": j_lat,
                    "lon": j_lon,
                    "junction_type": "T Shape",
                    "road_surface_type": "Asphalt roads"
                })
                
                if len(junctions) >= 20:
                    break
            
            if junctions:
                print(f"Got {len(junctions)} named roads")
                return junctions
                
    except Exception as e:
        print(f"Named locations error: {e}")
    
    # Absolute last resort — reverse geocode points around city
    print("Using reverse geocoded points...")
    return get_reverse_geocoded_points(lat, lon, city_name)




def get_reverse_geocoded_points(lat: float, lon: float,
                                 city_name: str) -> list:
    import time

    junction_types = [
        "T Shape", "Y Shape", "Crossing",
        "X Shape", "No junction"
    ]

    # Search for real named places in the city
    # using Nominatim search instead of reverse geocoding
    search_queries = [
        f"circle {city_name}",
        f"junction {city_name}",
        f"road {city_name}",
        f"nagar {city_name}",
        f"centre {city_name}",
        f"bus stand {city_name}",
        f"hospital {city_name}",
        f"market {city_name}",
        f"school {city_name}",
        f"bridge {city_name}",
        f"flyover {city_name}",
        f"colony {city_name}",
        f"cross road {city_name}",
        f"main road {city_name}",
        f"bypass {city_name}",
        f"ring road {city_name}",
        f"railway station {city_name}",
        f"temple {city_name}",
        f"park {city_name}",
        f"tower {city_name}"
    ]

    junctions = []
    seen_names = set()
    seen_coords = set()
    generic_names = {
    'road', 'hospital', 'market', 'school',
    'temple', 'park', 'tower', 'bridge',
    'colony', 'centre', 'circle', 'bypass',
    'flyover', 'nagar', 'junction'}

    for i, query in enumerate(search_queries):
        try:
            time.sleep(1.1)  # Nominatim rate limit
            results = geolocator.geocode(
                query,
                exactly_one=False,
                limit=2,
                language="en",
                timeout=10
            )

            if not results:
                continue

            for result in results:
                name = result.address.split(",")[0].strip()
                r_lat = result.latitude
                r_lon = result.longitude

                # Skip generic single words
                if name.lower().strip() in generic_names:
                    continue

                # Skip if name too short
                if len(name) < 5:
                    continue

                # Skip if name or location already seen
                coord_key = (round(r_lat, 3), round(r_lon, 3))
                if name in seen_names or coord_key in seen_coords:
                    continue

                # Skip if outside city bounds (more than 20km away)
                if abs(r_lat - lat) > 0.18 or abs(r_lon - lon) > 0.18:
                    continue

                seen_names.add(name)
                seen_coords.add(coord_key)

                junctions.append({
                    "id": len(junctions) + 1,
                    "name": name,
                    "lat": r_lat,
                    "lon": r_lon,
                    "junction_type": junction_types[
                        len(junctions) % len(junction_types)
                    ],
                    "road_surface_type": "Asphalt roads"
                })

                print(f"Found: {name}")

                if len(junctions) >= 20:
                    break

        except Exception as e:
            print(f"Search error for '{query}': {e}")
            continue

        if len(junctions) >= 20:
            break

    # If still not enough — fill remaining with reverse geocoded
    if len(junctions) < 10:
        print("Adding reverse geocoded points...")
        offsets = [
            (-0.02, -0.02), (-0.02, 0.02),
            (0.02, -0.02), (0.02, 0.02),
            (0, -0.03), (0, 0.03),
            (-0.03, 0), (0.03, 0),
            (-0.01, 0.01), (0.01, -0.01)
        ]
        for dlat, dlon in offsets:
            if len(junctions) >= 20:
                break
            try:
                time.sleep(1.1)
                location = geolocator.reverse(
                    f"{lat+dlat}, {lon+dlon}",
                    language="en",
                    timeout=10
                )
                if location:
                    address = location.raw.get("address", {})
                    name = (
                        address.get("road") or
                        address.get("suburb") or
                        address.get("neighbourhood") or
                        address.get("city_district") or
                        f"Area near {city_name}"
                    )
                    # After getting the name, add this check
                    # Skip generic single words and duplicates

                    generic_names = {
                        'road', 'hospital', 'market', 'school', 
                        'temple', 'park', 'tower', 'bridge',
                        'colony', 'centre', 'circle'
                    }

                    # Skip if name is just a generic word
                    if name.lower().strip() in generic_names:
                        continue

                    # Skip if name is too short
                    if len(name) < 5:
                        continue

                    coord_key = (
                        round(lat+dlat, 3),
                        round(lon+dlon, 3)
                    )
                    if name not in seen_names:
                        seen_names.add(name)
                        junctions.append({
                            "id": len(junctions) + 1,
                            "name": name,
                            "lat": lat + dlat,
                            "lon": lon + dlon,
                            "junction_type": junction_types[
                                len(junctions) % len(junction_types)
                            ],
                            "road_surface_type": "Asphalt roads"
                        })
                        print(f"Added: {name}")
            except Exception:
                continue

    print(f"\nTotal junctions found: {len(junctions)}")
    return junctions
def get_all_conditions(city_name: str) -> dict:
    """
    Master function — fetches everything for a city
    Returns all conditions needed for model prediction
    """
    print(f"Fetching conditions for {city_name}...")

    # Get coordinates
    lat, lon = get_coordinates(city_name)
    print(f"Coordinates: {lat}, {lon}")

    # Get weather
    weather = get_weather(city_name)
    print(f"Weather: {weather}")

    # Get light condition from time
    light = get_light_condition()
    print(f"Light condition: {light}")

    # Get road surface from weather
    road_surface = get_road_surface_condition(weather)
    print(f"Road surface: {road_surface}")

    # Get junctions
    junctions = get_city_junctions(lat, lon, city_name)
    print(f"Found {len(junctions)} junctions")

    return {
        "city": city_name,
        "coordinates": {"lat": lat, "lon": lon},
        "weather": weather,
        "light": light,
        "road_surface_conditions": road_surface,
        "junctions": junctions
    }