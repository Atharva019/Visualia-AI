import { Composition, Series, registerRoot } from "remotion";
import LinearRegressionIntroScene from "./compositions/scene_01";
import SimpleLinearRegressionScene from "./compositions/scene_02";
import MultiplesLinearRegressionScene from "./compositions/scene_03";
import CalculatingCoefficientsScene from "./compositions/scene_04";
import InterpretingTheResultsScene from "./compositions/scene_05";
import CommonAssumptionsAndLimitationsScene from "./compositions/scene_06";

const MainVideo = () => (
  <Series>
      <Series.Sequence durationInFrames={540}>
        <LinearRegressionIntroScene audioFile="scene_01.mp3" />
      </Series.Sequence>
      <Series.Sequence durationInFrames={600}>
        <SimpleLinearRegressionScene audioFile="scene_02.mp3" />
      </Series.Sequence>
      <Series.Sequence durationInFrames={600}>
        <MultiplesLinearRegressionScene audioFile="scene_03.mp3" />
      </Series.Sequence>
      <Series.Sequence durationInFrames={660}>
        <CalculatingCoefficientsScene audioFile="scene_04.mp3" />
      </Series.Sequence>
      <Series.Sequence durationInFrames={600}>
        <InterpretingTheResultsScene audioFile="scene_05.mp3" />
      </Series.Sequence>
      <Series.Sequence durationInFrames={600}>
        <CommonAssumptionsAndLimitationsScene audioFile="scene_06.mp3" />
      </Series.Sequence>
  </Series>
);

export const RemotionRoot = () => (
  <Composition
    id="VisualiaVideo"
    component={MainVideo}
    durationInFrames={3600}
    fps={30}
    width={1920}
    height={1080}
  />
);

registerRoot(RemotionRoot);
