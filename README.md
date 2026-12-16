# Sound to Score

**From audio to sheet music.**

Sound to Score is a web application that turns a recording of a single melody into readable sheet music. Users upload a WAV file, and the app transcribes it into a score they can preview in the browser and download as a PDF or MusicXML file.

**Team:** Niharika Battarusetty, Pranet Kumar, Brianna Sanchez Prats

---

## Introduction

### The problem

Musicians, songwriters, and students often want to write down a melody they recorded, improvised, or heard online and want to practice. Transcribing music by ear is slow, especially when no sheet music exists, and many players can play by ear but never learned to write standard notation. Notation software still requires entering every note by hand.

### Our solution

Sound to Score automates that step. A user uploads a recording and gets sheet music back, saving the time spent listening, pausing, and writing notes down manually.

### Intended users

Instrumentalists, music students, and composers or songwriters who want a quick way to turn a simple recorded melody into standard notation.

### Scope

We focused on transcribing **one melody at a time** instead of chords or full multi-instrument recordings. This let us build and polish the complete audio-to-sheet-music pipeline rather than trying to separate several musical parts at once.

---

## Features

- Upload a WAV file by drag-and-drop or by choosing it from your computer
- Clear error messages for invalid uploads (wrong file type, empty, or too large)
- Preview the audio before converting
- Set the tempo of the recording
- Automatic transcription of the melody into notes, pitches, and durations
- In-browser preview of the generated sheet music
- Download the score as a PDF, with MusicXML as a fallback

### Limitations

- Only single-melody WAV recordings are supported
- MP3 support and chord transcription are not implemented
- PDF generation requires MuseScore to be installed where the backend runs
- Transcription may produce extra or missing notes

---

## Technical Architecture

```mermaid
flowchart LR
    A[React frontend] -- WAV + tempo --> B[Flask API]
    B -- audio --> C[Transcription<br/>YourMT3]
    C -- MIDI --> D[Post-processing<br/>pretty_midi + music21]
    D -- MusicXML --> E[PDF rendering<br/>MuseScore CLI]
    E -- PDF --> B
    B -- PDF or MusicXML --> A
```

### Frontend (React)

- **Role:** The user interface. It handles file upload, validation, audio preview, tempo input, the sheet music preview, and the download.
- **Interactions:** Sends the WAV file and selected tempo to the Flask API, then displays and downloads the PDF (or MusicXML) the API returns.
- **Built with:** JavaScript, React, Vite
- **Worked on by:** Niharika

### Flask API

- **Role:** Connects the frontend to the processing pipeline. It receives uploads, runs each processing step in order, and returns the finished file.
- **Interactions:** Receives files from the frontend, passes audio to transcription, and sends the generated PDF back using Flask's `send_file()`.
- **Built with:** Python, Flask, Flask-CORS
- **Worked on by:** Brianna

### Transcription

- **Role:** Converts audio into musical notes.
- **Interactions:** Receives preprocessed audio from the Flask API and produces a MIDI file for post-processing.
- **Built with:** Python, YourMT3, which detects notes, pitches, instruments, and durations
- **Worked on by:** Pranet

### Post-processing

- **Role:** Cleans up the raw transcription so it reads as proper sheet music.
- **Interactions:** Takes the MIDI file from transcription, applies the user's tempo, aligns note timings to a sixteenth-note grid, keeps measure lengths consistent, and outputs MusicXML.
- **Built with:** Python, pretty_midi, music21
- **Worked on by:** Pranet

### PDF rendering

- **Role:** Turns the score into a readable, downloadable PDF.
- **Interactions:** Takes the MusicXML file from post-processing, runs MuseScore's command-line tool to create the PDF, and hands it back to the Flask API. If rendering fails, the MusicXML file is returned instead.
- **Built with:** MuseScore CLI, called from Python
- **Worked on by:** Brianna

---

## Installation

### Requirements

- Node.js (v18 or newer) and npm
- Python 3.10 or newer
- MuseScore 4, needed for PDF output
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Niha177/CS222-Music-to-Sheet.git
cd CS222-Music-to-Sheet
```

### 2. Set up the backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:

- **macOS / Linux:** `source venv/bin/activate`
- **Windows:** `venv\Scripts\activate`

Install the dependencies:

```bash
pip install -r requirements.txt
```

Make sure MuseScore is installed and its command-line tool is available on your system, since the backend uses it to generate PDFs.

Start the server:

```bash
python app.py
```

The backend runs at `http://localhost:5001`.

> **macOS note:** We use port 5001 because AirPlay Receiver occupies port 5000 on Macs.

### 3. Set up the frontend

In a new terminal:

```bash
cd frontend/my-react-app
npm install
npm run dev
```

Open the address Vite prints in the terminal, usually `http://localhost:5173`.

### 4. Use the app

1. Make sure both the backend and frontend are running.
2. Upload a WAV file of a single melody.
3. Set the tempo and click **Convert**.
4. Preview the sheet music and download it as a PDF.

---

## Team Members and Roles

| Member | Role |
|---|---|
| **Niharika Battarusetty** | Built the React UI and frontend, the sheet music preview and download, and the frontend side of the backend integration |
| **Pranet Kumar** | Built the transcription pipeline with YourMT3 and post-processing with pretty_midi and music21 |
| **Brianna Sanchez Prats** | Implemented the initial frontend/backend integration, handled audio upload, and automated PDF generation and delivery with MuseScore's CLI and Flask’s send_file().|

