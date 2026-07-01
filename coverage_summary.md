Coverage not measured.

Reason:

The test environment lacks a running PostgreSQL instance with the pgvector extension installed. The automated test suite `tests/validation/*.py` is fully configured with `pytest-asyncio` against the live `IngestionService` and `RetrievalService` pipelines, but execution aborts immediately upon SQLAlchemy attempting to establish the async connection pool to the missing DB socket.

No estimated or projected values were produced.
