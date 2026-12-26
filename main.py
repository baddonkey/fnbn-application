import logging
import argparse
import sys
from PySide6.QtQuick import QQuickView
from PySide6.QtGui import QGuiApplication, QIcon, QStandardItem, QStandardItemModel
from PySide6.QtCore import QUrl
from pathlib import Path
import fnbn_backend.backend as backend
from fnbn_backend.backend_cli import BackendCli
import fnbn_backend.file_table as file_table
from fnbn_backend.settings import Settings
from fnbn_backend.suggest import SuggestTaskController
import fnbn_backend.treemodel as treemodel
from pathlib import Path
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication
from logging.handlers import RotatingFileHandler
BASE_DIR = Path(__file__).resolve().parent


def main() -> int:

    # setup logging

    log_dir = Path.home() / ".fnbn-application"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "app.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s:%(lineno)d %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(),  # console
            RotatingFileHandler(log_file, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"),
        ],
    )

    logger = logging.getLogger(__name__)

    # read args, don't run the frontend in case of a filename given
    parser = argparse.ArgumentParser(
        "FNBN",
        description="Files Need Better Names",
        epilog="Processing PDFs, JPEGs and PNGs only so far",
    )

    parser.add_argument("-f", "--filename")
    parser.add_argument("-d", "--dryrun")
    parser.set_defaults(dryrun=True)

    args = parser.parse_args()

    logger.info("Application starting; %s", vars(args))

    if args.filename:
        settings = Settings(Path.home() / ".fnbn-application" / "settings.json")
        BackendCli(settings).processFile(args.filename, args.dryrun)
        return

    ## run frontend
    QQuickStyle.setStyle("Fusion")

    app = QGuiApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    icon_path = Path(__file__).resolve().parent / "App/app-icons/AppIcon.png"
    app.setWindowIcon(QIcon(str(icon_path)))

    app.setApplicationName("FNBN 0.0.2")
    app.setApplicationDisplayName("FNBN - Files Need Better Names 0.0.2")
    app.setOrganizationName("Baddonkey")

    # setup main view
    view = QQuickView()
    view.engine().addImportPath(str(BASE_DIR))
    view.setTitle("FNBN - Files Need Better Names 0.0.1 | PDF-, JPEG- and PNG-only")
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)

    # setup the left side bar
    treeModel = treemodel.TreeModel()
    treeModel.setHorizontalHeaderLabels(["Name"])
    view.engine().rootContext().setContextProperty("treeModel", treeModel)

    # setup the content bar
    tableModel = file_table.FileTableModel()
    view.engine().rootContext().setContextProperty("tableModel", tableModel)

    # setup settings
    settings = Settings(
        Path.home() / ".fnbn-application" / "settings.json", view.engine()
    )
    view.engine().rootContext().setContextProperty("settings", settings)

    # setup suggest task controller
    suggestTaskController = SuggestTaskController()
    view.engine().rootContext().setContextProperty(
        "suggestTaskController", suggestTaskController
    )

    # setup the backend
    home = Path.home()
    backendx = backend.Backend(treeModel, tableModel, settings)
    view.engine().rootContext().setContextProperty("backend", backendx)

    # load QML
    view.loadFromModule("App", "Main")

    # load root node
    backendx.folder_selected(QUrl.fromLocalFile(str(home)))

    if view.status() == QQuickView.Status.Error:
        sys.exit(-1)

    view.showMaximized()

    ret = app.exec()
    del view

    return ret


if __name__ == "__main__":
    sys.exit(main())
