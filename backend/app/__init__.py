"""ShopEasy RAG Customer Support Backend."""

import os

# Avoid OpenMP duplicate-library/DLL initialization issues on Windows between PyTorch and FAISS.
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

try:
    import faiss  # noqa: F401
except ImportError:
    pass
