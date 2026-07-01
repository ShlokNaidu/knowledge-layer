class QueryRewriter:
    def rewrite(self, query: str) -> str:
        """
        Deterministically normalizes and expands a search query to improve dense and sparse retrieval.
        No LLM calls are made here.
        """
        # Lowercase and strip
        query = query.lower().strip()
        
        # Simple hardcoded expansion mapping for common tech terms
        expansions = {
            "redis": "redis persistence storage cache",
            "k8s": "k8s kubernetes container orchestration",
            "postgres": "postgres postgresql database rdbms sql",
            "db": "db database storage",
            "auth": "auth authentication authorization security oauth jwt"
        }
        
        tokens = query.split()
        expanded_tokens = []
        for t in tokens:
            if t in expansions:
                expanded_tokens.append(expansions[t])
            else:
                expanded_tokens.append(t)
                
        return " ".join(expanded_tokens)
