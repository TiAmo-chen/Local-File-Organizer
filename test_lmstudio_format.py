import requests
import json


def test_completions():
    """测试 /v1/completions 端点"""
    url = "http://localhost:1234/v1/completions"

    payload = {
        "prompt": "Say hello",
        "max_tokens": 50,
        "temperature": 0.7
    }

    print("Testing /v1/completions...")
    print(f"Payload: {json.dumps(payload, indent=2)}")

    try:
        response = requests.post(url, json=payload, timeout=130)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")

    except Exception as e:
        print(f"Error: {e}")


def test_chat_completions():
    """测试 /v1/chat/completions 端点"""
    url = "http://localhost:1234/v1/chat/completions"

    payload = {
        "messages": [
            {"role": "user", "content": "Say hello"}
        ],
        "max_tokens": 50,
        "temperature": 0.7
    }

    print("\n" + "=" * 50)
    print("Testing /v1/chat/completions...")
    print(f"Payload: {json.dumps(payload, indent=2)}")

    try:
        response = requests.post(url, json=payload, timeout=120)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    test_completions()
    test_chat_completions()