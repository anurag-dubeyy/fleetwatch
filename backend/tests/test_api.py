HEADERS = {'X-API-Key': 'test-key'}
GOOD = {'host': 'srv-1', 'cpu': 10, 'ram': 20, 'disk': 30}


def test_health(client):
    r = client.get('/health')
    assert r.status_code == 200
    assert r.json() == {'status': 'ok'}


def test_ingest_requires_key(client):
    assert client.post('/ingest', json=GOOD).status_code == 401


def test_ingest_wrong_key(client):
    r = client.post('/ingest', json=GOOD, headers={'X-API-Key': 'nope'})
    assert r.status_code == 401


def test_ingest_ok(client):
    r = client.post('/ingest', json=GOOD, headers=HEADERS)
    assert r.status_code == 201


def test_ingest_rejects_bad_values(client):
    bad = dict(GOOD, cpu=500)
    assert client.post('/ingest', json=bad, headers=HEADERS).status_code == 422


def test_hosts_returns_latest_per_host(client):
    client.post('/ingest', json=dict(GOOD, cpu=1), headers=HEADERS)
    client.post('/ingest', json=dict(GOOD, cpu=2), headers=HEADERS)
    client.post('/ingest', json=dict(GOOD, host='srv-2'), headers=HEADERS)
    data = client.get('/hosts').json()
    assert [h['host'] for h in data] == ['srv-1', 'srv-2']
    assert data[0]['cpu'] == 2


def test_history_and_404(client):
    for i in range(3):
        client.post('/ingest', json=dict(GOOD, cpu=i), headers=HEADERS)
    r = client.get('/hosts/srv-1/metrics?limit=2')
    assert r.status_code == 200
    assert len(r.json()) == 2
    assert client.get('/hosts/unknown/metrics').status_code == 404

def test_metrics_endpoint(client):
    client.post('/ingest', json=GOOD, headers=HEADERS)
    r = client.get('/metrics')
    assert r.status_code == 200
    assert 'fleet_cpu_percent' in r.text
    