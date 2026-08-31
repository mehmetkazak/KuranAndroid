#!/usr/bin/env python3
"""
Açık Kur'an — Web Modu (Android / Masaüstü / Her Cihaz)

Terminalden çalıştır:
    python run_web.py

Varsayılan: http://0.0.0.0:8080
Tarayıcıda açın: http://localhost:8080
Android'de: Termux'ta bu dosyayı çalıştırıp telefonun tarayıcısından açın.
"""
import sys
from pathlib import Path

# Ensure project root on path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.web.server import app

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Açık Kur'an Web Sunucusu")
    parser.add_argument("--host", default="0.0.0.0", help="Dinlenecek adres (varsayılan: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8080, help="Port (varsayılan: 8080)")
    parser.add_argument("--debug", action="store_true", help="Debug modu")
    args = parser.parse_args()

    print("=" * 50)
    print("  Açık Kur'an — Web Sunucusu")
    print("=" * 50)
    print(f"  Adres:  http://{args.host}:{args.port}")
    print(f"  Yerel:  http://localhost:{args.port}")
    print()
    print("  Android'de:")
    print("    1. Termux'ta: python run_web.py")
    print("    2. Tarayıcıda: http://localhost:8080")
    print()
    print("  Durdurmak için: Ctrl+C")
    print("=" * 50)

    app.run(host=args.host, port=args.port, debug=args.debug)
