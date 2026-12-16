import { useEffect, useRef, useState } from "react";

import "./wavuploader.css";

const MAX_FILE_SIZE_MB = 20; //decide on limit later

const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;


function formatFileSize(bytes) {

  const megabytes = bytes / (1024 * 1024);

  if (megabytes >= 1) {
    return `${megabytes.toFixed(1)} MB`;
  }

  const kilobytes = bytes / 1024;

  return `${kilobytes.toFixed(0)} KB`;
}

function validateFile(file) {

  const isWav = file.name.toLowerCase().endsWith(".wav");

  if (!isWav) {
    return "Please choose a .wav file.";  //chnage later once we accept other formats
  }

  if (file.size === 0) {
    return "That file is empty. Please choose a different recording.";
  }

  if (file.size > MAX_FILE_SIZE_BYTES) {
    return `That file is too large. The limit is ${MAX_FILE_SIZE_MB} MB.`;
  }

  return null;
}


export default function WavUploader({ onConvert }) {

  
  const [file, setFile] = useState(null);

  const [audioUrl, setAudioUrl] = useState(null);

  const [error, setError] = useState(null);

  const [isConverting, setIsConverting] = useState(false);

  // tempo in BPM. Empty string = let the backend use its default (120).
  const [tempo, setTempo] = useState("");

  //for the drag and drop file effect
  const [isDragging, setIsDragging] = useState(false);

  // Lets the drop zone open the hidden file picker.
  const fileInputRef = useRef(null);


  useEffect(() => {

    if (!file) {
      setAudioUrl(null);
      return;
    }

    const url = URL.createObjectURL(file);

    setAudioUrl(url);

    return () => {
      URL.revokeObjectURL(url);
    };

  }, [file]); //our dependency is users file input


  // Shared logic for both clicking to choose and drag-and-drop.
  function handleFile(newFile) {

    if (!newFile) {
      return;
    }

    const problem = validateFile(newFile);

    if (problem) {
      setError(problem);
      setFile(null);
      return;
    }

    setError(null);
    setFile(newFile);
  }


  function handleInputChange(event) {

    const chosenFile = event.target.files[0];

    handleFile(chosenFile);

    // resetting the input
    event.target.value = "";
  }


  function handleDragOver(event) {

    // Needed so the browser allows dropping here.
    event.preventDefault();

    setIsDragging(true);
  }


  function handleDragLeave() {

    setIsDragging(false);
  }


  function handleDrop(event) {

    // Stop the browser from opening the file in a new tab.
    event.preventDefault();

    setIsDragging(false);

    const droppedFile = event.dataTransfer.files[0];

    handleFile(droppedFile);
  }


  function openFilePicker() {

    fileInputRef.current.click();
  }


  function handleKeyDown(event) {

    // to pick with enter or space
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openFilePicker();
    }
  }


  function handleClear() {

    setFile(null);
    setError(null);
  }


  async function handleConvert() {

    if (!file || !onConvert) {
      return;
    }

    // must match the backend's check in /convert (whole number, 40-300)
    if (tempo !== "") {
      const bpm = Number(tempo);

      if (!Number.isInteger(bpm) || bpm < 40 || bpm > 300) {
        setError("Tempo must be a whole number between 40 and 300 BPM.");
        return;
      }
    }

    setIsConverting(true);
    setError(null);

    try {
      await onConvert(file, tempo);
    } catch (conversionError) {
      setError(conversionError.message || "Conversion failed.");
    } finally {
      setIsConverting(false);
    }
  }


  const dropZoneClass = isDragging
    ? "drop-zone drop-zone--dragging"
    : "drop-zone";


  return (
    <div className="uploader">

      <input
        ref={fileInputRef}
        type="file"
        accept=".wav,audio/wav"
        onChange={handleInputChange}
        hidden
      />



      <div
        className={dropZoneClass}
        role="button"
        tabIndex={0}
        onClick={openFilePicker}
        onKeyDown={handleKeyDown}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <p className="drop-zone__title">
          Drag a .wav file here
        </p>

        <p className="drop-zone__hint">
          or click to choose one (max {MAX_FILE_SIZE_MB} MB)
        </p>
      </div>


     
      {error && (
        <p className="uploader__error" role="alert">
          {error}
        </p>
      )}


      
      {file && (
        <div className="file-card">

          <div className="file-card__info">
            <span className="file-card__name">
              {file.name}
            </span>

            <span className="file-card__size">
              {formatFileSize(file.size)}
            </span>
          </div>


          {audioUrl && (
            <audio
              className="file-card__player"
              controls
              src={audioUrl}
            />
          )}


          {/* tempo setting, sent to the backend with the file */}
          <div className="tempo-field">
            <label className="tempo-field__label" htmlFor="tempo-input">
              Tempo (BPM)
            </label>

            <input
              id="tempo-input"
              className="tempo-field__input"
              type="number"
              min={40}
              max={300}
              step={1}
              placeholder="120"
              value={tempo}
              onChange={(event) => setTempo(event.target.value)}
              disabled={isConverting}
            />

            <span className="tempo-field__hint">
              Leave blank for 120 BPM
            </span>
          </div>


          <div className="file-card__actions">
            <button
              className="button button--secondary"
              onClick={handleClear}
              disabled={isConverting}
            >
              Choose a different file
            </button>

            <button
              className="button button--primary"
              onClick={handleConvert}
              disabled={isConverting}
            >
              {isConverting ? "Converting..." : "Convert to sheet music"}
            </button>
          </div>

        </div>
      )}

    </div>
  );
}
