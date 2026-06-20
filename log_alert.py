"""
Log Tail Alert
================
Bir veya daha fazla log dosyasını gerçek zamanlı izler ('tail -f' gibi)
ve belirtilen desenler (örn. "ERROR", "CRITICAL", özel regex) eşleştiğinde
terminalde vurgulu uyarı gösterir, isteğe bağlı olarak bir komut çalıştırır
(örn. bildirim göndermek için) ve eşleşmeleri bir özet dosyasına kaydeder.

Kullanım:
    python log_alert.py app.log                                    # ERROR/CRITICAL için izle (varsayılan)
    python log_alert.py app.log --pattern "Exception|Traceback"     # Özel regex deseni
    python log_alert.py app.log nginx.log --pattern "5\\d\\d"        # Birden fazla dosya
    python log_alert.py app.log --on-match "notify-send 'Hata!'"     # Eşleşmede komut çalıştır
    python log_alert.py app.log --summary ozet.log                   # Eşleşmeleri kaydet
    python log_alert.py app.log --from-start                         # Dosyanın başından oku (varsayılan: sondan)
"""

import argparse
import os
import re
import subprocess
import sys
import time
from datetime import datetime

COLORS = {
    "red": "\033[91m",
    "yellow": "\033[93m",
    "cyan": "\033[96m",
    "reset": "\033[0m",
    "bold": "\033[1m",
}

DEFAULT_PATTERN = r"ERROR|CRITICAL|FATAL|Exception|Traceback"

SEVERITY_COLORS = {
    "CRITICAL": "red",
    "FATAL": "red",
    "ERROR": "red",
    "Exception": "yellow",
    "Traceback": "yellow",
    "WARNING": "yellow",
}


def pick_color(matched_text: str) -> str:
    for keyword, color in SEVERITY_COLORS.items():
        if keyword.lower() in matched_text.lower():
            return color
    return "cyan"


class LogWatcher:
    def __init__(self, path: str, from_start: bool = False):
        self.path = path
        self.position = 0 if from_start else self._get_file_size()
        self.inode = self._get_inode()

    def _get_file_size(self) -> int:
        try:
            return os.path.getsize(self.path)
        except OSError:
            return 0

    def _get_inode(self):
        try:
            return os.stat(self.path).st_ino
        except OSError:
            return None

    def read_new_lines(self) -> list:
        """Dosyanın son okunan yerden itibaren yeni satırlarını döndürür.
        Log rotasyonunu (dosyanın yeniden oluşturulması) da tespit eder."""
        current_inode = self._get_inode()

        if current_inode != self.inode:
            # Dosya muhtemelen rotate edildi (logrotate vb.) — baştan oku
            self.position = 0
            self.inode = current_inode

        if not os.path.exists(self.path):
            return []

        new_lines = []
        try:
            with open(self.path, "r", encoding="utf-8", errors="replace") as f:
                f.seek(self.position)
                new_lines = f.readlines()
                self.position = f.tell()
        except OSError:
            pass

        return new_lines


def append_summary(summary_path: str, filepath: str, line: str):
    with open(summary_path, "a", encoding="utf-8") as f:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{timestamp}] {filepath}: {line.rstrip()}\n")


def run_on_match_command(command: str, matched_line: str):
    try:
        subprocess.run(command, shell=True, timeout=5)
    except subprocess.TimeoutExpired:
        print(f"{COLORS['yellow']}Uyarı: --on-match komutu zaman aşımına uğradı{COLORS['reset']}")
    except Exception as e:
        print(f"{COLORS['yellow']}Uyarı: --on-match komutu çalıştırılamadı: {e}{COLORS['reset']}")


def watch_files(paths: list, pattern: str, on_match: str, summary_path: str,
                 from_start: bool, poll_interval: float):
    regex = re.compile(pattern)
    watchers = {path: LogWatcher(path, from_start) for path in paths}

    print(f"İzleniyor: {', '.join(paths)}")
    print(f"Desen: {pattern}")
    print("Durdurmak için Ctrl+C.\n")

    match_count = 0

    try:
        while True:
            for path, watcher in watchers.items():
                for line in watcher.read_new_lines():
                    match = regex.search(line)
                    if match:
                        match_count += 1
                        color = pick_color(match.group())
                        timestamp = datetime.now().strftime("%H:%M:%S")
                        print(f"{COLORS[color]}[{timestamp}] {os.path.basename(path)}: {line.rstrip()}{COLORS['reset']}")

                        if summary_path:
                            append_summary(summary_path, path, line)
                        if on_match:
                            run_on_match_command(on_match, line)

            time.sleep(poll_interval)
    except KeyboardInterrupt:
        print(f"\nİzleme durduruldu. Toplam {match_count} eşleşme bulundu.")


def main():
    parser = argparse.ArgumentParser(description="Log dosyalarını izler, desen eşleşmelerinde uyarı verir")
    parser.add_argument("files", nargs="+", help="İzlenecek log dosyaları")
    parser.add_argument("--pattern", type=str, default=DEFAULT_PATTERN, help="Aranacak regex deseni")
    parser.add_argument("--on-match", type=str, default=None, help="Eşleşme bulunduğunda çalıştırılacak kabuk komutu")
    parser.add_argument("--summary", type=str, default=None, help="Eşleşmelerin kaydedileceği özet dosyası")
    parser.add_argument("--from-start", action="store_true", help="Dosyanın başından oku (varsayılan: sadece yeni satırlar)")
    parser.add_argument("--interval", type=float, default=0.5, help="Kontrol aralığı (saniye)")
    args = parser.parse_args()

    for path in args.files:
        if not os.path.exists(path):
            print(f"Uyarı: '{path}' henüz mevcut değil, oluşturulduğunda izlenmeye başlanacak.")

    watch_files(args.files, args.pattern, args.on_match, args.summary, args.from_start, args.interval)


if __name__ == "__main__":
    main()
