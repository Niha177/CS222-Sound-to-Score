import WavUploader from "./components/wavupload.jsx";


export default function App() {

  async function handleConvert(file, { instrument, tempo }) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("instrument", instrument);
    formData.append("tempo", tempo);

    const response = await fetch("http://localhost:5001/convert", {
      method: "POST",
      body: formData,
    });
    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.error || "Conversion failed.");
    }

    console.log(result.message);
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
