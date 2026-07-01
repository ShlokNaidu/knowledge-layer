# Knowledge Service Demo UI (RAG Visualization)

This is a developer-focused demonstration dashboard that visualizes the end-to-end execution of the Knowledge Service Retrieval-Augmented Generation (RAG) pipeline.

## Features
- **Plug-and-Play**: Consumes only the public REST APIs. Zero backend code.
- **Developer Mode**: Toggle to expose raw retrieval candidates, pipeline latencies, and intermediate stages.
- **Hybrid Search Visualization**: Visually separates Dense, Sparse, and Reranked chunk results.
- **Local Document Extraction**: Uses `pdfjs-dist` to parse PDFs in the browser before sending standard JSON to the backend `/ingest` API.

## Requirements
- The backend Knowledge Service must be running (usually on `localhost:8000`).

## Installation

```bash
cd ui-demo
npm install
```

## Configuration

Copy the example environment file:
```bash
cp .env.example .env
```
Ensure `VITE_API_URL` points to your running backend (default is `http://localhost:8000/api/v1/knowledge`).

## Running the Demo

```bash
npm run dev
```

Open `http://localhost:5173` in your browser.

## Demo Workflow
1. Use the **Left Panel** to upload a document from the `demo/` folder (e.g. `demo/contract.txt`).
2. Watch the **System Stats** update to reflect the newly embedded chunks and documents.
3. Turn on **Developer Mode** in the top right header.
4. Type a question into the **Chat Box**.
5. Watch the **Pipeline Visualization** at the bottom light up as stages complete and latencies are recorded.
6. Inspect the raw text chunks retrieved by the Dense/Sparse systems in the **Right Panel**.
7. Observe the **Final Assembled Context** returned to the chat box.
