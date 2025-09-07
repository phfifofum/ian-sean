"""Brand Guidelines Loader for News Agents"""

import os
from pathlib import Path
from datetime import datetime

def load_brand_guidelines() -> str:
    """Load brand guidelines and format as XML for prompt injection"""
    
    guidelines_dir = Path(__file__).parent
    
    # Load business context
    business_context_path = guidelines_dir / "business_context.md"
    with open(business_context_path, 'r') as f:
        business_context = f.read().strip()
    
    # Load writing guidelines  
    writing_guidelines_path = guidelines_dir / "writing_guidelines.md"
    with open(writing_guidelines_path, 'r') as f:
        writing_guidelines = f.read().strip()
    
    # Load prompt enforcement rules
    enforcement_path = guidelines_dir / "prompt_enforcement.md" 
    with open(enforcement_path, 'r') as f:
        prompt_enforcement = f.read().strip()
    
    # Get current date for dynamic injection
    current_date = datetime.now().strftime("%B %d, %Y")
    
    # Format as XML for prompt injection with dynamic date context
    formatted_guidelines = f"""<business-context>
{business_context}
</business-context>

<writing-guidelines>
{writing_guidelines}

## CURRENT DATE CONTEXT
- Today's date: {current_date}
- Make anything timely related to {current_date}. When referencing "today," "this week," "recent," "last 24 hours," or any time-sensitive information, base it on {current_date}
</writing-guidelines>

<prompt-enforcement>
{prompt_enforcement}
</prompt-enforcement>"""
    
    return formatted_guidelines