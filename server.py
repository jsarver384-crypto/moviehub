from flask import Flask, request, jsonify, send_from_directory
import os, json, uuid

app = Flask(__name__)
UPLOAD_DIR = "uploads"
THUMB_DIR = "thumbnails"
DB = "movies.json"
PASSWORD_FILE = "admin_password.txt"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(THUMB_DIR, exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024

if not os.path.exists(PASSWORD_FILE):
    with open(PASSWORD_FILE, "w") as f:
        f.write("8327")

def get_password():
    with open(PASSWORD_FILE) as f:
        return f.read().strip()

def get_movies():
    if not os.path.exists(DB):
        return []
    with open(DB) as f:
        return json.load(f)

@app.route("/")
def home():
    return send_from_directory(".", "lock.html")


@app.route("/home")
def home_page():
    return send_from_directory(".", "index.html")

@app.route("/<path:name>")
def pages(name):
    if name in ["admin.html", "watch.html", "change-password.html", "lock.html"]:
        return send_from_directory(".", name)
    return "Not found", 404

@app.route("/api/movies")
def movies():
    return jsonify(get_movies())

@app.route("/api/upload", methods=["POST"])
def upload():
    if request.form.get("password") != get_password():
        return jsonify(error="Wrong password"), 403

    video = request.files.get("video")
    thumb = request.files.get("thumbnail")
    title = request.form.get("title", "").strip()

    if not video or not title:
        return jsonify(error="Title and video required"), 400

    ext = video.filename.rsplit(".", 1)[-1].lower()
    if ext not in ["mp4", "webm", "mov"]:
        return jsonify(error="Use MP4, WEBM or MOV"), 400

    thumbname = ""
    if thumb and thumb.filename:
        text = thumb.filename.rsplit(".", 1)
        if len(text) != 2 or text[1].lower() not in ["jpg", "jpeg", "png", "webp"]:
            return jsonify(error="Use JPG, PNG or WEBP thumbnail"), 400
        thumbname = str(uuid.uuid4()) + "." + text[1].lower()
        thumb.save(os.path.join(THUMB_DIR, thumbname))

    filename = str(uuid.uuid4()) + "." + ext
    video.save(os.path.join(UPLOAD_DIR, filename))

    data = get_movies()
    data.append({"id": filename, "title": title, "thumbnail": thumbname})

    with open(DB, "w") as f:
        json.dump(data, f)

    return jsonify(message="Movie uploaded successfully!")

@app.route("/api/change-password", methods=["POST"])
def change_password():
    data = request.get_json(silent=True) or {}
    if data.get("oldPassword", "") != get_password():
        return jsonify(error="Old password is incorrect"), 403
    with open(PASSWORD_FILE, "w") as f:
        f.write(data.get("newPassword", ""))
    return jsonify(message="Password changed successfully!")

@app.route("/uploads/<filename>")
def uploaded_video(filename):
    return send_from_directory(UPLOAD_DIR, filename)

@app.route("/thumbnails/<filename>")
def thumbnail(filename):
    return send_from_directory(THUMB_DIR, filename)


@app.route("/api/delete-movie", methods=["POST"])
def delete_movie():
    data = request.get_json(silent=True) or {}

    if data.get("password") != get_password():
        return jsonify(error="Wrong password"), 403

    movie_id = data.get("id", "")
    movies = get_movies()
    movie = next((m for m in movies if m.get("id") == movie_id), None)

    if not movie:
        return jsonify(error="Movie not found"), 404

    video_path = os.path.join(UPLOAD_DIR, movie_id)
    if os.path.isfile(video_path):
        os.remove(video_path)

    thumbname = movie.get("thumbnail", "")
    if thumbname:
        thumb_path = os.path.join(THUMB_DIR, thumbname)
        if os.path.isfile(thumb_path):
            os.remove(thumb_path)

    movies = [m for m in movies if m.get("id") != movie_id]

    with open(DB, "w") as f:
        json.dump(movies, f)

    return jsonify(message="Movie deleted successfully!")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
