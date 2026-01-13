# -*- coding: utf-8 -*-
"""
Created on Tue Jan 13 14:53:30 2026

@author: samba
"""

from models.db import get_connection

class EtudiantModel:
    @staticmethod
    def create(nom, addr, pin):
        with get_connection() as con:
            cur = con.cursor()
            cur.execute(
                "INSERT INTO etudiants (nom, addr, pin) VALUES (?, ?, ?)",
                (nom, addr, pin)
            )
            con.commit()
            return cur.lastrowid

    @staticmethod
    def list_all():
        with get_connection() as con:
            cur = con.cursor()
            cur.execute("SELECT id, nom, addr, pin FROM etudiants ORDER BY id DESC")
            rows = cur.fetchall()
            return [{"id": r[0], "nom": r[1], "addr": r[2], "pin": r[3]} for r in rows]

    @staticmethod
    def get_by_id(id_):
        with get_connection() as con:
            cur = con.cursor()
            cur.execute("SELECT id, nom, addr, pin FROM etudiants WHERE id = ?", (id_,))
            r = cur.fetchone()
            return None if not r else {"id": r[0], "nom": r[1], "addr": r[2], "pin": r[3]}

    @staticmethod
    def update(id_, addr, pin):
        with get_connection() as con:
            cur = con.cursor()
            cur.execute("UPDATE etudiants SET addr=?, pin=? WHERE id=?", (addr, pin, id_))
            con.commit()
            return cur.rowcount > 0
