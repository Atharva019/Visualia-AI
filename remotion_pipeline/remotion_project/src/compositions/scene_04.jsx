import MathScene from "../templates/MathScene";

const sceneProps = {
  "heading": "Calculating Regression Coefficients",
  "formulaHtml": "m = \\frac{\\sum (x_i - \\bar{x})(y_i - \\bar{y})}{\\sum (x_i - \\bar{x})^2} \\text{ and } b = \\bar{y} - mx",
  "explanation": "The ordinary least squares (OLS) method is used to minimize the sum of the squared differences between predicted and actual values to find the coefficients.",
  "steps": [
    "m = Σ((xi - x̄)(yi - ȳ)) / Σ(xi - x̄)^2",
    "b = ȳ - mx"
  ],
  "audioFile": "scene_04.mp3"
};

const CalculatingCoefficientsScene = ({ audioFile }) => (
  <MathScene {...sceneProps} audioFile={audioFile} />
);

export default CalculatingCoefficientsScene;
