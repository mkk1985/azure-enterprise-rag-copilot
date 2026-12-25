# Azure Enterprise RAG Copilot

[![CI](https://github.com/mkk1985/azure-enterprise-rag-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/mkk1985/azure-enterprise-rag-copilot/actions/workflows/ci.yml)

**Kalyan Maruvada | Azure GenAI Architecture Portfolio**

An independent, runnable prototype for a permission-aware enterprise knowledge assistant. The sample uses fictional investment-operations and customer-service policies, not employer data. It demonstrates retrieval-augmented generation, role-filtered evidence, citations, abstention, and Azure keyless authentication.

## Architecture

```mermaid
flowchart LR
  Q[Question + trusted caller groups] --> C[Copilot]
  C --> R{Retrieval adapter}
  R --> L[Local keyword / one-hop graph corpus]
  R --> S[Azure AI Search]
  L --> F[ACL recheck]
  S --> F
  F --> G{Answer adapter}
  G --> E[Extractive demo]
  G --> M[Azure OpenAI]
  E --> V[Citation validator]
  M --> V
  V --> A[Answer or abstain]
```

## Run offline (Python 3.11+; no paid resources)

```bash
python -m rag_copilot "settlement escalation" --group operations
python -m rag_copilot "settlement escalation" --group service
python -m rag_copilot "settlement escalation" --group operations --mode graph
python -m unittest discover -s tests -v
```

The first command returns a synthetic source citation; the second abstains. The third command adds one-hop relationships between authorized synthetic documents. Offline retrieval uses lexical overlap or a curated graph and extractive output, not an LLM. Group flags are trusted operator inputs for this local demo, **not** authentication.

Optional, public-data-only HTTP demo:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[api]'
uvicorn rag_copilot.api:app --host 127.0.0.1 --port 8000
# in another terminal:
curl -s -X POST http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"question":"data classification"}'
```

The HTTP demo deliberately has no authentication and never accepts caller-supplied group permissions. Keep it local or isolated; do not expose it as a production service.

## Azure integration (optional, sandbox only)

1. Provision an Azure AI Search service with RBAC and an Azure OpenAI model deployment that supports JSON-object responses. Grant the **bootstrap operator** Search Service Contributor and Search Index Data Contributor; grant the **runtime identity** Search Index Data Reader and Cognitive Services OpenAI User at the narrowest supported scope.
2. Install `pip install -e '.[azure]'` and authenticate to the sandbox using Azure CLI; use a managed identity with `AZURE_AUTH_MODE=managed_identity` in Azure. No API key is used.
3. Set `AZURE_SEARCH_ENDPOINT=https://<name>.search.windows.net`, `AZURE_SEARCH_INDEX=portfolio-synthetic-rag`, `AZURE_OPENAI_ENDPOINT=https://<name>.openai.azure.com`, and `AZURE_OPENAI_DEPLOYMENT=<deployed-model-name>`.
4. On a dedicated demo Search service, run `CONFIRM_SYNTHETIC_INDEX=YES python -m scripts.bootstrap_search`. This creates or updates the named synthetic index and upserts sample documents. It does not create Azure resources.
5. Run `python -m rag_copilot "settlement escalation" --group operations --mode azure`. Azure calls cost money; no live Azure execution is claimed. If Azure returns a malformed model response or unknown citations, the application abstains; service errors fail explicitly.

## Engineering decisions and boundaries

- Access filtering happens during retrieval and again before generation. Missing ACLs fail closed. Real user identity/group claims must be verified by an authenticated API, then mapped server-side to entitlements.
- Graph mode traverses local curated relationships; a possible enterprise implementation would use Cosmos DB Gremlin with entitlement-aware traversal, but that service is not implemented here. The Azure Search adapter uses keyword search, not vector/hybrid ranking; extend with embeddings and benchmark recall before adding hybrid retrieval.
- Model context is bounded; untrusted excerpts cannot grant tool permissions. Citation validation checks membership, not semantic correctness. Evaluate faithfulness, retrieval recall and denial behavior before deployment.
- Azure REST endpoints accept public-Azure domain suffixes and HTTPS only; token acquisition is delegated to Azure Identity. HTTP redirects are not followed.
- This project is a synthetic learning implementation, not a production security certification. See [architecture decisions](docs/architecture.md), [evaluation plan](docs/evaluation.md), and [security policy](SECURITY.md).

## Portfolio relevance

Enterprise GenAI Architect | Azure OpenAI | Azure AI Search | RAG | Entra ID | API design | AI governance | automated testing.

## Automated release evaluations

The automated release gate runs `python -m evals.run` against 12 labeled synthetic RAG cases, covering citations, entitlement checks, abstention, obvious prompt override patterns and credential-shaped input. Heuristic matching is intentionally limited; see [evaluation suite](evals/README.md).

See [validation status](VALIDATION.md) for the executed baseline and limitations.
