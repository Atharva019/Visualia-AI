import SplitScene from "../templates/SplitScene";

const sceneProps = {
  "heading": "Simple Linear Regression",
  "body": "In simple linear regression, we have one input feature and one output variable. The goal is to find the best-fitting line that minimizes the difference between the predicted values and the actual values. This line is called the regression line, and it's defined by the equation y = mx + b, where m is the slope and b is the intercept.",
  "points": [
    "The relationship is modeled by the equation y = mx + b."
  ],
  "svgContent": "<circle cx='100' cy='200' r='100' fill='#1565C0' opacity='0.2'/>",
  "svgViewBox": "0 0 400 400",
  "audioFile": "scene_02.mp3"
};

const SimpleLinearRegressionScene = ({ audioFile }) => (
  <SplitScene {...sceneProps} audioFile={audioFile} />
);

export default SimpleLinearRegressionScene;
