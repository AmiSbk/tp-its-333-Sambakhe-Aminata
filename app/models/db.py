# -*- coding: utf-8 -*-
"""
Created on Tue Jan 13 14:53:03 2026

@author: samba
"""

import sqlite3

DB_PATH = "database.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_connection() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS etudiants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            addr TEXT NOT NULL,
            pin TEXT NOT NULL
        )
        """)
