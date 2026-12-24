import os
import time
from jnius import autoclass, PythonJavaClass, java_method

PythonActivity = autoclass('org.kivy.android.PythonActivity')
WebView = autoclass('android.webkit.WebView')
WebViewClient = autoclass('android.webkit.WebViewClient')
WebChromeClient = autoclass('android.webkit.WebChromeClient')
LayoutParams = autoclass('android.view.ViewGroup$LayoutParams')


class UIRunnable(PythonJavaClass):
    __javainterfaces__ = ['java/lang/Runnable']

    def __init__(self, func):
        super().__init__()
        self.func = func

    @java_method('()V')
    def run(self):
        self.func()


def iniciar_webview():
    activity = PythonActivity.mActivity
    webview = WebView(activity)
    settings = webview.getSettings()
    settings.setJavaScriptEnabled(True)
    settings.setDomStorageEnabled(True)
    settings.setAllowFileAccess(True)
    settings.setMediaPlaybackRequiresUserGesture(False)
    webview.setWebViewClient(WebViewClient())
    webview.setWebChromeClient(WebChromeClient())

    carpeta = os.path.dirname(os.path.abspath(__file__))
    ruta_html = os.path.join(carpeta, "index.html")

    if os.path.exists(ruta_html):
        with open(ruta_html, "r", encoding="utf-8") as f:
            html = f.read()
        webview.loadDataWithBaseURL(f"file://{carpeta}/", html, "text/html", "utf-8", None)
    else:
        webview.loadData("<h2>No se encontro index.html</h2>", "text/html", "utf-8")

    params = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT)
    activity.setContentView(webview, params)


if __name__ == "__main__":
    activity = PythonActivity.mActivity
    runnable = UIRunnable(iniciar_webview)
    activity.runOnUiThread(runnable)

    while True:
        time.sleep(1)
