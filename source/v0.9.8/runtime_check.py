"""Check Evergreen WebView2 before creating any WebView window.
Microsoft's supported registry detection; never downloads or executes installers.
"""
import os
import re
import ctypes
import webbrowser
from ctypes import wintypes

DOWNLOAD_URL = 'https://developer.microsoft.com/en-us/microsoft-edge/webview2/#download-section'
CLIENT_KEY = r'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
TITLE = 'SST NITOKIN — PCM 26 Trainer'
MESSAGES = {
 'ru': 'Для запуска трейнера необходим Microsoft Edge WebView2 Runtime.\n\nКомпонент не найден. Открыть официальный сайт Microsoft для скачивания и установки?\n\nПосле установки запусти трейнер снова.',
 'en': 'Microsoft Edge WebView2 Runtime is required to start the trainer.\n\nIt was not detected. Open the official Microsoft website to download and install it?\n\nStart the trainer again after installation.',
 'uk': 'Для запуску трейнера потрібен Microsoft Edge WebView2 Runtime.\n\nКомпонент не знайдено. Відкрити офіційний сайт Microsoft для завантаження та встановлення?\n\nПісля встановлення запусти трейнер знову.',
 'de': 'Zum Starten des Trainers wird Microsoft Edge WebView2 Runtime benötigt.\n\nDie Komponente wurde nicht gefunden. Die offizielle Microsoft-Website zum Herunterladen und Installieren öffnen?\n\nStarte den Trainer danach erneut.',
 'es': 'Microsoft Edge WebView2 Runtime es necesario para iniciar el trainer.\n\nNo se ha detectado. ¿Abrir el sitio oficial de Microsoft para descargarlo e instalarlo?\n\nVuelve a iniciar el trainer después de instalarlo.',
 'it': 'Microsoft Edge WebView2 Runtime è necessario per avviare il trainer.\n\nIl componente non è stato trovato. Aprire il sito ufficiale Microsoft per scaricarlo e installarlo?\n\nRiavvia il trainer dopo l’installazione.',
 'pl': 'Do uruchomienia trainera wymagany jest Microsoft Edge WebView2 Runtime.\n\nNie wykryto składnika. Otworzyć oficjalną stronę Microsoft, aby go pobrać i zainstalować?\n\nUruchom trainer ponownie po instalacji.',
 'da': 'Microsoft Edge WebView2 Runtime er nødvendig for at starte traineren.\n\nKomponenten blev ikke fundet. Vil du åbne Microsofts officielle websted for at hente og installere den?\n\nStart traineren igen efter installationen.',
 'nb': 'Microsoft Edge WebView2 Runtime kreves for å starte traineren.\n\nKomponenten ble ikke funnet. Vil du åpne Microsofts offisielle nettsted for å laste ned og installere den?\n\nStart traineren på nytt etter installasjonen.',
 'nl': 'Microsoft Edge WebView2 Runtime is vereist om de trainer te starten.\n\nHet onderdeel is niet gevonden. De officiële Microsoft-website openen om het te downloaden en installeren?\n\nStart de trainer opnieuw na de installatie.',
 'pt': 'O Microsoft Edge WebView2 Runtime é necessário para iniciar o trainer.\n\nO componente não foi encontrado. Abrir o site oficial da Microsoft para o transferir e instalar?\n\nInicia novamente o trainer após a instalação.',
 'cs': 'Ke spuštění traineru je nutný Microsoft Edge WebView2 Runtime.\n\nKomponenta nebyla nalezena. Otevřít oficiální web Microsoftu pro stažení a instalaci?\n\nPo instalaci spusť trainer znovu.',
 'sv': 'Microsoft Edge WebView2 Runtime krävs för att starta trainern.\n\nKomponenten hittades inte. Vill du öppna Microsofts officiella webbplats för att ladda ner och installera den?\n\nStarta trainern igen efter installationen.',
}
# Documented registry views: HKLM 32-bit and HKCU; check both views for robustness.
def valid_version(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+){3}', value.strip()):
        return None
    parts=tuple(int(x) for x in value.strip().split('.'))
    return parts if any(parts) else None

def installed_version(reg=None):
    if reg is None:
        if os.name != 'nt': return None
        import winreg as reg
    found=[]
    for root in (reg.HKEY_LOCAL_MACHINE, reg.HKEY_CURRENT_USER):
        for view in (reg.KEY_WOW64_32KEY, reg.KEY_WOW64_64KEY):
            try:
                with reg.OpenKey(root, CLIENT_KEY, 0, reg.KEY_READ | view) as key:
                    value, kind=reg.QueryValueEx(key, 'pv')
                    version=valid_version(value) if kind==reg.REG_SZ else None
                    if version: found.append(version)
            except OSError:
                continue
    return '.'.join(map(str,max(found))) if found else None

def native_message(text, flags):
    f=ctypes.WinDLL('user32',use_last_error=True).MessageBoxW
    f.argtypes=[wintypes.HWND,wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.UINT]
    f.restype=ctypes.c_int
    return f(None,text,TITLE,flags)

def ensure_runtime(language, detect=installed_version, message=native_message, open_url=webbrowser.open):
    if detect(): return True
    # Native dialog must work even when the embedded browser is unavailable.
    # YES/NO, information icon, default No; no unsolicited download.
    text=MESSAGES.get(language,MESSAGES['en'])+'\n\n'+DOWNLOAD_URL
    if message(text,0x0004|0x0040|0x0100)==6:
        try: opened=open_url(DOWNLOAD_URL)
        except Exception: opened=False
        if not opened: message(DOWNLOAD_URL,0x0040)
    return False
