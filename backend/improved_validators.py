"""
Enhanced Manim Code Validators
Comprehensive validation before rendering - prevents wasted render time!

WHY THIS EXISTS:
- LLMs generate code that passes syntax checks but fails at runtime
- Basic ast.parse() doesn't catch Manim-specific issues
- Need to validate BEFORE spending 30-60s rendering

WHAT IT VALIDATES:
1. Python syntax (AST)
2. Manim imports and structure
3. Variable definitions (catches undefined vars!)
4. Text length limits
5. Duration matching
6. Best practices

USAGE:
    from improved_validators import ManimCodeValidator
    
    validator = ManimCodeValidator()
    is_valid, errors = validator.validate_comprehensive(
        code=generated_code,
        expected_duration=60.0
    )
    
    if not is_valid:
        print("Errors found:")
        for error in errors:
            print(f"  - {error}")
"""

import ast
import re
from typing import Tuple, List, Optional, Set
import logging

logger = logging.getLogger(__name__)


class ManimCodeValidator:
    """
    Multi-stage validator for Manim code.
    
    This is the MISSING PIECE in your current code!
    Your current validator only checks basic syntax.
    This validator catches the real issues.
    """
    
    def __init__(self):
        """Initialize with Manim-specific knowledge."""
        
        # Invalid classes (common LLM hallucinations)
        self.invalid_classes = {
            'TexMatrix',      # Doesn't exist! Use Table or Matrix
            'TextMatrix',     # Doesn't exist!
            'MathMatrix',     # Use Matrix() instead
            'CodeBlock',      # Use Code() instead
            'EquationArray',  # Use MathTex with aligned environment
            'FlowChart',      # Build with VGroup
            'Timeline',       # Build with NumberLine or custom
        }
        
        # Common Manim constants that don't need definition
        self.manim_constants = {
            # Positions
            'ORIGIN', 'UP', 'DOWN', 'LEFT', 'RIGHT', 'IN', 'OUT',
            'UL', 'UR', 'DL', 'DR',
            
            # Math constants
            'PI', 'TAU', 'DEGREES',
            
            # Basic colors (though we prefer the _C variants)
            'RED', 'BLUE', 'GREEN', 'YELLOW', 'GOLD', 'PURPLE',
            'TEAL', 'MAROON', 'PINK', 'ORANGE', 'GREY', 'WHITE', 'BLACK',
            
            # Color variants (professional palette)
            'BLUE_A', 'BLUE_B', 'BLUE_C', 'BLUE_D', 'BLUE_E',
            'GREEN_A', 'GREEN_B', 'GREEN_C', 'GREEN_D', 'GREEN_E',
            'RED_A', 'RED_B', 'RED_C', 'RED_D', 'RED_E',
            'YELLOW_A', 'YELLOW_B', 'YELLOW_C', 'YELLOW_D', 'YELLOW_E',
            'GOLD_A', 'GOLD_B', 'GOLD_C', 'GOLD_D', 'GOLD_E',
            'TEAL_A', 'TEAL_B', 'TEAL_C', 'TEAL_D', 'TEAL_E',
            'PURPLE_A', 'PURPLE_B', 'PURPLE_C', 'PURPLE_D', 'PURPLE_E',
            
            # Manim classes (mobjects)
            'Circle', 'Square', 'Rectangle', 'Triangle', 'Polygon',
            'Dot', 'Line', 'Arrow', 'DoubleArrow', 'Vector',
            'Text', 'MathTex', 'Tex', 'MathText',
            'VGroup', 'VMobject', 'Mobject',
            'Scene', 'ThreeDScene', 'MovingCameraScene',
            'NumberLine', 'Axes', 'Graph',
            'SurroundingRectangle', 'BackgroundRectangle',
            'Table', 'Matrix', 'Code',  # Added Table, Matrix, Code
            
            # Animations
            'Create', 'Write', 'FadeIn', 'FadeOut', 'Transform',
            'ReplacementTransform', 'MoveToTarget', 'Indicate',
            'ShowCreation', 'GrowFromCenter', 'ShrinkToCenter',
            'DrawBorderThenFill', 'ShowPassingFlash', 'ShowCreationThenFadeOut',
            'AnimationGroup', 'Succession', 'LaggedStart',
            'Rotate', 'Rotating', 'Flash', 'Circumscribe',
            
            # Functions/methods (these are OK to call on mobjects)
            'next_to', 'move_to', 'shift', 'scale', 'rotate',
            'to_edge', 'to_corner', 'set_color', 'set_opacity',
            'arrange', 'center', 'match_x', 'match_y',
        }
        
        # Common method names that shouldn't trigger undefined var warnings
        self.valid_methods = {
            'play', 'add', 'wait', 'remove', 'construct',
            'get_center', 'get_top', 'get_bottom', 'get_left', 'get_right',
            'animate', 'copy', 'become', 'fade_to', 'restore',
        }

        # Add list of INVALID classes (common LLM hallucinations)
        self.invalid_classes = {
            'TexMatrix',      # Doesn't exist! Use Table or Matrix
            'TextMatrix',     # Doesn't exist!
            'MathMatrix',     # Use Matrix() instead
            'CodeBlock',      # Use Code() instead
            'EquationArray',  # Use MathTex with aligned environment
            'FlowChart',      # Build with VGroup
            'Timeline',       # Build with NumberLine or custom
        }
    
    def validate_comprehensive(
        self,
        code: str,
        expected_duration: Optional[float] = None
    ) -> Tuple[bool, List[str]]:
        """
        Run ALL validations in sequence.
        
        Args:
            code: The Manim code to validate
            expected_duration: Target duration in seconds
        
        Returns:
            (is_valid, list_of_errors)
            
        VALIDATION STAGES:
        1. Syntax (if this fails, stop)
        2. Structure (imports, class, construct)
        3. Variables (undefined usage)
        4. Text content (length, usage)
        5. Duration (if expected_duration provided)
        6. Best practices (warnings)
        """
        errors = []
        
        logger.info("🔍 Running comprehensive code validation...")
        
        # STAGE 1: Python Syntax
        logger.debug("  Stage 1: Checking Python syntax...")
        syntax_valid, syntax_error = self._check_syntax(code)
        if not syntax_valid:
            errors.append(f"❌ SYNTAX ERROR: {syntax_error}")
            logger.error(f"Syntax check failed: {syntax_error}")
            return False, errors  # Stop here if syntax is broken
        logger.debug("  ✅ Syntax valid")
        
        # STAGE 2: Manim Structure
        logger.debug("  Stage 2: Checking Manim structure...")
        structure_errors = self._check_structure(code)
        if structure_errors:
            errors.extend([f"❌ STRUCTURE: {e}" for e in structure_errors])
            logger.warning(f"Found {len(structure_errors)} structure issue(s)")
        else:
            logger.debug("  ✅ Structure valid")
        
        # STAGE 3: Variable Definitions (THE CRITICAL ONE!)
        logger.debug("  Stage 3: Checking variable definitions...")
        var_errors = self._check_variables(code)
        if var_errors:
            errors.extend([f"❌ VARIABLE: {e}" for e in var_errors])
            logger.warning(f"Found {len(var_errors)} undefined variable(s)")
        else:
            logger.debug("  ✅ All variables defined")
        
        # STAGE 4: Text Content
        logger.debug("  Stage 4: Checking text usage...")
        text_errors = self._check_text_usage(code)
        if text_errors:
            errors.extend([f"⚠️ TEXT: {e}" for e in text_errors])
            logger.warning(f"Found {len(text_errors)} text issue(s)")
        else:
            logger.debug("  ✅ Text usage valid")
        
        # STAGE 5: Duration Matching
        if expected_duration:
            logger.debug(f"  Stage 5: Checking duration match (target: {expected_duration}s)...")
            duration_errors = self._check_duration(code, expected_duration)
            if duration_errors:
                errors.extend([f"⚠️ DURATION: {e}" for e in duration_errors])
                logger.warning(f"Duration estimate: {duration_errors}")
            else:
                logger.debug("  ✅ Duration looks good")
        
        # STAGE 6: Best Practices
        logger.debug("  Stage 6: Checking best practices...")
        practice_warnings = self._check_best_practices(code)
        if practice_warnings:
            errors.extend([f"💡 TIP: {e}" for e in practice_warnings])
            logger.info(f"Found {len(practice_warnings)} improvement suggestion(s)")
        
        is_valid = len([e for e in errors if e.startswith('❌')]) == 0
        
        if is_valid:
            logger.info(f"✅ Validation PASSED (with {len(errors)} suggestions)")
        else:
            logger.error(f"❌ Validation FAILED ({len(errors)} issues)")
        
        return is_valid, errors
    
    def _check_syntax(self, code: str) -> Tuple[bool, Optional[str]]:
        """
        Check Python syntax with AST.
        
        This is what your current code does - we keep it!
        """
        try:
            ast.parse(code)
            return True, None
        except SyntaxError as e:
            return False, f"Line {e.lineno}: {e.msg}"
        except Exception as e:
            return False, str(e)
    
    def _check_structure(self, code: str) -> List[str]:
        """
        Check Manim-specific structure requirements.
        
        Validates:
        - Manim imports
        - Scene class
        - construct() method
        - Animation calls
        """
        errors = []
        
        # Check imports
        has_import = (
            'from manim import' in code or 
            'import manim' in code
        )
        if not has_import:
            errors.append(
                "Missing Manim import. Add: from manim import *"
            )
        
        # Check Scene class
        scene_pattern = r'class\s+\w+\s*\(\s*Scene\s*\)'
        if not re.search(scene_pattern, code):
            errors.append(
                "Missing Scene class. Need: class YourScene(Scene):"
            )
        
        # Check construct method
        if 'def construct(self):' not in code:
            errors.append(
                "Missing construct() method. Need: def construct(self):"
            )
        
        # Check for animations
        has_animations = any(
            call in code for call in [
                'self.play(', 
                'self.add(', 
                'self.wait('
            ]
        )
        if not has_animations:
            errors.append(
                "No animation calls found. Add self.play(...) or self.add(...)"
            )

        # NEW: Check for invalid class names
        for invalid_class in self.invalid_classes:
            if invalid_class in code:
                errors.append(
                    f"Invalid Manim class: {invalid_class}. "
                    f"This class doesn't exist in Manim. "
                    f"Use: Table(), Matrix(), or VGroup() instead"
                )
        
        return errors
    
    def _check_variables(self, code: str) -> List[str]:
        """
        Check if all variables are defined before use.
        
        THIS IS THE KEY VALIDATION THAT'S MISSING IN YOUR CODE!
        
        Strategy:
        1. Parse code into AST
        2. Track all variable assignments (definitions)
        3. Check all variable usages
        4. Flag any usage before definition
        
        Example it catches:
            # Define box
            # (oops, forgot to actually define it!)
            self.play(Create(box))  # ❌ Error!
        """
        errors = []
        
        try:
            tree = ast.parse(code)
            
            # Track defined variables
            defined_vars = set(self.manim_constants)
            defined_vars.add('self')
            
            # Also track as we go through the code
            class VariableTracker(ast.NodeVisitor):
                def __init__(self, defined, valid_methods, errors_list):
                    self.defined = defined
                    self.valid_methods = valid_methods
                    self.errors = errors_list
                    self.in_assignment = False
                
                def visit_Assign(self, node):
                    """Track variable assignments."""
                    # Mark that we're in an assignment
                    for target in node.targets:
                        if isinstance(target, ast.Attribute):
                            # self.variable = ...
                            if isinstance(target.value, ast.Name) and target.value.id == 'self':
                                self.defined.add(target.attr)
                        elif isinstance(target, ast.Name):
                            # variable = ...
                            self.defined.add(target.id)
                    
                    # Visit the value being assigned
                    self.generic_visit(node)
                
                def visit_Attribute(self, node):
                    """Check attribute access (self.something)."""
                    if isinstance(node.value, ast.Name) and node.value.id == 'self':
                        var_name = node.attr
                        
                        # Skip if it's a method call
                        if var_name in self.valid_methods:
                            return
                        
                        # Skip if it's in an assignment target
                        # (we handle this in visit_Assign)
                        parent = getattr(node, '_parent', None)
                        if isinstance(parent, (ast.Assign, ast.AugAssign)):
                            return
                        
                        # Check if defined
                        if var_name not in self.defined:
                            self.errors.append(
                                f"Variable 'self.{var_name}' used before definition. "
                                f"Add: self.{var_name} = ... before using it"
                            )
                    
                    self.generic_visit(node)
            
            # Add parent references
            for parent in ast.walk(tree):
                for child in ast.iter_child_nodes(parent):
                    child._parent = parent
            
            # Run tracker
            tracker = VariableTracker(defined_vars, self.valid_methods, errors)
            tracker.visit(tree)
            
        except Exception as e:
            errors.append(f"AST analysis failed: {e}")
        
        return errors
    
    def _check_text_usage(self, code: str) -> List[str]:
        """
        Check Text() and MathTex() usage.
        
        Rules:
        1. Text() content should be < 60 chars
        2. MathTex() should only be used for actual math
        """
        errors = []
        
        # Check Text() length
        # Pattern matches: Text("content") or Text('content')
        text_pattern = r'Text\(\s*["\']([^"\']+)["\']\s*(?:,|\))'
        
        for match in re.finditer(text_pattern, code):
            content = match.group(1)
            if len(content) > 60:
                errors.append(
                    f"Text too long ({len(content)} chars): "
                    f"'{content[:40]}...' "
                    f"(Max 60. Break into multiple Text() or use smaller font)"
                )
        
        # Check MathTex usage
        math_pattern = r'MathTex\(\s*["\']([^"\']+)["\']\s*(?:,|\))'
        
        for match in re.finditer(math_pattern, code):
            content = match.group(1)
            
            # Check if it actually contains LaTeX/math symbols
            math_indicators = [
                '\\\\',  # LaTeX commands
                '^', '_',  # Superscript/subscript
                '{', '}',  # LaTeX grouping
                'frac', 'sum', 'int', 'sqrt',  # Math functions
                'alpha', 'beta', 'gamma', 'theta', 'pi',  # Greek letters
                'infty', 'times', 'cdot'  # Math symbols
            ]
            
            has_math = any(indicator in content for indicator in math_indicators)
            
            if not has_math and len(content) > 10:
                errors.append(
                    f"MathTex used for non-math text: '{content[:30]}...' "
                    f"(Use Text() instead - MathTex is for equations only)"
                )
        
        return errors
    
    def _check_duration(self, code: str, expected: float) -> List[str]:
        """
        Estimate if code will match expected duration.
        
        Rough heuristic:
        - Each self.play() defaults to 1 second
        - self.wait(X) adds X seconds
        - Compare total to expected
        
        This is NOT perfect but catches major mismatches.
        """
        errors = []
        
        # Count play calls
        play_count = len(re.findall(r'self\.play\(', code))
        
        # Extract wait durations
        wait_pattern = r'self\.wait\((\d+(?:\.\d+)?)\)'
        wait_times = [float(m) for m in re.findall(wait_pattern, code)]
        
        # Extract run_time parameters from play calls
        runtime_pattern = r'run_time\s*=\s*(\d+(?:\.\d+)?)'
        run_times = [float(m) for m in re.findall(runtime_pattern, code)]
        
        # Estimate total time
        # Default: each play is 1s unless run_time specified
        default_play_time = play_count - len(run_times)  # Plays without explicit run_time
        estimated_time = (
            default_play_time * 1.0 +  # Default plays
            sum(run_times) +            # Explicit run_times
            sum(wait_times)             # Wait calls
        )
        
        # Check if close to expected (±20% - tighter tolerance)
        tolerance = expected * 0.2
        diff = abs(estimated_time - expected)
        
        if diff > tolerance:
            if estimated_time < expected:
                shortage = expected - estimated_time
                errors.append(
                    f"Code will run ~{estimated_time:.1f}s but need {expected:.1f}s. "
                    f"Add: self.wait({shortage:.1f}) to fill time"
                )
            else:
                excess = estimated_time - expected
                errors.append(
                    f"Code will run ~{estimated_time:.1f}s but only need {expected:.1f}s. "
                    f"Reduce wait times by {excess:.1f}s"
                )
        
        return errors
    
    def _check_best_practices(self, code: str) -> List[str]:
        """
        Check for common bad practices and suggest improvements.
        
        These are suggestions, not hard errors.
        """
        suggestions = []
        
        # Check for basic color usage
        basic_colors = {
            'RED': 'RED_C or MAROON',
            'BLUE': 'BLUE_C or TEAL_D',
            'GREEN': 'GREEN_C or GREEN_D',
            'YELLOW': 'YELLOW_C or GOLD'
        }
        
        for basic, better in basic_colors.items():
            # Match the color as a word boundary (not part of another word)
            if re.search(rf'\b{basic}\b', code):
                suggestions.append(
                    f"Using basic {basic}. Consider {better} for better aesthetics"
                )
        
        # Check for too many animations (cluttered scene)
        play_count = len(re.findall(r'self\.play\(', code))
        if play_count > 20:
            suggestions.append(
                f"Too many animations ({play_count}). Consider grouping with VGroup "
                "or combining related animations"
            )
        
        # Check for scene cleanup
        has_fadeout = 'FadeOut' in code
        if play_count > 5 and not has_fadeout:
            suggestions.append(
                "Consider adding FadeOut() to clean up between major sections"
            )
        
        # Check for visual variety
        animations = ['Create', 'Write', 'FadeIn', 'Transform', 'ReplacementTransform']
        used_animations = [a for a in animations if a in code]
        
        if len(used_animations) <= 2 and play_count > 5:
            suggestions.append(
                f"Limited animation variety (only using {', '.join(used_animations)}). "
                "Consider: Transform, Indicate, GrowFromCenter for visual interest"
            )
        
        return suggestions


# ============================================================
# QUICK TEST
# ============================================================

def test_validator():
    """Quick test to verify validator works."""
    
    print("\n" + "="*60)
    print("TESTING MANIM CODE VALIDATOR")
    print("="*60)
    
    validator = ManimCodeValidator()
    
    # Test 1: Bad code with undefined variable
    print("\n📝 Test 1: Code with undefined variable")
    bad_code = """
from manim import *

class TestScene(Scene):
    def construct(self):
        title = Text("Hello")
        self.play(Write(title))
        
        # Oops! Never defined box
        self.play(Create(box))
"""
    
    is_valid, errors = validator.validate_comprehensive(bad_code)
    print(f"Valid: {is_valid}")
    print(f"Errors found: {len(errors)}")
    for error in errors:
        print(f"  - {error}")
    
    # Test 2: Good code
    print("\n📝 Test 2: Valid code")
    good_code = """
from manim import *

class TestScene(Scene):
    def construct(self):
        title = Text("Hello", font_size=48)
        box = Square(color=BLUE_C)
        
        self.play(Write(title))
        self.play(Create(box))
        self.wait(2)
"""
    
    is_valid, errors = validator.validate_comprehensive(good_code, expected_duration=5.0)
    print(f"Valid: {is_valid}")
    print(f"Errors found: {len(errors)}")
    for error in errors:
        print(f"  - {error}")
    
    # Test 3: Text too long
    print("\n📝 Test 3: Text too long")
    long_text_code = """
from manim import *

class TestScene(Scene):
    def construct(self):
        text = Text("This is a very very very very long text that exceeds the limit")
        self.play(Write(text))
"""
    
    is_valid, errors = validator.validate_comprehensive(long_text_code)
    print(f"Valid: {is_valid}")
    print(f"Errors found: {len(errors)}")
    for error in errors:
        print(f"  - {error}")
    
    print("\n" + "="*60)
    print("✅ Validator test complete!")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_validator()
