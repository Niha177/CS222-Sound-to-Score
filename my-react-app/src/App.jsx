import WavUploader from "./components/wavupload.jsx";
import PdfDownload from "./components/pdfDownload.jsx"
import { useEffect, useState } from "react";


export default function App() {

  //------------------FLASK API CONNECTION HERE-----------------------------

  const [serverMessage, setServerMessage] = useState("connecting to flask");

  useEffect(()=> {

    async function testServer() {
      try {
        // send a simple JSON message to Flask and read its JSON reply
        
        const res = await fetch("/api/hello", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: "Hello from React!" }),
        });

        if (!res.ok) {
          throw new Error(`Server responded with ${res.status}`);
        }

        const data = await res.json();

        setServerMessage(data.message);

        console.log("Flask replied:", data);

      } catch (err) {
        setServerMessage("could not connect to flask");
        console.log("error connecting to flask:", err);
      }
    }

    
    
    testServer();


  }, [])



  //-----------------------------------------------------------------------

 // const [file, setFile] = useState(null);


  //const [audioUrl, setAudioUrl] = useState(null);

  const USE_MOCK = false; //set to true to fake the conversion without the backend

  const[data, setData] = useState(null)
  const[success, setSuccess] = useState(false)
  const[result, setResult] = useState(null) // JSON reply from /convert



  async function handleConvert(file, tempo) {

    setSuccess(false);
    setResult(null);

    if (USE_MOCK) {


      await new Promise((resolve) => setTimeout(resolve, 2000));

      setSuccess(true); //STATE
      setData("/Test_Files/TESTING.pdf")


      return;
    }

    // form fields must match what backend/app.py /convert reads
    const formData = new FormData();
    formData.append("file", file);

    // only send tempo if the user typed one; the backend defaults to 120
    if (tempo !== "" && tempo !== undefined) {
      formData.append("tempo", tempo);
    }

    // TODO: send the user's instrument once there's a picker in the UI
    // formData.append("instrument", "piano");

    let response;

    try {
      // relative URL: Vite forwards it to Flask (see vite.config.js)
      response = await fetch("/convert", {
        method: "POST",
        body: formData,
      });
    } catch {
      throw new Error("Could not reach the server. Is the backend running on port 5001?");
    }

    const reply = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(reply.error || "Conversion failed.");
    }

    console.log("Conversion result:", reply);

    setResult(reply);
    setSuccess(true); //STATE
  }


  return (
    <main
      style={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        padding: "60px 16px",
        fontFamily: "system-ui, sans-serif",
        background: "#f1f5f9",
      }}
    >

      <h1 style={{ margin: "0 0 8px", color: "#1e293b" }}>
        Sound to Score
      </h1>

      <p style={{ margin: "0 0 32px", color: "#64748b", textAlign: "center" }}>
        Upload a recording of a single melody to turn it into sheet music.
      </p>

      {/* backend connection status */}
      <p style={{ margin: "0 0 16px", color: "#64748b", fontSize: "0.85rem" }}>
        Server: {serverMessage}
      </p>

      <WavUploader 
        onConvert={handleConvert} 


      />

     
       {/* mock mode still shows the test PDF */}
       {success && USE_MOCK && <PdfDownload data={data}/>}

       {/* real backend: show what it returned.
           TODO: swap for PdfDownload once the backend produces a PDF */}
       {success && result && (
        <div
          style={{
            marginTop: "24px",
            padding: "16px",
            width: "100%",
            maxWidth: "520px",
            boxSizing: "border-box",
            borderRadius: "12px",
            background: "#ecfdf5",
            color: "#065f46",
          }}
        >
          <p style={{ margin: "0 0 6px", fontWeight: 600 }}>{result.message}</p>
          <p style={{ margin: "0 0 12px", fontSize: "0.9rem" }}>
            Download the score, then open it in MuseScore (or another notation
            app) to view, play or print it.
          </p>
          <a
            href={`/api/sheet-music/${encodeURIComponent(result.sheet_music_file.split("/").pop())}`}
            download
            style={{
              display: "inline-block",
              padding: "10px 16px",
              borderRadius: "8px",
              background: "#047857",
              color: "#ffffff",
              fontWeight: 600,
              textDecoration: "none",
            }}
          >
            Download sheet music (.musicxml)
          </a>
        </div>
       )}

    </main>
  );
}
