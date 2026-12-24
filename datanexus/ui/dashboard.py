"""DataNexus desktop studio."""
import csv
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QLineEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QTabWidget, QPlainTextEdit,
    QListWidget, QSplitter, QFileDialog, QMessageBox, QInputDialog, QDialog,
    QComboBox,
)
from datanexus.database.demo import DemoService
from datanexus.database.service import MySQLService, Result
from datanexus.ui.dialogs import ConnectDialog, CreateTableDialog, AlterDialog, RowDialog
from datanexus.ui.style import STYLE

def label(text, style=None):
    obj=QLabel(text)
    if style: obj.setObjectName(style)
    return obj

def button(text, callback, style=None):
    obj=QPushButton(text)
    if style: obj.setObjectName(style)
    obj.clicked.connect(callback)
    return obj

def table_widget():
    table=QTableWidget()
    table.setAlternatingRowColors(True)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(38)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    table.horizontalHeader().setStretchLastSection(True)
    return table

def render_table(table, columns, rows):
    table.setUpdatesEnabled(False)
    try:
        table.clearContents()
        table.setColumnCount(len(columns)); table.setHorizontalHeaderLabels(columns); table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,value in enumerate(row):
                text="NULL" if value is None else str(value)
                item=QTableWidgetItem(text)
                if value is None: item.setForeground(Qt.GlobalColor.gray)
                if isinstance(value,(int,float)): item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(i,j,item)
        table.resizeColumnsToContents()
        for j in range(len(columns)):
            table.setColumnWidth(j,min(330,max(110,table.columnWidth(j)+20)))
    finally: table.setUpdatesEnabled(True)

class Dashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DataNexus 2.0 — Database Studio")
        self.resize(1280,800); self.setMinimumSize(900,620)
        self.setStyleSheet(STYLE)
        self.service=DemoService(); self.database=""; self.table=""; self.schema=[]; self.result=Result([],[])
        self.query_result=Result([],[]); self.offset=0; self.page_size=100
        self.setCentralWidget(QWidget()); root=QVBoxLayout(self.centralWidget()); root.setContentsMargins(0,0,0,0); root.setSpacing(0)

        top=QFrame(); top.setObjectName("topbar"); topbar=QHBoxLayout(top); topbar.setContentsMargins(22,12,22,12)
        logo=label("◈  DataNexus","brand"); topbar.addWidget(logo)
        topbar.addWidget(label("DATABASE STUDIO","muted")); topbar.addStretch()
        self.connection_chip=label("● Offline demo","chip"); topbar.addWidget(self.connection_chip)
        topbar.addWidget(button("Demo workspace",self.open_demo))
        topbar.addWidget(button("Connect MySQL",self.connect_mysql,"primary")); root.addWidget(top)

        splitter=QSplitter(Qt.Orientation.Horizontal); root.addWidget(splitter,1)
        side=QFrame(); side.setObjectName("sidebar"); nav=QVBoxLayout(side); nav.setContentsMargins(13,18,13,13)
        nav.addWidget(label("WORKSPACE","section")); self.server_label=label("Engineering lab","muted"); nav.addWidget(self.server_label)
        controls=QHBoxLayout(); controls.addWidget(label("DATABASES","section")); controls.addStretch()
        self.refresh_btn=button("↻",self.refresh_tree); self.refresh_btn.setToolTip("Refresh database list"); controls.addWidget(self.refresh_btn)
        nav.addLayout(controls)
        self.tree=QTreeWidget(); self.tree.setHeaderHidden(True); self.tree.itemExpanded.connect(self.expand_database); self.tree.currentItemChanged.connect(self.select_item)
        nav.addWidget(self.tree,1)
        self.create_db=button("+ Create database",self.create_database); nav.addWidget(self.create_db)
        self.sidebar_note=label("Sample data · Read-only\nConnect a MySQL server to edit.","muted"); self.sidebar_note.setWordWrap(True); nav.addWidget(self.sidebar_note)
        splitter.addWidget(side)

        content=QWidget(); main=QVBoxLayout(content); main.setContentsMargins(22,19,22,12); main.setSpacing(12)
        self.crumb=label("WORKSPACE / ENGINEERING LAB","section"); main.addWidget(self.crumb)
        heading=QHBoxLayout(); self.heading=label("Explore your data","heading"); heading.addWidget(self.heading,1)
        self.create_tbl=button("+ Create table",self.create_table); self.alter_btn=button("Alter schema",self.alter_table)
        heading.addWidget(self.create_tbl); heading.addWidget(self.alter_btn); main.addLayout(heading)
        self.description=label("Browse data and inspect schema from one workspace.","muted"); main.addWidget(self.description)
        self.tabs=QTabWidget(); main.addWidget(self.tabs,1)
        self.data_tab=QWidget(); d=QVBoxLayout(self.data_tab); d.setContentsMargins(12,12,12,12)
        actions=QHBoxLayout(); self.search=QLineEdit(); self.search.setPlaceholderText("Search all columns…"); self.search.returnPressed.connect(self.search_data)
        actions.addWidget(self.search,1); actions.addWidget(button("Search",self.search_data))
        self.add_btn=button("+ Row",self.insert_row,"primary"); self.edit_btn=button("Edit",self.edit_row); self.delete_btn=button("Delete",self.delete_row,"danger")
        for b in (self.add_btn,self.edit_btn,self.delete_btn): actions.addWidget(b)
        self.import_btn=button("Import CSV",self.import_csv); actions.addWidget(self.import_btn)
        self.export_btn=button("Export CSV",lambda:self.export_csv(self.result)); actions.addWidget(self.export_btn)
        d.addLayout(actions)
        self.data_grid=table_widget(); d.addWidget(self.data_grid,1)
        footer=QHBoxLayout(); self.rows_label=label("No rows selected","muted"); footer.addWidget(self.rows_label); footer.addStretch()
        footer.addWidget(label("Rows per page","muted")); self.page_combo=QComboBox(); self.page_combo.addItems(["25","50","100","250"]); self.page_combo.setCurrentText("100")
        self.page_combo.currentTextChanged.connect(self.page_size_changed); footer.addWidget(self.page_combo)
        self.prev_btn=button("‹ Previous",lambda:self.page(-1)); self.next_btn=button("Next ›",lambda:self.page(1)); footer.addWidget(self.prev_btn); footer.addWidget(self.next_btn); d.addLayout(footer)
        self.tabs.addTab(self.data_tab,"Data")

        schema_tab=QWidget(); s=QVBoxLayout(schema_tab); s.setContentsMargins(12,12,12,12)
        s.addWidget(label("Column definitions · keys, types and defaults","muted"))
        self.schema_grid=table_widget(); s.addWidget(self.schema_grid); self.tabs.addTab(schema_tab,"Schema")

        query_tab=QWidget(); q=QVBoxLayout(query_tab); q.setContentsMargins(12,12,12,12); q.setSpacing(8)
        q.addWidget(label("Write and run SQL","section"))
        self.query_edit=QPlainTextEdit("SELECT * FROM components;"); self.query_edit.setPlaceholderText("SELECT …")
        self.query_edit.setFont(QFont("Consolas",12)); self.query_edit.setMaximumHeight(145); q.addWidget(self.query_edit)
        bar=QHBoxLayout(); self.run_btn=button("▶ Run query",self.run_query,"primary"); bar.addWidget(self.run_btn)
        bar.addWidget(button("Selected table query",self.preview_query)); bar.addStretch()
        self.qexport=button("Export results",lambda:self.export_csv(self.query_result)); bar.addWidget(self.qexport); q.addLayout(bar)
        self.query_status=label("Demo uses a read-only SQLite sample. Live sessions use MySQL.","muted"); q.addWidget(self.query_status)
        qsplit=QSplitter(Qt.Orientation.Horizontal); self.query_grid=table_widget(); qsplit.addWidget(self.query_grid)
        hist=QWidget(); h=QVBoxLayout(hist); h.setContentsMargins(5,0,0,0); h.addWidget(label("SESSION HISTORY","section"))
        self.history=QListWidget(); self.history.setWordWrap(True); self.history.itemDoubleClicked.connect(lambda item:self.query_edit.setPlainText(item.data(Qt.ItemDataRole.UserRole))); h.addWidget(self.history)
        h.addWidget(button("Clear history",self.history.clear)); qsplit.addWidget(hist); qsplit.setSizes([680,250]); q.addWidget(qsplit,1)
        self.tabs.addTab(query_tab,"SQL editor")
        splitter.addWidget(content); splitter.setSizes([250,1030]); splitter.setStretchFactor(0,0); splitter.setStretchFactor(1,1)
        self.statusBar().showMessage("Ready · offline sample workspace")
        self.refresh_tree()

    def operate(self, fn, message="Operation failed"):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            return True, fn()
        except Exception as exc:
            # Never show or persist the actual password.
            msg=str(exc)
            config=getattr(self.service,"config",None)
            if config and config.password: msg=msg.replace(config.password,"[redacted]")
            QMessageBox.warning(self,message,msg)
            self.statusBar().showMessage(message)
            return False,None
        finally: QApplication.restoreOverrideCursor()

    def set_context(self):
        demo=self.service.demo
        self.connection_chip.setText("● Offline demo" if demo else "● MySQL connected")
        self.server_label.setText("Engineering lab" if demo else f"{self.service.config.user}@{self.service.config.host}")
        self.sidebar_note.setText("Sample data · Read-only\nConnect a MySQL server to edit." if demo else "Live database · Changes affect your server.")
        self.create_db.setEnabled(not demo)
        self.create_tbl.setEnabled(not demo and bool(self.database))
        active=bool(self.database and self.table)
        for btn in (self.alter_btn,self.add_btn,self.edit_btn,self.delete_btn,self.import_btn): btn.setEnabled(active and not demo)
        self.export_btn.setEnabled(active and bool(self.result.columns))
        self.run_btn.setEnabled(bool(self.database))
        self.qexport.setEnabled(bool(self.query_result.columns))
        self.search.setEnabled(active)
        self.prev_btn.setEnabled(active and self.offset>0)
        self.next_btn.setEnabled(active and self.result.truncated)

    def reset_workspace(self):
        self.database=self.table=""; self.schema=[]; self.offset=0
        self.result=Result([],[]); self.query_result=Result([],[]); self.history.clear(); self.search.clear()
        render_table(self.data_grid,[],[]); render_table(self.query_grid,[],[]); render_table(self.schema_grid,[],[])
        self.heading.setText("Explore your data"); self.description.setText("Select a database and table from the sidebar.")
        self.crumb.setText("WORKSPACE"); self.rows_label.setText("No table selected")
        self.query_edit.clear(); self.query_status.setText("Demo uses SQLite sample SQL." if self.service.demo else "Queries execute against your connected MySQL account.")
        self.set_context()

    def connect_mysql(self):
        dialog=ConnectDialog(self)
        if dialog.exec()!=QDialog.DialogCode.Accepted: return
        candidate=MySQLService(dialog.config())
        dialog.password.clear()
        # Do not include arbitrary driver diagnostics that might echo connection credentials.
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try: candidate.ping()
        except Exception as e:
            message=str(e)
            if candidate.config.password: message=message.replace(candidate.config.password,"[redacted]")
            QMessageBox.warning(self,"Cannot connect",message); return
        finally: QApplication.restoreOverrideCursor()
        self.service=candidate; self.reset_workspace(); self.refresh_tree()
        self.statusBar().showMessage("Connected to MySQL")

    def open_demo(self):
        self.service=DemoService(); self.reset_workspace(); self.refresh_tree(); self.statusBar().showMessage("Offline read-only demo")

    def refresh_tree(self):
        ok,dbs=self.operate(self.service.databases,"Cannot list databases")
        if not ok: return
        prior_db,prior_table=self.database,self.table
        self.tree.clear()
        for database in dbs:
            node=QTreeWidgetItem([database]); node.setData(0,Qt.ItemDataRole.UserRole,(database,""))
            node.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)
            self.tree.addTopLevelItem(node)
        for i in range(self.tree.topLevelItemCount()):
            node=self.tree.topLevelItem(i)
            if node.text(0)==prior_db or (self.service.demo and not prior_db):
                node.setExpanded(True)
                wanted=next((node.child(j) for j in range(node.childCount()) if node.child(j).text(0)==prior_table),None)
                if wanted is None and self.service.demo and node.childCount(): wanted=node.child(0)
                self.tree.setCurrentItem(wanted or node); self.set_context(); return
        self.reset_workspace()

    def expand_database(self,node):
        data=node.data(0,Qt.ItemDataRole.UserRole)
        if not data or data[1] or node.childCount(): return
        ok,tables=self.operate(lambda:self.service.tables(data[0]),"Cannot list tables")
        if not ok:return
        for name in tables:
            child=QTreeWidgetItem([name]); child.setData(0,Qt.ItemDataRole.UserRole,(data[0],name)); node.addChild(child)

    def select_item(self,node,_previous):
        if not node:return
        data=node.data(0,Qt.ItemDataRole.UserRole)
        if not data:return
        self.database,self.table=data; self.offset=0; self.search.clear()
        self.schema=[]; self.result=Result([],[])
        self.crumb.setText("WORKSPACE  /  "+self.database.upper()+(("  /  "+self.table.upper()) if self.table else ""))
        self.heading.setText(self.table or self.database)
        self.description.setText("Browse records, inspect structure, or execute a query." if self.table else "Expand the database to select a table.")
        if self.table:
            ok,schema=self.operate(lambda:self.service.columns(self.database,self.table),"Cannot load schema")
            if ok:self.schema=schema
            render_table(self.schema_grid,["Column","Data type","Nullable","Primary key","Default","Extra"],[(c.name,c.sql_type,"Yes" if c.nullable else "No","Yes" if c.primary else "",c.default,c.extra) for c in self.schema])
            self.refresh_data(); self.preview_query()
        else:
            render_table(self.data_grid,[],[]); render_table(self.schema_grid,[],[]); self.rows_label.setText("Select a table")
        self.set_context()

    def refresh_data(self):
        if not self.table or not self.schema:
            render_table(self.data_grid,[],[]); self.set_context(); return
        ok,result=self.operate(lambda:self.service.browse(self.database,self.table,self.schema,self.search.text(),self.page_size,self.offset),"Cannot load rows")
        if ok:
            self.result=result; render_table(self.data_grid,result.columns,result.rows)
            n=len(result.rows); self.rows_label.setText(f"Rows {self.offset+1 if n else 0}–{self.offset+n}  ·  {len(self.schema)} columns"+("  ·  More rows available" if result.truncated else ""))
            self.statusBar().showMessage("Data loaded")
        else:
            self.result=Result([],[]); render_table(self.data_grid,[],[]); self.rows_label.setText("Rows unavailable")
        self.set_context()

    def search_data(self): self.offset=0; self.refresh_data()
    def page_size_changed(self,value): self.page_size=int(value); self.offset=0; self.refresh_data()
    def page(self,direction):
        self.offset=max(0,self.offset+direction*self.page_size); self.refresh_data()

    def preview_query(self):
        if self.table:
            from datanexus.database.validation import identifier
            # Manual query example only, schema names are validated for generated queries.
            try: name=identifier(self.table)
            except ValueError:return
            self.query_edit.setPlainText(f"SELECT * FROM {name} LIMIT 100;")

    def run_query(self):
        sql=self.query_edit.toPlainText().strip()
        if not sql: return
        if not self.service.demo and QMessageBox.question(self,"Run SQL on live server",
            "Execute this SQL against the selected database? It may change or delete data and DDL may auto-commit. Run one statement at a time.")!=QMessageBox.StandardButton.Yes:return
        ok,result=self.operate(lambda:self.service.query(self.database,sql),"Query failed")
        from PySide6.QtWidgets import QListWidgetItem
        summary=" ".join(sql.split())
        short=summary[:55]+("…" if len(summary)>55 else "")
        item=QListWidgetItem(f"{datetime.now():%H:%M:%S} · {'OK' if ok else 'Error'}\n{short}")
        item.setToolTip(summary)
        item.setData(Qt.ItemDataRole.UserRole,sql); self.history.insertItem(0,item)
        if self.history.count()>50:self.history.takeItem(50)
        if ok:
            self.query_result=result; render_table(self.query_grid,result.columns,result.rows)
            self.query_status.setText(f"{len(result.rows)} rows returned"+(" (limited to 500)" if result.truncated else "") if result.columns else f"Statement executed · {result.affected} affected")
            self.qexport.setEnabled(bool(result.columns))
            if not self.service.demo: self.refresh_data()
        else:
            self.query_result=Result([],[]); render_table(self.query_grid,[],[])
            self.query_status.setText("Query failed"); self.qexport.setEnabled(False)

    def create_database(self):
        name,ok=QInputDialog.getText(self,"Create database","Database name:")
        if ok and name:
            success,_=self.operate(lambda:self.service.create_database(name),"Cannot create database")
            if success:self.refresh_tree()

    def create_table(self):
        dialog=CreateTableDialog(self)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            name,cols=dialog.values()
            ok,_=self.operate(lambda:self.service.create_table(self.database,name,cols),"Cannot create table")
            if ok:self.refresh_tree()

    def alter_table(self):
        dlg=AlterDialog(self)
        if dlg.exec()!=QDialog.DialogCode.Accepted:return
        op,values=dlg.values()
        if QMessageBox.question(self,"Apply schema change","Apply this ALTER operation to the live table? MySQL DDL may commit immediately.")!=QMessageBox.StandardButton.Yes:return
        ok,_=self.operate(lambda:self.service.alter(self.database,self.table,op,**values),"Cannot alter table")
        if ok:self.refresh_tree()

    def selected_record(self):
        row=self.data_grid.currentRow()
        if row<0 or row>=len(self.result.rows):
            QMessageBox.information(self,"Select a row","Select a record in the data grid first."); return None
        record=dict(zip(self.result.columns,self.result.rows[row]))
        key={c.name:record[c.name] for c in self.schema if c.primary}
        if not key:
            QMessageBox.warning(self,"Primary key required","Add a primary key before editing or deleting individual rows."); return None
        return record,key

    def insert_row(self):
        dialog=RowDialog(self,self.schema)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            ok,_=self.operate(lambda:self.service.insert(self.database,self.table,[dialog.values()]),"Cannot insert row")
            if ok:self.refresh_data()

    def edit_row(self):
        selected=self.selected_record()
        if selected is None:return
        record,key=selected
        # Binary/geometry values should not be converted to text.
        if any(isinstance(v,(bytes,bytearray)) for v in record.values()):
            QMessageBox.warning(self,"Unsupported row form","Use explicit SQL for binary values."); return
        dialog=RowDialog(self,self.schema,record)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            ok,_=self.operate(lambda:self.service.update(self.database,self.table,key,dialog.values(),self.schema),"Cannot update row")
            if ok:self.refresh_data()

    def delete_row(self):
        selected=self.selected_record()
        if selected is None:return
        _,key=selected
        if QMessageBox.question(self,"Delete selected row","Permanently delete the selected record?")!=QMessageBox.StandardButton.Yes:return
        ok,_=self.operate(lambda:self.service.delete(self.database,self.table,key,self.schema),"Cannot delete row")
        if ok:self.refresh_data()

    def import_csv(self):
        filename,_=QFileDialog.getOpenFileName(self,"Import CSV","","CSV files (*.csv)")
        if not filename:return
        def read():
            if Path(filename).stat().st_size>10*1024*1024:raise ValueError("CSV is limited to 10 MB.")
            with open(filename,encoding="utf-8-sig",newline="") as f:
                reader=csv.DictReader(f)
                headers=reader.fieldnames or []
                permitted={c.name for c in self.schema if "GENERATED" not in c.extra.upper()}
                if not headers or len(set(headers))!=len(headers) or not set(headers)<=permitted:raise ValueError("CSV headers must match distinct, non-generated columns.")
                rows=[]
                for row in reader:
                    if None in row or any(v is None for v in row.values()):raise ValueError("CSV row does not match header length.")
                    rows.append(row)
                    if len(rows)>10000:raise ValueError("Import is limited to 10,000 rows.")
                if not rows:raise ValueError("CSV is empty.")
                return rows
        ok,rows=self.operate(read,"Cannot read CSV")
        if not ok:return
        if QMessageBox.question(self,"Import rows",f"Insert {len(rows)} rows into {self.table}? Existing rows will not be overwritten.")!=QMessageBox.StandardButton.Yes:return
        ok,_=self.operate(lambda:self.service.insert(self.database,self.table,rows),"Import failed")
        if ok:self.refresh_data()

    def export_csv(self,result):
        if not result.columns:return
        filename,_=QFileDialog.getSaveFileName(self,"Export displayed result","data.csv","CSV files (*.csv)")
        if not filename:return
        def write():
            def safe(value):
                if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
                    return "'"+value
                return value
            with open(filename,"w",encoding="utf-8-sig",newline="") as f:
                writer=csv.writer(f); writer.writerow([safe(x) for x in result.columns])
                writer.writerows([[safe(v) for v in row] for row in result.rows])
        ok,_=self.operate(write,"Export failed")
        if ok:self.statusBar().showMessage(f"Exported {len(result.rows)} displayed rows")
