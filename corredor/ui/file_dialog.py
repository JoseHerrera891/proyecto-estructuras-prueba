"""Native file chooser so the scenario path is never hard coded."""


def ask_scenario_path(initial_dir=None):
    """Open a JSON file dialog. Returns the chosen path or None."""
    try:
        import tkinter
        from tkinter import filedialog
    except ImportError:
        return None
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        path = filedialog.askopenfilename(
            title="Select scenario JSON",
            initialdir=initial_dir,
            filetypes=[("Scenario JSON", "*.json"), ("All files", "*.*")],
        )
    finally:
        root.destroy()
    return path or None
