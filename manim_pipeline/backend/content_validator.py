import re
import logging
from typing import List, Tuple, Dict, Any, Optional
from dataclasses import dataclass
from backend.agents.schemas import SceneBreakdown

logger = logging.getLogger(__name__)

@dataclass
class ValidationResult:
    is_valid: bool
    issues: List[str]
    score: float = 0.0  # 0.0 to 1.0

class ContentQualityValidator:
    """Validates educational content quality of generated Manim code."""
    
    def validate(self, code: str, scene: SceneBreakdown) -> ValidationResult:
        """
        Validate content quality.
        
        Checks:
        - Text length and wrapping
        - Visual demonstration presence
        - Educational value (heuristic)
        - Proper use of animations
        """
        issues = []
        scores = []
        
        # 1. Check for text-only scenes
        text_only_score = self._check_visual_ratio(code)
        if text_only_score < 0.3:
            issues.append("Scene is dangerously text-heavy. Needs more visual demonstrations.")
        scores.append(text_only_score)
        
        # 2. Check text lengths (redundant with agent check but good for independent validation)
        text_issues = self._check_text_lengths(code)
        issues.extend(text_issues)
        if text_issues:
            scores.append(0.5)
        else:
            scores.append(1.0)
        
        # 3. Check for demonstrations of key concepts
        demo_score = self._has_demonstrations(code, scene)
        if demo_score < 0.5:
            issues.append(f"Missing visual demonstration of key concepts: {', '.join(scene.key_concepts)}")
        scores.append(demo_score)
        
        # 4. Check for best practices (scale, colors)
        best_practice_score = self._check_best_practices(code)
        scores.append(best_practice_score)
        
        # 5. Check for spatial efficiency (clearing old objects)
        spatial_score = self._check_spatial_efficiency(code)
        if spatial_score < 0.5:
            issues.append("Scene may be cluttered. Use FadeOut or ReplacementTransform to clear old elements.")
        scores.append(spatial_score)
        
        # 6. Check for animation diversity
        anim_score, anim_issues = self._check_animation_diversity(code)
        issues.extend(anim_issues)
        scores.append(anim_score)
        
        # 7. Check for text persistence/overlay risk
        persistence_score, persistence_issues = self._check_text_persistence(code)
        issues.extend(persistence_issues)
        scores.append(persistence_score)
        
        final_score = sum(scores) / len(scores)
        
        return ValidationResult(
            is_valid=len(issues) == 0 or final_score > 0.7,
            issues=issues,
            score=final_score
        )

    def _check_visual_ratio(self, code: str) -> float:
        """Heuristic: ratio of visual objects to text objects."""
        text_matches = len(re.findall(r'Text\(|MathTex\(', code))
        visual_matches = len(re.findall(r'Circle\(|Square\(|Dot\(|Line\(|Rectangle\(|Arrow\(|Triangle\(', code))
        
        if text_matches == 0:
            return 1.0 # purely visual is fine
        
        ratio = visual_matches / text_matches
        return min(1.0, ratio)

    def _check_text_lengths(self, code: str) -> List[str]:
        issues = []
        text_pattern = r'Text\(["\']([^"\']+)["\']'
        for match in re.finditer(text_pattern, code):
            if len(match.group(1)) > 60:
                issues.append(f"Text too long: '{match.group(1)[:20]}...'")
        return issues

    def _has_demonstrations(self, code: str, scene: SceneBreakdown) -> float:
        """Check if code contains algorithmic or structural keywords from description."""
        # This is a basic heuristic. Real validation would need a more sophisticated approach.
        keywords = ["for ", "while ", "if ", "swap", "animate", "Transform", "ReplacementTransform"]
        found = [k for k in keywords if k in code]
        score = len(found) / len(keywords)
        return min(1.0, score * 2) # boost score if at least half are found

    def _check_text_persistence(self, code: str) -> float:
        """Detect if text is added in loops without being removed."""
        score = 1.0
        
        # Look for loops that add text
        loop_patterns = [
            r'for\s+\w+\s+in\s+.*:.*self\.play\((Write|FadeIn|Create)\(.*Text',
            r'for\s+\w+\s+in\s+.*:.*self\.add\(.*Text'
        ]
        
        for pattern in loop_patterns:
            if re.search(pattern, code, re.DOTALL):
                # Check if there's a corresponding FadeOut or ReplacementTransform in the same loop
                # This is a bit simplified but catches the obvious cases
                has_clear = re.search(r'self\.play\(FadeOut', code) or re.search(r'ReplacementTransform', code)
                if not has_clear:
                    score = min(score, 0.3)  # High risk of overlay
        
        # Check for multiple FadeIn(Text) without FadeOut in between
        text_fades = re.findall(r'self\.play\((FadeIn|Write)\((Text|description|explanation|narrator|final_explanation)', code)
        text_outs = re.findall(r'self\.play\(FadeOut\((Text|description|explanation|narrator|final_explanation)', code)
        
        if len(text_fades) > 3 and len(text_outs) < (len(text_fades) - 2):
            score = min(score, 0.5)
            
        return score

    def _check_spatial_efficiency(self, code: str) -> float:
        """Check if objects are being removed or transformed to prevent clutter."""
        add_matches = len(re.findall(r'play\(FadeIn\(|play\(Create\(|play\(Write\(', code))
        remove_matches = len(re.findall(r'play\(FadeOut\(|play\(Uncreate\(|play\(ReplacementTransform\(', code))
        
        if add_matches <= 2:
            return 1.0 # Simple scenes don't need clearing
        
        # Heuristic: should have at least some "clearing" or "transforming" actions for complex scenes
        if remove_matches == 0:
            return 0.3
        
        return min(1.0, (remove_matches / add_matches) * 2)

    def _check_animation_diversity(self, code: str) -> Tuple[float, List[str]]:
        """Check for a variety of animation types."""
        anim_types = ["FadeIn", "FadeOut", "Create", "Write", "Uncreate", "Transform", "ReplacementTransform", "Indicate", "Rotate", "Shift", "Wait"]
        found_types = [t for t in anim_types if t in code]
        
        issues = []
        if len(found_types) < 3:
            issues.append(f"Low animation diversity ({len(found_types)} types found). Use more variety (Create, Transform, etc.)")
            return 0.5, issues
        
        return 1.0, issues

    def _check_text_persistence(self, code: str) -> Tuple[float, List[str]]:
        """
        Check for code patterns that likely cause text overlays.
        Specifically looks for loops that Write/FadeIn/Create Text/Tex/MathTex
        without a corresponding FadeOut/Uncreate within the same block/context.
        """
        issues = []
        score = 1.0
        
        # Pattern: for loop containing Write/FadeIn of Text but no FadeOut
        # This is hard to detect perfectly with regex, but we can find likely offenders
        loop_pattern = r'for\s+.*\bin\s+.*:([\s\S]+?)(?=\n\s*\w|$)'
        for loop_match in re.finditer(loop_pattern, code):
            loop_body = loop_match.group(1)
            if re.search(r'Write\(|FadeIn\(|Create\(', loop_body) and ("Text" in loop_body or "Tex" in loop_body):
                if not re.search(r'FadeOut\(|Uncreate\(|ReplacementTransform\(|self\.remove\(|self\.clear\(', loop_body):
                    issues.append("Loop detected that adds text without removing it. This WILL cause overlays.")
                    score = 0.4
                    break # One loop is enough to fail
        
        return score, issues

    def _check_best_practices(self, code: str) -> float:
        score = 1.0
        if ".scale(" not in code:
            score -= 0.1 # Reduced penalty
        if "to_edge(" not in code and "move_to(" not in code:
            score -= 0.2 # Penalty for missing spatial placement
        if "from manim import *" not in code:
            score -= 0.1
        return max(0.0, score)
