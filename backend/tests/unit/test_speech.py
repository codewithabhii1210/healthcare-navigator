from app.services.speech_normalizer import (
    normalize_spoken_amount,
    normalize_identifier_with_leading_zeros,
)


def test_amount_normalization_hindi():
    assert normalize_spoken_amount("तीस हज़ार रुपये") == 30000
    assert normalize_spoken_amount("चौबीस हज़ार") == 24000
    assert normalize_spoken_amount("दो लाख रुपये") == 200000
    assert normalize_spoken_amount("पचास हज़ार") == 50000
    assert normalize_spoken_amount("एक लाख पच्चीस हज़ार") == 125000


def test_amount_normalization_english():
    assert normalize_spoken_amount("thirty thousand rupees") == 30000
    assert normalize_spoken_amount("twenty four thousand") == 24000
    assert normalize_spoken_amount("two lakh") == 200000
    assert normalize_spoken_amount("fifty thousand") == 50000


def test_leading_zero_preservation():
    assert normalize_identifier_with_leading_zeros("शून्य नौ आठ सात") == "0987"
    assert normalize_identifier_with_leading_zeros("zero nine eight seven six") == "09876"


def test_speech_providers_endpoint(client):
    res = client.get("/api/v1/speech/providers")
    assert res.status_code == 200
    data = res.json()
    assert data["primary"] == "browser-web-speech"
    assert data["fallback"] == "vosk-local"
    assert "hi-IN" in data["supported_languages"]


def test_speech_transcribe_endpoint_amount(client):
    res = client.post(
        "/api/v1/speech/transcribe",
        json={
            "text": "तीस हज़ार रुपये",
            "field_type": "amount",
            "language": "hi-IN",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["transcript"] == "तीस हज़ार रुपये"
    assert data["normalized"] == "30000"
    assert data["amount_rupees"] == 30000


def test_speech_transcribe_endpoint_identifier(client):
    res = client.post(
        "/api/v1/speech/transcribe",
        json={
            "text": "शून्य नौ आठ सात",
            "field_type": "identifier",
            "language": "hi-IN",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["normalized"] == "0987"
