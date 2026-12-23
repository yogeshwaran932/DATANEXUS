"""Launch DataNexus 2.0."""
import sys

def main():
    from PySide6.QtWidgets import QApplication
    from datanexus.ui.dashboard import Dashboard
    app = QApplication(sys.argv)
    app.setApplicationName("DataNexus")
    window = Dashboard()
    window.show()
    if "--smoke-test" in sys.argv:
        app.processEvents()
        assert window.table == "components" and window.data_grid.rowCount() == 12
        window.query_edit.setPlainText("SELECT COUNT(*) FROM components")
        window.run_query()
        assert window.query_result.rows == [(12,)]
        window.close()
        return 0
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
