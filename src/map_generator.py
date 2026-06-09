import folium


def generate_risk_map(city_name: str,
                      city_lat: float,
                      city_lon: float,
                      predictions: list) -> str:

    # Create base map centered on city
    city_map = folium.Map(
        location=[city_lat, city_lon],
        zoom_start=13,
        tiles="OpenStreetMap"
    )

    # Title
    title_html = f"""
    <div style="position: fixed;
                top: 10px; left: 50%;
                transform: translateX(-50%);
                z-index: 1000;
                background-color: white;
                padding: 10px 20px;
                border-radius: 8px;
                border: 2px solid #333;
                font-family: Arial;
                font-size: 16px;
                font-weight: bold;
                box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
        🚦 Accident Risk Zones — {city_name}
    </div>
    """
    city_map.get_root().html.add_child(folium.Element(title_html))

    # Count zones
    dangerous_count = sum(
        1 for p in predictions if p['zone'] == 'Dangerous'
    )
    safe_count = sum(
        1 for p in predictions if p['zone'] == 'Safe'
    )

    # Legend
    legend_html = f"""
    <div style="position: fixed;
                bottom: 30px; right: 10px;
                z-index: 1000;
                background-color: white;
                padding: 15px;
                border-radius: 8px;
                border: 2px solid #333;
                font-family: Arial;
                font-size: 13px;
                box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
        <b>Risk Zone Legend</b><br><br>
        🔴 <b>Dangerous:</b> {dangerous_count} zones<br>
        🟢 <b>Safe:</b> {safe_count} zones<br><br>
        <i>Click pins for details</i>
    </div>
    """
    city_map.get_root().html.add_child(folium.Element(legend_html))

    # Add marker for each junction
    for pred in predictions:
        zone = pred['zone']
        confidence = pred['confidence']
        name = pred['name']
        action = pred['action']
        dangerous_prob = pred['dangerous_probability']

        if zone == 'Dangerous':
            color = 'red'
            icon = 'exclamation-sign'
        else:
            color = 'green'
            icon = 'ok-sign'

        popup_html = f"""
        <div style="font-family: Arial;
                    min-width: 200px;
                    padding: 5px;">
            <h4 style="margin:0;
                       color: {'red' if zone=='Dangerous' else 'green'};">
                {'🔴 DANGEROUS ZONE' if zone=='Dangerous'
                 else '🟢 SAFE ZONE'}
            </h4>
            <hr>
            <b>Location:</b> {name}<br>
            <b>Risk Level:</b> {zone}<br>
            <b>Confidence:</b> {confidence*100:.0f}%<br>
            <b>Danger Probability:</b> {dangerous_prob*100:.0f}%<br>
            <hr>
            <b>Recommended Action:</b><br>
            {action}
        </div>
        """

        folium.Marker(
            location=[pred['lat'], pred['lon']],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{name} — {zone}",
            icon=folium.Icon(
                color=color,
                icon=icon,
                prefix='glyphicon'
            )
        ).add_to(city_map)

    return city_map._repr_html_()


def save_map(html_content: str,
             filepath: str = "risk_map.html") -> str:
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html_content)
    return filepath