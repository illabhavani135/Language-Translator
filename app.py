from flask import Flask, render_template, request, send_from_directory, redirect
from googletrans import Translator, LANGUAGES
from gtts import gTTS
import pdfplumber
import json
import os

app = Flask(__name__)

translator = Translator()

HISTORY_FILE = "history.json"
FAVORITES_FILE = "favorites.json"
DOWNLOAD_FOLDER = "downloads"
UPLOAD_FOLDER = "uploads"


# Ensure files exist
for file in [HISTORY_FILE, FAVORITES_FILE]:
    if not os.path.exists(file):
        with open(file, "w") as f:
            json.dump([], f)

if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


# Load data
def load_data(file):
    with open(file, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(file, data):
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


@app.route("/", methods=["GET", "POST"])
def home():

    history = load_data(HISTORY_FILE)
    favorites = load_data(FAVORITES_FILE)

    translated_text = ""
    detected_lang = ""
    target_lang = ""
    message = ""

    if request.method == "POST":

        # ⭐ Add to favorites
        if request.form.get("favorite") == "yes":

            fav_item = {
                "input": request.form.get("original_input"),
                "output": request.form.get("translated_text"),
                "source": request.form.get("source_lang"),
                "target": request.form.get("target_lang")
            }

            favorites.insert(0, fav_item)
            save_data(FAVORITES_FILE, favorites)

        else:
            text = request.form.get("text")
            target = request.form.get("target")

            detect = translator.detect(text)
            detected_lang = LANGUAGES.get(detect.lang).title()

            if detect.lang == target:
                message = "Both languages are same."
            else:
                result = translator.translate(text, dest=target)
                translated_text = result.text
                target_lang = LANGUAGES[target].title()

                # voice
                tts = gTTS(text=translated_text, lang=target)
                tts.save("static/voice.mp3")

                # save history
                new_item = {
                    "input": text,
                    "output": translated_text,
                    "source": detected_lang,
                    "target": target_lang
                }

                history.insert(0, new_item)
                save_data(HISTORY_FILE, history)

    return render_template("index.html",
                           languages=LANGUAGES,
                           translated_text=translated_text,
                           detected_lang=detected_lang,
                           target_lang=target_lang,
                           history=history,
                           favorites=favorites,
                           message=message)


# ⬇ Download route
@app.route("/downlofad", methods=["POST"])
def download():

    text = request.form.get("text")

    filename = f"translation_{len(os.listdir(DOWNLOAD_FOLDER))+1}.txt"
    filepath = os.path.join(DOWNLOAD_FOLDER, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text)

    return send_from_directory(DOWNLOAD_FOLDER, filename, as_attachment=True)


# 📂 View downloads
@app.route("/downloads_page")
def downloads_page():

    files = os.listdir(DOWNLOAD_FOLDER)
    return render_template("downloads.html", files=files)

# ❌ Remove favorite
@app.route("/remove_favorite", methods=["POST"])
def remove_favorite():

    favorites = load_data(FAVORITES_FILE)

    index = int(request.form.get("index"))

    if 0 <= index < len(favorites):
        favorites.pop(index)

    save_data(FAVORITES_FILE, favorites)

    return redirect("/")


# ❌ Remove history
@app.route("/remove_history", methods=["POST"])
def remove_history():

    history = load_data(HISTORY_FILE)

    index = int(request.form.get("index"))

    if 0 <= index < len(history):
        history.pop(index)

    save_data(HISTORY_FILE, history)

    return redirect("/")

@app.route("/upload_pdf", methods=["POST"])
def upload_pdf():

    file = request.files.get("pdf_file")

    if not file:
        return redirect("/")

    if file.filename == "":
        return redirect("/")

    if not file.filename.lower().endswith(".pdf"):
        return redirect("/")

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)

    file.save(filepath)

    extracted_text = ""

    with pdfplumber.open(filepath) as pdf:

        for page in pdf.pages:

            text = page.extract_text()

            if text:
                extracted_text += text + "\n"

    return render_template(
        "index.html",
        languages=LANGUAGES,
        translated_text="",
        detected_lang="",
        target_lang="",
        source_code="",
        target_code="",
        history=load_data(HISTORY_FILE),
        favorites=load_data(FAVORITES_FILE),
        message="PDF text extracted successfully.",
        pdf_text=extracted_text
    )

if __name__ == "__main__":
    app.run(debug=True)