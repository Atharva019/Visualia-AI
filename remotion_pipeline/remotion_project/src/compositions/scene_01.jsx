import TitleScene from "../templates/TitleScene";

const sceneProps = {
  "title": "Introduction to Linear Regression",
  "subtitle": "Predicting continuous outcomes using supervised learning",
  "audioFile": "scene_01.mp3"
};

const LinearRegressionIntroScene = ({ audioFile }) => (
  <TitleScene {...sceneProps} audioFile={audioFile} />
);

export default LinearRegressionIntroScene;
