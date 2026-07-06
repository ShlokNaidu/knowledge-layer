import os
from typing import List, Dict, Any

class PromptBuilder:
    """
    Constructs prompts from templates, conversation history, retrieved context, and the user query.
    Reuses the existing context assembly formatter implicitly (since the prompt already has assembled context).
    """
    def __init__(self):
        self.template_dir = os.path.join(os.path.dirname(__file__), "prompt_templates")
        
    def _load_template(self, template_name: str) -> str:
        path = os.path.join(self.template_dir, template_name)
        if not os.path.exists(path):
            # Fallback to qa.md
            path = os.path.join(self.template_dir, "qa.md")
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
            
    def build_system_prompt(self, template_name: str, context: str) -> str:
        """
        Builds the system instruction incorporating the retrieved context.
        """
        template = self._load_template(template_name)
        return template.replace("{{CONTEXT}}", context)
        
    def build_user_prompt(self, query: str, history: List[Dict[str, Any]]) -> str:
        """
        Combines history and the current query into the user prompt payload.
        """
        prompt = ""
        if history:
            prompt += "Conversation History:\n"
            for msg in history:
                role = msg["role"].upper()
                prompt += f"{role}: {msg['content']}\n"
            prompt += "\n"
            
        prompt += f"Current User Query: {query}"
        return prompt
