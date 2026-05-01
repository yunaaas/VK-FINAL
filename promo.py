# promo.py
import sqlite3
from datetime import datetime


class PromoDB:
    def __init__(self, db_name="promo.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        """Таблица промокодов"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS promocodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                promo_text TEXT NOT NULL,
                marketplace TEXT,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            )
        ''')
        self.conn.commit()

    def add_promo(self, promo_text, marketplace=None):
        self.cursor.execute(
            'INSERT INTO promocodes (promo_text, marketplace) VALUES (?, ?)',
            (promo_text, marketplace)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def get_promo_by_marketplace(self, marketplace):
        self.cursor.execute('''
            SELECT promo_text, marketplace, created_at FROM promocodes
            WHERE marketplace = ? ORDER BY created_at DESC LIMIT 1
        ''', (marketplace,))
        return self.cursor.fetchone()

    def get_latest_promo(self):
        self.cursor.execute('''
            SELECT promo_text, marketplace, created_at FROM promocodes
            ORDER BY created_at DESC LIMIT 1
        ''')
        return self.cursor.fetchone()

    def get_all_promos(self):
        self.cursor.execute('''
            SELECT promo_text, marketplace, created_at FROM promocodes
            ORDER BY created_at DESC
        ''')
        return self.cursor.fetchall()

    def __del__(self):
        if hasattr(self, 'conn'):
            self.conn.close()
