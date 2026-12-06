import os
from pathlib import Path
import shutil
import subprocess

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from huggingface_hub import hf_hub_download
from music21 import converter, note, stream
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


def _find_mscore():
    """Locate the MuseScore command-line binary.

    `mscore` must be on the PATH, but on macOS MuseScore ships as a .app bundle
    so the command isn't always exposed. Fall back to the standard app locations
    so PDF conversion works out of the box here.
    """
    on_path = shutil.which("mscore")
    if on_path:
        return on_path

    candidates = [
        Path("/Applications/MuseScore 4.app/Contents/MacOS/mscore"),
        Path("/Applications/MuseScore 3.app/Contents/MacOS/mscore"),
        Path("/Applications/MuseScore.app/Contents/MacOS/mscore"),
    ]
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)

    return None


def pad_parts(score):
    """Give every part the same number of measures.

    YourMT3 can add a short extra part (e.g. a stray bass note). MuseScore
    crashes on scores whose parts have different lengths, so fill the short
    ones with whole-measure rests.
    """
    parts = list(score.parts)
    longest = max(len(part.getElementsByClass(stream.Measure)) for part in parts)
    for part in parts:
        measures = part.getElementsByClass(stream.Measure)
        measure_length = measures[-1].barDuration.quarterLength
        for number in range(len(measures) + 1, longest + 1):
            measure = stream.Measure(number=number)
            measure.append(note.Rest(quarterLength=measure_length))
            part.append(measure)


def convert_to_pdf(musicxml_path):
    """Render a MusicXML score to PDF with MuseScore.

    MuseScore's CLI on macOS intermittently aborts (SIGABRT) *after* it has
    already written the output file, so we treat the written file — not the
    subprocess exit code — as the source of truth. We only raise if the PDF is
    genuinely missing/invalid.
    """
    mscore = _find_mscore()
    if mscore is None:
        raise FileNotFoundError(
            "MuseScore is required to render the PDF but could not be found. "
            "Install it or add `mscore` to your PATH."
        )

    pdf_path = Path(musicxml_path).with_suffix(".pdf")

    # NOTE: check=False on purpose. MuseScore can exit 134 after writing a good
    # PDF; using check=True would make us report failure for a fine file.
    result = subprocess.run(
        [mscore, "-o", str(pdf_path), str(musicxml_path)],
        capture_output=True,
    )

    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        # A real render failure (no PDF produced at all).
        detail = (result.stderr or result.stdout or "").decode("utf-8", "replace")
        pdf_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"MuseScore exited {result.returncode} without producing a PDF: {detail.strip()[:300]}"
        )

    # The file was written; sanity-check it is an actual PDF, not a partial one.
    with pdf_path.open("rb") as fh:
        fh.seek(max(0, pdf_path.stat().st_size - 20))
        has_eof = b"%%EOF" in fh.read()

    if not has_eof:
        pdf_path.unlink(missing_ok=True)
        raise RuntimeError(
            "MuseScore produced an incomplete PDF (missing EOF marker)."
        )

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
    # Snap timings to a 16th-note grid. The default grid also allows triplets,
    # which produces broken tuplets (e.g. 12:11) that crash MuseScore.
    score = converter.parse(midi_path, quarterLengthDivisors=(4,))
    pad_parts(score)
    score.metadata.title = name  # title = audio filename without extension
    score.write("musicxml", fp=sheet_music_path)

    try:
        pdf_path = convert_to_pdf(sheet_music_path)
    except (OSError, subprocess.CalledProcessError, RuntimeError):
        # No PDF (e.g. MuseScore isn't installed): send the MusicXML instead so
        # the user can still open it in a notation app. The frontend checks the
        # Content-Type to tell the two apart.
        app.logger.exception("Could not render %s as PDF; sending MusicXML", sheet_music_path)
        return send_file(
            os.path.abspath(sheet_music_path),
            mimetype="application/vnd.recordare.musicxml+xml",
            as_attachment=True,
            download_name=f"{name}.musicxml",
        )

    return send_file(
        pdf_path,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=f"{pdf_path.stem}.pdf",
    )


if __name__ == "__main__":
    app.run(port=5001)
