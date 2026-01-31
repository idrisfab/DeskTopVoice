import customtkinter as ctk
import tkinter as tk

# Test if CTkTextbox highlighting actually works
root = ctk.CTk()
root.geometry("400x300")

textbox = ctk.CTkTextbox(root, width=350, height=200)
textbox.pack(padx=20, pady=20)

# Insert some text
textbox.insert("1.0", "Hello world this is a test of highlighting functionality")

# Try to configure and apply tag
print("Testing CTkTextbox highlighting...")
print(f"Has _textbox: {hasattr(textbox, '_textbox')}")

if hasattr(textbox, '_textbox'):
    print("Accessing internal _textbox widget")
    internal_text = textbox._textbox
    
    # Configure tag
    internal_text.tag_config(
        "highlight",
        background="#BF5AF2",
        foreground="white",
        relief="raised",
        borderwidth=1
    )
    print("Tag configured")
    
    # Apply tag to "world"
    internal_text.tag_add("highlight", "1.6", "1.11")
    print("Tag applied to 'world' (1.6-1.11)")
    
    # Check if tag exists
    tags = internal_text.tag_names()
    print(f"All tags: {tags}")
    
    # Check tag ranges
    ranges = internal_text.tag_ranges("highlight")
    print(f"Highlight ranges: {ranges}")
else:
    print("ERROR: No _textbox attribute found!")

root.mainloop()
