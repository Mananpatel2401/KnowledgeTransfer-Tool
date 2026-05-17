# Rule: Python Code Style and Engineering Excellence Guide

## Architectural Mandates
1. **Asynchronous Framework**: Implement all network-facing endpoints asynchronously using FastAPI, `httpx.AsyncClient`, and `uvicorn`.
2. **Explicit Type Hints**: All function signatures must contain explicit type declarations for parameters and return types using standard PEP 484 typings.
3. **Data Modeling**: Enforce validation using strict Pydantic v2 schemas for all API payloads and internal data transfers.

## Code Standards
- **Style Compliance**: Write PEP 8 compliant Python code.
- **Docstrings**: Provide structured Sphinx/Google style docstrings for every class, module, and method explaining inputs, outputs, and raised exceptions.
- **Robust Exception Handling**: Avoid generic `except Exception` blocks. Capture distinct exceptions and return clean, standard HTTP error responses.
- **Log Management**: Avoid raw `print` statements. Implement structured json-logging using Python’s standard `logging` library.