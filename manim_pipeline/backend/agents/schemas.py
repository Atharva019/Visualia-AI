"""
Agent Schemas - Data Models for Agent Communication

WHY THIS MODULE:
1. **Type Safety**: Pydantic validates data automatically
2. **Documentation**: Schemas are self-documenting
3. **Consistency**: All agents use same data structures
4. **Validation**: Catch errors early (before passing to next agent)

KEY CONCEPT - AGENT COMMUNICATION:
    Planner → PlannerOutput → Content Agent
    Content → ContentOutput → Manim Code Agent
    Manim Code → ManimCodeOutput → Verifier
    
    Each agent has:
    - Input schema (what it receives)
    - Output schema (what it produces)

PYDANTIC BASICS:
- BaseModel: Base class for all schemas
- Field: Add validation and documentation
- List[Type]: List of specific type
- Optional[Type]: Can be None
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


# ============================================================
# ENUMS (Fixed set of values)
# ============================================================

class Domain(str, Enum):
    """
    Educational domain for the video.
    
    WHY ENUM:
    - Limits to valid values only
    - Prevents typos ("Maths" vs "Math")
    - Easy to extend
    """
    MATHEMATICS = "mathematics"
    PHYSICS = "physics"
    COMPUTER_SCIENCE = "computer_science"
    CHEMISTRY = "chemistry"
    BIOLOGY = "biology"


class AgentStatus(str, Enum):
    """
    Status of an agent execution.
    
    WHY:
    - Track progress
    - Handle failures
    - Show user what's happening
    """
    WAITING = "waiting"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================================
# PLANNER AGENT SCHEMAS
# ============================================================

class SceneBreakdown(BaseModel):
    """
    A single scene in the educational video.
    
    WHY:
    - Planner breaks topic into multiple scenes
    - Each scene is a logical unit
    - Later agents work on one scene at a time
    
    EXAMPLE:
        {
            "title": "Introduction to Pythagorean Theorem",
            "description": "Explain what the theorem states",
            "duration": 60,
            "key_concepts": ["right triangle", "hypotenuse", "a² + b² = c²"]
        }
    """
    
    title: str = Field(
        ...,  # ... means required
        description="Title of the scene",
        min_length=3,
        max_length=100
    )
    
    description: str = Field(
        ...,
        description="What happens in this scene",
        min_length=10,
        max_length=1000  # Increased from 500 - LLMs generate detailed descriptions
    )
    
    duration: int = Field(
        ...,
        description="Duration in seconds",
        ge=10,  # Greater than or equal to 10
        le=180  # Less than or equal to 180 (3 minutes max per scene)
    )
    
    key_concepts: List[str] = Field(
        default_factory=list,
        description="Main concepts covered in this scene"
    )
    # WHY default_factory=list: Creates new list for each instance


class PlannerInput(BaseModel):
    """
    Input to the Planner Agent.
    
    USAGE:
        input_data = PlannerInput(
            topic="Pythagorean Theorem",
            domain=Domain.MATHEMATICS,
            target_duration=600
        )
    """
    
    topic: str = Field(
        ...,
        description="The educational topic to create a video about",
        min_length=3,
        max_length=200
    )
    
    domain: Domain = Field(
        default=Domain.MATHEMATICS,
        description="Educational domain"
    )
    
    target_duration: int = Field(
        default=600,  # 10 minutes
        description="Target video duration in seconds",
        ge=60,  # At least 1 minute
        le=1800  # At most 30 minutes
    )
    
    additional_context: Optional[str] = Field(
        default=None,
        description="Optional additional context or requirements"
    )


class PlannerOutput(BaseModel):
    """
    Output from the Planner Agent.
    
    WHY:
    - Structured plan for the video
    - Passed to Content Agent
    - Validates plan is complete
    
    EXAMPLE:
        {
            "topic": "Pythagorean Theorem",
            "scenes": [
                {"title": "Introduction", "duration": 60, ...},
                {"title": "Proof", "duration": 120, ...}
            ],
            "learning_objectives": ["Understand the theorem", "Apply to problems"],
            "total_duration": 600
        }
    """
    
    topic: str = Field(
        ...,
        description="The topic (same as input)"
    )
    
    scenes: List[SceneBreakdown] = Field(
        ...,
        description="List of scenes in the video",
        min_length=1,  # At least one scene
        max_length=10  # At most 10 scenes
    )
    
    learning_objectives: List[str] = Field(
        default_factory=list,
        description="What the viewer should learn"
    )
    
    total_duration: int = Field(
        ...,
        description="Total duration of all scenes combined",
        ge=60
    )
    
    def validate_duration(self) -> bool:
        """
        Check if scene durations sum to total_duration.
        
        WHY:
        - Ensure consistency
        - Catch planning errors
        
        Returns:
            bool: True if valid
        """
        calculated_total = sum(scene.duration for scene in self.scenes)
        return abs(calculated_total - self.total_duration) <= 10  # Allow 10s tolerance


# ============================================================
# CONTENT AGENT SCHEMAS (For later)
# ============================================================

class ContentInput(BaseModel):
    """Input to Content Agent (RAG-backed)."""
    
    scene: SceneBreakdown = Field(
        ...,
        description="The scene to generate content for"
    )
    
    topic: str = Field(
        ...,
        description="Overall topic for context"
    )


class Citation(BaseModel):
    """A citation to a source document."""
    
    source: str = Field(
        ...,
        description="Source document name"
    )
    
    page: Optional[int] = Field(
        default=None,
        description="Page number if applicable"
    )
    
    quote: str = Field(
        ...,
        description="Relevant quote from source"
    )


class ContentOutput(BaseModel):
    """Output from Content Agent."""
    
    explanation: str = Field(
        ...,
        description="Educational explanation for the scene"
    )
    
    equations: List[str] = Field(
        default_factory=list,
        description="Mathematical equations (LaTeX format)"
    )
    
    citations: List[Citation] = Field(
        default_factory=list,
        description="Citations to source materials"
    )


# ============================================================
# MANIM CODE AGENT SCHEMAS (For later)
# ============================================================

class ManimCodeInput(BaseModel):
    """Input to Manim Code Agent."""
    
    scene_title: str
    content: ContentOutput
    duration: int


class ManimCodeOutput(BaseModel):
    """Output from Manim Code Agent."""
    
    code: str = Field(
        ...,
        description="Python Manim code"
    )
    
    scene_name: str = Field(
        ...,
        description="Name of the Manim Scene class"
    )
    
    dependencies: List[str] = Field(
        default_factory=list,
        description="Required Manim imports/dependencies"
    )


# ============================================================
# VERIFIER AGENT SCHEMAS (For later)
# ============================================================

class VerifierInput(BaseModel):
    """Input to Verifier Agent."""
    
    content: ContentOutput
    manim_code: ManimCodeOutput


class VerificationError(BaseModel):
    """A single verification error."""
    
    severity: str = Field(
        ...,
        description="error, warning, or info"
    )
    
    message: str = Field(
        ...,
        description="Error message"
    )
    
    suggestion: Optional[str] = Field(
        default=None,
        description="How to fix it"
    )


class VerifierOutput(BaseModel):
    """
    Output from Verifier Agent.
    
    CRITICAL: If approved=False, pipeline STOPS!
    """
    
    approved: bool = Field(
        ...,
        description="Whether the content/code is approved"
    )
    
    errors: List[VerificationError] = Field(
        default_factory=list,
        description="List of errors found"
    )
    
    suggestions: List[str] = Field(
        default_factory=list,
        description="Suggestions for improvement"
    )


# ============================================================
# EXAMPLE USAGE
# ============================================================

if __name__ == "__main__":
    """
    Test the schemas.
    
    RUN:
        python -m backend.agents.schemas
    """
    
    print("=" * 60)
    print("TESTING AGENT SCHEMAS")
    print("=" * 60)
    
    # Test 1: Create Planner Input
    print("\n🧪 Test 1: Planner Input")
    planner_input = PlannerInput(
        topic="Pythagorean Theorem",
        domain=Domain.MATHEMATICS,
        target_duration=600
    )
    print(f"✅ Created: {planner_input.model_dump_json(indent=2)}")
    
    # Test 2: Create Scene Breakdown
    print("\n🧪 Test 2: Scene Breakdown")
    scene = SceneBreakdown(
        title="Introduction",
        description="Introduce the Pythagorean theorem and its significance",
        duration=60,
        key_concepts=["right triangle", "hypotenuse"]
    )
    print(f"✅ Created: {scene.model_dump_json(indent=2)}")
    
    # Test 3: Create Planner Output
    print("\n🧪 Test 3: Planner Output")
    planner_output = PlannerOutput(
        topic="Pythagorean Theorem",
        scenes=[scene],
        learning_objectives=["Understand the theorem"],
        total_duration=60
    )
    print(f"✅ Created: {planner_output.model_dump_json(indent=2)}")
    print(f"✅ Duration valid: {planner_output.validate_duration()}")
    
    # Test 4: Validation Error
    print("\n🧪 Test 4: Validation (should fail)")
    try:
        invalid_scene = SceneBreakdown(
            title="X",  # Too short!
            description="Too short",  # Too short!
            duration=5,  # Too short!
            key_concepts=[]
        )
    except Exception as e:
        print(f"✅ Validation caught error: {type(e).__name__}")
    
    print("\n" + "=" * 60)
    print("✅ All schema tests passed!")
    print("=" * 60)


# ============================================================
# KEY LEARNINGS
# ============================================================

"""
WHAT YOU LEARNED:

1. **Pydantic BaseModel**:
   - Automatic validation
   - Type checking
   - JSON serialization (.model_dump_json())
   - Clear error messages

2. **Field Validators**:
   - min_length, max_length for strings
   - ge (>=), le (<=) for numbers
   - ... means required
   - default= for optional fields

3. **Type Hints**:
   - List[str] = list of strings
   - Optional[str] = string or None
   - Enum = fixed set of values

4. **Data Flow**:
   - Each agent has Input and Output schemas
   - Output of one agent = Input of next
   - Validates data at each step

5. **Why This Matters**:
   - Catches errors early (before LLM generates bad data)
   - Self-documenting (Field descriptions)
   - Easy to test (create instances, validate)
   - Type-safe (IDE knows what fields exist)

NEXT STEPS:
- Use these schemas in Planner Agent
- Agent will return PlannerOutput
- Validate before passing to next agent
"""
