from nicegui import ui
import db_manager  
import scheduler
from datetime import datetime, timedelta
import calendar
import sqlite3

db_manager.init_db()  

current_year = str(datetime.now().year)
current_month = f"{datetime.now().month:02d}"

# μήνες που έχουν εκδοθεί προγράμματα
def get_saved_months():
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT SUBSTR(imerominia, 1, 7) FROM ypiresies ORDER BY imerominia DESC")
    months = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    current_str = f"{datetime.now().year}-{datetime.now().month:02d}"
    if current_str not in months:
        months.insert(0, current_str)
    return months

# ανανέωση πινάκων και λιστών
def refresh_history_dropdown(dropdown_el):
    saved_months = get_saved_months()
    dropdown_el.options = {m: m for m in saved_months}
    dropdown_el.update()

def refresh_soldiers_table(container, soldier_select_el):
    container.clear()
    with container:
        rows = db_manager.get_all_stratiotes()
        table_rows = [
            {
                'asm': s[0], 'eponymo': s[2], 'onoma': s[1], 'monada': s[3], 
                'ikanotita': s[7], 'xreostoumena': s[4], 'mina_ypiresion': s[5], 'posto': s[6]
            }
            for s in rows
        ]
        
        columns = [
            {'name': 'asm', 'label': 'ΑΣΜ', 'field': 'asm', 'sortable': True},
            {'name': 'eponymo', 'label': 'Επώνυμο', 'field': 'eponymo', 'sortable': True},
            {'name': 'onoma', 'label': 'Όνομα', 'field': 'onoma', 'sortable': True},
            {'name': 'monada', 'label': 'Μονάδα', 'field': 'monada', 'sortable': True},
            {'name': 'ikanotita', 'label': 'Ικανότητα', 'field': 'ikanotita', 'sortable': True},
            {'name': 'posto', 'label': 'Πόστο', 'field': 'posto', 'sortable': True},
            {'name': 'xreostoumena', 'label': 'Χρωστούμενα', 'field': 'xreostoumena', 'sortable': True, 'style': 'font-weight: bold; color: #ffb300; font-size: 1rem;'},
            {'name': 'actions', 'label': 'Ενέργειες', 'field': 'actions'}
        ]
        
        with ui.table(columns=columns, rows=table_rows, row_key='asm').classes('w-full') as table:
            table.add_slot('body-cell-actions', '''
                <q-td :props="props">
                    <q-btn flat round dense icon="edit" color="blue" class="q-mr-sm" @click="$parent.$emit('edit', props.row)" />
                    <q-btn flat round dense icon="delete" color="red" @click="$parent.$emit('delete', props.row.asm)" />
                </q-td>
            ''')
            table.on('delete', lambda msg: delete_soldier_action(msg.args, container, soldier_select_el))
            table.on('edit', lambda msg: open_edit_dialog(msg.args, container, soldier_select_el))

def refresh_dropdowns(soldier_select_el):
    rows = db_manager.get_all_stratiotes()
    soldier_select_el.options = {s[0]: f"{s[2]} {s[1]} ({s[0]})" for s in rows}
    soldier_select_el.update()

def refresh_leaves_table(container, table_container_soldiers, soldier_select_el):
    container.clear()
    with container:
        conn = sqlite3.connect('army.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT k.id, k.stratiotis_asm, s.eponymo, s.onoma, k.imerominia, k.typos 
            FROM kolymata k 
            JOIN stratiotes s ON k.stratiotis_asm = s.asm
            ORDER BY k.imerominia DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            ui.label('Δεν υπάρχουν καταχωρημένες άδειες/κωλύματα.').classes('text-gray-400 italic mt-2')
            return
            
        table_rows = [
            {'id': r[0], 'asm': r[1], 'soldier': f"{r[2]} {r[3]} ({r[1]})", 'date': r[4], 'type': r[5]}
            for r in rows
        ]
        
        columns = [
            {'name': 'date', 'label': 'Ημερομηνία', 'field': 'date', 'sortable': True, 'align': 'left'},
            {'name': 'soldier', 'label': 'Στρατιώτης', 'field': 'soldier', 'sortable': True, 'align': 'left'},
            {'name': 'type', 'label': 'Τύπος', 'field': 'type', 'sortable': True, 'align': 'center'},
            {'name': 'actions', 'label': 'Αφαίρεση', 'field': 'actions', 'align': 'center'}
        ]
        
        ui.label('Λίστα Καταχωρημένων Αδειών / Κωλυμάτων').classes('text-lg font-bold text-amber-400 mt-4')
        with ui.table(columns=columns, rows=table_rows, row_key='id').classes('w-full border dense') as table:
            table.add_slot('body-cell-actions', '''
                <q-td :props="props" class="text-center">
                    <q-btn flat round dense icon="delete" color="red" @click="$parent.$emit('delete_leave', props.row)" />
                </q-td>
            ''')
            table.on('delete_leave', lambda msg: delete_leave_action(msg.args, container, table_container_soldiers, soldier_select_el))

def refresh_schedule_table(container, year, month):
    container.clear()
    with container:
        soldiers = db_manager.get_all_stratiotes()
        if not soldiers:
            ui.label('Προσθέστε πρώτα στρατιώτες για να εμφανιστεί το πλάνο.').classes('text-gray-400 italic px-4')
            return
            
        conn = sqlite3.connect('army.db')
        cursor = conn.cursor()
        start_date_pattern = f"{year}-{month:02d}-%"
        cursor.execute("SELECT * FROM ypiresies WHERE imerominia LIKE ? ORDER BY imerominia ASC", (start_date_pattern,))
        rows = cursor.fetchall()
        
        cursor.execute("SELECT stratiotis_asm, imerominia, typos FROM kolymata WHERE imerominia LIKE ?", (start_date_pattern,))
        kolymata_rows = cursor.fetchall()
        conn.close()

        leaves_map = {}
        for asm, imer, typos in kolymata_rows:
            if imer not in leaves_map:
                leaves_map[imer] = {}
            leaves_map[imer][asm] = typos

        if not rows:
            ui.label(f'Δεν υπάρχει εκδομένο πρόγραμμα για τον μήνα {month:02d}/{year}.').classes('text-gray-400 italic px-4 text-lg')
            return

        schedule_matrix = {}
        # μετρητές του μήνα ανά στρατιώτη
        monthly_counts = {s[0]: {'total': 0, 'th': 0, 'sk': 0} for s in soldiers}

        positions = [
            ('Θ1', 1), ('Θ1-Επ', 2), ('Θ2', 3), ('Θ2-Επ', 4), ('Θ3', 5), ('Θ3-Επ', 6),
            ('ΣΚ1', 7), ('ΣΚ1-Επ', 8), ('ΣΚ1Φ', 9), ('ΣΚ1Φ-Επ', 10),
            ('ΣΚ2', 11), ('ΣΚ2-Επ', 12), ('ΣΚ2Φ', 13), ('ΣΚ2Φ-Επ', 14),
            ('ΣΚ3', 15), ('ΣΚ3-Επ', 16), ('ΣΚ3Φ', 17), ('ΣΚ3Φ-Επ', 18)
        ]

        for r in rows:
            date_str = r[0]
            schedule_matrix[date_str] = {}
            for pos_name, index in positions:
                soldier_asm = r[index]
                if soldier_asm:
                    if soldier_asm in schedule_matrix[date_str]:
                        schedule_matrix[date_str][soldier_asm] += f", {pos_name}"
                    else:
                        schedule_matrix[date_str][soldier_asm] = pos_name
                    
                    if soldier_asm in monthly_counts:
                        monthly_counts[soldier_asm]['total'] += 1
                        # αν ξεκινάει από Θ είναι θαλαμοφύλακας, αλλιώς σκοπιά
                        if pos_name.startswith('Θ'):
                            monthly_counts[soldier_asm]['th'] += 1
                        else:
                            monthly_counts[soldier_asm]['sk'] += 1

        ui.label(f'Μηνιαίο Grid Υπηρεσιών ({month:02d}/{year})').classes('text-xl font-bold text-primary mt-2 print-title')
        
        columns = [
            {
                'name': 'soldier', 'label': 'Στρατιώτης (ΑΣΜ)', 'field': 'soldier', 
                'sortable': True, 'align': 'left', 'style': 'min-width: 200px; font-weight: bold;'
            }
        ]
        
        _, num_days = calendar.monthrange(int(year), int(month))
        for day in range(1, num_days + 1):
            date_str = f"{year}-{month:02d}-{day:02d}"
            try:
                dt_obj = datetime.strptime(date_str, "%Y-%m-%d")
                days_gr = ["Δ", "Τρ", "Τε", "Π", "Πα", "Σ", "Κ"]
                col_label = f"{day:02d} ({days_gr[dt_obj.weekday()]})"
            except:
                col_label = f"{day:02d}"
                
            columns.append({'name': f'day_{day}', 'label': col_label, 'field': f'day_{day}', 'align': 'center', 'style': 'min-width: 85px;'})

        table_rows = []
        for s in soldiers:
            asm = s[0]
            fullname = f"{s[2]} {s[1][0]}. ({asm})"
            row_data = {'soldier': fullname, 'asm': asm}
            
            for day in range(1, num_days + 1):
                date_str = f"{year}-{month:02d}-{day:02d}"
                
                if date_str in leaves_map and asm in leaves_map[date_str]:
                    row_data[f'day_{day}'] = leaves_map[date_str][asm]
                elif date_str in schedule_matrix and asm in schedule_matrix[date_str]:
                    row_data[f'day_{day}'] = schedule_matrix[date_str][asm]
                elif s[6] == 'ΜΟΝΤΕΡ ΤΟΥ ΜΗΝΑ' and date_str in schedule_matrix:
                    row_data[f'day_{day}'] = 'ΜΟΝΤΕΡ'
                else:
                    row_data[f'day_{day}'] = '-'
                    
            table_rows.append(row_data)

        with ui.table(columns=columns, rows=table_rows, row_key='soldier').classes('w-full border text-base mb-8 print-table').props('flat bordered wrap-cells dense') as grid_table:
            for day in range(1, num_days + 1):
                grid_table.add_slot(f'body-cell-day_{day}', f'''
                    <q-td :props="props">
                        <span v-if="props.value === 'ΑΔΕΙΑ'" class="bg-red-900 text-red-200 px-2 py-1 rounded text-bold text-xs block">ΑΔΕΙΑ</span>
                        <span v-else-if="props.value === 'ΕΛΕΥΘΕΡΟΣ'" class="bg-amber-900 text-amber-200 px-1 py-1 rounded text-bold text-xs block">ΕΛΕΥΘΕΡΟΣ</span>
                        <span v-else-if="props.value === 'ΜΟΝΤΕΡ'" class="text-gray-500 italic block">ΜΟΝΤΕΡ</span>
                        <span v-else-if="props.value === '-'" class="text-gray-600">-</span>
                        <span v-else class="text-white text-bold">{{{{ props.value }}}}</span>
                    </q-td>
                ''')

        # σύνοψη αδειών του μήνα
        ui.label(f'Συγκεντρωτικό Ημερολόγιο Αδειών Μήνα ({month:02d}/{year})').classes('text-xl font-bold text-amber-400 mt-4 print-title')
        leaves_summary_rows = []
        for s in soldiers:
            asm = s[0]
            fullname = f"{s[2]} {s[1]} ({asm})"
            active_leave_start = None
            last_leave_date = None
            current_type = None
            
            for day in range(1, num_days + 1):
                date_str = f"{year}-{month:02d}-{day:02d}"
                if date_str in leaves_map and asm in leaves_map[date_str]:
                    typos_adeias = leaves_map[date_str][asm]
                    if active_leave_start is None:
                        active_leave_start = date_str
                        current_type = typos_adeias
                    elif typos_adeias != current_type:
                        leaves_summary_rows.append({
                            'soldier': fullname, 'type': current_type, 'from': active_leave_start, 'to': last_leave_date
                        })
                        active_leave_start = date_str
                        current_type = typos_adeias
                    last_leave_date = date_str
                else:
                    if active_leave_start is None:
                        continue
                    leaves_summary_rows.append({
                        'soldier': fullname, 'type': current_type, 'from': active_leave_start, 'to': last_leave_date
                    })
                    active_leave_start = None
                    last_leave_date = None
                    current_type = None
                    
            if active_leave_start is not None:
                leaves_summary_rows.append({
                    'soldier': fullname, 'type': current_type, 'from': active_leave_start, 'to': last_leave_date
                })

        summary_columns = [
            {'name': 'soldier', 'label': 'Στρατιώτης', 'field': 'soldier', 'align': 'left', 'sortable': True},
            {'name': 'type', 'label': 'Τύπος Κατάστασης', 'field': 'type', 'align': 'center'},
            {'name': 'from', 'label': 'Από Ημερομηνία', 'field': 'from', 'align': 'center', 'sortable': True},
            {'name': 'to', 'label': 'Έως Ημερομηνία', 'field': 'to', 'align': 'center', 'sortable': True}
        ]
        
        if leaves_summary_rows:
            ui.table(columns=summary_columns, rows=leaves_summary_rows, row_key='soldier').classes('w-full max-w-4xl border text-base mb-6 print-table').props('flat bordered dense')
        else:
            ui.label('Δεν υπάρχουν καταχωρημένες άδειες/κωλύματα γι\' αυτόν τον μήνα.').classes('text-gray-400 italic mb-6 block text-sm')

        # σύνολα του μήνα με Θ και ΣΚ
        ui.label(f'Συγκεντρωτικό Σύνολο Υπηρεσιών Μήνα ({month:02d}/{year})').classes('text-xl font-bold text-green-400 mt-6 no-print')
        stats_columns = [
            {'name': 'asm', 'label': 'ΑΣΜ', 'field': 'asm', 'align': 'left', 'sortable': True},
            {'name': 'eponymo', 'label': 'Επώνυμο', 'field': 'eponymo', 'align': 'left', 'sortable': True},
            {'name': 'onoma', 'label': 'Όνομα', 'field': 'onoma', 'align': 'left', 'sortable': True},
            {'name': 'monada', 'label': 'Μονάδα', 'field': 'monada', 'align': 'center', 'sortable': True},
            {'name': 'posto', 'label': 'Πόστο', 'field': 'posto', 'align': 'center', 'sortable': True},
            {'name': 'th', 'label': 'Σύνολο Θ', 'field': 'th', 'align': 'center', 'sortable': True, 'style': 'color: #38bdf8;'},
            {'name': 'sk', 'label': 'Σύνολο ΣΚ', 'field': 'sk', 'align': 'center', 'sortable': True, 'style': 'color: #f43f5e;'},
            {'name': 'total', 'label': 'Γενικό Σύνολο Μήνα', 'field': 'total', 'align': 'center', 'sortable': True, 'style': 'font-weight: bold; color: #4ade80; font-size: 1.1rem;'}
        ]
        stats_rows = []
        for s in soldiers:
            asm = s[0]
            counts = monthly_counts.get(asm, {'total': 0, 'th': 0, 'sk': 0})
            stats_rows.append({
                'asm': asm, 'eponymo': s[2], 'onoma': s[1], 'monada': s[3], 'posto': s[6], 
                'th': counts['th'], 'sk': counts['sk'], 'total': counts['total']
            })
        ui.table(columns=stats_columns, rows=stats_rows, row_key='asm').classes('w-full max-w-4xl border text-base no-print').props('flat bordered dense')

# ενέργειες κουμπιών
def add_soldier_action(asm_in, name_in, epon_in, monada_in, posto_in, ikanotita_in, container, soldier_select_el):
    asm = asm_in.value.strip()
    onoma = name_in.value.strip().upper()
    eponymo = epon_in.value.strip().upper()
    monada = monada_in.value
    posto = posto_in.value
    ikanotita = ikanotita_in.value
    
    if asm and onoma and eponymo and monada and posto and ikanotita:
        try:
            db_manager.add_stratiotis(asm, onoma, eponymo, monada, ikanotita)
            if posto != 'ΑΠΛΟΣ':
                db_manager.update_stratiotis(asm, onoma, eponymo, monada, posto, ikanotita)
                
            ui.notify(f'Ο {ikanotita} {eponymo} {onoma} προστέθηκε!', type='positive')
            asm_in.value = ''; name_in.value = ''; epon_in.value = ''
            refresh_soldiers_table(container, soldier_select_el)
            refresh_dropdowns(soldier_select_el)
        except sqlite3.IntegrityError:
            ui.notify('Το ΑΣΜ αυτό υπάρχει ήδη!', type='negative')
    else:
        ui.notify('Συμπλήρωσε όλα τα πεδία!', type='warning')

def delete_soldier_action(asm, container, soldier_select_el):
    db_manager.delete_stratiotis(asm)
    ui.notify(f'Ο στρατιώτης με ΑΣΜ {asm} αφαιρέθηκε!', type='warning')
    refresh_soldiers_table(container, soldier_select_el)
    refresh_dropdowns(soldier_select_el)

def open_edit_dialog(row_data, container, soldier_select_el):
    with ui.dialog() as edit_dialog, ui.card().classes('w-96 p-4 gap-4'):
        ui.label('Επεξεργασία Στοιχείων').classes('text-lg font-bold text-primary')
        asm_edit = ui.input(label='ΑΣΜ (Δεν αλλάζει)', value=row_data['asm']).props('disable')
        epon_edit = ui.input(label='Επώνυμο', value=row_data['eponymo'])
        name_edit = ui.input(label='Όνομα', value=row_data['onoma'])
        
        ikanotita_edit = ui.select(options=['Ι1', 'Ι2', 'Ι3', 'Ι4'], value=row_data['ikanotita'], label='Στρατιωτική Ικανότητα')
        posto_edit = ui.select(options=['ΑΠΛΟΣ', 'ΟΔΗΓΟΣ', 'ΜΟΝΤΕΡ ΤΟΥ ΜΗΝΑ', 'ΓΡΑΦΕΑΣ', 'ΜΑΓΕΙΡΑΣ', 'ΚΨΜ'], value=row_data['posto'], label='Πόστο')
        monada_edit = ui.select(options=['ΤΟΜΣ', 'ΓΥΣ', 'ΤΥΣ'], value=row_data['monada'], label='Μονάδα')
        
        posto_edit.on_value_change(lambda e: handle_posto_change(e, monada_edit))
        
        def save_changes():
            onoma_val = name_edit.value.strip().upper()
            epon_val = epon_edit.value.strip().upper()
            if onoma_val and epon_val:
                db_manager.update_stratiotis(row_data['asm'], onoma_val, epon_val, monada_edit.value, posto_edit.value, ikanotita_edit.value)
                ui.notify('Τα στοιχεία ενημερώθηκαν επιτυχώς!', type='positive')
                edit_dialog.close()
                refresh_soldiers_table(container, soldier_select_el)
                refresh_dropdowns(soldier_select_el)
            else:
                ui.notify('Συμπλήρωσε Όνομα και Επώνυμο!', type='warning')
                
        with ui.row().classes('w-full justify-end gap-2 mt-2'):
            ui.button('Ακύρωση', on_click=edit_dialog.close).props('flat')
            ui.button('Αποθήκευση', on_click=save_changes).classes('bg-blue-600')
            
    edit_dialog.open()

def add_leave_action(soldier_asm, start_date, end_date, leave_type, table_container_soldiers, table_container_leaves):
    if not soldier_asm or not start_date.value or not end_date.value:
        ui.notify('Συμπλήρωσε όλα τα πεδία!', type='warning')
        return
    try:
        start_cleaned = start_date.value.strip().replace('/', '-')
        end_cleaned = end_date.value.strip().replace('/', '-')
        start_dt = datetime.strptime(start_cleaned, "%Y-%m-%d")
        end_dt = datetime.strptime(end_cleaned, "%Y-%m-%d")
        if start_dt > end_dt:
            ui.notify('Λάθος ημερομηνίες!', type='negative')
            return
            
        current_dt = start_dt
        days_count = 0
        
        while current_dt <= end_dt:
            db_manager.add_adeia(soldier_asm, current_dt.strftime("%Y-%m-%d"), leave_type.value)
            days_count += 1
            current_dt += timedelta(days=1)
            
        if leave_type.value == 'ΑΔΕΙΑ':
            calculated_debts = max(1, (days_count + 2) // 3)
            
            conn = sqlite3.connect('army.db')
            cursor = conn.cursor()
            cursor.execute('UPDATE stratiotes SET xreostoumena = xreostoumena + ? WHERE asm = ?', (calculated_debts, soldier_asm))
            conn.commit()
            conn.close()
            ui.notify(f'Καταχωρήθηκε η άδεια ({days_count} μέρες) και προστέθηκαν +{calculated_debts} Χρεωστούμενες Υπηρεσίες!', type='positive')
        else:
            ui.notify(f'Καταχωρήθηκε το κώλυμα ({days_count} μέρες).', type='positive')
            
        refresh_soldiers_table(table_container_soldiers, soldier_select)
        refresh_leaves_table(table_container_leaves, table_container_soldiers, soldier_select)
        start_date.value = ''; end_date.value = ''
    except Exception as e:
        ui.notify(f'Σφάλμα: {str(e)}', type='negative')

def delete_leave_action(row_data, leaves_container, soldiers_container, soldier_select_el):
    leave_id = row_data['id']
    soldier_asm = row_data['asm']
    leave_type = row_data['type']
    
    conn = sqlite3.connect('army.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM kolymata WHERE id = ?', (leave_id,))
    
    if leave_type == 'ΑΔΕΙΑ':
        cursor.execute('UPDATE stratiotes SET xreostoumena = MAX(0, xreostoumena - 1) WHERE asm = ?', (soldier_asm,))
        
    conn.commit()
    conn.close()
    
    ui.notify('Η άδεια αφαιρέθηκε και τα χρεωστούμενα ενημερώθηκαν!', type='warning')
    refresh_leaves_table(leaves_container, soldiers_container, soldier_select_el)
    refresh_soldiers_table(soldiers_container, soldier_select_el)

def generate_schedule_action(year_input, month_input, day_input, container, history_dropdown):
    try:
        y = int(year_input.value); m = int(month_input.value); d = int(day_input.value)
        scheduler.generate_month_schedule(y, m, start_from_day=d)
        ui.notify('Το πρόγραμμα ενημερώθηκε!', type='positive')
        refresh_history_dropdown(history_dropdown)
        history_dropdown.value = f"{y}-{m:02d}"
        refresh_schedule_table(container, y, m)
    except ValueError:
        ui.notify('Έγκυρα δεδομένα παρακαλώ!', type='negative')

def delete_schedule_action(year_input, month_input, container, history_dropdown):
    try:
        y = int(year_input.value); m = int(month_input.value)
        deleted = scheduler.delete_month_schedule(y, m)
        if deleted:
            ui.notify(f'Το πρόγραμμα του μήνα {m:02d}/{y} διαγράφηκε!', type='warning')
        else:
            ui.notify('Δεν βρέθηκε πρόγραμμα.', type='info')
        refresh_history_dropdown(history_dropdown)
        history_dropdown.value = f"{current_year}-{current_month}"
        refresh_schedule_table(container, int(current_year), int(current_month))
    except ValueError:
        ui.notify('Δώσε έγκυρο Έτος και Μήνα!', type='negative')

def load_from_history(selected_value, container):
    if selected_value:
        year_part, month_part = selected_value.split('-')
        refresh_schedule_table(container, int(year_part), int(month_part))

def handle_posto_change(e, monada_dropdown):
    if e.value == 'ΟΔΗΓΟΣ':
        monada_dropdown.value = 'ΓΥΣ'
    elif e.value == 'ΜΟΝΤΕΡ ΤΟΥ ΜΗΝΑ':
        monada_dropdown.value = 'ΤΥΣ'

# διεπαφή
ui.dark_mode(True)

# css για την εκτύπωση σε Α4
ui.add_head_html('''
<style>
@media print {
    body { background-color: white !important; color: black !important; }
    .no-print, button, header, .q-tabs, .q-tab-panels, .bg-gray-900, .q-btn { display: none !important; }
    .print-table { display: table !important; width: 100% !important; color: black !important; border-collapse: collapse !important; }
    .print-table th, .print-table td { border: 1px solid black !important; color: black !important; background: transparent !important; padding: 4px !important; font-size: 10px !important; }
    .print-title { color: black !important; font-size: 16px !important; margin-bottom: 10px !important; }
    .bg-red-900 { background: #ffcccc !important; color: #cc0000 !important; border: 1px solid red !important; }
    .bg-amber-900 { background: #fff3cd !important; color: #856404 !important; border: 1px solid orange !important; }
    .text-white { color: black !important; }
}
</style>
''')

with ui.row().classes('w-full justify-center my-4 no-print'):
    ui.label('Σύστημα Έκδοσης Υπηρεσιών Λόχου').classes('text-3xl font-bold text-primary')

initial_soldiers = {s[0]: f"{s[2]} {s[1]} ({s[0]})" for s in db_manager.get_all_stratiotes()}
soldier_select = ui.select(options=initial_soldiers, label='Επιλογή Στρατιώτη').classes('w-full')
soldier_select.set_visibility(False)

with ui.tabs().classes('w-full justify-center no-print') as tabs:
    tab_soldiers = ui.tab('Στρατιώτες', icon='people')
    tab_leaves = ui.tab('Άδειες / Κωλύματα', icon='event_busy')
    tab_schedule = ui.tab('Πλάνο Υπηρεσιών', icon='calendar_month')

with ui.tab_panels(tabs, value=tab_soldiers).classes('w-full px-6 mt-4'):
    
    # tab στρατιώτες
    with ui.tab_panel(tab_soldiers):
        ui.label('Διαχείριση Δύναμης Λόχου').classes('text-xl font-semibold mb-4')
        with ui.column().classes('w-full max-w-2xl gap-3 mb-6 p-4 bg-gray-900 rounded-lg'):
            with ui.row().classes('w-full gap-4'):
                asm_input = ui.input(label='ΑΣΜ').classes('w-32')
                epon_input = ui.input(label='Επώνυμο').classes('w-44')
                name_input = ui.input(label='Όνομα').classes('w-44')
            with ui.row().classes('w-full gap-4 items-center'):
                ikanotita_input = ui.select(options=['Ι1', 'Ι2', 'Ι3', 'Ι4'], value='Ι1', label='Ικανότητα').classes('w-24')
                posto_input = ui.select(options=['ΑΠΛΟΣ', 'ΟΔΗΓΟΣ', 'ΜΟΝΤΕΡ ΤΟΥ ΜΗΝΑ', 'ΓΡΑΦΕΑΣ', 'ΜΑΓΕΙΡΑΣ', 'ΚΨΜ'], value='ΑΠΛΟΣ', label='Πόστο', 
                                        on_change=lambda e: handle_posto_change(e, monada_input)).classes('w-48')
                monada_input = ui.select(options=['ΤΟΜΣ', 'ΓΥΣ', 'ΤΥΣ'], value='ΤΟΜΣ', label='Μονάδα').classes('w-32')
                ui.button('Προσθήκη', on_click=lambda: add_soldier_action(asm_input, name_input, epon_input, monada_input, posto_input, ikanotita_input, table_container, soldier_select)).props('icon=add').classes('bg-blue-600')
        
        table_container = ui.element('div').classes('w-full')
        refresh_soldiers_table(table_container, soldier_select)

    # tab άδειες
    with ui.tab_panel(tab_leaves):
        ui.label('Καταχώρηση Αδειών & Κωλυμάτων').classes('text-xl font-semibold mb-2')
        with ui.row().classes('w-full gap-8 items-start'):
            # αριστερά η φόρμα
            with ui.column().classes('w-full max-w-sm gap-4 bg-gray-900 p-4 rounded-lg') as left_column:
                soldier_select.move(left_column)
                soldier_select.set_visibility(True)
                
                with ui.row().classes('w-full gap-4 items-center'):
                    with ui.row().classes('w-5/12 items-center gap-0 no-wrap'):
                        start_date = ui.input('Από (YYYY-MM-DD)').classes('w-full')
                        with ui.dialog() as start_dialog:
                            with ui.card().classes('items-center p-4'):
                                ui.date().bind_value(start_date)
                                ui.button('Κλείσιμο', on_click=start_dialog.close).classes('mt-2 bg-blue-600 w-full')
                        ui.button(icon='event', on_click=start_dialog.open).props('flat').classes('mt-4')

                    with ui.row().classes('w-5/12 items-center gap-0 no-wrap'):
                        end_date = ui.input('Έως (YYYY-MM-DD)').classes('w-full')
                        with ui.dialog() as end_dialog:
                            with ui.card().classes('items-center p-4'):
                                ui.date().bind_value(end_date).props(
                                    f':options="date => date >= \'{start_date.value.replace("-", "/") if start_date.value else "1970/01/01"}\'"'
                                )
                                ui.button('Κλείσιμο', on_click=end_dialog.close).classes('mt-2 bg-blue-600 w-full')
                        ui.button(icon='event', on_click=end_dialog.open).props('flat').classes('mt-4')
                
                leave_type = ui.select(options={'ΑΔΕΙΑ': 'Κανονική Άδεια', 'ΕΛΕΥΘΕΡΟΣ': 'Ελεύθερος Υπηρεσίας (Κώλυμα)'}, value='ΑΔΕΙΑ', label='Τύπος').classes('w-full')
                ui.button('Καταχώρηση', on_click=lambda: add_leave_action(soldier_select.value, start_date, end_date, leave_type, table_container, leaves_table_container)).classes('w-full mt-2').props('icon=check')
            
            # δεξιά ο πίνακας με τις άδειες
            leaves_table_container = ui.element('div').classes('flex-1')

        refresh_leaves_table(leaves_table_container, table_container, soldier_select)

    # tab πλάνο υπηρεσιών
    with ui.tab_panel(tab_schedule):
        saved_months_dict = {m: m for m in get_saved_months()}
        initial_history_value = f"{current_year}-{current_month}"
        if initial_history_value not in saved_months_dict:
            saved_months_dict[initial_history_value] = initial_history_value

        with ui.row().classes('w-full items-center mb-6 p-4 bg-gray-900 rounded-lg gap-4 justify-between no-print'):
            with ui.row().classes('items-center gap-3'):
                ui.label('Διαχείριση:').classes('font-bold text-gray-300')
                year_input = ui.input(label='Έτος', value=current_year).classes('w-28')
                month_input = ui.input(label='Μήνας', value=current_month).classes('w-24')
                day_input = ui.input(label='Από Ημέρα', value='1').classes('w-24')
                
                ui.button('Έκδοση', on_click=lambda: generate_schedule_action(year_input, month_input, day_input, schedule_container, history_dropdown)).props('icon=bolt_loading').classes('bg-green-600 text-white')
                ui.button('Εκτύπωση', on_click=lambda: ui.run_javascript('window.print()')).props('icon=print').classes('bg-blue-600 text-white')
                ui.button('Διαγραφή Μήνα', on_click=lambda: delete_schedule_action(year_input, month_input, schedule_container, history_dropdown)).props('icon=delete_forever').classes('bg-red-700 text-white')
                ui.button('Προβολή', on_click=lambda: refresh_schedule_table(schedule_container, int(year_input.value), int(month_input.value))).props('icon=visibility').classes('px-4')
            
            with ui.row().classes('items-center gap-3'):
                ui.label('Προβολή Προγράμματος Μήνα:').classes('font-bold text-blue-400')
                history_dropdown = ui.select(
                    options=saved_months_dict, 
                    value=initial_history_value, 
                    on_change=lambda e: load_from_history(e.value, schedule_container)
                ).classes('w-44 bg-gray-800 text-white rounded px-2')

        schedule_container = ui.element('div').classes('w-full max-w-full overflow-x-auto mt-4')
        refresh_schedule_table(schedule_container, int(current_year), int(current_month))

try:
    ui.run(
        title='Army Scheduler', 
        reload=False, 
        port=8080, 
        native=True, 
        window_size=(1300, 850)
    )
except KeyboardInterrupt:
    print("\n👋 Ο Server έκλεισε επιτυχώς. Τα λέμε!")
