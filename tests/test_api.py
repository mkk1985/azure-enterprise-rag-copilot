import unittest
try:
    from fastapi.testclient import TestClient
    from rag_copilot.api import app
except ImportError:
    TestClient = None

@unittest.skipIf(TestClient is None, "Optional API extra is not installed")
class ApiTests(unittest.TestCase):
    def test_health(self):
        self.assertEqual(TestClient(app).get("/health").json()["status"], "ok")
    def test_role_is_not_accepted(self):
        client = TestClient(app)
        response = client.post("/ask", json={"question":"settlement escalation", "group":"operations"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(client.post("/ask", json={"question":"settlement escalation"}).json()["status"], "abstained")
