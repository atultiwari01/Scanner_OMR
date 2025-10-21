from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import uuid

from omr_process import process_omr

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    # Generate unique filename (avoid overwriting)
    file_ext = os.path.splitext(file.filename)[1]
    unique_name = f"{uuid.uuid4().hex}{file_ext}"
    filepath = os.path.join(UPLOAD_FOLDER, unique_name)
    file.save(filepath)

    try:
        # Process OMR
        result = process_omr(filepath)

        # Move debug image to uploads folder with same unique prefix
        debug_name = f"{os.path.splitext(unique_name)[0]}_debug.png"
        debug_path = os.path.join(UPLOAD_FOLDER, debug_name)
        os.replace(result["debug_image"], debug_path)

        result["debug_image"] = f"/uploads/{debug_name}"
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/uploads/<filename>")
def get_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route("/", methods=["GET"])
def home():
    return "OMR Scanner Backend Running!"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
