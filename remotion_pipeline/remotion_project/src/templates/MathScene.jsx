import { useCurrentFrame, useVideoConfig, interpolate, Audio, staticFile } from "remotion";

/**
 * MathScene — Reveals a math formula with explanation text
 *
 * Props:
 *   heading: string
 *   formulaHtml: string  (KaTeX-rendered HTML string)
 *   explanation: string
 *   steps: string[]      (optional step-by-step breakdown)
 *   audioFile: string
 *   accentColor: string
 */
const MathScene = ({
  heading = "Formula",
  formulaHtml = "",
  explanation = "",
  steps = [],
  audioFile = "",
  accentColor = "#1565C0",
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const fadeOut      = interpolate(frame, [durationInFrames - 15, durationInFrames], [1, 0], { extrapolateLeft: "clamp" });
  const headingOpacity = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });
  const formulaScale   = interpolate(frame, [10, 35], [0.85, 1], { extrapolateRight: "clamp" });
  const formulaOpacity = interpolate(frame, [10, 35], [0, 1], { extrapolateRight: "clamp" });
  const explainOpacity = interpolate(frame, [40, 60], [0, 1], { extrapolateRight: "clamp" });

  return (
    <div style={{ width: "100%", height: "100%", backgroundColor: "#ffffff", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", padding: "60px 160px", boxSizing: "border-box", fontFamily: "'Segoe UI', sans-serif", opacity: fadeOut }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}
      <h2 style={{ fontSize: 48, fontWeight: 700, color: "#1a1a2e", marginBottom: 48, opacity: headingOpacity, alignSelf: "flex-start" }}>
        {heading}
      </h2>
      <div style={{ backgroundColor: "#f0f4ff", borderRadius: 16, padding: "40px 80px", marginBottom: 48, opacity: formulaOpacity, transform: `scale(${formulaScale})`, borderLeft: `6px solid ${accentColor}`, width: "100%", boxSizing: "border-box" }}>
        <div style={{ fontSize: 48, textAlign: "center", color: "#1a1a2e" }}
          dangerouslySetInnerHTML={{ __html: formulaHtml || heading }} />
      </div>
      {explanation ? (
        <p style={{ fontSize: 32, color: "#444", textAlign: "center", maxWidth: 1200, lineHeight: 1.6, opacity: explainOpacity }}>
          {explanation}
        </p>
      ) : null}
      {steps.map((step, i) => {
        const startFrame = 55 + i * 15;
        const sOpacity = interpolate(frame, [startFrame, startFrame + 15], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", marginTop: 20, opacity: sOpacity, alignSelf: "flex-start" }}>
            <div style={{ width: 32, height: 32, borderRadius: "50%", backgroundColor: accentColor, color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 18, fontWeight: 700, marginRight: 20, flexShrink: 0 }}>{i + 1}</div>
            <p style={{ fontSize: 28, color: "#333", margin: 0 }}>{step}</p>
          </div>
        );
      })}
    </div>
  );
};

export default MathScene;
