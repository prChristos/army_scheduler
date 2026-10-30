import sqlite3

def init_db():
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    # στρατιώτες
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stratiotes (
            asm TEXT PRIMARY KEY,
            onoma TEXT,
            eponymo TEXT,
            monada TEXT,
            xreostoumena INTEGER DEFAULT 0,
            mina_ypiresion INTEGER DEFAULT 0,
            posto TEXT DEFAULT 'ΑΠΛΟΣ',
            ikanotita TEXT DEFAULT 'Ι1',
            energos INTEGER DEFAULT 1
        )
    ''')
    # άδειες και κωλύματα
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kolymata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stratiotis_asm TEXT,
            imerominia TEXT,
            typos TEXT,
            FOREIGN KEY (stratiotis_asm) REFERENCES stratiotes (asm) ON DELETE CASCADE
        )
    ''')
    # υπηρεσίες
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ypiresies (
            imerominia TEXT PRIMARY KEY,
            th1_main TEXT, th1_backup TEXT,
            th2_main TEXT, th2_backup TEXT,
            th3_main TEXT, th3_backup TEXT,
            sk1K_main TEXT, sk1K_backup TEXT,
            sk1F_main TEXT, sk1F_backup TEXT,
            sk2K_main TEXT, sk2K_backup TEXT,
            sk2F_main TEXT, sk2F_backup TEXT,
            sk3K_main TEXT, sk3K_backup TEXT,
            sk3F_main TEXT, sk3F_backup TEXT
        )
    ''')
    conn.commit()
    conn.close()

def get_all_stratiotes():
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute("SELECT asm, onoma, eponymo, monada, xreostoumena, mina_ypiresion, posto, ikanotita FROM stratiotes WHERE energos = 1")
    rows = cursor.fetchall()
    conn.close()
    return rows

def add_stratiotis(asm, onoma, eponymo, monada, ikanotita='Ι1'):
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO stratiotes (asm, onoma, eponymo, monada, ikanotita, posto) VALUES (?, ?, ?, ?, ?, 'ΑΠΛΟΣ')",
        (asm, onoma, eponymo, monada, ikanotita)
    )
    conn.commit()
    conn.close()

def update_stratiotis(asm, onoma, eponymo, monada, posto, ikanotita):
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE stratiotes 
        SET onoma = ?, eponymo = ?, monada = ?, posto = ?, ikanotita = ? 
        WHERE asm = ?
    ''', (onoma, eponymo, monada, posto, ikanotita, asm))
    conn.commit()
    conn.close()

def delete_stratiotis(asm):
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM stratiotes WHERE asm = ?", (asm,))
    conn.commit()
    conn.close()

def add_adeia(asm, imerominia, typos):
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO kolymata (stratiotis_asm, imerominia, typos) VALUES (?, ?, ?)",
        (asm, imerominia, typos)
    )
    conn.commit()
    conn.close()
