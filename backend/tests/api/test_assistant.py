import pytest
from imports.cghs_pmjay_importer import seed_specialties_and_services


@pytest.fixture(autouse=True)
def setup_services(db_session):
    seed_specialties_and_services(db_session)


def test_assistant_english_symptom_suggests_specialty(client):
    res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "I have severe knee pain and trouble walking for two weeks", "language": "en"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_emergency"] is False
    assert data["suggested_specialty_code"] == "orthopedics"
    assert "Orthopedics" in data["reply"]
    assert "Find" in data["action_button_label"]


def test_assistant_hindi_symptom_suggests_specialty(client):
    res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "मेरे घुटने में बहुत दर्द है और सूजन है", "language": "hi"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_emergency"] is False
    assert data["suggested_specialty_code"] == "orthopedics"
    assert "हड्डी" in data["reply"] or "ऑर्थोपेडिक्स" in data["reply"]


def test_assistant_unclear_input_triggers_clarification(client):
    res = client.post(
        "/api/v1/assistant/chat",
        json={"message": "kuch ajeeb lag raha hai", "language": "hi"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["needs_clarification"] is True
    assert "clarify" in data["reply"].lower() or "जानकारी" in data["reply"]


def test_assistant_emergency_escalation_bypasses_planning(client):
    res = client.post(
        "/api/v1/assistant/chat",
        json={
            "message": "Patient has severe sudden chest pain, difficulty breathing, sweating heavily",
            "language": "en",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_emergency"] is True
    assert "112" in data["reply"]
    assert "108" in data["reply"]
    assert "Emergency" in data["action_button_label"]
