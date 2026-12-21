import os
import tempfile
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

_test_database = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(_test_database.name) / 'test.db')

from app import Category, User, app, db, resolve_database_url


def test_resolve_database_url_accepts_postgresql(monkeypatch):
 monkeypatch.setenv('DATABASE_URL', 'postgresql+psycopg://user:pass@db:5432/ecocollect')
 assert resolve_database_url() == 'postgresql+psycopg://user:pass@db:5432/ecocollect'


def test_resolve_database_url_rejects_mongodb(monkeypatch):
 monkeypatch.setenv('DATABASE_URL', 'mongodb+srv://user:pass@cluster.example/ecocollect')
 with pytest.raises(RuntimeError, match='Unsupported URL scheme: mongodb\\+srv'):
  resolve_database_url()


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    with app.app_context():
        db.drop_all()
        db.create_all()
        db.session.add(Category(name='Laptop', price=500, points=300))
        for role in ('admin', 'partner', 'staff', 'citizen'):
            db.session.add(User(
                name=role,
                email=role + '@example.test',
                role=role,
                password=generate_password_hash('test-password-123'),
                verified=True,
            ))
        db.session.commit()
    yield app.test_client()
    with app.app_context():
        db.drop_all()


def auth(client, role):
    response = client.post(
        '/api/login',
        json={'email': role + '@example.test', 'password': 'test-password-123'},
    )
    assert response.status_code == 200
    return {'Authorization': 'Bearer ' + response.json['token']}


def test_health(client):
    response = client.get('/api/health')
    assert response.status_code == 200
    assert response.json == {'status': 'ok'}


def test_protected(client):
    assert client.get('/api/bookings').status_code == 401
    assert client.get('/api/admin/users', headers=auth(client, 'citizen')).status_code == 403


def test_bad_login(client):
    response = client.post(
        '/api/login',
        json={'email': 'citizen@example.test', 'password': 'wrong'},
    )
    assert response.status_code == 403


def test_rewards_after_recycling(client):
    citizen = auth(client, 'citizen')
    admin = auth(client, 'admin')
    partner = auth(client, 'partner')
    response = client.post(
        '/api/bookings',
        headers=citizen,
        json={
            'category_id': 1,
            'quantity': 2,
            'mode': 'pickup',
            'date': '2099-01-01',
            'address': 'Test address',
        },
    )
    assert response.status_code == 201
    booking_url = f"/api/bookings/{response.json['id']}/action"
    assert client.get('/api/rewards', headers=citizen).json['balance'] == 0
    assert client.post(booking_url, headers=citizen, json={'action': 'approve'}).status_code == 403
    assert client.post(booking_url, headers=admin, json={'action': 'approve'}).status_code == 200
    assert client.post(
        booking_url,
        headers=admin,
        json={'action': 'assign', 'agent_id': 2},
    ).status_code == 200
    for _ in range(4):
        assert client.post(
            booking_url,
            headers=partner,
            json={'action': 'advance'},
        ).status_code == 200
    assert client.get('/api/rewards', headers=citizen).json['balance'] == 600
    assert client.post(
        booking_url,
        headers=partner,
        json={'action': 'advance'},
    ).status_code == 409
    assert client.get('/api/rewards', headers=citizen).json['balance'] == 600


def _booking(client, headers):
    response = client.post(
        '/api/bookings',
        headers=headers,
        json={
            'category_id': 1,
            'quantity': 1,
            'mode': 'pickup',
            'date': '2099-01-01',
            'address': 'Test address',
        },
    )
    assert response.status_code == 201
    return response.json['id']


def test_register_and_duplicate(client):
    payload = {'name': 'New User', 'email': 'new@example.test', 'password': 'a-long-password-1'}
    assert client.post('/api/register', json=payload).status_code == 200
    assert client.post('/api/register', json=payload).status_code == 409


def test_register_validation(client):
    weak = {'name': 'X', 'email': 'x@example.test', 'password': 'short'}
    assert client.post('/api/register', json=weak).status_code == 400


def test_catalog_returns_ok(client):
    response = client.get('/api/catalog', headers=auth(client, 'citizen'))
    assert response.status_code == 200


def test_image_upload_valid_and_invalid(client):
    import io
    from PIL import Image

    citizen = auth(client, 'citizen')
    booking_id = _booking(client, citizen)
    url = f'/api/bookings/{booking_id}/image'

    buffer = io.BytesIO()
    Image.new('RGB', (20, 20), 'green').save(buffer, format='PNG')
    buffer.seek(0)
    ok = client.post(url, headers=citizen, data={'image': (buffer, 'a.png')},
                     content_type='multipart/form-data')
    assert ok.status_code == 200

    bad = client.post(url, headers=citizen, data={'image': (io.BytesIO(b'not an image'), 'a.png')},
                      content_type='multipart/form-data')
    assert bad.status_code == 400

    missing = client.post(url, headers=citizen, data={}, content_type='multipart/form-data')
    assert missing.status_code == 400


def test_location_rules(client):
    citizen = auth(client, 'citizen')
    admin = auth(client, 'admin')
    partner = auth(client, 'partner')
    booking_id = _booking(client, citizen)
    action = f'/api/bookings/{booking_id}/action'
    client.post(action, headers=admin, json={'action': 'approve'})
    client.post(action, headers=admin, json={'action': 'assign', 'agent_id': 2})
    loc = f'/api/bookings/{booking_id}/location'
    assert client.post(loc, headers=partner, json={'lat': 12.9, 'lng': 77.6}).status_code == 200
    assert client.post(loc, headers=partner, json={'lat': 999, 'lng': 77.6}).status_code == 400
    assert client.post(loc, headers=partner, json={'lat': 'x'}).status_code == 400
    assert client.post(loc, headers=citizen, json={'lat': 1, 'lng': 1}).status_code == 403


def test_admin_management_routes(client):
    admin = auth(client, 'admin')
    users = '/api/admin/users'
    centres = '/api/admin/centres'
    categories = '/api/admin/categories'

    assert client.get(users, headers=admin).status_code == 200
    assert client.post(users, headers=admin, json={'role': 'citizen'}).status_code == 400
    staff = {
        'name': 'New Partner',
        'email': 'new-partner@example.test',
        'password': 'partner-password-123',
        'role': 'partner',
        'verified': True,
    }
    assert client.post(users, headers=admin, json=staff).status_code == 200
    assert client.post(users, headers=admin, json=staff).status_code == 409

    assert client.post(centres, headers=admin, json={'name': 'Missing address'}).status_code == 400
    assert client.post(centres, headers=admin, json={
        'name': 'Verified centre', 'address': '1 Test Road', 'verified': True,
    }).status_code == 200

    assert client.post(categories, headers=admin, json={'name': '', 'price': 1, 'points': 1}).status_code == 400
    assert client.post(categories, headers=admin, json={
        'name': 'Glass', 'price': 10, 'points': 5,
    }).status_code == 200
    assert client.post(categories, headers=admin, json={
        'name': 'Glass', 'price': 12, 'points': 6,
    }).status_code == 200

    assert client.get('/api/admin/unknown', headers=admin).status_code == 404
    report = client.get('/api/admin/report', headers=admin)
    assert report.status_code == 200
    assert report.mimetype == 'text/csv'
