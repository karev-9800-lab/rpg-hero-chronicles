import psycopg2
from contextlib import contextmanager

class DBManager:
    def __init__(self, host, dbname, user, password, port=5432):
        self.cfg = dict(host=host, dbname=dbname, user=user, password=password, port=port)

    @contextmanager
    def get_connection(self):
        conn = psycopg2.connect(**self.cfg)
        try:
            yield conn
        finally:
            conn.close()
