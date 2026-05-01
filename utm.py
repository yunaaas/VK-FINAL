# utm.py
import sqlite3
from datetime import datetime


class UtmDB:
    def __init__(self, db_name="utm.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        """Таблица UTM-ссылок"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS utm_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                content TEXT NOT NULL,
                full_url TEXT UNIQUE,
                clicks INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                created_by INTEGER
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS utm_clicks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                utm_id INTEGER,
                user_id INTEGER,
                clicked_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (utm_id) REFERENCES utm_links(id)
            )
        ''')
        self.conn.commit()

    def add_utm_link(self, source, content, created_by):
        """Создать UTM-ссылку на ВК-сообщество"""
        # Ссылка ведёт на ВК-группу, параметр ref — это UTM-метка
        # При переходе по ней пользователь попадает в бота с ref=utm_source_content
        full_url = f"https://vk.me/ebsh_store?ref=utm_{source}_{content}"
        try:
            self.cursor.execute('''
                INSERT INTO utm_links (source, content, full_url, created_by)
                VALUES (?, ?, ?, ?)
            ''', (source, content, full_url, created_by))
            self.conn.commit()
            return self.cursor.lastrowid, full_url
        except sqlite3.IntegrityError:
            return None, None

    def get_all_utm_links(self):
        self.cursor.execute('''
            SELECT id, source, content, full_url, clicks, created_at
            FROM utm_links ORDER BY created_at DESC
        ''')
        return self.cursor.fetchall()

    def get_utm_stats(self):
        self.cursor.execute('''
            SELECT source, COUNT(*) as links_count, SUM(clicks) as total_clicks
            FROM utm_links GROUP BY source ORDER BY total_clicks DESC
        ''')
        return self.cursor.fetchall()

    def get_links_by_source(self, source):
        self.cursor.execute('''
            SELECT id, content, full_url, clicks, created_at
            FROM utm_links WHERE source = ? ORDER BY created_at DESC
        ''', (source,))
        return self.cursor.fetchall()

    def increment_clicks(self, utm_id, user_id=None):
        self.cursor.execute(
            'UPDATE utm_links SET clicks = clicks + 1 WHERE id = ?', (utm_id,)
        )
        if user_id:
            self.cursor.execute(
                'INSERT INTO utm_clicks (utm_id, user_id) VALUES (?, ?)', (utm_id, user_id)
            )
        self.conn.commit()

    def get_link_by_source_and_content(self, source, content):
        self.cursor.execute('''
            SELECT id, source, content, full_url, clicks, created_at
            FROM utm_links WHERE source = ? AND content = ?
            ORDER BY created_at DESC LIMIT 1
        ''', (source, content))
        return self.cursor.fetchone()

    def __del__(self):
        if hasattr(self, 'conn'):
            self.conn.close()
