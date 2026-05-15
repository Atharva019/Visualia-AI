import React from 'react';
import { Composition, Series } from 'remotion';

/**
 * Root.jsx — Remotion root composition
 *
 * Dynamically composes all generated scene components into a single
 * video using <Series> with correct frame durations from the scene plan.
 *
 * Props:
 *   - title: Video title
 *   - scenes: Array of { component_name, duration_frames, audio_file }
 */

// Dynamic scene import helper
// In production, scene components are auto-generated into compositions/
const ScenePlaceholder = ({ title, durationInFrames }) => {
  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        width: '100%',
        height: '100%',
        backgroundColor: '#f8f9fa',
        fontFamily: "'Inter', 'Segoe UI', sans-serif",
        color: '#1565C0',
        fontSize: 48,
        fontWeight: 600,
      }}
    >
      {title || 'Scene'}
    </div>
  );
};

export const MainComposition = ({ title, scenes }) => {
  // Default scenes if none provided (for preview/development)
  const sceneList = scenes || [
    {
      component_name: 'IntroScene',
      duration_frames: 150,
      audio_file: '',
    },
  ];

  return (
    <Series>
      {sceneList.map((scene, index) => (
        <Series.Sequence
          key={`scene-${index}`}
          durationInFrames={scene.duration_frames || 150}
        >
          <ScenePlaceholder
            title={scene.component_name}
            durationInFrames={scene.duration_frames || 150}
          />
        </Series.Sequence>
      ))}
    </Series>
  );
};

export const RemotionRoot = () => {
  return (
    <>
      <Composition
        id="MainComposition"
        component={MainComposition}
        durationInFrames={9000}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{
          title: 'Educational Video',
          scenes: [
            {
              component_name: 'Introduction',
              duration_frames: 150,
              audio_file: '',
            },
            {
              component_name: 'Main Content',
              duration_frames: 300,
              audio_file: '',
            },
            {
              component_name: 'Conclusion',
              duration_frames: 150,
              audio_file: '',
            },
          ],
        }}
      />
    </>
  );
};

export default RemotionRoot;
