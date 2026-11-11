import { useEffect, useRef, useState } from "react";
import { usePDF } from "react-to-pdf";

export default function PdfDownload() {

    const[data, setData] = useState("/Test_Files/TESTING.pdf")
    //using temp pdf for now

   


    return(

        <div style={{ width: "100%", maxWidth: "900px" }}>

      <h1>Enjoy Your Music!</h1>


      <a
        href={data}
        download="sheet-music.pdf"
        style={{
          display: "inline-block",
          padding: "10px 16px",
          marginBottom: "16px",
          borderRadius: "8px",
          background: "#4f46e5",
          color: "#ffffff",
          textDecoration: "none",
        }}
      >
        Download Music PDF
      </a>

      <iframe
        src={data}
        title="Sheet music preview"
        style={{
          width: "100%",
          height: "80vh",
          border: "1px solid #e2e8f0",
          borderRadius: "8px",
        }}
      />

    </div>


    )

}



