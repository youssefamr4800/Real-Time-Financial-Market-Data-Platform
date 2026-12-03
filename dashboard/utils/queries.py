import pandas as pd

from utils.redshift import get_redshift_connection


def run_query(query: str, params=None) -> pd.DataFrame:
    """
    Execute a SQL query against Redshift and return a DataFrame.
    """

    conn = get_redshift_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(query, params or ())
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()

        return pd.DataFrame(rows, columns=columns)

    finally:
        cursor.close()