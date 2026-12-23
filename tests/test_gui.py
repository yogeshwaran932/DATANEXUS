import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import unittest
from PySide6.QtWidgets import QApplication
from datanexus.ui.dashboard import Dashboard
from datanexus.ui.dialogs import CreateTableDialog, AlterDialog, ConnectDialog, RowDialog

class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.window=Dashboard()
        self.window.show()
        self.app.processEvents()
    def tearDown(self):
        self.window.close()
        self.app.processEvents()
    def test_demo_launch(self):
        w=self.window
        self.assertEqual(w.table,"components")
        self.assertEqual(w.data_grid.rowCount(),12)
        self.assertFalse(w.add_btn.isEnabled())
        self.assertFalse(w.delete_btn.isEnabled())
        self.assertTrue(w.export_btn.isEnabled())
    def test_demo_search(self):
        w=self.window; w.search.setText("Sensors"); w.search_data()
        self.assertEqual(w.data_grid.rowCount(),3)
    def test_schema_inspection(self):
        self.assertEqual(self.window.schema_grid.rowCount(),6)
    def test_query_history(self):
        w=self.window; w.query_edit.setPlainText("SELECT COUNT(*) FROM components"); w.run_query()
        self.assertEqual(w.query_result.rows,[(12,)])
        self.assertEqual(w.history.count(),1)
    def test_table_switch(self):
        w=self.window; node=w.tree.topLevelItem(0)
        w.tree.setCurrentItem(node.child(1))
        self.assertEqual(w.table,"projects")
        self.assertEqual(w.data_grid.rowCount(),4)
    def test_dialogs(self):
        w=self.window; dlg=CreateTableDialog(w); dlg.name.setText("parts")
        name,columns=dlg.values()
        self.assertEqual(name,"parts"); self.assertTrue(columns[0].auto_increment)
        alt=AlterDialog(w); alt.name.setText("extra")
        self.assertEqual(alt.values()[0],"add")
        self.assertTrue(ConnectDialog(w).tls.isChecked())
        row=RowDialog(w,w.schema,dict(zip(w.result.columns,w.result.rows[0])))
        self.assertNotIn("id",row.values())

if __name__=="__main__": unittest.main()
