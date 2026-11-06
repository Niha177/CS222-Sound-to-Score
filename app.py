from flask import Flask, jsonify, request, session, make_response
from flask_cors import CORS     # for connecting to react
from basic_pitch.inference import predict_and_save
from basic_pitch import ICASSP_2022_MODEL_PATH
from music21 import converter, note, chord

app = Flask(__name__)
CORS(app)               #allow requests

# default note lengths are as per 120 BM 
PRESETS = {
    "piano":   {"onset_threshold": 0.8, "frame_threshold": 0.6, # tested
                "minimum_frequency": 27,  "maximum_frequency": 4200},
    "guitar":  {"onset_threshold": 0.8, "frame_threshold": 0.6,
                "minimum_frequency": 80,"maximum_frequency": 2400},
    "bass":    {"onset_threshold": 0.8, "frame_threshold": 0.6,
                "minimum_frequency": 35, "maximum_frequency": None},
    "violin":  {"onset_threshold": 0.5, "frame_threshold": 0.6,     # tested - violin's volume does not start with an attack
                "minimum_frequency": 170, "maximum_frequency": 2800},
    "flute":   {"onset_threshold": 0.8, "frame_threshold": 0.6,
                "minimum_frequency": 260, "maximum_frequency": 2200},
    "horn":   {"onset_threshold": 0.8, "frame_threshold": 0.6,      # tested
                "minimum_frequency": 50, "maximum_frequency": 1000},
    "default": {"onset_threshold": 0.8, "frame_threshold": 0.6,
                "minimum_frequency": None, "maximum_frequency": None}
}
#Flask route
@app.route("/convert", methods = ["POST"])   # for the home page
def file_upload():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400          #Handles mismatch of field name in HTTP request

    file = request.files["file"]                                    #Saves uploaded file to variable name file
    if not file.filename or not file.filename.lower().endswith(".wav"):
        return jsonify({"error": "Please upload a WAV file"}), 400. #Handles invalid file type

    file.save("Samples/test.wav")                                   #Replace to handle multiple saves later

    return jsonify({"message": "Upload complete!"})                 #Confirms successful upload

def main():
    # @TODO get audio file from frontend
    
    file_path = input("Enter the file path: ")
    instrument = input("Enter the instrument: ").strip().lower()
    TEMPO = float(input("Enter the tempo: "))

    if (instrument in PRESETS.keys()):
        values = PRESETS[instrument]
    else:
        values = PRESETS["default"]
    ONSET_THRESHOLD = values["onset_threshold"]
    FRAME_THRESHOLD = values["frame_threshold"]
    MIN_FREQ = values["minimum_frequency"]
    MAX_FREQ = values["maximum_frequency"]
    MIN_NOTE_LEN = 75 * (120 / TEMPO)
    # Go down till 16th triplets. 75 ms is the default for 120 BPM

    

    # convert audio to MIDI. This pauses the program, we don't need a timer for music21
    predict_and_save(
        audio_path_list=[f"Samples/{file_path}"],
        output_directory="./MIDI output",              
        save_midi=True,                
        sonify_midi=False,             # render the MIDI a a .wav - False
        save_model_outputs=False,      # save raw model activations as .npz (for debugging) - False
        save_notes=False,              # save the note events as a .csv - False
        model_or_model_path=ICASSP_2022_MODEL_PATH,    # which model to use
        midi_tempo=TEMPO,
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
    file_name = file_path[:-4]      # Remove the .wav / .mp3 extension
    score = converter.parse(f"./MIDI output/{file_name}_basic_pitch.mid") # all basic pitch outputs end with _basic_pitch by default

    # We should add instrument specification later

    # write a file
    score.write("musicxml", fp=f"./Sheet Music/{file_name}.musicxml")

    # Open and display the file as standard sheet music
    score.show()

if __name__ == "__main__":              #If app.py is running
    app.run(debug = True, port = 5000)  #Start Flask server

#main()