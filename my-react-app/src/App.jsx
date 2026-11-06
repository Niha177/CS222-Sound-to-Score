import WavUploader from "./components/wavupload.jsx";


export default function App() {

  // Placeholder until the Flask API is ready.
  // Later this will send the file to the server.
   async function handleConvert(file) {

    console.log("Ready to convert:", file.name);

    alert(`"${file.name}" is ready. Conversion will be connected to the server soon.`);

    const formData = new FormData();
    formData.append("file", file);

    try{
      const response = await fetch("http://127.0.0.1:5000/convert", {method: "POST", body: formData,}

      );

      const data = await response.json();

      if(!response.ok){
        throw new Error(data.error || "Upload failed")
      }

      alert(data.message);
    }
    catch(error){
      console.error("Upload error:", error);
      alert(error.message);
    }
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

      <WavUploader onConvert={handleConvert} />

    </main>
  );
}