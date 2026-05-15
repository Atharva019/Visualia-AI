"""
Manim Code Agent - Generates Manim Animation Code

WHY THIS AGENT:
- Converts scene descriptions → executable Manim code
- Specialized for code generation (not just text)
- Must produce syntactically valid Python
- Must follow Manim best practices

WHAT IT DOES:
Input: SceneBreakdown (title, description, duration, concepts)
Output: Valid Python code that renders an animation

HOW IT WORKS:
1. Takes scene description
2. Uses LLM with code-specific prompts
3. Generates Manim Python code
4. Validates syntax
5. Returns ManimCodeOutput

KEY CHALLENGE:
LLMs are good at text, but code requires PERFECT syntax.
One missing comma → entire code fails!
"""

import logging
import ast
import time
import re
from typing import Optional, Tuple
from backend.services.llm import LLMService
from backend.agents.schemas import (
    SceneBreakdown,
    ManimCodeInput,
    ManimCodeOutput
)
from backend.content_validator import ContentQualityValidator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ManimCodeAgent:
    """
    Agent that generates Manim animation code from scene descriptions.
    
    USAGE:
        agent = ManimCodeAgent()
        scene = SceneBreakdown(
            title="Introduction",
            description="Show a circle transforming into a square",
            duration=30,
            key_concepts=["shapes", "transformation"]
        )
        code_output = agent.execute(scene, topic="Geometry Basics")
    """
    
    def __init__(self, llm_service: Optional[LLMService] = None, max_retries: int = 3, model_override: Optional[str] = None):
        """Initialize the Manim Code Agent."""
        self.llm = llm_service or LLMService()
        self.max_retries = max_retries
        self.model_override = model_override
        self.content_validator = ContentQualityValidator()
        logger.info(f"🎬 Manim Code Agent initialized (max_retries={max_retries})")
    
    def _build_system_prompt(self) -> str:
        """
        Build system prompt for code generation.
        
        WHY THIS IS CRITICAL:
        - LLMs need examples to generate good code
        - Must specify exact output format
        - Must emphasize syntax correctness
        """
        return """You are a Master Manim Animator specializing in premium, high-fidelity educational content.

Your objective: Generate visually stunning, geometrically-driven Manim code that makes complex concepts intuitive.

=== VISUAL EXCELLENCE PRINCIPLES ===
1. **Geometric First**: NEVER generate a scene that is just text. Every abstract concept must be represented by a geometric object (Circle, Square, Arrow, VGroup, etc.).
2. **Premium Palette**: Use professional color shades instead of basic primary colors.
   - Use `BLUE_C`, `TEAL_D`, `GOLD`, `MAROON`, `GREEN_D`, `PURPLE_C`.
   - Avoid plain `RED`, `BLUE`, `GREEN` unless for high-contrast highlighting.
3. **Studio Layout**:
   - Title: Top of screen (`.to_edge(UP, buff=0.5)`), usually centered.
   - Main Visual: Center of screen (`.move_to(ORIGIN)`).
   - Dynamic Captions: Bottom 1/4th of screen (`.to_edge(DOWN, buff=1.0)`).
4. **Cinematic Motion**: 
   - Avoid boring `FadeIn` for everything.
   - Use `ReplacementTransform` to morph between related concepts.
   - Use `Indicate()` or `SurroundingRectangle()` to draw attention to specific elements.
   - Use `Succession()` for multi-step logical flows.

=== CRITICAL TECHNICAL RESTRAINTS ===
- **Output PURE Python code only** (No markdown, no backticks, no explanations).
- **MATH/TEX**: The environment LACKS LaTeX. You MUST use `Text()` for all text and simplified `MathText()` (automatically repaired to Text) for formulas. NO `Tex()` or `MathTex()` with complex environments.
- **NO EXTERNAL ASSETS**: Never use `ImageMobject`, URLs, or file references. Everything must be built from Manim primitives.
- **VARIABLE DEFINITIONS**: Every variable MUST be defined before use. If you comment "# Define X", the next line MUST be "X = ...".
- **CONSISTENCY**: If you define an object in one animation step (e.g., `point = Dot()`), do not suddenly refer to it by a different name (e.g., `data_point`) later. Stick to your own variable names.

=== BAD VS GOOD EXAMPLE (VARIABLE DEFINITION) ===
❌ BAD (Undefined variable):
```python
# Define the highlight box
# (Empty space where definition was forgotten)
self.play(Create(highlight_box)) # Error: name 'highlight_box' is not defined
```

✅ GOOD:
```python
# Define the highlight box
highlight_box = SurroundingRectangle(main_text, color=BLUE_C)
self.play(Create(highlight_box))
```

=== SCENE FLOW & SYNCHRONIZATION ===
- Total Duration: The code MUST fill the target duration exactly.
- Pacing: If duration is 60s, spread animations across those 60s. Use `self.wait(X)` strategically.
- Transitions: Before moving to a new concept, use `self.play(FadeOut(*self.mobjects))` to clear the stage.

=== EXAMPLE OF PREMIUM STYLE ===
```python
# Create main object with premium color
core_concept = Circle(radius=2, color=TEAL_C, fill_opacity=0.3)
label = Text("Core Concept", font_size=24).next_to(core_concept, UP)

# Group and animate
visual_block = VGroup(core_concept, label).move_to(ORIGIN)
self.play(Create(core_concept), Write(label), run_time=2)
self.play(Indicate(core_concept, color=GOLD))
```
"""

    def _build_user_prompt(self, scene: SceneBreakdown, topic: str, narration: Optional[str] = None, exact_duration: Optional[float] = None, timed_snippets: Optional[list[dict]] = None) -> str:
        """
        Build user prompt with specific scene details.
        
        Args:
            scene: Scene breakdown from Planner
            topic: Overall topic for context
            narration: Optional narration script
            exact_duration: Optional precise duration
            timed_snippets: Optional list of {text, duration} for granular sync
        """
        duration = exact_duration if exact_duration else scene.duration

        prompt = f"""Generate Manim code for this educational scene:

Topic: {topic}
Scene Title: {scene.title}
Description: {scene.description}
Target Duration: {duration} seconds
Key Concepts: {', '.join(scene.key_concepts)}
"""

        if timed_snippets:
            prompt += "\nGRANULAR NARRATION CUES (SYNC THESE):\n"
            for i, snippet in enumerate(timed_snippets, 1):
                prompt += f"{i}. [{snippet['duration']:.2f}s] \"{snippet['text']}\"\n"
        elif narration:
            prompt += f"\nNARRATION (SYNC THIS): {narration}\n"

        prompt += f"""
CRITICAL REQUIREMENTS:
1. Create a Scene class named: {self._sanitize_class_name(scene.title)}
2. Animation should last EXACTLY {duration} seconds
3. DEMONSTRATE the concept visually - DO NOT just show text descriptions
4. Output PURE Python code (no markdown blocks!)
    - Add self.wait() calls to match narration pacing.
    - If granular cues are provided, ensure each visual transition corresponds to the snippet and its duration.
    - Total scene duration = target duration ({duration}s).
    - USE self.wait(X) to fill time between animations and match the provided snippet durations.

WHAT TO CREATE:
- For algorithms: Show step-by-step execution with visual elements (boxes, arrows, colors)
- For data structures: Show elements being added/removed with animations
- For concepts: Use visual metaphors and demonstrations

AVOID:
- Long paragraphs of text (>60 chars)
- Text-only explanations without visuals
- MathTex for regular text (use Text instead)
- Generic shapes without meaning

Generate the complete Manim code now:"""
        
        return prompt

    def _sanitize_class_name(self, title: str) -> str:
        """Convert title to valid Python class name."""
        cleaned = ''.join(c if c.isalnum() or c.isspace() else '' for c in title)
        class_name = ''.join(word.capitalize() for word in cleaned.split())
        if class_name and not class_name[0].isalpha():
            class_name = 'Scene' + class_name
        return class_name or 'GeneratedScene'

    def _validate_code(self, code: str) -> Tuple[bool, Optional[str]]:
        """Validate Python code syntax."""
        try:
            ast.parse(code)
            if 'from manim import' not in code and 'import manim' not in code:
                return False, "Missing manim import"
            if 'class' not in code or '(Scene)' not in code:
                return False, "Missing Scene class"
            if 'def construct(self)' not in code:
                return False, "Missing construct method"
            return True, None
        except Exception as e:
            return False, str(e)

    def _validate_text_content(self, code: str) -> Tuple[bool, Optional[str]]:
        """
        Validate text content for length and proper usage.
        
        Checks:
        - Text objects with >60 characters should be split
        - MathTex should only contain actual math
        - Text should be properly scaled
        - Variables are defined before use (AST-based)
        - No circular references in variable definitions
        """
        issues = []
        
        # 1. Text Length Check
        text_matches = re.findall(r'Text\(\s*["\'](.*?)["\']\s*\)', code)
        for content in text_matches:
            if len(content) > 60:
                issues.append(f"Text too long ({len(content)} chars): '{content[:30]}...' (Limit is 60)")
        
        # 2. MathTex Check
        math_matches = re.findall(r'MathTex\(\s*["\'](.*?)["\']\s*\)', code)
        for content in math_matches:
            # Simple heuristic: if it has many letters and no math symbols, it might be a mistake
            has_math = any(c in content for c in r'\+ - = ^ _ { } \frac \sum \int \alpha \beta \gamma \theta \pi \infty \times \cdot \cup \cap'.split())
            if not has_math and len(content) > 20:
                issues.append(f"MathTex used for non-math text: '{content[:30]}...' (Use Text() instead)")
        
        # 3. AST-based Undefined Variable Check
        # 3. AST-based Undefined Variable Check
        try:
            tree = ast.parse(code)
            
            class UndefinedVarVisitor(ast.NodeVisitor):
                def __init__(self):
                    # Common Manim constants and Python built-ins
                    self.defined = {
                        'self', 'ORIGIN', 'UP', 'DOWN', 'LEFT', 'RIGHT', 'IN', 'OUT',
                        'UL', 'UR', 'DL', 'DR', 'PI', 'pi', 'TAU', 'DEGREES',
                        'GOLD', 'SILVER', 'LIGHT_GRAY', 'DARK_GRAY', 'DARK_BLUE', 'TEAL', 'CYAN', 'MAROON',
                        'BLUE_A', 'BLUE_B', 'BLUE_C', 'BLUE_D', 'BLUE_E',
                        'GREEN_A', 'GREEN_B', 'GREEN_C', 'GREEN_D', 'GREEN_E',
                        'RED_A', 'RED_B', 'RED_C', 'RED_D', 'RED_E',
                        'ORANGE_A', 'ORANGE_B', 'ORANGE_C', 'ORANGE_D', 'ORANGE_E',
                        'PURPLE_A', 'PURPLE_B', 'PURPLE_C', 'PURPLE_D', 'PURPLE_E',
                        'TEAL_A', 'TEAL_B', 'TEAL_C', 'TEAL_D', 'TEAL_E',
                        'range', 'len', 'print', 'enumerate', 'zip', 'int', 'float', 'str', 'list', 'dict', 'set',
                        'min', 'max', 'sum', 'abs', 'round', 'True', 'False', 'None'
                    }
                    self.issues = []

                def visit_Assign(self, node):
                    # 1. Visit the value (RHS) FIRST to catch usage before defined
                    self.visit(node.value)
                    
                    # 2. Then record the definitions (LHS)
                    for target in node.targets:
                        self._record_definition(target)

                def visit_Name(self, node):
                    if isinstance(node.ctx, ast.Load):
                        # Hallucinated class names that start with Uppercase but are common mistakes
                        hallucinations = {
                            'MathText', 'TexText', 'LatexText', 'Image', 'RectangleBox',
                            'Formula', 'Equation',
                            'Color', # Used incorrectly quite often
                            'Ball', 'Balls', 'DataPoint', 'KnnBox', 'MlBox', 'ConceptBox',
                            'MainText', 'SubText', 'HighlightBox' # Common naming hallucinations
                        }
                        
                        # Skip if it's a known constant/built-in
                        if node.id in self.defined:
                            return
                        
                        # Skip if it's likely a valid Manim class (starts with Uppercase) 
                        # UNLESS it's a known common hallucination
                        is_likely_class = node.id and node.id[0].isupper()
                        if is_likely_class and node.id not in hallucinations:
                            return
                            
                        # If we reach here, it's either lowercase undefined OR a known hallucination
                        self.issues.append(f"Line {node.lineno}: Variable/Class '{node.id}' is used but not defined.")
                    self.generic_visit(node)

                def _record_definition(self, target):
                    if isinstance(target, ast.Name):
                        self.defined.add(target.id)
                    elif isinstance(target, (ast.Tuple, ast.List)):
                        for elt in target.elts:
                            self._record_definition(elt)
                    elif isinstance(target, ast.Attribute):
                        # Handle self.var assignments
                        if isinstance(target.value, ast.Name) and target.value.id == 'self':
                            pass

            visitor = UndefinedVarVisitor()
            visitor.visit(tree)
            issues.extend(visitor.issues)
            
        except Exception as e:
            # If AST parsing fails here, it should have been caught by _validate_code
            # but we return it as an issue just in case
            return False, f"AST Validation Error: {str(e)}"

        if not issues:
            return True, None
        
        return False, "Validation issues found:\n" + "\n".join([f"- {i}" for i in issues])

    def _attempt_code_repair(self, code: str, error: str) -> Optional[str]:
        """Attempt to repair common code issues."""
        repaired = code
        if "Missing manim import" in error:
            repaired = "from manim import *\n\n" + repaired
        
        if "name 'CYAN' is not defined" in error:
            repaired = repaired.replace("CYAN", "BLUE")
        if "name 'MAGENTA' is not defined" in error:
            repaired = repaired.replace("MAGENTA", "PURPLE")
        
        if "No such file or directory: 'latex'" in error or "latex" in error.lower() or error == "unconditional":
            # Robust replacement of Tex/MathTex with Text
            repaired = re.sub(r'Tex\(', 'Text(', repaired)
            repaired = re.sub(r'MathTex\(', 'Text(', repaired)
        
        if "UnboundLocalError" in error or error == "unconditional":
            # Remove lines like "BLUE = BLUE" or "BLUE, GREEN = BLUE, GREEN" which are hallucinated re-assignments
            # We must be careful not to remove valid object instantiation like "circle = Circle(color=BLUE)"
            lines = repaired.split('\n')
            new_lines = []
            for line in lines:
                if '=' in line:
                    # check if it looks like a color self-assignment
                    parts = line.split('=')
                    if len(parts) == 2:
                        left = parts[0].strip()
                        right = parts[1].strip()
                        # If left side only contains uppercase words/commas, and right side same, likely a hallucination
                        if re.match(r'^[A-Z_,\s]+$', left) and re.match(r'^[A-Z_,\s]+$', right) and left == right:
                            continue
                new_lines.append(line)
            repaired = '\n'.join(new_lines)
        
        if "TransformManyObjects" in error:
            # Replace with a simpler VGroup transform or just FadeIn/FadeOut
            repaired = repaired.replace("TransformManyObjects", "ReplacementTransform")

        # Simple regex repairs
        repaired = re.sub(r'ImageMobject\([^)]*\)', 'Circle()', repaired)
        repaired = re.sub(r'MathText\(', 'Text(', repaired)
        repaired = re.sub(r'MathTex\(', 'Text(', repaired)
        repaired = re.sub(r'Tex\(', 'Text(', repaired)
        repaired = re.sub(r'Shuffle\([^)]*\)', 'FadeIn()', repaired)
        
        if repaired != code:
            return repaired
        return None

    def execute_with_retry(
        self,
        scene: SceneBreakdown,
        topic: str,
        narration: Optional[str] = None,
        exact_duration: Optional[float] = None,
        timed_snippets: Optional[list[dict]] = None
    ) -> ManimCodeOutput:
        """Generate Manim code with retry mechanism."""
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"🎨 Attempt {attempt}/{self.max_retries}: {scene.title}")
                return self.execute(scene, topic, narration, exact_duration, timed_snippets)
            except Exception as e:
                last_error = e
                logger.warning(f"⚠️  Attempt {attempt} failed: {e}")
                time.sleep(attempt)
        
        raise Exception(f"Failed after {self.max_retries} attempts: {last_error}")

    def execute(
        self,
        scene: SceneBreakdown,
        topic: str,
        narration: Optional[str] = None,
        exact_duration: Optional[float] = None,
        timed_snippets: Optional[list[dict]] = None
    ) -> ManimCodeOutput:
        """Generate Manim code for a scene."""
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(scene, topic, narration, exact_duration, timed_snippets)
        
        model_to_use = self.model_override
        
        # Retry loop for undefined variable issues
        for attempt in range(self.max_retries):
            response = self.llm.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.3,
                model=model_to_use
            )
            
            # 1. Extraction from markdown blocks
            candidate_code = response.strip()
            if "```" in candidate_code:
                match = re.search(r'```(?:python)?\n(.*?)\n```', candidate_code, re.DOTALL)
                if match:
                    candidate_code = match.group(1).strip()
                else:
                    candidate_code = candidate_code.replace("```python", "").replace("```", "").strip()
            
            # 2. Initial Syntax check
            is_valid, error = self._validate_code(candidate_code)
            
            # 3. Handle syntax errors via extraction or repair
            if not is_valid:
                # Try to find the class block if validation failed due to surrounding text
                class_match = re.search(r'(class\s+\w+\(Scene\):.*)', candidate_code, re.DOTALL)
                if class_match:
                    recovered = "from manim import *\n\n" + class_match.group(1).strip()
                    v2, e2 = self._validate_code(recovered)
                    if v2:
                        candidate_code = recovered
                        is_valid = True
                        error = None
            
            # 4. Unconditional repairs for environmental issues (ImageMobject, LaTeX)
            repaired = self._attempt_code_repair(candidate_code, "unconditional")
            if repaired:
                candidate_code = repaired
                is_valid, error = self._validate_code(candidate_code)

            # 5. Semantic Validation (only if syntax is now okay)
            if is_valid:
                # Undefined variables, etc.
                text_valid, text_error = self._validate_text_content(candidate_code)
                
                # Quality validation
                quality_res = self.content_validator.validate(candidate_code, scene)
                if not quality_res.is_valid:
                    logger.warning(f"⚠️  Quality issues detected (Score: {quality_res.score:.2f}):")
                
                if text_valid:
                    # SUCCESS: Code is syntactically and semantically valid
                    logger.info(f"✅ Code generation successful on attempt {attempt + 1}/{self.max_retries}")
                    return ManimCodeOutput(
                        code=candidate_code,
                        scene_name=self._sanitize_class_name(scene.title),
                        dependencies=["manim"]
                    )
                else:
                    error_feedback = text_error
            else:
                error_feedback = f"Syntax Error: {error}"

            # If we reach here, validation failed. Log and retry if possible.
            logger.warning(f"⚠️  Attempt {attempt + 1}/{self.max_retries} failed validation: {error_feedback}")
            
            if attempt < self.max_retries - 1:
                logger.info(f"🔄 Retrying with enhanced prompt...")
                user_prompt = self._build_user_prompt(scene, topic, narration, exact_duration, timed_snippets)
                user_prompt += f"\n\n**CRITICAL ERROR IN PREVIOUS ATTEMPT:**\n{error_feedback}\n\n"
                user_prompt += "**YOU MUST FIX THIS BY:**\n"
                user_prompt += "1. DEFINING every variable (e.g., 'var = ...') before using it.\n"
                user_prompt += "2. Ensuring NO EMPTY LINES exist after a '#' comment and before the code.\n"
                user_prompt += "3. Checking that all animations like Create(), FadeIn(), and method calls like .to_edge() use valid, defined variables.\n"
        
        # After all retries, check if we have valid code
        if not is_valid:
            logger.error(f"❌ Final attempt failed syntax validation: {error}")
            # Try to return whatever we have as a last resort, or raise
            if not candidate_code:
                raise Exception(f"Invalid code after {self.max_retries} attempts: {error}")
        
        if not text_valid:
            logger.error(f"❌ Code has undefined variables after {self.max_retries} attempts: {text_error}")
            logger.error("⚠️  Proceeding anyway - rendering will likely fail!")
        
        class_name = self._sanitize_class_name(scene.title)
        return ManimCodeOutput(
            code=candidate_code,
            scene_name=class_name,
            dependencies=["manim"]
        )

if __name__ == "__main__":
    agent = ManimCodeAgent()
    scene = SceneBreakdown(title="Test", description="Test", duration=10, key_concepts=[])
    try:
        res = agent.execute(scene, "Task")
        print(f"Success: {res.scene_name}")
    except Exception as e:
        print(f"Error: {e}")
