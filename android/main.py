"""
Açık Kur'an — Android APK
Flask sunucusunu arka planda başlatır, tarayıcıda açar.
"""
import os
import sys
import threading
import time
import webbrowser

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from kivy.app import App
from kivy.lang import Builder
from kivy.clock import Clock
from kivy.utils import platform

KV = '''
BoxLayout:
    orientation: 'vertical'
    padding: dp(20)
    spacing: dp(10)

    Image:
        source: 'icon.png' if os.path.exists('icon.png') else ''
        size_hint_y: 0.3
        allow_stretch: True

    Label:
        text: "Açık Kur'an"
        font_size: sp(28)
        bold: True
        size_hint_y: 0.15

    Label:
        text: root.status_text
        font_size: sp(14)
        size_hint_y: 0.1

    ProgressBar:
        value: root.progress
        max: 100
        size_hint_y: 0.05

    BoxLayout:
        size_hint_y: 0.3
        spacing: dp(10)

        Button:
            text: "Kur'an'ı Aç"
            font_size: sp(16)
            on_press: root.open_app()
            disabled: not root.server_ready

        Button:
            text: "Sunucuyu Durdur"
            font_size: sp(14)
            on_press: root.stop_server()
            disabled: not root.server_running
'''


class QuranApp(App):
    status_text = "Başlatılıyor..."
    progress = 0
    server_ready = False
    server_running = False

    def build(self):
        self.title = "Açık Kur'an"
        from kivy.uix.boxlayout import BoxLayout
        self.root_widget = Builder.load_string(KV)
        self.server_thread = None
        self.port = 8080

        # Start server on launch
        Clock.schedule_once(lambda dt: self.start_server(), 0.5)
        return self.root_widget

    def start_server(self):
        if self.server_running:
            return
        self.server_running = True
        self.status_text = "Sunucu başlatılıyor..."
        self.progress = 20

        def _start():
            try:
                from app.web.server import app as flask_app
                self.status_text = "Veritabanı kontrol ediliyor..."
                self.progress = 40

                # Check DB exists
                from app.db.database import db_exists
                if not db_exists():
                    self.status_text = "Veritabanı bulunamadı! Güncelle butonuna basın."
                    self.progress = 0
                    return

                self.status_text = "Sunucu çalışıyor..."
                self.progress = 80

                Clock.schedule_once(lambda dt: self._server_ready(), 0)
                flask_app.run(host='127.0.0.1', port=self.port, debug=False, use_reloader=False)
            except Exception as e:
                self.status_text = f"Hata: {e}"
                self.progress = 0

        self.server_thread = threading.Thread(target=_start, daemon=True)
        self.server_thread.start()

        # Poll for server readiness
        self._poll_server()

    def _poll_server(self):
        import urllib.request
        try:
            urllib.request.urlopen(f'http://127.0.0.1:{self.port}/api/surahs', timeout=2)
            self._server_ready()
            return
        except Exception:
            pass
        if self.server_running:
            Clock.schedule_once(lambda dt: self._poll_server(), 1)

    def _server_ready(self):
        self.server_ready = True
        self.status_text = "Hazır! 'Kur'an'ı Aç' butonuna basın."
        self.progress = 100

    def open_app(self):
        url = f'http://127.0.0.1:{self.port}'
        if platform == 'android':
            # Open in default browser via Android intent
            try:
                from android import AndroidContext
                context = AndroidContext().get_context()
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                context.startActivity(intent)
            except Exception:
                # Fallback: try plyer
                try:
                    from plyer import webbrowser
                    webbrowser.open(url)
                except Exception:
                    webbrowser.open(url)
        else:
            webbrowser.open(url)

    def stop_server(self):
        self.server_running = False
        self.server_ready = False
        self.status_text = "Sunucu durduruldu."
        self.progress = 0
        os._exit(0)


def autoclass(name):
    """Android Java class bridge via jnius."""
    from jnius import autoclass as _autoclass
    return _autoclass(name)


if __name__ == '__main__':
    QuranApp().run()
