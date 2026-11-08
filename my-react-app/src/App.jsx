import WavUploader from "./components/wavupload.jsx";
import { useEffect, useState } from "react";


export default function App() {

  //------------------FLASK API CONNECTION HERE-----------------------------

  const [serverMessage, setServerMessage] = useState("connecting to flask");

  useEffect(()=> {

    async function testServer() {
      try {
      const res = await fetch("http://localhost:5001/api/hello");
      const data = await res.json();

      setServerMessage(data.message);

      console.log('success')


      } catch(err) {
        console.log('error')
      }
    }

    
    
    testServer();


  }, [])



  //-----------------------------------------------------------------------

  // Placeholder until the Flask API is ready.
  // Later this will send the file to the server.
  function handleConvert(file) {

    console.log("Ready to convert:", file.name);

    alert(`"${file.name}" is ready. Conversion will be connected to the server soon.`);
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