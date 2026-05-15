import { useCurrentFrame, useVideoConfig, interpolate, Audio, staticFile } from "remotion";

/**
 * BulletScene — Staggered animated bullet points with heading
 *
 * Props:
 *   heading: string
 *   bullets: string[]  (max 6 recommended)
 *   audioFile: string
 *   accentColor: string
 */
const BulletScene = ({
  heading = "Key Points",
  bullets = [],
  audioFile = "",
  accentColor = "#1565C0",
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const fadeOut = interpolate(frame, [durationInFrames - 15, durationInFrames], [1, 0], { extrapolateLeft: "clamp" });
  const headingOpacity = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });
  const headingSlide   = interpolate(frame, [0, 20], [30, 0], { extrapolateRight: "clamp" });

  return (
    <div style={{ width: "100%", height: "100%", backgroundColor: "#f8f9fa", display: "flex", flexDirection: "column", justifyContent: "center", padding: "80px 160px", boxSizing: "border-box", fontFamily: "'Segoe UI', sans-serif", opacity: fadeOut }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}
      <h2 style={{ fontSize: 56, fontWeight: 700, color: "#1a1a2e", marginBottom: 60, opacity: headingOpacity, transform: `translateY(${headingSlide}px)` }}>
        {heading}
      </h2>
      {bullets.map((bullet, i) => {
        const startFrame = 15 + i * 12;
        const bOpacity = interpolate(frame, [startFrame, startFrame + 15], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const bSlide   = interpolate(frame, [startFrame, startFrame + 15], [20, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (
          <div key={i} style={{ display: "flex", alignItems: "flex-start", marginBottom: 28, opacity: bOpacity, transform: `translateY(${bSlide}px)` }}>
            <div style={{ width: 12, height: 12, borderRadius: "50%", backgroundColor: accentColor, marginTop: 12, marginRight: 24, flexShrink: 0 }} />
            <p style={{ fontSize: 36, color: "#333", margin: 0, lineHeight: 1.5 }}>{bullet}</p>
          </div>
        );
      })}
    </div>
  );
};

export default BulletScene;
