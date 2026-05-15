"""
Narration Agent - Generates Voice-Over Scripts

WHY THIS MODULE:
- Converts scene descriptions → natural narration
- Creates engaging educational voice-overs
- Matches narration to scene duration
- Provides context and explanations

WHAT IT DOES:
Input: Scene description + topic
Output: Natural-sounding narration script

HOW IT WORKS:
1. Take scene description
2. Use LLM to generate conversational script
3. Ensure script matches duration
4. Return plain text (no markdown)

USAGE:
    from backend.narration import NarrationAgent
    
    agent = NarrationAgent()
    script = agent.execute(scene, topic)
    # "In this scene, we'll explore right triangles..."
"""

import logging
import re
from backend.services.llm import LLMService
from backend.agents.schemas import SceneBreakdown

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NarrationAgent:
    """
    Generates voice-over narration scripts for educational scenes.
    
    DESIGN PRINCIPLES:
    - Conversational tone (not robotic)
    - Clear explanations (educational)
    - Engaging delivery (keeps attention)
    - Duration-aware (matches scene length)
    """
    
    def __init__(self):
        """Initialize the narration agent."""
        self.llm = LLMService()
        logger.info("🎙️  Narration Agent initialized")
    
    def _create_prompt(self, scene: SceneBreakdown, topic: str) -> str:
        """
        Create prompt for narration generation.
        
        Args:
            scene: Scene to narrate
            topic: Overall video topic
        
        Returns:
            Prompt string
        
        WHY DETAILED PROMPT:
        - LLM needs clear instructions
        - Tone matters for voice-over
        - Duration constraint important
        - Examples help quality
        """
        prompt = f"""You are creating a voice-over narration script for an educational video about "{topic}".

SCENE INFORMATION:
Title: {scene.title}
Description: {scene.description}
Duration: {scene.duration} seconds
Key Concepts: {', '.join(scene.key_concepts)}

YOUR TASK:
Create a natural, engaging narration script that will be read aloud as voice-over for this scene.

REQUIREMENTS:
1. **Conversational Tone**: Write as if explaining to a friend, not reading a textbook
2. **Clear Explanations**: Explain concepts simply and clearly
3. **Engaging**: Keep the listener interested and engaged
4. **Duration**: Script should take approximately {scene.duration} seconds to read aloud (roughly {scene.duration * 2} words)
5. **Educational**: Focus on teaching the key concepts
6. **No Markdown**: Plain text only, no formatting or special characters
7. **Natural Flow**: Use transitions, questions, and emphasis naturally
8. **Visual-Centric**: Describe what viewers SEE on screen (e.g., "The blue circle transforms...")
9. **Present Tense**: Use present tense for current actions (e.g., "Watch as the elements swap")

TONE EXAMPLES:
- Good: "Let's start by understanding what makes a triangle 'right'. A right triangle is special because..."
- Bad: "Definition: A right triangle is a triangle with one 90-degree angle."

- Good: "Notice how the elements swap. The larger one moves to the right, just like a bubble rising."
- Bad: "Imagine you're organizing toys in your room..."

- Good: "Now, watch the red arrows. They show the data flowing through the input layer."
- Bad: "The Pythagorean theorem states that a squared plus b squared equals c squared."

OUTPUT FORMAT:
Just the narration script as plain text. No labels, no markdown, no special formatting.

Generate the narration script now:"""
        
        return prompt
    
    def execute(self, scene: SceneBreakdown, topic: str) -> str:
        """
        Generate narration script for a scene.
        
        Args:
            scene: Scene to narrate
            topic: Overall video topic
        
        Returns:
            Narration script as plain text
        
        PROCESS:
        1. Create detailed prompt
        2. Send to LLM
        3. Get narration script
        4. Clean up (remove markdown if present)
        5. Return script
        """
        logger.info(f"🎙️  Generating narration for: {scene.title}")
        logger.info(f"   Duration: {scene.duration}s")
        logger.info(f"   Target words: ~{scene.duration * 2}")
        
        # Create prompt
        prompt = self._create_prompt(scene, topic)
        
        # Generate script
        logger.info("📤 Requesting narration from LLM...")
        script = self.llm.generate(
            prompt,
            temperature=0.7,  # More creative for narration
            max_tokens=500    # Enough for ~60 second narration
        )
        
        # Clean up script
        script = self._clean_script(script)
        
        logger.info(f"✅ Generated narration ({len(script)} chars, ~{len(script.split())} words)")
        logger.info(f"   Preview: {script[:100]}...")
        
        return script
    
    def _clean_script(self, script: str) -> str:
        """
        Clean up generated script aggressively to remove LLM chatter and metadata.
        """
        original_script = script
        
        # 1. Handle blocks separated by dividers (LLMs often use --- to separate chatter)
        if "---" in script:
            parts = [p.strip() for p in script.split("---") if p.strip()]
            if len(parts) >= 1:
                # Use the part that contains the most narration-like markers or is just the longest
                script = max(parts, key=len)

        # 2. Remove markdown code blocks
        script = re.sub(r'```(?:[a-zA-Z]*)?\n?(.*?)\n?```', r'\1', script, flags=re.DOTALL)
        
        # 3. Aggressively remove common metadata headers (even if inline)
        # Patterns like "Title: ...", "Description: ...", "Scene 1: ..."
        metadata_patterns = [
            r'(?i)^(?:###\s*)?title:\s*.*?(?=\s*(?:###\s*)?(?:description:|narration:|scene:|$))',
            r'(?i)^(?:###\s*)?description:\s*.*?(?=\s*(?:###\s*)?(?:narration:|scene:|title:|$))',
            r'(?i)^(?:###\s*)?scene\s*\d+:\s*.*?(?=\s*(?:###\s*)?(?:narration:|description:|title:|$))',
            r'(?i)^(?:###\s*)?key\s*concepts:\s*.*?(?=\s*(?:###\s*)?(?:narration:|description:|title:|scene:|$))',
            r'(?i)^(?:###\s*)?duration:\s*.*?(?=\s*(?:###\s*)?(?:narration:|description:|title:|scene:|$))',
            r'(?i)^(?:###\s*)?topic:\s*.*?(?=\s*(?:###\s*)?(?:narration:|description:|title:|scene:|$))',
            r'(?i)script\s*for\s*scene\s*\d+:\s*',
            r'(?i)\*\*narration:\*\*\s*',
            r'(?i)voice-over:\s*',
            r'(?i)voiceover:\s*',
            r'(?i)narration:\s*',
        ]
        
        for pattern in metadata_patterns:
            script = re.sub(pattern, '', script, flags=re.DOTALL)

        # 4. Remove conversational prefix blocks at the start
        prefixes_to_skip = [
            r"(?i)^here is (?:a|your) script.*?\n",
            r"(?i)^here's (?:a|your) script.*?\n",
            r"(?i)^sure!.*?\n",
            r"(?i)^certainly!.*?\n",
            r"(?i)^okay, let's.*?:\n",
        ]
        for pattern in prefixes_to_skip:
            script = re.sub(pattern, '', script)

        # 5. Split by lines and filter remaining junk
        lines = script.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line_strip = line.strip()
            if not line_strip:
                continue
                
            # Skip lines that are just scene markers like "Scene 1"
            if re.match(r'(?i)^scene\s*\d+\s*$', line_strip):
                continue
            
            # Skip common short chatter
            if line_strip.lower() in ["here is the script:", "script:", "narration:"]:
                continue
                
            cleaned_lines.append(line_strip)
            
        script = " ".join(cleaned_lines)
        
        # 6. Final sanitation
        script = script.replace('**', '').replace('*', '')
        script = script.replace('__', '').replace('_', '')
        
        # Remove any lingering "Narrator:" labels
        script = re.sub(r'(?i)narrator:\s*', '', script)
        script = re.sub(r'(?i)voice-over:\s*', '', script)
        
        script = re.sub(r'\s+', ' ', script).strip()
        
        # Fallback: If we stripped everything, return original (better to have some junk than silence)
        if len(script) < 10 and len(original_script.strip()) > 20:
            logger.warning("⚠️ Narration cleaning was too aggressive, falling back.")
            return original_script.strip()
            
        return script
    
    def split_into_sentences(self, script: str) -> list[str]:
        """
        Split a script into sentences for granular timing.
        
        Args:
            script: Cleaned narration script
            
        Returns:
            List of sentences
        """
        # Improved regex to split by .!? followed by space, while ignoring common abbreviations
        # This is a simple but effective approach for educational scripts
        sentences = re.split(r'(?<=[.!?])\s+', script)
        return [s.strip() for s in sentences if s.strip()]
    
    def generate_for_all_scenes(
        self,
        scenes: list[SceneBreakdown],
        topic: str
    ) -> dict[str, str]:
        """
        Generate narration for multiple scenes.
        
        Args:
            scenes: List of scenes
            topic: Overall topic
        
        Returns:
            Dict mapping scene title → narration script
        
        WHY:
        - Batch processing
        - Progress tracking
        - Consistent topic context
        """
        results = {}
        
        logger.info(f"🎙️  Generating narration for {len(scenes)} scenes...")
        
        for i, scene in enumerate(scenes, 1):
            logger.info(f"\n--- Scene {i}/{len(scenes)} ---")
            
            try:
                script = self.execute(scene, topic)
                results[scene.title] = script
            except Exception as e:
                logger.error(f"❌ Failed to generate narration: {e}")
                # Use fallback narration
                results[scene.title] = self._fallback_narration(scene)
        
        logger.info(f"\n✅ Generated narration for {len(results)} scenes")
        return results
    
    def _fallback_narration(self, scene: SceneBreakdown) -> str:
        """
        Create simple fallback narration if LLM fails.
        
        Args:
            scene: Scene to narrate
        
        Returns:
            Basic narration
        
        WHY:
        - Graceful degradation
        - Better than silence
        - Simple but functional
        """
        return f"{scene.title}. {scene.description}"


# ============================================================
# EXAMPLE USAGE & TESTING
# ============================================================

if __name__ == "__main__":
    """
    Test the narration agent.
    
    RUN:
        python -m backend.narration
    """
    from backend.agents.schemas import SceneBreakdown
    
    print("\n" + "="*60)
    print("TESTING NARRATION AGENT")
    print("="*60)
    
    # Create test scene
    scene = SceneBreakdown(
        title="What is a Right Triangle?",
        description="Introduce right triangles, label the hypotenuse and legs, show the right angle",
        duration=75,
        key_concepts=["right triangle", "hypotenuse", "legs", "right angle"]
    )
    
    # Generate narration
    agent = NarrationAgent()
    script = agent.execute(scene, "Pythagorean Theorem")
    
    print("\n" + "="*60)
    print("GENERATED NARRATION")
    print("="*60)
    print(script)
    print("\n" + "="*60)
    print(f"Length: {len(script)} characters")
    print(f"Words: {len(script.split())} words")
    print(f"Estimated duration: ~{len(script.split()) / 2} seconds")
    print("="*60)
