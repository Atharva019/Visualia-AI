import { useCurrentFrame, useVideoConfig, interpolate, Audio, staticFile } from "remotion";

/**
 * TitleScene — Animated title card with subtitle
 *
 * Props:
 *   title: string
 *   subtitle: string
 *   audioFile: string (filename e.g. "scene_01.mp3")
 *   bgColor: string (default "#f8f9fa")
 *   accentColor: string (default "#1565C0")
 */
const TitleScene = ({
  title = "Title",
  subtitle = "",
  audioFile = "",
  bgColor = "#f8f9fa",
  accentColor = "#1565C0",
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const fadeIn   = interpolate(frame, [0, 30], [0, 1], { extrapolateRight: "clamp" });
  const slideUp  = interpolate(frame, [0, 30], [40, 0], { extrapolateRight: "clamp" });
  const subFadeIn = interpolate(frame, [20, 50], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut  = interpolate(frame, [durationInFrames - 15, durationInFrames], [1, 0], { extrapolateLeft: "clamp" });
  const opacity  = Math.min(fadeIn, fadeOut);

  return (
    <div style={{ width: "100%", height: "100%", backgroundColor: bgColor, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", fontFamily: "'Georgia', serif", opacity }}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}
      <div style={{ width: 80, height: 5, backgroundColor: accentColor, marginBottom: 40, borderRadius: 3 }} />
      <h1 style={{ fontSize: 72, fontWeight: 700, color: "#1a1a2e", textAlign: "center", maxWidth: 1400, lineHeight: 1.2, margin: 0, transform: `translateY(${slideUp}px)`, opacity: fadeIn }}>
        {title}
      </h1>
      {subtitle ? (
        <p style={{ fontSize: 36, color: "#555", marginTop: 32, textAlign: "center", maxWidth: 1100, opacity: subFadeIn, fontStyle: "italic" }}>
          {subtitle}
        </p>
      ) : null}
      <div style={{ width: 80, height: 5, backgroundColor: accentColor, marginTop: 40, borderRadius: 3 }} />
    </div>
  );
};

export default TitleScene;
