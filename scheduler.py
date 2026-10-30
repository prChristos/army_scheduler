import sqlite3
from datetime import datetime, timedelta
import random

def get_available_stratiotes(imerominia):
    # επιστρέφει όσους μπορούν να βγάλουν υπηρεσία εκείνη τη μέρα
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    
    # όσοι έχουν άδεια ή κώλυμα σήμερα
    cursor.execute('SELECT stratiotis_asm FROM kolymata WHERE imerominia = ?', (imerominia,))
    kolyma_asms = [row[0] for row in cursor.fetchall()]
    
    current_date = datetime.strptime(imerominia, "%Y-%m-%d")
    yesterday_str = (current_date - timedelta(days=1)).strftime("%Y-%m-%d")
    minus_2_str = (current_date - timedelta(days=2)).strftime("%Y-%m-%d")
    
    # όσοι έβγαλαν υπηρεσία τις τελευταίες 2 μέρες (οδηγοί, γραφείς, μάγειρες, ΚΨΜ: 1 μέσα 2 έξω)
    cursor.execute('''
        SELECT th1_main, th2_main, th3_main, sk1K_main, sk1F_main, sk2K_main, sk2F_main, sk3K_main, sk3F_main
        FROM ypiresies WHERE imerominia >= ? AND imerominia <= ?
    ''', (minus_2_str, yesterday_str))
    rows = cursor.fetchall()
    played_last_2_days = set()
    for r in rows:
        for asm in r:
            if asm: played_last_2_days.add(asm)
            
    # όσοι έβγαλαν χθες (οι απλοί: μέρα παρά μέρα)
    cursor.execute('''
        SELECT th1_main, th2_main, th3_main, sk1K_main, sk1F_main, sk2K_main, sk2F_main, sk3K_main, sk3F_main
        FROM ypiresies WHERE imerominia = ?
    ''', (yesterday_str,))
    y_row = cursor.fetchone()
    played_yesterday = [asm for asm in y_row if asm is not None] if y_row else []

    # όλοι οι ενεργοί
    cursor.execute('SELECT asm, onoma, eponymo, xreostoumena, mina_ypiresion, posto, ikanotita FROM stratiotes WHERE energos = 1')
    all_soldiers = cursor.fetchall()
    conn.close()
    
    pool = []
    for s in all_soldiers:
        asm, onoma, eponymo, xreostoumena, mina_ypiresion, posto, ikanotita = s
        
        if posto == 'ΜΟΝΤΕΡ ΤΟΥ ΜΗΝΑ':
            continue
        if asm in kolyma_asms:
            continue
            
        if posto in ['ΟΔΗΓΟΣ', 'ΓΡΑΦΕΑΣ', 'ΜΑΓΕΙΡΑΣ', 'ΚΨΜ']:
            if asm in played_last_2_days:
                continue
                
        if posto == 'ΑΠΛΟΣ':
            if asm in played_yesterday:
                continue
            
        pool.append({
            'asm': asm, 'onoma': onoma, 'eponymo': eponymo,
            'xreostoumena': xreostoumena, 'mina_ypiresion': mina_ypiresion, 
            'posto': posto, 'ikanotita': ikanotita
        })
    
    return pool

def calculate_historical_counts():
    # μετράει πόσες Θ και ΣΚ έχει κάνει ο καθένας συνολικά, από όλους τους μήνες
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT th1_main, th2_main, th3_main, sk1K_main, sk1F_main, sk2K_main, sk2F_main, sk3K_main, sk3F_main FROM ypiresies")
    rows = cursor.fetchall()
    conn.close()
    
    history = {}
    for row in rows:
        # θαλαμοφύλακες, στήλες 0-2
        for asm in row[0:3]:
            if asm:
                if asm not in history: history[asm] = {'th': 0, 'sk': 0}
                history[asm]['th'] += 1
        # σκοπιές, στήλες 3-8
        for asm in row[3:9]:
            if asm:
                if asm not in history: history[asm] = {'th': 0, 'sk': 0}
                history[asm]['sk'] += 1
                
    return history

def distribute_daily_services(imerominia):
    # μοιράζει τις υπηρεσίες της μέρας με βάση το ιστορικό Θ και ΣΚ
    diathesimoi = get_available_stratiotes(imerominia)
    if not diathesimoi:
        return
        
    # ιστορικό σύνολο Θ και ΣΚ
    historical_counts = calculate_historical_counts()
    
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute('INSERT OR IGNORE INTO ypiresies (imerominia) VALUES (?)', (imerominia,))
    
    anoples_services = ['th1_main', 'th2_main', 'th3_main']
    enoples_services = ['sk1K_main', 'sk1F_main', 'sk2K_main', 'sk2F_main', 'sk3K_main', 'sk3F_main']
    
    random.shuffle(anoples_services)
    random.shuffle(enoples_services)
    
    # πρώτα μοιράζονται οι σκοπιές
    # προτεραιότητα σε όσους έχουν λιγότερες σκοπιές συνολικά
    # ή περισσότερους θαλαμοφύλακες, για να ισοσκελίζονται
    for role in enoples_services:
        diathesimoi.sort(key=lambda s: (
            historical_counts.get(s['asm'], {'th': 0, 'sk': 0})['sk'] - 
            historical_counts.get(s['asm'], {'th': 0, 'sk': 0})['th']
        ))
        
        chosen_soldier = None
        for index, soldier in enumerate(diathesimoi):
            if soldier['ikanotita'] != 'Ι1':
                continue
            chosen_soldier = diathesimoi.pop(index)
            break
            
        if chosen_soldier:
            asm = chosen_soldier['asm']
            cursor.execute(f'UPDATE ypiresies SET {role} = ? WHERE imerominia = ?', (asm, imerominia))
            cursor.execute('UPDATE stratiotes SET mina_ypiresion = mina_ypiresion + 1 WHERE asm = ?', (asm,))
            if asm not in historical_counts: historical_counts[asm] = {'th': 0, 'sk': 0}
            historical_counts[asm]['sk'] += 1

    # μετά οι θαλαμοφύλακες
    # προτεραιότητα σε όσους έχουν λιγότερες Θ συνολικά
    # ή έχουν πολλά ΣΚ και πρέπει να τα ισοφαρίσουν με Θ
    for role in anoples_services:
        diathesimoi.sort(key=lambda s: (
            historical_counts.get(s['asm'], {'th': 0, 'sk': 0})['th'] - 
            historical_counts.get(s['asm'], {'th': 0, 'sk': 0})['sk']
        ))
        
        if diathesimoi:
            chosen_soldier = diathesimoi.pop(0)
            asm = chosen_soldier['asm']
            cursor.execute(f'UPDATE ypiresies SET {role} = ? WHERE imerominia = ?', (asm, imerominia))
            cursor.execute('UPDATE stratiotes SET mina_ypiresion = mina_ypiresion + 1 WHERE asm = ?', (asm,))
            if asm not in historical_counts: historical_counts[asm] = {'th': 0, 'sk': 0}
            historical_counts[asm]['th'] += 1
            
    conn.commit()
    conn.close()

def generate_month_schedule(year, month, start_from_day=1):
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    start_date_str = f"{year}-{month:02d}-{start_from_day:02d}"
    start_date_pattern = f"{year}-{month:02d}-%"
    
    cursor.execute('''
        SELECT th1_main, th2_main, th3_main, 
               sk1K_main, sk1F_main, sk2K_main, sk2F_main, sk3K_main, sk3F_main
        FROM ypiresies WHERE imerominia >= ? AND imerominia LIKE ?
    ''', (start_date_str, start_date_pattern))
    
    old_rows = cursor.fetchall()
    if old_rows:
        for row in old_rows:
            for soldier_asm in row:
                if soldier_asm:
                    cursor.execute("UPDATE stratiotes SET mina_ypiresion = MAX(0, mina_ypiresion - 1) WHERE asm = ?", (soldier_asm,))
        
        if start_from_day > 1:
            cursor.execute("DELETE FROM ypiresies WHERE imerominia >= ? AND imerominia LIKE ?", (start_date_str, start_date_pattern))
        else:
            cursor.execute("DELETE FROM ypiresies WHERE imerominia LIKE ?", (start_date_pattern,))
        conn.commit()

    import calendar
    _, num_days = calendar.monthrange(year, month)
    for day in range(start_from_day, num_days + 1):
        imerominia = f"{year}-{month:02d}-{day:02d}"
        distribute_daily_services(imerominia)
        
    conn.close()
    print("✅ Το πρόγραμμα εξισορροπήθηκε ιστορικά!")

def delete_month_schedule(year, month):
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    start_date_pattern = f"{year}-{month:02d}-%"
    
    cursor.execute('''
        SELECT th1_main, th2_main, th3_main, 
               sk1K_main, sk1F_main, sk2K_main, sk2F_main, sk3K_main, sk3F_main
        FROM ypiresies WHERE imerominia LIKE ?
    ''', (start_date_pattern,))
    
    old_rows = cursor.fetchall()
    if old_rows:
        for row in old_rows:
            for soldier_asm in row:
                if soldier_asm:
                    cursor.execute("UPDATE stratiotes SET mina_ypiresion = MAX(0, mina_ypiresion - 1) WHERE asm = ?", (soldier_asm,))
                    
        cursor.execute("DELETE FROM ypiresies WHERE imerominia LIKE ?", (start_date_pattern,))
        conn.commit()
        conn.close()
        return True
    
    conn.close()
    return False
