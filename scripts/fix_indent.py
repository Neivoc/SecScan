
try:
    with open('src/ui/main_window.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # Lines 902-923 (1-based) correspond to indices 901-923 (0-based slice logic is start:end, so 901:923 covers 901..922)
    # Let's verify standard 0-based indices.
    # Line 902 is index 901.
    # Line 923 is index 922.
    # So range(901, 923) covers indices 901 to 922.
    
    start_idx = 901
    end_idx = 923 

    print(f"Indenting lines {start_idx+1} to {end_idx}...")
    
    for i in range(start_idx, end_idx):
        if lines[i].strip(): # Only indent if not empty
            lines[i] = "    " + lines[i]
            
    with open('src/ui/main_window.py', 'w', encoding='utf-8') as f:
        f.writelines(lines)
        
    print("Indentation fixed.")

except Exception as e:
    print(f"Error: {e}")
