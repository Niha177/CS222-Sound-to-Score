import WavUploader from "./components/wavupload.jsx";
import PdfDownload from "./components/pdfDownload.jsx"
import { useState } from "react";


export default function App() {

  const USE_MOCK = false; //set to true to fake the conversion without the backend

  const [data, setData] = useState(null) // object URL of the returned PDF
  const [success, setSuccess] = useState(false)


  async function handleConvert(file, tempo) {

    setSuccess(false);

    if (USE_MOCK) {

      await new Promise((resolve) => setTimeout(resolve, 2000));

      setSuccess(true);
      setData("/Test_Files/TESTING.pdf");

      return;
    }

    // form fields must match what backend/app.py /convert reads
    const formData = new FormData();
    formData.append("file", file);

    // only send tempo if the user typed one; the backend defaults to 120
    if (tempo !== "" && tempo !== undefined) {
      formData.append("tempo", tempo);
    }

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

    // The backend returns either a PDF (200) or a JSON error (400/500).
    if (!response.ok) {
      const reply = await response.json().catch(() => ({}));
      throw new Error(reply.error || "Conversion failed.");
    }

    // On success the body is the finished PDF, so read it as a blob and hand
    // it to the browser as an object URL that PdfDownload can preview/download.
    const pdfBlob = await response.blob();
    if (data) URL.revokeObjectURL(data); // free the previous URL
    setData(URL.createObjectURL(pdfBlob));
    setSuccess(true);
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

      <WavUploader 
        onConvert={handleConvert} 

      />

       {/* show the finished PDF (mock mode uses the bundled test PDF) */}
       {success && data && <PdfDownload data={data}/>}

    </main>
  );
}
