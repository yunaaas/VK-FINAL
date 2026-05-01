# gifts.py
import sqlite3
import random
from datetime import datetime


class GiftDB:
    def __init__(self, db_name="gifts.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS giveaways (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                prize TEXT NOT NULL,
                winners_count INTEGER DEFAULT 1,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                created_by INTEGER
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                giveaway_id INTEGER,
                user_id INTEGER,
                username TEXT,
                first_name TEXT,
                participated_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (giveaway_id) REFERENCES giveaways(id) ON DELETE CASCADE,
                UNIQUE(giveaway_id, user_id)
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS winners (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                giveaway_id INTEGER,
                user_id INTEGER,
                username TEXT,
                first_name TEXT,
                selected_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (giveaway_id) REFERENCES giveaways(id) ON DELETE CASCADE
            )
        ''')
        self.conn.commit()

    # ---------- РОЗЫГРЫШИ ----------

    def create_giveaway(self, name, prize, winners_count, end_date, description="", created_by=None):
        start_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute('''
            INSERT INTO giveaways (name, description, prize, winners_count, start_date, end_date, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (name, description, prize, winners_count, start_date, end_date, created_by))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_active_giveaways(self):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute('''
            SELECT id, name, description, prize, winners_count, start_date, end_date
            FROM giveaways
            WHERE is_active = 1 AND end_date > ?
            ORDER BY end_date ASC
        ''', (now,))
        return self.cursor.fetchall()

    def get_giveaway_by_id(self, giveaway_id):
        self.cursor.execute('''
            SELECT id, name, description, prize, winners_count, start_date, end_date, is_active
            FROM giveaways WHERE id = ?
        ''', (giveaway_id,))
        return self.cursor.fetchone()

    def deactivate_giveaway(self, giveaway_id):
        self.cursor.execute('UPDATE giveaways SET is_active = 0 WHERE id = ?', (giveaway_id,))
        self.conn.commit()

    # ---------- УЧАСТНИКИ ----------

    def add_participant(self, giveaway_id, user_id, username, first_name):
        try:
            self.cursor.execute('''
                INSERT INTO participants (giveaway_id, user_id, username, first_name)
                VALUES (?, ?, ?, ?)
            ''', (giveaway_id, user_id, username, first_name))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_participants_count(self, giveaway_id):
        self.cursor.execute(
            'SELECT COUNT(*) FROM participants WHERE giveaway_id = ?', (giveaway_id,)
        )
        return self.cursor.fetchone()[0]

    def get_all_participants(self, giveaway_id):
        self.cursor.execute('''
            SELECT user_id, username, first_name, participated_at
            FROM participants WHERE giveaway_id = ?
            ORDER BY participated_at ASC
        ''', (giveaway_id,))
        return self.cursor.fetchall()

    def check_user_participation(self, giveaway_id, user_id):
        self.cursor.execute('''
            SELECT id FROM participants WHERE giveaway_id = ? AND user_id = ?
        ''', (giveaway_id, user_id))
        return self.cursor.fetchone() is not None

    # ---------- ПОБЕДИТЕЛИ ----------

    def select_winners(self, giveaway_id):
        giveaway = self.get_giveaway_by_id(giveaway_id)
        if not giveaway:
            return None

        winners_count = giveaway[4]
        participants = self.get_all_participants(giveaway_id)

        if not participants or len(participants) < winners_count:
            return None

        winners = random.sample(participants, winners_count)

        for user_id, username, first_name, _ in winners:
            self.cursor.execute('''
                INSERT INTO winners (giveaway_id, user_id, username, first_name)
                VALUES (?, ?, ?, ?)
            ''', (giveaway_id, user_id, username, first_name))

        self.deactivate_giveaway(giveaway_id)
        self.conn.commit()
        return winners

    def get_winners(self, giveaway_id):
        self.cursor.execute('''
            SELECT user_id, username, first_name, selected_at
            FROM winners WHERE giveaway_id = ?
            ORDER BY selected_at ASC
        ''', (giveaway_id,))
        return self.cursor.fetchall()

    def check_and_complete_giveaways(self):
        """Завершить истёкшие розыгрыши (для фонового таска)."""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute('''
            SELECT id, name, prize, winners_count FROM giveaways
            WHERE is_active = 1 AND end_date <= ?
        ''', (now,))
        expired = self.cursor.fetchall()

        completed = []
        for giveaway_id, name, prize, winners_count in expired:
            participants = self.get_all_participants(giveaway_id)
            if participants and len(participants) >= winners_count:
                winners = random.sample(participants, winners_count)
                for user_id, username, first_name, _ in winners:
                    self.cursor.execute('''
                        INSERT INTO winners (giveaway_id, user_id, username, first_name)
                        VALUES (?, ?, ?, ?)
                    ''', (giveaway_id, user_id, username, first_name))
                self.deactivate_giveaway(giveaway_id)
                completed.append({
                    "id": giveaway_id, "name": name,
                    "prize": prize, "winners": winners,
                })
            else:
                self.deactivate_giveaway(giveaway_id)

        self.conn.commit()
        return completed

    def __del__(self):
        if hasattr(self, 'conn'):
            self.conn.close()
