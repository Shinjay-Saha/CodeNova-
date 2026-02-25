from flask import Flask, render_template, request, redirect, url_for
import random,requests,os

selected_profile = None
app = Flask(__name__)

profiles = []
environment_data = None

API_KEY = os.environ.get("API_KEY")

def generate_environment_data(location):
    # 1️⃣ Get coordinates
    geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={location}&limit=1&appid={API_KEY}"
    geo_response = requests.get(geo_url).json()

    if not geo_response:
        return None

    lat = geo_response[0]["lat"]
    lon = geo_response[0]["lon"]

    # 2️⃣ Get weather data
    weather_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
    weather_data = requests.get(weather_url).json()

    # 3️⃣ Get air pollution (AQI)
    air_url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}"
    air_data = requests.get(air_url).json()

    return {
        "temperature": weather_data["main"]["temp"],
        "aqi": air_data["list"][0]["main"]["aqi"],  # 1–5 scale
        "uv": 0,  # We can add UV via One Call API later
        "location": location
    }

def evaluate_personal(profile, data):
    level = "Low"
    reasons = []
    recommendations = []

    age = profile["age"]
    condition = profile["condition"]

    temp = data["temperature"]
    aqi = data["aqi"]
    uv = data["uv"]

    # --- AQI Rules ---
    if aqi > 250:
        level = "High"
        reasons.append("Severe air pollution affecting everyone.")
        recommendations.append("Avoid outdoor activities.")
        recommendations.append("Wear N95 mask if going outside.")

    elif aqi > 150:
        if condition == "Asthma":
            level = "High"
            reasons.append("Air pollution is dangerous for asthma patients.")
            recommendations.append("Carry inhaler.")
            recommendations.append("Avoid high traffic areas.")
        elif condition == "Heart Disease":
            level = "High"
            reasons.append("Air pollution increases heart strain.")
            recommendations.append("Limit physical exertion outdoors.")
        else:
            level = "Moderate"
            reasons.append("Air quality is unhealthy.")
            recommendations.append("Reduce prolonged outdoor exposure.")

    # --- Temperature Rules ---
    if temp > 38:
        if age > 60:
            level = "High"
            reasons.append("Extreme heat risk for elderly.")
            recommendations.append("Stay indoors in cool environment.")
        elif condition == "Heart Disease":
            level = "High"
            reasons.append("Heat increases cardiovascular stress.")
            recommendations.append("Stay hydrated and avoid sun.")
        else:
            if level != "High":
                level = "Moderate"
            reasons.append("High temperature may cause dehydration.")
            recommendations.append("Drink plenty of water.")

    if temp < 5:
        if age < 12 or age > 60:
            if level != "High":
                level = "Moderate"
            reasons.append("Cold weather risk for vulnerable age groups.")
            recommendations.append("Wear warm protective clothing.")

    # --- UV Rules ---
    if uv > 9:
        level = "High"
        reasons.append("Very high UV exposure risk.")
        recommendations.append("Avoid direct sunlight 11AM–3PM.")
        recommendations.append("Use SPF 50+ sunscreen.")

    elif uv > 7:
        if condition == "Skin Sensitivity":
            if level != "High":
                level = "Moderate"
            reasons.append("High UV harmful for sensitive skin.")
            recommendations.append("Use high SPF sunscreen.")
        else:
            if level != "High":
                level = "Moderate"
            reasons.append("High UV exposure.")
            recommendations.append("Wear protective clothing.")

    if not reasons:
        reasons.append("Conditions are within safe limits.")
        recommendations.append("Maintain normal outdoor routine.")

    return level, reasons, recommendations

def evaluate_community(data):
    score = 0

    if data["temperature"] > 45:
        score += 2
    if data["aqi"] > 200:
        score += 2
    if data["uv"] > 10:
        score += 1

    if score >= 4:
        return "DISASTER ALERT"
    elif score >= 2:
        return "High Alert"
    else:
        return "Normal"


@app.route("/", methods=["GET", "POST"])
def home():
    global environment_data, selected_profile

    if request.method == "POST":
        location = request.form["location"]

        environment_data = generate_environment_data(location)
        environment_data["location"] = location

        print("Environment data:", environment_data)

    return render_template(
    "home.html",
    profiles=profiles,
    selected_profile=selected_profile,
    environment_data=environment_data
)


@app.route("/create_profile", methods=["GET", "POST"])
def create_profile():
    if request.method == "POST":
        name = request.form["name"]
        age = int(request.form["age"])
        condition = request.form["condition"]

        profiles.append({
            "name": name,
            "age": age,
            "condition": condition
        })

        return redirect(url_for("home"))

    return render_template("create_profile.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    profile_name = request.form["profile"]
    location = request.form["location"]

    selected_profile = next(
        (p for p in profiles if p["name"] == profile_name),
        None
    )

    global environment_data
    environment_data = generate_environment_data()
    environment_data["location"] = location
    environment_data["profile"] = selected_profile

    return redirect(url_for("personal"))

@app.route("/me")
def personal():
    if not profiles:
        return render_template("personal.html", state="no_profiles")

    if not selected_profile:
        return render_template("personal.html", state="no_profile_selected")

    if not environment_data:
        return render_template("personal.html", state="no_data")

    level, reasons, recommendations = evaluate_personal(
        selected_profile,
        environment_data
    )

    return render_template(
        "personal.html",
        state="ready",
        data=environment_data,
        profile=selected_profile,
        level=level,
        reasons=reasons,
        recommendations=recommendations
    )

@app.route("/community")
def community():
    if not environment_data:
        return redirect(url_for("home"))

    level = evaluate_community(environment_data)

    return render_template(
        "community.html",
        data=environment_data,
        level=level
    )

@app.route("/select_profile", methods=["POST"])
def select_profile():
    global selected_profile

    name = request.form.get("profile_name")

    for p in profiles:
        if p["name"] == name:
            selected_profile = p
            break

    return redirect("/")

@app.route("/fetch_environment", methods=["POST"])
def fetch_environment():
    global environment_data

    # Temporary dummy data for hackathon demo
    environment_data = {
        "location": "Your City",
        "temperature": 34,
        "aqi": 160,
        "uv": 7
    }

    return redirect("/")

if __name__ == '__main__':
    app.run
