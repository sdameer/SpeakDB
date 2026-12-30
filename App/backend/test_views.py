from fastapi.testclient import TestClient
import views

client = TestClient(views.ap)


def test_get_all_tables():
    response = client.get("/all-tables")

    assert response.status_code == 200
    assert "response" in response.json()

# def test_ai_agent():
#  only for local -> becuse no env in ubunti machine
#     response = client.post("/ask", params={"query": "HI"})

#     assert response.status_code == 200
#     assert "response" in response.json()
    
def test_home():
    response = client.get("/")
    
    assert response.status_code == 200
    
def test_ai_page():
    response = client.get("/app")
    
    assert response.status_code == 200
    