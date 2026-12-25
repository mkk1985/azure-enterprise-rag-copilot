import unittest
from rag_copilot.core import Copilot, LocalRetriever, ExtractiveAnswerer, Answer, Document, GraphRetriever, GraphExtractiveAnswerer
from rag_copilot.azure_adapters import AzureSearchRetriever, AzureOpenAIAnswerer, endpoint

class RagTests(unittest.TestCase):
    def setUp(self):
        self.app = Copilot(LocalRetriever(), ExtractiveAnswerer())

    def test_authorized_evidence(self):
        answer = self.app.ask("settlement escalation", ("operations",))
        self.assertEqual(answer.status, "answered")
        self.assertIn("POL-001", answer.citations)

    def test_forbidden_evidence_not_retrieved(self):
        result = self.app.ask("settlement escalation", ("service",))
        self.assertEqual(result.status, "abstained")
        self.assertEqual(result.citations, ())

    def test_unknown_question_abstains(self):
        self.assertEqual(self.app.ask("neutron star").status, "abstained")

    def test_public_document(self):
        self.assertEqual(self.app.ask("data classification").citations, ("POL-003",))

    def test_untrusted_group_rejected(self):
        with self.assertRaises(ValueError):
            self.app.ask("settlement", ("admin",))

    def test_untrusted_retriever_fails_closed(self):
        class BadRetriever:
            def retrieve(self, *args):
                return [Document("SECRET", "hidden", "private", ("operations",))]
        result = Copilot(BadRetriever(), ExtractiveAnswerer()).ask("hidden")
        self.assertEqual(result.status, "abstained")

    def test_hallucinated_citation_is_rejected(self):
        class BadAnswerer:
            def generate(self, *args):
                return Answer("invented", ("FAKE",), "answered")
        self.assertEqual(Copilot(LocalRetriever(), BadAnswerer()).ask("classification").status, "abstained")

    def test_search_uses_filter(self):
        calls=[]
        def fake(url, body, scope, cred):
            calls.append((url, body, scope))
            return {"value": []}
        retriever=AzureSearchRetriever("https://sample.search.windows.net", "demo-index", object(), fake)
        retriever.retrieve("settlement", {"operations"}, 3)
        self.assertIn("g eq 'operations'", calls[0][1]["filter"])
        self.assertIn("g eq 'public'", calls[0][1]["filter"])
        self.assertNotIn("service", calls[0][1]["filter"])

    def test_model_malformed_json_abstains(self):
        model=AzureOpenAIAnswerer("https://sample.openai.azure.com", "deployment", object(),
            lambda *args: {"choices":[{"message":{"content":"not json"}}]})
        self.assertEqual(model.generate("q", []).status, "abstained")

    def test_endpoint_rejects_non_azure(self):
        with self.assertRaises(ValueError):
            endpoint("https://example.com", ".openai.azure.com")

    def test_graph_returns_related_evidence(self):
        result=Copilot(GraphRetriever(), GraphExtractiveAnswerer()).ask("settlement escalation",("operations",))
        self.assertIn("POL-001", result.citations)
        self.assertIn("POL-005", result.citations)

    def test_graph_cannot_traverse_into_forbidden_documents(self):
        result=Copilot(GraphRetriever(), GraphExtractiveAnswerer()).ask("data classification",("public",))
        self.assertEqual(result.citations, ("POL-003",))

    def test_question_limit(self):
        with self.assertRaises(ValueError):
            self.app.ask("x" * 501)

if __name__ == "__main__":
    unittest.main()
