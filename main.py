import os
from jnius import autoclass
from android.runnable import run_on_ui_thread

PythonActivity = autoclass('org.kivy.android.PythonActivity')
WebView = autoclass('android.webkit.WebView')
WebViewClient = autoclass('android.webkit.WebViewClient')
WebChromeClient = autoclass('android.webkit.WebChromeClient')

@run_on_ui_thread
def abrir_webview():
    activity = PythonActivity.mActivity
    webview = WebView(activity)
    settings = webview.getSettings()
    settings.setJavaScriptEnabled(True)
    settings.setDomStorageEnabled(True)  # Para guardar récords en localStorage
    settings.setMediaPlaybackRequiresUserGesture(False)
    webview.setWebViewClient(WebViewClient())
    webview.setWebChromeClient(WebChromeClient())

    ruta_html = os.path.abspath("index.html")
    webview.loadUrl(f"file://{ruta_html}")
    activity.setContentView(webview)

if __name__ == "__main__":
    abrir_webview()
    # Mantener vivo el proceso principal
    import time
    while True:
        time.sleep(1)
