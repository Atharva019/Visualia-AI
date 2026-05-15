import React from 'react';
import {
  useCurrentFrame,
  useVideoConfig,
  interpolate,
  spring,
  Audio,
  Img,
} from 'remotion';

/**
 * ExampleScene — Base reusable template for Remotion scenes
 *
 * Demonstrates the patterns that the code_gen_agent should produce:
 * - useCurrentFrame() / useVideoConfig() hooks
 * - interpolate() for smooth transitions
 * - spring() for physics-based animations
 * - Inline styles only (no CSS files)
 * - KaTeX HTML via dangerouslySetInnerHTML
 * - Inline SVG for graphs
 * - Graceful fade-out in last 15 frames
 *
 * Color palette (3Blue1Brown-inspired, light):
 * - Background: #f8f9fa (light gray)
 * - Primary accent: #1565C0 (deep blue)
 * - Secondary accent: #00897B (teal)
 * - Text: #212121 (near-black)
 */

const ExampleScene = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();

  // ── Fade-out in last 15 frames ──
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 15, durationInFrames],
    [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  // ── Title entrance animation ──
  const titleSlide = spring({
    frame,
    fps,
    config: { damping: 12, stiffness: 100 },
  });

  const titleY = interpolate(titleSlide, [0, 1], [-80, 0]);

  // ── Content fade-in ──
  const contentOpacity = interpolate(
    frame,
    [30, 60],
    [0, 1],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  // ── Example KaTeX formula ──
  const katexHtml = `<span style="font-size: 36px; color: #1565C0;">
    E = mc<sup>2</sup>
  </span>`;

  return (
    <div
      style={{
        opacity: fadeOut,
        width: '100%',
        height: '100%',
        backgroundColor: '#f8f9fa',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        fontFamily: "'Inter', 'Segoe UI', sans-serif",
        padding: 80,
      }}
    >
      {/* Title */}
      <h1
        style={{
          fontSize: 56,
          fontWeight: 700,
          color: '#212121',
          marginBottom: 40,
          transform: `translateY(${titleY}px)`,
        }}
      >
        Example Scene Template
      </h1>

      {/* Content with fade-in */}
      <div style={{ opacity: contentOpacity, textAlign: 'center' }}>

        {/* KaTeX math via dangerouslySetInnerHTML */}
        <div
          dangerouslySetInnerHTML={{ __html: katexHtml }}
          style={{ marginBottom: 40 }}
        />

        {/* Inline SVG graph example */}
        <svg width={400} height={200} style={{ marginTop: 20 }}>
          <rect x={0} y={0} width={400} height={200} fill="#ffffff" rx={8} />
          <line x1={40} y1={160} x2={380} y2={160} stroke="#ccc" strokeWidth={1} />
          <line x1={40} y1={20} x2={40} y2={160} stroke="#ccc" strokeWidth={1} />

          {/* Animated data points */}
          {[0, 1, 2, 3, 4].map((i) => {
            const pointProgress = interpolate(
              frame,
              [45 + i * 10, 55 + i * 10],
              [0, 1],
              { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
            );
            const y = interpolate(pointProgress, [0, 1], [160, 40 + i * 20]);
            return (
              <circle
                key={i}
                cx={80 + i * 70}
                cy={y}
                r={6}
                fill="#1565C0"
                opacity={pointProgress}
              />
            );
          })}
        </svg>

        <p
          style={{
            fontSize: 20,
            color: '#757575',
            marginTop: 30,
            maxWidth: 600,
          }}
        >
          This template shows the patterns for animations, math, and graphs.
        </p>
      </div>
    </div>
  );
};

export default ExampleScene;
