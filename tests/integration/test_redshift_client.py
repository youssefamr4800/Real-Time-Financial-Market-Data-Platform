
import pytest

from src.warehouse.redshift_client import RedshiftClient


@pytest.fixture(scope="module")
def redshift_client():
    return RedshiftClient()


def test_redshift_connection(redshift_client):
    with redshift_client.connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database(), current_user;")
            database, user = cursor.fetchone()

    assert database == "dev"
    assert user == "db_admin"


def test_redshift_query_execution(redshift_client):
    result = redshift_client.execute("SELECT 1;")

    assert result == [(1,)]
