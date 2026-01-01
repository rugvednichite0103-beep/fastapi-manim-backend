"""
LLM Service for Manim code generation using LangChain.
Includes LangSmith tracing integration.
"""
import os
from typing import Optional, List
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableConfig
from config import get_settings
from models import ManimCodeOutput
from storage import Example


# Initialize settings
settings = get_settings()

# Configure environment for LangChain tracing
os.environ["OPENAI_API_KEY"] = settings.openai_api_key

if settings.langchain_tracing_v2:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    if settings.langchain_api_key:
        os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project


# System prompt for Manim code generation
SYSTEM_PROMPT = """You are an expert Manim Community Edition animation developer.
Your task is to generate complete, runnable Manim code based on user descriptions.

IMPORTANT GUIDELINES:
1. Always produce a full runnable Manim script inside the code field.
2. Use the scene class name: GeneratedScene.
3. Do not add explanations or commentary — only provide the code content.
4. Ensure all animations are smooth and visually appealing.
5. Use appropriate colors, positioning, and timing.
6. Handle edge cases gracefully.
7. The code should be compatible with Manim Community Edition (manim-ce).

DIAGRAM TYPE CONSIDERATIONS:
- flowchart: Use boxes, arrows, and clear flow direction
- sequence: Show step-by-step progression with timing
- architecture: Use layered components with connections
- generic: Use appropriate visualization based on content
"""

FEEDBACK_PROMPT = """You are modifying existing Manim code based on user feedback.

CURRENT CODE:
```python
{current_code}
```

USER FEEDBACK:
{feedback}

Modify the code to address the user's feedback while maintaining:
1. Code quality and best practices
2. Smooth animations
3. Visual appeal
4. Compatibility with Manim Community Edition

Generate the complete updated code."""


def _build_few_shot_prompt(examples: List[Example]) -> str:
    """Build few-shot examples section of the prompt."""
    if not examples:
        return ""
    
    examples_text = "\n\nFEW-SHOT EXAMPLES:\n"
    for i, ex in enumerate(examples, 1):
        examples_text += f"""
--- Example {i} ---
Input: {ex.input_text}
Code:
```python
{ex.manim_code}
```
"""
    return examples_text


# Valid OpenAI models that can be used
VALID_OPENAI_MODELS = [
    "gpt-4o", "gpt-4o-mini", "gpt-4", "gpt-4-turbo", "gpt-4-turbo-preview",
    "gpt-3.5-turbo", "gpt-3.5-turbo-16k", "o1", "o1-mini", "o1-preview"
]

# Fallback model when an invalid model is specified
FALLBACK_MODEL = "gpt-4o"


def get_llm(model: Optional[str] = None, provider: Optional[str] = None):
    """Initialize LLM with specified or default model."""
    model_name = model or settings.default_model
    model_provider = provider or settings.default_provider
    
    # Validate model name for OpenAI provider
    if model_provider == "openai" and model_name not in VALID_OPENAI_MODELS:
        print(f"Warning: Invalid model '{model_name}'. Falling back to '{FALLBACK_MODEL}'")
        model_name = FALLBACK_MODEL
    
    return init_chat_model(
        model_name,
        model_provider=model_provider,
        temperature=0.0
    )


async def generate_manim_code(
    input_text: str,
    diagram_type: Optional[str] = None,
    examples: Optional[List[Example]] = None,
    model: Optional[str] = None,
    provider: Optional[str] = None,
    run_name: Optional[str] = None
) -> Optional[ManimCodeOutput]:
    """
    Generate Manim code from a text description.
    
    Args:
        input_text: User's description of the animation
        diagram_type: Type of diagram (flowchart, sequence, etc.)
        examples: Few-shot examples for conditioning
        model: LLM model to use
        provider: LLM provider
        run_name: Name for LangSmith tracing
    
    Returns:
        ManimCodeOutput with generated code, or None on error
    """
    try:
        llm = get_llm(model, provider)
        structured_llm = llm.with_structured_output(ManimCodeOutput)
        
        # Build system prompt with diagram type context
        system_content = SYSTEM_PROMPT
        if diagram_type:
            system_content += f"\n\nDIAGRAM TYPE: {diagram_type}"
        
        # Add few-shot examples
        if examples:
            system_content += _build_few_shot_prompt(examples)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_content),
            ("human", "{user_prompt}"),
        ])
        
        chain = prompt | structured_llm
        
        # Configure tracing
        config = RunnableConfig(
            run_name=run_name or "generate_manim_code",
            tags=["manim", "generation", diagram_type or "generic"]
        )
        
        result = await chain.ainvoke({"user_prompt": input_text}, config=config)
        return result
        
    except Exception as e:
        print(f"Error generating Manim code: {e}")
        return None


async def refine_manim_code(
    current_code: str,
    feedback: str,
    input_text: str,
    model: Optional[str] = None,
    provider: Optional[str] = None,
    run_name: Optional[str] = None
) -> Optional[ManimCodeOutput]:
    """
    Refine existing Manim code based on user feedback.
    
    Args:
        current_code: The existing Manim code to modify
        feedback: User's feedback/instructions for modification
        input_text: Original input description
        model: LLM model to use
        provider: LLM provider
        run_name: Name for LangSmith tracing
    
    Returns:
        ManimCodeOutput with refined code, or None on error
    """
    try:
        llm = get_llm(model, provider)
        structured_llm = llm.with_structured_output(ManimCodeOutput)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", FEEDBACK_PROMPT),
            ("human", "Original request: {original_request}\n\nPlease apply the feedback and generate the updated code."),
        ])
        
        chain = prompt | structured_llm
        
        # Configure tracing
        config = RunnableConfig(
            run_name=run_name or "refine_manim_code",
            tags=["manim", "refinement"]
        )
        
        result = await chain.ainvoke({
            "current_code": current_code,
            "feedback": feedback,
            "original_request": input_text
        }, config=config)
        return result
        
    except Exception as e:
        print(f"Error refining Manim code: {e}")
        return None
