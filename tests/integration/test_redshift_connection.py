import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

connection = psycopg.connect(
    host=os.getenv("REDSHIFT_HOST"),
    port=os.getenv("REDSHIFT_PORT"),
    dbname=os.getenv("REDSHIFT_DATABASE"),
    user=os.getenv("REDSHIFT_USER"),
    password=os.getenv("REDSHIFT_PASSWORD"),
    sslmode="require",
    connect_timeout=10,
)

print("Successfully connected to Amazon Redshift!")

with connection.cursor() as cursor:
    cursor.execute("""
        SELECT current_database(), current_user;
    """)
    print(cursor.fetchone())

connection.close()