"""Test if CTkTextbox supports tag highlighting"""
import customtkinter as ctk

root = ctk.CTk()
root.geometry("500x400")
root.title("CTkTextbox Highlighting Test")

# Create textbox
textbox = ctk.CTkTextbox(root, width=450, height=300)
textbox.pack(padx=20, pady=20)

# Insert test text
textbox.insert("1.0", "The quick brown fox jumps over the lazy dog")

# Check for internal widget
print("\n=== CTkTextbox Analysis ===")
print(f"Type: {type(textbox)}")
print(f"Has _textbox: {hasattr(textbox, '_textbox')}")

if hasattr(textbox, '_textbox'):
    internal = textbox._textbox
    print(f"Internal type: {type(internal)}")
    print(f"Internal has tag_config: {hasattr(internal, 'tag_config')}")
    print(f"Internal has tag_add: {hasattr(internal, 'tag_add')}")
    
    # Try to highlight "brown"
    try:
        internal.tag_config("test_highlight", background="purple", foreground="white")
        internal.tag_add("test_highlight", "1.10", "1.15")
        print("\n✓ Tag operations succeeded!")
        print(f"Tags: {internal.tag_names()}")
        print(f"Highlight range: {internal.tag_ranges('test_highlight')}")
    except Exception as e:
        print(f"\n✗ Tag operations failed: {e}")
else:
    print("\n✗ No _textbox attribute!")

print("\nWindow should show 'brown' highlighted in purple")
print("If you don't see highlighting, the issue is with CTkTextbox styling")

root.mainloop()
