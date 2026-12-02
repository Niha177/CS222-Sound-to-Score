from pathlib import Path

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS     # for connecting to react
from basic_pitch.inference import predict_and_save
from basic_pitch import ICASSP_2022_MODEL_PATH
from music21 import converter, instrument as music21_instrument
from werkzeug.utils import secure_filename
import subprocess   #Allows backend to run external program

app = Flask(__name__)
CORS(app)               #allow requests

PROJECT_ROOT = Path(__file__).resolve().parent
SAMPLES_DIRECTORY = PROJECT_ROOT / "Samples"
MIDI_DIRECTORY = PROJECT_ROOT / "MIDI output"
SHEET_MUSIC_DIRECTORY = PROJECT_ROOT / "Sheet Music"

# default note lengths are as per 120 BM 
PRESETS = {
    "piano":   {"onset_threshold": 0.8, "frame_threshold": 0.6, # tested
                "minimum_frequency": 27,  "maximum_frequency": 4200},
    "guitar":  {"onset_threshold": 0.7, "frame_threshold": 0.6,     # tested
                "minimum_frequency": 65,"maximum_frequency": 1200}, 
    "bass":    {"onset_threshold": 0.6, "frame_threshold": 0.6,     # tested
                "minimum_frequency": 35, "maximum_frequency": 400},
    "violin":  {"onset_threshold": 0.6, "frame_threshold": 0.6,     # tested - violin's volume does not start with an attack
                "minimum_frequency": 170, "maximum_frequency": 2800},
    "flute":   {"onset_threshold": 0.6, "frame_threshold": 0.6,     # tested - might need slight adjustments
                "minimum_frequency": 130, "maximum_frequency": 2200},
    "horn":   {"onset_threshold": 0.8, "frame_threshold": 0.6,      # tested
                "minimum_frequency": 50, "maximum_frequency": 1000},
    "default": {"onset_threshold": 0.8, "frame_threshold": 0.6,
                "minimum_frequency": None, "maximum_frequency": None}
}

# These classes provide both the visible part name in MusicXML and the matching
# MIDI instrument metadata.  Keep the keys aligned with the values sent by the
# instrument picker in the React app.
SHEET_MUSIC_INSTRUMENTS = {
    "piano": music21_instrument.Piano,
    "guitar": music21_instrument.AcousticGuitar,
    "bass": music21_instrument.ElectricBass,
    "violin": music21_instrument.Violin,
    "flute": music21_instrument.Flute,
    "horn": music21_instrument.Horn,
    "default": music21_instrument.Instrument,
}


def apply_sheet_music_instrument(score, selected_instrument):
    """Replace Basic Pitch's Electric Piano metadata with the user's choice."""
    instrument_class = SHEET_MUSIC_INSTRUMENTS[selected_instrument]

    for part in score.parts:
        existing_instruments = list(
            part.recurse().getElementsByClass(music21_instrument.Instrument)
        )
        if existing_instruments:
            for existing in existing_instruments:
                selected = instrument_class()
                if selected_instrument == "default":
                    selected.instrumentName = "Instrument"
                    selected.partName = "Instrument"
                existing.activeSite.replace(existing, selected)
        else:
            selected = instrument_class()
            if selected_instrument == "default":
                selected.instrumentName = "Instrument"
                selected.partName = "Instrument"
            part.insert(0, selected)


def convert_to_sheet_music(file_path, instrument="default", tempo=120):
    values = PRESETS.get(instrument, PRESETS["default"])
    ONSET_THRESHOLD = values["onset_threshold"]
    FRAME_THRESHOLD = values["frame_threshold"]
    MIN_FREQ = values["minimum_frequency"]
    MAX_FREQ = values["maximum_frequency"]
    MIN_NOTE_LEN = 75 * (120 / tempo)
    # Go down till 16th triplets. 75 ms is the default for 120 BPM


    # convert audio to MIDI. This pauses the program, we don't need a timer for music21
    predict_and_save(
        audio_path_list=[str(file_path)],
        output_directory=str(MIDI_DIRECTORY),
        save_midi=True,                
        sonify_midi=False,             # render the MIDI a a .wav - False
        save_model_outputs=False,      # save raw model activations as .npz (for debugging) - False
        save_notes=False,              # save the note events as a .csv - False
        model_or_model_path=ICASSP_2022_MODEL_PATH,    # which model to use
        midi_tempo=tempo,
        onset_threshold=ONSET_THRESHOLD,          # confidence needed to start a note (higher = fewer false notes)
        frame_threshold=FRAME_THRESHOLD,          # confidence needed to keep a note sounding (higher = shorter/fewer notes)
        minimum_frequency=MIN_FREQ,               # ignore anything below this pitch, in Hz
        maximum_frequency=MAX_FREQ,               # ignore anything above this pitch, in Hz
        minimum_note_length = MIN_NOTE_LEN,         # drop notes shorter than this, in ms (kills ghost notes)
        multiple_pitch_bends = False,
        melodia_trick=False,                      # disable the extra post-processing that can add harmonic notes
    )

    # Convert MIDI to MusicXML

    # Parse and load the MIDI file into a Stream object
    file_name = file_path.stem
    score = converter.parse(str(MIDI_DIRECTORY / f"{file_name}_basic_pitch.mid"))

    # Path.stem removes the final extension, so the displayed score title
    # matches the uploaded audio filename without its file type.
    score.metadata.title = file_name
    apply_sheet_music_instrument(score, instrument)

    # write a file
    sheet_music_path = SHEET_MUSIC_DIRECTORY / f"{file_name}.musicxml"
    score.write("musicxml", fp=str(sheet_music_path))
    return sheet_music_path

#PDF Conversion
def convert_to_pdf(musicxml_path):
    pdf_path = musicxml_path.with_suffix(".pdf")

    subprocess.run(
        ["mscore", "-o", str(pdf_path), str(musicxml_path)], 
        check = True
    )
    return pdf_path

@app.route("/convert", methods=["POST"])
def file_upload():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    uploaded_file = request.files["file"]
    if not uploaded_file.filename or not uploaded_file.filename.lower().endswith(".wav"):
        return jsonify({"error": "Please upload a WAV file"}), 400

    filename = secure_filename(uploaded_file.filename)
    if not filename:
        return jsonify({"error": "Invalid filename"}), 400

    instrument = request.form.get("instrument", "default").lower()
    if instrument not in PRESETS:
        return jsonify({"error": "Invalid instrument"}), 400

    try:
        tempo = int(request.form.get("tempo", 120))
    except (TypeError, ValueError):
        return jsonify({"error": "Tempo must be a whole number"}), 400

    if not 40 <= tempo <= 300:
        return jsonify({"error": "Tempo must be between 40 and 300 BPM"}), 400

    SAMPLES_DIRECTORY.mkdir(exist_ok=True)
    uploaded_file_path = SAMPLES_DIRECTORY / filename
    uploaded_file.save(str(uploaded_file_path))

    try:
        sheet_music_path = convert_to_sheet_music(
            uploaded_file_path, instrument=instrument, tempo=tempo
        )
        pdf_path = convert_to_pdf(sheet_music_path)
        #   Do something with this
    except Exception as error:
        app.logger.exception("Could not convert %s", filename)
        return jsonify({"error": f"Conversion failed: {error}"}), 500

    #return jsonify({
    #    "message": "Conversion complete!",
    #    "uploaded_file": str(uploaded_file_path.relative_to(PROJECT_ROOT)),
    #    "sheet_music_file": str(sheet_music_path.relative_to(PROJECT_ROOT)),
    #    "pdf_file": str(pdf_path.relative_to(PROJECT_ROOT)),
    #})

    return send_file(
        pdf_path,                                   #Identifies the file Flask should send
        mimetype = "application/pdf",               #Notifies the browser that the reponse contains a PDF
        as_attachment = False,                      #Allows browser to display the PDF instead of forcing a download
        download_name = f"{pdf_path.stem}.pdf"      #Specifies file name for the response
    )

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
