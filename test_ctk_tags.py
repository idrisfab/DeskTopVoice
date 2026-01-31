import customtkinter as ctk

# Test if CTkTextbox supports tag operations
root = ctk.CTk()
textbox = ctk.CTkTextbox(root)

# Check for internal text widget
print("Checking CTkTextbox internals...")
print(f"Has _textbox: {hasattr(textbox, '_textbox')}")
print(f"Has _text: {hasattr(textbox, '_text')}")

# Try to find the underlying tkinter Text widget
for attr in dir(textbox):
    obj = getattr(textbox, attr, None)
    if obj and str(type(obj)) == "<class 'tkinter.Text'>":
        print(f"Found Tkinter Text widget at: {attr}")
        print(f"Can use tag_config: {hasattr(obj, 'tag_config')}")
        print(f"Can use tag_add: {hasattr(obj, 'tag_add')}")

root.destroy()
