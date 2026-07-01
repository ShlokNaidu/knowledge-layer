import os
import glob
import re

tests_dir = r"c:\Users\user\Desktop\knowledge\tests\validation"
pattern = re.compile(
r"""    retriever = RetrievalService\(
        uow=uow,
        retrieval_factory=RetrievalFactory\(\),
        reranker=CrossEncoderReranker\(\),
        expander=RelationshipExpander\(uow\.relationships, uow\.documents\),
        formatter=PromptFormatter\(\)
    \)""", re.MULTILINE)

replacement = """    retriever = RetrievalService(
        rel_repo=uow.relationships,
        doc_repo=uow.documents,
        embedding_provider=None
    )"""

for file_path in glob.glob(os.path.join(tests_dir, "test_*.py")):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    new_content = pattern.sub(replacement, content)
    
    if new_content != content:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        print(f"Fixed {file_path}")
