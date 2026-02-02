try:
    with open('install_attempt_3.log', 'r', encoding='utf-16') as f:
        content = f.read()
except UnicodeError:
    try:
        with open('install_attempt_3.log', 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        content = f"Error reading file: {e}"
except Exception as e:
    content = f"Error reading file: {e}"

with open('install_attempt_3_utf8.txt', 'w', encoding='utf-8') as f:
    f.write(content)
