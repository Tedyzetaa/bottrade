
# utils/encoding_fix.py
import sys
import os
import io

def fix_windows_encoding():
    """Corrige encoding no Windows para suportar Unicode"""
    if sys.platform == "win32":
        try:
            # Forçar encoding UTF-8
            sys.stdout = io.TextIOWrapper(
                sys.stdout.buffer, 
                encoding='utf-8', 
                errors='replace',
                line_buffering=True
            )
            sys.stderr = io.TextIOWrapper(
                sys.stderr.buffer, 
                encoding='utf-8', 
                errors='replace',
                line_buffering=True
            )
            
            os.environ['PYTHONIOENCODING'] = 'utf-8'
            os.environ['PYTHONUTF8'] = '1'
            
            return True
        except:
            return False
    return True
