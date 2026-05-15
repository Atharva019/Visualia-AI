import { useCurrentFrame, useVideoConfig, interpolate, Audio, staticFile } from "remotion";

/**
 * CodeScene — Displays a code block with heading and explanation
 *
 * Props:
 *   heading: string
 *   language: string   (e.g. "python", "javascript" — display only, no highlighting lib)
 *   code: string       (raw code string, use \n for newlines)
 *   explanation: string
 *   highlightLines: number[]  (1-indexed line numbers to highlight)
 *   audioFile: string
 *   accentColor: string
 */
const CodeScene = ({
  heading = "Code Example",
  language = "python",
  code = "",
  explanation = "",
  highlightLines = [],
  audioFile = "",
  accentColor = "#1565C0",
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const fadeOut      = interpolate(frame, [durationInFrames - 15, durationInFrames], [1, 0], { extrapolateLeft: "clamp" });
  const headingOpacity = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });
  const codeOpacity    = interpolate(frame, [15, 40], [0, 1], { extrapolateRight: "clamp" });
  const explainOpacity = interpolate(frame, [45, 65], [0, 1], { extrapolateRight: "clamp" });

  const lines = (code || "").split("\n");

  return (
    <div style={{ width: "100%", height: "100%", backgroundColor: "#f8f9fa", display: "flex", flexDirection: "column", justifyContent: "center", padding: "60px 120px", boxSizing: "border-box", fontFamily: "'Segoe UI', sans-serif", opacity: fadeOut }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}
      <h2 style={{ fontSize: 48, fontWeight: 700, color: "#1a1a2e", marginBottom: 12, opacity: headingOpacity }}>
        {heading}
      </h2>
      <span style={{ fontSize: 22, color: accentColor, marginBottom: 28, opacity: headingOpacity, fontWeight: 600 }}>
        {language.toUpperCase()}
      </span>
      <div style={{ backgroundColor: "#1e1e2e", borderRadius: 12, padding: "32px 40px", opacity: codeOpacity, overflowY: "hidden", maxHeight: 640 }}>
        {lines.map((line, i) => {
          const isHighlighted = highlightLines.includes(i + 1);
          return (
            <div key={i} style={{ display: "flex", backgroundColor: isHighlighted ? "rgba(21,101,192,0.3)" : "transparent", borderRadius: 4, padding: "2px 8px" }}>
              <span style={{ color: "#555", fontSize: 22, fontFamily: "monospace", marginRight: 24, minWidth: 32, textAlign: "right", userSelect: "none" }}>{i + 1}</span>
              <span style={{ color: "#cdd6f4", fontSize: 24, fontFamily: "'Courier New', monospace", whiteSpace: "pre" }}>{line}</span>
            </div>
          );
        })}
      </div>
      {explanation ? (
        <p style={{ fontSize: 30, color: "#444", marginTop: 32, lineHeight: 1.6, opacity: explainOpacity }}>{explanation}</p>
      ) : null}
    </div>
  );
};

export default CodeScene;
