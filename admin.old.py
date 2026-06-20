import os
import sys
import subprocess
import socket
import threading
import time
import webbrowser
import ttkbootstrap as ttkb
from ttkbootstrap.constants import X

class TouristGuideApp(ttkb.Window):
    def __init__(self) -> None:
        super().__init__(themename="darkly")
        self.title("Guide Touristique — Maroc — Administration")
        self.geometry("300x80")
        self.resizable(False, False)

        self._admin_bar = ttkb.Frame(self, bootstyle="secondary", padding=(8, 4))
        self._admin_bar.pack(side="bottom", fill=X)
        ttkb.Button(self._admin_bar, text=" Lancer le site", bootstyle="primary",
                    command=self._launch_site, padding=(20, 10)).pack(expand=True)
    def _launch_site(self) -> None:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.connect(("127.0.0.1", 5000))
            s.close()
            running = True
        except:
            running = False
        if not running:
            subprocess.Popen(
                [sys.executable, "app.py"],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            def _wait_and_open(attempts=15):
                for _ in range(attempts):
                    time.sleep(1)
                    try:
                        socket.create_connection(("127.0.0.1", 5000), timeout=0.5).close()
                        break
                    except:
                        continue
                webbrowser.open("http://127.0.0.1:5000")
            threading.Thread(target=_wait_and_open, daemon=True).start()
        else:
            webbrowser.open("http://127.0.0.1:5000")

def main() -> None:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    app = TouristGuideApp()
    app.mainloop()
if __name__ == "__main__":
    main()


