from flask import Flask, jsonify, request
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


# --- API ---

@app.route("/convert", methods=["POST"])
def convert():
    uploaded_file = request.files["file"]
    tempo = int(request.form.get("tempo", 120))
    name = uploaded_file.filename.rsplit(".", 1)[0]  # "song.wav" -> "song"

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

    return jsonify({
        "message": "Conversion complete!",
        "midi_file": midi_path,
        "sheet_music_file": sheet_music_path,
    })


if __name__ == "__main__":
    app.run(port=5001)