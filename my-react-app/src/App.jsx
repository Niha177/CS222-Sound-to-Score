import WavUploader from "./components/wavupload.jsx";
import PdfDownload from "./components/pdfDownload.jsx"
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

 // const [file, setFile] = useState(null);


  //const [audioUrl, setAudioUrl] = useState(null);

  const USE_MOCK = true; //FOR TESTING PURPOSES

  const[data, setData] = useState(null)
  const[success, setSuccess] = useState(false)



  async function handleConvert(file) {

    if (USE_MOCK) {

  

      // Pretend the server takes 2 seconds.
      await new Promise((resolve) => setTimeout(resolve, 2000));

      setSuccess(true); //STATE
      setData("/Test_Files/TESTING.pdf")


      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch("http://localhost:5001/convert", {
      method: "POST",
      body: formData,
    });
    const result = await response.json();

    if (!response.ok) {
   
      throw new Error(result.error || "Conversion failed.");
      
    } else {
      setSuccess(true); //STATE
      setData("/Test_Files/TESTING.pdf") //TEMPORARY, PUT ACTUAL FILE IN LATER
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

      <WavUploader 
        onConvert={handleConvert} 


      />

     
       {success && <PdfDownload data={data}/>}

    </main>
  );
}
