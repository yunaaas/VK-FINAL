# users.py
import sqlite3
import pandas as pd
import aiohttp
import asyncio
from datetime import datetime
from config import USERS_DB, logger


class UserDB:
    def __init__(self, db_name=USERS_DB):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)  # Важно для асинхронности
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        """Создание таблицы пользователей"""
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            first_name TEXT,
            last_name TEXT,
            username TEXT,
            phone TEXT DEFAULT NULL,
            utm_source TEXT DEFAULT NULL,
            registration_date TEXT DEFAULT (datetime('now', 'localtime'))
        )
        ''')
        
        # Проверяем, есть ли уже столбец utm_source
        self.cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in self.cursor.fetchall()]
        
        if 'utm_source' not in columns:
            self.cursor.execute("ALTER TABLE users ADD COLUMN utm_source TEXT DEFAULT NULL")
            logger.info("Столбец utm_source добавлен в существующую таблицу")
        
        self.conn.commit()

    def load_from_excel(self, file_path):
        """Загрузка пользователей из Excel"""
        df = pd.read_excel(file_path)
        df.columns = [col.strip().lower() for col in df.columns]

        for _, row in df.iterrows():
            user_id = row.get("id")
            first_name = row.get("first_name")
            last_name = row.get("last_name")
            username = row.get("username")
            phone = str(row.get("phone")) if pd.notna(row.get("phone")) else None
            utm_source = row.get("utm_source") if pd.notna(row.get("utm_source")) else None

            if pd.isna(user_id):
                continue

            self.cursor.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,))
            if self.cursor.fetchone():
                continue

            self.cursor.execute('''
                INSERT INTO users (user_id, first_name, last_name, username, phone, utm_source)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, first_name, last_name, username, phone, utm_source))
        
        self.conn.commit()
        logger.info("Импорт из Excel завершён")

    def add_user(self, user_id, first_name=None, last_name=None, username=None, phone=None, utm_source=None):
        """Добавление нового пользователя"""
        try:
            self.cursor.execute('''
                INSERT INTO users (user_id, first_name, last_name, username, phone, utm_source) 
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, first_name, last_name, username, phone, utm_source))
            self.conn.commit()
            logger.info(f"Добавлен новый пользователь: {user_id}")
            return True
        except sqlite3.IntegrityError:
            # Пользователь уже существует
            return False

    def get_user(self, user_id):
        """Получение данных пользователя"""
        self.cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        result = self.cursor.fetchone()
        return result if result else None

    def add_user_if_not_exists(self, user_id, first_name=None, last_name=None, username=None, phone=None, utm_source=None):
        """Добавление пользователя, если его нет в базе"""
        user = self.get_user(user_id)
        if not user:
            self.add_user(user_id, first_name, last_name, username, phone, utm_source)
            return True  # Новый пользователь
        return False  # Пользователь уже существовал

    def update_utm_source(self, user_id, utm_source):
        """Обновление UTM-метки пользователя"""
        self.cursor.execute('''
            UPDATE users SET utm_source = ? WHERE user_id = ?
        ''', (utm_source, user_id))
        self.conn.commit()
        logger.info(f"UTM обновлен для {user_id}: {utm_source}")

    def get_id(self):
        """Получение списка всех user_id"""
        self.cursor.execute("SELECT user_id FROM users")
        return [row[0] for row in self.cursor.fetchall()]  # Возвращаем список ID
    
    def get_all_users(self):
        """Получение всех пользователей"""
        self.cursor.execute('''
            SELECT user_id, first_name, last_name, username, phone, utm_source, registration_date 
            FROM users
        ''')
        return self.cursor.fetchall()

    def get_users_by_utm(self, utm_source):
        """Фильтрация пользователей по UTM"""
        self.cursor.execute('''
            SELECT user_id, first_name, last_name, username, phone, registration_date 
            FROM users 
            WHERE utm_source = ?
        ''', (utm_source,))
        return self.cursor.fetchall()

    def get_utm_statistics(self):
        """Статистика по UTM-меткам"""
        self.cursor.execute('''
            SELECT 
                COALESCE(utm_source, 'organic') as source, 
                COUNT(*) as count,
                MIN(registration_date) as first_visit,
                MAX(registration_date) as last_visit
            FROM users 
            GROUP BY COALESCE(utm_source, 'organic')
            ORDER BY count DESC
        ''')
        return self.cursor.fetchall()

    def set_phone(self, user_id, phone):
        """Установка номера телефона (в оригинале метод set_dr)"""
        self.cursor.execute('UPDATE users SET phone = ? WHERE user_id = ?', (phone, user_id))
        self.conn.commit()
        return True

    # Сохраняем старый метод для обратной совместимости
    def set_dr(self, user_id, data):
        """Алиас для set_phone (как в твоем оригинале)"""
        return self.set_phone(user_id, data)

    def export_to_excel(self, filename="users_data.xlsx"):
        """Экспорт в Excel"""
        users = self.get_all_users()
        df = pd.DataFrame(users, columns=["user_id", "first_name", "last_name", "username", "phone", "utm_source", "registration_date"])
        df.to_excel(filename, index=False)
        logger.info(f"Данные экспортированы в {filename}")
        return filename

    async def upload_file_to_yandex_disk(self, token, local_file_path, file_path_on_disk):
        """Асинхронная загрузка на Яндекс.Диск"""
        upload_url = 'https://cloud-api.yandex.net/v1/disk/resources/upload'
        headers = {'Authorization': f'OAuth {token}'}
        params = {'path': file_path_on_disk, 'overwrite': 'true'}

        async with aiohttp.ClientSession() as session:
            # Получаем ссылку для загрузки
            async with session.get(upload_url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    upload_link = data.get('href')
                    logger.info(f'Ссылка для загрузки получена')

                    # Загружаем файл
                    with open(local_file_path, 'rb') as file:
                        async with session.put(upload_link, data=file.read()) as upload_response:
                            if upload_response.status == 201:
                                logger.info('Файл успешно загружен на Яндекс.Диск!')
                                return True
                            else:
                                logger.error(f'Ошибка при загрузке файла: {upload_response.status}')
                                return False
                else:
                    logger.error(f'Ошибка при получении ссылки: {response.status}')
                    return False

    def __del__(self):
        """Закрытие соединения при удалении объекта"""
        if hasattr(self, 'conn'):
            self.conn.close()