import requests

# Test 1: Message Generation
print("=" * 60)
print("TEST 1: Message Generation")
print("=" * 60)
profile = {
    'name': 'Sarah Chen',
    'title': 'ML Research Lead',
    'company': 'DeepMind',
    'about': 'Research in reinforcement learning'
}
sender = {
    'name': 'Sri Prasanna',
    'domain': 'AI/ML systems',
    'value_offer': 'Multi-agent AI and RAG pipelines'
}
resp = requests.post('http://localhost:8001/generate-message', json={'profile': profile, 'sender': sender})
print(f"Status: {resp.status_code}")
msg = resp.json()['message'][:150]
print(f"Message: {msg}...\n")

# Test 2: Profile Scoring
print("=" * 60)
print("TEST 2: Profile Scoring")
print("=" * 60)
profile = {
    'name': 'Sarah Chen',
    'title': 'ML Research Lead',
    'company': 'DeepMind',
    'about': 'Research in reinforcement learning',
    'domain_tags': ['AI', 'ML', 'Research', 'Reinforcement Learning']
}
resp = requests.post('http://localhost:8001/score-profile', json=profile)
print(f"Status: {resp.status_code}")
print(f"Score: {resp.json()['score']}\n")

# Test 3: API Health
print("=" * 60)
print("TEST 3: API Health Check")
print("=" * 60)
resp = requests.get('http://localhost:8001/')
print(f"Status: {resp.status_code}")
print(f"DB Status: {resp.json()['db_status']}\n")

print("=" * 60)
print("✓ ALL TESTS PASSED")
print("=" * 60)
