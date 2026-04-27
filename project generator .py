from flask import Flask, request, jsonify, render_template, send_file
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import requests, uuid, random, time, re

app = Flask(__name__)

# 🔑 YOUR TOKEN
API_KEY = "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"

# 🧠 GLOBAL STORAGE
idea_pool = []
current_index = 0


# ---------------- AI FUNCTION ----------------
def call_hf(prompt):
    url = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"

    headers = {"Authorization": f"Bearer {API_KEY}"}

    payload = {
        "inputs": prompt,
        "parameters": {
            "temperature": 0.9,
            "max_new_tokens": 800
        }
    }

    try:
        res = requests.post(url, headers=headers, json=payload)

        if res.status_code != 200:
            print("API ERROR:", res.text)
            return ""

        data = res.json()

        if isinstance(data, list) and "generated_text" in data[0]:
            return data[0]["generated_text"]

        elif isinstance(data, dict) and "error" in data:
            print("HF ERROR:", data["error"])
            return ""

        else:
            print("UNKNOWN RESPONSE:", data)
            return ""

    except Exception as e:
        print("EXCEPTION:", str(e))
        return ""


def ask_ai(prompt):
    # retry mechanism
    for _ in range(3):
        result = call_hf(prompt)
        if result:
            return result
        time.sleep(2)
    return ""


# ---------------- CREATIVE NAME ----------------
def generate_creative_name(domain):
    prefixes = ["Neuro", "Quantum", "Meta", "Auto", "Cyber", "Deep", "Nova", "Hyper"]
    suffixes = ["X", "AI", "Core", "Mind", "Flow", "Grid", "Vision"]
    nouns = ["Engine", "Platform", "Analyzer", "Assistant", "System", "Optimizer"]

    return f"{random.choice(prefixes)}{random.choice(suffixes)} {domain} {random.choice(nouns)}"


# ---------------- HOME ----------------
@app.route("/")
def home():
    return render_template("index.html")


# ---------------- GENERATE (25 IDEAS) ----------------
@app.route("/generate", methods=["POST"])
def generate():

    global idea_pool, current_index

    domain = request.json.get("domain") or "AI"

    prompt = f"""
Generate 25 UNIQUE and creative final year project ideas in {domain}.

STRICT FORMAT:

Name: <idea name>
Problem: <problem>
Objective: <objective>
Enhancements: <enhancements>
Technologies: <comma separated>

Do NOT use numbering. Do NOT repeat ideas.
"""

    result = ask_ai(prompt)

    print("\n=== AI RESPONSE ===\n", result)

    idea_pool = []
    temp = {}

    # -------- STRONG PARSER --------
    if result:
        lines = result.split("\n")

        for line in lines:
            line = line.strip()

            if not line:
                continue

            # Remove numbering / bullets
            line = re.sub(r"^\d+\.\s*", "", line)
            line = re.sub(r"^-+\s*", "", line)

            if "Name:" in line:
                if temp:
                    idea_pool.append(temp)
                    temp = {}

                temp["id"] = str(uuid.uuid4())
                name = line.split("Name:")[-1].strip()

                if len(name) < 5:
                    name = generate_creative_name(domain)

                temp["name"] = name

            elif "Problem:" in line:
                temp["problem"] = line.split("Problem:")[-1].strip()

            elif "Objective:" in line:
                temp["objective"] = line.split("Objective:")[-1].strip()

            elif "Enhancements:" in line:
                temp["enhancements"] = line.split("Enhancements:")[-1].strip()

            elif "Technologies:" in line:
                temp["technologies"] = [
                    t.strip() for t in line.split("Technologies:")[-1].split(",")
                ]

        if temp:
            idea_pool.append(temp)

    # -------- FALLBACK --------
    if len(idea_pool) < 25:

        problems = [
            "Manual operations reduce efficiency",
            "Lack of automation in processes",
            "Poor decision-making due to limited insights",
            "Data handling is slow and error-prone",
            "No real-time monitoring system"
        ]

        tech_stack = [
            ["Python", "Flask", "AI"],
            ["Machine Learning", "Python", "SQL"],
            ["IoT", "Cloud", "Python"],
            ["React", "Node.js", "AI"],
            ["Streamlit", "ML", "Python"]
        ]

        while len(idea_pool) < 25:
            idea_pool.append({
                "id": str(uuid.uuid4()),
                "name": generate_creative_name(domain),
                "problem": random.choice(problems),
                "objective": "Improve efficiency and automate workflows",
                "enhancements": "Add real-time analytics and AI predictions",
                "technologies": random.choice(tech_stack)
            })

    current_index = 5

    return jsonify(idea_pool[:5])


# ---------------- LOAD MORE ----------------
@app.route("/load_more", methods=["GET"])
def load_more():

    global idea_pool, current_index

    next_batch = idea_pool[current_index:current_index + 5]
    current_index += 5

    return jsonify(next_batch)


# ---------------- EXPLAIN ----------------
@app.route("/explain", methods=["POST"])
def explain():

    idea = request.json.get("idea")

    prompt = f"""
Explain this project in simple 5-6 lines:

Name: {idea.get('name')}
Problem: {idea.get('problem')}
Objective: {idea.get('objective')}
"""

    result = ask_ai(prompt)

    if not result:
        result = f"{idea['name']} helps solve real-world problems using modern technology."

    return jsonify({"explanation": result})


# ---------------- PDF ----------------
@app.route("/download_pdf", methods=["POST"])
def download_pdf():

    ideas = request.json.get("ideas")

    filename = f"ideas_{uuid.uuid4().hex}.pdf"

    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()
    content = []

    for idea in ideas:
        content.append(Paragraph(f"<b>{idea['name']}</b>", styles["Title"]))
        content.append(Spacer(1, 10))

        content.append(Paragraph(f"Problem: {idea.get('problem','')}", styles["Normal"]))
        content.append(Paragraph(f"Objective: {idea.get('objective','')}", styles["Normal"]))
        content.append(Paragraph(f"Enhancements: {idea.get('enhancements','')}", styles["Normal"]))

        content.append(Spacer(1, 20))

    doc.build(content)

    return send_file(filename, as_attachment=True)


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)


<!DOCTYPE html>
<html>
<head>
    <title>Register</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>

<body class="bg-gray-900 text-white flex items-center justify-center h-screen">

<form method="POST" class="bg-gray-800 p-6 rounded w-80">
    <h2 class="text-2xl mb-4">Register</h2>

    <input name="username" placeholder="Username"
        class="w-full p-2 mb-3 bg-gray-700 rounded">

    <input name="password" type="password" placeholder="Password"
        class="w-full p-2 mb-3 bg-gray-700 rounded">

    <button class="bg-green-600 w-full p-2 rounded">Register</button>

    <p class="mt-3 text-sm">
        Already have an account? <a href="/login" class="text-blue-400">Login</a>
    </p>
</form>

</body>
</html>
