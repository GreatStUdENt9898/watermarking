import sys
from pathlib import Path

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

log = Path('C:/Users/Abhay/.gemini/antigravity/brain/ef262401-570f-4aef-b693-ef5f31907522/.system_generated/tasks/task-6639.log').read_text(encoding='utf-8')
idx = log.find('Humanized & Restored Abstract:')
print(log[idx:idx+2500])
