import PyInstaller.__main__

PyInstaller.__main__.run([
    'scrape.py',
    '--noconfirm',
    '--onefile',
    '--windowed',
    '--name=E2OpenDownloader',
    '--hidden-import=flask',
    '--hidden-import=werkzeug',
    '--hidden-import=jinja2',
    '--hidden-import=markupsafe',
    '--hidden-import=click',
    '--hidden-import=itsdangerous',
    '--hidden-import=blinker',
    '--hidden-import=requests',
    '--hidden-import=urllib3',
    '--hidden-import=beautifulsoup4',
    '--hidden-import=bs4',
    '--hidden-import=pypdf',
    '--hidden-import=dotenv',
    '--hidden-import=python-dotenv',
    '--hidden-import=re',
    '--hidden-import=time',
    '--hidden-import=os',
    '--hidden-import=threading',
    '--hidden-import=webbrowser'
])
