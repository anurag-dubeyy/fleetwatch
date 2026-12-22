import os

os.environ['DATABASE_URL'] = 'sqlite:///./test_fleetwatch.db'
os.environ['API_KEY'] = 'test-key'

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
        