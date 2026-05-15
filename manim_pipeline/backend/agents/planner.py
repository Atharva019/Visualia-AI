"""
Planner Agent - Breaks Educational Topics into Scenes

WHY THIS AGENT:
- First agent in the pipeline
- Breaks complex topics into manageable scenes
- Creates structure for the entire video
- Ensures logical flow of concepts

WHAT IT DOES:
Input: "Pythagorean Theorem"
Output: [
    Scene 1: Introduction (60s)
    Scene 2: Visual Proof (120s)
    Scene 3: Applications (90s)
]

HOW IT WORKS:
1. Takes topic + domain + duration
2. Uses LLM to break into logical scenes
3. Ensures scenes fit target duration
4. Returns structured plan (PlannerOutput)

KEY CONCEPTS:
- **Prompt Engineering**: How we ask the LLM matters!
- **JSON Mode**: LLM returns structured data
- **Validation**: Pydantic ensures output is correct
"""

import logging
from backend.services.llm import LLMService
from backend.agents.schemas import (
    PlannerInput,
    PlannerOutput,
    SceneBreakdown,
    Domain
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PlannerAgent:
    """
    Agent that plans the structure of an educational video.
    
    USAGE:
        planner = PlannerAgent()
        result = planner.execute(
            PlannerInput(
                topic="Pythagorean Theorem",
                domain=Domain.MATHEMATICS,
                target_duration=600
            )
        )
        print(result.scenes)
    
    WHY A CLASS:
    - Encapsulates LLM service
    - Reusable across multiple requests
    - Easy to test (can mock LLM)
    """
    
    def __init__(self, llm_service: LLMService = None):
        """
        Initialize the Planner Agent.
        
        Args:
            llm_service: Optional LLM service. If None, creates new one.
        
        WHY OPTIONAL:
        - Usually create new service
        - But can inject for testing (dependency injection)
        """
        self.llm = llm_service or LLMService()
        logger.info("📋 Planner Agent initialized")
    
    def _build_system_prompt(self) -> str:
        """
        Build the system prompt for the LLM.
        
        WHY SEPARATE METHOD:
        - Keeps prompts organized
        - Easy to modify and test
        - Reusable
        
        PROMPT ENGINEERING TIPS:
        1. Define role clearly ("You are a...")
        2. Specify output format (JSON structure)
        3. Give examples (few-shot learning)
        4. Set constraints (duration, number of scenes)
        
        Returns:
            str: System prompt
        """
        return """You are an expert educational content planner specializing in creating engaging video lessons.

Your task is to break down educational topics into a series of logical scenes for a Manim animation video.

REQUIREMENTS:
1. Each scene should cover ONE main concept
2. Scenes should build on each other logically
3. Total duration should match the target (±30 seconds tolerance)
4. Each scene should be 30-180 seconds long
5. Include 3-7 scenes total (not too few, not too many)

OUTPUT FORMAT (JSON):
{
    "topic": "the topic name",
    "scenes": [
        {
            "title": "Scene title",
            "description": "What happens in this scene (detailed)",
            "duration": 60,
            "key_concepts": ["concept1", "concept2"]
        }
    ],
    "learning_objectives": ["What viewers will learn"],
    "total_duration": 600
}

EXAMPLE for "Pythagorean Theorem":
{
    "topic": "Pythagorean Theorem",
    "scenes": [
        {
            "title": "Introduction to Right Triangles",
            "description": "Introduce right triangles, identify sides (opposite, adjacent, hypotenuse). Show visual examples.",
            "duration": 60,
            "key_concepts": ["right triangle", "hypotenuse", "legs"]
        },
        {
            "title": "The Pythagorean Theorem Statement",
            "description": "Present the theorem: a² + b² = c². Explain what each variable represents.",
            "duration": 90,
            "key_concepts": ["theorem statement", "equation", "relationship"]
        },
        {
            "title": "Visual Proof",
            "description": "Demonstrate geometric proof using squares on each side. Animate the area relationships.",
            "duration": 180,
            "key_concepts": ["proof", "area", "geometric reasoning"]
        },
        {
            "title": "Practical Applications",
            "description": "Show real-world examples: finding distances, construction, navigation.",
            "duration": 120,
            "key_concepts": ["applications", "problem solving"]
        }
    ],
    "learning_objectives": [
        "Understand the Pythagorean theorem",
        "Visualize why it works",
        "Apply it to solve problems"
    ],
    "total_duration": 450
}

Remember:
- Be specific in descriptions (helps later agents)
- Ensure logical progression
- Match target duration closely
- Focus on visual explanations (this is for Manim animations!)
"""
    
    def _build_user_prompt(self, input_data: PlannerInput) -> str:
        """
        Build the user prompt with specific topic details.
        
        Args:
            input_data: Planner input with topic, domain, duration
        
        Returns:
            str: User prompt
        
        WHY SEPARATE:
        - System prompt is constant
        - User prompt varies per request
        - Cleaner code organization
        """
        prompt = f"""Create a detailed plan for an educational video about:

Topic: {input_data.topic}
Domain: {input_data.domain.value}
Target Duration: {input_data.target_duration} seconds ({input_data.target_duration // 60} minutes)
"""
        
        if input_data.additional_context:
            prompt += f"\nAdditional Context: {input_data.additional_context}"
        
        prompt += "\n\nGenerate a complete scene breakdown in JSON format."
        
        return prompt
    
    def execute(self, input_data: PlannerInput) -> PlannerOutput:
        """
        Execute the planning process.
        
        This is the main method that:
        1. Validates input
        2. Builds prompts
        3. Calls LLM
        4. Parses response
        5. Validates output
        6. Returns structured plan
        
        Args:
            input_data: PlannerInput with topic details
        
        Returns:
            PlannerOutput: Structured plan with scenes
        
        Raises:
            Exception: If planning fails or validation fails
        
        FLOW:
            Input → Validate → Prompt → LLM → Parse → Validate → Output
        """
        logger.info(f"🎬 Planning video for topic: {input_data.topic}")
        logger.info(f"   Domain: {input_data.domain.value}")
        logger.info(f"   Target Duration: {input_data.target_duration}s")
        
        # Step 1: Build prompts
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(input_data)
        
        # Step 2: Call LLM
        try:
            logger.info("📤 Sending request to LLM...")
            
            response_json = self.llm.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.7  # Balanced creativity
            )
            
            logger.info("✅ Received response from LLM")
            logger.debug(f"Response: {response_json}")
            
        except Exception as e:
            logger.error(f"❌ LLM request failed: {e}")
            raise Exception(f"Failed to generate plan: {e}")
        
        # Step 3: Parse and validate response
        try:
            # Pydantic will validate the structure
            output = PlannerOutput(**response_json)
            
            logger.info(f"✅ Plan validated: {len(output.scenes)} scenes")
            
            # Additional validation
            if not output.validate_duration():
                logger.warning("⚠️  Scene durations don't match total duration")
                # Recalculate total
                output.total_duration = sum(s.duration for s in output.scenes)
                logger.info(f"   Adjusted total duration to: {output.total_duration}s")
            
            # Log the plan
            logger.info("\n📋 Generated Plan:")
            for i, scene in enumerate(output.scenes, 1):
                logger.info(f"   Scene {i}: {scene.title} ({scene.duration}s)")
            
            return output
            
        except Exception as e:
            logger.error(f"❌ Failed to parse/validate response: {e}")
            logger.error(f"   Response was: {response_json}")
            raise Exception(f"Invalid plan structure: {e}")


# ============================================================
# EXAMPLE USAGE & TESTING
# ============================================================

if __name__ == "__main__":
    """
    Test the Planner Agent.
    
    RUN:
        python -m backend.agents.planner
    
    WHAT THIS TESTS:
    - Agent initialization
    - Prompt building
    - LLM communication
    - Response parsing
    - Validation
    """
    
    print("=" * 60)
    print("TESTING PLANNER AGENT")
    print("=" * 60)
    
    # Initialize agent
    planner = PlannerAgent()
    
    # Test 1: Simple topic
    print("\n🧪 Test 1: Plan for Pythagorean Theorem")
    input_data = PlannerInput(
        topic="Pythagorean Theorem",
        domain=Domain.MATHEMATICS,
        target_duration=600  # 10 minutes
    )
    
    try:
        result = planner.execute(input_data)
        
        print("\n✅ Planning successful!")
        print(f"\nTopic: {result.topic}")
        print(f"Total Duration: {result.total_duration}s")
        print(f"Number of Scenes: {len(result.scenes)}")
        
        print("\nScenes:")
        for i, scene in enumerate(result.scenes, 1):
            print(f"\n  {i}. {scene.title} ({scene.duration}s)")
            print(f"     {scene.description}")
            print(f"     Key Concepts: {', '.join(scene.key_concepts)}")
        
        print("\nLearning Objectives:")
        for obj in result.learning_objectives:
            print(f"  - {obj}")
        
        # Save to file for inspection
        import json
        with open("planner_output_test.json", "w") as f:
            json.dump(result.model_dump(), f, indent=2)
        print("\n💾 Full output saved to: planner_output_test.json")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        exit(1)
    
    print("\n" + "=" * 60)
    print("✅ Planner Agent test passed!")
    print("=" * 60)


# ============================================================
# KEY LEARNINGS
# ============================================================

"""
WHAT YOU LEARNED:

1. **Agent Pattern**:
   - Class with execute() method
   - Takes structured input (Pydantic model)
   - Returns structured output (Pydantic model)
   - Encapsulates LLM interaction

2. **Prompt Engineering**:
   - System prompt = role + instructions + format
   - User prompt = specific request
   - Examples help LLM understand
   - JSON mode for structured output

3. **Error Handling**:
   - Try-except blocks
   - Logging at each step
   - Meaningful error messages
   - Validation after LLM response

4. **Validation**:
   - Pydantic validates structure automatically
   - Custom validation (validate_duration)
   - Fail fast (catch errors early)

5. **Separation of Concerns**:
   - _build_system_prompt() - reusable prompt
   - _build_user_prompt() - request-specific
   - execute() - orchestrates everything
   - Clean, testable code

6. **Why This Matters**:
   - Other agents follow same pattern
   - Easy to add new agents
   - Testable (can mock LLM)
   - Maintainable (clear structure)

NEXT STEPS:
- Test with different topics
- Add more validation
- Create Manim Code Agent (similar pattern)
- Build end-to-end pipeline
"""
