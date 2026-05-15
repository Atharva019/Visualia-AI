import SplitScene from "../templates/SplitScene";

const sceneProps = {
  "heading": "Interpreting the Results",
  "body": "The slope represents the change in the output variable for a one-unit change in the input feature, while the intercept represents the value of the output variable when the input feature is zero.",
  "points": [
    "The slope indicates the change in output for a one-unit change in input.\nThe intercept is the output value when the input is zero.",
    "We can use coefficients to make predictions and evaluate model performance."
  ],
  "svgContent": "<rect width='400' height='300' fill='#f8f9fa' stroke='#1a1a2e' strokeWidth='2'/><line x1='100' y1='100' x2='300' y2='200' stroke='#1565C0' strokeWidth='2'/><!-- Scatter points representation --><circle cx='100' cy='100' r='5' fill='#00897B'/><circle cx='200' cy='150' r='5' fill='#00897B'/><circle cx='300' cy='200' r='5' fill='#00897B'/>",
  "svgViewBox": "0 0 400 400",
  "audioFile": "scene_05.mp3"
};

const InterpretingTheResultsScene = ({ audioFile }) => (
  <SplitScene {...sceneProps} audioFile={audioFile} />
);

export default InterpretingTheResultsScene;
