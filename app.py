from flask import Flask, jsonify, request, session, make_response
from flask_cors import CORS     # for connecting to react
from basic_pitch.inference import predict_and_save
from basic_pitch import ICASSP_2022_MODEL_PATH
from music21 import converter, note, chord

app = Flask(__name__)

# @app.route("/")   # for the home page - @TODO
def main():
    # @TODO get audio file
    

    # convert audio to MIDI - this pauses the program, we don't need to timer for music21
    predict_and_save(
        ["./Samples/C Major.mp3"],  # input(s) - would actually be replaced with user input
        "./MIDI output",                   # output directory
        True,                   # save as MIDI
        False,                  # save as .wav
        False,                  # Save predicted notes as NPZ file
        False,                  # save as SVC         
        ICASSP_2022_MODEL_PATH  # the model to use
    )

    # Convert MIDI to MusicXML

    # Parse and load the MIDI file into a Stream object
    score = converter.parse("./MIDI output/C Major_basic_pitch.mid") # all basic pitch outputs end with _basic_pitch by default

    # write a file
    score.write("musicxml", fp="./Sheet Music/C Major.musicxml")

    # Open and display the file as standard sheet music
    score.show()

main()