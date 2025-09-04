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
    
    # Replace hardcoded date with current date
    current_date = datetime.now().strftime("%B %d, %Y")
    writing_guidelines = writing_guidelines.replace(
        "Today's date: September 4, 2025", 
        f"Today's date: {current_date}"
    )
    
    # Format as XML for prompt injection
    formatted_guidelines = f"""<business-context>
{business_context}
</business-context>

<writing-guidelines>
{writing_guidelines}
</writing-guidelines>"""
    
    return formatted_guidelines