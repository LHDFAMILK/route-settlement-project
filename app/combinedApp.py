# %%
import time
from flask import Flask
from routes.downloader import bp
from routes.ESLRS import bp as eslrsbp
from routes.sheetbuilder import sheetbuilderbp

app = Flask(__name__)
app.register_blueprint(bp)
app.register_blueprint(eslrsbp)
app.register_blueprint(sheetbuilderbp)

if __name__ == '__main__':
    import webbrowser
    import threading
    import time

    def open_browser():
        time.sleep(1)  # Wait for server to start
        webbrowser.open('http://localhost:5000')

    threading.Thread(target=open_browser).start()
    app.run(debug=False, host='0.0.0.0', port=5000)


    

