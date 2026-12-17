import os
import tempfile
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

_test_database = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(_test_database.name) / 'test.db')

from app import Category, User, app, db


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
        db.session.remove()
        db.engine.dispose()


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
