"""
PEOPLE_GUI.PY - Presentation Layer
================================
This file handles ALL GUI operations using Tkinter.
It imports database_operations.py to access business logic.

Think of this as the "HOW" - how do we show data to the user?
The database_operations.py file is the "WHAT" - what operations can we perform?

Key Pattern: GUI methods call database functions, then update the display.
Flow: User Action → GUI Method → Database Function → Update GUI
"""

import tkinter as tk
from tkinter import messagebox, ttk
import database_operations as database # Our business logic layer


# =============================================================================
# APPEARANCE SETTINGS - Change the look of the whole program in one place
# =============================================================================

FONT_FAMILY = 'Arial'
FONT_BODY = (FONT_FAMILY, 15)             # Data and entry fields
FONT_LABEL = (FONT_FAMILY, 15, 'bold')    # Field names
FONT_BUTTON = (FONT_FAMILY, 14, 'bold')
FONT_TITLE = (FONT_FAMILY, 26, 'bold')    # Main window heading
FONT_SUBTITLE = (FONT_FAMILY, 14)
FONT_DIALOG_TITLE = (FONT_FAMILY, 20, 'bold')
FONT_SMALL = (FONT_FAMILY, 13)

COLOR_HEADER = '#1F3A5F'      # Dark navy band across the top
COLOR_HEADER_TEXT = '#FFFFFF'
COLOR_HEADER_SUBTEXT = '#C9D6E8'
COLOR_BACKGROUND = '#F4F6F9'  # Light gray window background
COLOR_SURFACE = '#FFFFFF'     # White rows and entry fields
COLOR_STRIPE = '#EDF1F7'      # Every other row in the list
COLOR_TEXT = '#1F2937'
COLOR_MUTED = '#5B6676'
COLOR_ACCENT = '#2563EB'      # Blue for the main action buttons
COLOR_ACCENT_ACTIVE = '#1D4ED8'
COLOR_DANGER = '#B91C1C'      # Red for Delete
COLOR_DANGER_ACTIVE = '#991B1B'
COLOR_NEUTRAL = '#E2E8F0'     # Gray for Cancel / Close
COLOR_NEUTRAL_ACTIVE = '#CBD5E1'

# Choices for the State dropdown on the add and edit forms
US_STATES = (
    'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'DC', 'FL', 'GA', 'HI',
    'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 'MA', 'MI', 'MN',
    'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC', 'ND', 'OH',
    'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA',
    'WV', 'WI', 'WY',
)


class CRUDApplication:
    """
    Main application class that manages the GUI and interacts with database.

    This class follows the principle: "Don't talk to the database directly,
    use the database module's functions instead."
    """

    def __init__(self, root):
        """
        Initialize the application window and all GUI components.

        Parameters:
            root: The main Tkinter window (Tk instance)
        """
        self.root = root
        self.root.title("People Directory")
        self.root.geometry("1150x640")
        self.root.minsize(900, 480)
        self.root.configure(bg=COLOR_BACKGROUND)

        # Initialize database - safe to call every time
        database.create_database()

        # Build the GUI components
        self.create_styles()
        self.create_menu()
        self.create_main_layout()

        # Load initial data
        self.refresh_list()


    # =========================================================================
    # GUI SETUP METHODS - Build the interface
    # =========================================================================

    def create_styles(self):
        """
        Define the fonts and colors used by every widget in the program.

        The 'clam' theme is used because it lets us set our own button and
        table colors on every operating system. Each style has a name
        (for example 'Primary.TButton') that widgets ask for when created.
        """
        style = ttk.Style(self.root)
        style.theme_use('clam')

        # Frames and labels
        style.configure('TFrame', background=COLOR_BACKGROUND)
        style.configure('TLabel', background=COLOR_BACKGROUND,
                        foreground=COLOR_TEXT, font=FONT_BODY)
        style.configure('Field.TLabel', font=FONT_LABEL)
        style.configure('Hint.TLabel', foreground=COLOR_MUTED, font=FONT_SMALL)
        style.configure('DialogTitle.TLabel', font=FONT_DIALOG_TITLE,
                        foreground=COLOR_HEADER)

        # Buttons - one base look, then three color variations
        style.configure('TButton', font=FONT_BUTTON, padding=(18, 9),
                        borderwidth=0, focusthickness=0)
        style.configure('Primary.TButton', background=COLOR_ACCENT,
                        foreground='#FFFFFF')
        style.map('Primary.TButton',
                  background=[('active', COLOR_ACCENT_ACTIVE)])
        style.configure('Danger.TButton', background=COLOR_DANGER,
                        foreground='#FFFFFF')
        style.map('Danger.TButton',
                  background=[('active', COLOR_DANGER_ACTIVE)])
        style.configure('Neutral.TButton', background=COLOR_NEUTRAL,
                        foreground=COLOR_TEXT)
        style.map('Neutral.TButton',
                  background=[('active', COLOR_NEUTRAL_ACTIVE)])

        # Entry fields and the State dropdown
        style.configure('TEntry', padding=6, fieldbackground=COLOR_SURFACE)
        style.configure('TCombobox', padding=6, fieldbackground=COLOR_SURFACE)
        style.map('TCombobox',
                  fieldbackground=[('readonly', COLOR_SURFACE)])
        # The dropdown list itself is a classic Tk widget, so it gets its
        # font from the option database instead of from a ttk style
        self.root.option_add('*TCombobox*Listbox.font', FONT_BODY)

        # The people table on the main window
        style.configure('Treeview', font=FONT_BODY, rowheight=36,
                        background=COLOR_SURFACE,
                        fieldbackground=COLOR_SURFACE,
                        foreground=COLOR_TEXT, borderwidth=0)
        style.configure('Treeview.Heading', font=FONT_LABEL, padding=(8, 8),
                        background=COLOR_NEUTRAL, foreground=COLOR_TEXT)
        style.map('Treeview',
                  background=[('selected', COLOR_ACCENT)],
                  foreground=[('selected', '#FFFFFF')])


    def create_menu(self):
        """
        Create the top menu bar with all CRUD operations listed under "Actions". Note that this menu contains
        two additional operations - REFRESH list and EXIT.

        Menu Structure:
            Actions
                ├── Add Person
                ├── Read Person
                ├── Edit Person
                ├── Delete Person
                ├── (separator)
                ├── Refresh List
                ├── (separator)
                └── Exit
        """
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # Create "Actions" dropdown menu
        crud_menu = tk.Menu(menubar, tearoff=0, font=FONT_SMALL)
        menubar.add_cascade(label="Actions", menu=crud_menu)

        # Add menu items that call our CRUD methods
        crud_menu.add_command(label="Add Person", command=self.add_person)
        crud_menu.add_command(label="Read Person", command=self.read_person)
        crud_menu.add_command(label="Edit Person", command=self.edit_person)
        crud_menu.add_command(label="Delete Person", command=self.delete_person)
        crud_menu.add_separator()
        crud_menu.add_command(label="Refresh List", command=self.refresh_list)
        crud_menu.add_separator()
        crud_menu.add_command(label="Exit", command=self.root.quit)


    def create_main_layout(self):
        """
        Create the main window layout with the people table and buttons.

        Layout Structure:
            ┌───────────────────────────────────────────┐
            │  People Directory          (navy header)  │
            ├───────────────────────────────────────────┤
            │  ID │ Name │ Job Title │ Email │ Location │
            │     [Table of people with scrollbar]      │
            │                                           │
            ├───────────────────────────────────────────┤
            │ 6 people      [Add] [Read] [Edit] [Delete]│
            └───────────────────────────────────────────┘

        The table shows one person per row. Double-clicking a row opens
        that person's details (same as the Read button).
        """
        # Header band across the top
        header = tk.Frame(self.root, bg=COLOR_HEADER)
        header.pack(fill=tk.X)
        tk.Label(header, text="People Directory", font=FONT_TITLE,
                 bg=COLOR_HEADER, fg=COLOR_HEADER_TEXT).pack(
                     anchor='w', padx=24, pady=(18, 0))
        tk.Label(header, text="Add, view, edit, and delete contact records",
                 font=FONT_SUBTITLE, bg=COLOR_HEADER,
                 fg=COLOR_HEADER_SUBTEXT).pack(
                     anchor='w', padx=24, pady=(2, 18))

        # Main container frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(18, 16))

        # Button row at bottom - packed first so it always stays visible
        # when the window is made smaller
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(16, 0))

        # Shows how many people are in the list
        self.count_label = ttk.Label(button_frame, text="", style='Hint.TLabel')
        self.count_label.pack(side=tk.LEFT)

        # Create action buttons - duplicate menu functionality for convenience
        # (packed right-to-left, so Delete is created first)
        ttk.Button(button_frame, text="Delete", style='Danger.TButton',
                   command=self.delete_person).pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Edit", style='Primary.TButton',
                   command=self.edit_person).pack(side=tk.RIGHT, padx=10)
        ttk.Button(button_frame, text="Read", style='Primary.TButton',
                   command=self.read_person).pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Add", style='Primary.TButton',
                   command=self.add_person).pack(side=tk.RIGHT, padx=10)

        # Table with scrollbar
        table_frame = ttk.Frame(main_frame)
        table_frame.pack(fill=tk.BOTH, expand=True)

        # Scrollbar on the right
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Table shows people - one person per row, one column per field
        columns = ('id', 'name', 'job_title', 'email', 'location')
        self.tree = ttk.Treeview(table_frame, columns=columns,
                                 show='headings', selectmode='browse',
                                 yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Column headings and widths
        self.tree.heading('id', text='ID')
        self.tree.heading('name', text='Name', anchor='w')
        self.tree.heading('job_title', text='Job Title', anchor='w')
        self.tree.heading('email', text='Email', anchor='w')
        self.tree.heading('location', text='Location', anchor='w')
        self.tree.column('id', width=60, minwidth=50, anchor='center',
                         stretch=False)
        self.tree.column('name', width=190, minwidth=140, anchor='w')
        self.tree.column('job_title', width=240, minwidth=150, anchor='w')
        self.tree.column('email', width=330, minwidth=180, anchor='w')
        self.tree.column('location', width=200, minwidth=130, anchor='w')

        # Light stripe on every other row so rows are easy to follow
        self.tree.tag_configure('stripe', background=COLOR_STRIPE)

        # Connect scrollbar to table
        scrollbar.config(command=self.tree.yview)

        # Double-click a row to read that person
        self.tree.bind('<Double-1>', lambda event: self.read_person())


    # =========================================================================
    # CRUD OPERATION METHODS - Interface with database layer
    # =========================================================================

    def add_person(self):
        """
        CREATE operation - Open a form to add a new person.

        Flow:
            1. Open popup window with empty form
            2. User fills in data (every field except Notes is required)
            3. User clicks Save - or Cancel to close without saving
            4. Validate data (using database.validate_person_data)
            5. If valid, call database.add_person()
            6. Refresh the list to show new person
            7. Close popup
        """
        def save_person(add_window, values):
            """
            Inner function that handles the Save button click.
            It is called by the form only AFTER the data passed validation.

            Parameters:
                add_window: The popup form window
                values (tuple): (first, last, email, street, city, state,
                                 zipcode, job_title, notes)
            """
            # Call business logic to add person
            person_id = database.add_person(*values)

            # Show success message
            messagebox.showinfo("Success",
                              f"Person added successfully!\nID: {person_id}",
                              parent=add_window)

            # Close the popup window
            add_window.destroy()

            # Refresh the main list to show the new person
            self.refresh_list()

        # Open the shared form with empty fields
        self.open_person_form("Add Person", "Save", save_person)


    def read_person(self):
        """
        READ operation - Display selected person's full details.

        Flow:
            1. Get selected row from the table
            2. Get the person ID for that row
            3. Call database.get_person_by_id()
            4. Display all fields in a popup window

        Fields shown: ID, first name, last name, job title, email,
        street address, city, state, zipcode, and notes.
        """
        # Check if something is selected
        person_id = self.get_selected_person_id(
            "Please select a person from the list!")
        if person_id is None:
            return

        # Fetch full details from database
        person = database.get_person_by_id(person_id)

        if not person:
            messagebox.showerror("Error", "Person not found in database!")
            return

        # Unpack tuple for readability
        (pid, first, last, email, street, city, state,
         zipcode, job_title, notes) = person

        # Create display window
        read_window = self.create_popup("Person Details")
        frame = ttk.Frame(read_window, padding=28)
        frame.pack(fill=tk.BOTH, expand=True)

        # Person's name as the heading
        ttk.Label(frame, text=f"{first} {last}",
                  style='DialogTitle.TLabel').grid(
                      row=0, column=0, columnspan=2, sticky='w', pady=(0, 16))

        # One row per field: bold field name on the left, value on the right
        details = [
            ("ID", pid),
            ("First Name", first),
            ("Last Name", last),
            ("Job Title", job_title),
            ("Email", email),
            ("Street Address", street),
            ("City", city),
            ("State", state),
            ("Zipcode", zipcode),
            ("Notes", notes if notes else "(no notes)"),
        ]
        for row_number, (field_name, value) in enumerate(details, start=1):
            ttk.Label(frame, text=f"{field_name}:", style='Field.TLabel').grid(
                row=row_number, column=0, sticky='ne', padx=(0, 14), pady=6)
            # wraplength keeps long notes from stretching the window
            ttk.Label(frame, text=value if value != "" else "(not provided)",
                      wraplength=420, justify='left').grid(
                          row=row_number, column=1, sticky='w', pady=6)

        # Close button
        ttk.Button(frame, text="Close", style='Neutral.TButton',
                   command=read_window.destroy).grid(
                       row=len(details) + 1, column=0, columnspan=2,
                       sticky='e', pady=(22, 0))

        # Escape or Enter also closes the window
        read_window.bind('<Escape>', lambda event: read_window.destroy())
        read_window.bind('<Return>', lambda event: read_window.destroy())

        self.show_popup(read_window)


    def edit_person(self):
        """
        UPDATE operation - Edit selected person's information.

        Flow:
            1. Get selected person from the table
            2. Call database.get_person_by_id() to get current data
            3. Open form pre-filled with current values
            4. User modifies data (every field except Notes is required)
            5. User clicks Update - or Cancel to close without saving
            6. Validate data
            7. If valid, call database.update_person()
            8. Refresh list to show updated info
            9. Close popup
        """
        # Check if something is selected
        person_id = self.get_selected_person_id(
            "Please select a person to edit!")
        if person_id is None:
            return

        # Fetch current data
        person = database.get_person_by_id(person_id)

        if not person:
            messagebox.showerror("Error", "Person not found in database!")
            return

        def update_person(edit_window, values):
            """
            Function that handles the Update button click.
            It is called by the form only AFTER the data passed validation.

            Parameters:
                edit_window: The popup form window
                values (tuple): (first, last, email, street, city, state,
                                 zipcode, job_title, notes)
            """
            # Call business logic to update database file
            success = database.update_person(person_id, *values)

            if success:
                messagebox.showinfo("Success", "Person updated successfully!",
                                    parent=edit_window)
                edit_window.destroy() # kill the window
                self.refresh_list() # refresh the list of people in our main frame
            else:
                messagebox.showerror("Error", "Failed to update person!",
                                     parent=edit_window)

        # Open the shared form pre-filled with this person's current values
        self.open_person_form("Edit Person", "Update", update_person, person)


    def delete_person(self):
        """
        DELETE operation - Remove selected person from database.

        Flow:
            1. Get selected person from the table
            2. Show confirmation dialog (important for destructive actions!)
            3. If confirmed, call database.delete_person()
            4. Refresh list to remove deleted person

        Safety: Always confirm before delete operations!
        """
        # Check if something is selected
        person_id = self.get_selected_person_id(
            "Please select a person to delete!")
        if person_id is None:
            return

        # Get person info for confirmation message
        # Row values are: (id, name, job title, email, location)
        row_values = self.tree.item(str(person_id), 'values')
        person_info = f"{row_values[0]} - {row_values[1]} ({row_values[3]})"

        # Confirm deletion - CRITICAL for destructive operations
        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete:\n\n{person_info}\n\nThis cannot be undone!"
        )

        if not confirm:
            return  # User clicked "No" - abort deletion

        # Call business logic to delete
        success = database.delete_person(person_id)

        if success:
            messagebox.showinfo("Success", "Person deleted successfully!")
            self.refresh_list()
        else:
            messagebox.showerror("Error", "Failed to delete person!")


    # =========================================================================
    # FORM METHOD - One form shared by Add and Edit
    # =========================================================================

    def open_person_form(self, title, save_button_text, on_save, person=None):
        """
        Open the data entry form used by both add_person() and edit_person().

        Using one form for both operations means the two screens always have
        the same fields, the same look, and the same validation.

        Parameters:
            title (str): Window title and heading, e.g. "Add Person"
            save_button_text (str): Text for the save button ("Save" or "Update")
            on_save (function): Called as on_save(window, values) once the
                data has passed validation. values is a tuple of
                (first, last, email, street, city, state, zipcode,
                 job_title, notes)
            person (tuple or None): A record from database.get_person_by_id()
                used to pre-fill the form when editing. None gives an
                empty form for adding.

        Form fields (* = required):
            First Name*, Last Name*, Job Title*, Email*, Street Address*,
            City*, State*, Zipcode*, Notes (optional)

        Buttons:
            Save/Update - validate, then hand the data to on_save
            Cancel      - close the form without saving anything
                          (the Escape key does the same)
        """
        # Current values when editing, or blanks when adding
        if person:
            (pid, first, last, email, street, city, state,
             zipcode, job_title, notes) = person
        else:
            first = last = email = street = city = state = ""
            zipcode = job_title = notes = ""

        form_window = self.create_popup(title)
        frame = ttk.Frame(form_window, padding=28)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text=title, style='DialogTitle.TLabel').grid(
            row=0, column=0, columnspan=2, sticky='w', pady=(0, 16))

        def add_field(row_number, label_text, widget, required=True):
            """
            Place one labeled field on the form.
            Required fields get a * after their name.
            """
            star = " *" if required else ""
            ttk.Label(frame, text=f"{label_text}{star}:",
                      style='Field.TLabel').grid(
                          row=row_number, column=0, sticky='ne',
                          padx=(0, 14), pady=7)
            widget.grid(row=row_number, column=1, sticky='w', pady=7)

        # Form fields - using grid layout for alignment.
        # Each entry is pre-filled with the current value (blank when adding).
        first_entry = ttk.Entry(frame, width=34, font=FONT_BODY)
        first_entry.insert(0, first)
        add_field(1, "First Name", first_entry)

        last_entry = ttk.Entry(frame, width=34, font=FONT_BODY)
        last_entry.insert(0, last)
        add_field(2, "Last Name", last_entry)

        job_entry = ttk.Entry(frame, width=34, font=FONT_BODY)
        job_entry.insert(0, job_title)
        add_field(3, "Job Title", job_entry)

        email_entry = ttk.Entry(frame, width=34, font=FONT_BODY)
        email_entry.insert(0, email)
        add_field(4, "Email", email_entry)

        street_entry = ttk.Entry(frame, width=34, font=FONT_BODY)
        street_entry.insert(0, street)
        add_field(5, "Street Address", street_entry)

        city_entry = ttk.Entry(frame, width=34, font=FONT_BODY)
        city_entry.insert(0, city)
        add_field(6, "City", city_entry)

        # State is picked from a list so it is always a valid abbreviation
        state_box = ttk.Combobox(frame, values=US_STATES, width=6,
                                 font=FONT_BODY, state='readonly')
        state_box.set(state)
        add_field(7, "State", state_box)

        zipcode_entry = ttk.Entry(frame, width=12, font=FONT_BODY)
        zipcode_entry.insert(0, zipcode)
        add_field(8, "Zipcode", zipcode_entry)

        # Notes is the only optional field, so it gets no *
        notes_text = tk.Text(frame, width=34, height=4, font=FONT_BODY,
                             wrap='word', relief='solid', borderwidth=1,
                             highlightthickness=0, padx=6, pady=6)
        notes_text.insert("1.0", notes if notes else "")
        add_field(9, "Notes", notes_text, required=False)

        ttk.Label(frame, text="* Required field", style='Hint.TLabel').grid(
            row=10, column=1, sticky='w', pady=(2, 0))

        def save_form():
            """
            Inner function that handles the Save/Update button click.
            This has access to all the entry widgets above (closure).
            """
            # Get values from form fields (strip removes any leading or ending spaces)
            first = first_entry.get().strip()
            last = last_entry.get().strip()
            email = email_entry.get().strip()
            street = street_entry.get().strip()
            city = city_entry.get().strip()
            state = state_box.get().strip()
            zipcode = zipcode_entry.get().strip()
            job_title = job_entry.get().strip()
            notes = notes_text.get("1.0", tk.END).strip() # from line 1 character 0 to the end of all text

            # Validate every required field using business logic layer
            is_valid, error_message = database.validate_person_data(
                first, last, email, street, city, state, zipcode, job_title)

            if not is_valid:
                messagebox.showerror("Validation Error", error_message,
                                     parent=form_window)
                return

            # Data is good - let add_person() or edit_person() save it
            on_save(form_window, (first, last, email, street, city, state,
                                  zipcode, job_title, notes))

        # Save and Cancel buttons, lined up on the right
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=11, column=0, columnspan=2, sticky='e',
                          pady=(22, 0))
        ttk.Button(button_frame, text="Cancel", style='Neutral.TButton',
                   command=form_window.destroy).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text=save_button_text,
                   style='Primary.TButton',
                   command=save_form).pack(side=tk.LEFT)

        # Keyboard shortcuts: Escape cancels, Enter in any one-line field saves
        form_window.bind('<Escape>', lambda event: form_window.destroy())
        for entry in (first_entry, last_entry, job_entry, email_entry,
                      street_entry, city_entry, zipcode_entry):
            entry.bind('<Return>', lambda event: save_form())

        self.show_popup(form_window)
        first_entry.focus_set()  # Cursor starts here


    # =========================================================================
    # UTILITY METHODS - Helper functions
    # =========================================================================

    def create_popup(self, title):
        """
        Create an empty popup window that belongs to the main window.

        Parameters:
            title (str): Text for the popup's title bar

        Returns:
            Toplevel: The new window. It stays hidden until show_popup()
                      is called, so the user never sees it half-built.
        """
        popup = tk.Toplevel(self.root)
        popup.withdraw()  # Hide while the widgets are being added
        popup.title(title)
        popup.configure(bg=COLOR_BACKGROUND)
        popup.resizable(False, False)
        popup.transient(self.root)  # Keep it on top of the main window
        return popup


    def show_popup(self, popup):
        """
        Center a finished popup over the main window and display it.

        The popup is made "modal" with grab_set(), which means the main
        window cannot be clicked until the popup is closed. This stops the
        user from opening two edit forms for the same person.

        Parameters:
            popup: A window made by create_popup(), with its widgets added
        """
        popup.update_idletasks()  # Work out the popup's final size
        x = self.root.winfo_rootx() + (
            self.root.winfo_width() - popup.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + (
            self.root.winfo_height() - popup.winfo_reqheight()) // 2
        popup.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        popup.deiconify()
        popup.grab_set()
        popup.focus_set()


    def get_selected_person_id(self, warning_message):
        """
        Find out which person is selected in the table.

        Parameters:
            warning_message (str): What to tell the user if no row is selected

        Returns:
            int or None: The selected person's ID, or None if nothing is
                         selected (a warning has already been shown)

        Each table row is stored under its person ID, so the selected row's
        identifier IS the ID - no text needs to be picked apart.
        """
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", warning_message)
            return None

        return int(selection[0])


    def refresh_list(self):
        """
        Refresh the table with current database contents.

        This is called after any operation that changes the data:
        - After adding a person
        - After editing a person
        - After deleting a person
        - When the application first starts
        - When user clicks "Refresh List" menu item

        Flow:
            1. Clear current table contents
            2. Call database.get_all_people()
            3. Format each person as a row:
               ID | First Last | Job Title | Email | City, State
            4. Insert into table
            5. Update the count shown under the table
        """
        # Clear existing items
        self.tree.delete(*self.tree.get_children())

        # Get all people from database
        people = database.get_all_people()

        # Add each person to table
        for row_number, person in enumerate(people):
            # person is a tuple:
            # (id, first_name, last_name, email, job_title, city, state)
            person_id, first, last, email, job_title, city, state = person

            # Format for display
            name = f"{first} {last}"
            location = ", ".join(part for part in (city, state) if part)

            # Every other row gets the striped background
            tags = ('stripe',) if row_number % 2 else ()

            # Insert into table - the row is stored under the person's ID
            self.tree.insert('', tk.END, iid=str(person_id), tags=tags,
                             values=(person_id, name, job_title, email,
                                     location))

        # Show how many people are listed
        count = len(people)
        self.count_label.config(
            text=f"{count} person" if count == 1 else f"{count} people")


# =============================================================================
# MAIN APPLICATION
# =============================================================================

if __name__ == "__main__":
    # Create main window
    root = tk.Tk()

    # Create application instance (builds GUI and initializes database)
    app = CRUDApplication(root)

    # Start the GUI event loop (waits for user actions)
    root.mainloop()
