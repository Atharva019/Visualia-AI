import BulletScene from "../templates/BulletScene";

const sceneProps = {
  "heading": "Common Assumptions and Limitations",
  "bullets": [
    "Linear regression assumes a linear relationship between the input features and the output variable.",
    "The relationship may be non-linear (a key limitation).",
    "Assumes residuals are normally distributed and variance is constant (homoscedasticity).",
    "If assumptions are violated, the model's performance may be poor."
  ],
  "audioFile": "scene_06.mp3"
};

const CommonAssumptionsAndLimitationsScene = ({ audioFile }) => (
  <BulletScene {...sceneProps} audioFile={audioFile} />
);

export default CommonAssumptionsAndLimitationsScene;
