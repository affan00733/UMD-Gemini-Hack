import os, time, json, uuid, requests

BASE = os.getenv('E2E_BACKEND_URL', 'http://127.0.0.1:8000')

def assert_ok(resp):
    if resp.status_code != 200:
        raise AssertionError(f"HTTP {resp.status_code}: {resp.text[:200]}")


def test_health():
    r = requests.get(f"{BASE}/health", timeout=10)
    assert_ok(r)
    assert r.json().get('ok') is True


def test_single_turn():
    payload = {
        "history": [{"role": "user", "content": "Severe exertional chest pain radiating to jaw"}],
        "locale": "en",
        "profile": {"demographics": {"age": 55, "sex": "female"}}
    }
    r = requests.post(f"{BASE}/triage", json=payload, timeout=60)
    assert_ok(r)
    data = r.json()
    plan = data['artifacts']['plan']
    assert plan['urgency'] in {"call-emergency","urgent","routine","self-care"}
    assert isinstance(plan.get('differential', []), list)


def test_multi_turn():
    # create session
    r = requests.post(f"{BASE}/session", json={"user_id": "e2e-user"}, timeout=10)
    assert_ok(r)
    sid = r.json()['session_id']
    # turn 1
    r1 = requests.post(f"{BASE}/turn", json={"session_id": sid, "message": "I feel off"}, timeout=60)
    assert_ok(r1)
    data1 = r1.json()
    fq1 = data1['artifacts']['symptoms'].get('followup_questions', [])
    # answer follow-up if present
    if fq1:
        r2 = requests.post(f"{BASE}/turn", json={"session_id": sid, "message": "Started today, mild fever"}, timeout=60)
        assert_ok(r2)
        data2 = r2.json()
        plan2 = data2['artifacts']['plan']
        assert plan2['urgency'] in {"call-emergency","urgent","routine","self-care"}

if __name__ == '__main__':
    # rudimentary runner
    for fn in [test_health, test_single_turn, test_multi_turn]:
        print(f"[E2E] Running {fn.__name__}")
        fn()
    print("[E2E] All basic tests passed")

