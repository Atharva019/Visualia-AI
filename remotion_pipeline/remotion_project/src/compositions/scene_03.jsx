import SplitScene from "../templates/SplitScene";

const sceneProps = {
  "heading": "Multiple Linear Regression",
  "body": "In multiple linear regression, we have multiple input features and one output variable. The goal is to find the best-fitting plane that minimizes the difference between the predicted values and the actual values.",
  "points": [
    "The plane is defined by the equation y = m*x1 + m*x2 + ... + b*x_k (where k is the number of features)"
  ],
  "audioFile": "scene_03.mp3"
};

const MultiplesLinearRegressionScene = ({ audioFile }) => (
  <SplitScene {...sceneProps} audioFile={audioFile} />
);

export default MultiplesLinearRegressionScene;
