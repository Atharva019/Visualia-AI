import { useCurrentFrame, useVideoConfig, interpolate, Audio, staticFile } from "remotion";

/**
 * SplitScene — Split layout: left text panel, right visual/diagram
 *
 * Props:
 *   heading: string
 *   body: string
 *   points: string[]        (optional bullet points on left)
 *   svgContent: string      (raw SVG inner content — paths, rects, text, etc.)
 *   svgViewBox: string      (default "0 0 400 400")
 *   audioFile: string
 *   accentColor: string
 */
const SplitScene = ({
  heading = "Concept",
  body = "",
  points = [],
  svgContent = "",
  svgViewBox = "0 0 400 400",
  audioFile = "",
  accentColor = "#1565C0",
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const fadeOut      = interpolate(frame, [durationInFrames - 15, durationInFrames], [1, 0], { extrapolateLeft: "clamp" });
  const leftOpacity  = interpolate(frame, [0, 25], [0, 1], { extrapolateRight: "clamp" });
  const leftSlide    = interpolate(frame, [0, 25], [-40, 0], { extrapolateRight: "clamp" });
  const rightOpacity = interpolate(frame, [20, 45], [0, 1], { extrapolateRight: "clamp" });
  const rightSlide   = interpolate(frame, [20, 45], [40, 0], { extrapolateRight: "clamp" });

  return (
    <div style={{ width: "100%", height: "100%", backgroundColor: "#ffffff", display: "flex", flexDirection: "row", fontFamily: "'Segoe UI', sans-serif", opacity: fadeOut }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}

      {/* Left panel */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", padding: "60px 80px", opacity: leftOpacity, transform: `translateX(${leftSlide}px)`, borderRight: "2px solid #e8ecf0" }}>
        <div style={{ width: 60, height: 5, backgroundColor: accentColor, marginBottom: 32, borderRadius: 3 }} />
        <h2 style={{ fontSize: 48, fontWeight: 700, color: "#1a1a2e", marginBottom: 28, lineHeight: 1.2 }}>{heading}</h2>
        {body ? <p style={{ fontSize: 28, color: "#444", lineHeight: 1.7, marginBottom: 24 }}>{body}</p> : null}
        {points.map((pt, i) => {
          const pOpacity = interpolate(frame, [20 + i * 10, 35 + i * 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <div key={i} style={{ display: "flex", alignItems: "flex-start", marginBottom: 16, opacity: pOpacity }}>
              <div style={{ width: 10, height: 10, borderRadius: "50%", backgroundColor: accentColor, marginTop: 10, marginRight: 20, flexShrink: 0 }} />
              <p style={{ fontSize: 26, color: "#555", margin: 0, lineHeight: 1.5 }}>{pt}</p>
            </div>
          );
        })}
      </div>

      {/* Right panel — SVG diagram */}
      <div style={{ flex: 1, display: "flex", justifyContent: "center", alignItems: "center", padding: 60, opacity: rightOpacity, transform: `translateX(${rightSlide}px)` }}>
        <svg viewBox={svgViewBox} style={{ width: "100%", maxWidth: 700, maxHeight: 600 }}
          dangerouslySetInnerHTML={{ __html: svgContent || `<circle cx="200" cy="200" r="150" fill="${accentColor}" opacity="0.15" stroke="${accentColor}" strokeWidth="3"/>` }} />
      </div>
    </div>
  );
};

export default SplitScene;
