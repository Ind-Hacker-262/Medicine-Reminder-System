import flet as ft
import database
import subprocess
import os
import sys

# --- Startup Management ---
def get_startup_script_path():
    startup_dir = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup")
    return os.path.join(startup_dir, "MedicineReminder.vbs")

def is_startup_enabled():
    return os.path.exists(get_startup_script_path())

def toggle_startup(enable):
    script_path = get_startup_script_path()
    if enable:
        vbs_content = f'Set WshShell = CreateObject("WScript.Shell")\n'
        if getattr(sys, 'frozen', False):
            vbs_content += f'WshShell.Run """{sys.executable}"" --background", 0, False\n'
        else:
            scheduler_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scheduler.py")
            pythonw_path = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(pythonw_path):
                pythonw_path = sys.executable
            vbs_content += f'WshShell.Run """{pythonw_path}"" ""{scheduler_path}""", 0, False\n'
        try:
            with open(script_path, "w") as f:
                f.write(vbs_content)
        except Exception:
            pass
    else:
        if os.path.exists(script_path):
            try:
                os.remove(script_path)
            except Exception:
                pass

def main(page: ft.Page):
    page.title = "Medicine Reminder System"
    page.window_width = 600
    page.window_height = 800
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20

    # Initialize DB
    database.init_db()

    # Callback to update UI when data changes
    def update_ui():
        load_reminders()
        load_dashboard()
        page.update()

    # Start background scheduler
    def start_background_service():
        try:
            if getattr(sys, 'frozen', False):
                subprocess.Popen([sys.executable, "--background"], creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scheduler.py")
                pythonw_path = sys.executable.replace("python.exe", "pythonw.exe")
                if not os.path.exists(pythonw_path):
                    pythonw_path = sys.executable
                subprocess.Popen([pythonw_path, script_path], creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception:
            pass

    start_background_service()
    
    # Startup Toggle
    startup_switch = ft.Switch(
        label="Start automatically in background when PC turns on",
        value=is_startup_enabled(),
        on_change=lambda e: toggle_startup(e.control.value),
        active_color=ft.Colors.BLUE
    )

    # --- UI Elements ---
    
    # Header
    header = ft.Text(
        "Medicine Reminder System", 
        size=28, 
        weight=ft.FontWeight.BOLD, 
        text_align=ft.TextAlign.CENTER,
        color=ft.Colors.BLUE_700
    )

    # Dashboard
    total_text = ft.Text("Total: 0", size=16, weight=ft.FontWeight.BOLD)
    taken_text = ft.Text("Taken: 0", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
    missed_text = ft.Text("Missed: 0", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_600)
    
    dashboard_row = ft.Row([total_text, taken_text, missed_text], alignment=ft.MainAxisAlignment.SPACE_EVENLY)
    dashboard_card = ft.Card(
        content=ft.Container(content=dashboard_row, padding=15),
        elevation=4,
        margin=ft.Margin.symmetric(vertical=10)
    )

    def create_days_selector():
        c_everyday = ft.Checkbox(label="Everyday", value=True)
        # Set individual visibility to False initially since Everyday is True
        c_days = {d: ft.Checkbox(label=d, value=False, visible=False) for d in ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]}
        
        def update_visibility(e=None):
            # If everyday is checked, hide all day checkboxes
            if c_everyday.value:
                for cb in c_days.values():
                    cb.visible = False
                    cb.value = False
            else:
                for cb in c_days.values():
                    cb.visible = True
                
            # If any specific day is checked, hide everyday checkbox
            any_day_checked = any(cb.value for cb in c_days.values())
            if any_day_checked:
                c_everyday.visible = False
            else:
                c_everyday.visible = True
                
            page.update()

        c_everyday.on_change = update_visibility
        for cb in c_days.values():
            cb.on_change = update_visibility
            
        # Single row layout
        container = ft.Row([c_everyday] + list(c_days.values()), alignment=ft.MainAxisAlignment.CENTER)
        
        def get_selected():
            if c_everyday.value or not any(cb.value for cb in c_days.values()):
                return "Everyday"
            selected = [d for d, cb in c_days.items() if cb.value]
            return ",".join(selected)
            
        def set_selected(days_str):
            if days_str == "Everyday":
                c_everyday.value = True
                for cb in c_days.values():
                    cb.value = False
            else:
                c_everyday.value = False
                selected = days_str.split(",")
                for d, cb in c_days.items():
                    cb.value = (d in selected)
            update_visibility()
                    
        return container, get_selected, set_selected

    add_days_row, get_add_days, set_add_days = create_days_selector()

    # Add Reminder inputs
    name_input = ft.TextField(label="Medicine Name", expand=True, border_radius=8)
    time_input = ft.TextField(label="Time", width=80, border_radius=8, read_only=True)
    
    def handle_time_picker(e):
        if time_picker.value:
            time_input.value = time_picker.value.strftime("%H:%M")
            page.update()

    time_picker = ft.TimePicker(
        confirm_text="Confirm",
        error_invalid_text="Time out of range",
        help_text="Pick time for medicine",
        on_change=handle_time_picker
    )
    page.overlay.append(time_picker)
    
    def open_time_picker(e):
        time_picker.open = True
        page.update()

    time_btn = ft.IconButton(
        icon=ft.icons.Icons.ACCESS_TIME,
        tooltip="Pick Time",
        on_click=open_time_picker
    )
    
    def on_add_click(e):
        if name_input.value and time_input.value:
            database.add_reminder(name_input.value, time_input.value, get_add_days())
            name_input.value = ""
            time_input.value = ""
            set_add_days("Everyday")
            update_ui()
            page.snack_bar = ft.SnackBar(ft.Text("Reminder added!"), duration=2000)
            page.snack_bar.open = True
            page.update()
    
    add_btn = ft.Button(
        "Add", 
        icon=ft.icons.Icons.ADD, 
        on_click=on_add_click,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))
    )
    add_row = ft.Row([name_input, time_input, time_btn, add_btn], alignment=ft.MainAxisAlignment.CENTER)

    # Reminder List
    reminders_list = ft.ListView(expand=True, spacing=10)

    # Edit Dialog State
    edit_name = ft.TextField(label="Medicine Name")
    edit_time = ft.TextField(label="Time", width=90, read_only=True)
    edit_days_row, get_edit_days, set_edit_days = create_days_selector()
    current_edit_id = [None] # Use list to store state cleanly in nested scope
    
    def handle_edit_time_picker(e):
        if edit_time_picker.value:
            edit_time.value = edit_time_picker.value.strftime("%H:%M")
            page.update()
            
    edit_time_picker = ft.TimePicker(
        confirm_text="Confirm",
        help_text="Pick time for medicine",
        on_change=handle_edit_time_picker
    )
    page.overlay.append(edit_time_picker)
    
    def open_edit_time_picker(e):
        edit_time_picker.open = True
        page.update()
        
    edit_time_btn = ft.IconButton(icon=ft.icons.Icons.ACCESS_TIME, on_click=open_edit_time_picker)
    
    def save_edit(e):
        if current_edit_id[0] is not None:
            database.update_reminder(current_edit_id[0], edit_name.value, edit_time.value, get_edit_days())
            dialog.open = False
            update_ui()
            page.snack_bar = ft.SnackBar(ft.Text("Reminder updated!"), duration=2000)
            page.snack_bar.open = True
            page.update()
            
    def cancel_edit(e):
        dialog.open = False
        page.update()

    dialog = ft.AlertDialog(
        title=ft.Text("Edit Reminder"),
        content=ft.Column([edit_name, edit_days_row, ft.Row([edit_time, edit_time_btn])], tight=True),
        actions=[
            ft.TextButton("Save", on_click=save_edit),
            ft.TextButton("Cancel", on_click=cancel_edit)
        ]
    )
    page.dialog = dialog

    # Data loaders
    def load_dashboard():
        stats = database.get_dashboard_stats()
        total_text.value = f"Total: {stats['total']}"
        taken_text.value = f"Taken: {stats['taken']}"
        missed_text.value = f"Missed: {stats['missed']}"

    def create_reminder_row(reminder):
        def on_status_change(e):
            database.update_status(reminder['id'], e.control.value)
            update_ui()
            
        def on_delete(e):
            database.delete_reminder(reminder['id'])
            update_ui()
            page.snack_bar = ft.SnackBar(ft.Text("Reminder deleted!"), duration=2000)
            page.snack_bar.open = True
            page.update()

        def on_edit(e):
            current_edit_id[0] = reminder['id']
            edit_name.value = reminder['name']
            edit_time.value = reminder['time']
            set_edit_days(reminder.get('days', 'Everyday'))
            dialog.open = True
            page.update()

        status_dropdown = ft.Dropdown(
            options=[
                ft.dropdown.Option("Pending"),
                ft.dropdown.Option("Taken"),
                ft.dropdown.Option("Missed"),
            ],
            value=reminder['status'],
            width=120,
            on_select=on_status_change,
            text_size=14,
            height=40,
            content_padding=ft.Padding.symmetric(horizontal=10, vertical=0)
        )
        
        return ft.Card(
            elevation=2,
            content=ft.Container(
                padding=15,
                content=ft.Row([
                    ft.Column([
                        ft.Text(reminder['name'], weight=ft.FontWeight.BOLD, size=18, color=ft.Colors.BLUE_GREY_900),
                        ft.Text(f"Time: {reminder['time']}  |  Days: {reminder.get('days', 'Everyday')}", size=14, color=ft.Colors.BLUE_GREY_500)
                    ], expand=True),
                    status_dropdown,
                    ft.IconButton(icon=ft.icons.Icons.EDIT, icon_color=ft.Colors.BLUE, on_click=on_edit, tooltip="Edit"),
                    ft.IconButton(icon=ft.icons.Icons.DELETE, icon_color=ft.Colors.RED, on_click=on_delete, tooltip="Delete")
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER)
            )
        )

    def load_reminders():
        reminders = database.get_all_reminders()
        reminders_list.controls.clear()
        if not reminders:
            reminders_list.controls.append(
                ft.Container(
                    content=ft.Text("No reminders found. Add one above!", color=ft.Colors.GREY, italic=True),
                    alignment=ft.Alignment(0, 0),
                    padding=20
                )
            )
        else:
            for r in reminders:
                reminders_list.controls.append(create_reminder_row(r))

    # Initial Load
    load_dashboard()
    load_reminders()

    # Page Layout Assembly
    page.add(
        ft.Row([header], alignment=ft.MainAxisAlignment.CENTER),
        ft.Row([startup_switch], alignment=ft.MainAxisAlignment.CENTER),
        dashboard_card,
        ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
        ft.Text("Add New Reminder", size=20, weight=ft.FontWeight.W_600),
        add_row,
        add_days_row,
        ft.Divider(height=30, color=ft.Colors.BLUE_GREY_100),
        ft.Text("Your Reminders", size=20, weight=ft.FontWeight.W_600),
        reminders_list
    )

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--background":
        import scheduler
        _lock = scheduler.get_lock()
        s = scheduler.ReminderScheduler()
        s.run_forever()
    else:
        ft.run(main)
