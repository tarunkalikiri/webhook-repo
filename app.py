import os
from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient
from dateutil import parser

app = Flask(__name__)

# 🔹 MongoDB Atlas Connection
client = MongoClient("mongodb+srv://admin:admin123@cluster0.yq6af9t.mongodb.net/?appName=Cluster0")
db = client["github"]
collection = db["events"]


# 🔹 Home Page
@app.route("/")
def index():
    return render_template("index.html")


# 🔹 Webhook Endpoint
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    event = request.headers.get("X-GitHub-Event")

    if event == "push":
        doc = {
            "action": "push",
            "author": data["pusher"]["name"],
            "to_branch": data["ref"].split("/")[-1],
            "timestamp": parser.parse(data["head_commit"]["timestamp"])
        }
        collection.insert_one(doc)

    elif event == "pull_request":
        pr = data["pull_request"]

        # Merge Detection
        if data["action"] == "closed" and pr["merged"]:
            doc = {
                "action": "merge",
                "author": pr["user"]["login"],
                "from_branch": pr["head"]["ref"],
                "to_branch": pr["base"]["ref"],
                "timestamp": parser.parse(pr["merged_at"])
            }
        else:
            doc = {
                "action": "pull_request",
                "author": pr["user"]["login"],
                "from_branch": pr["head"]["ref"],
                "to_branch": pr["base"]["ref"],
                "timestamp": parser.parse(pr["created_at"])
            }

        collection.insert_one(doc)

    return jsonify({"status": "success"}), 200


# 🔹 API for UI polling
@app.route("/events", methods=["GET"])
def get_events():
    events = list(collection.find().sort("timestamp", -1).limit(20))

    for e in events:
        e["_id"] = str(e["_id"])
        e["timestamp"] = e["timestamp"].strftime("%d %B %Y - %I:%M %p UTC")

    return jsonify(events)


# 🔹 Render Deployment Config
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))