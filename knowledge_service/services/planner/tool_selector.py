class ToolSelector:
    """
    Selects the logical tool to fulfill the intent.
    """
    def select(self, intent: str) -> str:
        if intent in ["SUMMARY"]:
            return "SummarizationTool"
        elif intent in ["COMPARE"]:
            return "ComparisonTool"
        return "RetrieverTool"
