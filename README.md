# Agentic Bug Finder 🛡️

An intelligent, agent-based bug detection and explanation system that leverages Large Language Models (LLMs) and Model Context Protocol (MCP) for retrieval-augmented analysis.

## 🚀 Overview

The **Agentic Bug Finder** is designed to identify potential bugs in code samples and provide detailed explanations for them. It uses a hybrid approach:
1.  **Detection**: Analyzes code snippets to find suspicious lines and potential bug types.
2.  **Retrieval-Augmented Reranking**: Uses an MCP-based retriever to fetch relevant documentation or examples, reranking detections based on similarity scores.
3.  **Explanation**: Generates human-readable explanations by combining detection results with retrieved context.

## 📂 Project Structure

```text
Agentic-Bug-Finder/
├── code/                   # Core detection and logic
│   ├── detector.py         # Bug detection engine
│   ├── retriever.py        # logic for MCP communication
│   ├── explainer.py        # Explanation generation logic
│   └── main.py             # Main entry point for processing samples
├── server/                 # MCP Server implementation
│   ├── mcp_server.py       # FastMCP server with search tools
│   ├── embedding_model/    # Local vector embedding model (BGE)
│   └── storage/            # LlamaIndex vector store persistence
├── samples.csv             # Input file containing code samples to analyze
├── output.csv              # Generated results (Bug Line, Explanation)
├── requirements.txt        # Python dependencies
└── Agentic Bug Hunter.pptm # Project presentation/documentation
```

## 🛠️ Key Components

### 1. Detector (`code/detector.py`)
Identifies candidate bug lines and types within a given code block and context.

### 2. MCP Server (`server/mcp_server.py`)
A `FastMCP` server that provides:
-   **Vector Search**: Uses LlamaIndex and `BAAI/bge-base-en-v1.5` for semantic retrieval across local documentation.
-   **Utility Tools**: Includes basic calculation and file listing tools.

### 3. Retriever (`code/retriever.py`)
Acts as the client for the MCP server, querying the `search_documents` tool to enrich bug detections with external knowledge.

### 4. Explainer (`code/explainer.py`)
Synthesizes the final output, merging the suspicious code lines with insights retrieved from the vector store.

## ⚙️ Setup and Installation

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Download Embedding Model**:
    The server will automatically download the `BAAI/bge-base-en-v1.5` model to `server/embedding_model/` on its first run if it's not present.

## 🏃 How to Run

1.  **Start the MCP Server**:
    ```bash
    python server/mcp_server.py
    ```

2.  **Run the Main Script**:
    In a separate terminal, execute the detection pipeline:
    ```bash
    python code/main.py
    ```

The results will be saved to `output.csv`.
