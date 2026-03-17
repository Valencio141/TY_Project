import streamlit.web.cli as stcli
import os, sys

def resolve_path(path):
    if getattr(sys, "frozen", False):
        basedir = sys._MEIPASS
    else:
        basedir = os.path.dirname(__file__)
    return os.path.join(basedir, path)

if __name__ == "__main__":
    # Disable the watcher and set server to headless to avoid PyTorch/AsyncIO conflicts
    os.environ["STREAMLIT_SERVER_HEADLESS"] = "true"
    os.environ["STREAMLIT_SERVER_FILE_WATCHER_TYPE"] = "none" # <--- THIS FIXES THE TORCH ERROR
    os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"

    main_app_path = resolve_path("admin.py")
    
    sys.argv = [
        "streamlit",
        "run",
        main_app_path,
        "--server.fileWatcherType", "none", # Extra backup to ensure it's off
        "--global.developmentMode=false",
    ]
    sys.exit(stcli.main())