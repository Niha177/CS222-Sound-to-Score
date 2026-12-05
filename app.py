from pathlib import Path
import subprocess

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from huggingface_hub import hf_hub_download
from music21 import converter
import soundfile as sf
import torch
import pretty_midi
from mt3_infer.adapters.yourmt3 import YourMT3Adapter
from mt3_infer.models.yourmt3.config.config import shared_cfg, audio_cfg, model_cfg
from mt3_infer.models.yourmt3.inference_loader import _checkpoint_unpickling_module_alias
from mt3_infer.models.yourmt3.model.ymt3 import YourMT3
from mt3_infer.models.yourmt3.utils.task_manager import TaskManager
from frontend_routes import frontend_routes

app = Flask(__name__)
CORS(app)  # lets the React dev server call this API
app.register_blueprint(frontend_routes)

MIDI_DIRECTORY = "./MIDI output"
SHEET_MUSIC_DIRECTORY = "./Sheet Music"


# --- Load the model once, when the server starts ---

# Download the weights (cached after the first run)
checkpoint_path = hf_hub_download(
    repo_id="mimbres/YourMT3",
    repo_type="space",
    filename="amt/logs/2024/notask_all_cross_v6_xk2_amp0811_gm_ext_plus_nops_b72/checkpoints/model.ckpt",
)

# Build the model from the default settings - taken from the official HuggingFace Demo
model = YourMT3(
    audio_cfg=audio_cfg,
    model_cfg=model_cfg,
    shared_cfg=shared_cfg,
    task_manager=TaskManager(task_name="mt3_full_plus"),
    write_output_dir=".",  # makes the model set up its MIDI instrument table
)

# Read the checkpoint file and copy the weights into the model
with _checkpoint_unpickling_module_alias():
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
model.load_state_dict(checkpoint["state_dict"])

# Give the finished model to the adapter
adapter = YourMT3Adapter(model_key="ymt3plus")
adapter.model = model.eval()
adapter._model_loaded = True


def convert_to_pdf(musicxml_path):
    """Render a MusicXML score to PDF with MuseScore."""
    pdf_path = Path(musicxml_path).with_suffix(".pdf")
    subprocess.run(["mscore", "-o", str(pdf_path), str(musicxml_path)], check=True)
    return pdf_path


# --- API ---

@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    uploaded_file = request.files["file"]
    if not uploaded_file.filename:
        return jsonify({"error": "No file selected"}), 400

    try:
        tempo = int(request.form.get("tempo", 120))
    except (TypeError, ValueError):
        return jsonify({"error": "Tempo must be a whole number"}), 400
    name = Path(uploaded_file.filename).stem

    # WAV -> numbers the model can read
    audio, sample_rate = sf.read(uploaded_file)
    if audio.ndim > 1:  # stereo -> mono
        audio = audio.mean(axis=1)

    # Audio -> MIDI
    midi_path = f"{MIDI_DIRECTORY}/{name}.mid"
    adapter.transcribe(audio, sr=sample_rate).save(midi_path)

    midi = pretty_midi.PrettyMIDI(midi_path)
    fixed = pretty_midi.PrettyMIDI(initial_tempo=tempo)
    fixed.instruments = midi.instruments
    fixed.write(midi_path)

    # MIDI -> sheet music -> PDF
    sheet_music_path = f"{SHEET_MUSIC_DIRECTORY}/{name}.musicxml"
    converter.parse(midi_path).write("musicxml", fp=sheet_music_path)

    try:
        pdf_path = convert_to_pdf(sheet_music_path)
    except (OSError, subprocess.CalledProcessError) as error:
        app.logger.exception("Could not render %s as PDF", sheet_music_path)
        return jsonify({"error": f"PDF conversion failed: {error}"}), 500

    return send_file(
        pdf_path,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=f"{pdf_path.stem}.pdf",
    )


if __name__ == "__main__":
    app.run(port=5001)
