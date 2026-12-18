import pytest
from app import create_app
from app.config import TestConfig
from app.models import AdminUser, db


@pytest.fixture
def app_instance():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app_instance):
    return app_instance.test_client()


def test_admin_creation_and_password_hashing(app_instance):
    with app_instance.app_context():
        admin = AdminUser(username="sales_manager", role="admin", is_active=True)
        admin.set_password("Manager@123")
        db.session.add(admin)
        db.session.commit()

        assert admin.check_password("Manager@123") is True
        assert admin.check_password("WrongPassword") is False


def test_api_login_success(client, app_instance):
    with app_instance.app_context():
        admin = AdminUser(username="test_admin", role="superadmin", is_active=True)
        admin.set_password("Super@12345")
        db.session.add(admin)
        db.session.commit()

    res = client.post("/api/auth/login", json={"username": "test_admin", "password": "Super@12345"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert "token" in data
