from flask import Flask, jsonify, request
from flask_cors import CORS
from huggingface_hub import hf_hub_download
from music21 import converter
import soundfile as sf
import torch
import pretty_midi
from werkzeug.utils import secure_filename
from mt3_infer.adapters.yourmt3 import YourMT3Adapter
from mt3_infer.models.yourmt3.config.config import shared_cfg, audio_cfg, model_cfg
from mt3_infer.models.yourmt3.inference_loader import _checkpoint_unpickling_module_alias
from mt3_infer.models.yourmt3.model.ymt3 import YourMT3
from mt3_infer.models.yourmt3.utils.task_manager import TaskManager

app = Flask(__name__)
CORS(app)  # lets the React dev server call this API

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


# --- API ---

@app.route("/api/hello", methods=["GET", "POST"])
def hello():
    """Simple connection check: echoes back whatever JSON the frontend sends."""
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        return jsonify({
            "message": "Hello from Flask!",
            "received": data,
        })

    return jsonify({"message": "Hello from Flask!"})


@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    uploaded_file = request.files["file"]
    # secure_filename strips path parts, so the name is safe to use in output paths
    filename = secure_filename(uploaded_file.filename or "")
    name, _, extension = filename.rpartition(".")  # "song.wav" -> "song"
    if not name or extension.lower() != "wav":
        return jsonify({"error": "Please upload a WAV file"}), 400

    try:
        tempo = int(request.form.get("tempo", 120))
    except (TypeError, ValueError):
        return jsonify({"error": "Tempo must be a whole number"}), 400

    if not 40 <= tempo <= 300:
        return jsonify({"error": "Tempo must be between 40 and 300 BPM"}), 400

    try:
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

        # MIDI -> sheet music
        sheet_music_path = f"{SHEET_MUSIC_DIRECTORY}/{name}.musicxml"
        converter.parse(midi_path).write("musicxml", fp=sheet_music_path)
    except Exception as error:
        app.logger.exception("Could not convert %s", filename)
        return jsonify({"error": f"Conversion failed: {error}"}), 500

    return jsonify({
        "message": "Conversion complete!",
        "midi_file": midi_path,
        "sheet_music_file": sheet_music_path,
    })


if __name__ == "__main__":
    app.run(port=5001)
