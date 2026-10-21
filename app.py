from flask import Flask, jsonify, request, session, make_response
from flask_cors import CORS     # for connecting to react
from basic_pitch.inference import predict_and_save
from basic_pitch import ICASSP_2022_MODEL_PATH
from music21 import converter, note, chord

app = Flask(__name__)

# @app.route("/")   # for the home page - @TODO
def main():
    # @TODO get audio file from frontend
    
    file_path = input("Enter the file path: ")

    # convert audio to MIDI - this pauses the program, we don't need to timer for music21
    predict_and_save(
        audio_path_list=[f"Samples/{file_path}"],
        output_directory="./MIDI output",              
        save_midi=True,                
        sonify_midi=False,             # render the MIDI a a .wav - False
        save_model_outputs=False,      # save raw model activations as .npz (for debugging) - False
        save_notes=False,              # save the note events as a .csv - False
        model_or_model_path=ICASSP_2022_MODEL_PATH,    # which model to use
        midi_tempo=130,
        # These settings were suggested by Claude for the Electric Piano I used
        onset_threshold=0.55,          # confidence needed to start a note (higher = fewer false notes)
        frame_threshold=0.35,          # confidence needed to keep a note sounding (higher = shorter/fewer notes)
        minimum_note_length=70,       # drop notes shorter than this, in ms (kills ghost notes)
        minimum_frequency=250,         # ignore anything below this pitch, in Hz
        maximum_frequency=4200,         # ignore anything above this pitch, in Hz
        melodia_trick=False,           # disable the extra post-processing that can add harmonic notes
    )

    """ It also suggested these settings for different instruments as per its 
    general knowledge, and could not verify from an actual source
    # Shared defaults, overridden per instrument below
BASE = dict(
    onset_threshold=0.5,       # confidence to start a note
    frame_threshold=0.3,       # confidence to keep a note sounding
    minimum_note_length=100,   # ms; drop shorter notes
    melodia_trick=True,        # extra pass that recovers sustained notes
)

PRESETS = {
    "piano":   {**BASE, "onset_threshold": 0.55, "frame_threshold": 0.35,
                "minimum_frequency": 27,  "maximum_frequency": 4200,
                "melodia_trick": False},
    "guitar":  {**BASE, "onset_threshold": 0.55, "minimum_note_length": 80,
                "minimum_frequency": 80,  "maximum_frequency": 1200},
    "bass":    {**BASE, "minimum_note_length": 100,
                "minimum_frequency": 35,  "maximum_frequency": 500},
    "voice":   {**BASE, "minimum_frequency": 80,  "maximum_frequency": 1100,
                "multiple_pitch_bends": True},
    "violin":  {**BASE, "minimum_frequency": 190, "maximum_frequency": 3500,
                "multiple_pitch_bends": True},
    "flute":   {**BASE, "minimum_frequency": 260, "maximum_frequency": 2200},
    "sax":     {**BASE, "minimum_frequency": 100, "maximum_frequency": 1000,
                "multiple_pitch_bends": True},
    "synth_lead": {**BASE, "minimum_frequency": 60, "maximum_frequency": 2000},
    "generic": {**BASE},  # fallback: no frequency limits
} 
Don’t ship those exact numbers, since they’re specific to this chord clip.
The lesson is that the ceiling should sit just above the instrument’s highest fundamental,
not at its highest overtone. My presets used generous ceilings (guitar 1200 Hz, piano 4200 Hz),
which would let overtone ghosts like the F#5 through. Tighter ranges per instrument,
ideally with an optional user-selectable range, will give cleaner results at the cost of clipping very high notes.
"""

    # Convert MIDI to MusicXML

    # Parse and load the MIDI file into a Stream object
    file_name = file_path[:-4]      # Remove the .wav / .mp3 extension
    score = converter.parse(f"./MIDI output/{file_name}_basic_pitch.mid") # all basic pitch outputs end with _basic_pitch by default

    # We should add instrument specification later

    # write a file
    score.write("musicxml", fp=f"./Sheet Music/{file_name}.musicxml")

    # Open and display the file as standard sheet music
    score.show()

main()