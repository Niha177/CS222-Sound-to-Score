// Shown when the backend couldn't make a PDF (usually because MuseScore isn't
// installed on the server) and sent the MusicXML file instead.
export default function MusicXmlDownload({ data, fileName }) {

  return (

    <div
      style={{
        marginTop: "24px",
        padding: "16px",
        width: "100%",
        maxWidth: "520px",
        boxSizing: "border-box",
        borderRadius: "12px",
        background: "#fffbeb",
        color: "#78350f",
      }}
    >

      <p style={{ margin: "0 0 6px", fontWeight: 600 }}>
        Your sheet music is ready, but a PDF preview isn't available.
      </p>

      <p style={{ margin: "0 0 12px", fontSize: "0.9rem" }}>
        The server couldn't create a PDF (MuseScore may not be installed).
        Download the MusicXML file and open it in MuseScore, Finale, Sibelius
        or another notation app to view, play or print it.
      </p>

      <a
        href={data}
        download={fileName}
        style={{
          display: "inline-block",
          padding: "10px 16px",
          borderRadius: "8px",
          background: "#b45309",
          color: "#ffffff",
          fontWeight: 600,
          textDecoration: "none",
        }}
      >
        Download sheet music (.musicxml)
      </a>

    </div>

  )

}
