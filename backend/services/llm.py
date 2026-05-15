"""
LLM Service - Wrapper for Ollama Integration

WHY THIS MODULE EXISTS:
1. **Abstraction**: Rest of the code doesn't need to know about Ollama specifics
2. **Retry Logic**: LLMs can fail, we need automatic retries
3. **Prompt Management**: Consistent prompt formatting
4. **Error Handling**: Graceful failures with meaningful errors
5. **Testability**: Easy to mock for testing

ARCHITECTURE:
    Agent → LLMService → Ollama Server → LLM Model
    
    Agent doesn't talk to Ollama directly!
    This makes it easy to swap Ollama for vLLM or OpenAI later.

KEY CONCEPTS:
- **System Prompt**: Defines the AI's role/personality
- **User Prompt**: The actual question/task
- **Temperature**: Controls randomness (0=deterministic, 2=creative)
- **Streaming**: Get response word-by-word (for real-time updates)
"""

import ollama
import time
from typing import Optional, Dict, Any, List
from backend.config import get_settings
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for interacting with local LLMs via Ollama.
    
    USAGE:
        llm = LLMService()
        response = llm.generate(
            system_prompt="You are a math teacher",
            user_prompt="Explain Pythagorean theorem"
        )
        print(response)
    
    WHY A CLASS:
    - Encapsulates configuration
    - Maintains state (settings, client)
    - Reusable across agents
    """
    
    def __init__(self, model: Optional[str] = None):
        """
        Initialize the LLM service.
        
        Args:
            model: Optional model name override. If None, uses config default.
        
        WHY OPTIONAL MODEL:
        - Usually use default from config
        - Sometimes need specific model (e.g., smaller for testing)
        """
        self.settings = get_settings()
        self.model = model or self.settings.ollama_model
        
        logger.info(f"🤖 LLM Service initialized with model: {self.model}")
    
    def generate(
        self,
        user_prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_retries: int = 3,
        model: Optional[str] = None,  # Per-request model override
        **kwargs
    ) -> str:
        """
        Generate text using the LLM.
        
        Args:
            user_prompt: The main prompt/question
            system_prompt: Optional system prompt to set context
            temperature: Optional temperature override
            max_retries: Number of retry attempts on failure
            model: Optional model override for this specific request
            **kwargs: Additional arguments passed to Ollama
        
        Returns:
            str: Generated text response
        
        Raises:
            Exception: If all retries fail
        
        WHY RETRIES:
        - Network issues
        - Ollama server temporarily busy
        - Model loading delays
        
        EXAMPLE:
            response = llm.generate(
                system_prompt="You are a physics teacher",
                user_prompt="Explain gravity in simple terms",
                model="deepseek-coder:1.3b"  # Use specialized model
            )
        """
        
        # Use config temperature if not specified
        temp = temperature if temperature is not None else self.settings.ollama_temperature
        
        # Use specified model or fall back to instance default
        model_to_use = model if model is not None else self.model
        
        # Build messages format
        # WHY MESSAGES: Ollama uses chat format (system + user messages)
        messages = []
        
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        messages.append({
            "role": "user",
            "content": user_prompt
        })
        
        # Retry loop
        for attempt in range(max_retries):
            try:
                logger.info(f"📤 Sending request to LLM (attempt {attempt + 1}/{max_retries})")
                logger.debug(f"Model: {model_to_use}, Temperature: {temp}")
                
                # Make the request
                # WHY ollama.chat: Modern API for conversational format
                response = ollama.chat(
                    model=model_to_use,
                    messages=messages,
                    options={
                        "temperature": temp,
                        **kwargs  # Allow additional options
                    }
                )
                
                # Extract the response text
                # WHY ['message']['content']: Ollama's response structure
                result = response['message']['content']
                
                logger.info(f"✅ LLM response received ({len(result)} chars)")
                
                return result
                
            except Exception as e:
                logger.warning(f"⚠️  LLM request failed (attempt {attempt + 1}/{max_retries}): {e}")
                
                # If this was the last attempt, raise the error
                if attempt == max_retries - 1:
                    logger.error(f"❌ All {max_retries} attempts failed")
                    raise Exception(f"LLM generation failed after {max_retries} attempts: {e}")
                
                # Wait before retrying (exponential backoff)
                # WHY EXPONENTIAL BACKOFF: Give server time to recover
                wait_time = 2 ** attempt  # 1s, 2s, 4s, 8s...
                logger.info(f"⏳ Waiting {wait_time}s before retry...")
                time.sleep(wait_time)
    
    def generate_json(
        self,
        user_prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate JSON response from LLM.
        
        WHY THIS METHOD:
        - Agents need structured data (not free text)
        - JSON is easy to parse and validate
        - Ollama has built-in JSON mode
        
        Args:
            user_prompt: The main prompt
            system_prompt: Optional system prompt
            temperature: Optional temperature override
            **kwargs: Additional arguments
        
        Returns:
            dict: Parsed JSON response
        
        USAGE:
            result = llm.generate_json(
                system_prompt="You are a planner. Output JSON only.",
                user_prompt="Create a plan for teaching Pythagorean theorem"
            )
            print(result['scenes'])  # Access structured data
        """
        import json
        
        # Add JSON instruction to system prompt
        # WHY: Helps LLM understand we want JSON output
        json_instruction = "\n\nYou MUST respond with valid JSON only. No other text."
        
        if system_prompt:
            system_prompt += json_instruction
        else:
            system_prompt = "You are a helpful assistant." + json_instruction
        
        # Generate response
        response = self.generate(
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            format="json",  # Ollama's JSON mode
            **kwargs
        )
        
        # Parse JSON
        try:
            # Clean up response - LLMs often wrap JSON in markdown code blocks
            # WHY: LLMs return ```json ... ``` for readability, but this breaks JSON parsing
            cleaned_response = response.strip()
            
            # Remove markdown code blocks if present
            if cleaned_response.startswith("```"):
                # Find the first newline (after ```json or ```JSON)
                first_newline = cleaned_response.find('\n')
                # Find the last ``` 
                last_backticks = cleaned_response.rfind("```")
                
                if first_newline != -1 and last_backticks != -1:
                    # Extract content between first newline and last ```
                    cleaned_response = cleaned_response[first_newline + 1:last_backticks].strip()
                    logger.debug("🧹 Cleaned markdown code blocks from response")
            
            # Try to parse with strict=False to handle control characters
            # WHY: LLMs sometimes include unescaped newlines, tabs in strings
            # strict=False allows these control characters
            try:
                return json.loads(cleaned_response, strict=False)
            except json.JSONDecodeError:
                # If that fails, try to extract JSON from mixed content
                # WHY: Sometimes LLM adds text before/after JSON
                logger.debug("🔍 Attempting to extract JSON from mixed content...")
                
                # Look for JSON object pattern
                import re
                json_match = re.search(r'\{.*\}', cleaned_response, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                    return json.loads(json_str, strict=False)
                else:
                    raise
                    
        except json.JSONDecodeError as e:
            logger.error(f"❌ Failed to parse JSON response: {e}")
            logger.error(f"Response was: {response[:500]}...")
            
            # Save problematic response for debugging
            try:
                with open("llm_error_response.txt", "w") as f:
                    f.write(response)
                logger.error("💾 Full response saved to: llm_error_response.txt")
            except:
                pass
            
            raise Exception(f"LLM did not return valid JSON: {e}")
    
    def check_connection(self) -> bool:
        """
        Check if Ollama server is accessible.
        
        WHY:
        - Fail fast if Ollama isn't running
        - Better error messages
        - Health checks
        
        Returns:
            bool: True if connection successful
        """
        try:
            ollama.list()
            logger.info("✅ Ollama connection successful")
            return True
        except Exception as e:
            logger.error(f"❌ Ollama connection failed: {e}")
            return False
    
    def list_models(self) -> List[str]:
        """
        List available models.
        
        WHY:
        - Verify model is downloaded
        - Show available options
        - Debugging
        
        Returns:
            List[str]: List of model names
        """
        try:
            response = ollama.list()
            logger.debug(f"Raw Ollama response: {response}")
            
            # Handle different response structures
            if isinstance(response, dict):
                models_list = response.get('models', [])
            elif isinstance(response, list):
                models_list = response
            else:
                logger.error(f"Unexpected response type: {type(response)}")
                return []
            
            # Extract model names
            model_names = []
            for m in models_list:
                if isinstance(m, dict):
                    # Try different possible keys
                    name = m.get('name') or m.get('model') or m.get('id')
                    if name:
                        model_names.append(name)
                elif isinstance(m, str):
                    model_names.append(m)
            
            if model_names:
                logger.info(f"📦 Available models: {', '.join(model_names)}")
            else:
                logger.warning("⚠️  No models found in Ollama")
            
            return model_names
            
        except Exception as e:
            logger.error(f"❌ Failed to list models: {e}")
            import traceback
            logger.debug(traceback.format_exc())                                                                                                                                                                                                                                                                                                                                                                                                                                                        
            return []


# ============================================================
# EXAMPLE USAGE & TESTING
# ============================================================                                                                                                                                                                                               

if __name__ == "__main__":
    """
    Test the LLM service.
    
    RUN:
        python -m backend.services.llm
    """
    
    print("=" * 60)
    print("TESTING LLM SERVICE")
    print("=" * 60)
    
    # Initialize service
    llm = LLMService()
    
    # Test 1: Connection check
    print("\n🧪 Test 1: Connection Check")
    if not llm.check_connection():
        print("❌ Ollama not running. Start it with: ollama serve")
        exit(1)
    
    # Test 2: List models
    print("\n🧪 Test 2: List Models")
    models = llm.list_models()
    if not models:
        print("❌ No models found. Pull one with: ollama pull llama3.1:8b")
        exit(1)
    
    # Test 3: Simple generation
    print("\n🧪 Test 3: Simple Text Generation")
    response = llm.generate(
        system_prompt="You are a helpful math teacher.",
        user_prompt="Explain what 2+2 equals in one sentence."
    )
    print(f"Response: {response}")
    
    # Test 4: JSON generation
    print("\n🧪 Test 4: JSON Generation")
    json_response = llm.generate_json(
        system_prompt="You are a planner for educational videos.",
        user_prompt="""Create a simple plan for a video about addition.
        Return JSON with this structure:
        {
            "title": "video title",
            "scenes": [
                {"name": "scene name", "duration": 30}
            ]
        }"""
    )
    print(f"JSON Response: {json_response}")
    
    print("\n" + "=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)


# ============================================================
# KEY LEARNINGS
# ============================================================

"""
WHAT YOU LEARNED:

1. **Service Pattern**:
   - Encapsulates external dependencies (Ollama)
   - Provides clean interface for rest of app
   - Easy to test (can mock this class)

2. **Error Handling**:
   - Try-except blocks
   - Retry logic with exponential backoff
   - Meaningful error messages

3. **Logging**:
   - logger.info() for normal operations
   - logger.warning() for recoverable errors
   - logger.error() for failures
   - Helps debugging in production

4. **Type Hints**:
   - Optional[str] = can be string or None
   - Dict[str, Any] = dictionary with string keys
   - Helps IDE autocomplete and catches bugs

5. **Ollama API**:
   - ollama.chat() for conversational format
   - Messages = list of {role, content}
   - format="json" for structured output

NEXT STEPS:
- Use this service in agents
- Add more methods as needed (streaming, embeddings)
- Add caching for repeated prompts
"""
