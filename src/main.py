from src.monitoring import generate_drift_report, simulate_drift_check
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from src.predict import predict_zone
from src.fetch_conditions import get_all_conditions
from src.map_generator import generate_risk_map
import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse



app = FastAPI(
    title="Accident Risk Classification API",
    description="Real-time road zone risk prediction for City Traffic Department",
    version="1.0.0"
)

# Get absolute path to static folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

# Serve static files
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/dashboard", response_class=FileResponse)
def dashboard():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.get("/")
def health_check():
    return {
        "status": "running",
        "message": "Accident Risk Classification API is live",
        "version": "1.0.0"
    }

@app.get("/drift-check")
def drift_check():
    """
    Runs drift detection on recent data
    Returns drift report
    """
    try:
        result = simulate_drift_check()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Input/Output schemas ────────────────────────────────

class ZoneRequest(BaseModel):
    weather: str
    light: str
    junction: str
    road_surface_conditions: str
    road_surface_type: str
    road_alignment: str
    lanes: str
    area: str
    time_period: str
    day_of_week: str

class ZoneResponse(BaseModel):
    zone: str
    confidence: float
    action: str
    dangerous_probability: float

class CityRequest(BaseModel):
    city_name: str

# ── Endpoints ───────────────────────────────────────────

@app.get("/")
def health_check():
    return {
        "status": "running",
        "message": "Accident Risk Classification API is live",
        "version": "1.0.0"
    }

@app.post("/predict", response_model=ZoneResponse)
def predict(request: ZoneRequest):
    """
    Predict risk zone for a single location
    with manually provided conditions
    """
    try:
        result = predict_zone(
            weather=request.weather,
            light=request.light,
            junction=request.junction,
            road_surface_conditions=request.road_surface_conditions,
            road_surface_type=request.road_surface_type,
            road_alignment=request.road_alignment,
            lanes=request.lanes,
            area=request.area,
            time_period=request.time_period,
            day_of_week=request.day_of_week
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/city-risk-map")
def city_risk_map(request: CityRequest):
    """
    Generate full city risk map
    Officer enters city name → gets Red/Green zone map
    Auto-fetches weather and road conditions
    """
    try:
        # Fetch all conditions for city
        city_data = get_all_conditions(request.city_name)

        # Predict each junction
        predictions = []
        for junction in city_data['junctions']:
            result = predict_zone(
                weather=city_data['weather'],
                light=city_data['light'],
                junction=junction['junction_type'],
                road_surface_conditions=city_data['road_surface_conditions'],
                road_surface_type=junction['road_surface_type'],
                road_alignment='Tangent road with flat terrain',
                lanes='Undivided Two way',
                area='Other',
                time_period='Afternoon',
                day_of_week='Monday'
            )

            predictions.append({
                "name": junction['name'],
                "lat": junction['lat'],
                "lon": junction['lon'],
                "zone": result['zone'],
                "confidence": result['confidence'],
                "action": result['action'],
                "dangerous_probability": result['dangerous_probability']
            })

        # Generate map
        map_html = generate_risk_map(
            city_name=request.city_name,
            city_lat=city_data['coordinates']['lat'],
            city_lon=city_data['coordinates']['lon'],
            predictions=predictions
        )

        # Summary statistics
        dangerous = sum(
            1 for p in predictions if p['zone'] == 'Dangerous'
        )
        safe = sum(
            1 for p in predictions if p['zone'] == 'Safe'
        )

        return {
            "city": request.city_name,
            "total_junctions": len(predictions),
            "dangerous_zones": dangerous,
            "safe_zones": safe,
            "weather": city_data['weather'],
            "light_condition": city_data['light'],
            "map_html": map_html
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/city-risk-map/view", response_class=HTMLResponse)
def city_risk_map_view(request: CityRequest):
    """
    Returns the map directly as a viewable HTML page
    Officer can open this in browser
    """
    try:
        city_data = get_all_conditions(request.city_name)

        predictions = []
        for junction in city_data['junctions']:
            result = predict_zone(
                weather=city_data['weather'],
                light=city_data['light'],
                junction=junction['junction_type'],
                road_surface_conditions=city_data['road_surface_conditions'],
                road_surface_type=junction['road_surface_type'],
                road_alignment='Tangent road with flat terrain',
                lanes='Undivided Two way',
                area='Other',
                time_period='Afternoon',
                day_of_week='Monday'
            )

            predictions.append({
                "name": junction['name'],
                "lat": junction['lat'],
                "lon": junction['lon'],
                "zone": result['zone'],
                "confidence": result['confidence'],
                "action": result['action'],
                "dangerous_probability": result['dangerous_probability']
            })

        map_html = generate_risk_map(
            city_name=request.city_name,
            city_lat=city_data['coordinates']['lat'],
            city_lon=city_data['coordinates']['lon'],
            predictions=predictions
        )

        return HTMLResponse(content=map_html)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))