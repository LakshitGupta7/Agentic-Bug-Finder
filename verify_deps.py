try:
    import llama_index
    import fastmcp
    import transformers
    import torch
    import sentence_transformers
    import huggingface_hub
    import asyncio
    print("Verification SUCCESS: All dependencies are importable.")
except ImportError as e:
    print(f"Verification FAILED: {e}")
except Exception as e:
    print(f"An unexpected error occurred: {e}")
