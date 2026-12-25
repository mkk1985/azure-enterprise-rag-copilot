# Architecture decisions

| Decision | Rationale | Trade-off |
|---|---|---|
| Retrieve with ACL filters and re-check locally | Do not put inaccessible content into LLM context | Requires trustworthy group mapping and index metadata |
| Use explicit provider interfaces | Offline tests run without Azure; production adapters replace local ones | Offline retrieval does not represent LLM quality |
| Abstain on absent/invalid evidence | Prevent unverified citations from being rendered | A valid citation does not prove the claim |
| Keyless Azure identity | Avoid copying long-lived API keys | RBAC, private network, and operator/device identity require deliberate configuration |

Graph retrieval: the local graph seeds on lexical matches, then expands only directly related authorized nodes up to the context limit. This demonstrates relationship-aware retrieval without claiming to run a Cosmos DB graph. An enterprise Gremlin extension would enforce authorization per node and edge.

Production design: Entra-authenticated client -> API Management -> internal Container Apps service -> Azure AI Search / approved model. Use per-user authorization (not caller flags), managed identities, private endpoints where required, quotas, telemetry with redaction, model versioning, and a documented human fallback. Scope model and data-plane access separately. The sample does not implement that full boundary.

Documentation: [Azure OpenAI v1](https://learn.microsoft.com/en-us/azure/ai-foundry/foundry-models/how-to/use-chat-completions), [Azure Search security](https://learn.microsoft.com/en-us/azure/search/search-security-best-practices), [Foundry evaluation](https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-overview).
